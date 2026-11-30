# CDA-0001 Open Issues

**Status:** Items are open unless explicitly marked resolved by a reviewed decision record.

| ID | Topic | Decision / remaining work | Blocking area |
|---|---|---|---|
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

CDA JSON digest values use unpadded base64url for digest bytes. The HTTP Content-Digest field uses RFC 9530 Structured Fields byte-sequence serialization (standard Base64 within the field delimiters). Storage timestamps use RFC 3339 UTC.

## Resolved: OI-01 — HTTP authentication profile and key lifecycle

**Resolved for CDA V1 on 2026-11-30.**

The accepted architecture is a dedicated Ed25519 HTTP authorization key pair per Circle membership, separate from MLS signing keys. The private key remains on the Member endpoint; the Provider stores only the Circle-local raw 32-octet public verification key. No global PKI, public-key directory, user account or cross-Circle identity is introduced.

The normative V1 defaults are:
- RFC 9421 HTTP Message Signatures and RFC 9530 Content-Digest;
- Ed25519 fixed by the CDA profile and key record; no runtime `alg` parameter;
- signature creation age at most 300 seconds, future-created tolerance at most 60 seconds, and no expiration grace;
- 128-bit random keyID and nonce, each canonical unpadded base64url;
- atomic nonce consumption and replay retention through signature expiry;
- two-phase key rotation, with a one-hour pending period;
- loss of the current private key requires new QR pairing and a new Circle/MLS group; no server-side account recovery.

The complete contracts are [CDA-AP-001 — HTTP Authentication Profile](profiles/CDA-AP-001-http-authentication.md) and [CDA-KL-001 — Authorization Key Lifecycle](profiles/CDA-KL-001-authorization-key-lifecycle.md). The decision record is [CDA-D01](decisions/CDA-D01-http-endpoint-authentication.md).

Cross-platform private-key storage and cryptographic-library qualification remain consumer implementation gates, not unresolved CDA wire-protocol decisions. OI-02 remains independently open for the QR transcript, canonical roster commitment and mutual roster confirmation.

## Decision discipline

An issue is not resolved by an implementation convenience or an undocumented default. Resolve it by:
1. recording the decision and rationale;
2. updating CDA-0001;
3. updating OpenAPI;
4. updating shared fixtures and conformance tests;
5. reviewing security and interoperability impact.

The Cloudflare provider MUST remain fail-closed until OI-02 formation/roster binding and the required implementation security qualification are complete.
