# CDA-0001 Open Issues

**Status:** Items are open unless explicitly marked resolved by a reviewed decision record. The Q1 owner decision accepts technical integration/design and publication custody at the exact Q1 tree, not resolution of any remaining OI/AC security or product issue. Current qualification state: [REVIEW-GATES](REVIEW-GATES.md). Dated historical descriptions below retain their original scope.

| ID | Topic | Decision / remaining work | Blocking area |
|---|---|---|---|
| OI-02 | Formation and roster binding | F03B-4 draft.19 integrated, F03B-1/2/3 design owner-ratified; exact intended roster, asynchronous pairing, protected OOB, commitments and readiness; independent security, real QR/MLS and provider qualification OPEN | Provisioning and activation |
| OI-03 | Welcome delivery | CDA-D03 candidate excludes provider-assisted bootstrap from V1; contract, negative route and schema design witnesses executed at Q1; independent actual qualification remains open | V1 scope review |
| OI-04 | Leave/closure | CDA-CL-001 / CDA-D04 candidate defines terminal first Leave, read-only survivors, further self-departure, receipt recovery and transaction gates; review/qualification pending | Circle lifecycle |
| OI-05 | Retention and deletion | Owner-approved 90-day transport window and local ownership; CDA-RT-001 / CDA-D05 candidate defines logical expiry, ID replay, prefix cleanup and closed metadata retirement; review/qualification pending | Log and privacy |
| OI-06 | Resource limits | Candidate 2–8 Members, unchanged per-Member and retained payload limits; full resource-envelope and namespace qualification OPEN | Capabilities and abuse controls |
| OI-07 | Push token protection | CDA-PT-001 / CDA-D07 candidate defines scope-bound randomized token encryption, key lifecycle, generation-safe dispatch and adapter isolation; review/qualification pending | CDA-PUSH |
| OI-08 | Push modes | CDA-PM-001 / CDA-D08 defines generic-alert and background-wakeup, APNs/FCM mapping, one-hour hint expiry, app-wide mode coalescing and Pull behavior; review/qualification pending | CDA-PUSH |
| OI-09 | Provider conformance | CDA-CF-001 / CDA-D09 candidate: complete catalogue inventory, common runner/report, portable bounded HTTP probes and strict evidence gates; full live case execution and independent review remain open | Conformance |
| OI-10 | MLS profile compatibility | CDA-MLS-001 successor initial binding, actual epoch/readiness and same suite, framing/AAD and postactivation log; real MLS/HPKE/native/storage and independent review OPEN | Client interoperability |
| OI-11 | Welcome bootstrap location | CDA-D03 candidate makes out-of-band formation exclusive for V1; review together with OI-03. Real MLS and local transfer qualification remain OI-02/OI-10 gates | Formation scope review |
| OI-12 | Provider backup semantics | CDA-BR-001 / CDA-D12 candidate: continuity proof, external fencing and quarantine, no automatic historical restore or app-managed backups for initial Cloudflare deployment; actual platform/operational review pending | Privacy |
| OI-13 | Optional delivery receipts | CDA-DR-001 / CDA-D13 candidate excludes endpoint delivery/read/processing receipt APIs, shared cursors and receipt storage from V1; ordinary opaque application acknowledgement remains possible | V1 scope review |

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
- loss of the current private key requires new QR pairing and a new Circle/MLS group unless the already authorized Phase 2 exception in CDA-KL-001 section 4 applies; no server-side account recovery.

The complete contracts are [CDA-AP-001 — HTTP Authentication Profile](profiles/CDA-AP-001-http-authentication.md) and [CDA-KL-001 — Authorization Key Lifecycle](profiles/CDA-KL-001-authorization-key-lifecycle.md). The decision record is [CDA-D01](decisions/CDA-D01-http-endpoint-authentication.md).

Cross-platform private-key storage and cryptographic-library qualification remain consumer implementation gates, not unresolved CDA wire-protocol decisions. OI-02 now has a proposed complete profile in [CDA-FP-001](profiles/CDA-FP-001-circle-formation.md) and [CDA-D02](decisions/CDA-D02-circle-formation.md). It is not sealed until review and the required qualification.

## OI-03 / OI-11 review candidate

[CDA-D03](decisions/CDA-D03-welcome-bootstrap-boundary.md) proposes excluding the entire provider-assisted initial Welcome/KeyPackage path from V1. Both issues remain review candidates, not sealed decisions. No remote invitation service, mailbox, retention or cursor is needed for the physical formation profile. Actual local artifact transfer, MLS and client verification remain qualification gates; no new wire security primitive is introduced.

## OI-04 review candidate

[CDA-D04](decisions/CDA-D04-circle-leave-and-closure.md) and [CDA-CL-001](profiles/CDA-CL-001-circle-closure.md) record the owner-approved fixed-roster closure principle and proposed precise V1 semantics. The 24-hour receipt window, read-only remaining keys, cancellation of rotations and Push, and no Append receipt retry after closure are candidate decisions; CDA-RT-001 now defines the OI-05 retention candidate; CDA-BR-001 defines the OI-12 recovery boundary; actual physical backup/restore qualification remains open. Actual provider/auth/concurrency and client qualification remain open.

## OI-05 review candidate

[CDA-D05](decisions/CDA-D05-retention-and-local-ownership.md) and [CDA-RT-001](profiles/CDA-RT-001-retention-and-local-ownership.md) record the owner-approved fixed 90-day transport window and user-local long-term ownership. MessageID admission, logical expiry/clock safeguards, cleanup cadence and bounded closed metadata are proposed details, not separately approved product choices. OI-06 covers admission quotas; CDA-BR-001 and actual physical backup/restore qualification. No server-side history archive, successor relationship or local data recall.

## OI-06 review candidate

