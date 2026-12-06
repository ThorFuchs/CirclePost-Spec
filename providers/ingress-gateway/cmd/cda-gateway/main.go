package main

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/hex"
	"errors"
	"fmt"
	"net"
	"net/url"
	"os"
	"os/signal"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"

	cdaGateway "cda.local/ingress-gateway"
)

type gatewayConfig struct {
	listenAddr      string
	publicOrigin    string
	serverCertFile  string
	serverKeyFile   string
	relayEndpoint   string
	relayClientCert string
	relayClientKey  string
	relayServerPin  string
	relayCAFile     string
	maxConnections  int
}

var pinPattern = regexp.MustCompile("^[0-9a-f]{64}$")

func loadConfig(lookup func(string) (string, bool)) (gatewayConfig, error) {
	if lookup == nil {
		return gatewayConfig{}, errors.New("environment lookup unavailable")
	}
	required := func(name string) (string, error) {
		value, ok := lookup(name)
		if !ok || strings.TrimSpace(value) == "" {
			return "", errors.New("missing required environment variable " + name)
		}
		if strings.TrimSpace(value) != value || strings.ContainsRune(value, 0) {
			return "", errors.New("invalid environment variable " + name)
		}
		return value, nil
	}
	file := func(name string, optional bool) (string, error) {
		value, ok := lookup(name)
		if !ok || value == "" {
			if optional {
				return "", nil
			}
			return "", errors.New("missing required environment variable " + name)
		}
		if !filepath.IsAbs(value) || strings.ContainsRune(value, 0) {
			return "", errors.New("environment variable must be an absolute file path: " + name)
		}
		return value, nil
	}

	var cfg gatewayConfig
	cfg.listenAddr = ":8443"
	if value, ok := lookup("CDA_GATEWAY_LISTEN_ADDR"); ok && value != "" {
		cfg.listenAddr = value
	}
	_, portText, err := net.SplitHostPort(cfg.listenAddr)
	if err != nil {
		return gatewayConfig{}, errors.New("invalid CDA_GATEWAY_LISTEN_ADDR")
	}
	port, err := strconv.Atoi(portText)
	if err != nil || port < 1 || port > 65535 {
		return gatewayConfig{}, errors.New("invalid CDA_GATEWAY_LISTEN_ADDR port")
	}

	if cfg.publicOrigin, err = required("CDA_GATEWAY_PUBLIC_ORIGIN"); err != nil {
		return gatewayConfig{}, err
	}
	publicURL, err := url.Parse(cfg.publicOrigin)
	if err != nil || publicURL.Scheme != "https" || publicURL.Host == "" ||
		publicURL.User != nil || publicURL.Path != "" || publicURL.RawPath != "" ||
		publicURL.RawQuery != "" || publicURL.ForceQuery || publicURL.Fragment != "" ||
		cfg.publicOrigin != "https://"+publicURL.Host ||
		publicURL.Host != strings.ToLower(publicURL.Host) ||
		publicURL.Port() == "443" || net.ParseIP(publicURL.Hostname()) != nil {
		return gatewayConfig{}, errors.New("invalid CDA_GATEWAY_PUBLIC_ORIGIN")
	}

	if cfg.relayEndpoint, err = required("CDA_GATEWAY_RELAY_ENDPOINT"); err != nil {
		return gatewayConfig{}, err
	}
	relayURL, err := url.Parse(cfg.relayEndpoint)
	if err != nil || relayURL.Scheme != "https" || relayURL.Host == "" ||
		relayURL.User != nil || relayURL.Path != "/internal/relay" ||
		relayURL.RawPath != "" || relayURL.RawQuery != "" ||
		relayURL.ForceQuery || relayURL.Fragment != "" ||
		cfg.relayEndpoint != "https://"+relayURL.Host+"/internal/relay" ||
		relayURL.Host != strings.ToLower(relayURL.Host) ||
		net.ParseIP(relayURL.Hostname()) != nil ||
		strings.EqualFold(publicURL.Hostname(), relayURL.Hostname()) {
		return gatewayConfig{}, errors.New("invalid or non-isolated CDA_GATEWAY_RELAY_ENDPOINT")
	}

	if cfg.serverCertFile, err = file("CDA_GATEWAY_SERVER_CERT_FILE", false); err != nil {
		return gatewayConfig{}, err
	}
	if cfg.serverKeyFile, err = file("CDA_GATEWAY_SERVER_KEY_FILE", false); err != nil {
		return gatewayConfig{}, err
	}
	if cfg.relayClientCert, err = file("CDA_GATEWAY_RELAY_CLIENT_CERT_FILE", false); err != nil {
		return gatewayConfig{}, err
	}
	if cfg.relayClientKey, err = file("CDA_GATEWAY_RELAY_CLIENT_KEY_FILE", false); err != nil {
		return gatewayConfig{}, err
	}
	if cfg.relayCAFile, err = file("CDA_GATEWAY_RELAY_CA_FILE", true); err != nil {
		return gatewayConfig{}, err
	}
	if cfg.relayServerPin, err = required("CDA_GATEWAY_RELAY_SERVER_PIN_SHA256"); err != nil {
		return gatewayConfig{}, err
	}
	if !pinPattern.MatchString(cfg.relayServerPin) {
		return gatewayConfig{}, errors.New("invalid CDA_GATEWAY_RELAY_SERVER_PIN_SHA256")
	}

	cfg.maxConnections = 32
	if value, ok := lookup("CDA_GATEWAY_MAX_CONNECTIONS"); ok && value != "" {
		n, parseErr := strconv.Atoi(value)
		if parseErr != nil || n < 1 || n > 256 {
			return gatewayConfig{}, errors.New("CDA_GATEWAY_MAX_CONNECTIONS must be between 1 and 256")
		}
		cfg.maxConnections = n
	}
	return cfg, nil
}

