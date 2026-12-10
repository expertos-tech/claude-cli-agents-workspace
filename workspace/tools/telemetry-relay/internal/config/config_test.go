package config

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// env builds a getenv over a map.
func env(values map[string]string) func(string) string {
	return func(key string) string { return values[key] }
}

// writeFile writes content to a file of a temporary folder and returns its path.
func writeFile(t *testing.T, content string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "destinations.json")
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

const twoDestinations = `{"destinations": [
  {"name": "observability", "protocol": "grpc", "endpoint": "http://127.0.0.1:4317"},
  {"name": "backup", "protocol": "http", "endpoint": "https://otlp.example.com/otlp/",
   "headers": {"Authorization": "Bearer ${BACKUP_TOKEN}"}, "timeout": "3s"}
]}`

// BR-2, BR-3: the defaults listen on the loopback host, on the tool's own ports, and every destination is read.
func TestLoadDefaultsAndDestinations(t *testing.T) {
	path := writeFile(t, twoDestinations)
	cfg, err := Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE": path,
		"BACKUP_TOKEN":            "secret-value",
	}), "/home/someone")
	if err != nil {
		t.Fatal(err)
	}
	if cfg.GRPCListen != "127.0.0.1:24317" || cfg.HTTPListen != "127.0.0.1:24318" {
		t.Fatalf("listen: %s %s", cfg.GRPCListen, cfg.HTTPListen)
	}
	if cfg.DatabasePath() != "/home/someone/.local/state/telemetry-relay/relay.db" {
		t.Fatalf("database: %s", cfg.DatabasePath())
	}
	if got := strings.Join(cfg.Names(), ","); got != "observability,backup" {
		t.Fatalf("names: %s", got)
	}
	backup := cfg.Destinations[1]
	if backup.Headers["authorization"] != "Bearer secret-value" {
		t.Fatalf("header not expanded: %v", backup.Headers)
	}
	if backup.Endpoint.Path != "/otlp" || backup.Timeout != 3*time.Second {
		t.Fatalf("endpoint %s timeout %s", backup.Endpoint, backup.Timeout)
	}
	if cfg.Destinations[0].Timeout != 10*time.Second {
		t.Fatalf("default timeout: %s", cfg.Destinations[0].Timeout)
	}
	// BR-5: a refused item is sent again for 5 minutes before it goes to the dead letter.
	if cfg.Retry.DeadLetterAfter != 5*time.Minute {
		t.Fatalf("dead letter after: %s", cfg.Retry.DeadLetterAfter)
	}
}

// BR-5: the time before the dead letter can be set, and a value that is not a positive duration stops the start.
func TestLoadDeadLetterAfter(t *testing.T) {
	path := writeFile(t, twoDestinations)
	cfg, err := Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE": path, "BACKUP_TOKEN": "x", "RELAY_DEAD_LETTER_AFTER": "90s",
	}), "/home/someone")
	if err != nil || cfg.Retry.DeadLetterAfter != 90*time.Second {
		t.Fatalf("dead letter after: %s %v", cfg.Retry.DeadLetterAfter, err)
	}
	for _, bad := range []string{"0s", "-1m", "soon"} {
		_, err := Load(env(map[string]string{
			"RELAY_DESTINATIONS_FILE": path, "BACKUP_TOKEN": "x", "RELAY_DEAD_LETTER_AFTER": bad,
		}), "/home/someone")
		if err == nil || !strings.Contains(err.Error(), "RELAY_DEAD_LETTER_AFTER") {
			t.Fatalf("%s: got %v", bad, err)
		}
	}
}

// BR-2: a listen address off the loopback host, or the same one twice, stops the start.
func TestLoadRefusesNonLoopbackListen(t *testing.T) {
	path := writeFile(t, twoDestinations)
	_, err := Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE": path,
		"BACKUP_TOKEN":            "x",
		"RELAY_GRPC_LISTEN":       "0.0.0.0:24317",
		"RELAY_HTTP_LISTEN":       "localhost:24318",
	}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), "RELAY_GRPC_LISTEN") ||
		!strings.Contains(err.Error(), "RELAY_HTTP_LISTEN") {
		t.Fatalf("want both listen errors, got %v", err)
	}
	_, err = Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE": path, "BACKUP_TOKEN": "x",
		"RELAY_GRPC_LISTEN": "127.0.0.1:24400", "RELAY_HTTP_LISTEN": "127.0.0.1:24400",
	}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), "must differ") {
		t.Fatalf("want must differ, got %v", err)
	}
}

