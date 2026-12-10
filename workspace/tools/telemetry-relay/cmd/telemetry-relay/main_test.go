package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/netip"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"testing"
	"time"

	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/store"
)

const waitFor = 10 * time.Second

// fakeExporter is a destination that accepts everything, sends nothing anywhere and hands each item to the test.
type fakeExporter struct{ items chan store.Item }

func (e fakeExporter) Send(_ context.Context, item store.Item) error {
	select {
	case e.items <- item:
	default:
	}
	return nil
}

func (fakeExporter) Close() error { return nil }

// syncBuffer is the captured log of serve.
type syncBuffer struct {
	mu  sync.Mutex
	buf bytes.Buffer
}

func (b *syncBuffer) Write(p []byte) (int, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.Write(p)
}

func (b *syncBuffer) String() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.String()
}

// running is a serve started by startServe: its ports, the items its destination got, its log and its result.
type running struct {
	grpcPort, httpPort, uiPort int
	items                      chan store.Item
	log                        *syncBuffer
	result                     chan error
}

// freePort returns a loopback port nothing listens on now.
func freePort(t *testing.T) int {
	t.Helper()
	l, err := net.Listen("tcp4", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	port := l.Addr().(*net.TCPAddr).Port
	_ = l.Close()
	return port
}

// startServe runs serve on free loopback ports, a temporary state dir and a fake destination, with the allowed
// networks given. Ports taken between their choice and the listen are chosen again.
func startServe(t *testing.T, allowed ...netip.Prefix) running {
	t.Helper()
	for attempt := 0; attempt < 5; attempt++ {
		grpcPort, httpPort, port := freePort(t), freePort(t), freePort(t)
		stateDir := t.TempDir()
		st, err := store.Open(filepath.Join(stateDir, "relay.db"))
		if err != nil {
			t.Fatal(err)
		}
		t.Cleanup(func() { _ = st.Close() })
		cfg := config.Config{
			GRPCListen:      "127.0.0.1:" + strconv.Itoa(grpcPort),
			HTTPListen:      "127.0.0.1:" + strconv.Itoa(httpPort),
			AllowedNetworks: allowed,
			UIListen:        "127.0.0.1:" + strconv.Itoa(port),
			StateDir:        stateDir,
			MaxBodyBytes:    1 << 20,
			ShutdownTimeout: 2 * time.Second,
			Retry:           config.Retry{Initial: 10 * time.Millisecond, Max: 50 * time.Millisecond, DeadLetterAfter: time.Hour},
			Destinations: []config.Destination{{Name: "dest", Protocol: config.ProtocolHTTP,
				Endpoint: &url.URL{Scheme: "http", Host: "127.0.0.1:9"}, Timeout: time.Second}},
		}
		ctx, cancel := context.WithCancel(context.Background())
		t.Cleanup(cancel)
		result := make(chan error, 1)
		items := make(chan store.Item, 16)
		log := &syncBuffer{}
		go func() {
			result <- serve(ctx, cfg, st, map[string]exporter.Exporter{"dest": fakeExporter{items: items}},
				slog.New(slog.NewTextHandler(log, nil)))
		}()
		if waitListening(port, result) {
			return running{grpcPort: grpcPort, httpPort: httpPort, uiPort: port, items: items, log: log,
				result: result}
		}
		select {
		case err := <-result:
			if !errors.Is(err, syscall.EADDRINUSE) {
				t.Fatalf("serve did not start: %v", err)
			}
		case <-time.After(waitFor):
			t.Fatal("serve neither listened nor returned")
		}
	}
	t.Fatal("no free ports after 5 attempts")
	return running{}
}

// waitListening waits until the screen answers on the port, or serve returns first.
func waitListening(port int, result chan error) bool {
	deadline := time.Now().Add(waitFor)
	for time.Now().Before(deadline) {
		select {
		case err := <-result:
			result <- err // kept for the caller
			return false
		default:
		}
		conn, err := net.DialTimeout("tcp4", "127.0.0.1:"+strconv.Itoa(port), 100*time.Millisecond)
		if err == nil {
			_ = conn.Close()
			return true
		}
		time.Sleep(10 * time.Millisecond)
	}
	return false
}

// AC-7: the stop of the screen ends serve with a nil error, so the process exits 0 and the unit's
// Restart=on-failure does not start the service again.
func TestStopFromTheScreenEndsServeWithNoError(t *testing.T) {
	r := startServe(t)
	origin := "http://127.0.0.1:" + strconv.Itoa(r.uiPort)
	req, err := http.NewRequest(http.MethodPost, origin+"/api/service/stop", strings.NewReader(`{"confirm": true}`))
	if err != nil {
		t.Fatal(err)
	}
	req.Header.Set("Origin", origin)
	req.Header.Set("Content-Type", "application/json")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	_, _ = io.Copy(io.Discard, resp.Body)
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusAccepted {
		t.Fatalf("stop: %d, want 202", resp.StatusCode)
	}
	select {
	case err := <-r.result:
		if err != nil {
			t.Fatalf("serve returned %v after the stop, want nil", err)
		}
	case <-time.After(waitFor):
		t.Fatal("serve did not return after the stop")
	}
}

// expectItem waits for the item of the signal at the destination.
func expectItem(t *testing.T, items chan store.Item, signal otlp.Signal) {
	t.Helper()
	select {
	case item := <-items:
		if item.Signal != signal {
			t.Fatalf("item %s, want %s", item.Signal, signal)
		}
	case <-time.After(waitFor):
		t.Fatalf("%s: nothing reached the destination", signal)
	}
}

// exportGRPC sends a trace to the gRPC receiver over a real socket and waits for it at the destination.
func exportGRPC(t *testing.T, r running) {
	t.Helper()
	conn, err := grpc.NewClient("127.0.0.1:"+strconv.Itoa(r.grpcPort),
		grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = conn.Close() }()
	ctx, cancel := context.WithTimeout(context.Background(), waitFor)
	defer cancel()
	if _, err := collectortrace.NewTraceServiceClient(conn).Export(ctx,
		&collectortrace.ExportTraceServiceRequest{}); err != nil {
		t.Fatalf("gRPC export: %v", err)
	}
	expectItem(t, r.items, otlp.Traces)
}

// exportHTTP sends logs to the HTTP receiver over a real socket and waits for them at the destination.
func exportHTTP(t *testing.T, r running) {
	t.Helper()
	resp, err := http.Post("http://127.0.0.1:"+strconv.Itoa(r.httpPort)+"/v1/logs", "application/json",
		strings.NewReader(`{"resourceLogs": []}`))
	if err != nil {
		t.Fatal(err)
	}
	_, _ = io.Copy(io.Discard, resp.Body)
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("HTTP export: %d", resp.StatusCode)
	}
	expectItem(t, r.items, otlp.Logs)
}

