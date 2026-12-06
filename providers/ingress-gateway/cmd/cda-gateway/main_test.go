package main

import (
	"context"
	"crypto/ed25519"
	"crypto/tls"
	"crypto/x509"
	"net"
	"strings"
	"testing"
	"time"

	cdaGateway "cda.local/ingress-gateway"
)

func validEnvironment() map[string]string {
	return map[string]string{
		"CDA_GATEWAY_PUBLIC_ORIGIN": "https://gateway.example.test",
		"CDA_GATEWAY_RELAY_ENDPOINT": "https://backend.example.test/internal/relay",
		"CDA_GATEWAY_SERVER_CERT_FILE": "/run/secrets/server.crt",
		"CDA_GATEWAY_SERVER_KEY_FILE": "/run/secrets/server.key",
		"CDA_GATEWAY_RELAY_CLIENT_CERT_FILE": "/run/secrets/relay-client.crt",
		"CDA_GATEWAY_RELAY_CLIENT_KEY_FILE": "/run/secrets/relay-client.key",
		"CDA_GATEWAY_RELAY_SERVER_PIN_SHA256": strings.Repeat("a", 64),
	}
}

func lookup(values map[string]string) func(string) (string, bool) {
	return func(key string) (string, bool) {
		value, ok := values[key]
		return value, ok
	}
}

func TestLoadConfigDefaultsAndExplicitBounds(t *testing.T) {
	cfg, err := loadConfig(lookup(validEnvironment()))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.listenAddr != ":8443" || cfg.maxConnections != 32 {
		t.Fatalf("unexpected defaults: %+v", cfg)
	}
	values := validEnvironment()
	values["CDA_GATEWAY_LISTEN_ADDR"] = "127.0.0.1:9443"
	values["CDA_GATEWAY_MAX_CONNECTIONS"] = "64"
	cfg, err = loadConfig(lookup(values))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.listenAddr != "127.0.0.1:9443" || cfg.maxConnections != 64 {
		t.Fatalf("unexpected explicit config: %+v", cfg)
	}
}

func TestLoadConfigRejectsMissingOrUnsafeInputs(t *testing.T) {
	tests := []struct {
		name string
		edit func(map[string]string)
	}{
		{"missing-origin", func(v map[string]string) { delete(v, "CDA_GATEWAY_PUBLIC_ORIGIN") }},
		{"non-https-origin", func(v map[string]string) { v["CDA_GATEWAY_PUBLIC_ORIGIN"] = "http://gateway.example.test" }},
		{"origin-path", func(v map[string]string) { v["CDA_GATEWAY_PUBLIC_ORIGIN"] += "/api" }},
		{"default-port-spelling", func(v map[string]string) { v["CDA_GATEWAY_PUBLIC_ORIGIN"] = "https://gateway.example.test:443" }},
		{"same-origin-relay", func(v map[string]string) { v["CDA_GATEWAY_RELAY_ENDPOINT"] = "https://gateway.example.test/internal/relay" }},
		{"relay-wrong-path", func(v map[string]string) { v["CDA_GATEWAY_RELAY_ENDPOINT"] = "https://backend.example.test/other" }},
		{"relay-query", func(v map[string]string) { v["CDA_GATEWAY_RELAY_ENDPOINT"] += "?x=1" }},
		{"relay-ip", func(v map[string]string) { v["CDA_GATEWAY_RELAY_ENDPOINT"] = "https://127.0.0.1/internal/relay" }},
		{"relative-key-path", func(v map[string]string) { v["CDA_GATEWAY_SERVER_KEY_FILE"] = "server.key" }},
		{"short-pin", func(v map[string]string) { v["CDA_GATEWAY_RELAY_SERVER_PIN_SHA256"] = "abcd" }},
		{"uppercase-pin", func(v map[string]string) { v["CDA_GATEWAY_RELAY_SERVER_PIN_SHA256"] = strings.Repeat("A", 64) }},
		{"zero-port", func(v map[string]string) { v["CDA_GATEWAY_LISTEN_ADDR"] = ":0" }},
		{"too-many-connections", func(v map[string]string) { v["CDA_GATEWAY_MAX_CONNECTIONS"] = "257" }},
		{"invalid-connections", func(v map[string]string) { v["CDA_GATEWAY_MAX_CONNECTIONS"] = "many" }},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			values := validEnvironment()
			test.edit(values)
			if _, err := loadConfig(lookup(values)); err == nil {
				t.Fatal("unsafe configuration accepted")
			}
		})
	}
}

func testDependencies(t *testing.T) (*cdaGateway.Boundary, *cdaGateway.Relay) {
	t.Helper()
	cert := tls.Certificate{Certificate: [][]byte{{1}}, PrivateKey: ed25519.PrivateKey{1}}
	boundary, err := cdaGateway.NewBoundary("https://gateway.example.test", &tls.Config{Certificates: []tls.Certificate{cert}})
	if err != nil {
		t.Fatal(err)
	}
	relay, err := cdaGateway.NewRelay(
		"https://backend.example.test/internal/relay",
		x509.NewCertPool(),
		cert,
		[32]byte{1},
	)
	if err != nil {
		t.Fatal(err)
	}
	return boundary, relay
}

func TestServeGracefulCancellation(t *testing.T) {
	boundary, relay := testDependencies(t)
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- serve(ctx, listener, boundary, relay, 2) }()
	cancel()
	select {
	case err := <-done:
		if err != nil {
			t.Fatal(err)
		}
	case <-time.After(2 * time.Second):
		t.Fatal("listener did not stop after cancellation")
	}
}

func TestServeRejectsMissingRuntimeDependencies(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	if err := serve(context.Background(), listener, nil, nil, 1); err == nil {
		t.Fatal("missing dependencies accepted")
	}
}
