// Command telemetry-relay receives OTLP telemetry from this machine, or also from the allowed networks, and sends
// every item, as received, to every configured destination, each through a queue and a dead letter of its own that
// survive a restart.
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"runtime"
	"sync"
	"syscall"
	"time"

	"telemetry-relay/internal/autostart"
	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/receiver"
	"telemetry-relay/internal/relay"
	"telemetry-relay/internal/screen"
	"telemetry-relay/internal/store"
)

// main reports a startup or serving failure and exits with an error status.
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "telemetry-relay:", err)
		os.Exit(1)
	}
}

// run wires the service and blocks until a termination signal arrives or the screen stops it; both end with a
// nil error, so neither systemd nor launchd restarts a service the person stopped.
func run() error {
	home, err := os.UserHomeDir()
	if err != nil {
		return err
	}
	cfg, err := config.Load(os.Getenv, home)
	if err != nil {
		return err
	}
	// journald (Linux) or the LaunchAgent's log file (macOS) keeps stderr; the telemetry itself is never logged.
	logger := slog.New(slog.NewTextHandler(os.Stderr, nil))

	st, err := store.Open(cfg.DatabasePath())
	if err != nil {
		return err
	}
	defer func() { _ = st.Close() }()
	reportOrphans(st, cfg.Names(), logger)

	exporters, err := buildExporters(cfg.Destinations)
	if err != nil {
		return err
	}
	defer closeExporters(exporters)

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	return serve(ctx, cfg, st, exporters, logger)
}

// serve listens on the OTLP ports and the screen's, runs the senders and stops them all when ctx ends, the
// screen asks to stop, or a listener fails.
func serve(ctx context.Context, cfg config.Config, st *store.Store, exporters map[string]exporter.Exporter,
	logger *slog.Logger) error {
	listeners, err := listenAll(cfg.GRPCListen, cfg.HTTPListen, cfg.UIListen)
	if err != nil {
		return err
	}
	// Each connection to a receiver is checked on entry; the screen is on 127.0.0.1 only and has its own guard.
	grpcListener := receiver.Restrict(listeners[0], "grpc", cfg.AllowedNetworks, logger)
	httpListener := receiver.Restrict(listeners[1], "http", cfg.AllowedNetworks, logger)
	uiListener := listeners[2]
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()

	r := relay.New(st, cfg.Destinations, exporters, cfg.Retry, logger, time.Now)
	grpcServer := receiver.NewGRPCServer(r, cfg.MaxBodyBytes, logger)
	httpServer := newHTTPServer(receiver.NewHTTPHandler(r, cfg.MaxBodyBytes, logger))
	controls := serviceControls(goos, os.Getuid(), runManager, cancel, logger)
	uiServer := newHTTPServer(screen.New(screen.Options{
		Relay:        r,
		Autostart:    controls.autostart,
		Stop:         controls.stop,
		StartCommand: controls.startCommand,
		Port:         uiListener.Addr().(*net.TCPAddr).Port,
		Logger:       logger,
	}))

	errs := make(chan error, 3)
	var wg sync.WaitGroup
	wg.Add(4)
	go func() { defer wg.Done(); r.Run(ctx) }()
	go func() { defer wg.Done(); errs <- grpcServer.Serve(grpcListener) }()
	go func() { defer wg.Done(); errs <- ignoreClosed(httpServer.Serve(httpListener)) }()
	go func() { defer wg.Done(); errs <- ignoreClosed(uiServer.Serve(uiListener)) }()
	logger.Info("service started", "grpc", cfg.GRPCListen, "http", cfg.HTTPListen, "screen", cfg.UIListen,
		"allowed_networks", cfg.AllowedNetworks, "plaintext_networks", cfg.PlaintextNetworks,
		"destinations", cfg.Names())

	var serveErr error
	select {
	case <-ctx.Done():
	case serveErr = <-errs:
	}
	cancel()
	shutdown(cfg.ShutdownTimeout, grpcServer, httpServer, uiServer)
	wg.Wait()
	logger.Info("service stopped")
	return serveErr
}

