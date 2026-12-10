// Package config reads and validates the relay settings: the RELAY_* variables and the destinations file.
package config

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/netip"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
)

const (
	loopbackHost       = "127.0.0.1"
	anyHost            = "0.0.0.0"
	defaultGRPCListen  = loopbackHost + ":24317"
	defaultHTTPListen  = loopbackHost + ":24318"
	defaultUIListen    = loopbackHost + ":24319"
	mebibyte           = 1 << 20
	maxDestinationFile = mebibyte
)

// ProtocolGRPC and ProtocolHTTP are the OTLP transports of a destination.
const (
	ProtocolGRPC = "grpc"
	ProtocolHTTP = "http"
)

var (
	namePattern     = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,62}$`)
	headerPattern   = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9-]*$`)
	variablePattern = regexp.MustCompile(`\$\{([A-Za-z_][A-Za-z0-9_]*)\}`)
)

// Destination is one OTLP endpoint that receives every item, with its own queue.
type Destination struct {
	Name     string
	Protocol string
	// Endpoint is the base URL: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS,
	// https:// otherwise. OTLP/HTTP appends
	// /v1/<signal>; gRPC uses its host and port.
	Endpoint *url.URL
	// Headers go with every request (HTTP headers or gRPC metadata), their ${VAR} already expanded.
	Headers map[string]string
	Timeout time.Duration
}

// Retry holds the waits between the attempts of one item at one destination, and how long a refused item is
// sent again before it goes to the destination's dead letter.
type Retry struct {
	Initial         time.Duration
	Max             time.Duration
	DeadLetterAfter time.Duration
}

// Config is the validated relay configuration.
type Config struct {
	// GRPCListen and HTTPListen are the OTLP receivers: on 127.0.0.1, or on 0.0.0.0 when AllowedNetworks is set.
	GRPCListen string
	HTTPListen string
	// AllowedNetworks are the networks, besides this machine's loopback, whose connections the OTLP receivers
	// accept; empty, only this machine sends. It never applies to the screen.
	AllowedNetworks []netip.Prefix
	// PlaintextNetworks are the networks, besides the loopback host, where a destination may use plain http://:
	// its host must be an IP address inside one of them, never a name. Empty, plain http:// is loopback only.
	PlaintextNetworks []netip.Prefix
	// UIListen is the address of the screen, the local page that shows the queues and runs the actions.
	UIListen         string
	StateDir         string
	DestinationsFile string
	MaxBodyBytes     int
	ShutdownTimeout  time.Duration
	Retry            Retry
	Destinations     []Destination
}

// DatabasePath is the SQLite file that holds the queues.
func (c Config) DatabasePath() string {
	return filepath.Join(c.StateDir, "relay.db")
}

// Names lists the destination names in the order of the file.
func (c Config) Names() []string {
	names := make([]string, len(c.Destinations))
	for i, d := range c.Destinations {
		names[i] = d.Name
	}
	return names
}

