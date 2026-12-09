package store

import (
	"bytes"
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
	"unicode/utf8"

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

// receivedAt is an item received at the given millisecond.
func receivedAt(payload string, ms int64) Item {
	i := item(payload)
	i.ReceivedAt = time.UnixMilli(ms)
	return i
}

// BR-5: only the entries received at or before the cutoff go to the dead letter, with the time and the error of
// the refusal; the others stay queued, and other destinations are not touched.
func TestMoveToDeadLetterByCutoff(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	for _, it := range []Item{receivedAt("old", 1000), receivedAt("edge", 2000), receivedAt("young", 3000)} {
		if err := st.Enqueue(ctx, []string{"a", "b"}, it); err != nil {
			t.Fatal(err)
		}
	}
	longError := strings.Repeat("x", 5000)
	n, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(2000), time.UnixMilli(9000), longError)
	if err != nil || n != 2 {
		t.Fatalf("moved %d %v, want 2", n, err)
	}
	if q, _ := st.QueueSize(ctx, "a"); q != 1 {
		t.Fatalf("queue of a: %d, want 1", q)
	}
	if d, _ := st.DeadLetterSize(ctx, "a"); d != 2 {
		t.Fatalf("dead letter of a: %d, want 2", d)
	}
	if head, _, _ := st.Next(ctx, "a"); string(head.Payload) != "young" {
		t.Fatalf("head of a: %s", head.Payload)
	}
	if q, _ := st.QueueSize(ctx, "b"); q != 3 {
		t.Fatalf("b touched: %d", q)
	}
	if d, _ := st.DeadLetterSize(ctx, "b"); d != 0 {
		t.Fatalf("dead letter of b: %d", d)
	}
	var deadAt int64
	var lastError string
	if err := st.db.QueryRow(`SELECT dead_at, last_error FROM dead_letter WHERE destination = 'a' LIMIT 1`).
		Scan(&deadAt, &lastError); err != nil {
		t.Fatal(err)
	}
	if deadAt != 9000 || len(lastError) != LastErrorBytes {
		t.Fatalf("dead_at %d, last_error %d bytes", deadAt, len(lastError))
	}
	// Nothing old enough: nothing moves.
	if n, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(2500), time.UnixMilli(9000), "e"); n != 0 || err != nil {
		t.Fatalf("moved %d %v, want 0", n, err)
	}
}

// AC-5: a replay puts the dead letter back at the end of the queue, in its order and as received, and empties it;
// a discard empties it and queues nothing.
func TestReplayAndDiscard(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	for _, it := range []Item{receivedAt("first", 1000), receivedAt("second", 2000)} {
		if err := st.Enqueue(ctx, []string{"a"}, it); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(2000), time.UnixMilli(5000), "refused"); err != nil {
		t.Fatal(err)
	}
	if err := st.Enqueue(ctx, []string{"a"}, receivedAt("third", 3000)); err != nil {
		t.Fatal(err)
	}
	n, err := st.Replay(ctx, "a")
	if err != nil || n != 2 {
		t.Fatalf("replayed %d %v, want 2", n, err)
	}
	if d, _ := st.DeadLetterSize(ctx, "a"); d != 0 {
		t.Fatalf("dead letter after replay: %d", d)
	}
	var order []string
	for {
		e, ok, err := st.Next(ctx, "a")
		if err != nil {
			t.Fatal(err)
		}
		if !ok {
			break
		}
		order = append(order, string(e.Payload))
		if string(e.Payload) == "first" && e.ReceivedAt.UnixMilli() != 1000 {
			t.Fatalf("received time changed: %d", e.ReceivedAt.UnixMilli())
		}
		if err := st.Delete(ctx, e.ID); err != nil {
			t.Fatal(err)
		}
	}
	if got := strings.Join(order, ","); got != "third,first,second" {
		t.Fatalf("queue order after replay: %s", got)
	}

	if err := st.Enqueue(ctx, []string{"a"}, receivedAt("lost", 1000)); err != nil {
		t.Fatal(err)
	}
	if _, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(1000), time.UnixMilli(5000), "refused"); err != nil {
		t.Fatal(err)
	}
	if n, err := st.Discard(ctx, "a"); err != nil || n != 1 {
		t.Fatalf("discarded %d %v, want 1", n, err)
	}
	if d, _ := st.DeadLetterSize(ctx, "a"); d != 0 {
		t.Fatalf("dead letter after discard: %d", d)
	}
	if q, _ := st.QueueSize(ctx, "a"); q != 0 {
		t.Fatalf("discard queued %d", q)
	}
	// An empty dead letter: nothing to replay or discard.
	if n, err := st.Replay(ctx, "a"); n != 0 || err != nil {
		t.Fatalf("replay of empty: %d %v", n, err)
	}
	if n, err := st.Discard(ctx, "a"); n != 0 || err != nil {
		t.Fatalf("discard of empty: %d %v", n, err)
	}
}