// goos and runManager choose the service manager the screen drives: the system the binary runs on and the real
// systemctl or launchctl (nil); the tests put others in their place.
var (
	goos       = runtime.GOOS
	runManager autostart.Runner
)

// controls are what the screen runs on the service manager of the system: the start at login, the stop and the
// command that starts the service again.
type controls struct {
	autostart    screen.Autostart
	stop         func()
	startCommand string
}

// serviceControls chooses the controls by the system: launchd on macOS (darwin), systemd --user elsewhere. run is the
// service manager's runner (nil: the real command); cancel ends the service. On macOS the stop unloads the
// LaunchAgent first, in the background so the stop request is not held: launchd ends the process with SIGTERM, and
// cancel ends it anyway when launchctl fails (the service run by hand).
func serviceControls(goos string, uid int, run autostart.Runner, cancel func(), logger *slog.Logger) controls {
	if goos == "darwin" {
		launchd := autostart.NewLaunchd(autostart.Label, uid, run)
		stop := func() {
			go func() {
				if err := launchd.Stop(context.Background()); err != nil {
					logger.Warn("launchctl bootout failed; the service stops by itself", "error", err)
				}
				cancel()
			}()
		}
		return controls{autostart: launchd, stop: stop, startCommand: launchd.StartCommand()}
	}
	systemd := autostart.NewSystemd(autostart.Unit, run)
	return controls{autostart: systemd, stop: cancel, startCommand: systemd.StartCommand()}
}

// listen opens the TCP listener of one address; the tests put their own in its place.
var listen = func(address string) (net.Listener, error) { return net.Listen("tcp4", address) }

// listenAll opens a TCP listener on each address, or none of them.
func listenAll(addresses ...string) ([]net.Listener, error) {
	listeners := make([]net.Listener, 0, len(addresses))
	for _, address := range addresses {
		l, err := listen(address)
		if err != nil {
			for _, opened := range listeners {
				_ = opened.Close()
			}
			return nil, err
		}
		listeners = append(listeners, l)
	}
	return listeners, nil
}

// newHTTPServer serves the handler with the timeouts of the service.
func newHTTPServer(handler http.Handler) *http.Server {
	return &http.Server{
		Handler:           handler,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
}

// shutdown stops accepting, lets the calls in progress finish within the timeout, then closes what is left.
func shutdown(timeout time.Duration, grpcServer interface {
	GracefulStop()
	Stop()
}, httpServers ...*http.Server) {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	done := make(chan struct{})
	go func() { grpcServer.GracefulStop(); close(done) }()
	for _, httpServer := range httpServers {
		if err := httpServer.Shutdown(ctx); err != nil {
			_ = httpServer.Close()
		}
	}
	select {
	case <-done:
	case <-ctx.Done():
		grpcServer.Stop()
	}
}

// ignoreClosed hides the error a server returns after a normal shutdown.
func ignoreClosed(err error) error {
	if errors.Is(err, http.ErrServerClosed) {
		return nil
	}
	return err
}

// buildExporters creates one exporter per destination.
func buildExporters(destinations []config.Destination) (map[string]exporter.Exporter, error) {
	exporters := map[string]exporter.Exporter{}
	for _, d := range destinations {
		e, err := exporter.New(d)
		if err != nil {
			closeExporters(exporters)
			return nil, err
		}
		exporters[d.Name] = e
	}
	return exporters, nil
}

// closeExporters closes every exporter.
func closeExporters(exporters map[string]exporter.Exporter) {
	for _, e := range exporters {
		_ = e.Close()
	}
}

// reportOrphans logs the queues and dead letters of destinations no longer in the file: their entries are kept.
func reportOrphans(st *store.Store, names []string, logger *slog.Logger) {
	orphans, err := st.Orphans(context.Background(), names)
	if err != nil {
		logger.Error("list queues", "error", err)
		return
	}
	for name, count := range orphans {
		logger.Warn("queue and dead letter of a destination not in the file are kept", "destination", name,
			"entries", count)
	}
}
