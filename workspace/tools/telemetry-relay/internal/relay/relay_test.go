package relay_test

import (
	"bytes"
	"context"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"sync"
	"sync/atomic"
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

// gate is a destination's address held for the whole test, so no other process can take it: while down, every
// connection is accepted and closed at once, a refusal for the exporter; once up, Accept hands connections to the
// server that serves it.
type gate struct {
	net.Listener
	up atomic.Bool
}

// downGate holds a free loopback port, down.
func downGate(t *testing.T) *gate {
	t.Helper()
	return &gate{Listener: listen(t)}
}

// Accept closes every connection while the gate is down and returns the first one once it is up.
func (g *gate) Accept() (net.Conn, error) {
	for {
		c, err := g.Listener.Accept()
		if err != nil || g.up.Load() {
			return c, err
		}
		_ = c.Close()
	}
}

// harness is a running relay with its receivers.
type harness struct {
	relay    *relay.Relay
	store    *store.Store
	grpcAddr string
	httpURL  string
	stop     func()
}

// fastRetry retries in milliseconds and keeps a refused item out of the dead letter for the whole test.
var fastRetry = config.Retry{Initial: 10 * time.Millisecond, Max: 50 * time.Millisecond, DeadLetterAfter: time.Hour}

func startRelay(t *testing.T, dbPath string, destinations []config.Destination) *harness {
	t.Helper()
	return startRelayWith(t, dbPath, destinations, fastRetry)
}

func startRelayWith(t *testing.T, dbPath string, destinations []config.Destination, retry config.Retry) *harness {
	t.Helper()
	st, err := store.Open(dbPath)
	if err != nil {
		t.Fatal(err)
	}
	exporters := map[string]exporter.Exporter{}
	for _, d := range destinations {
		e, err := exporter.New(d)
		if err != nil {
			t.Fatal(err)
		}
		exporters[d.Name] = e
	}
	r := relay.New(st, destinations, exporters, retry, quietLogger, time.Now)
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
	back := downGate(t) // down for now
	endpoint := &url.URL{Scheme: "http", Host: back.Addr().String()}
	h := startRelay(t, dbPath, []config.Destination{destination("later", config.ProtocolGRPC, endpoint)})
	_, raw := traceRequest(t)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	h.stop()

	// The destination comes back on the same address, then the service starts again.
	_, got := startGRPCDestination(t, back)
	back.up.Store(true)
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

// deadLetterRetry sends a refused item again for a short dead letter time.
func deadLetterRetry(after time.Duration) config.Retry {
	return config.Retry{Initial: 10 * time.Millisecond, Max: 50 * time.Millisecond, DeadLetterAfter: after}
}

// waitDeadLetter waits until the destination's dead letter holds want items and its queue is empty.
func waitDeadLetter(t *testing.T, st *store.Store, name string, want int) {
	t.Helper()
	deadline := time.Now().Add(waitFor)
	for {
		d, errD := st.DeadLetterSize(context.Background(), name)
		q, errQ := st.QueueSize(context.Background(), name)
		if errD == nil && errQ == nil && d == want && q == 0 {
			return
		}
		if time.Now().After(deadline) {
			t.Fatalf("%s: dead letter %d (want %d), queue %d: %v %v", name, d, want, q, errD, errQ)
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// AC-3, BR-5: with one destination refusing the connection and another accepting, the accepting one receives
// at once, and the refused items stay queued during the dead letter time, then enter the refusing one's dead
// letter.
func TestRefusedItemsEnterTheDeadLetterAfterTheTime(t *testing.T) {
	const after = time.Second
	httpURL, httpGot := httpDestination(t)
	h := startRelayWith(t, filepath.Join(t.TempDir(), "relay.db"), []config.Destination{
		destination("down", config.ProtocolGRPC, closedEndpoint(t)),
		destination("up", config.ProtocolHTTP, httpURL),
	}, deadLetterRetry(after))
	_, raw := traceRequest(t)
	start := time.Now()
	for i := 0; i < 3; i++ {
		post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	}
	for i := 0; i < 3; i++ {
		expect(t, httpGot, "the destination that is up")
	}
	if elapsed := time.Since(start); elapsed > after/2 {
		t.Fatalf("the destination that is up waited %s", elapsed)
	}
	// Still inside the dead letter time: the refused items wait in the queue.
	if d, _ := h.store.DeadLetterSize(context.Background(), "down"); d != 0 && time.Since(start) < after {
		t.Fatalf("dead letter before the time: %d", d)
	}
	if q, _ := h.store.QueueSize(context.Background(), "down"); q != 3 && time.Since(start) < after {
		t.Fatalf("queue before the time: %d", q)
	}
	waitDeadLetter(t, h.store, "down", 3)
	if elapsed := time.Since(start); elapsed < after {
		t.Fatalf("dead letter after %s, before the time %s", elapsed, after)
	}
	waitDrained(t, h.store, "up")
	if d, _ := h.store.DeadLetterSize(context.Background(), "up"); d != 0 {
		t.Fatalf("the destination that is up has a dead letter: %d", d)
	}
}

// BR-5: the dead letter time counts from the first refusal, not from the arrival: an item that waited in the
// queue longer than that time and is refused once is sent again, not parked.
func TestDeadLetterTimeCountsFromTheFirstRefusal(t *testing.T) {
	var calls int
	var mu sync.Mutex
	got := make(chan []byte, 4)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		calls++
		first := calls == 1
		mu.Unlock()
		if first {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		body, _ := io.ReadAll(r.Body)
		got <- body
	}))
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL)
	h := startRelayWith(t, filepath.Join(t.TempDir(), "relay.db"),
		[]config.Destination{destination("flaky", config.ProtocolHTTP, u)}, deadLetterRetry(200*time.Millisecond))
	_, raw := traceRequest(t)
	old := store.Item{Signal: otlp.Traces, Encoding: otlp.Protobuf, Payload: raw, ReceivedAt: time.Now().Add(-time.Hour)}
	if err := h.relay.Accept(context.Background(), old); err != nil {
		t.Fatal(err)
	}
	select {
	case body := <-got:
		if !bytes.Equal(body, raw) {
			t.Fatalf("changed: %x", body)
		}
	case <-time.After(waitFor):
		t.Fatal("the item refused once was not sent again")
	}
	waitDrained(t, h.store, "flaky")
	if d, _ := h.store.DeadLetterSize(context.Background(), "flaky"); d != 0 {
		t.Fatalf("parked after one refusal: %d", d)
	}
}

// AC-5, BR-5: once the destination is back, a replay delivers its dead letter and leaves it empty; a replay
// while the destination still refuses sends the items again for the whole dead letter time before they return.
func TestReplayDeliversTheDeadLetter(t *testing.T) {
	const after = 300 * time.Millisecond
	back := downGate(t) // down for now
	got := make(chan received, 4)
	srv := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		got <- received{signal: filepath.Base(r.URL.Path), body: body}
	}))
	_ = srv.Listener.Close()
	srv.Listener = back
	srv.Start()
	t.Cleanup(srv.Close)
	endpoint := &url.URL{Scheme: "http", Host: back.Addr().String()}
	h := startRelayWith(t, filepath.Join(t.TempDir(), "relay.db"),
		[]config.Destination{destination("back", config.ProtocolHTTP, endpoint)}, deadLetterRetry(after))
	_, raw := traceRequest(t)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	waitDeadLetter(t, h.store, "back", 2)

	// Still down: the replayed items wait in the queue for the dead letter time again, then return.
	replayedAt := time.Now()
	if n, err := h.relay.ReplayDeadLetter(context.Background(), "back"); err != nil || n != 2 {
		t.Fatalf("replayed %d %v, want 2", n, err)
	}
	time.Sleep(after / 3)
	if q, _ := h.store.QueueSize(context.Background(), "back"); q != 2 && time.Since(replayedAt) < after {
		t.Fatalf("replayed items left the queue before the time: %d queued", q)
	}
	waitDeadLetter(t, h.store, "back", 2)
	if elapsed := time.Since(replayedAt); elapsed < after {
		t.Fatalf("back in the dead letter after %s, before the time %s", elapsed, after)
	}

	// Back online: the replay delivers both.
	back.up.Store(true)
	n, err := h.relay.ReplayDeadLetter(context.Background(), "back")
	if err != nil || n != 2 {
		t.Fatalf("replayed %d %v, want 2", n, err)
	}
	if d, _ := h.store.DeadLetterSize(context.Background(), "back"); d != 0 {
		t.Fatalf("dead letter after replay: %d", d)
	}
	for i := 0; i < 2; i++ {
		if r := expect(t, got, "after replay"); r.signal != "traces" || !bytes.Equal(r.body, raw) {
			t.Fatalf("changed by the replay: %s %x", r.signal, r.body)
		}
	}
	waitDrained(t, h.store, "back")
	if d, _ := h.store.DeadLetterSize(context.Background(), "back"); d != 0 {
		t.Fatalf("dead letter after delivery: %d", d)
	}
}