// Load builds the configuration from the environment lookup, with the env file of RELAY_ENV_FILE when it names one,
// and the home folder. It reports every invalid value at once, so a bad setting stops the service at startup.
func Load(getenv func(string) string, home string) (Config, error) {
	if !filepath.IsAbs(home) {
		return Config{}, errors.New("home folder must be an absolute path")
	}
	getenv, err := withEnvFile(getenv)
	if err != nil {
		return Config{}, err
	}
	r := &envReader{getenv: getenv}
	networks, err := parseNetworks("RELAY_ALLOWED_NETWORKS", getenv("RELAY_ALLOWED_NETWORKS"))
	r.check(err)
	plaintext, err := parseNetworks("RELAY_PLAINTEXT_NETWORKS", getenv("RELAY_PLAINTEXT_NETWORKS"))
	r.check(err)
	cfg := Config{
		AllowedNetworks:   networks,
		PlaintextNetworks: plaintext,
		GRPCListen:        r.text("RELAY_GRPC_LISTEN", defaultGRPCListen),
		HTTPListen:        r.text("RELAY_HTTP_LISTEN", defaultHTTPListen),
		UIListen:          r.text("RELAY_UI_LISTEN", defaultUIListen),
		StateDir:          r.text("RELAY_STATE_DIR", defaultStateDir(getenv, home)),
		DestinationsFile:  getenv("RELAY_DESTINATIONS_FILE"),
		MaxBodyBytes:      r.positiveInt("RELAY_MAX_BODY_BYTES", 8*mebibyte),
		ShutdownTimeout:   r.duration("RELAY_SHUTDOWN_TIMEOUT", 10*time.Second),
		Retry: Retry{
			Initial:         r.duration("RELAY_RETRY_INITIAL", time.Second),
			Max:             r.duration("RELAY_RETRY_MAX", 30*time.Second),
			DeadLetterAfter: r.duration("RELAY_DEAD_LETTER_AFTER", 5*time.Minute),
		},
	}
	// Only the receivers may leave the loopback host, and only with a list of networks; the screen never does.
	r.check(checkReceiverListen("RELAY_GRPC_LISTEN", cfg.GRPCListen, networks))
	r.check(checkReceiverListen("RELAY_HTTP_LISTEN", cfg.HTTPListen, networks))
	r.check(checkListen("RELAY_UI_LISTEN", cfg.UIListen, loopbackHost))
	if sameListen(cfg.GRPCListen, cfg.HTTPListen) {
		r.check(errors.New("RELAY_GRPC_LISTEN and RELAY_HTTP_LISTEN must differ"))
	}
	if sameListen(cfg.UIListen, cfg.GRPCListen) || sameListen(cfg.UIListen, cfg.HTTPListen) {
		r.check(errors.New("RELAY_UI_LISTEN must differ from RELAY_GRPC_LISTEN and RELAY_HTTP_LISTEN"))
	}
	if !filepath.IsAbs(cfg.StateDir) {
		r.check(errors.New("RELAY_STATE_DIR: must be an absolute path"))
	}
	if cfg.Retry.Initial > cfg.Retry.Max {
		r.check(errors.New("RELAY_RETRY_INITIAL: must not exceed RELAY_RETRY_MAX"))
	}
	if cfg.DestinationsFile == "" || !filepath.IsAbs(cfg.DestinationsFile) {
		r.check(errors.New("RELAY_DESTINATIONS_FILE: must be the absolute path of the destinations file"))
	} else {
		destinations, err := LoadDestinations(cfg.DestinationsFile, getenv, plaintext)
		r.check(err)
		cfg.Destinations = destinations
	}
	if len(r.errs) > 0 {
		return Config{}, errors.Join(r.errs...)
	}
	return cfg, nil
}

// destinationFile is the JSON form of the destinations file; unknown fields are refused.
type destinationFile struct {
	Destinations []destinationEntry `json:"destinations"`
}

type destinationEntry struct {
	Name     string            `json:"name"`
	Protocol string            `json:"protocol"`
	Endpoint string            `json:"endpoint"`
	Headers  map[string]string `json:"headers"`
	Timeout  string            `json:"timeout"`
}

