package screen_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/relay"
	"telemetry-relay/internal/screen"
	"telemetry-relay/internal/store"
)

const waitFor = 5 * time.Second

var quietLogger = slog.New(slog.NewTextHandler(io.Discard, nil))

// fakeExporter is a destination that refuses while refusing is set, and counts what it accepted.
type fakeExporter struct {
	refusing atomic.Bool
	accepted atomic.Int64
}

func (f *fakeExporter) Send(context.Context, store.Item) error {
	if f.refusing.Load() {
		return errors.New("dial tcp 127.0.0.1:9: connect: connection refused")
	}
	f.accepted.Add(1)
	return nil
}

func (f *fakeExporter) Close() error { return nil }

// fakeAutostart records the start at login instead of calling systemd.
type fakeAutostart struct {
	mu      sync.Mutex
	enabled bool
	err     error
	calls   []bool
}

func (f *fakeAutostart) Enabled(context.Context) (bool, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	return f.enabled, f.err
}

func (f *fakeAutostart) SetEnabled(_ context.Context, enabled bool) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.err != nil {
		return f.err
	}
	f.calls = append(f.calls, enabled)
	f.enabled = enabled
	return nil
}

// harness is a relay with one destination, "dest", behind the screen.
type harness struct {
	relay     *relay.Relay
	store     *store.Store
	exporter  *fakeExporter
	autostart *fakeAutostart
	stopped   chan struct{}
	url       string
	port      int
}

// start runs the relay with the retry given and serves the screen on a free loopback port.
func start(t *testing.T, retry config.Retry) *harness {
	t.Helper()
	st, err := store.Open(filepath.Join(t.TempDir(), "relay.db"))
	if err != nil {
		t.Fatal(err)
	}
	fake := &fakeExporter{}
	endpoint := &url.URL{Scheme: "https", Host: "otlp.example.com:4318", Path: "/private"}
	destinations := []config.Destination{{Name: "dest", Protocol: config.ProtocolHTTP, Endpoint: endpoint,
		Headers: map[string]string{"authorization": "Bearer hidden-token"}}}
	r := relay.New(st, destinations, map[string]exporter.Exporter{"dest": fake}, retry, quietLogger, time.Now)
	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() { r.Run(ctx); close(done) }()

	h := &harness{relay: r, store: st, exporter: fake, autostart: &fakeAutostart{enabled: true},
		stopped: make(chan struct{})}
	var once sync.Once
	srv := httptest.NewUnstartedServer(nil)
	h.port = srv.Listener.Addr().(*net.TCPAddr).Port
	srv.Config.Handler = screen.New(screen.Options{
		Relay: r, Autostart: h.autostart, Port: h.port, Logger: quietLogger,
		Stop:         func() { once.Do(func() { close(h.stopped) }) },
		StartCommand: "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist",
	})
	srv.Start()
	h.url = srv.URL
	t.Cleanup(func() {
		srv.Close()
		cancel()
		<-done
		_ = st.Close()
	})
	return h
}

// fastRetry keeps a refused item out of the dead letter for the whole test.
var fastRetry = config.Retry{Initial: 10 * time.Millisecond, Max: 50 * time.Millisecond, DeadLetterAfter: time.Hour}

// origin is the screen's own origin, the only one allowed to act.
func (h *harness) origin() string {
	return "http://127.0.0.1:" + strconv.Itoa(h.port)
}

// request sends a request to the screen with the headers its own page would send, changed by edit.
func (h *harness) request(t *testing.T, method, path, body string, edit func(*http.Request)) (int, map[string]any,
	http.Header) {
	t.Helper()
	req, err := http.NewRequest(method, h.url+path, strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	if method == http.MethodPost {
		req.Header.Set("Origin", h.origin())
		req.Header.Set("Content-Type", "application/json")
	}
	if edit != nil {
		edit(req)
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = resp.Body.Close() }()
	raw, _ := io.ReadAll(resp.Body)
	var data map[string]any
	_ = json.Unmarshal(raw, &data)
	return resp.StatusCode, data, resp.Header
}

// post sends an action as the screen's own page would.
func (h *harness) post(t *testing.T, path, body string) (int, map[string]any) {
	t.Helper()
	status, data, _ := h.request(t, http.MethodPost, path, body, nil)
	return status, data
}

// statusResponse mirrors GET /api/status.
type statusResponse struct {
	Service struct {
		Running       bool   `json:"running"`
		StartsAtLogin string `json:"startsAtLogin"`
		StartCommand  string `json:"startCommand"`
	} `json:"service"`
	Destinations []map[string]any `json:"destinations"`
}

// status reads GET /api/status.
func (h *harness) status(t *testing.T) statusResponse {
	t.Helper()
	resp, err := http.Get(h.url + "/api/status")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = resp.Body.Close() }()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("status: %d", resp.StatusCode)
	}
	var s statusResponse
	if err := json.NewDecoder(resp.Body).Decode(&s); err != nil {
		t.Fatal(err)
	}
	return s
}