// AC-4: the dead letter is still there, byte for byte, after the database is closed and opened again.
func TestDeadLetterSurvivesReopen(t *testing.T) {
	st, path := openTemp(t)
	ctx := context.Background()
	payload := []byte{0, 1, 2, 0xff}
	if err := st.Enqueue(ctx, []string{"a"},
		Item{Signal: otlp.Metrics, Encoding: otlp.Protobuf, Payload: payload, ReceivedAt: time.UnixMilli(7)}); err != nil {
		t.Fatal(err)
	}
	if _, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(7), time.UnixMilli(8), "refused"); err != nil {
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
	if d, _ := reopened.DeadLetterSize(ctx, "a"); d != 1 {
		t.Fatalf("dead letter after reopen: %d", d)
	}
	if _, err := reopened.Replay(ctx, "a"); err != nil {
		t.Fatal(err)
	}
	e, ok, err := reopened.Next(ctx, "a")
	if err != nil || !ok || !bytes.Equal(e.Payload, payload) || e.Signal != otlp.Metrics || e.ReceivedAt.UnixMilli() != 7 {
		t.Fatalf("changed after reopen: %+v %v %v", e, ok, err)
	}
}

// A destination removed from the file is reported with its dead letter too.
func TestOrphansCountDeadLetter(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	for _, p := range []string{"x", "y"} {
		if err := st.Enqueue(ctx, []string{"gone"}, item(p)); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := st.MoveToDeadLetter(ctx, "gone", time.UnixMilli(1000), time.UnixMilli(2000), "e"); err != nil {
		t.Fatal(err)
	}
	if err := st.Enqueue(ctx, []string{"gone"}, item("z")); err != nil {
		t.Fatal(err)
	}
	orphans, err := st.Orphans(ctx, nil)
	if err != nil || orphans["gone"] != 3 {
		t.Fatalf("orphans: %v %v", orphans, err)
	}
}

// BR-7: clearing a queue deletes only that destination's queue, never its dead letter or another queue, and a
// delete of an entry read before the clear finds nothing.
func TestClearQueue(t *testing.T) {
	st, _ := openTemp(t)
	defer func() { _ = st.Close() }()
	ctx := context.Background()
	if err := st.Enqueue(ctx, []string{"a"}, receivedAt("dead", 1000)); err != nil {
		t.Fatal(err)
	}
	if _, err := st.MoveToDeadLetter(ctx, "a", time.UnixMilli(1000), time.UnixMilli(5000), "refused"); err != nil {
		t.Fatal(err)
	}
	for _, p := range []string{"one", "two"} {
		if err := st.Enqueue(ctx, []string{"a", "b"}, item(p)); err != nil {
			t.Fatal(err)
		}
	}
	head, _, err := st.Next(ctx, "a")
	if err != nil {
		t.Fatal(err)
	}
	if n, err := st.ClearQueue(ctx, "a"); err != nil || n != 2 {
		t.Fatalf("cleared %d %v, want 2", n, err)
	}
	if err := st.Delete(ctx, head.ID); err != nil {
		t.Fatalf("delete after the clear: %v", err)
	}
	if q, _ := st.QueueSize(ctx, "a"); q != 0 {
		t.Fatalf("queue of a: %d", q)
	}
	if d, _ := st.DeadLetterSize(ctx, "a"); d != 1 {
		t.Fatalf("dead letter of a: %d", d)
	}
	if q, _ := st.QueueSize(ctx, "b"); q != 2 {
		t.Fatalf("queue of b: %d", q)
	}
	if n, err := st.ClearQueue(ctx, "a"); err != nil || n != 0 {
		t.Fatalf("clear of empty: %d %v", n, err)
	}
}

// BoundError keeps a short text and cuts a long one at a whole character.
func TestBoundError(t *testing.T) {
	if got := BoundError("refused"); got != "refused" {
		t.Fatalf("short: %q", got)
	}
	long := strings.Repeat("a", LastErrorBytes-1) + "é" + "tail"
	got := BoundError(long)
	if len(got) != LastErrorBytes-1 || !utf8.ValidString(got) {
		t.Fatalf("long: %d bytes, valid %v", len(got), utf8.ValidString(got))
	}
}