// AC-5: a discard empties the dead letter and sends nothing, even with the destination back.
func TestDiscardSendsNothing(t *testing.T) {
	var (
		mu       sync.Mutex
		accepted int
		refusing = true
	)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		if refusing {
			w.WriteHeader(http.StatusInternalServerError)
			return
		}
		accepted++
	}))
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL)
	h := startRelayWith(t, filepath.Join(t.TempDir(), "relay.db"),
		[]config.Destination{destination("dropped", config.ProtocolHTTP, u)}, deadLetterRetry(100*time.Millisecond))
	_, raw := traceRequest(t)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	waitDeadLetter(t, h.store, "dropped", 1)
	mu.Lock()
	refusing = false
	mu.Unlock()

	n, err := h.relay.DiscardDeadLetter(context.Background(), "dropped")
	if err != nil || n != 1 {
		t.Fatalf("discarded %d %v, want 1", n, err)
	}
	waitDeadLetter(t, h.store, "dropped", 0)
	time.Sleep(200 * time.Millisecond) // the sender had time to send, had anything been queued
	mu.Lock()
	defer mu.Unlock()
	if accepted != 0 {
		t.Fatalf("the discard sent %d items", accepted)
	}
}

// Replay and discard refuse a destination that is not configured, and change nothing.
func TestDeadLetterOperationsRefuseUnknownDestination(t *testing.T) {
	httpURL, _ := httpDestination(t)
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"),
		[]config.Destination{destination("known", config.ProtocolHTTP, httpURL)})
	if _, err := h.relay.ReplayDeadLetter(context.Background(), "other"); !errors.Is(err, relay.ErrUnknownDestination) {
		t.Fatalf("replay: %v", err)
	}
	if _, err := h.relay.DiscardDeadLetter(context.Background(), "other"); !errors.Is(err, relay.ErrUnknownDestination) {
		t.Fatalf("discard: %v", err)
	}
	if _, err := h.relay.ClearQueue(context.Background(), "other"); !errors.Is(err, relay.ErrUnknownDestination) {
		t.Fatalf("clear queue: %v", err)
	}
}