// waitStatus polls the status, like the page, until the destination meets the condition.
func (h *harness) waitStatus(t *testing.T, cond func(map[string]any) bool) map[string]any {
	t.Helper()
	deadline := time.Now().Add(waitFor)
	for {
		d := h.status(t).Destinations[0]
		if cond(d) {
			return d
		}
		if time.Now().After(deadline) {
			t.Fatalf("status never met the condition: %v", d)
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// accept stores n items for the destination, as the receiver would.
func (h *harness) accept(t *testing.T, n int) {
	t.Helper()
	for i := 0; i < n; i++ {
		item := store.Item{Signal: otlp.Traces, Encoding: otlp.Protobuf, Payload: []byte("item")}
		if err := h.relay.Accept(context.Background(), item); err != nil {
			t.Fatal(err)
		}
	}
}

// deadLetter puts n items straight into the dead letter of the destination. They are queued with no wake and an
// old received time, while the destination refuses, so the running sender never delivers them first.
func (h *harness) deadLetter(t *testing.T, n int) {
	t.Helper()
	ctx := context.Background()
	wasRefusing := h.exporter.refusing.Swap(true)
	defer h.exporter.refusing.Store(wasRefusing)
	for i := 0; i < n; i++ {
		item := store.Item{Signal: otlp.Traces, Encoding: otlp.Protobuf, Payload: []byte("dead"),
			ReceivedAt: time.UnixMilli(1000)}
		if err := h.store.Enqueue(ctx, []string{"dest"}, item); err != nil {
			t.Fatal(err)
		}
	}
	moved, err := h.store.MoveToDeadLetter(ctx, "dest", time.UnixMilli(1000), time.Now(), "refused")
	if err != nil || moved != n {
		t.Fatalf("moved %d %v, want %d", moved, err, n)
	}
}

// sizes returns the queue and dead letter of the destination.
func (h *harness) sizes(t *testing.T) (queue, deadLetter int) {
	t.Helper()
	ctx := context.Background()
	q, err := h.store.QueueSize(ctx, "dest")
	if err != nil {
		t.Fatal(err)
	}
	d, err := h.store.DeadLetterSize(ctx, "dest")
	if err != nil {
		t.Fatal(err)
	}
	return q, d
}

func number(v any) int {
	f, _ := v.(float64)
	return int(f)
}

// AC-6, BR-6: a refusing destination shows as refusing, with its last error, its failed count growing, and its
// queue; the status names the endpoint's host and never its path or headers.
func TestStatusShowsARefusingDestination(t *testing.T) {
	h := start(t, fastRetry)
	h.exporter.refusing.Store(true)
	h.accept(t, 1)
	first := h.waitStatus(t, func(d map[string]any) bool { return number(d["failed"]) >= 1 })
	later := h.waitStatus(t, func(d map[string]any) bool { return number(d["failed"]) > number(first["failed"]) })
	if later["state"] != "refusing" || !strings.Contains(later["lastError"].(string), "connection refused") ||
		later["lastErrorAt"] == nil || number(later["queue"]) != 1 || number(later["deadLetter"]) != 0 ||
		number(later["sent"]) != 0 {
		t.Fatalf("refusing destination: %v", later)
	}
	if later["endpoint"] != "otlp.example.com:4318" || later["protocol"] != "http" {
		t.Fatalf("endpoint %v protocol %v", later["endpoint"], later["protocol"])
	}
	raw, _ := json.Marshal(later)
	if bytes.Contains(raw, []byte("hidden-token")) || bytes.Contains(raw, []byte("/private")) ||
		bytes.Contains(raw, []byte("item")) {
		t.Fatalf("the status shows a header, the path or the telemetry: %s", raw)
	}
	s := h.status(t)
	if !s.Service.Running || s.Service.StartsAtLogin != "on" ||
		s.Service.StartCommand != "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist" {
		t.Fatalf("service: %+v", s.Service)
	}

	// Back: the item is delivered, the state is ok again and the last error stays.
	h.exporter.refusing.Store(false)
	ok := h.waitStatus(t, func(d map[string]any) bool { return number(d["sent"]) == 1 })
	if ok["state"] != "ok" || number(ok["queue"]) != 0 || ok["lastError"] == nil {
		t.Fatalf("after delivery: %v", ok)
	}
}

// AC-5, BR-7: a replay delivers the dead letter and empties it; a discard and a clear without the confirmation are
// refused and change nothing; with it, the discard empties the dead letter and sends nothing.
func TestDeadLetterActions(t *testing.T) {
	h := start(t, fastRetry)
	h.deadLetter(t, 2)
	// The status reads the dead letter of the store, apart from the queue.
	if d := h.status(t).Destinations[0]; number(d["deadLetter"]) != 2 || number(d["queue"]) != 0 {
		t.Fatalf("status with 2 items in the dead letter: %v", d)
	}

	for _, path := range []string{"/api/destinations/dest/discard", "/api/destinations/dest/clear-queue"} {
		for _, body := range []string{"", "{}", `{"confirm": false}`} {
			if status, _ := h.post(t, path, body); status != http.StatusBadRequest {
				t.Fatalf("%s %q: %d, want 400", path, body, status)
			}
		}
	}
	if _, d := h.sizes(t); d != 2 {
		t.Fatalf("dead letter after the refused discards: %d", d)
	}

	status, data := h.post(t, "/api/destinations/dest/replay", "{}")
	if status != http.StatusOK || data["message"] != "dest: 2 items replayed" {
		t.Fatalf("replay: %d %v", status, data)
	}
	h.waitStatus(t, func(d map[string]any) bool { return number(d["sent"]) == 2 && number(d["queue"]) == 0 })
	if _, d := h.sizes(t); d != 0 || h.exporter.accepted.Load() != 2 {
		t.Fatalf("after the replay: dead letter %d, delivered %d", d, h.exporter.accepted.Load())
	}
	if d := h.status(t).Destinations[0]; number(d["deadLetter"]) != 0 {
		t.Fatalf("status after the replay: %v", d)
	}

	h.deadLetter(t, 1)
	status, data = h.post(t, "/api/destinations/dest/discard", `{"confirm": true}`)
	if status != http.StatusOK || data["message"] != "dest: 1 item discarded" {
		t.Fatalf("discard: %d %v", status, data)
	}
	time.Sleep(100 * time.Millisecond) // the sender had time to send, had anything been queued
	if q, d := h.sizes(t); q != 0 || d != 0 || h.exporter.accepted.Load() != 2 {
		t.Fatalf("after the discard: queue %d, dead letter %d, delivered %d", q, d, h.exporter.accepted.Load())
	}
}

// BR-7: clearing the queue, confirmed, deletes what waits and sends nothing; the dead letter stays.
func TestClearQueue(t *testing.T) {
	h := start(t, fastRetry)
	h.exporter.refusing.Store(true)
	h.deadLetter(t, 1)
	h.accept(t, 3)
	h.waitStatus(t, func(d map[string]any) bool { return d["state"] == "refusing" })
	status, data := h.post(t, "/api/destinations/dest/clear-queue", `{"confirm": true}`)
	if status != http.StatusOK || data["message"] != "dest: 3 items cleared" {
		t.Fatalf("clear: %d %v", status, data)
	}
	time.Sleep(100 * time.Millisecond) // an attempt in flight during the clear ends refused
	h.exporter.refusing.Store(false)
	time.Sleep(100 * time.Millisecond)
	if q, d := h.sizes(t); q != 0 || d != 1 || h.exporter.accepted.Load() != 0 {
		t.Fatalf("after the clear: queue %d, dead letter %d, delivered %d", q, d, h.exporter.accepted.Load())
	}
}

// An action on a destination that is not configured answers 404.
func TestUnknownDestination(t *testing.T) {
	h := start(t, fastRetry)
	for _, path := range []string{"/api/destinations/other/replay", "/api/destinations/other/discard",
		"/api/destinations/other/clear-queue"} {
		if status, _ := h.post(t, path, `{"confirm": true}`); status != http.StatusNotFound {
			t.Fatalf("%s: %d, want 404", path, status)
		}
	}
}

// AC-7, BR-7: turning off the start at login calls the control, and stopping answers first, then ends the
// service; without the confirmation the stop is refused.
func TestStopAndStartAtLogin(t *testing.T) {
	h := start(t, fastRetry)
	status, data := h.post(t, "/api/service/autostart", `{"enabled": false}`)
	if status != http.StatusOK || data["message"] != "Start at login turned off" {
		t.Fatalf("autostart: %d %v", status, data)
	}
	if len(h.autostart.calls) != 1 || h.autostart.calls[0] {
		t.Fatalf("control calls: %v", h.autostart.calls)
	}
	if s := h.status(t); s.Service.StartsAtLogin != "off" {
		t.Fatalf("starts at login: %s", s.Service.StartsAtLogin)
	}
	if status, _ := h.post(t, "/api/service/autostart", `{}`); status != http.StatusBadRequest {
		t.Fatalf("autostart with no value: %d", status)
	}

	if status, _ := h.post(t, "/api/service/stop", `{}`); status != http.StatusBadRequest {
		t.Fatalf("stop without confirmation: %d", status)
	}
	select {
	case <-h.stopped:
		t.Fatal("stopped without confirmation")
	default:
	}
	status, data = h.post(t, "/api/service/stop", `{"confirm": true}`)
	if status != http.StatusAccepted || data["message"] != "The service is stopping" {
		t.Fatalf("stop: %d %v", status, data)
	}
	select {
	case <-h.stopped:
	case <-time.After(waitFor):
		t.Fatal("the stop did not end the service")
	}
}

// Outside systemd the start at login is unknown, and changing it answers an error.
func TestStartAtLoginUnknown(t *testing.T) {
	h := start(t, fastRetry)
	h.autostart.err = errors.New("systemctl --user is not available")
	if s := h.status(t); s.Service.StartsAtLogin != "unknown" {
		t.Fatalf("starts at login: %s", s.Service.StartsAtLogin)
	}
	status, data := h.post(t, "/api/service/autostart", `{"enabled": true}`)
	if status != http.StatusServiceUnavailable || !strings.Contains(data["error"].(string), "not available") {
		t.Fatalf("toggle: %d %v", status, data)
	}
}

// AC-9, BR-9: a request of another origin, with no origin, for another host name, with another content type, or
// a GET on an action, is refused with 403, and the dead letter and the service stay as they were.
func TestGuardRefuses(t *testing.T) {
	h := start(t, fastRetry)
	h.deadLetter(t, 2)
	cases := map[string]func(*http.Request){
		"another origin":      func(r *http.Request) { r.Header.Set("Origin", "http://evil.example") },
		"another port":        func(r *http.Request) { r.Header.Set("Origin", "http://127.0.0.1:1") },
		"https origin":        func(r *http.Request) { r.Header.Set("Origin", "https://127.0.0.1:"+strconv.Itoa(h.port)) },
		"no origin":           func(r *http.Request) { r.Header.Del("Origin") },
		"null origin":         func(r *http.Request) { r.Header.Set("Origin", "null") },
		"another host":        func(r *http.Request) { r.Host = "evil.example:" + strconv.Itoa(h.port) },
		"form content type":   func(r *http.Request) { r.Header.Set("Content-Type", "application/x-www-form-urlencoded") },
		"text content type":   func(r *http.Request) { r.Header.Set("Content-Type", "text/plain") },
		"no content type":     func(r *http.Request) { r.Header.Del("Content-Type") },
		"cross-site fetch":    func(r *http.Request) { r.Header.Set("Sec-Fetch-Site", "cross-site") },
		"mixed host, origin":  func(r *http.Request) { r.Host = "localhost:" + strconv.Itoa(h.port) },
		"GET on the action":   func(r *http.Request) { r.Method = http.MethodGet },
		"PUT on the action":   func(r *http.Request) { r.Method = http.MethodPut },
		"DELETE on an action": func(r *http.Request) { r.Method = http.MethodDelete },
	}
	for name, edit := range cases {
		for _, path := range []string{"/api/destinations/dest/discard", "/api/service/stop",
			"/api/service/autostart"} {
			body := `{"confirm": true}`
			if path == "/api/service/autostart" {
				body = `{"enabled": false}`
			}
			status, _, header := h.request(t, http.MethodPost, path, body, edit)
			if status != http.StatusForbidden {
				t.Fatalf("%s %s: %d, want 403", name, path, status)
			}
			if header.Get("Content-Security-Policy") == "" {
				t.Fatalf("%s: no security headers on a refusal", name)
			}
		}
	}
	if _, d := h.sizes(t); d != 2 {
		t.Fatalf("dead letter changed by a refused request: %d", d)
	}
	select {
	case <-h.stopped:
		t.Fatal("a refused request stopped the service")
	default:
	}
	if len(h.autostart.calls) != 0 {
		t.Fatalf("a refused request changed the start at login: %v", h.autostart.calls)
	}
	// Another host name is refused on a read too: a rebound DNS name never sees the status.
	status, _, _ := h.request(t, http.MethodGet, "/api/status", "", func(r *http.Request) {
		r.Host = "evil.example:" + strconv.Itoa(h.port)
	})
	if status != http.StatusForbidden {
		t.Fatalf("status for another host: %d", status)
	}
	// The screen's own page on localhost acts too.
	status, _, _ = h.request(t, http.MethodPost, "/api/destinations/dest/replay", "{}", func(r *http.Request) {
		r.Host = "localhost:" + strconv.Itoa(h.port)
		r.Header.Set("Origin", "http://localhost:"+strconv.Itoa(h.port))
	})
	if status != http.StatusOK {
		t.Fatalf("replay from localhost: %d", status)
	}
}

// A body larger than the bound is refused and changes nothing.
func TestBodyBound(t *testing.T) {
	h := start(t, fastRetry)
	h.deadLetter(t, 1)
	body := `{"confirm": true, "padding": "` + strings.Repeat("x", 8192) + `"}`
	if status, _ := h.post(t, "/api/destinations/dest/discard", body); status != http.StatusRequestEntityTooLarge {
		t.Fatalf("large body: %d, want 413", status)
	}
	if _, d := h.sizes(t); d != 1 {
		t.Fatalf("dead letter: %d", d)
	}
}

// The page carries the project's identity and its own assets, under a policy with no inline script, and the
// static folder is never listed.
func TestPageAndAssets(t *testing.T) {
	h := start(t, fastRetry)
	status, header, body := get(t, h.url+"/")
	if status != http.StatusOK || !strings.Contains(body, "Claude CLI Agents Workspace") ||
		!strings.Contains(body, `src="/static/app.js"`) || strings.Contains(body, "<script>") {
		t.Fatalf("page: %d", status)
	}
	policy := header.Get("Content-Security-Policy")
	for _, want := range []string{"default-src 'self'", "script-src 'self'", "frame-ancestors 'none'"} {
		if !strings.Contains(policy, want) {
			t.Fatalf("policy %q lacks %q", policy, want)
		}
	}
	if strings.Contains(policy, "unsafe-inline") || header.Get("X-Content-Type-Options") != "nosniff" ||
		header.Get("Referrer-Policy") != "no-referrer" {
		t.Fatalf("headers: %v", header)
	}
	for path, kind := range map[string]string{"/static/app.js": "javascript", "/static/style.css": "text/css",
		"/static/icon.png": "image/png"} {
		status, header, _ := get(t, h.url+path)
		if status != http.StatusOK || !strings.Contains(header.Get("Content-Type"), kind) {
			t.Fatalf("%s: %d %s", path, status, header.Get("Content-Type"))
		}
	}
	for _, path := range []string{"/static/", "/missing"} {
		if status, _, _ := get(t, h.url+path); status != http.StatusNotFound {
			t.Fatalf("%s: %d, want 404", path, status)
		}
	}
}

// get reads a URL.
func get(t *testing.T, target string) (int, http.Header, string) {
	t.Helper()
	resp, err := http.Get(target)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = resp.Body.Close() }()
	raw, _ := io.ReadAll(resp.Body)
	return resp.StatusCode, resp.Header, string(raw)
}
