// Package receiver accepts OTLP over gRPC and over HTTP (protobuf or JSON) and hands each payload, as received,
// to the relay.
package receiver

import (
	"compress/gzip"
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"mime"
	"net/http"
	"strings"

	collectorlogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	collectormetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	_ "google.golang.org/grpc/encoding/gzip" // accepts the gzip compression OTLP exporters use
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/proto"

	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/store"
)

// Acceptor stores an item for every destination; an error means it was not stored.
type Acceptor interface {
	Accept(ctx context.Context, item store.Item) error
}

// NewGRPCServer returns a gRPC server with the three OTLP collector services.
func NewGRPCServer(acceptor Acceptor, maxBodyBytes int, logger *slog.Logger) *grpc.Server {
	server := grpc.NewServer(grpc.MaxRecvMsgSize(maxBodyBytes))
	g := &grpcReceiver{acceptor: acceptor, logger: logger}
	collectortrace.RegisterTraceServiceServer(server, &traceService{g: g})
	collectormetrics.RegisterMetricsServiceServer(server, &metricsService{g: g})
	collectorlogs.RegisterLogsServiceServer(server, &logsService{g: g})
	return server
}

// grpcReceiver turns an Export call into an item; protobuf keeps every field, the unknown ones included.
type grpcReceiver struct {
	acceptor Acceptor
	logger   *slog.Logger
}

func (g *grpcReceiver) accept(ctx context.Context, signal otlp.Signal, msg proto.Message) error {
	payload, err := proto.Marshal(msg)
	if err != nil {
		return status.Error(codes.InvalidArgument, err.Error())
	}
	if err := g.acceptor.Accept(ctx, store.Item{Signal: signal, Encoding: otlp.Protobuf, Payload: payload}); err != nil {
		g.logger.Error("store item", "signal", signal, "error", err)
		// Unavailable tells the source the call can be retried.
		return status.Error(codes.Unavailable, "the relay could not store the item")
	}
	return nil
}

type traceService struct {
	collectortrace.UnimplementedTraceServiceServer
	g *grpcReceiver
}

// Export stores the traces.
func (s *traceService) Export(ctx context.Context, req *collectortrace.ExportTraceServiceRequest) (
	*collectortrace.ExportTraceServiceResponse, error) {
	if err := s.g.accept(ctx, otlp.Traces, req); err != nil {
		return nil, err
	}
	return &collectortrace.ExportTraceServiceResponse{}, nil
}

type metricsService struct {
	collectormetrics.UnimplementedMetricsServiceServer
	g *grpcReceiver
}

// Export stores the metrics.
func (s *metricsService) Export(ctx context.Context, req *collectormetrics.ExportMetricsServiceRequest) (
	*collectormetrics.ExportMetricsServiceResponse, error) {
	if err := s.g.accept(ctx, otlp.Metrics, req); err != nil {
		return nil, err
	}
	return &collectormetrics.ExportMetricsServiceResponse{}, nil
}

type logsService struct {
	collectorlogs.UnimplementedLogsServiceServer
	g *grpcReceiver
}

// Export stores the logs.
func (s *logsService) Export(ctx context.Context, req *collectorlogs.ExportLogsServiceRequest) (
	*collectorlogs.ExportLogsServiceResponse, error) {
	if err := s.g.accept(ctx, otlp.Logs, req); err != nil {
		return nil, err
	}
	return &collectorlogs.ExportLogsServiceResponse{}, nil
}

// NewHTTPHandler returns the OTLP/HTTP handler: POST /v1/traces, /v1/metrics and /v1/logs.
func NewHTTPHandler(acceptor Acceptor, maxBodyBytes int, logger *slog.Logger) http.Handler {
	h := &httpReceiver{acceptor: acceptor, maxBodyBytes: int64(maxBodyBytes), logger: logger}
	mux := http.NewServeMux()
	for _, signal := range otlp.Signals {
		mux.HandleFunc("POST /v1/"+string(signal), func(w http.ResponseWriter, r *http.Request) {
			h.serve(w, r, signal)
		})
	}
	return mux
}

type httpReceiver struct {
	acceptor     Acceptor
	maxBodyBytes int64
	logger       *slog.Logger
}

// errTooLarge marks a body over the limit, compressed or not.
var errTooLarge = errors.New("body too large")

// serve checks the media type, reads the body (gzip or plain), checks that it parses as the signal's request
// and stores it exactly as received.
func (h *httpReceiver) serve(w http.ResponseWriter, r *http.Request, signal otlp.Signal) {
	encoding, ok := encodingOf(r.Header.Get("Content-Type"))
	if !ok {
		http.Error(w, "Content-Type must be application/x-protobuf or application/json",
			http.StatusUnsupportedMediaType)
		return
	}
	payload, err := h.readBody(r)
	if errors.Is(err, errTooLarge) {
		http.Error(w, err.Error(), http.StatusRequestEntityTooLarge)
		return
	}
	if err != nil {
		http.Error(w, "unreadable body: "+err.Error(), http.StatusBadRequest)
		return
	}
	if _, err := otlp.Decode(signal, encoding, payload); err != nil {
		http.Error(w, fmt.Sprintf("not an OTLP %s request: %v", signal, err), http.StatusBadRequest)
		return
	}
	if err := h.acceptor.Accept(r.Context(), store.Item{Signal: signal, Encoding: encoding, Payload: payload}); err != nil {
		h.logger.Error("store item", "signal", signal, "error", err)
		http.Error(w, "the relay could not store the item", http.StatusServiceUnavailable)
		return
	}
	// An empty Export response: zero bytes in protobuf, an empty object in JSON.
	w.Header().Set("Content-Type", encoding.ContentType())
	w.WriteHeader(http.StatusOK)
	if encoding == otlp.JSON {
		_, _ = io.WriteString(w, "{}")
	}
}

// encodingOf maps the request's media type to an encoding.
func encodingOf(contentType string) (otlp.Encoding, bool) {
	mediaType, _, err := mime.ParseMediaType(contentType)
	if err != nil {
		return "", false
	}
	switch mediaType {
	case "application/x-protobuf":
		return otlp.Protobuf, true
	case "application/json":
		return otlp.JSON, true
	}
	return "", false
}

// readBody reads at most maxBodyBytes, before and after a gzip Content-Encoding is undone.
func (h *httpReceiver) readBody(r *http.Request) ([]byte, error) {
	var body io.Reader = http.MaxBytesReader(nil, r.Body, h.maxBodyBytes)
	switch strings.ToLower(strings.TrimSpace(r.Header.Get("Content-Encoding"))) {
	case "", "identity":
	case "gzip":
		zr, err := gzip.NewReader(body)
		if err != nil {
			return nil, wrapLimit(err)
		}
		defer func() { _ = zr.Close() }()
		body = zr
	default:
		return nil, errors.New("Content-Encoding must be gzip or none")
	}
	payload, err := io.ReadAll(io.LimitReader(body, h.maxBodyBytes+1))
	if err != nil {
		return nil, wrapLimit(err)
	}
	if int64(len(payload)) > h.maxBodyBytes {
		return nil, errTooLarge
	}
	return payload, nil
}

// wrapLimit turns the error of MaxBytesReader into errTooLarge.
func wrapLimit(err error) error {
	var maxErr *http.MaxBytesError
	if errors.As(err, &maxErr) {
		return errTooLarge
	}
	return err
}
