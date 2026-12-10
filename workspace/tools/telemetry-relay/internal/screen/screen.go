// Package screen serves the local page of the relay: the state of each destination and the actions on its queue,
// its dead letter and the service. It listens only on the loopback host and acts only on requests of its own page
// (guard.go).
package screen

import (
	"context"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"strings"

	"telemetry-relay/internal/relay"
)

//go:embed static
var staticFiles embed.FS

// Relay is what the screen reads and changes of the relay.
type Relay interface {
	Status(ctx context.Context) ([]relay.DestinationStatus, error)
	ReplayDeadLetter(ctx context.Context, name string) (int, error)
	DiscardDeadLetter(ctx context.Context, name string) (int, error)
	ClearQueue(ctx context.Context, name string) (int, error)
}

// Autostart reads and sets whether the service starts at login; an error from Enabled means unknown.
type Autostart interface {
	Enabled(ctx context.Context) (bool, error)
	SetEnabled(ctx context.Context, enabled bool) error
}

// Options are what the screen needs.
type Options struct {
	Relay     Relay
	Autostart Autostart
	// Stop ends the service gracefully; it is called after the answer to the stop request is sent.
	Stop func()
	// StartCommand is the command that starts the service again after a stop, which the page shows.
	StartCommand string
	// Port is the port the screen listens on, which its allowed hosts and origins name.
	Port   int
	Logger *slog.Logger
}

// Values of the start at login in the status.
const (
	autostartOn      = "on"
	autostartOff     = "off"
	autostartUnknown = "unknown"
)

// server holds the routes of the screen.
type server struct {
	Options
	hosts   []string
	origins []string
}

// New returns the handler of the screen, every route behind the guard.
func New(o Options) http.Handler {
	s := &server{Options: o}
	s.hosts, s.origins = allowed(o.Port)
	mux := http.NewServeMux()
	mux.HandleFunc("GET /{$}", s.index)
	mux.Handle("GET /static/", noListing(http.FileServerFS(staticFiles)))
	mux.HandleFunc("GET /api/status", s.status)
	mux.HandleFunc("/api/destinations/{name}/replay", s.postOnly(s.destinationAction(replay)))
	mux.HandleFunc("/api/destinations/{name}/discard", s.postOnly(s.destinationAction(discard)))
	mux.HandleFunc("/api/destinations/{name}/clear-queue", s.postOnly(s.destinationAction(clearQueue)))
	mux.HandleFunc("/api/service/stop", s.postOnly(s.stop))
	mux.HandleFunc("/api/service/autostart", s.postOnly(s.autostart))
	return s.guard(mux)
}

// index serves the page.
func (s *server) index(w http.ResponseWriter, r *http.Request) {
	http.ServeFileFS(w, r, staticFiles, "static/index.html")
}

// noListing refuses a folder of the static files, so only the files themselves are served.
func noListing(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasSuffix(r.URL.Path, "/") {
			http.NotFound(w, r)
			return
		}
		next.ServeHTTP(w, r)
	})
}

// statusResponse is the body of GET /api/status.
type statusResponse struct {
	Service      serviceStatus             `json:"service"`
	Destinations []relay.DestinationStatus `json:"destinations"`
}

type serviceStatus struct {
	Running bool `json:"running"`
	// StartsAtLogin is on, off or unknown (no systemd --user or launchctl here).
	StartsAtLogin string `json:"startsAtLogin"`
	// StartCommand starts the service again after a stop: systemctl on Linux, launchctl on macOS.
	StartCommand string `json:"startCommand"`
}

// status answers the state of the service and of every destination.
func (s *server) status(w http.ResponseWriter, r *http.Request) {
	destinations, err := s.Relay.Status(r.Context())
	if err != nil {
		s.internalError(w, r, "read the status", err)
		return
	}
	startsAtLogin := autostartUnknown
	if enabled, err := s.Autostart.Enabled(r.Context()); err == nil {
		startsAtLogin = autostartOff
		if enabled {
			startsAtLogin = autostartOn
		}
	}
	writeJSON(w, http.StatusOK, statusResponse{
		Service:      serviceStatus{Running: true, StartsAtLogin: startsAtLogin, StartCommand: s.StartCommand},
		Destinations: destinations,
	})
}

// action is one operation on a destination: what it runs, the past tense of its result, and whether it deletes
// items and so needs a confirmation.
type action struct {
	name    string
	done    string
	confirm bool
	run     func(Relay, context.Context, string) (int, error)
}

