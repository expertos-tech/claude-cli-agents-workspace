// Package store keeps the queue and the dead letter of each destination in one SQLite file, so what was received
// and not delivered survives a restart of the service or of the machine.
package store

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"

	"telemetry-relay/internal/otlp"

	_ "modernc.org/sqlite" // the pure-Go SQLite driver, registered as "sqlite"
)

const schema = `
CREATE TABLE IF NOT EXISTS queue (
	id          INTEGER PRIMARY KEY AUTOINCREMENT,
	destination TEXT    NOT NULL,
	signal      TEXT    NOT NULL,
	encoding    TEXT    NOT NULL,
	payload     BLOB    NOT NULL,
	received_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS queue_by_destination ON queue (destination, id);
CREATE TABLE IF NOT EXISTS dead_letter (
	id          INTEGER PRIMARY KEY AUTOINCREMENT,
	destination TEXT    NOT NULL,
	signal      TEXT    NOT NULL,
	encoding    TEXT    NOT NULL,
	payload     BLOB    NOT NULL,
	received_at INTEGER NOT NULL,
	dead_at     INTEGER NOT NULL,
	last_error  TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS dead_letter_by_destination ON dead_letter (destination, id);
`

// LastErrorBytes bounds the error kept with each dead letter entry, and the last error the relay reports.
const LastErrorBytes = 1024

// Item is one payload as received, before the fan-out.
type Item struct {
	Signal     otlp.Signal
	Encoding   otlp.Encoding
	Payload    []byte
	ReceivedAt time.Time
}

// Entry is one item in the queue of one destination.
type Entry struct {
	ID          int64
	Destination string
	Item
}

// Store is the SQLite file of the queues.
type Store struct {
	db *sql.DB
}

// Open creates or opens the database at path, readable only by the user, and makes sure its schema exists.
func Open(path string) (*Store, error) {
	if err := os.MkdirAll(filepath.Dir(path), 0o700); err != nil {
		return nil, err
	}
	file, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o600)
	if err != nil {
		return nil, err
	}
	if err := file.Close(); err != nil {
		return nil, err
	}
	// FULL synchronous writes make an acknowledged item survive a power loss, not only a crash of the process.
	dsn := "file:" + path + "?_pragma=journal_mode(WAL)&_pragma=synchronous(FULL)&_pragma=busy_timeout(5000)"
	db, err := sql.Open("sqlite", dsn)
	if err != nil {
		return nil, err
	}
	// One connection serializes the writers, which SQLite would do anyway, and avoids busy errors.
	db.SetMaxOpenConns(1)
	if _, err := db.Exec(schema); err != nil {
		_ = db.Close()
		return nil, fmt.Errorf("schema of %s: %w", path, err)
	}
	return &Store{db: db}, nil
}

// Close closes the database.
func (s *Store) Close() error {
	return s.db.Close()
}

// Enqueue puts the item at the end of the queue of every destination, in one transaction: either every queue
// holds it or none does.
func (s *Store) Enqueue(ctx context.Context, destinations []string, item Item) error {
	if !item.Signal.Valid() || !item.Encoding.Valid() {
		return fmt.Errorf("invalid item: signal %q, encoding %q", item.Signal, item.Encoding)
	}
	if len(destinations) == 0 {
		return errors.New("no destination")
	}
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer func() { _ = tx.Rollback() }()
	stmt, err := tx.PrepareContext(ctx,
		`INSERT INTO queue (destination, signal, encoding, payload, received_at) VALUES (?, ?, ?, ?, ?)`)
	if err != nil {
		return err
	}
	defer func() { _ = stmt.Close() }()
	for _, name := range destinations {
		if _, err := stmt.ExecContext(ctx, name, string(item.Signal), string(item.Encoding), item.Payload,
			item.ReceivedAt.UnixMilli()); err != nil {
			return err
		}
	}
	return tx.Commit()
}

// Next returns the oldest entry of the destination's queue; false when the queue is empty.
func (s *Store) Next(ctx context.Context, destination string) (Entry, bool, error) {
	row := s.db.QueryRowContext(ctx,
		`SELECT id, signal, encoding, payload, received_at FROM queue WHERE destination = ? ORDER BY id LIMIT 1`,
		destination)
	var (
		e          Entry
		signal     string
		encoding   string
		receivedAt int64
	)
	err := row.Scan(&e.ID, &signal, &encoding, &e.Payload, &receivedAt)
	if errors.Is(err, sql.ErrNoRows) {
		return Entry{}, false, nil
	}
	if err != nil {
		return Entry{}, false, err
	}
	e.Destination = destination
	e.Signal = otlp.Signal(signal)
	e.Encoding = otlp.Encoding(encoding)
	e.ReceivedAt = time.UnixMilli(receivedAt)
	return e, true, nil
}

// Delete removes a delivered entry.
func (s *Store) Delete(ctx context.Context, id int64) error {
	_, err := s.db.ExecContext(ctx, `DELETE FROM queue WHERE id = ?`, id)
	return err
}

