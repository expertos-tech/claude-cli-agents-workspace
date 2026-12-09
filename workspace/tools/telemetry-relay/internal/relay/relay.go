// Package relay fans each received item out to the queue of every destination and runs one sender per
// destination, so a destination that is slow or down never delays the others. What a destination keeps refusing
// goes to its dead letter, from where the person replays or discards it.
package relay

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"sync"
	"sync/atomic"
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

// ErrUnknownDestination is returned for an operation on a destination that is not configured.
var ErrUnknownDestination = errors.New("unknown destination")

// sender drains the queue of one destination, in order, one item at a time.
type sender struct {
	name     string
	protocol string
	endpoint string
	exporter exporter.Exporter
	wake     chan struct{}
	retry    config.Retry
	store    *store.Store
	logger   *slog.Logger
	now      func() time.Time
	// replayed tells the sender a replay happened: the refusals count again from zero, so the replayed items are
	// sent again for the whole dead letter time.
	replayed atomic.Bool
	health   health
}

// health counts, in memory since the service started, what one destination accepted and refused. It holds only
// counts and the text of the last error, never telemetry.
type health struct {
	sent   atomic.Int64
	failed atomic.Int64

	mu          sync.Mutex
	refusing    bool
	lastError   string
	lastErrorAt time.Time
}

// delivered records an item the destination accepted: it is no longer refusing.
func (h *health) delivered() {
	h.sent.Add(1)
	h.mu.Lock()
	h.refusing = false
	h.mu.Unlock()
}

// refused records one refused attempt and its error: the destination is refusing until its next success.
func (h *health) refused(err error, at time.Time) {
	h.failed.Add(1)
	h.mu.Lock()
	h.refusing = true
	h.lastError = store.BoundError(err.Error())
	h.lastErrorAt = at
	h.mu.Unlock()
}

// State values of a destination in its status.
const (
	StateOK       = "ok"
	StateRefusing = "refusing"
)

// DestinationStatus is what the screen shows of one destination: no header, credential or telemetry.
type DestinationStatus struct {
	Name     string `json:"name"`
	Protocol string `json:"protocol"`
	// Endpoint is the host and port of the destination, never its path or headers.
	Endpoint   string `json:"endpoint"`
	Queue      int    `json:"queue"`
	DeadLetter int    `json:"deadLetter"`
	// State is StateOK or StateRefusing: refusing from a refusal until the next delivery.
	State       string    `json:"state"`
	LastError   string    `json:"lastError,omitempty"`
	LastErrorAt time.Time `json:"lastErrorAt,omitzero"`
	// Sent and Failed count, since the service started, the items delivered and the refused attempts.
	Sent   int64 `json:"sent"`
	Failed int64 `json:"failed"`
}