var (
	replay     = action{name: "replay", done: "replayed", run: Relay.ReplayDeadLetter}
	discard    = action{name: "discard", done: "discarded", confirm: true, run: Relay.DiscardDeadLetter}
	clearQueue = action{name: "clear the queue", done: "cleared", confirm: true, run: Relay.ClearQueue}
)

// actionRequest is the body of an action; confirm is required by the actions that delete or stop.
type actionRequest struct {
	Confirm bool `json:"confirm"`
}

// destinationAction runs an action on the destination of the path.
func (s *server) destinationAction(a action) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var body actionRequest
		if !s.decode(w, r, &body) {
			return
		}
		if a.confirm && !body.Confirm {
			writeError(w, http.StatusBadRequest, "confirm first: "+a.name+" deletes items")
			return
		}
		name := r.PathValue("name")
		n, err := a.run(s.Relay, r.Context(), name)
		if errors.Is(err, relay.ErrUnknownDestination) {
			writeError(w, http.StatusNotFound, "unknown destination")
			return
		}
		if err != nil {
			s.internalError(w, r, a.name, err)
			return
		}
		writeJSON(w, http.StatusOK, result{Message: fmt.Sprintf("%s: %s %s", name, items(n), a.done), Items: n})
	}
}

// stop answers first, then ends the service: the answer reaches the page before the listener closes.
func (s *server) stop(w http.ResponseWriter, r *http.Request) {
	var body actionRequest
	if !s.decode(w, r, &body) {
		return
	}
	if !body.Confirm {
		writeError(w, http.StatusBadRequest, "confirm first: stop ends the service")
		return
	}
	s.Logger.Info("stop asked from the screen")
	writeJSON(w, http.StatusAccepted, result{Message: "The service is stopping"})
	_ = http.NewResponseController(w).Flush()
	s.Stop()
}

// autostartRequest is the body of POST /api/service/autostart.
type autostartRequest struct {
	Enabled *bool `json:"enabled"`
}

// autostart turns the start at login on or off.
func (s *server) autostart(w http.ResponseWriter, r *http.Request) {
	var body autostartRequest
	if !s.decode(w, r, &body) {
		return
	}
	if body.Enabled == nil {
		writeError(w, http.StatusBadRequest, `"enabled" is required`)
		return
	}
	if err := s.Autostart.SetEnabled(r.Context(), *body.Enabled); err != nil {
		s.Logger.Warn("change the start at login", "error", err)
		writeError(w, http.StatusServiceUnavailable, "the start at login could not be changed: "+err.Error())
		return
	}
	state := autostartOff
	if *body.Enabled {
		state = autostartOn
	}
	s.Logger.Info("start at login changed from the screen", "state", state)
	writeJSON(w, http.StatusOK, result{Message: "Start at login turned " + state})
}

// decode reads the JSON body into v; an empty body leaves v as it is. It answers the error and returns false.
func (s *server) decode(w http.ResponseWriter, r *http.Request, v any) bool {
	decoder := json.NewDecoder(r.Body)
	decoder.DisallowUnknownFields()
	err := decoder.Decode(v)
	if err == nil || errors.Is(err, io.EOF) {
		return true
	}
	var tooLarge *http.MaxBytesError
	if errors.As(err, &tooLarge) {
		writeError(w, http.StatusRequestEntityTooLarge, "body too large")
		return false
	}
	writeError(w, http.StatusBadRequest, "invalid JSON body")
	return false
}

// result is the answer of an action.
type result struct {
	Message string `json:"message"`
	Items   int    `json:"items,omitempty"`
}

// items says a count of items in words.
func items(n int) string {
	if n == 1 {
		return "1 item"
	}
	return fmt.Sprintf("%d items", n)
}

// internalError logs the error with the route and answers a generic message.
func (s *server) internalError(w http.ResponseWriter, r *http.Request, what string, err error) {
	s.Logger.Error("screen: "+what, "route", r.Pattern, "error", err)
	writeError(w, http.StatusInternalServerError, "could not "+what+"; see the log of the service")
}

// writeError answers an error message as JSON.
func writeError(w http.ResponseWriter, status int, message string) {
	writeJSON(w, status, map[string]string{"error": message})
}

// writeJSON answers v as JSON, never cached.
func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}