func loadBoundary(cfg gatewayConfig) (*cdaGateway.Boundary, error) {
	certificate, err := tls.LoadX509KeyPair(cfg.serverCertFile, cfg.serverKeyFile)
	if err != nil {
		return nil, errors.New("could not load gateway server certificate and key")
	}
	leaf, err := x509.ParseCertificate(certificate.Certificate[0])
	if err != nil {
		return nil, errors.New("invalid gateway server certificate")
	}
	now := time.Now()
	if now.Before(leaf.NotBefore) || !now.Before(leaf.NotAfter) {
		return nil, errors.New("gateway server certificate is not currently valid")
	}
	publicURL, _ := url.Parse(cfg.publicOrigin)
	if err := leaf.VerifyHostname(publicURL.Hostname()); err != nil {
		return nil, errors.New("gateway server certificate does not cover configured public origin")
	}
	certificate.Leaf = leaf
	return cdaGateway.NewBoundary(cfg.publicOrigin, &tls.Config{
		Certificates: []tls.Certificate{certificate},
	})
}

func loadRelay(cfg gatewayConfig) (*cdaGateway.Relay, error) {
	identity, err := tls.LoadX509KeyPair(cfg.relayClientCert, cfg.relayClientKey)
	if err != nil {
		return nil, errors.New("could not load gateway-to-provider client certificate and key")
	}
	leaf, err := x509.ParseCertificate(identity.Certificate[0])
	if err != nil {
		return nil, errors.New("invalid gateway-to-provider client certificate")
	}
	now := time.Now()
	if now.Before(leaf.NotBefore) || !now.Before(leaf.NotAfter) {
		return nil, errors.New("gateway-to-provider client certificate is not currently valid")
	}
	identity.Leaf = leaf

	roots, err := x509.SystemCertPool()
	if err != nil || roots == nil {
		return nil, errors.New("system certificate trust store unavailable")
	}
	if cfg.relayCAFile != "" {
		pem, readErr := os.ReadFile(cfg.relayCAFile)
		if readErr != nil || !roots.AppendCertsFromPEM(pem) {
			return nil, errors.New("could not add configured relay CA bundle")
		}
	}
	pinBytes, err := hex.DecodeString(cfg.relayServerPin)
	if err != nil || len(pinBytes) != 32 {
		return nil, errors.New("invalid relay server certificate pin")
	}
	var pin [32]byte
	copy(pin[:], pinBytes)
	return cdaGateway.NewRelay(cfg.relayEndpoint, roots, identity, pin)
}

func serve(ctx context.Context, listener net.Listener, boundary *cdaGateway.Boundary, relay *cdaGateway.Relay, maxConnections int) error {
	if listener == nil || boundary == nil || relay == nil || maxConnections < 1 || maxConnections > 256 {
		return errors.New("invalid gateway runtime dependencies or connection limit")
	}
	runCtx, cancel := context.WithCancel(ctx)
	defer cancel()
	go func() {
		<-runCtx.Done()
		_ = listener.Close()
	}()

	semaphore := make(chan struct{}, maxConnections)
	var workers sync.WaitGroup
	var acceptFailure error

	for {
		conn, err := listener.Accept()
		if err != nil {
			if runCtx.Err() == nil {
				acceptFailure = errors.New("gateway listener accept failed")
				cancel()
			}
			break
		}
		select {
		case semaphore <- struct{}{}:
			workers.Add(1)
			go func(conn net.Conn) {
				defer workers.Done()
				defer func() { <-semaphore }()
				_ = cdaGateway.ServeOne(runCtx, conn, boundary, relay)
			}(conn)
		default:
			_ = conn.Close()
		}
	}

	done := make(chan struct{})
	go func() {
		workers.Wait()
		close(done)
	}()
	select {
	case <-done:
	case <-time.After(6 * time.Second):
		return errors.New("gateway shutdown deadline exceeded")
	}
	return acceptFailure
}

func run() error {
	cfg, err := loadConfig(os.LookupEnv)
	if err != nil {
		return err
	}
	boundary, err := loadBoundary(cfg)
	if err != nil {
		return err
	}
	relay, err := loadRelay(cfg)
	if err != nil {
		return err
	}
	listener, err := net.Listen("tcp", cfg.listenAddr)
	if err != nil {
		return errors.New("could not open configured TCP listener")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	return serve(ctx, listener, boundary, relay, cfg.maxConnections)
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "cda-gateway:", err)
		os.Exit(1)
	}
}
