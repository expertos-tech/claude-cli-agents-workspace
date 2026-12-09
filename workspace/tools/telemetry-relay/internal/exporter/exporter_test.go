package exporter

import (
	"context"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"testing"
	"time"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/otlp"
	"telemetry-relay/internal/store"
)

func httpDest(t *testing.T, handler http.HandlerFunc, path string) Exporter {
	t.Helper()
	srv := httptest.NewServer(handler)
	t.Cleanup(srv.Close)
	u, _ := url.Parse(srv.URL + path)
	e, err := New(config.Destination{Name: "d", Protocol: config.ProtocolHTTP, Endpoint: u, Timeout: time.Second,
		Headers: map[string]string{"authorization": "Bearer t"}})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = e.Close() })
	return e
}

var metricsItem = store.Item{Signal: otlp.Metrics, Encoding: otlp.Protobuf, Payload: []byte{}}

// The path keeps the endpoint's prefix and the headers of the destination go with the request.
func TestHTTPSendsPathAndHeaders(t *testing.T) {
	var gotPath, gotAuth, gotType string
	e := httpDest(t, func(w http.ResponseWriter, r *http.Request) {
		gotPath, gotAuth, gotType = r.URL.Path, r.Header.Get("Authorization"), r.Header.Get("Content-Type")
	}, "/otlp")
	if err := e.Send(context.Background(), metricsItem); err != nil {
		t.Fatal(err)
	}
	if gotPath != "/otlp/v1/metrics" || gotAuth != "Bearer t" || gotType != "application/x-protobuf" {
		t.Fatalf("path %s auth %s type %s", gotPath, gotAuth, gotType)
	}
}

// BR-5 groundwork: an error response is a refusal, with its status in the error; a redirect is never followed.
func TestHTTPRefusals(t *testing.T) {
	e := httpDest(t, func(w http.ResponseWriter, _ *http.Request) {
		http.Error(w, "quota exceeded", http.StatusTooManyRequests)
	}, "")
	if err := e.Send(context.Background(), metricsItem); err == nil || !strings.Contains(err.Error(), "429") {
		t.Fatalf("got %v", err)
	}
	redirect := httpDest(t, func(w http.ResponseWriter, r *http.Request) {
		http.Redirect(w, r, "https://elsewhere.example.com/", http.StatusTemporaryRedirect)
	}, "")
	if err := redirect.Send(context.Background(), metricsItem); err == nil || !strings.Contains(err.Error(), "307") {
		t.Fatalf("redirect: got %v", err)
	}
}

// A gRPC destination that is down at startup does not stop the service; sending to it is a refusal.
func TestGRPCDownIsARefusal(t *testing.T) {
	e, err := New(config.Destination{Name: "d", Protocol: config.ProtocolGRPC,
		Endpoint: &url.URL{Scheme: "http", Host: "127.0.0.1:1"}, Timeout: 500 * time.Millisecond})
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = e.Close() }()
	if err := e.Send(context.Background(), metricsItem); err == nil {
		t.Fatal("sent to a closed port")
	}
	if _, err := New(config.Destination{Name: "d", Protocol: "kafka"}); err == nil {
		t.Fatal("unknown protocol accepted")
	}
}
