package autostart

import (
	"context"
	"errors"
	"strings"
	"testing"
)

// fakeRunner answers like systemctl would, and records the calls.
type fakeRunner struct {
	out   string
	err   error
	calls []string
}

func (f *fakeRunner) run(_ context.Context, args ...string) (string, error) {
	f.calls = append(f.calls, strings.Join(args, " "))
	return f.out, f.err
}

// The state is read from the output of is-enabled, which exits non-zero for a disabled unit.
func TestEnabled(t *testing.T) {
	exit1 := errors.New("exit status 1")
	cases := []struct {
		out     string
		err     error
		enabled bool
		unknown bool
	}{
		{out: "enabled\n", enabled: true},
		{out: "disabled\n", err: exit1},
		{out: "", err: ErrUnavailable, unknown: true},
		{out: "", err: errors.New("Failed to connect to bus"), unknown: true},
		{out: "masked\n", err: exit1, unknown: true},
		{out: "static\n", unknown: true},
	}
	for _, c := range cases {
		f := &fakeRunner{out: c.out, err: c.err}
		enabled, err := NewSystemd(Unit, f.run).Enabled(context.Background())
		if (err != nil) != c.unknown || enabled != c.enabled {
			t.Fatalf("%q %v: got %v %v", c.out, c.err, enabled, err)
		}
		if f.calls[0] != "is-enabled telemetry-relay.service" {
			t.Fatalf("call: %q", f.calls[0])
		}
	}
}

// AC-7: turning the start off runs disable, on runs enable, and a failure is returned.
func TestSetEnabled(t *testing.T) {
	f := &fakeRunner{}
	s := NewSystemd(Unit, f.run)
	if err := s.SetEnabled(context.Background(), false); err != nil {
		t.Fatal(err)
	}
	if err := s.SetEnabled(context.Background(), true); err != nil {
		t.Fatal(err)
	}
	if strings.Join(f.calls, ";") != "disable telemetry-relay.service;enable telemetry-relay.service" {
		t.Fatalf("calls: %v", f.calls)
	}
	f.err = ErrUnavailable
	if err := s.SetEnabled(context.Background(), false); !errors.Is(err, ErrUnavailable) {
		t.Fatalf("want unavailable, got %v", err)
	}
}

// A long systemctl message is cut, at a whole character.
func TestBound(t *testing.T) {
	if got := bound(strings.Repeat("x", errorBytes+50)); len(got) != errorBytes+3 {
		t.Fatalf("bound: %d bytes", len(got))
	}
}
