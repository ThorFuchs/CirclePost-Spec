# Repository instructions

## Mission

Maintain the Circle Delivery API (CDA): a small, interoperable REST Delivery Service contract for private, end-to-end encrypted Communication Circles, plus a Cloudflare reference provider.

## Source of truth

- Normative protocol: `specification/CDA-0001-circle-delivery-api.md`.
- Machine-readable API: `specification/openapi/cda-v1.json`.
- Accepted architecture decisions: `specification/decisions/`.
- Unresolved decisions: `specification/OPEN-ISSUES.md`.
- Provider behavior: `protocol/PROVIDER-CONFORMANCE.md`.
- Threat model: `security/THREAT-MODEL.md`.

When documents disagree, do not silently infer precedence. Record the inconsistency and update the normative specification, OpenAPI and fixtures together.

## Frozen Baseline F1

The root F1 baseline (frozen 2026-12-09 as 0.1.0-draft.20, specification/decisions/CDA-F1-baseline-freeze.md) is now edition 0.1.0-draft.21 through breaking erratum CDA-E04 (owner approval 2026-12-11). Do not edit normative sources, OpenAPI, catalogue, manifest or fixtures except through a numbered, owner-approved erratum in specification/errata/ that changes all affected artifacts together. Review findings, implementation discoveries and interop evidence become erratum proposals, never silent edits. The freeze is not certification; never promote design evidence to actual PASS.

## Non-negotiable boundaries

1. The provider is an MLS Delivery Service, not an MLS endpoint.
2. The provider MUST NOT decrypt MLS payloads or hold MLS group secrets.
3. No global user accounts, global user directory, social graph or shared application-domain database.
4. Circle-scoped MemberIDs and authorization only; no cross-Circle identity correlation by design.
5. The Circle log is ordered and non-destructive within its fixed 90-day transport window. Users own long-term local data; no server-side archive, recall or cross-Circle projection.
6. Pull is mandatory and authoritative. Push is optional, content-free and best effort.
7. Push is part of CDA /v1, not a separate protocol or version.
8. No domain semantics such as JournalItem, task, agreement, horse, matter or responsibility in this repository.
9. Never advertise conformance for unimplemented behavior.
10. Never deploy resources, create provider credentials or claim production/security qualification without explicit authorization and evidence.

## Accepted authentication architecture

- Each Circle membership uses a dedicated Ed25519 HTTP authorization key pair.
- The private key remains on the client; the Provider stores only the Circle-local public verification key.
- The CDA key MUST be separate from the MLS credential signing key.
- No global PKI, public-key directory, user account or cross-Circle key identity is introduced.
- Use RFC 9421 HTTP Message Signatures and RFC 9530 Content-Digest. Ed25519 is pinned by the CDA profile and key record; do not use runtime algorithm negotiation or the RFC 9421 `alg` parameter.
- CDA-FP-001 is the OI-02 review candidate: exact JCS transcript, frozen intended roster, direct initiator-to-peer QR and attested other-member trust, out-of-band MLS bootstrap, independent activation and terminal abort/expiry. No provider-supplied roster may override local trust.
- CDA-PC-001 (erratum CDA-E02) adds direct code pairing as an alternative direct device observation: a short single-use code bound to Q1/Q2 by CPace, one online guess per code, sas confirmation. Client capability `cda-pair-code-v1`. A relayed QR text or code is never a direct observation. CDA-E01: local profiles are client state, never sent to the Provider, and not identities.
- CDA-E04 (draft.21): the provider generates the CircleID at the first admitted provision; clients never propose one, pin the returned value and treat a different one as a sticky conflict. Formation routes are `/v1/formations/{formationID}`. No tombstones, no lifetime CircleID ceiling.
- CDA-CA-001 (erratum CDA-E03): optional client admission. Single-use Privacy Pass tokens (RFC 9578 type 2) on first provision (optionally first activation), never per request; issuance at `POST /v1/admission/tokens` without CDA proof; no linkage between issuance and redemption.
- OI-01 is resolved for CDA V1. Normative contracts: `specification/profiles/CDA-AP-001-http-authentication.md` and `specification/profiles/CDA-KL-001-authorization-key-lifecycle.md`.
- V1 requires 128-bit random keyID and nonce (canonical unpadded base64url, 22 chars), max 300-second signature age/lifetime, max 60-second future-created tolerance, strict expiry, atomic replay-cache insertion and two-phase key rotation with 3600-second pending expiry.
- RFC 9421 signature label is not fixed; require exactly one matching Signature-Input/Signature dictionary entry and `tag="cda-v1"`. The `alg` parameter is omitted.

## Engineering discipline

- Keep normative requirements separate from Cloudflare implementation details.
- Use MUST / MUST NOT / SHOULD / SHOULD NOT / MAY consistently.
- Update the OpenAPI document and wire fixtures whenever an externally observable contract changes.
- Preserve exact byte semantics for opaque message payloads.
- Treat sequence numbers as unsigned decimal strings at the JSON boundary.
- Make append idempotent and cursor gaps explicit.
- Fail closed when authentication or cryptographic profile details are unresolved.
- Add negative tests for authorization, replay, cross-Circle access, payload limits, retention gaps and Push leakage.
- Record exact toolchain versions and test results. Do not claim tests that were not run.

## Scope discipline