// AC-4 (BR-2): with a list of networks, serve puts the check on both receivers and a connection it allows (this
// machine's, and one from 192.168.0.42, inside the list) is served end to end: the export answers and its item
// reaches the destination.
func TestServeWithAllowedNetworksServesAllowedConnections(t *testing.T) {
	listenerOf := spoofListens(t)
	r := startServe(t, netip.MustParsePrefix("192.168.0.0/24"))
	exportGRPC(t, r)
	exportHTTP(t, r)
	receivers := []struct {
		name   string
		port   int
		export func(*testing.T, running)
	}{
		{"grpc", r.grpcPort, exportGRPC},
		{"http", r.httpPort, exportHTTP},
	}
	for _, rc := range receivers {
		listener := listenerOf("127.0.0.1:" + strconv.Itoa(rc.port))
		listener.spoofNext("192.168.0.42:40000")
		// A new connection for the export, so it is the one that comes from 192.168.0.42.
		http.DefaultClient.CloseIdleConnections()
		rc.export(t, r)
		select {
		case served := <-listener.spoofed:
			if served.reads.Load() == 0 {
				t.Fatalf("%s: the connection from 192.168.0.42 was not read", rc.name)
			}
		default:
			t.Fatalf("%s: the export did not come through the connection from 192.168.0.42", rc.name)
		}
	}
	log := r.log.String()
	if !strings.Contains(log, "allowed_networks=[192.168.0.0/24]") || strings.Contains(log, "connection refused") {
		t.Fatalf("log:\n%s", log)
	}
}