// QueueSize returns how many entries wait in the destination's queue.
func (s *Store) QueueSize(ctx context.Context, destination string) (int, error) {
	var n int
	err := s.db.QueryRowContext(ctx, `SELECT COUNT(*) FROM queue WHERE destination = ?`, destination).Scan(&n)
	return n, err
}

// DeadLetterSize returns how many entries the destination's dead letter holds.
func (s *Store) DeadLetterSize(ctx context.Context, destination string) (int, error) {
	var n int
	err := s.db.QueryRowContext(ctx, `SELECT COUNT(*) FROM dead_letter WHERE destination = ?`, destination).Scan(&n)
	return n, err
}

// MoveToDeadLetter moves every entry of the destination's queue received at or before cutoff to its dead letter,
// with the time and the error of the refusal, in one transaction, and returns how many moved.
func (s *Store) MoveToDeadLetter(ctx context.Context, destination string, cutoff, deadAt time.Time,
	lastError string) (int, error) {
	lastError = BoundError(lastError)
	return s.move(ctx,
		`INSERT INTO dead_letter (destination, signal, encoding, payload, received_at, dead_at, last_error)
		 SELECT destination, signal, encoding, payload, received_at, ?, ? FROM queue
		 WHERE destination = ? AND received_at <= ? ORDER BY id`,
		[]any{deadAt.UnixMilli(), lastError, destination, cutoff.UnixMilli()},
		`DELETE FROM queue WHERE destination = ? AND received_at <= ?`,
		[]any{destination, cutoff.UnixMilli()})
}

// BoundError cuts an error text to LastErrorBytes, at a whole character.
func BoundError(text string) string {
	if len(text) <= LastErrorBytes {
		return text
	}
	return strings.ToValidUTF8(text[:LastErrorBytes], "")
}

// Replay moves the whole dead letter of the destination back to the end of its queue, in its order, and returns
// how many moved. Each entry keeps the time it was received.
func (s *Store) Replay(ctx context.Context, destination string) (int, error) {
	return s.move(ctx,
		`INSERT INTO queue (destination, signal, encoding, payload, received_at)
		 SELECT destination, signal, encoding, payload, received_at FROM dead_letter
		 WHERE destination = ? ORDER BY id`,
		[]any{destination},
		`DELETE FROM dead_letter WHERE destination = ?`,
		[]any{destination})
}

// Discard deletes the whole dead letter of the destination and returns how many entries it held.
func (s *Store) Discard(ctx context.Context, destination string) (int, error) {
	res, err := s.db.ExecContext(ctx, `DELETE FROM dead_letter WHERE destination = ?`, destination)
	if err != nil {
		return 0, err
	}
	n, err := res.RowsAffected()
	return int(n), err
}

// ClearQueue deletes every entry waiting in the destination's queue, sending nothing, and returns how many it
// held. It is safe while the destination's sender runs: the entry it is sending is already read, and its delete
// after the send finds nothing.
func (s *Store) ClearQueue(ctx context.Context, destination string) (int, error) {
	res, err := s.db.ExecContext(ctx, `DELETE FROM queue WHERE destination = ?`, destination)
	if err != nil {
		return 0, err
	}
	n, err := res.RowsAffected()
	return int(n), err
}

// move copies rows with copySQL and deletes them with deleteSQL in one transaction; both must select the same
// rows. It returns how many rows were copied.
func (s *Store) move(ctx context.Context, copySQL string, copyArgs []any, deleteSQL string,
	deleteArgs []any) (int, error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return 0, err
	}
	defer func() { _ = tx.Rollback() }()
	res, err := tx.ExecContext(ctx, copySQL, copyArgs...)
	if err != nil {
		return 0, err
	}
	copied, err := res.RowsAffected()
	if err != nil {
		return 0, err
	}
	res, err = tx.ExecContext(ctx, deleteSQL, deleteArgs...)
	if err != nil {
		return 0, err
	}
	deleted, err := res.RowsAffected()
	if err != nil {
		return 0, err
	}
	if copied != deleted {
		return 0, fmt.Errorf("move: copied %d entries but would delete %d", copied, deleted)
	}
	return int(copied), tx.Commit()
}

// Orphans returns the destinations that still hold entries, queued or in their dead letter, but are not in
// names: a destination removed from the file keeps its entries until it comes back.
func (s *Store) Orphans(ctx context.Context, names []string) (map[string]int, error) {
	known := map[string]bool{}
	for _, n := range names {
		known[n] = true
	}
	rows, err := s.db.QueryContext(ctx, `SELECT destination, COUNT(*) FROM (
		SELECT destination FROM queue UNION ALL SELECT destination FROM dead_letter) GROUP BY destination`)
	if err != nil {
		return nil, err
	}
	defer func() { _ = rows.Close() }()
	orphans := map[string]int{}
	for rows.Next() {
		var (
			name  string
			count int
		)
		if err := rows.Scan(&name, &count); err != nil {
			return nil, err
		}
		if !known[name] {
			orphans[name] = count
		}
	}
	return orphans, rows.Err()
}