// BR-6, BR-9: the screen listens on the loopback host, on its own port by default; another loopback port is
// taken, and a host off the loopback or a port of the OTLP listeners stops the start.
func TestLoadUIListen(t *testing.T) {
	path := writeFile(t, twoDestinations)
	base := map[string]string{"RELAY_DESTINATIONS_FILE": path, "BACKUP_TOKEN": "x"}
	with := func(key, value string) map[string]string {
		values := map[string]string{key: value}
		for k, v := range base {
			values[k] = v
		}
		return values
	}
	cfg, err := Load(env(base), "/home/someone")
	if err != nil || cfg.UIListen != "127.0.0.1:24319" {
		t.Fatalf("default: %q %v", cfg.UIListen, err)
	}
	cfg, err = Load(env(with("RELAY_UI_LISTEN", "127.0.0.1:25000")), "/home/someone")
	if err != nil || cfg.UIListen != "127.0.0.1:25000" {
		t.Fatalf("set: %q %v", cfg.UIListen, err)
	}
	for _, bad := range []string{"0.0.0.0:24319", "localhost:24319", "127.0.0.1", "127.0.0.1:70000"} {
		_, err := Load(env(with("RELAY_UI_LISTEN", bad)), "/home/someone")
		if err == nil || !strings.Contains(err.Error(), "RELAY_UI_LISTEN") {
			t.Fatalf("%s: got %v", bad, err)
		}
	}
	for _, taken := range []string{"127.0.0.1:24317", "127.0.0.1:24318"} {
		_, err := Load(env(with("RELAY_UI_LISTEN", taken)), "/home/someone")
		if err == nil || !strings.Contains(err.Error(), "RELAY_UI_LISTEN must differ") {
			t.Fatalf("%s: got %v", taken, err)
		}
	}
}

// The destinations file is required, and a bad setting is reported with the others at once.
func TestLoadRequiresDestinationsFile(t *testing.T) {
	_, err := Load(env(map[string]string{"RELAY_RETRY_INITIAL": "nope"}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), "RELAY_DESTINATIONS_FILE") ||
		!strings.Contains(err.Error(), "RELAY_RETRY_INITIAL") {
		t.Fatalf("got %v", err)
	}
	_, err = Load(env(map[string]string{"RELAY_DESTINATIONS_FILE": "/nowhere/destinations.json"}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), "destinations file") {
		t.Fatalf("got %v", err)
	}
}

// BR-3: a file that is not a valid list of destinations stops the start, naming each problem.
func TestLoadDestinationsRefusals(t *testing.T) {
	cases := map[string]struct {
		content string
		want    string
	}{
		"unknown field":   {`{"destinations": [{"name": "a", "protocol": "grpc", "endpoint": "http://127.0.0.1:1", "x": 1}]}`, "unknown field"},
		"empty":           {`{"destinations": []}`, "no destination"},
		"two documents":   {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:1"}]} {}`, "more than one"},
		"bad name":        {`{"destinations": [{"name": "A B", "protocol": "http", "endpoint": "http://127.0.0.1:1"}]}`, "name:"},
		"repeated name":   {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:1"}, {"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:2"}]}`, "repeated"},
		"bad protocol":    {`{"destinations": [{"name": "a", "protocol": "kafka", "endpoint": "http://127.0.0.1:1"}]}`, "protocol"},
		"plain http away": {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://otlp.example.com"}]}`, "only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS"},
		"user in url":     {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "https://u:p@otlp.example.com"}]}`, "credentials go in headers"},
		"grpc no port":    {`{"destinations": [{"name": "a", "protocol": "grpc", "endpoint": "https://otlp.example.com"}]}`, "needs its port"},
		"grpc path":       {`{"destinations": [{"name": "a", "protocol": "grpc", "endpoint": "https://otlp.example.com:4317/x"}]}`, "no path"},
		"unset variable":  {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:1", "headers": {"x-key": "${MISSING}"}}]}`, "MISSING is not set"},
		"bad header name": {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:1", "headers": {"bad name": "v"}}]}`, "invalid name"},
		"bad timeout":     {`{"destinations": [{"name": "a", "protocol": "http", "endpoint": "http://127.0.0.1:1", "timeout": "-1s"}]}`, "timeout"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			_, err := LoadDestinations(writeFile(t, tc.content), env(nil), nil)
			if err == nil || !strings.Contains(err.Error(), tc.want) {
				t.Fatalf("want %q, got %v", tc.want, err)
			}
		})
	}
}

