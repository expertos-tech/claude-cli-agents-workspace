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

// The start command the screen shows on Linux is today's.
func TestSystemdStartCommand(t *testing.T) {
	if got := NewSystemd(Unit, nil).StartCommand(); got != "systemctl --user start telemetry-relay" {
		t.Fatalf("start command: %q", got)
	}
}

// AC-11 (BR-13): the start at login on macOS is read from launchctl print-disabled, in its newer and older forms; a
// label not listed is on, a failure is unknown.
func TestLaunchdEnabled(t *testing.T) {
	listing := func(state string) string {
		return "disabled services = {\n\t\"com.apple.other\" => disabled\n\t\"" + Label + "\" => " + state + "\n}\n"
	}
	cases := []struct {
		out     string
		err     error
		enabled bool
		unknown bool
	}{
		{out: listing("disabled")},
		{out: listing("true")},
		{out: listing("enabled"), enabled: true},
		{out: listing("false"), enabled: true},
		{out: "disabled services = {\n\t\"com.apple.other\" => disabled\n}\n", enabled: true},
		{out: "disabled services = {\n\t\"" + Label + ".other\" => disabled\n}\n", enabled: true},
		{out: listing("maybe"), unknown: true},
		{err: ErrUnavailable, unknown: true},
		{out: "", err: errors.New("Could not print"), unknown: true},
	}
	for _, c := range cases {
		f := &fakeRunner{out: c.out, err: c.err}
		enabled, err := NewLaunchd(Label, 501, f.run).Enabled(context.Background())
		if (err != nil) != c.unknown || enabled != c.enabled {
			t.Fatalf("%q %v: got %v %v", c.out, c.err, enabled, err)
		}
		if f.calls[0] != "print-disabled gui/501" {
			t.Fatalf("call: %q", f.calls[0])
		}
	}
}

// AC-11 (BR-13): turning the start at login off runs launchctl disable, on runs enable, and a failure is returned.
func TestLaunchdSetEnabled(t *testing.T) {
	f := &fakeRunner{}
	l := NewLaunchd(Label, 501, f.run)
	if err := l.SetEnabled(context.Background(), false); err != nil {
		t.Fatal(err)
	}
	if err := l.SetEnabled(context.Background(), true); err != nil {
		t.Fatal(err)
	}
	want := "disable gui/501/com.aiworkspace.telemetry-relay;enable gui/501/com.aiworkspace.telemetry-relay"
	if strings.Join(f.calls, ";") != want {
		t.Fatalf("calls: %v", f.calls)
	}
	f.err = errors.New("Not privileged")
	if err := l.SetEnabled(context.Background(), true); err == nil {
		t.Fatal("want the error")
	}
}

// AC-11 (BR-13): the stop on macOS unloads the LaunchAgent, and the start command loads it again.
func TestLaunchdStop(t *testing.T) {
	f := &fakeRunner{}
	l := NewLaunchd(Label, 501, f.run)
	if err := l.Stop(context.Background()); err != nil {
		t.Fatal(err)
	}
	if strings.Join(f.calls, ";") != "bootout gui/501/com.aiworkspace.telemetry-relay" {
		t.Fatalf("calls: %v", f.calls)
	}
	f.err = errors.New("No such process")
	if err := l.Stop(context.Background()); err == nil {
		t.Fatal("want the error")
	}
	want := "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist"
	if got := l.StartCommand(); got != want {
		t.Fatalf("start command: %q", got)
	}
}

// The real runner reports a missing program as unavailable, and a failing one with its message and arguments.
func TestCommand(t *testing.T) {
	if _, err := command("telemetry-relay-no-such-program")(context.Background(), "x"); !errors.Is(err, ErrUnavailable) {
		t.Fatalf("missing: %v", err)
	}
	_, err := command("sh", "-c")(context.Background(), "echo boom >&2; exit 3")
	if err == nil || !strings.Contains(err.Error(), "sh -c echo boom >&2; exit 3: boom") {
		t.Fatalf("failure: %v", err)
	}
}
