package relay_test

import (
	"bytes"
	"context"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"sync"
	"testing"
	"time"

	collectorlogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	collectormetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	commonpb "go.opentelemetry.io/proto/otlp/common/v1"
	tracepb "go.opentelemetry.io/proto/otlp/trace/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/receiver"
	"telemetry-relay/internal/relay"
	"telemetry-relay/internal/store"
)

const waitFor = 5 * time.Second

var quietLogger = slog.New(slog.NewTextHandler(io.Discard, nil))

// received is what a fake destination got: the signal, the content type and the bytes.
type received struct {
	signal      string
	contentType string
	body        []byte
}

// httpDestination is a fake OTLP/HTTP destination that records every request.
func httpDestination(t *testing.T) (*url.URL, chan received) {
	t.Helper()
	got := make(chan received, 32)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		got <- received{signal: filepath.Base(r.URL.Path), contentType: r.Header.Get("Content-Type"), body: body}
	}))
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL)
	return u, got
}

// grpcDestination is a fake OTLP/gRPC destination that records every Export request, marshaled.
type grpcDestination struct {
	collectortrace.UnimplementedTraceServiceServer
	got chan received
}

func (g *grpcDestination) Export(_ context.Context, req *collectortrace.ExportTraceServiceRequest) (
	*collectortrace.ExportTraceServiceResponse, error) {
	raw, _ := proto.Marshal(req)
	g.got <- received{signal: "traces", body: raw}
	return &collectortrace.ExportTraceServiceResponse{}, nil
}

type grpcLogsDestination struct {
	collectorlogs.UnimplementedLogsServiceServer
	got chan received
}

func (g *grpcLogsDestination) Export(_ context.Context, req *collectorlogs.ExportLogsServiceRequest) (
	*collectorlogs.ExportLogsServiceResponse, error) {
	raw, _ := proto.Marshal(req)
	g.got <- received{signal: "logs", body: raw}
	return &collectorlogs.ExportLogsServiceResponse{}, nil
}

type grpcMetricsDestination struct {
	collectormetrics.UnimplementedMetricsServiceServer
	got chan received
}

func (g *grpcMetricsDestination) Export(_ context.Context, req *collectormetrics.ExportMetricsServiceRequest) (
	*collectormetrics.ExportMetricsServiceResponse, error) {
	raw, _ := proto.Marshal(req)
	g.got <- received{signal: "metrics", body: raw}
	return &collectormetrics.ExportMetricsServiceResponse{}, nil
}

// startGRPCDestination serves the three OTLP services on a free loopback port.
func startGRPCDestination(t *testing.T, listener net.Listener) (*url.URL, chan received) {
	t.Helper()
	got := make(chan received, 32)
	srv := grpc.NewServer()
	collectortrace.RegisterTraceServiceServer(srv, &grpcDestination{got: got})
	collectorlogs.RegisterLogsServiceServer(srv, &grpcLogsDestination{got: got})
	collectormetrics.RegisterMetricsServiceServer(srv, &grpcMetricsDestination{got: got})
	go func() { _ = srv.Serve(listener) }()
	t.Cleanup(srv.Stop)
	return &url.URL{Scheme: "http", Host: listener.Addr().String()}, got
}

