// Package exporter sends one queued item to one destination over OTLP/HTTP or OTLP/gRPC.
package exporter

import (
	"bytes"
	"context"
	"crypto/tls"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"

	collectorlogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	collectormetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/metadata"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/store"
)

// errorBodyBytes bounds how much of an error response is kept in the error message.
const errorBodyBytes = 512

// Exporter delivers an item to its destination; an error means the destination refused it.
type Exporter interface {
	Send(ctx context.Context, item store.Item) error
	Close() error
}

// New builds the exporter of a destination.
func New(d config.Destination) (Exporter, error) {
	switch d.Protocol {
	case config.ProtocolHTTP:
		return newHTTP(d), nil
	case config.ProtocolGRPC:
		return newGRPC(d)
	}
	return nil, fmt.Errorf("destination %s: unknown protocol %q", d.Name, d.Protocol)
}

// httpExporter posts the payload, as received, to <endpoint>/v1/<signal>.
type httpExporter struct {
	dest   config.Destination
	client *http.Client
}

func newHTTP(d config.Destination) *httpExporter {
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.TLSClientConfig = &tls.Config{MinVersion: tls.VersionTLS12}
	return &httpExporter{
		dest: d,
		client: &http.Client{
			Transport: transport,
			Timeout:   d.Timeout,
			// A redirect could carry the telemetry and its headers to another host: refused.
			CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
		},
	}
}

// Send posts the payload with the content type of its encoding; any status other than 2xx is a refusal.
func (e *httpExporter) Send(ctx context.Context, item store.Item) error {
	target := *e.dest.Endpoint
	target.Path = strings.TrimRight(target.Path, "/") + "/v1/" + string(item.Signal)
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, target.String(), bytes.NewReader(item.Payload))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", item.Encoding.ContentType())
	for name, value := range e.dest.Headers {
		req.Header.Set(name, value)
	}
	resp, err := e.client.Do(req)
	if err != nil {
		return err
	}
	defer func() { _ = resp.Body.Close() }()
	body, _ := io.ReadAll(io.LimitReader(resp.Body, errorBodyBytes))
	if resp.StatusCode < 200 || resp.StatusCode > 299 {
		return fmt.Errorf("HTTP %d: %s", resp.StatusCode, strings.TrimSpace(string(body)))
	}
	return nil
}

// Close releases the idle connections.
func (e *httpExporter) Close() error {
	e.client.CloseIdleConnections()
	return nil
}

// grpcExporter calls the Export method of the signal's OTLP service.
type grpcExporter struct {
	dest    config.Destination
	conn    *grpc.ClientConn
	traces  collectortrace.TraceServiceClient
	metrics collectormetrics.MetricsServiceClient
	logs    collectorlogs.LogsServiceClient
}

func newGRPC(d config.Destination) (*grpcExporter, error) {
	creds := insecure.NewCredentials()
	if d.Endpoint.Scheme == "https" {
		creds = credentials.NewTLS(&tls.Config{MinVersion: tls.VersionTLS12})
	}
	// NewClient does not dial: a destination that is down at startup does not stop the service.
	conn, err := grpc.NewClient(d.Endpoint.Host, grpc.WithTransportCredentials(creds))
	if err != nil {
		return nil, fmt.Errorf("destination %s: %w", d.Name, err)
	}
	return &grpcExporter{
		dest:    d,
		conn:    conn,
		traces:  collectortrace.NewTraceServiceClient(conn),
		metrics: collectormetrics.NewMetricsServiceClient(conn),
		logs:    collectorlogs.NewLogsServiceClient(conn),
	}, nil
}

// Send decodes the payload into the signal's request and exports it, with the headers as metadata and the
// destination's timeout as the deadline.
func (e *grpcExporter) Send(ctx context.Context, item store.Item) error {
	msg, err := otlp.Decode(item.Signal, item.Encoding, item.Payload)
	if err != nil {
		return fmt.Errorf("payload: %w", err)
	}
	ctx, cancel := context.WithTimeout(ctx, e.dest.Timeout)
	defer cancel()
	if len(e.dest.Headers) > 0 {
		ctx = metadata.NewOutgoingContext(ctx, metadata.New(e.dest.Headers))
	}
	switch req := msg.(type) {
	case *collectortrace.ExportTraceServiceRequest:
		_, err = e.traces.Export(ctx, req)
	case *collectormetrics.ExportMetricsServiceRequest:
		_, err = e.metrics.Export(ctx, req)
	case *collectorlogs.ExportLogsServiceRequest:
		_, err = e.logs.Export(ctx, req)
	default:
		err = errors.New("unknown request type")
	}
	return err
}

// Close closes the connection.
func (e *grpcExporter) Close() error {
	return e.conn.Close()
}