// New builds a relay over the store with one sender per destination, in the order of the file, each with the
// exporter of its name.
func New(st *store.Store, destinations []config.Destination, exporters map[string]exporter.Exporter,
	retry config.Retry, logger *slog.Logger, now func() time.Time) *Relay {
	r := &Relay{store: st, logger: logger, now: now}
	for _, d := range destinations {
		name := d.Name
		r.names = append(r.names, name)
		endpoint := ""
		if d.Endpoint != nil {
			endpoint = d.Endpoint.Host
		}
		r.senders = append(r.senders, &sender{
			name:     name,
			protocol: d.Protocol,
			endpoint: endpoint,
			exporter: exporters[name],
			wake:     make(chan struct{}, 1),
			retry:    retry,
			store:    st,
			logger:   logger.With("destination", name),
			now:      now,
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

// ReplayDeadLetter moves the destination's dead letter back to the end of its queue and wakes its sender; it
// returns how many items were moved.
func (r *Relay) ReplayDeadLetter(ctx context.Context, name string) (int, error) {
	s, err := r.sender(name)
	if err != nil {
		return 0, err
	}
	n, err := r.store.Replay(ctx, name)
	if err != nil {
		return 0, err
	}
	s.replayed.Store(true)
	s.notify()
	r.logger.Info("dead letter replayed", "destination", name, "items", n)
	return n, nil
}

// DiscardDeadLetter deletes the destination's dead letter, sending nothing; it returns how many items it held.
func (r *Relay) DiscardDeadLetter(ctx context.Context, name string) (int, error) {
	if _, err := r.sender(name); err != nil {
		return 0, err
	}
	n, err := r.store.Discard(ctx, name)
	if err != nil {
		return 0, err
	}
	r.logger.Info("dead letter discarded", "destination", name, "items", n)
	return n, nil
}

// ClearQueue deletes the destination's queue, sending nothing; its dead letter stays. It returns how many items
// the queue held.
func (r *Relay) ClearQueue(ctx context.Context, name string) (int, error) {
	if _, err := r.sender(name); err != nil {
		return 0, err
	}
	n, err := r.store.ClearQueue(ctx, name)
	if err != nil {
		return 0, err
	}
	r.logger.Info("queue cleared", "destination", name, "items", n)
	return n, nil
}

// Status returns the state of every destination, in the order of the file.
func (r *Relay) Status(ctx context.Context) ([]DestinationStatus, error) {
	statuses := make([]DestinationStatus, 0, len(r.senders))
	for _, s := range r.senders {
		// The counts first, then the queue: a delivery is counted after its entry leaves the queue, so a status that
		// shows it never shows that entry still queued.
		sent, failed := s.health.sent.Load(), s.health.failed.Load()
		queue, err := r.store.QueueSize(ctx, s.name)
		if err != nil {
			return nil, err
		}
		deadLetter, err := r.store.DeadLetterSize(ctx, s.name)
		if err != nil {
			return nil, err
		}
		status := DestinationStatus{
			Name: s.name, Protocol: s.protocol, Endpoint: s.endpoint, Queue: queue, DeadLetter: deadLetter,
			State: StateOK, Sent: sent, Failed: failed,
		}
		s.health.mu.Lock()
		if s.health.refusing {
			status.State = StateRefusing
		}
		status.LastError = s.health.lastError
		status.LastErrorAt = s.health.lastErrorAt
		s.health.mu.Unlock()
		statuses = append(statuses, status)
	}
	return statuses, nil
}

// sender returns the sender of a configured destination.
func (r *Relay) sender(name string) (*sender, error) {
	for _, s := range r.senders {
		if s.name == name {
			return s, nil
		}
	}
	return nil, fmt.Errorf("%w: %q", ErrUnknownDestination, name)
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
// of the queue and is sent again after a wait that doubles up to the maximum. Once the destination has refused
// for the dead letter time, every entry that waited at least that long goes to its dead letter; a replay starts
// that time again.
func (s *sender) run(ctx context.Context) {
	wait := s.retry.Initial
	var refusingSince time.Time // zero while the destination accepts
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
			now := s.now()
			s.health.refused(err, now)
			if s.replayed.Swap(false) || refusingSince.IsZero() {
				refusingSince = now
			}
			if s.deadLetter(ctx, now, refusingSince, err) {
				continue
			}
			pause := min(wait, s.deadline(entry, refusingSince).Sub(now))
			if pause <= 0 { // the move failed: wait as usual before the next attempt
				pause = wait
			}
			s.logger.Warn("destination refused", "signal", entry.Signal, "error", err, "retry_in", pause)
			sleep(ctx, pause)
			wait = min(wait*2, s.retry.Max)
			continue
		}
		refusingSince = time.Time{}
		s.replayed.Store(false)
		wait = s.retry.Initial
		if err := s.store.Delete(ctx, entry.ID); err != nil && ctx.Err() == nil {
			s.logger.Error("delete delivered entry", "error", err)
		}
		// Counted after the delete, so a status that shows the delivery no longer shows the item queued.
		s.health.delivered()
	}
}

// deadline is when a refused entry goes to the dead letter: the dead letter time after the later of its arrival
// and the start of the refusals, so every entry is sent again for that long while the destination refuses.
func (s *sender) deadline(entry store.Entry, refusingSince time.Time) time.Time {
	start := entry.ReceivedAt
	if refusingSince.After(start) {
		start = refusingSince
	}
	return start.Add(s.retry.DeadLetterAfter)
}

// deadLetter moves to the dead letter every entry whose deadline passed, and says whether any moved.
func (s *sender) deadLetter(ctx context.Context, now, refusingSince time.Time, refusal error) bool {
	cutoff := now.Add(-s.retry.DeadLetterAfter)
	if refusingSince.After(cutoff) {
		return false
	}
	n, err := s.store.MoveToDeadLetter(ctx, s.name, cutoff, now, refusal.Error())
	if err != nil {
		if ctx.Err() == nil {
			s.logger.Error("move to the dead letter", "error", err)
		}
		return false
	}
	if n > 0 {
		s.logger.Warn("items moved to the dead letter", "items", n, "error", refusal)
	}
	return n > 0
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