// A header value with a line break after expansion is refused: it could inject another header.
func TestExpandHeadersRefusesLineBreak(t *testing.T) {
	_, err := expandHeaders(map[string]string{"x-key": "${V}"}, env(map[string]string{"V": "a\r\nX-Other: b"}))
	if err == nil || !strings.Contains(err.Error(), "line break") {
		t.Fatalf("got %v", err)
	}
}

// localhost and the IPv6 loopback are loopback hosts for plain http.
func TestIsLoopback(t *testing.T) {
	for host, want := range map[string]bool{"localhost": true, "127.0.0.1": true, "::1": true, "10.0.0.1": false, "example.com": false} {
		if isLoopback(host) != want {
			t.Fatalf("%s: want %v", host, want)
		}
	}
}

// loadWith loads the configuration with the destinations file and the given settings.
func loadWith(t *testing.T, settings map[string]string) (Config, error) {
	t.Helper()
	values := map[string]string{"RELAY_DESTINATIONS_FILE": writeFile(t, twoDestinations), "BACKUP_TOKEN": "x"}
	for k, v := range settings {
		values[k] = v
	}
	return Load(env(values), "/home/someone")
}

// AC-1 (BR-1): with no list of networks, unset or blank, the receivers keep their loopback defaults, and 0.0.0.0
// for either one stops the start naming that setting.
func TestLoadWithoutAllowedNetworksKeepsLoopback(t *testing.T) {
	for _, list := range []string{"", "  "} {
		cfg, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": list})
		if err != nil {
			t.Fatalf("list %q: %v", list, err)
		}
		if cfg.GRPCListen != "127.0.0.1:24317" || cfg.HTTPListen != "127.0.0.1:24318" ||
			cfg.UIListen != "127.0.0.1:24319" || len(cfg.AllowedNetworks) != 0 {
			t.Fatalf("list %q: %s %s %s %v", list, cfg.GRPCListen, cfg.HTTPListen, cfg.UIListen, cfg.AllowedNetworks)
		}
		for key, value := range map[string]string{
			"RELAY_GRPC_LISTEN": "0.0.0.0:24317",
			"RELAY_HTTP_LISTEN": "0.0.0.0:24318",
		} {
			_, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": list, key: value})
			if err == nil || !strings.Contains(err.Error(), key+": host 0.0.0.0 needs RELAY_ALLOWED_NETWORKS") {
				t.Fatalf("list %q, %s=%s: got %v", list, key, value, err)
			}
		}
	}
}

// AC-2 (BR-1): the list holds every network, IPv4 and IPv6, with spaces around the entries; an entry that is not a
// CIDR network stops the start naming the setting.
func TestLoadAllowedNetworks(t *testing.T) {
	cfg, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": "192.168.0.0/24,10.20.0.0/16"})
	if err != nil {
		t.Fatal(err)
	}
	if fmt.Sprint(cfg.AllowedNetworks) != "[192.168.0.0/24 10.20.0.0/16]" {
		t.Fatalf("networks: %v", cfg.AllowedNetworks)
	}
	cfg, err = loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": " 192.168.0.42/24 , fd00::/8 "})
	if err != nil || fmt.Sprint(cfg.AllowedNetworks) != "[192.168.0.0/24 fd00::/8]" {
		t.Fatalf("spaces, host bits and IPv6: %v %v", cfg.AllowedNetworks, err)
	}
	for _, bad := range []string{"192.168.0.300/24", "lan", "192.168.0.0", "192.168.0.0/33", "192.168.0.0/24,",
		"10.0.0.0/8,,192.168.0.0/24"} {
		_, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": bad})
		if err == nil || !strings.Contains(err.Error(), "RELAY_ALLOWED_NETWORKS") {
			t.Fatalf("%q: got %v", bad, err)
		}
	}
}