The accepted Ed25519 authentication architecture is not to be reopened as an HMAC/bearer choice. OI-01 is resolved. OI-02 is specified but awaits review and qualification. CDA-D03 is the OI-03/OI-11 review candidate: no provider-assisted initial bootstrap in V1, no Welcome resource, no positive advertisement and no opaque-message type inspection. Do not reintroduce a mailbox or remote invitation path without a reviewed protocol/version decision. CDA-CL-001 / CDA-D04 is the OI-04 candidate: first self-Leave closes forever, remaining current keys are read-only plus own Leave, receipt recovery is exact-key and time-limited, no rotation or Push after closure. Never reopen or mutate the final head. CDA-RT-001 / CDA-D05 is the OI-05 candidate: 7776000 seconds per message, strict logical expiry, timestamp-bound MessageIDs, immutable head, closed-resource retirement, no automatic history copy. CDA-RL-001 / CDA-D06 is the OI-06 resource candidate: fixed small V1 envelope, separate per-Member data/control lanes, daily new append and retained row/byte bounds, lifetime key budget, no early eviction, reserve full namespace capacity before provisioning. No global user identity. Physical cost, capacity and backup/restore guarantees remain open. Cross-platform key storage and cryptographic library qualification are implementation gates, not unresolved wire-profile choices. Do not fill these gaps by guesswork. Resolve them through explicit decision records.

CDA-PT-001 / CDA-D07 is the OI-07 candidate: fixed-length randomized authenticated token storage, separate versioned root secrets, no deterministic token fingerprint or cross-Circle lookup, generation-safe CAS/delete, fixed content-free adapter boundary. Never persist/log plaintext tokens or advertise Push without real protection and native qualification. OI-08 still owns native mode mapping.

CDA-PM-001 / CDA-D08 is the OI-08 candidate: only generic-alert and background-wakeup, fixed app-localized generic text, no content/identity/route metadata, one-hour hint expiry, non-urgent APNs/FCM mappings and separate app-wide mode collapse groups. Push never becomes authoritative; every hint triggers Pull. Do not use AndroidConfigV2 while preview or high-priority/time-critical modes in V1.

CDA-CF-001 / CDA-D09 is the OI-09 candidate: preserve every catalogue ID and retired ID, never promote model or scaffold evidence into Provider case PASS, report all NOT_RUN cases with reasons, bind evidence to exact manifest/source/fixtures, do not claim qualification from partial probes. No automatic external endpoint writes without explicit isolated-test authorization.

CDA-MLS-001 / CDA-D10 is the OI-10 candidate: exactly MLS 1.0 suite 0x0001; fixed authenticated and initiator-attested roster/MLS signature keys, one PrivateMessage per log entry, exact authenticated_data binding, empty-proposal self-update Commits only, ordered echo-based merge, strict bounded current-epoch ratchets and crash-safe local state. Never add MLS parsing or secret material to the Provider. Model tests never establish actual MLS cryptography or native conformance.

CDA-BR-001/D12: never authorize serving from an older image; independent fencing and exact current continuity proof, quarantine on uncertainty, preserve reservations, no production PITR or app-managed historical backups in initial Cloudflare profile. CDA-DR-001/D13: no endpoint receipt/shared cursor API, positive capability, database or dispatch side effects. Preserve AppendReceipt and LeaveReceipt semantics. No model promotion.

AC-01 independent specification publication: update canonical Markdown sources, not generated HTML; preserve all 14 profiles (12 from F1, CDA-PC-001 from erratum CDA-E02, CDA-CA-001 from CDA-E03), 236 catalogue IDs, the 13 operations/17 schemas of draft.21 and separate design/live evidence. Keep review findings open until explicitly resolved. No W3C/IETF endorsement, public release, license change, semantic freeze or deployment from publication CI. Rebuild and validate the hash-bound offline edition.

AC-02 as amended by CDA-D14: authorize and execute on one verifier view; scheme/authority from configuration; reject non-canonical verifier-view targets and commas in security field values; no mandatory raw-aware gateway, no rewrite rules on CDA hosts. All CDA responses no-store, 401 fixed private challenge, exact scoped proof/time/lifecycle rechecks before nonce admission and mutation. No automatic registration, provider enablement or live qualification from model tests.

AC-03 candidate: every Append uses the immutable signed predecessor; no retargeting or automatic uncertain resubmission; receiver validates predecessor in MLS AAD. Circle-local public-key material is immutable and unique across lifetime records. Keep existing fail-closed provider, distinguish design vs actual evidence, and never deploy an unqualified MLS/HTTP/DB implementation.

AC-04: preserve independent authority and exclusive execution fence; no automatic recovery of unresolved ticket. Only finalized current cut permits effects. Push adapter dynamic input only token/mode/fixed event; FCM FID-only, direct APNs, no native retry/raw error, conservative qualified invalidation. Do not enable provider or native features from design evidence.

AC-05 candidate: bounded exact UInt64 sequence, reserved floor, representable UTC time, strict decoded duplicate-free JSON and bounded response bytes. No implicit edition fallback, unknown mandatory features or evidence promotion. Independent review packages bind exact inputs and scopes; never manufacture actual PASS.

CIR-F03B-4: on the guarded successor branch, root draft.19 is the working normative candidate; specification/review/cir-f02c/edition is an immutable historical snapshot. All 30 design suite identities and 236 cases/five retired IDs are conserved. No effective release or independent qualification from owner design ratification. Preserve explicit CR-02 exclusion and no native product PASS from synthetic tests. Never enable the Worker or advertise the successor capability before actual admission. Root source corrections, fixture and harness validation, full source/evidence binding and separate publication proof are required; never run a draft.18 formation validator as successor proof.
