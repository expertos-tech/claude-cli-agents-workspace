// Package otlp names the OTLP signals and payload encodings the relay carries, and parses a payload into the
// Export request message of its signal.
package otlp

import (
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"

	collectorlogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	collectormetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
)

// Signal is one OTLP signal; its value is the last segment of the OTLP/HTTP path (/v1/<signal>).
type Signal string

// The signals the relay receives and sends.
const (
	Traces  Signal = "traces"
	Metrics Signal = "metrics"
	Logs    Signal = "logs"
)

// Signals lists every signal, in a fixed order.
var Signals = []Signal{Traces, Metrics, Logs}

// Encoding is how a payload is written: OTLP protobuf (gRPC and http/protobuf) or OTLP JSON (http/json).
type Encoding string

// The encodings the relay stores and sends.
const (
	Protobuf Encoding = "protobuf"
	JSON     Encoding = "json"
)

// Valid reports whether s is one of the signals.
func (s Signal) Valid() bool {
	return s == Traces || s == Metrics || s == Logs
}

// Valid reports whether e is one of the encodings.
func (e Encoding) Valid() bool {
	return e == Protobuf || e == JSON
}

// ContentType is the HTTP media type of the encoding.
func (e Encoding) ContentType() string {
	if e == JSON {
		return "application/json"
	}
	return "application/x-protobuf"
}

// NewRequest returns an empty Export request message of the signal.
func NewRequest(s Signal) (proto.Message, error) {
	switch s {
	case Traces:
		return &collectortrace.ExportTraceServiceRequest{}, nil
	case Metrics:
		return &collectormetrics.ExportMetricsServiceRequest{}, nil
	case Logs:
		return &collectorlogs.ExportLogsServiceRequest{}, nil
	}
	return nil, fmt.Errorf("unknown signal %q", s)
}

// Decode parses a payload into the Export request message of its signal. Protobuf keeps the fields it does not
// know; OTLP JSON ignores them, as the OTLP specification asks of a receiver, and its hex trace and span ids are
// read as the bytes they name.
func Decode(s Signal, e Encoding, payload []byte) (proto.Message, error) {
	msg, err := NewRequest(s)
	if err != nil {
		return nil, err
	}
	switch e {
	case Protobuf:
		err = proto.Unmarshal(payload, msg)
	case JSON:
		err = decodeJSON(payload, msg)
	default:
		err = fmt.Errorf("unknown encoding %q", e)
	}
	if err != nil {
		return nil, err
	}
	return msg, nil
}

// idFields are the OTLP JSON fields that carry a trace or span id as hex, where protobuf JSON expects base64.
var idFields = map[string]bool{"traceId": true, "spanId": true, "parentSpanId": true}

// decodeJSON reads OTLP JSON: it rewrites the hex ids as base64, then parses with the protobuf JSON mapping.
func decodeJSON(payload []byte, msg proto.Message) error {
	var tree any
	if err := json.Unmarshal(payload, &tree); err != nil {
		return err
	}
	if err := rewriteIDs(tree); err != nil {
		return err
	}
	normalized, err := json.Marshal(tree)
	if err != nil {
		return err
	}
	return protojson.UnmarshalOptions{DiscardUnknown: true}.Unmarshal(normalized, msg)
}

// rewriteIDs walks the JSON tree and replaces each hex id with its base64 form, in place.
func rewriteIDs(node any) error {
	switch value := node.(type) {
	case map[string]any:
		for key, child := range value {
			text, isText := child.(string)
			if idFields[key] && isText {
				raw, err := hex.DecodeString(text)
				if err != nil {
					return fmt.Errorf("%s: not a hex id", key)
				}
				value[key] = base64.StdEncoding.EncodeToString(raw)
				continue
			}
			if err := rewriteIDs(child); err != nil {
				return err
			}
		}
	case []any:
		for _, child := range value {
			if err := rewriteIDs(child); err != nil {
				return err
			}
		}
	}
	return nil
}
