// Package relay fans each received item out to the queue of every destination and runs one sender per
// destination, so a destination that is slow or down never delays the others.
package relay

import (
	"context"
	"log/slog"
	"sync"
	"time"

	"telemetry-relay/internal/config"
	"telemetry-relay/internal/exporter"
	"telemetry-relay/internal/store"
)

// Relay owns the queues and the senders.
type Relay struct {
	store   *store.Store
	names   []string
	senders []*sender
	logger  *slog.Logger
	now     func() time.Time
}

// sender drains the queue of one destination, in order, one item at a time.
type sender struct {
	name     string
	exporter exporter.Exporter
	wake     chan struct{}
	retry    config.Retry
	store    *store.Store
	logger   *slog.Logger
}

// New builds a relay over the store with one sender per exporter, keyed by destination name in names' order.
func New(st *store.Store, names []string, exporters map[string]exporter.Exporter, retry config.Retry,
	logger *slog.Logger, now func() time.Time) *Relay {
	r := &Relay{store: st, names: names, logger: logger, now: now}
	for _, name := range names {
		r.senders = append(r.senders, &sender{
			name:     name,
			exporter: exporters[name],
			wake:     make(chan struct{}, 1),
			retry:    retry,
			store:    st,
			logger:   logger.With("destination", name),
		})
	}
	return r
}

// Accept stores the item in the queue of every destination, then wakes their senders. It returns only after the
// item is durable, so the receiver acknowledges the source only for what survives a restart.
func (r *Relay) Accept(ctx context.Context, item store.Item) error {
	if item.ReceivedAt.IsZero() {
		item.ReceivedAt = r.now()
	}
	if err := r.store.Enqueue(ctx, r.names, item); err != nil {
		return err
	}
	for _, s := range r.senders {
		s.notify()
	}
	return nil
}

// Run starts every sender and blocks until ctx ends and they all stopped.
func (r *Relay) Run(ctx context.Context) {
	var wg sync.WaitGroup
	for _, s := range r.senders {
		wg.Add(1)
		go func(s *sender) {
			defer wg.Done()
			s.run(ctx)
		}(s)
	}
	wg.Wait()
}

// notify wakes the sender without blocking; one pending wake is enough.
func (s *sender) notify() {
	select {
	case s.wake <- struct{}{}:
	default:
	}
}

// run sends the oldest entry until the queue is empty, then waits for a wake. A refused entry stays at the head
// of the queue and is sent again after a wait that doubles up to the maximum.
func (s *sender) run(ctx context.Context) {
	wait := s.retry.Initial
	for ctx.Err() == nil {
		entry, ok, err := s.store.Next(ctx, s.name)
		if err != nil {
			s.logger.Error("read queue", "error", err)
			sleep(ctx, s.retry.Max)
			continue
		}
		if !ok {
			select {
			case <-ctx.Done():
			case <-s.wake:
			}
			continue
		}
		if err := s.exporter.Send(ctx, entry.Item); err != nil {
			if ctx.Err() != nil {
				return
			}
			s.logger.Warn("destination refused", "signal", entry.Signal, "error", err, "retry_in", wait)
			sleep(ctx, wait)
			wait = min(wait*2, s.retry.Max)
			continue
		}
		wait = s.retry.Initial
		if err := s.store.Delete(ctx, entry.ID); err != nil && ctx.Err() == nil {
			s.logger.Error("delete delivered entry", "error", err)
		}
	}
}

// sleep waits for d or until ctx ends.
func sleep(ctx context.Context, d time.Duration) {
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-ctx.Done():
	case <-timer.C:
	}
}