// AC-3 (BR-2): with a list of networks, both receivers may listen on 0.0.0.0, or stay on 127.0.0.1; no other host.
func TestLoadReceiversOnAnyHostWithAllowedNetworks(t *testing.T) {
	cfg, err := loadWith(t, map[string]string{
		"RELAY_ALLOWED_NETWORKS": "192.168.0.0/24",
		"RELAY_GRPC_LISTEN":      "0.0.0.0:24317",
		"RELAY_HTTP_LISTEN":      "0.0.0.0:24318",
	})
	if err != nil || cfg.GRPCListen != "0.0.0.0:24317" || cfg.HTTPListen != "0.0.0.0:24318" {
		t.Fatalf("0.0.0.0: %s %s %v", cfg.GRPCListen, cfg.HTTPListen, err)
	}
	if _, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": "192.168.0.0/24"}); err != nil {
		t.Fatalf("loopback defaults with a list: %v", err)
	}
	for _, bad := range []string{"192.168.0.10:24317", "localhost:24317", "[::]:24317"} {
		_, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": "192.168.0.0/24", "RELAY_GRPC_LISTEN": bad})
		if err == nil || !strings.Contains(err.Error(), "RELAY_GRPC_LISTEN: host must be 127.0.0.1 or 0.0.0.0") {
			t.Fatalf("%s: got %v", bad, err)
		}
	}
	// 0.0.0.0 also holds the port on 127.0.0.1, so another listen on that port stops the start.
	_, err = loadWith(t, map[string]string{
		"RELAY_ALLOWED_NETWORKS": "192.168.0.0/24",
		"RELAY_GRPC_LISTEN":      "0.0.0.0:24317",
		"RELAY_UI_LISTEN":        "127.0.0.1:24317",
	})
	if err == nil || !strings.Contains(err.Error(), "RELAY_UI_LISTEN must differ") {
		t.Fatalf("same port: got %v", err)
	}
}

// AC-6 (BR-3): the screen stays on 127.0.0.1 with or without a list of networks.
func TestLoadUIListenStaysLoopbackWithAllowedNetworks(t *testing.T) {
	for _, list := range []string{"", "192.168.0.0/24"} {
		_, err := loadWith(t, map[string]string{"RELAY_ALLOWED_NETWORKS": list, "RELAY_UI_LISTEN": "0.0.0.0:24319"})
		if err == nil || !strings.Contains(err.Error(), "RELAY_UI_LISTEN: host must be 127.0.0.1") {
			t.Fatalf("list %q: got %v", list, err)
		}
	}
}

// plaintextDestinations is a destinations file with one plain http:// endpoint of each protocol on the host given.
func plaintextDestinations(host string) string {
	return `{"destinations": [
  {"name": "peer-grpc", "protocol": "grpc", "endpoint": "http://` + host + `:24317"},
  {"name": "peer-http", "protocol": "http", "endpoint": "http://` + host + `:24318"}
]}`
}

// loadPlaintext loads the configuration with plaintextDestinations(host) and RELAY_PLAINTEXT_NETWORKS set to list.
func loadPlaintext(t *testing.T, host, list string) (Config, error) {
	t.Helper()
	return Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE":  writeFile(t, plaintextDestinations(host)),
		"RELAY_PLAINTEXT_NETWORKS": list,
	}), "/home/someone")
}