[CDA-D06](decisions/CDA-D06-resource-limits.md) and [CDA-RL-001](profiles/CDA-RL-001-resource-limits.md) define a small, accountless resource profile. All numeric limits and reservation policy are proposed design defaults; actual deployment ceilings, storage overhead, operational cost, infrastructure abuse protection and end-to-end implementation remain to be qualified. No changes to the owner-approved 90-day retention or local data ownership.

## OI-07 review candidate

[CDA-D07](decisions/CDA-D07-push-token-protection.md) and [CDA-PT-001](profiles/CDA-PT-001-push-token-protection.md) specify a proposed AES-256-GCM/HKDF protected-record profile, key rotation and bounded generation-safe Push lifecycle. These are engineering choices for review, not additional owner approvals. Actual secret custody, production rotation/recovery, native APNs/FCM adapters, no-log instrumentation and backup behavior remain qualification gates. OI-08 retains native mode and platform payload decisions. Core remains independent of Push.

## OI-08 review candidate

[CDA-D08](decisions/CDA-D08-push-modes.md) and [CDA-PM-001](profiles/CDA-PM-001-push-modes.md) propose exactly two modes: non-urgent localized generic-alert and silent background-wakeup. Both are optional and content-free. One-hour TTL, localization keys, Android channel/priority, APNs priority, static mode collapse IDs and the FCM stable HTTP v1 mapping are candidate defaults, not separately approved product choices. Actual device permission/background behavior, platform adapter delivery/error classification, FCM/APNs credentials and independent native qualification remain open. No Core behavior depends on either mode.

## OI-09 review candidate

[CDA-D09](decisions/CDA-D09-provider-conformance.md) and [CDA-CF-001](profiles/CDA-CF-001-provider-conformance.md) define a reproducible manifest/runner/report and cross-provider qualification procedure. The original 157-case inventory and subsequent 170-case baseline are historical milestones, including the initial thirteen client/MLS cases and seven formation gates. The current draft.19 manifest and requirement-family crosswalk control the effective case inventory: 236 active cases, including 29 client-MLS cases, and five retired IDs. Preserve all historical case identities and evidence; no count, case association or design-suite result proves actual execution, independent semantic acceptance or certification. Existing design suites are separate evidence and cannot promote Provider case results. Portable HTTP probes cover a deliberately limited observable subset; unavailable instrumented, native, review and client gates remain NOT_RUN. The candidate is not a complete certification executable or a conformance claim. No new CDA routes or provider resources.

## OI-10 review candidate

[CDA-D10](decisions/CDA-D10-circle-mls-profile.md) and [CDA-MLS-001](profiles/CDA-MLS-001-circle-mls-profile.md) propose a single MLS 1.0 suite, fixed roster and signing-key binding, private-message-only log, ordered self-update Commits, strict current-epoch processing, bounded ratchets and durable own-echo/outbox policy. The initial thirteen client/MLS gates and seven formation gates are historical subsets; the current case inventory is stated under OI-09. Actual MLS engine, native Swift/Kotlin bindings, real interoperability and independent cryptographic review remain NOT_RUN. The Provider still stores only opaque bytes, and the proposed profile is not a new CDA wire capability.

## OI-12 and OI-13 review candidates

[CDA-D12](decisions/CDA-D12-backup-and-recovery.md) / [CDA-BR-001](profiles/CDA-BR-001-backup-and-recovery.md) propose a fail-closed recovery and backup boundary. Physical platform retention, external fencing and actual recovery continuity are not qualified. [CDA-D13](decisions/CDA-D13-delivery-receipts-boundary.md) / [CDA-DR-001](profiles/CDA-DR-001-delivery-receipts-boundary.md) propose no Provider endpoint acknowledgement extension in V1. Both preserve prior persistence/Leave receipts and user-local ownership. All 13 original issue topics now have a decision record or review candidate; this is not sealing or production conformance.

## AC-01 consolidated review

All original OI topics have a decision record or review candidate, but only OI-01 is resolved. [AC-01 findings](review/AC-01-architecture-review.md) are an additional, explicitly open review ledger. No specification RC, decision seal or production enablement follows from a successful publication or design build.

## Decision discipline

An issue is not resolved by an implementation convenience or an undocumented default. Resolve it by:
1. recording the decision and rationale;
2. updating CDA-0001;
3. updating OpenAPI;
4. updating shared fixtures and conformance tests;
5. reviewing security and interoperability impact.

The Cloudflare provider MUST remain fail-closed until OI-02 formation/roster binding and the required implementation security qualification are complete.

AC-02 draft.15 adds candidate HTTP formalization for AC-F001–F004/F007. See [CDA-AC02](decisions/CDA-AC02-http-authorization.md) and CDA-AP-001 sections 13–16. Findings remain open pending actual HTTP/gateway/cache/transaction and independent review; no RC or production enablement.

AC-03 draft.16 candidate: conditional Append, offline intent and lifetime Circle-local authorization public-key uniqueness; [CDA-AC03](decisions/CDA-AC03-offline-cryptographic-continuity.md). AC-F005/F006 remain open pending review and live evidence.

AC-04 draft.17: operational/native candidate CDA-AC04. AC-F008–F010 remain open for actual implementation, platform and independent qualification. No production recovery or native Push service enabled.

AC-05 draft.18 proposes exact wire bounds, edition compatibility and independently reviewed case evidence. AC-F011–F013 remain open pending actual implementation and independent review. No specification freeze or live qualification.

## CIR-F02C integrated review gates

See [review admission gates](REVIEW-GATES.md). The prior AC-01–05 decisions and findings remain conserved. CR-02 active membership recovery is separately open; do not weaken existing lost-key restrictions. No effective edition, production, SDK bootstrap or specification freeze follows from the materialized review candidate.
