# CDA-0001 Open Issues

**Status:** Items are open unless explicitly marked decided by a reviewed decision record.

| ID | Topic | Decision / remaining work | Blocking area |
|---|---|---|---|
| OI-01 | HTTP endpoint-authentication profile | **Direction decided:** dedicated Ed25519 key pair per Circle membership, separate from MLS signing keys; Circle-local public key only; RFC 9421 signatures and RFC 9530 Content-Digest. Remaining: keyID format/registration, signature component ordering, time window/skew, nonce size/replay retention, rotation and lost-key recovery | All protected operations |
| OI-02 | Formation and roster binding | Canonical roster commitment, QR transcript, public-key confirmation, activation proof and MLS binding | Provisioning and activation |
| OI-03 | Welcome delivery | Invitation capability, targeted Welcome authorization, expiry, retry and recipient cursor | Optional bootstrap delivery |
| OI-04 | Leave/closure | Exact atomicity, credential revocation and read access after one Member leaves | Circle lifecycle |
| OI-05 | Retention and deletion | Minimum retention, backup retention, emergency deletion and legal/security exceptions | Log and privacy |
| OI-06 | Resource limits | Default roster size, message bytes, page size, pending-circle TTL, rate and storage quotas | Capabilities and abuse controls |
| OI-07 | Push token protection | At-rest protection, secret rotation, token correlation and provider adapter isolation | CDA-PUSH |
| OI-08 | Push modes | Whether V1 includes generic visible alerts only or also background wake-up | CDA-PUSH |
| OI-09 | Provider conformance | Exact executable test harness and cross-provider certification procedure | Conformance |
| OI-10 | MLS profile compatibility | Which MLS version/ciphersuites are required by Circle clients; CDA transports but does not choose group crypto | Client interoperability |
| OI-11 | Welcome bootstrap location | Whether initial Welcome uses CDA or must be out-of-band in first profile | Formation |
| OI-12 | Provider backup semantics | What the reference provider can truthfully promise about physical deletion and recovery | Privacy |
| OI-13 | Optional delivery receipts | Whether any endpoint-level durable-receipt API is needed beyond per-client Pull cursors | Future extension |

CDA JSON digest values use unpadded base64url for the digest bytes. The HTTP Content-Digest field uses RFC 9530 Structured Fields byte-sequence serialization (standard Base64 within the field delimiters). Storage timestamps use RFC 3339 UTC.

## OI-01 decision record

The accepted architecture direction is recorded in [CDA-D01 — Circle-scoped Ed25519 HTTP Authentication](decisions/CDA-D01-http-endpoint-authentication.md). The detailed, non-normative options analysis is [CDA-01A — HTTP Endpoint Authentication](design-notes/CDA-01A-http-authentication.md).

Ed25519 versus HMAC/bearer and the dedicated-key-per-membership model are no longer open choices. OI-01 remains open only for the listed wire-profile and key-lifecycle parameters. OI-02 remains independently open for QR roster binding.

## Decision discipline

An issue is not resolved by an implementation convenience or an undocumented default. Resolve it by:
1. recording the decision and rationale;
2. updating CDA-0001;
3. updating OpenAPI;
4. updating shared fixtures and conformance tests;
5. reviewing security and interoperability impact.

Until the OI-01 wire/replay profile and OI-02 roster binding are approved, the Cloudflare provider MUST fail closed for private Circle operations.
