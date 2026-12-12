# Repository instructions

## Mission

Maintain the CirclePost Protocol: a small, interoperable, provider-neutral REST contract between clients and an untrusted Delivery Service for private, end-to-end encrypted Communication Circles. The specification names no hosting platform; implementations (CirclePost-Server, CirclePost-Cloudflare, CirclePost-SDK) live in their own repositories.

## Source of truth

- Normative protocol: `spec/CP-0001-circlepost-protocol.md` and the 14 profiles in `spec/profiles/`.
- Machine-readable API: `schemas/openapi/circlepost-v1.json`.
- Design rationale (informative): `spec/RATIONALE.md`.
- Open issues and open architecture review findings: `spec/OPEN-ISSUES.md`.
- Delivery Service behavior: `conformance/CATALOGUE.md` (conformance catalogue).
- Threat model: `spec/THREAT-MODEL.md`.
- Edition inventory: `tools/publication/edition.json`; history index: `HISTORY.md`.
- Layout: `spec/` (normative text), `schemas/` (OpenAPI and derived registers), `test-vectors/` (fixtures and vectors with `SHA256SUMS`), `conformance/` (catalogue, manifest, design suites, reference models in `conformance/model/`), `tools/` (validators and builders). This repository contains no Delivery Service; implementations live in CirclePost-Server, CirclePost-Cloudflare and CirclePost-SDK.
- Derived files: `schemas/error-codes.json`, `schemas/requirements.json` and `test-vectors/SHA256SUMS` are regenerated with `python3 tools/build-registers.py`, never edited by hand.

When documents disagree, do not silently infer precedence. Record the inconsistency and update the normative specification, OpenAPI and fixtures together.

## Consolidated baseline draft.23

The root is the consolidated baseline, edition 0.1.0-draft.23. It describes only what applies now. Everything before it (decision records, review records, errata texts CDA-E01–CDA-E04, the removed Go ingress gateway, research harnesses) is preserved under the immutable Git tag `cda-history-draft21`; read it with `git show cda-history-draft21:<path>` and never restore it into the tree. Do not edit normative sources, OpenAPI, catalogue, manifest or fixtures except through a numbered, owner-approved erratum in `spec/errata/` that changes all affected artifacts together; breaking errata need a new edition. Review findings, implementation discoveries and interop evidence become erratum proposals, never silent edits. The normative freeze is not certification; never promote design evidence to actual PASS.

## Non-negotiable boundaries

1. The Delivery Service is an MLS Delivery Service, not an MLS endpoint.
2. The Delivery Service MUST NOT decrypt MLS payloads or hold MLS group secrets.
3. No global user accounts, global user directory, social graph or shared application-domain database.
4. Circle-scoped MemberIDs and authorization only; no cross-Circle identity correlation by design.
5. The Circle log is ordered and non-destructive within its fixed 90-day transport window. Users own long-term local data; no server-side archive, recall or cross-Circle projection.
6. Pull is mandatory and authoritative. Push is optional, content-free and best effort.
7. Push is part of CirclePost /v1, not a separate protocol or version.
8. No domain semantics such as JournalItem, task, agreement, horse, matter or responsibility in this repository.
9. Never advertise conformance for unimplemented behavior.
10. Never deploy resources, create Delivery Service credentials or claim production/security qualification without explicit authorization and evidence.

## Accepted authentication architecture

- Each Circle membership uses a dedicated Ed25519 HTTP authorization key pair.
- The private key remains on the client; the Delivery Service stores only the Circle-local public verification key.
- The CirclePost key MUST be separate from the MLS credential signing key.
- No global PKI, public-key directory, user account or cross-Circle key identity is introduced.
- Use RFC 9421 HTTP Message Signatures and RFC 9530 Content-Digest. Ed25519 is pinned by the CirclePost profile and key record; do not use runtime algorithm negotiation or the RFC 9421 `alg` parameter.
- CP-FP-001 (formation): exact JCS transcript, frozen intended roster, direct initiator-to-peer QR and attested other-member trust, out-of-band MLS bootstrap, independent activation and terminal abort/expiry. No service-supplied roster may override local trust.
- Identifiers: the Delivery Service generates the CircleID (16 CSPRNG octets) at the first admitted provision; clients never propose one, pin the returned value and treat a different one as a sticky conflict. Formation routes are `/v1/formations/{formationID}`; the FormationID is the MLS group_id. No tombstones, no lifetime CircleID ceiling.
- CP-PC-001 (direct code pairing) is an alternative direct device observation: a short single-use code bound to Q1/Q2 by CPace, one online guess per code, SAS confirmation. Client capability `circlepost-pair-code-v1`. A relayed QR text or code is never a direct observation. Local profiles are client state, never sent to the Delivery Service, and not identities.
- CP-CA-001 (optional client admission): single-use Privacy Pass tokens (RFC 9578 type 2) on first provision (optionally first activation), never per request; issuance at `POST /v1/admission/tokens` without CirclePost proof; no linkage between issuance and redemption.
- OI-01 is resolved for CirclePost V1. Normative contracts: `spec/profiles/CP-AP-001-http-authentication.md` and `spec/profiles/CP-KL-001-authorization-key-lifecycle.md`.
- V1 requires 128-bit random keyID and nonce (canonical unpadded base64url, 22 chars), max 300-second signature age/lifetime, max 60-second future-created tolerance, strict expiry, atomic replay-cache insertion and two-phase key rotation with 3600-second pending expiry.
- RFC 9421 signature label is not fixed; require exactly one matching Signature-Input/Signature dictionary entry and `tag="circlepost-v1"`. The `alg` parameter is omitted.

