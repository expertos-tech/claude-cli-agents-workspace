// Package autostart reads and changes whether the service starts at login, through systemctl --user.
package autostart

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"os/exec"
	"strings"
	"time"
)

// Unit is the systemd --user unit of the service.
const Unit = "telemetry-relay.service"

// commandTimeout bounds every systemctl call, so a hung user manager never holds the screen.
const commandTimeout = 5 * time.Second

// errorBytes bounds the systemctl message an error carries.
const errorBytes = 300

// ErrUnavailable means systemctl --user cannot answer here: not installed, or no user manager.
var ErrUnavailable = errors.New("systemctl --user is not available")

// Runner runs systemctl --user with the arguments and returns its standard output.
type Runner func(ctx context.Context, args ...string) (string, error)

// Systemd reads and sets the start at login of one unit.
type Systemd struct {
	unit string
	run  Runner
}

// NewSystemd controls the unit with the given runner; nil runs the real systemctl.
func NewSystemd(unit string, run Runner) *Systemd {
	if run == nil {
		run = runSystemctl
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

// runSystemctl runs systemctl --user with no shell and a timeout, and turns its failures into short errors.
func runSystemctl(ctx context.Context, args ...string) (string, error) {
	ctx, cancel := context.WithTimeout(ctx, commandTimeout)
	defer cancel()
	cmd := exec.CommandContext(ctx, "systemctl", append([]string{"--user"}, args...)...)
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
		return stdout.String(), fmt.Errorf("systemctl --user %s: %s", strings.Join(args, " "), bound(message))
	}
	return stdout.String(), nil
}

// bound cuts a message to errorBytes, at a whole character.
func bound(text string) string {
	if len(text) <= errorBytes {
		return text
	}
	return strings.ToValidUTF8(text[:errorBytes], "") + "..."
}
