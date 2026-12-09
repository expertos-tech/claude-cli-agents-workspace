package main

import (
	"context"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/url"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/store"
)

const waitFor = 10 * time.Second

// fakeExporter is a destination that accepts everything and sends nothing anywhere.
type fakeExporter struct{}

func (fakeExporter) Send(context.Context, store.Item) error { return nil }
func (fakeExporter) Close() error                           { return nil }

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

// startServe runs serve on free loopback ports, a temporary state dir and a fake destination, and returns the
// screen's port and the channel serve's result arrives on. A screen port taken between its choice and the listen
// is chosen again; the OTLP ports are taken by the kernel.
func startServe(t *testing.T) (int, chan error) {
	t.Helper()
	for attempt := 0; attempt < 5; attempt++ {
		port := freePort(t)
		stateDir := t.TempDir()
		st, err := store.Open(filepath.Join(stateDir, "relay.db"))
		if err != nil {
			t.Fatal(err)
		}
		t.Cleanup(func() { _ = st.Close() })
		cfg := config.Config{
			GRPCListen:      "127.0.0.1:0",
			HTTPListen:      "127.0.0.1:0",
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
		go func() {
			result <- serve(ctx, cfg, st, map[string]exporter.Exporter{"dest": fakeExporter{}},
				slog.New(slog.NewTextHandler(io.Discard, nil)))
		}()
		if waitListening(port, result) {
			return port, result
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
	t.Fatal("no free screen port after 5 attempts")
	return 0, nil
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
	port, result := startServe(t)
	origin := "http://127.0.0.1:" + strconv.Itoa(port)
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
	case err := <-result:
		if err != nil {
			t.Fatalf("serve returned %v after the stop, want nil", err)
		}
	case <-time.After(waitFor):
		t.Fatal("serve did not return after the stop")
	}
}