## Engineering discipline

- Keep normative requirements free of platform and implementation details.
- Use MUST / MUST NOT / SHOULD / SHOULD NOT / MAY consistently.
- Update the OpenAPI document and wire fixtures whenever an externally observable contract changes.
- Preserve exact byte semantics for opaque message payloads.
- Treat sequence numbers as unsigned decimal strings at the JSON boundary.
- Make append idempotent and cursor gaps explicit.
- Fail closed when authentication or cryptographic profile details are unresolved.
- Add negative tests for authorization, replay, cross-Circle access, payload limits, retention gaps and Push leakage.
- Record exact toolchain versions and test results. Do not claim tests that were not run.

## Scope discipline

The accepted Ed25519 authentication architecture is not to be reopened as an HMAC/bearer choice. Do not fill open gaps (physical cost and capacity, cross-platform key storage, cryptographic library qualification, native platform behaviour) by guesswork; resolve them through owner-approved errata.

- Bootstrap (CP-0001, CP-FP-001): no service-assisted initial bootstrap in V1, no Welcome resource, no positive advertisement and no opaque-message type inspection. Do not reintroduce a mailbox or remote invitation path.
- Closure (CP-CL-001): first self-Leave closes forever; remaining current keys are read-only plus own Leave; receipt recovery is exact-key and time-limited; no rotation or Push after closure. Never reopen or mutate the final head.
- Retention (CP-RT-001): configured retention per message, strict logical expiry, timestamp-bound MessageIDs, immutable head, closed-resource retirement, no automatic history copy.
- Resources (CP-RL-001): small fixed V1 envelope plus configured offer, separate per-Member data/control lanes, daily append and retained row/byte bounds, lifetime key budget, no early eviction. No global user identity.
- Push token protection (CP-PT-001): fixed-length randomized authenticated token storage, separate versioned root secrets, no deterministic token fingerprint or cross-Circle lookup, generation-safe CAS/delete, fixed content-free adapter boundary. Never persist or log plaintext tokens or advertise Push without real protection and native qualification.
- Push modes (CP-PM-001): only generic-alert and background-wakeup, fixed app-localized generic text, no content/identity/route metadata, one-hour hint expiry, non-urgent APNs/FCM mappings, FCM FID-only, direct APNs. Push never becomes authoritative; every hint triggers Pull.
- Conformance (CP-CF-001): preserve every catalogue ID and retired ID, never promote model or scaffold evidence into Delivery Service case PASS, report all NOT_RUN cases with reasons, bind evidence to exact manifest/source/fixtures. No automatic external endpoint writes without explicit isolated-test authorization.
- MLS (CP-MLS-001): exactly MLS 1.0 suite 0x0001; fixed authenticated and initiator-attested roster/MLS signature keys, one PrivateMessage per log entry, exact authenticated_data binding, empty-proposal self-update Commits only, ordered echo-based merge, strict bounded current-epoch ratchets and crash-safe local state. Never add MLS parsing or secret material to the Delivery Service.
- Backup and recovery (CP-BR-001): qualified current-state native durability with fail-stop incident handling; never authorize serving from an older image; quarantine on uncertainty; no production PITR or app-managed historical backups in any deployment.
- Delivery receipts (CP-DR-001): no endpoint receipt/shared cursor API, positive capability, database or dispatch side effects. Preserve AppendReceipt and LeaveReceipt semantics.
- HTTP authorization (CP-AP-001): authorize and execute on one verifier view; scheme/authority from configuration; reject non-canonical verifier-view targets and commas in security field values; no ingress gateway and no rewrite rules on CirclePost hosts. All CirclePost responses no-store, 401 fixed private challenge, exact scoped proof/time/lifecycle rechecks before nonce admission and mutation.
- Append continuity: every Append uses the immutable signed predecessor; no retargeting or automatic uncertain resubmission; the receiver validates the predecessor in MLS AAD. Circle-local public-key material is immutable and unique across lifetime records.
- Wire: bounded exact UInt64 sequence, reserved floor, representable UTC time, strict decoded duplicate-free JSON and bounded response bytes. No implicit edition fallback, unknown mandatory features or evidence promotion.
- Publication: update canonical Markdown sources, not generated HTML; preserve the 21 documents (CP-0001 plus 14 profiles and supporting documents), 235 catalogue IDs, 13 operations and 17 schemas. Keep review findings open until explicitly resolved. Rebuild with `tools/build-specification.py` (edition bundle) and `tools/build-site.py` (versioned site), and validate with `tools/validate-baseline.py`. Release tags `cp-*` only for owner-approved editions or freezes. Never set `CIRCLEPOST_PAGES`, enable GitHub Pages, change visibility or the license, or deploy without explicit owner authorization.
