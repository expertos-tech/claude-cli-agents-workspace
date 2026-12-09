package otlp

import (
	"bytes"
	"testing"

	collectortrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"
)

// OTLP JSON carries trace and span ids as hex: they are read as the bytes they name, unknown fields are ignored.
func TestDecodeJSONHexIDs(t *testing.T) {
	payload := []byte(`{"resourceSpans": [{"scopeSpans": [{"spans": [{
		"traceId": "5b8efff798038103d269b633813fc60c", "spanId": "eee19b7ec3c1b174",
		"parentSpanId": "eee19b7ec3c1b173", "name": "op", "futureField": true}]}]}]}`)
	msg, err := Decode(Traces, JSON, payload)
	if err != nil {
		t.Fatal(err)
	}
	span := msg.(*collectortrace.ExportTraceServiceRequest).ResourceSpans[0].ScopeSpans[0].Spans[0]
	wantTrace := []byte{0x5b, 0x8e, 0xff, 0xf7, 0x98, 0x03, 0x81, 0x03, 0xd2, 0x69, 0xb6, 0x33, 0x81, 0x3f, 0xc6, 0x0c}
	if !bytes.Equal(span.TraceId, wantTrace) || len(span.SpanId) != 8 || len(span.ParentSpanId) != 8 || span.Name != "op" {
		t.Fatalf("span: %v", span)
	}
}

// A JSON id that is not hex, or a body that is not JSON, is refused.
func TestDecodeJSONRefusals(t *testing.T) {
	for _, payload := range []string{`{"resourceSpans": [{"scopeSpans": [{"spans": [{"traceId": "zz"}]}]}]}`, `not json`} {
		if _, err := Decode(Traces, JSON, []byte(payload)); err == nil {
			t.Fatalf("accepted %s", payload)
		}
	}
	if _, err := Decode("profiles", Protobuf, nil); err == nil {
		t.Fatal("unknown signal accepted")
	}
	if _, err := Decode(Traces, "xml", nil); err == nil {
		t.Fatal("unknown encoding accepted")
	}
}

// Protobuf keeps a field this version does not know, so it reaches the destinations (BR-3).
func TestDecodeProtobufKeepsUnknownFields(t *testing.T) {
	raw, _ := proto.Marshal(&collectortrace.ExportTraceServiceRequest{})
	raw = protowire.AppendTag(raw, 999, protowire.BytesType)
	raw = protowire.AppendBytes(raw, []byte("future"))
	msg, err := Decode(Traces, Protobuf, raw)
	if err != nil {
		t.Fatal(err)
	}
	again, _ := proto.Marshal(msg)
	if !bytes.Equal(again, raw) {
		t.Fatalf("unknown field lost: %x != %x", again, raw)
	}
}

func TestValidityAndContentType(t *testing.T) {
	if !Metrics.Valid() || Signal("x").Valid() || !JSON.Valid() || Encoding("x").Valid() {
		t.Fatal("validity")
	}
	if JSON.ContentType() != "application/json" || Protobuf.ContentType() != "application/x-protobuf" {
		t.Fatal("content type")
	}
}
