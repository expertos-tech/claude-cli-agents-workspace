// Command telemetry-relay receives OTLP telemetry on the loopback host and sends every item, as received, to
// every configured destination, each through a queue and a dead letter of its own that survive a restart.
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
	"sync"
	"syscall"
	"time"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/receiver"
	"telemetry-relay/internal/relay"
	"telemetry-relay/internal/store"
)

// main reports a startup or serving failure and exits with an error status.
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "telemetry-relay:", err)
		os.Exit(1)
	}
}

// run wires the service and blocks until a termination signal arrives.
func run() error {
	home, err := os.UserHomeDir()
	if err != nil {
		return err
	}
	cfg, err := config.Load(os.Getenv, home)
	if err != nil {
		return err
	}
	// journald keeps stderr; the telemetry itself is never logged.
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

// serve listens on both ports, runs the senders and stops them all when ctx ends or a listener fails.
func serve(ctx context.Context, cfg config.Config, st *store.Store, exporters map[string]exporter.Exporter,
	logger *slog.Logger) error {
	grpcListener, err := net.Listen("tcp4", cfg.GRPCListen)
	if err != nil {
		return err
	}
	httpListener, err := net.Listen("tcp4", cfg.HTTPListen)
	if err != nil {
		_ = grpcListener.Close()
		return err
	}
	r := relay.New(st, cfg.Names(), exporters, cfg.Retry, logger, time.Now)
	grpcServer := receiver.NewGRPCServer(r, cfg.MaxBodyBytes, logger)
	httpServer := &http.Server{
		Handler:           receiver.NewHTTPHandler(r, cfg.MaxBodyBytes, logger),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	errs := make(chan error, 2)
	var wg sync.WaitGroup
	wg.Add(3)
	go func() { defer wg.Done(); r.Run(ctx) }()
	go func() { defer wg.Done(); errs <- grpcServer.Serve(grpcListener) }()
	go func() { defer wg.Done(); errs <- ignoreClosed(httpServer.Serve(httpListener)) }()
	logger.Info("service started", "grpc", cfg.GRPCListen, "http", cfg.HTTPListen, "destinations", cfg.Names())

	var serveErr error
	select {
	case <-ctx.Done():
	case serveErr = <-errs:
	}
	cancel()
	shutdown(cfg.ShutdownTimeout, grpcServer, httpServer)
	wg.Wait()
	logger.Info("service stopped")
	return serveErr
}

// shutdown stops accepting, lets the calls in progress finish within the timeout, then closes what is left.
func shutdown(timeout time.Duration, grpcServer interface {
	GracefulStop()
	Stop()
}, httpServer *http.Server) {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	done := make(chan struct{})
	go func() { grpcServer.GracefulStop(); close(done) }()
	if err := httpServer.Shutdown(ctx); err != nil {
		_ = httpServer.Close()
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