// statusOf returns the status of one destination.
func statusOf(t *testing.T, r *relay.Relay, name string) relay.DestinationStatus {
	t.Helper()
	statuses, err := r.Status(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	for _, s := range statuses {
		if s.Name == name {
			return s
		}
	}
	t.Fatalf("no status for %s", name)
	return relay.DestinationStatus{}
}

// AC-6, BR-6: a refusing destination shows as refusing with its last error and a failed count that grows, the
// accepting one as ok with what it delivered; the status names the endpoint's host, never its path or headers.
func TestStatusReportsHealth(t *testing.T) {
	httpURL, httpGot := httpDestination(t)
	down := closedEndpoint(t)
	withPath := *httpURL
	withPath.Path = "/secret-path"
	okDest := destination("accepting", config.ProtocolHTTP, &withPath)
	okDest.Headers = map[string]string{"authorization": "Bearer hidden"}
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"), []config.Destination{
		okDest, destination("refusing", config.ProtocolHTTP, down),
	})
	_, raw := traceRequest(t)
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	expect(t, httpGot, "accepting")
	waitDrained(t, h.store, "accepting")

	first := waitStatus(t, h.relay, "refusing", func(s relay.DestinationStatus) bool { return s.Failed >= 1 })
	later := waitStatus(t, h.relay, "refusing", func(s relay.DestinationStatus) bool { return s.Failed > first.Failed })
	if later.State != relay.StateRefusing || later.LastError == "" || later.LastErrorAt.IsZero() || later.Queue != 1 {
		t.Fatalf("refusing status: %+v", later)
	}
	ok := statusOf(t, h.relay, "accepting")
	if ok.State != relay.StateOK || ok.Sent != 1 || ok.Failed != 0 || ok.LastError != "" {
		t.Fatalf("accepting status: %+v", ok)
	}
	if ok.Endpoint != httpURL.Host || ok.Protocol != config.ProtocolHTTP {
		t.Fatalf("endpoint %q protocol %q", ok.Endpoint, ok.Protocol)
	}
	if order, _ := h.relay.Status(context.Background()); order[0].Name != "accepting" || order[1].Name != "refusing" {
		t.Fatalf("not in the order of the file: %+v", order)
	}
}

