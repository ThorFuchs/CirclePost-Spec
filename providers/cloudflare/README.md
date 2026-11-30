# CircleCloudflare — reference provider scaffold

This directory is the Cloudflare Workers + SQLite Durable Objects reference-provider starting point.

## Current status

**Fail-closed scaffold only. Not CDA-conformant. Not deployed.**

The Worker exposes a local health endpoint and returns a structured 501 cda.reference_provider_incomplete for CDA routes. It deliberately does not accept unauthenticated Circle operations or advertise Core/Push capabilities.

The Durable Object and SQL schema are design scaffolding only. The accepted authentication direction is a dedicated Ed25519 public verification key per Circle membership; the private key remains on the client. No migrations have been deployed and no secrets or Cloudflare resources have been created.

## Intended mapping

- Worker: HTTPS routing, capability discovery, request validation and provider dispatch.
- One Durable Object per Circle: roster metadata, ordered log, Welcome sub-log and optional Push subscriptions.
- SQLite: atomic append, sequence assignment, idempotency and cursor reads.
- Push adapters: optional APNs/FCM dispatch after successful append; generic payload only.

## Implementation gates

The OI-01 HTTP authentication and key-lifecycle profile is finalized. Do not enable private routes until OI-02 formation/roster binding and implementation security qualification have passed. Do not advertise Core conformance until all mandatory CDA-G tests pass. Do not enable Push until CDA-P tests and token-protection review pass.

## Local development

Use the package scripts after installing the pinned toolchain. wrangler dev is for local development only. No deployment command is part of the current scaffold.
