package store

import (
	"bytes"
	"context"
	"os"
	"path/filepath"
	"testing"
	"time"

	"telemetry-relay/internal/otlp"
)

func openTemp(t *testing.T) (*Store, string) {
	t.Helper()
	path := filepath.Join(t.TempDir(), "state", "relay.db")
	st, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	return st, path
}

func item(payload string) Item {
	return Item{Signal: otlp.Traces, Encoding: otlp.Protobuf, Payload: []byte(payload), ReceivedAt: time.UnixMilli(1000)}
}

// BR-4: every destination gets its own copy of the item, in its own queue, in arrival order.
func TestEnqueueFansOutInOrder(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	for _, p := range []string{"first", "second"} {
		if err := st.Enqueue(ctx, []string{"a", "b"}, item(p)); err != nil {
			t.Fatal(err)
		}
	}
	for _, dest := range []string{"a", "b"} {
		if n, _ := st.QueueSize(ctx, dest); n != 2 {
			t.Fatalf("%s: %d entries", dest, n)
		}
	}
	head, ok, err := st.Next(ctx, "a")
	if err != nil || !ok || string(head.Payload) != "first" || head.Destination != "a" {
		t.Fatalf("head of a: %+v %v %v", head, ok, err)
	}
	if err := st.Delete(ctx, head.ID); err != nil {
		t.Fatal(err)
	}
	next, _, _ := st.Next(ctx, "a")
	if string(next.Payload) != "second" {
		t.Fatalf("next of a: %s", next.Payload)
	}
	// Delivering to a takes nothing from b.
	if n, _ := st.QueueSize(ctx, "b"); n != 2 {
		t.Fatalf("b lost entries: %d", n)
	}
}

// AC-4: the queued items are still there, byte for byte, after the database is closed and opened again.
func TestQueueSurvivesReopen(t *testing.T) {
	st, path := openTemp(t)
	payload := []byte{0, 1, 2, 0xff}
	if err := st.Enqueue(context.Background(), []string{"a"},
		Item{Signal: otlp.Logs, Encoding: otlp.JSON, Payload: payload, ReceivedAt: time.UnixMilli(42)}); err != nil {
		t.Fatal(err)
	}
	if err := st.Close(); err != nil {
		t.Fatal(err)
	}
	reopened, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = reopened.Close() }()
	e, ok, err := reopened.Next(context.Background(), "a")
	if err != nil || !ok {
		t.Fatalf("lost after reopen: %v %v", ok, err)
	}
	if !bytes.Equal(e.Payload, payload) || e.Signal != otlp.Logs || e.Encoding != otlp.JSON || e.ReceivedAt.UnixMilli() != 42 {
		t.Fatalf("changed after reopen: %+v", e)
	}
	info, err := os.Stat(path)
	if err != nil || info.Mode().Perm() != 0o600 {
		t.Fatalf("database mode: %v %v", info.Mode(), err)
	}
}

// An empty queue says so; an invalid item or no destination is refused and stores nothing.
func TestEmptyAndRefused(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	if _, ok, err := st.Next(ctx, "a"); ok || err != nil {
		t.Fatalf("empty queue: %v %v", ok, err)
	}
	if err := st.Enqueue(ctx, []string{"a"}, Item{Signal: "profiles", Encoding: otlp.Protobuf}); err == nil {
		t.Fatal("unknown signal accepted")
	}
	if err := st.Enqueue(ctx, nil, item("x")); err == nil {
		t.Fatal("no destination accepted")
	}
	if n, _ := st.QueueSize(ctx, "a"); n != 0 {
		t.Fatalf("stored %d", n)
	}
}

// A destination removed from the file keeps its entries and is reported.
func TestOrphans(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	if err := st.Enqueue(ctx, []string{"kept", "gone"}, item("x")); err != nil {
		t.Fatal(err)
	}
	orphans, err := st.Orphans(ctx, []string{"kept"})
	if err != nil || len(orphans) != 1 || orphans["gone"] != 1 {
		t.Fatalf("orphans: %v %v", orphans, err)
	}
}