// spoofedConn is an accepted connection that reports another remote address and records its reads and its close.
type spoofedConn struct {
	net.Conn
	remote net.Addr
	reads  atomic.Int32
	closed chan struct{}
	once   sync.Once
}

func (c *spoofedConn) Read(p []byte) (int, error) {
	c.reads.Add(1)
	return c.Conn.Read(p)
}

func (c *spoofedConn) Close() error {
	c.once.Do(func() { close(c.closed) })
	return c.Conn.Close()
}

func (c *spoofedConn) RemoteAddr() net.Addr { return c.remote }

// spoofListener is a real listener whose next accepted connection can be made to come from another address, as if
// another machine had connected; it hands that connection to the test.
type spoofListener struct {
	net.Listener
	mu      sync.Mutex
	next    net.Addr
	spoofed chan *spoofedConn
}

// spoofNext makes the next accepted connection report remote.
func (l *spoofListener) spoofNext(remote string) {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.next = net.TCPAddrFromAddrPort(netip.MustParseAddrPort(remote))
}

func (l *spoofListener) Accept() (net.Conn, error) {
	conn, err := l.Listener.Accept()
	if err != nil {
		return nil, err
	}
	l.mu.Lock()
	remote := l.next
	l.next = nil
	l.mu.Unlock()
	if remote == nil {
		return conn, nil
	}
	spoofed := &spoofedConn{Conn: conn, remote: remote, closed: make(chan struct{})}
	l.spoofed <- spoofed
	return spoofed, nil
}

// spoofListens puts serve's listens on real loopback sockets that can spoof the remote address of a connection,
// and returns the listener of an address.
func spoofListens(t *testing.T) func(address string) *spoofListener {
	t.Helper()
	var mu sync.Mutex
	listeners := map[string]*spoofListener{}
	original := listen
	listen = func(address string) (net.Listener, error) {
		l, err := original(address)
		if err != nil {
			return nil, err
		}
		spoof := &spoofListener{Listener: l, spoofed: make(chan *spoofedConn, 1)}
		mu.Lock()
		listeners[address] = spoof
		mu.Unlock()
		return spoof, nil
	}
	t.Cleanup(func() { listen = original })
	return func(address string) *spoofListener {
		mu.Lock()
		defer mu.Unlock()
		if listeners[address] == nil {
			t.Fatalf("serve did not listen on %s", address)
		}
		return listeners[address]
	}
}

// AC-5 (BR-2): serve puts the check on both receivers: a connection from 10.0.0.5, outside the list, is closed
// with nothing read, nothing reaches the destination and the log names it; an allowed one is served after it.
func TestServeRefusesConnectionsOutsideAllowedNetworks(t *testing.T) {
	listenerOf := spoofListens(t)
	r := startServe(t, netip.MustParsePrefix("192.168.0.0/24"))
	receivers := []struct {
		name    string
		port    int
		request string
		export  func(*testing.T, running)
	}{
		{"grpc", r.grpcPort, "PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n", exportGRPC},
		{"http", r.httpPort, "POST /v1/logs HTTP/1.1\r\nHost: relay\r\nContent-Type: application/json\r\n" +
			"Content-Length: 2\r\n\r\n{}", exportHTTP},
	}
	for _, rc := range receivers {
		address := "127.0.0.1:" + strconv.Itoa(rc.port)
		listener := listenerOf(address)
		listener.spoofNext("10.0.0.5:40000")
		client, err := net.DialTimeout("tcp4", address, waitFor)
		if err != nil {
			t.Fatal(err)
		}
		_, _ = client.Write([]byte(rc.request))
		var refused *spoofedConn
		select {
		case refused = <-listener.spoofed:
		case <-time.After(waitFor):
			t.Fatalf("%s: the connection was not accepted", rc.name)
		}
		if !closedUnread(refused) {
			t.Fatalf("%s: a connection from 10.0.0.5 was not closed before a read (%d reads)", rc.name,
				refused.reads.Load())
		}
		_ = client.Close()
		if !waitLog(r.log, "level=WARN msg=\"connection refused: address not in RELAY_ALLOWED_NETWORKS\" receiver="+
			rc.name+" remote=10.0.0.5:40000") {
			t.Fatalf("%s: the log does not name the refusal:\n%s", rc.name, r.log)
		}
		rc.export(t, r)
		select {
		case item := <-r.items:
			t.Fatalf("%s: an item of the refused connection reached the destination: %s", rc.name, item.Signal)
		default:
		}
	}
}