// waitStatus waits until the destination's status meets the condition.
func waitStatus(t *testing.T, r *relay.Relay, name string, cond func(relay.DestinationStatus) bool) relay.DestinationStatus {
	t.Helper()
	deadline := time.Now().Add(waitFor)
	for {
		s := statusOf(t, r, name)
		if cond(s) {
			return s
		}
		if time.Now().After(deadline) {
			t.Fatalf("%s: status never met the condition: %+v", name, s)
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// BR-7: clearing the queue of a refusing destination, while its sender runs, empties it and keeps its dead letter;
// once the destination accepts again, the state goes back to ok and nothing cleared is sent.
func TestClearQueueWhileSending(t *testing.T) {
	var (
		mu       sync.Mutex
		accepted int
		refusing = true
	)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		if refusing {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		accepted++
	}))
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL)
	h := startRelay(t, filepath.Join(t.TempDir(), "relay.db"),
		[]config.Destination{destination("flaky", config.ProtocolHTTP, u)})
	_, raw := traceRequest(t)
	for i := 0; i < 3; i++ {
		post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	}
	waitStatus(t, h.relay, "flaky", func(s relay.DestinationStatus) bool { return s.State == relay.StateRefusing })
	if n, err := h.relay.ClearQueue(context.Background(), "flaky"); err != nil || n != 3 {
		t.Fatalf("cleared %d %v, want 3", n, err)
	}
	time.Sleep(100 * time.Millisecond) // an attempt in flight during the clear ends refused
	mu.Lock()
	refusing = false
	mu.Unlock()
	time.Sleep(200 * time.Millisecond) // the sender had time to send, had anything been left
	mu.Lock()
	got := accepted
	mu.Unlock()
	if got != 0 {
		t.Fatalf("the clear left %d items sent", got)
	}
	post(t, h.httpURL+"/v1/traces", "application/x-protobuf", raw)
	s := waitStatus(t, h.relay, "flaky", func(s relay.DestinationStatus) bool { return s.Sent == 1 })
	if s.State != relay.StateOK || s.LastError == "" {
		t.Fatalf("after a delivery: %+v", s)
	}
}
