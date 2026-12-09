package receiver

import (
	"bytes"
	"context"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/netip"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	tracepb "go.opentelemetry.io/proto/otlp/trace/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/protobuf/proto"

	"telemetry-relay/internal/store"
)

const waitFor = 10 * time.Second

// countingAcceptor stores nothing and counts the items handed to the relay.
type countingAcceptor struct{ items atomic.Int32 }

func (a *countingAcceptor) Accept(context.Context, store.Item) error {
	a.items.Add(1)
	return nil
}

// syncBuffer is the captured log, written by the servers' goroutines.
type syncBuffer struct {
	mu  sync.Mutex
	buf bytes.Buffer
}

func (b *syncBuffer) Write(p []byte) (int, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.Write(p)
}

// waitFor waits until the log holds text.
func (b *syncBuffer) waitFor(text string) bool {
	for deadline := time.Now().Add(waitFor); time.Now().Before(deadline); time.Sleep(5 * time.Millisecond) {
		if strings.Contains(b.String(), text) {
			return true
		}
	}
	return false
}

func (b *syncBuffer) String() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.String()
}

// recordingConn is the server end of an in-memory connection that comes from a given remote address and records
// its reads and its close.
type recordingConn struct {
	net.Conn
	remote    net.Addr
	reads     atomic.Int32
	closed    chan struct{}
	closeOnce sync.Once
}

func (c *recordingConn) Read(p []byte) (int, error) {
	c.reads.Add(1)
	return c.Conn.Read(p)
}

func (c *recordingConn) Close() error {
	c.closeOnce.Do(func() { close(c.closed) })
	return c.Conn.Close()
}

func (c *recordingConn) RemoteAddr() net.Addr { return c.remote }

// fakeListener hands the server the connections dial makes, as if each came from its remote address.
type fakeListener struct {
	conns chan net.Conn
	done  chan struct{}
	once  sync.Once
}

func newFakeListener() *fakeListener {
	return &fakeListener{conns: make(chan net.Conn), done: make(chan struct{})}
}

func (l *fakeListener) Accept() (net.Conn, error) {
	select {
	case conn := <-l.conns:
		return conn, nil
	case <-l.done:
		return nil, net.ErrClosed
	}
}

func (l *fakeListener) Close() error {
	l.once.Do(func() { close(l.done) })
	return nil
}

func (l *fakeListener) Addr() net.Addr { return &net.TCPAddr{IP: net.IPv4zero, Port: 24317} }

// dial opens a connection from remote to the server and returns the client end and the server end.
func (l *fakeListener) dial(remote string) (net.Conn, *recordingConn, error) {
	client, server := net.Pipe()
	conn := &recordingConn{Conn: server, remote: net.TCPAddrFromAddrPort(netip.MustParseAddrPort(remote)),
		closed: make(chan struct{})}
	select {
	case l.conns <- conn:
		return client, conn, nil
	case <-time.After(waitFor):
		_ = client.Close()
		_ = server.Close()
		return nil, nil, fmt.Errorf("%s: the server accepted nothing", remote)
	}
}

// closedUnread waits until the server closes the connection, and fails at once on a read.
func closedUnread(conn *recordingConn) bool {
	for deadline := time.Now().Add(waitFor); time.Now().Before(deadline); time.Sleep(time.Millisecond) {
		if conn.reads.Load() != 0 {
			return false
		}
		select {
		case <-conn.closed:
			return conn.reads.Load() == 0
		default:
		}
	}
	return false
}

// testReceiver is one receiver served on a restricted fake listener, with a way to export from a remote address.
type testReceiver struct {
	listener *fakeListener
	acceptor *countingAcceptor
	log      *syncBuffer
	export   func(t *testing.T, remote string) error
}

// traceExport is a small OTLP trace request.
func traceExport() *collectortrace.ExportTraceServiceRequest {
	return &collectortrace.ExportTraceServiceRequest{ResourceSpans: []*tracepb.ResourceSpans{{
		ScopeSpans: []*tracepb.ScopeSpans{{Spans: []*tracepb.Span{{
			TraceId: bytes.Repeat([]byte{1}, 16), SpanId: bytes.Repeat([]byte{2}, 8), Name: "tool_use",
		}}}},
	}}}
}

// startReceiver serves the gRPC or the HTTP receiver, as serve does, on a listener restricted to the networks.
func startReceiver(t *testing.T, name string, networks []netip.Prefix) *testReceiver {
	t.Helper()
	r := &testReceiver{listener: newFakeListener(), acceptor: &countingAcceptor{}, log: &syncBuffer{}}
	logger := slog.New(slog.NewTextHandler(r.log, nil))
	restricted := Restrict(r.listener, name, networks, logger)
	switch name {
	case "grpc":
		server := NewGRPCServer(r.acceptor, 1<<20, logger)
		go func() { _ = server.Serve(restricted) }()
		t.Cleanup(server.Stop)
		r.export = func(t *testing.T, remote string) error {
			conn, err := grpc.NewClient("passthrough:///relay",
				grpc.WithTransportCredentials(insecure.NewCredentials()),
				grpc.WithContextDialer(func(context.Context, string) (net.Conn, error) {
					client, _, err := r.listener.dial(remote)
					return client, err
				}))
			if err != nil {
				t.Fatal(err)
			}
			defer func() { _ = conn.Close() }()
			ctx, cancel := context.WithTimeout(context.Background(), waitFor)
			defer cancel()
			_, err = collectortrace.NewTraceServiceClient(conn).Export(ctx, traceExport())
			return err
		}
	case "http":
		server := &http.Server{Handler: NewHTTPHandler(r.acceptor, 1<<20, logger), ReadHeaderTimeout: waitFor}
		go func() { _ = server.Serve(restricted) }()
		t.Cleanup(func() { _ = server.Close() })
		r.export = func(t *testing.T, remote string) error {
			transport := &http.Transport{DialContext: func(context.Context, string, string) (net.Conn, error) {
				client, _, err := r.listener.dial(remote)
				return client, err
			}}
			defer transport.CloseIdleConnections()
			body, err := proto.Marshal(traceExport())
			if err != nil {
				t.Fatal(err)
			}
			resp, err := (&http.Client{Transport: transport, Timeout: waitFor}).Post("http://relay/v1/traces",
				"application/x-protobuf", bytes.NewReader(body))
			if err != nil {
				return err
			}
			_, _ = io.Copy(io.Discard, resp.Body)
			_ = resp.Body.Close()
			if resp.StatusCode != http.StatusOK {
				t.Fatalf("POST from %s: %d", remote, resp.StatusCode)
			}
			return nil
		}
	}
	return r
}

