# CDA raw-aware ingress gateway

> **Historical / optional since CDA-D14 (accepted 2026-12-09).** The reference provider no longer requires a raw-aware first-TLS gateway; CircleCloudflare is Worker + Durable Objects on a Custom Domain with verifier-view ingress (CDA-AP-001 §13). This component is retained for deployments that want raw-byte observability and is not exported to CircleCloudflare.

**Local executable/container candidate. Not a production deployment or an independently qualified hosting service.**

This executable composes the already admitted local raw-aware HTTP/1.1 TLS boundary with the authenticated private HTTPS relay. It is intentionally stateless: it owns no Circle, Member, MLS, replay, namespace or delivery state. The Cloudflare Worker/DO core remains the only provider-state implementation.

## Transport boundary

- This process is the first TLS terminator for its public origin. Do not put an HTTP reverse proxy, CDN HTTP proxy, Worker, API gateway or other L7 normalizer in front of it and claim original-request preservation.
- It accepts one HTTP/1.1 request per TCP/TLS connection, validates the bounded original request bytes, then closes the connection.
- TLS ALPN is restricted to HTTP/1.1. No HTTP/2 or HTTP/3 support is advertised.
- It forwards the closed observation envelope only over a separate HTTPS endpoint using a dedicated client certificate, normal system CA and hostname verification, HTTP/1.1, no redirect, no TLS resumption and an exact server-leaf SHA-256 pin.
- CDA member signature, digest, lifecycle and provider-state checks remain in the existing Worker/core. The gateway is not a second authorization engine.
- At most 32 concurrent connections by default (configurable from 1 to 256). Saturated connections are closed without parsing or dispatch. Each connection is bounded by the existing five-second transport deadline.
- No request, Circle, Member, signature, nonce, body, raw URL, certificate fingerprint or client IP is logged. No public admin or metrics endpoint is exposed.

## Required configuration

Mount certificates and keys as read-only files. Do not put PEM or private key contents in environment variables, arguments, logs or the repository.

| Variable | Purpose |
|---|---|
| CDA_GATEWAY_PUBLIC_ORIGIN | Exact public HTTPS origin, for example https://gateway.example.test |
| CDA_GATEWAY_SERVER_CERT_FILE | Absolute path to the public TLS server certificate PEM |
| CDA_GATEWAY_SERVER_KEY_FILE | Absolute path to its private key PEM |
| CDA_GATEWAY_RELAY_ENDPOINT | Separate backend origin ending exactly in /internal/relay |
| CDA_GATEWAY_RELAY_CLIENT_CERT_FILE | Absolute path to the gateway's dedicated mTLS client certificate |
| CDA_GATEWAY_RELAY_CLIENT_KEY_FILE | Absolute path to its private key |
| CDA_GATEWAY_RELAY_SERVER_PIN_SHA256 | Lowercase SHA-256 hex of the exact backend server leaf DER |
| CDA_GATEWAY_RELAY_CA_FILE | Optional absolute PEM CA bundle appended to system trust |
| CDA_GATEWAY_LISTEN_ADDR | Optional TCP listen address; default :8443 |
| CDA_GATEWAY_MAX_CONNECTIONS | Optional integer 1–256; default 32 |

The public origin and relay hostname must differ. The public server certificate must be currently valid and cover the configured public hostname. The backend must pass normal CA and hostname validation as well as the exact leaf pin.

## Local build

Requires Go 1.26.11 (the current isolated CI toolchain).

    go test -count=1 -race ./...
    CGO_ENABLED=0 go build -trimpath -buildvcs=false -o ./dist/cda-gateway ./cmd/cda-gateway
    docker build -t cda-ingress-gateway:local .

The image is non-root and listens on TCP 8443. No image is pushed and no cloud host is provisioned by these commands.

## Operational limitations

No health endpoint, metrics exporter, certificate hot reload, systemd unit, host provisioning, cloud deployment, autoscaling, rate-limit integration or cost guarantee is implemented here. Use an external supervisor for process lifecycle; restart of this stateless gateway must never reset or mutate Worker/DO state. Container base image tags still require digest pinning before a release. A host must provide direct raw TCP ingress, bounded exposure and a separately qualified egress path. Cloudflare Containers behind an ordinary HTTP Worker and the Spectrum TCP beta are not presumed to satisfy this raw first-TLS boundary.

No external hostname, DNS, certificate, mTLS rule, Cloudflare Worker, Durable Object, credential or production resource is created by this component.
