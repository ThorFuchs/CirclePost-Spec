# CDA-0001 Open Issues

**Status:** All entries open unless explicitly updated by a reviewed decision and corresponding specification change.

| ID | Topic | Decision required | Blocking area |
|---|---|---|---|
| OI-01 | Endpoint authentication profile | Authorization header syntax, signature algorithm, nonce/freshness, registration and key rotation | All protected operations |
| OI-02 | Formation and roster binding | Canonical roster commitment, credential encoding, QR transcript binding, activation proof | Provisioning and activation |
| OI-03 | Welcome delivery | Invitation capability, targeted Welcome authorization, expiry, retry and recipient cursor | Optional bootstrap delivery |
| OI-04 | Leave/closure | Exact atomicity, credential revocation and read access after one Member leaves | Circle lifecycle |
| OI-05 | Retention and deletion | Minimum retention, backup retention, emergency deletion and legal/security exceptions | Log and privacy |
| OI-06 | Resource limits | Default roster size, message bytes, page size, pending-circle TTL, rate and storage quotas | Capabilities and abuse controls |
| OI-07 | Push token protection | At-rest protection, secret rotation, token correlation and provider adapter isolation | CDA-PUSH |
| OI-08 | Push modes | Whether V1 includes generic visible alerts only or also background wake-up | CDA-PUSH |
| OI-09 | Digest and timestamp profile | Digest representation, timestamp precision and clock policy | Append receipt |
| OI-10 | Provider conformance | Exact executable test harness and cross-provider certification procedure | Conformance |
| OI-11 | MLS profile compatibility | Which MLS version/ciphersuites are required by Circle clients; CDA transports but does not choose MLS group crypto | Client interoperability |
| OI-12 | Welcome bootstrap location | Whether initial Welcome uses CDA or must be out-of-band in first profile | Formation |
| OI-13 | Provider backup semantics | What the reference provider can truthfully promise about physical deletion and recovery | Privacy |
| OI-14 | Optional delivery receipts | Whether any endpoint-level durable-receipt API is needed beyond per-client Pull cursors | Future extension |

## Decision discipline

An issue is not resolved by an implementation convenience or an undocumented default. Resolve it by:
1. recording the decision and rationale;
2. updating CDA-0001;
3. updating OpenAPI;
4. updating shared fixtures and conformance tests;
5. reviewing security and interoperability impact.

Until OI-01 and OI-02 are resolved, the Cloudflare provider MUST fail closed for private Circle operations.