var lan = []netip.Prefix{netip.MustParsePrefix("192.168.0.0/24")}

// AC-4 (BR-2): with the list 192.168.0.0/24, a connection from this machine or from the listed network reaches
// each receiver and its export is served.
func TestAllowedConnectionsAreServed(t *testing.T) {
	for _, name := range []string{"grpc", "http"} {
		t.Run(name, func(t *testing.T) {
			r := startReceiver(t, name, lan)
			for i, remote := range []string{"127.0.0.1:40000", "192.168.0.42:40000"} {
				if err := r.export(t, remote); err != nil {
					t.Fatalf("export from %s: %v", remote, err)
				}
				if got := r.acceptor.items.Load(); got != int32(i+1) {
					t.Fatalf("after %s: %d items, want %d", remote, got, i+1)
				}
			}
			if strings.Contains(r.log.String(), "connection refused") {
				t.Fatalf("an allowed connection was refused:\n%s", r.log)
			}
		})
	}
}

// AC-5 (BR-2): with the list 192.168.0.0/24, a connection from outside it is closed on entry with no byte read and
// nothing queued, the log names the receiver and the refused address, and the receiver goes on serving.
func TestRefusedConnectionsAreClosedUnread(t *testing.T) {
	for _, name := range []string{"grpc", "http"} {
		t.Run(name, func(t *testing.T) {
			r := startReceiver(t, name, lan)
			for _, remote := range []string{"192.168.1.42:40001", "10.0.0.5:40002"} {
				client, conn, err := r.listener.dial(remote)
				if err != nil {
					t.Fatal(err)
				}
				t.Cleanup(func() { _ = client.Close() })
				// The source sends at once and reads what comes back; the pipe hands nothing over unless the
				// server reads.
				go func() { _, _ = client.Write([]byte("POST /v1/traces HTTP/1.1\r\nHost: relay\r\n\r\n")) }()
				go func() { _, _ = io.Copy(io.Discard, client) }()
				if !closedUnread(conn) {
					t.Fatalf("%s: not closed before a read (%d reads)", remote, conn.reads.Load())
				}
				// The line is written right after the close.
				want := "level=WARN msg=\"connection refused: address not in RELAY_ALLOWED_NETWORKS\" receiver=" +
					name + " remote=" + remote
				if !r.log.waitFor(want) {
					t.Fatalf("%s: the log does not name the refusal:\n%s", remote, r.log)
				}
			}
			if err := r.export(t, "192.168.0.42:40003"); err != nil {
				t.Fatalf("export after the refusals: %v", err)
			}
			if got := r.acceptor.items.Load(); got != 1 {
				t.Fatalf("%d items queued, want only the allowed one", got)
			}
		})
	}
}

// With no list only loopback addresses pass; an IPv4-mapped address counts as IPv4, and an unreadable address
// is refused.
func TestRestrictAddresses(t *testing.T) {
	cases := []struct {
		remote  net.Addr
		allowed []netip.Prefix
		want    bool
	}{
		{&net.TCPAddr{IP: net.ParseIP("127.0.0.1"), Port: 1}, nil, true},
		{&net.TCPAddr{IP: net.ParseIP("127.5.6.7"), Port: 1}, nil, true},
		{&net.TCPAddr{IP: net.ParseIP("::1"), Port: 1}, nil, true},
		{&net.TCPAddr{IP: net.ParseIP("192.168.0.42"), Port: 1}, nil, false},
		{&net.TCPAddr{IP: net.ParseIP("::ffff:192.168.0.42"), Port: 1}, lan, true},
		{&net.TCPAddr{IP: net.ParseIP("192.168.0.255"), Port: 1}, lan, true},
		{&net.TCPAddr{IP: net.ParseIP("192.168.1.0"), Port: 1}, lan, false},
		{&net.TCPAddr{IP: net.ParseIP("fd00::5"), Port: 1}, []netip.Prefix{netip.MustParsePrefix("fd00::/8")}, true},
		{&net.TCPAddr{Port: 1}, lan, false},
		{&net.UnixAddr{Name: "/tmp/x", Net: "unix"}, lan, false},
		{nil, lan, false},
	}
	for _, tc := range cases {
		l := &restrictedListener{allowed: tc.allowed}
		if got := l.allows(tc.remote); got != tc.want {
			t.Errorf("%v with %v: %v, want %v", tc.remote, tc.allowed, got, tc.want)
		}
	}
}