func listen(t *testing.T) net.Listener {
	t.Helper()
	l, err := net.Listen("tcp4", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	return l
}

// closedEndpoint returns a loopback address nothing listens on: the connection is refused.
func closedEndpoint(t *testing.T) *url.URL {
	t.Helper()
	l := listen(t)
	addr := l.Addr().String()
	_ = l.Close()
	return &url.URL{Scheme: "http", Host: addr}
}

// harness is a running relay with its receivers.
type harness struct {
	relay    *relay.Relay
	store    *store.Store
	grpcAddr string
	httpURL  string
	stop     func()
}

func startRelay(t *testing.T, dbPath string, destinations []config.Destination) *harness {
	t.Helper()
	st, err := store.Open(dbPath)
	if err != nil {
		t.Fatal(err)
	}
	exporters := map[string]exporter.Exporter{}
	names := make([]string, 0, len(destinations))
	for _, d := range destinations {
		e, err := exporter.New(d)
		if err != nil {
			t.Fatal(err)
		}
		exporters[d.Name] = e
		names = append(names, d.Name)
	}
	r := relay.New(st, names, exporters, config.Retry{Initial: 10 * time.Millisecond, Max: 50 * time.Millisecond},
		quietLogger, time.Now)
	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() { r.Run(ctx); close(done) }()

	grpcListener := listen(t)
	grpcServer := receiver.NewGRPCServer(r, 1<<20, quietLogger)
	go func() { _ = grpcServer.Serve(grpcListener) }()
	httpServer := httptest.NewServer(receiver.NewHTTPHandler(r, 1<<20, quietLogger))

	var once sync.Once
	h := &harness{relay: r, store: st, grpcAddr: grpcListener.Addr().String(), httpURL: httpServer.URL}
	h.stop = func() {
		once.Do(func() {
			grpcServer.Stop()
			httpServer.Close()
			cancel()
			<-done
			for _, e := range exporters {
				_ = e.Close()
			}
			_ = st.Close()
		})
	}
	t.Cleanup(h.stop)
	return h
}

func destination(name, protocol string, endpoint *url.URL) config.Destination {
	return config.Destination{Name: name, Protocol: protocol, Endpoint: endpoint, Timeout: 2 * time.Second}
}

// traceRequest is a trace with personal data in its attributes and a field this OTLP version does not know.
func traceRequest(t *testing.T) (*collectortrace.ExportTraceServiceRequest, []byte) {
	t.Helper()
	req := &collectortrace.ExportTraceServiceRequest{ResourceSpans: []*tracepb.ResourceSpans{{
		ScopeSpans: []*tracepb.ScopeSpans{{Spans: []*tracepb.Span{{
			TraceId: bytes.Repeat([]byte{1}, 16), SpanId: bytes.Repeat([]byte{2}, 8), Name: "tool_use",
			Attributes: []*commonpb.KeyValue{{Key: "user.email", Value: &commonpb.AnyValue{
				Value: &commonpb.AnyValue_StringValue{StringValue: "someone@example.com"}}}},
		}}}},
	}}}
	raw, err := proto.Marshal(req)
	if err != nil {
		t.Fatal(err)
	}
	raw = protowire.AppendTag(raw, 999, protowire.BytesType)
	raw = protowire.AppendBytes(raw, []byte("future field"))
	withUnknown := &collectortrace.ExportTraceServiceRequest{}
	if err := proto.Unmarshal(raw, withUnknown); err != nil {
		t.Fatal(err)
	}
	return withUnknown, raw
}

func expect(t *testing.T, ch chan received, what string) received {
	t.Helper()
	select {
	case r := <-ch:
		return r
	case <-time.After(waitFor):
		t.Fatalf("%s: nothing received", what)
	}
	return received{}
}

func post(t *testing.T, target, contentType string, body []byte) {
	t.Helper()
	resp, err := http.Post(target, contentType, bytes.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("POST %s: %d", target, resp.StatusCode)
	}
}

// AC-2, BR-3: with two destinations, each receives every item with the same fields the source sent, whatever
// the transport of the source and of the destination.
func TestEveryDestinationReceivesEveryItemAsSent(t *testing.T) {
	httpURL, httpGot := httpDestination(t)
	grpcURL, grpcGot := startGRPCDestination(t, listen(t))
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"), []config.Destination{
		destination("over-http", config.ProtocolHTTP, httpURL),
		destination("over-grpc", config.ProtocolGRPC, grpcURL),
	})
	req, raw := traceRequest(t)

	// A source on gRPC.
	conn, err := grpc.NewClient(h.grpcAddr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = conn.Close() }()
	if _, err := collectortrace.NewTraceServiceClient(conn).Export(context.Background(), req); err != nil {
		t.Fatal(err)
	}
	gotHTTP := expect(t, httpGot, "http destination, grpc source")
	gotGRPC := expect(t, grpcGot, "grpc destination, grpc source")
	if gotHTTP.signal != "traces" || gotHTTP.contentType != "application/x-protobuf" || !bytes.Equal(gotHTTP.body, raw) {
		t.Fatalf("http destination got %s %s %x", gotHTTP.signal, gotHTTP.contentType, gotHTTP.body)
	}
	if !bytes.Equal(gotGRPC.body, raw) {
		t.Fatalf("grpc destination got %x, want %x", gotGRPC.body, raw)
	}

	// A source on http/protobuf: the bytes reach the HTTP destination unchanged.
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	if got := expect(t, httpGot, "http destination, http source"); !bytes.Equal(got.body, raw) {
		t.Fatalf("http/protobuf changed: %x", got.body)
	}
	if got := expect(t, grpcGot, "grpc destination, http source"); !bytes.Equal(got.body, raw) {
		t.Fatalf("grpc from http/protobuf changed: %x", got.body)
	}

	// A source on http/json: the JSON reaches the HTTP destination as sent, and the gRPC one as the same message.
	jsonBody := []byte(`{"resourceLogs":[{"scopeLogs":[{"logRecords":[{"traceId":"0102030405060708090a0b0c0d0e0f10",` +
		`"body":{"stringValue":"prompt"},"attributes":[{"key":"user.email","value":{"stringValue":"someone@example.com"}}]}]}]}]}`)
	post(t, h.httpURL+"/v1/logs", "application/json", jsonBody)
	if got := expect(t, httpGot, "http destination, json source"); got.signal != "logs" ||
		got.contentType != "application/json" || !bytes.Equal(got.body, jsonBody) {
		t.Fatalf("http/json changed: %s %s %s", got.signal, got.contentType, got.body)
	}
	gotLogs := expect(t, grpcGot, "grpc destination, json source")
	want, err := otlp.Decode(otlp.Logs, otlp.JSON, jsonBody)
	if err != nil {
		t.Fatal(err)
	}
	wantRaw, _ := proto.Marshal(want)
	if gotLogs.signal != "logs" || !bytes.Equal(gotLogs.body, wantRaw) {
		t.Fatalf("grpc from json: %s %x", gotLogs.signal, gotLogs.body)
	}
}