// closedUnread waits until the server closes the connection, and fails at once on a read.
func closedUnread(conn *spoofedConn) bool {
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

// waitLog waits until the log holds text.
func waitLog(log *syncBuffer, text string) bool {
	for deadline := time.Now().Add(waitFor); time.Now().Before(deadline); time.Sleep(5 * time.Millisecond) {
		if strings.Contains(log.String(), text) {
			return true
		}
	}
	return false
}

// recordingRunner answers like the service manager would, and records the calls.
type recordingRunner struct {
	mu    sync.Mutex
	out   string
	err   error
	calls []string
}

func (f *recordingRunner) run(_ context.Context, args ...string) (string, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.calls = append(f.calls, strings.Join(args, " "))
	return f.out, f.err
}

func (f *recordingRunner) recorded() string {
	f.mu.Lock()
	defer f.mu.Unlock()
	return strings.Join(f.calls, ";")
}

// AC-12 (BR-13): on macOS the screen gets the launchd control, a stop that unloads the LaunchAgent and then ends the
// service (also when launchctl fails), and the bootstrap start command; elsewhere the systemd control of the unit, a
// stop that only ends the service, and systemctl's start command.
func TestServiceControls(t *testing.T) {
	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	for _, failing := range []bool{false, true} {
		f := &recordingRunner{}
		if failing {
			f.err = errors.New("Boot-out failed: 3: No such process")
		}
		cancelled := make(chan struct{})
		c := serviceControls("darwin", 501, f.run, func() { close(cancelled) }, logger)
		if c.startCommand != "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist" {
			t.Fatalf("darwin start command: %q", c.startCommand)
		}
		c.stop()
		select {
		case <-cancelled:
		case <-time.After(5 * time.Second):
			t.Fatalf("darwin, failing %v: the stop did not end the service", failing)
		}
		if got := f.recorded(); got != "bootout gui/501/com.aiworkspace.telemetry-relay" {
			t.Fatalf("darwin stop calls: %q", got)
		}
		if err := c.autostart.SetEnabled(context.Background(), false); (err != nil) != failing {
			t.Fatalf("darwin autostart: %v", err)
		}
		if got := f.recorded(); !strings.HasSuffix(got, ";disable gui/501/com.aiworkspace.telemetry-relay") {
			t.Fatalf("darwin autostart calls: %q", got)
		}
	}

	f := &recordingRunner{}
	cancelled := false
	c := serviceControls("linux", 1000, f.run, func() { cancelled = true }, logger)
	c.stop()
	if !cancelled || f.recorded() != "" {
		t.Fatalf("linux stop: cancelled %v, calls %q", cancelled, f.recorded())
	}
	if c.startCommand != "systemctl --user start telemetry-relay" {
		t.Fatalf("linux start command: %q", c.startCommand)
	}
	if err := c.autostart.SetEnabled(context.Background(), true); err != nil ||
		f.recorded() != "enable telemetry-relay.service" {
		t.Fatalf("linux autostart: %v %q", err, f.recorded())
	}
}

// postStop asks the screen of r to stop the service, as its page does, and waits for serve to return nil.
func postStop(t *testing.T, r running) {
	t.Helper()
	origin := "http://127.0.0.1:" + strconv.Itoa(r.uiPort)
	req, err := http.NewRequest(http.MethodPost, origin+"/api/service/stop", strings.NewReader(`{"confirm": true}`))
	if err != nil {
		t.Fatal(err)
	}
	req.Header.Set("Origin", origin)
	req.Header.Set("Content-Type", "application/json")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	_, _ = io.Copy(io.Discard, resp.Body)
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusAccepted {
		t.Fatalf("stop: %d, want 202", resp.StatusCode)
	}
	select {
	case err := <-r.result:
		if err != nil {
			t.Fatalf("serve returned %v after the stop, want nil", err)
		}
	case <-time.After(waitFor):
		t.Fatal("serve did not return after the stop")
	}
}

// AC-12 (BR-13): serve gives the screen the controls of the system it runs on: its status answers their start at
// login and start command, and its stop runs launchctl bootout on macOS and no command on Linux, then ends serve.
func TestServeDrivesTheServiceManagerOfTheSystem(t *testing.T) {
	savedGOOS, savedRun := goos, runManager
	t.Cleanup(func() { goos, runManager = savedGOOS, savedRun })
	uid := os.Getuid()
	cases := []struct {
		goos, startCommand, calls string
	}{
		{"linux", "systemctl --user start telemetry-relay", "is-enabled telemetry-relay.service"},
		{"darwin", "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist",
			"print-disabled gui/" + strconv.Itoa(uid) + ";bootout gui/" + strconv.Itoa(uid) +
				"/com.aiworkspace.telemetry-relay"},
	}
	for _, c := range cases {
		f := &recordingRunner{out: "enabled\n"}
		goos, runManager = c.goos, f.run
		r := startServe(t)
		resp, err := http.Get("http://127.0.0.1:" + strconv.Itoa(r.uiPort) + "/api/status")
		if err != nil {
			t.Fatal(err)
		}
		raw, _ := io.ReadAll(resp.Body)
		_ = resp.Body.Close()
		var status struct {
			Service struct {
				StartsAtLogin string `json:"startsAtLogin"`
				StartCommand  string `json:"startCommand"`
			} `json:"service"`
		}
		if err := json.Unmarshal(raw, &status); err != nil {
			t.Fatalf("%s: %v %s", c.goos, err, raw)
		}
		if status.Service.StartCommand != c.startCommand || status.Service.StartsAtLogin != "on" {
			t.Fatalf("%s: status %+v", c.goos, status.Service)
		}
		postStop(t, r)
		deadline := time.Now().Add(waitFor)
		for f.recorded() != c.calls && time.Now().Before(deadline) {
			time.Sleep(10 * time.Millisecond)
		}
		if got := f.recorded(); got != c.calls {
			t.Fatalf("%s: calls %q, want %q", c.goos, got, c.calls)
		}
	}
}

// BR-13: the stop on macOS never holds the stop request: it returns while launchctl bootout still runs, and ends the
// service once bootout answers.
func TestLaunchdStopDoesNotHoldTheRequest(t *testing.T) {
	release := make(chan struct{})
	blocking := func(_ context.Context, _ ...string) (string, error) {
		<-release
		return "", nil
	}
	cancelled := make(chan struct{})
	c := serviceControls("darwin", 501, blocking, func() { close(cancelled) },
		slog.New(slog.NewTextHandler(io.Discard, nil)))
	returned := make(chan struct{})
	go func() { c.stop(); close(returned) }()
	select {
	case <-returned:
	case <-time.After(time.Second):
		close(release)
		t.Fatal("the stop waited for launchctl bootout")
	}
	select {
	case <-cancelled:
		t.Fatal("the service ended before launchctl bootout answered")
	default:
	}
	close(release)
	select {
	case <-cancelled:
	case <-time.After(waitFor):
		t.Fatal("the service did not end after launchctl bootout")
	}
}