// RELAY_PLAINTEXT_NETWORKS: plain http:// reaches an IP address inside a listed network, IPv4 or IPv6; with no list,
// an address outside it or a host name, it is refused; the loopback host takes it with or without the list; an
// invalid entry stops the start naming the setting.
func TestLoadPlaintextNetworks(t *testing.T) {
	const refusal = "endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use https://"
	accepted := []struct{ host, list string }{
		{"192.168.0.112", "192.168.0.112/32"},
		{"192.168.0.112", "192.168.0.0/24"},
		{"192.168.0.112", " 10.0.0.0/8 , 192.168.0.0/24 "},
		{"[fd00::12]", "fd00::/8"},
		{"127.0.0.1", ""},
		{"localhost", ""},
		{"[::1]", "192.168.0.0/24"},
	}
	for _, c := range accepted {
		cfg, err := loadPlaintext(t, c.host, c.list)
		if err != nil {
			t.Fatalf("%s with %q: %v", c.host, c.list, err)
		}
		if len(cfg.Destinations) != 2 || cfg.Destinations[0].Endpoint.Scheme != "http" {
			t.Fatalf("%s with %q: %v", c.host, c.list, cfg.Destinations)
		}
	}
	cfg, err := loadPlaintext(t, "192.168.0.112", "192.168.0.42/24,fd00::/8")
	if err != nil || fmt.Sprint(cfg.PlaintextNetworks) != "[192.168.0.0/24 fd00::/8]" {
		t.Fatalf("networks: %v %v", cfg.PlaintextNetworks, err)
	}
	refused := []struct{ host, list string }{
		{"192.168.0.112", ""},
		{"192.168.0.112", "  "},
		{"192.168.1.112", "192.168.0.0/24"},
		{"192.168.0.113", "192.168.0.112/32"},
		{"[fd00::12]", "192.168.0.0/24"},
		{"relay.lan", "192.168.0.0/24"},
		{"relay.lan", "0.0.0.0/0"},
	}
	for _, c := range refused {
		_, err := loadPlaintext(t, c.host, c.list)
		if err == nil || !strings.Contains(err.Error(), refusal) {
			t.Fatalf("%s with %q: got %v", c.host, c.list, err)
		}
	}
	for _, bad := range []string{"192.168.0.300/24", "lan", "192.168.0.112", "192.168.0.0/24,"} {
		_, err := loadPlaintext(t, "127.0.0.1", bad)
		if err == nil || !strings.Contains(err.Error(), "RELAY_PLAINTEXT_NETWORKS: not a CIDR network") {
			t.Fatalf("%q: got %v", bad, err)
		}
		if strings.Contains(err.Error(), "RELAY_ALLOWED_NETWORKS") {
			t.Fatalf("%q names the other setting: %v", bad, err)
		}
	}
	// The allowed networks of the receivers never allow a plain http:// destination.
	_, err = Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE": writeFile(t, plaintextDestinations("192.168.0.112")),
		"RELAY_ALLOWED_NETWORKS":  "192.168.0.0/24",
	}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), refusal) {
		t.Fatalf("allowed networks alone: got %v", err)
	}
	// The plaintext networks never open the receivers: 0.0.0.0 still needs RELAY_ALLOWED_NETWORKS.
	_, err = Load(env(map[string]string{
		"RELAY_DESTINATIONS_FILE":  writeFile(t, plaintextDestinations("192.168.0.112")),
		"RELAY_PLAINTEXT_NETWORKS": "192.168.0.0/24",
		"RELAY_GRPC_LISTEN":        "0.0.0.0:24317",
	}), "/home/someone")
	if err == nil || !strings.Contains(err.Error(), "needs RELAY_ALLOWED_NETWORKS") {
		t.Fatalf("receivers: got %v", err)
	}
}

// A host name never matches a network, even one that covers every address; an IPv4-mapped IPv6 address counts as
// its IPv4 address.
func TestInNetworks(t *testing.T) {
	networks, err := parseNetworks("RELAY_PLAINTEXT_NETWORKS", "192.168.0.0/24,0.0.0.0/0")
	if err != nil {
		t.Fatal(err)
	}
	for host, want := range map[string]bool{"192.168.0.7": true, "::ffff:192.168.0.7": true, "example.com": false,
		"": false, "fd00::1": false} {
		if inNetworks(host, networks) != want {
			t.Fatalf("%q: want %v", host, want)
		}
	}
	if inNetworks("192.168.0.7", nil) {
		t.Fatal("no networks: want false")
	}
}

