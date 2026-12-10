// Package autostart reads and changes whether the service starts at login: through systemctl --user on Linux, through
// launchctl on macOS, where it also stops the service.
package autostart

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"os/exec"
	"strconv"
	"strings"
	"time"
)

// Unit is the systemd --user unit of the service.
const Unit = "telemetry-relay.service"

// Label is the launchd label of the service on macOS: its LaunchAgent and the identifier of its signature.
const Label = "com.aiworkspace.telemetry-relay"

// commandTimeout bounds every systemctl and launchctl call, so a hung service manager never holds the screen.
const commandTimeout = 5 * time.Second

// errorBytes bounds the message of the service manager an error carries.
const errorBytes = 300

// ErrUnavailable means the service manager cannot answer here: systemctl --user or launchctl not installed, or no
// user manager.
var ErrUnavailable = errors.New("the service manager is not available")

// Runner runs the service manager (systemctl --user, or launchctl) with the arguments and returns its standard
// output.
type Runner func(ctx context.Context, args ...string) (string, error)

// Systemd reads and sets the start at login of one unit.
type Systemd struct {
	unit string
	run  Runner
}

// NewSystemd controls the unit with the given runner; nil runs the real systemctl.
func NewSystemd(unit string, run Runner) *Systemd {
	if run == nil {
		run = command("systemctl", "--user")
	}
	return &Systemd{unit: unit, run: run}
}

// Enabled reports whether the unit starts at login. An error means the state is unknown.
func (s *Systemd) Enabled(ctx context.Context) (bool, error) {
	out, err := s.run(ctx, "is-enabled", s.unit)
	// is-enabled exits non-zero for a disabled unit, so the answer is read from its output first.
	switch strings.TrimSpace(out) {
	case "enabled", "enabled-runtime", "alias":
		return true, nil
	case "disabled":
		return false, nil
	}
	if err == nil {
		err = fmt.Errorf("unexpected state %q", bound(strings.TrimSpace(out)))
	}
	return false, err
}

// SetEnabled turns the start at login on or off; the running service is not started or stopped.
func (s *Systemd) SetEnabled(ctx context.Context, enabled bool) error {
	verb := "disable"
	if enabled {
		verb = "enable"
	}
	_, err := s.run(ctx, verb, s.unit)
	return err
}

// StartCommand is the command that starts the stopped service, as the screen shows it.
func (s *Systemd) StartCommand() string {
	return "systemctl --user start " + strings.TrimSuffix(s.unit, ".service")
}

// Launchd reads and sets the start at login of one LaunchAgent of the user's GUI session, and stops it.
type Launchd struct {
	label string
	uid   int
	run   Runner
}

// NewLaunchd controls the label in the GUI session of uid with the given runner; nil runs the real launchctl.
func NewLaunchd(label string, uid int, run Runner) *Launchd {
	if run == nil {
		run = command("launchctl")
	}
	return &Launchd{label: label, uid: uid, run: run}
}

// domain is the GUI session of the user, gui/<uid>; target is the service in it.
func (l *Launchd) domain() string { return fmt.Sprintf("gui/%d", l.uid) }
func (l *Launchd) target() string { return l.domain() + "/" + l.label }

// Enabled reports whether the LaunchAgent starts at login, from launchctl print-disabled: listed as disabled (or
// true, on older macOS) is off, listed as enabled (or false) or absent is on, the plist setting no Disabled key. An
// error means the state is unknown.
func (l *Launchd) Enabled(ctx context.Context) (bool, error) {
	out, err := l.run(ctx, "print-disabled", l.domain())
	if err != nil {
		return false, err
	}
	quoted := strconv.Quote(l.label)
	for _, line := range strings.Split(out, "\n") {
		name, state, found := strings.Cut(strings.TrimSpace(line), "=>")
		if !found || strings.TrimSpace(name) != quoted {
			continue
		}
		switch strings.TrimSpace(state) {
		case "disabled", "true":
			return false, nil
		case "enabled", "false":
			return true, nil
		}
		return false, fmt.Errorf("unexpected state %q", bound(strings.TrimSpace(state)))
	}
	return true, nil
}

// SetEnabled turns the start at login on or off; the running service is not started or stopped.
func (l *Launchd) SetEnabled(ctx context.Context, enabled bool) error {
	verb := "disable"
	if enabled {
		verb = "enable"
	}
	_, err := l.run(ctx, verb, l.target())
	return err
}

// Stop unloads the LaunchAgent, so launchd does not start it again until the next login or a bootstrap; launchd
// ends the process with SIGTERM.
func (l *Launchd) Stop(ctx context.Context) error {
	_, err := l.run(ctx, "bootout", l.target())
	return err
}

// StartCommand is the command that loads and starts the service again after a stop, as the screen shows it.
func (l *Launchd) StartCommand() string {
	return "launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/" + l.label + ".plist"
}

// command returns a Runner of the program with its leading arguments, run with no shell and a timeout, its
// failures turned into short errors.
func command(program string, leading ...string) Runner {
	return func(ctx context.Context, args ...string) (string, error) {
		ctx, cancel := context.WithTimeout(ctx, commandTimeout)
		defer cancel()
		all := append(append([]string{}, leading...), args...)
		cmd := exec.CommandContext(ctx, program, all...)
		var stdout, stderr bytes.Buffer
		cmd.Stdout = &stdout
		cmd.Stderr = &stderr
		err := cmd.Run()
		if errors.Is(err, exec.ErrNotFound) {
			return "", ErrUnavailable
		}
		if err != nil {
			message := strings.TrimSpace(stderr.String())
			if message == "" {
				message = err.Error()
			}
			return stdout.String(), fmt.Errorf("%s %s: %s", program, strings.Join(all, " "), bound(message))
		}
		return stdout.String(), nil
	}
}

// bound cuts a message to errorBytes, at a whole character.
func bound(text string) string {
	if len(text) <= errorBytes {
		return text
	}
	return strings.ToValidUTF8(text[:errorBytes], "") + "..."
}
