package config

import (
	"bytes"
	"errors"
	"fmt"
	"io/fs"
	"path/filepath"
	"regexp"
	"strings"
)

// envFileKey names the env file the service reads at start: the macOS LaunchAgent sets it, since launchd has no
// EnvironmentFile; the Linux unit keeps systemd's EnvironmentFile= and leaves it unset.
const envFileKey = "RELAY_ENV_FILE"

var envKeyPattern = regexp.MustCompile(`^[A-Za-z_][A-Za-z0-9_]*$`)

// withEnvFile returns a getenv that also reads the env file named by RELAY_ENV_FILE: a variable of the process's
// environment wins over the file. Unset, getenv is returned as it is; the file missing is no error, as systemd's
// EnvironmentFile=- does. The file is read, never run, and an error never quotes it: it holds the credentials.
func withEnvFile(getenv func(string) string) (func(string) string, error) {
	path := getenv(envFileKey)
	if path == "" {
		return getenv, nil
	}
	if !filepath.IsAbs(path) {
		return getenv, fmt.Errorf("%s: must be an absolute path", envFileKey)
	}
	raw, err := readSmallFile(path)
	if errors.Is(err, fs.ErrNotExist) {
		return getenv, nil
	}
	if err != nil {
		return getenv, fmt.Errorf("%s: %w", envFileKey, err)
	}
	values, err := parseEnvFile(raw)
	if err != nil {
		return getenv, fmt.Errorf("%s %s: %w", envFileKey, path, err)
	}
	return func(key string) string {
		if value := getenv(key); value != "" {
			return value
		}
		return values[key]
	}, nil
}

// parseEnvFile reads KEY=VALUE lines: blank and # lines are ignored, spaces around the key and the value trimmed,
// one pair of matching quotes around the value and a trailing carriage return stripped; the last value of a key
// wins. A line that is not KEY=VALUE is an error naming its number only.
func parseEnvFile(raw []byte) (map[string]string, error) {
	values := map[string]string{}
	var bad []string
	for i, line := range bytes.Split(raw, []byte("\n")) {
		text := strings.TrimSpace(strings.TrimSuffix(string(line), "\r"))
		if text == "" || strings.HasPrefix(text, "#") {
			continue
		}
		key, value, found := strings.Cut(text, "=")
		key = strings.TrimSpace(key)
		if !found || !envKeyPattern.MatchString(key) {
			bad = append(bad, fmt.Sprint(i+1))
			continue
		}
		values[key] = unquote(strings.TrimSpace(value))
	}
	if len(bad) > 0 {
		return nil, fmt.Errorf("not a KEY=VALUE line: line %s", strings.Join(bad, ", "))
	}
	return values, nil
}

// unquote strips one pair of matching single or double quotes around a value.
func unquote(value string) string {
	if len(value) >= 2 && (value[0] == '"' || value[0] == '\'') && value[len(value)-1] == value[0] {
		return value[1 : len(value)-1]
	}
	return value
}