// writeEnvFile writes an env file of a temporary folder and returns its path.
func writeEnvFile(t *testing.T, content string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "telemetry-relay.env")
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

// RELAY_ENV_FILE: the service reads the env file itself (the macOS LaunchAgent), for the settings and the ${VAR} of
// the headers; the environment wins over it; a missing file is no error; a bad one stops the start naming the setting
// and the line, never a value of the file.
func TestLoadEnvFile(t *testing.T) {
	destinations := writeFile(t, `{"destinations": [
  {"name": "peer", "protocol": "grpc", "endpoint": "http://192.168.0.112:24317"},
  {"name": "backup", "protocol": "http", "endpoint": "https://otlp.example.com",
   "headers": {"Authorization": "Bearer ${BACKUP_TOKEN}"}}
]}`)
	envFile := writeEnvFile(t, "# credentials\n\nBACKUP_TOKEN=first\r\n BACKUP_TOKEN = 'from-file' \r\n"+
		"RELAY_PLAINTEXT_NETWORKS=\"192.168.0.112/32\"\nRELAY_RETRY_MAX=1m\n# RELAY_RETRY_MAX=2m\n")
	values := map[string]string{"RELAY_DESTINATIONS_FILE": destinations, "RELAY_ENV_FILE": envFile}
	cfg, err := Load(env(values), "/home/someone")
	if err != nil {
		t.Fatal(err)
	}
	if fmt.Sprint(cfg.PlaintextNetworks) != "[192.168.0.112/32]" || cfg.Retry.Max != time.Minute {
		t.Fatalf("settings: %v %s", cfg.PlaintextNetworks, cfg.Retry.Max)
	}
	if got := cfg.Destinations[1].Headers["authorization"]; got != "Bearer from-file" {
		t.Fatalf("header: %q", got)
	}
	values["BACKUP_TOKEN"] = "from-environment"
	cfg, err = Load(env(values), "/home/someone")
	if err != nil || cfg.Destinations[1].Headers["authorization"] != "Bearer from-environment" {
		t.Fatalf("environment first: %v %v", cfg.Destinations, err)
	}

	values = map[string]string{"RELAY_DESTINATIONS_FILE": writeFile(t, twoDestinations), "BACKUP_TOKEN": "x",
		"RELAY_ENV_FILE": filepath.Join(t.TempDir(), "missing.env")}
	if _, err := Load(env(values), "/home/someone"); err != nil {
		t.Fatalf("missing file: %v", err)
	}
	for name, path := range map[string]string{
		"relative":  "custom/env/telemetry-relay.env",
		"folder":    t.TempDir(),
		"bad line":  writeEnvFile(t, "BACKUP_TOKEN=secret-value\nsecret-value-without-key\n"),
		"bad key":   writeEnvFile(t, "RELAY_OK=1\n\n9KEY=secret-value\n"),
		"no equals": writeEnvFile(t, "export\n"),
		"too large": writeEnvFile(t, "BACKUP_TOKEN=secret-value\n"+strings.Repeat("# padding\n", 110000)),
	} {
		values["RELAY_ENV_FILE"] = path
		_, err := Load(env(values), "/home/someone")
		if err == nil || !strings.Contains(err.Error(), "RELAY_ENV_FILE") {
			t.Fatalf("%s: got %v", name, err)
		}
		if strings.Contains(err.Error(), "secret-value") {
			t.Fatalf("%s: the error quotes the file: %v", name, err)
		}
	}
	values["RELAY_ENV_FILE"] = writeEnvFile(t, "A=1\nbad line\nB=2\n9C=3\n")
	if _, err := Load(env(values), "/home/someone"); err == nil || !strings.Contains(err.Error(), "line 2, 4") {
		t.Fatalf("line numbers: %v", err)
	}
}