// BR-4: a destination that refuses the connection keeps its own items queued and never delays the others.
func TestRefusingDestinationDoesNotBlockTheOthers(t *testing.T) {
	httpURL, httpGot := httpDestination(t)
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"), []config.Destination{
		destination("down", config.ProtocolGRPC, closedEndpoint(t)),
		destination("up", config.ProtocolHTTP, httpURL),
	})
	_, raw := traceRequest(t)
	start := time.Now()
	for i := 0; i < 5; i++ {
		post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	}
	for i := 0; i < 5; i++ {
		expect(t, httpGot, "the destination that is up")
	}
	if elapsed := time.Since(start); elapsed > 2*time.Second {
		t.Fatalf("the destination that is up waited %s", elapsed)
	}
	if n, _ := h.store.QueueSize(context.Background(), "down"); n != 5 {
		t.Fatalf("down queue: %d, want 5", n)
	}
	waitDrained(t, h.store, "up")
}

// waitDrained waits until the destination's queue is empty: an entry is deleted right after its delivery.
func waitDrained(t *testing.T, st *store.Store, name string) {
	t.Helper()
	deadline := time.Now().Add(waitFor)
	for {
		n, err := st.QueueSize(context.Background(), name)
		if err == nil && n == 0 {
			return
		}
		if time.Now().After(deadline) {
			t.Fatalf("%s: queue not drained: %d %v", name, n, err)
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// AC-4: items queued for a destination that is down are still there after the service restarts, and are
// delivered once the destination is back.
func TestQueueSurvivesRestart(t *testing.T) {
	dbPath := filepath.Join(t.TempDir(), "relay.db")
	backListener := listen(t)
	backAddr := backListener.Addr().String()
	_ = backListener.Close() // down for now
	endpoint := &url.URL{Scheme: "http", Host: backAddr}
	h := startRelay(t, dbPath, []config.Destination{destination("later", config.ProtocolGRPC, endpoint)})
	_, raw := traceRequest(t)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	h.stop()

	// The destination comes back on the same address, then the service starts again.
	again, err := net.Listen("tcp4", backAddr)
	if err != nil {
		t.Skipf("the port was taken meanwhile: %v", err)
	}
	_, got := startGRPCDestination(t, again)
	restarted := startRelay(t, dbPath, []config.Destination{destination("later", config.ProtocolGRPC, endpoint)})
	for i := 0; i < 2; i++ {
		if r := expect(t, got, "after restart"); !bytes.Equal(r.body, raw) {
			t.Fatalf("changed across the restart: %x", r.body)
		}
	}
	waitDrained(t, restarted.store, "later")
}

// The HTTP receiver refuses what is not an OTLP request of the signal, and stores nothing.
func TestHTTPReceiverRefusals(t *testing.T) {
	httpURL, _ := httpDestination(t)
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"), []config.Destination{
		destination("only", config.ProtocolHTTP, httpURL),
	})
	cases := []struct {
		path, contentType string
		body              []byte
		want              int
	}{
		{"/v1/traces", "text/plain", []byte("x"), http.StatusUnsupportedMediaType},
		{"/v1/traces", "application/json", []byte("not json"), http.StatusBadRequest},
		{"/v1/traces", "application/x-protobuf", []byte{0xff, 0xff, 0xff}, http.StatusBadRequest},
		{"/v1/traces", "application/x-protobuf", bytes.Repeat([]byte{0}, 2<<20), http.StatusRequestEntityTooLarge},
		{"/v1/profiles", "application/x-protobuf", nil, http.StatusNotFound},
	}
	for _, tc := range cases {
		resp, err := http.Post(h.httpURL+tc.path, tc.contentType, bytes.NewReader(tc.body))
		if err != nil {
			t.Fatal(err)
		}
		_ = resp.Body.Close()
		if resp.StatusCode != tc.want {
			t.Fatalf("%s %s: %d, want %d", tc.path, tc.contentType, resp.StatusCode, tc.want)
		}
	}
	if n, _ := h.store.QueueSize(context.Background(), "only"); n != 0 {
		t.Fatalf("stored %d refused items", n)
	}
}