// LoadDestinations reads and validates the destinations file; ${VAR} in a header value is read from getenv, and
// plain http:// is accepted for a loopback host or an IP address inside one of the plaintext networks.
func LoadDestinations(path string, getenv func(string) string, plaintext []netip.Prefix) ([]Destination, error) {
	raw, err := readSmallFile(path)
	if err != nil {
		return nil, fmt.Errorf("destinations file: %w", err)
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	var file destinationFile
	if err := decoder.Decode(&file); err != nil {
		return nil, fmt.Errorf("destinations file %s: %w", path, err)
	}
	if decoder.More() {
		return nil, fmt.Errorf("destinations file %s: more than one JSON document", path)
	}
	if len(file.Destinations) == 0 {
		return nil, fmt.Errorf("destinations file %s: no destination", path)
	}
	var errs []error
	seen := map[string]bool{}
	destinations := make([]Destination, 0, len(file.Destinations))
	for i, entry := range file.Destinations {
		d, err := entry.validate(getenv, plaintext)
		if err != nil {
			errs = append(errs, fmt.Errorf("destination %d (%q): %w", i+1, entry.Name, err))
			continue
		}
		if seen[d.Name] {
			errs = append(errs, fmt.Errorf("destination %d: name %q repeated", i+1, d.Name))
			continue
		}
		seen[d.Name] = true
		destinations = append(destinations, d)
	}
	if len(errs) > 0 {
		return nil, errors.Join(errs...)
	}
	return destinations, nil
}

// validate checks one entry and returns the destination it describes.
func (e destinationEntry) validate(getenv func(string) string, plaintext []netip.Prefix) (Destination, error) {
	var errs []error
	if !namePattern.MatchString(e.Name) {
		errs = append(errs, errors.New("name: lowercase letters, digits and -, at most 63"))
	}
	if e.Protocol != ProtocolGRPC && e.Protocol != ProtocolHTTP {
		errs = append(errs, errors.New(`protocol: must be "grpc" or "http"`))
	}
	endpoint, err := parseEndpoint(e.Endpoint, e.Protocol, plaintext)
	if err != nil {
		errs = append(errs, err)
	}
	headers, err := expandHeaders(e.Headers, getenv)
	if err != nil {
		errs = append(errs, err)
	}
	timeout := 10 * time.Second
	if e.Timeout != "" {
		timeout, err = time.ParseDuration(e.Timeout)
		if err != nil || timeout <= 0 {
			errs = append(errs, errors.New("timeout: must be a positive duration such as 10s"))
		}
	}
	if len(errs) > 0 {
		return Destination{}, errors.Join(errs...)
	}
	return Destination{Name: e.Name, Protocol: e.Protocol, Endpoint: endpoint, Headers: headers, Timeout: timeout}, nil
}

// parseEndpoint accepts an absolute http(s) URL with no query or fragment. Plain http only reaches a loopback
// host or an IP address of a plaintext network the person listed, so the telemetry crosses a network unencrypted
// only where they allowed it; gRPC also needs an explicit port and no path.
func parseEndpoint(raw, protocol string, plaintext []netip.Prefix) (*url.URL, error) {
	u, err := url.Parse(raw)
	if err != nil || u.Host == "" || (u.Scheme != "http" && u.Scheme != "https") {
		return nil, errors.New("endpoint: must be an absolute http:// or https:// URL")
	}
	if u.User != nil || u.RawQuery != "" || u.Fragment != "" {
		return nil, errors.New("endpoint: no user, query or fragment; credentials go in headers")
	}
	if u.Scheme == "http" && !isLoopback(u.Hostname()) && !inNetworks(u.Hostname(), plaintext) {
		return nil, errors.New(
			"endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use https://")
	}
	if protocol == ProtocolGRPC {
		if u.Port() == "" {
			return nil, errors.New("endpoint: a gRPC endpoint needs its port")
		}
		if strings.Trim(u.Path, "/") != "" {
			return nil, errors.New("endpoint: a gRPC endpoint has no path")
		}
	}
	u.Path = strings.TrimRight(u.Path, "/")
	return u, nil
}

// isLoopback reports whether host is localhost or a loopback address.
func isLoopback(host string) bool {
	if host == "localhost" {
		return true
	}
	ip := net.ParseIP(host)
	return ip != nil && ip.IsLoopback()
}

// inNetworks reports whether host is an IP address inside one of the networks. A host name never matches: what it
// resolves to can change after the start.
func inNetworks(host string, networks []netip.Prefix) bool {
	addr, err := netip.ParseAddr(host)
	if err != nil {
		return false
	}
	addr = addr.Unmap()
	for _, network := range networks {
		if network.Contains(addr) {
			return true
		}
	}
	return false
}

// expandHeaders validates the header names and replaces each ${VAR} with its value; an unset one is an error,
// so a missing credential stops the start instead of sending an empty header.
func expandHeaders(headers map[string]string, getenv func(string) string) (map[string]string, error) {
	out := make(map[string]string, len(headers))
	var errs []error
	for name, value := range headers {
		if !headerPattern.MatchString(name) {
			errs = append(errs, fmt.Errorf("header %q: invalid name", name))
			continue
		}
		expanded := variablePattern.ReplaceAllStringFunc(value, func(ref string) string {
			key := variablePattern.FindStringSubmatch(ref)[1]
			v := getenv(key)
			if v == "" {
				errs = append(errs, fmt.Errorf("header %q: variable %s is not set", name, key))
			}
			return v
		})
		if strings.ContainsAny(expanded, "\r\n") {
			errs = append(errs, fmt.Errorf("header %q: line break in the value", name))
			continue
		}
		out[strings.ToLower(name)] = expanded
	}
	if len(errs) > 0 {
		return nil, errors.Join(errs...)
	}
	return out, nil
}

// readSmallFile reads a regular file of at most maxDestinationFile bytes.
func readSmallFile(path string) ([]byte, error) {
	info, err := os.Stat(path)
	if err != nil {
		return nil, err
	}
	if !info.Mode().IsRegular() {
		return nil, fmt.Errorf("%s: not a regular file", path)
	}
	if info.Size() > maxDestinationFile {
		return nil, fmt.Errorf("%s: larger than %d bytes", path, maxDestinationFile)
	}
	return os.ReadFile(path)
}

// checkReceiverListen checks the address of an OTLP receiver: 127.0.0.1, or 0.0.0.0 once a list of allowed
// networks is set, so each connection is checked against it.
func checkReceiverListen(key, listen string, networks []netip.Prefix) error {
	if len(networks) > 0 {
		return checkListen(key, listen, loopbackHost, anyHost)
	}
	if host, _, err := net.SplitHostPort(listen); err == nil && host == anyHost {
		return fmt.Errorf("%s: host %s needs RELAY_ALLOWED_NETWORKS; without it the host must be %s", key, anyHost,
			loopbackHost)
	}
	return checkListen(key, listen, loopbackHost)
}

// checkListen accepts only one of the given IPv4 literals with an explicit port: a name such as localhost could
// resolve to another address.
func checkListen(key, listen string, hosts ...string) error {
	host, portText, err := net.SplitHostPort(listen)
	if err != nil {
		return fmt.Errorf("%s: %w", key, err)
	}
	if !slices.Contains(hosts, host) {
		return fmt.Errorf("%s: host must be %s", key, strings.Join(hosts, " or "))
	}
	port, err := strconv.Atoi(portText)
	if err != nil || port < 0 || port > 65535 {
		return fmt.Errorf("%s: port must be between 0 and 65535", key)
	}
	return nil
}

// sameListen reports whether two listen addresses would take the same port: the same address, or the same
// fixed port with one of them on 0.0.0.0, which also holds it on 127.0.0.1.
func sameListen(a, b string) bool {
	if a == b {
		return true
	}
	hostA, portA, errA := net.SplitHostPort(a)
	hostB, portB, errB := net.SplitHostPort(b)
	if errA != nil || errB != nil || portA != portB || portA == "0" {
		return false
	}
	return hostA == anyHost || hostB == anyHost
}

// parseNetworks reads the setting key (RELAY_ALLOWED_NETWORKS, RELAY_PLAINTEXT_NETWORKS): comma-separated CIDR
// networks (IPv4 or IPv6), spaces around each one allowed. Blank is the empty list; an entry that is not a CIDR
// network, an empty one included, is an error naming key. An address with host bits, such as 192.168.0.42/24,
// stands for its network.
func parseNetworks(key, raw string) ([]netip.Prefix, error) {
	if strings.TrimSpace(raw) == "" {
		return nil, nil
	}
	var networks []netip.Prefix
	var bad []string
	for _, entry := range strings.Split(raw, ",") {
		entry = strings.TrimSpace(entry)
		prefix, err := netip.ParsePrefix(entry)
		if err != nil {
			bad = append(bad, strconv.Quote(entry))
			continue
		}
		networks = append(networks, prefix.Masked())
	}
	if len(bad) > 0 {
		return nil, fmt.Errorf("%s: not a CIDR network such as 192.168.0.0/24: %s", key, strings.Join(bad, ", "))
	}
	return networks, nil
}

// defaultStateDir follows the XDG base directory rule: a relative XDG_STATE_HOME counts as unset.
func defaultStateDir(getenv func(string) string, home string) string {
	stateHome := getenv("XDG_STATE_HOME")
	if !filepath.IsAbs(stateHome) {
		stateHome = filepath.Join(home, ".local", "state")
	}
	return filepath.Join(stateHome, "telemetry-relay")
}

// envReader reads typed values with defaults and collects every parsing error.
type envReader struct {
	getenv func(string) string
	errs   []error
}

// check records an error when there is one.
func (r *envReader) check(err error) {
	if err != nil {
		r.errs = append(r.errs, err)
	}
}

// text returns the variable or its default.
func (r *envReader) text(key, fallback string) string {
	if value := r.getenv(key); value != "" {
		return value
	}
	return fallback
}

// duration returns a positive duration from the variable or its default.
func (r *envReader) duration(key string, fallback time.Duration) time.Duration {
	raw := r.getenv(key)
	if raw == "" {
		return fallback
	}
	value, err := time.ParseDuration(raw)
	if err != nil || value <= 0 {
		r.check(fmt.Errorf("%s: must be a positive duration", key))
		return fallback
	}
	return value
}

// positiveInt returns a positive integer from the variable or its default.
func (r *envReader) positiveInt(key string, fallback int) int {
	raw := r.getenv(key)
	if raw == "" {
		return fallback
	}
	value, err := strconv.Atoi(raw)
	if err != nil || value <= 0 {
		r.check(fmt.Errorf("%s: must be a positive integer", key))
		return fallback
	}
	return value
}
