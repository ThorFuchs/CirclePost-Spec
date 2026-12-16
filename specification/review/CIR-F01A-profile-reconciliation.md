# CIR-F01A — Circle Formation and CDA Profile Reconciliation

**Status:** Internal specification review candidate; not an accepted normative amendment, interoperability promise, or implementation authorization.
**Date:** 2026-12-02
**CDA baseline:** 0.1.0-draft.18 / AC-05, commit `48fbd1985b72363482c49d00e0ec1860c587e50c`.
**Predecessors:** CIR-FORM-R1 v1.0 (ratified product direction); CIR-F00 architecture reconciliation v0.1 (candidate).
**Scope:** Keep the existing private repository as the working specification home. Distinguish application-independent Circle formation/client requirements from CDA delivery/provider requirements. No new repository, runtime package, protocol route, provider feature, deployment, or release claim.

## 1. Authority and custody

The canonical CDA protocol remains [CDA-0001](../CDA-0001-circle-delivery-api.md), with its OpenAPI and companion profiles. Circle formation owns intended human membership, direct and attested trust, client-side cryptographic group qualification, and local activation. CDA owns technical routing membership, authorization, provisioning, atomic activation/abort/expiry, ordered opaque delivery, and retention. MLS RFC 9420 owns the cryptographic protocol. The provider is not a human identity authority or an MLS endpoint.

The existing [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md) and [CDA-MLS-001](../profiles/CDA-MLS-001-circle-mls-profile.md) describe the co-present candidate. This document proposes review of a successor asynchronous profile, not a second authoritative protocol. Until a coordinated specification amendment is approved, the existing draft controls CDA; do not advertise async compatibility, weaken admission, or accept new wire data on the basis of this review.

CIR-F00 recovered the 46-file CIR-00 source seed (archive SHA-256 `553e842c5f42da7b4183bb33577025dd128860b7f4aa849b2d0b3f80c617371a`; reconstructed archive tree `bed00984a16f8e9175d5e77a662e0c4fb0ca2ed6`; not a remote commit). At F00 no accessible independent Circle-SDK remote was identified. This was historical discovery evidence; the owner has since created the SDK repository, verified below. The F00 return archive used here has SHA-256 `30ad41540576beead445af16ba1c747d5a81a40bb09bcefbee3a70e035eeb286`. The external owner handover has SHA-256 `e3cc4eeb83a69d0b087d94631e4bff09609228e5ed39802b8bda919662abe869`. These digests identify the reviewed inputs, not an external attestation; the input archives are not imported here.

### Repository topology — CIR-D26 (owner-confirmed direction, 2026-12-02)

Use two repositories with one authoritative specification. Retain the existing private [ThorFuchs/Circle-Delivery-API](https://github.com/ThorFuchs/Circle-Delivery-API) repository as the specification and API home. The owner has established the separate private [ThorFuchs/Circle-SDK](https://github.com/ThorFuchs/Circle-SDK) implementation repository; repository access and initial main were verified on 2026-12-02. SDK initial main commit as reported by GitHub: `70cd18ddcc9e598c757b4130e38308876c5691c2eb29869feca81bcbb22cbf0b`. A documentation-only [SDK PR #1](https://github.com/ThorFuchs/Circle-SDK/pull/1) records the boundary and gated roadmap. No runtime bootstrap or implementation is authorized merely by repository creation.

| Responsibility | Circle-Delivery-API | Circle-SDK |
|---|---|---|
| Protocol authority | Normative language-independent Circle formation, trust, lifecycle and recovery profiles; CDA protocol and OpenAPI; MLS profile restrictions | Implements explicitly selected, pinned specification editions; no independent normative protocol fork |
| Interoperability evidence | Portable wire fixtures, requirement IDs, conformance cases, versioned specification artefacts | Native Swift/Kotlin consumer APIs, portable crypto adapter, native UI and execution evidence linked to the shared requirements |
| Provider | Reference provider and provider conformance, including the existing Cloudflare scaffold | Provider-neutral transport client and replaceable provider adapters |
| Dependency direction | No dependency on SDK source or EquiVetica | Consume immutable specification revisions and language-neutral fixtures; Swift-JSON is a candidate implementation dependency, not a protocol dependency |

The two repositories are release and ownership boundaries, not two competing specifications. Proposed changes to interoperability behavior MUST enter the specification review process first. Every implementation qualification record MUST identify the exact specification commit/edition, fixture revision or digest and SDK commit, plus the platform/engine under test. Specification tests, provider tests and SDK/native tests remain distinct; no test result is promoted across those scopes. Compatible implementation bug fixes do not require a specification change.

Keep the reference provider in the specification repository. No SDK runtime modules, EquiVetica domain semantics, additional repository creation, code implementation, public release, or deployment is authorized by this decision. The owner has confirmed the repository topology and established its two repositories. On 2026-12-02 the owner's subsequent go to continue as proposed was interpreted as approval of the O1–O3 architecture direction (2–8 human memberships, 7-day human formation / 30-minute pairing / 24-hour finalization, preferred protected OOB carrier). The exact normative wire and cryptographic contracts remain open; no effective amendment of draft.18, runtime or deployment is authorized. SDK module/package and engine decisions remain separate implementation-phase work.

## 2. Decision register — owner-directed target and open qualification gates

| ID | Direction | Status and dependency |
|---|---|---|
| CIR-D22 | Intentional frozen human roster; individual slot invitations; initiator-attested trust; independent complete activation; equal rights afterward | Product direction ratified in CIR-FORM-R1; technical contract not yet qualified |
| CIR-D23 | One explicitly versioned async formation target before V1 freeze; no runtime downgrade to the old co-present profile | Proposed; coordinate OI-02, OI-03/OI-11, OI-06 and OI-10 |
| CIR-D24 | CDA is wire authority; Swift-JSON 1.10.0 candidate for strict Swift JSON processing, separate RFC 8785 qualification | Proposed engineering direction; no dependency or codec changes |
| CIR-D25 | Stable human membership, replaceable device only under separately qualified recovery contract | Ratified product direction; current profile still forbids lost-key reattachment and unauthorized MLS changes |

**Decision record (2026-12-02):** O1 and O2 are the accepted architecture target for the successor profile, not the effective CDA limits in draft.18. O3 approves the preferred protected OOB direction, not a particular unqualified cryptographic carrier. D22 and D25 preserve the ratified product semantics; D23 is the one-successor-profile direction, with the exact token and edition still to be admitted; D24 selects Swift-JSON 1.10.0 as implementation candidate, with JCS and dependency integration still gated. D26 remains owner-confirmed. Any exact deadline interpretation, identity projection, cryptographic mechanism or schema change in F01B remains candidate-level until its relevant review and qualification gate is satisfied.

### O1 — Cardinality

Recommend 2–8 human memberships per Shared Circle, with one active technical endpoint per membership initially. This preserves the seed candidate upper bound and the five-person CFW03 requirement. CDA currently permits 2–4 endpoint Members; more than four remain inadmissible on the current edition. Ratification must explicitly choose a bound and account for provider capacity, request/response sizes, resource reservations, confirmation sets, OpenAPI/fixtures and conformance. No automatic multi-device admission. Personal Circles do not require MLS or CDA.

### O2 — Lifetimes

Recommend separate maximum lifetimes: human formation 7 days, individual authenticated pairing interaction 30 minutes, finalization and CDA activation window 24 hours, and actual KeyPackage validity independently checked. Values are candidates, not current rules. Define exact starts, expiry arithmetic, trusted clocks and monotonic local interaction checks. Fix the finalization deadline in the committed transcript before readiness export; require all clients to verify it. Never silently slide or renew a committed deadline. An expired or uncertain KeyPackage may only be replaced before commitment under the same authenticated membership binding and reviewed freshness rules; burned or uncertain private state is not reused. If final commitment or readiness has escaped, a changed context requires fresh formation unless a distinct renewal protocol is reviewed. Preserve serializable CDA activation/abort/expiry and receipt rules.

### O3 — Bootstrap carrier

Prefer a qualified encrypted/authenticated, recipient-bound out-of-band carrier following direct personal QR pairing, e.g. native share/import of opaque formation artifacts. This is a carrier candidate, not an admitted crypto design or UI workflow. Use reviewed existing pairing facilities and admitted standard cryptographic primitives; no plaintext fallback or forwarded QR as proof of direct personal identity. Test late acceptance, retries, loss, reordering, revocation, expired invitations, usability and platform interoperability. If it cannot meet the multi-day requirement, return a separately bounded transport/profile proposal. No CDA bootstrap mailbox, preactivation Append/Fetch/Push, formation registry or global account.

### F01A decision review — concrete amendment boundary

The following is the review recommendation, not an accepted edition change.

| Item | Proposed disposition | Evidence/limit that must be reconciled |
|---|---|---|
| O1 | Adopt 2–8 human memberships, initially one technical Member per human | [CDA-RL-001](../profiles/CDA-RL-001-resource-limits.md) maxMembers=4; OpenAPI Capabilities.limits.maxMembers.const=4, CircleProvision.roster.maxItems=4, CircleStatus.rosterSize.maximum=4. Review all roster/confirmation validation, per-Member and namespace reservation cost, fixtures and published limits before admitting 5–8. |
| O2 | Separate human formation, individual pairing and finalization clocks | CDA-FP-001 §§3–6 currently uses a single 1800-second physical ceremony and 86400-second fixed invitation deadline; CDA-RL-001 pendingFormationSeconds=86400. Preserve the existing pending-provider window rather than extending it to a week. |
| O3 | Prefer protected asynchronous out-of-band artifact exchange for the first profile | CDA-D03, CDA-0001 §6.6 and CDA-MLS-001 exclude provider-assisted bootstrap. A manual share/import carrier is a feasibility candidate; no new CDA route or advertised feature is needed unless review demonstrates necessity. |
| D23 | One successor profile before V1 freeze | OpenAPI Capabilities.formationProfiles contains cda-formation-v1 and CircleProvision.formationProfile is fixed to cda-formation-v1; draft.18 requires exact edition admission. Any successor name or changed meaning requires coordinated normative, OpenAPI and evidence updates. |

**Proposed O2 timing semantics for decision:** freeze the intended roster and start its non-sliding seven-day acceptance window when the first invitation becomes externally usable. Each individual pairing session must complete within 1800 seconds measured under qualified clock/continuity rules; an unused expired or revoked invitation does not silently change the intended roster. After all slots are qualified, start finalization before the human acceptance deadline, and commit its single fixed 86400-second deadline before any readiness evidence escapes. This yields a proposed maximum elapsed duration of eight days from initial freeze, not a sliding renewal and not eight days of CDA pending storage. All finalization and provider confirmations must satisfy the committed cutoff. Define exact timestamp fields, clock and recovery semantics during normative integration; no new field names are approved here. KeyPackages have their own independently checked lifetime; obtain or refresh eligible material before final context lock, never by substituting a bound human identity or reusing uncertain private state.

**Proposed O3 qualification boundary:** compare the original co-present ceremony (does not meet multi-day formation), protected OOB share/import (preferred minimal candidate), and a separately reviewed asynchronous transport extension (fallback design only if needed). The OOB candidate must carry the actual final manifest/MLS Welcome and authenticated readiness evidence to each required client, support recipient binding, expiry and replay-safe duplicate handling, and allow each client to obtain the complete independent evidence set. Pairing alone is not activation; multiple artifact transfers may still be necessary. Users must not inspect or manually synchronize keys. Demonstrate a three-person multi-day journey, five-person journey, interrupted and late imports, nonactivation on incomplete or conflicting evidence, and native Apple/Android feasibility. If the flow cannot satisfy the user experience or security contract, stop and return a bounded alternative rather than adding a hidden mailbox or using the ordinary Circle Log early.

**Scope conservation:** no change to the current twelve CDA operations, fifteen schemas, 90-day per-message retention, fixed active membership, first-Leave closure, conditional Append, exact UInt64 string domain or strict edition admission is made by this decision review. The schema constraints named above remain effective for the existing draft. Review candidate scope and evidence are distinct from normative amendment and actual qualification.

## 3. Candidate normative client profile — CIR-FP-001

The following MUST language describes requirements for the proposed successor profile, not newly effective CDA rules.

1. The initiator MUST commit to the intended human roster, Circle and attempt scope, applicable fixed membership policy and supported profile before any externally usable invitation. Each invitation MUST authorize one distinct slot and bind that commitment, freshness and the authenticated origin. Acceptance MUST bind the same intended agreement and the participant's slot. Reissue for an unbound slot MUST invalidate the earlier invitation at the binding authority; stale offline bytes are not membership evidence. No claim of immediate remote revocation under partition.
2. A slot MUST be bound to at most one qualified human MembershipID; initial technical MemberID and device credential mapping MUST be unambiguous. Display names MUST NOT authenticate identity. The initiator directly authenticates each invitee using qualified pairing and attests the other bindings. Each participant MUST be informed of the trust distinction; neither signatures nor server records establish civil identity. A malicious initiator can misrepresent an intended person's identity.
3. Regular application payload transmission, exposure and application cursor advance MUST remain blocked until independent local activation. Formation data and local application drafts MUST remain separate. For n members the trust topology requires n−1 direct initiator pairings, not zero follow-up artifact exchanges.
4. After all slots are qualified, establish the exact authorized MLS roster using admitted MLS 1.0 engine semantics. Preserve the existing suite, raw identifier mapping, separation of CDA and MLS keys, one initial Add Commit and Welcome validation where compatible; verify actual leaves, credentials, context, package freshness and single-use semantics. No custom MLS protocol. No membership-changing proposal or Commit becomes application-authorized merely because cryptographically valid.
5. The final commitment MUST bind the intended agreement, authenticated slot/member/device bindings, policy and verified initial MLS context. The technical CDA descriptor MUST be a verified projection, not a competing human roster. The exact encoding, domain separation and MLS-derived proof of possession are security review gates. A public context hash or provider confirmation count alone MUST NOT suffice.
6. Each participant MUST durably lock one finalization context before exporting its authenticated readiness evidence. Every local client MUST validate the complete unique set of intended participants' evidence for the same final context and actual MLS state. Honest signers under nonrollback assumptions MUST NOT acknowledge conflicting contexts. Duplicates are idempotent; known conflicts block. No unconditional Byzantine agreement, global identity uniqueness or rollback resistance is claimed.
7. For CDA transport, require compatible provisioning and matching active status in addition to qualified local readiness; server status MUST NOT manufacture local trust. Creator-only provisioning and each member's independently signed technical confirmation should be retained if the reviewed projection permits. An active Circle MUST NOT require the initiator as administrator or relay. Loss of the initiator before necessary evidence/provisioning may require a new attempt.
8. Persist attempt metadata, accepted commitments, freshness and terminal records safely across supported restart; device-bound live crypto state MUST NOT be cloned from stale backup. Abandonment blocks local activation; once evidence escapes it does not prove remote cancellation. After possible provisioning, retain protected credentials for the existing serialized abort/activation/expiry reconciliation. If activation wins, ordinary Leave/Closure applies. Known terminal state MUST NOT revive from delayed messages.
9. Fixed human membership MUST survive activation, software updates and closure. No external join, policy upgrade, roster expansion, administrator election or automatic history disclosure. Device replacement requires the separate recovery contract and does not change human membership. Until qualified, preserve current restrictions and safe new-Circle path. Closure is terminal.

## 4. CDA impact and conservation — CIR-CDA-CR-01

| Contract | Baseline | Review obligation |
|---|---|---|
| CDA-FP-001 §§1–5 | Physically co-present all-peer invitation/offers/readiness, 1800-second ceremony, 86400-second initial invitation expiry | Explicit async profile, separate local evidence and deadlines, technical projection |
| CDA-FP-001 §6 / CDA-0001 §4 | Creator provisioning, unanimous signed confirmations, serialized terminal outcomes | Preserve existing operations and atomicity where sufficient; define exact descriptor/profile/time changes |
| CDA-D03 / CDA-0001 §6.6 | No provider-assisted initial bootstrap; negative capability, unassigned Welcome route | Preserve exactly unless separately reviewed alternative is authorized |
| CDA-RL-001 / OI-06 | 2–4 endpoint Members and fixed resource envelope | Evaluate O1 against all bounds, quotas and capacity reservation |
| CDA-MLS-001 / OI-10 | Fixed roster, exact binary framing, independent signing keys, initial group and ordered commits | Requalify initial formation evidence; preserve post-activation rules |
| CDA-KL-001 / CDA-0001 §5.6 | Current-key continuity and separately authorized rotation; lost key requires new Circle | Recovery review only under CIR-CDA-CR-02; no implicit relaxation |
| CDA-CL-001, CDA-RT-001, AC-01–05 | Terminal closure, 90-day retention, exact wire/auth/order/recovery/evidence semantics | Conserve; no weakening, no hidden bootstrap or provider state |

Recommend one new explicitly named async profile (working token `cda-formation-async-v1`, not registered or advertised). Before first release, review supersession of the co-present candidate rather than implement two ceremonies. Pin exact edition, profile and mandatory capability allowlist; no inference from /v1 or silent fallback. The next amendment must update the normative sources, decision register, OpenAPI, fixtures, provider limits, catalogue and publication requirements together wherever affected. A new review document itself changes no wire semantics. No operation/schema inventory change is proposed at this stage.

## 5. Wire and dependency boundary

CDA draft.18 Appendix G remains binding for its candidate edition: exact UInt64 sequence domain as canonical ASCII decimal strings, final UInt64 reserved for the empty retained floor, strict decoded duplicate-free bounded JSON, bounded timestamps, exact response/status and discovery compatibility. Preserve AC-03 signed immutable Append predecessor, authenticated MLS position and durable pending state, AC-04 continuity/fencing and AC-05 evidence custody.

Swift-JSON 1.10.0 at commit `564ca8ce5ea057edc847666c4223da20084fc59c` is the candidate Swift-side JSON parser/value/schema foundation. The package's documented deterministic scalar-key sort is not a cryptographic canonicalization claim. Qualify JCS separately for only those objects for which CDA requires RFC 8785, including UTF-16 property-name ordering and exact string/number serialization. Test duplicate decoded names, surrogate and UTF-8 failures, noncanonical numbers, resource bounds, and exact sequence/timestamp boundary values. Use shared language-neutral Swift/Kotlin/TypeScript fixtures. Preserve MLS TLS binary serialization, never JSON-reencode MLS or silently reencode signed HTTP bodies.

## 6. Admission gates and next review

| Gate | Required result | Current status |
|---|---|---|
| F01A-01 | Owner-directed O1–O3 architecture target, D22–D26 direction and residual technical gates | DIRECTION_ACCEPTED (owner go interpreted as above); technical qualification open |
| F01A-02 | Approve exact successor profile name/edition and map all CDA source and catalogue dependencies | OPEN |
| F01A-03 | Specify qualified OOB transport, renewal, readiness proof, conflict and rollback assumptions | OPEN |
| F01A-04 | Specify local abandonment versus authoritative terminal outcome and failure recovery | OPEN |
| F01A-05 | Preserve FORM-01–28, CFW01–32 and existing CDA and SDK gate IDs; identify precise fixture/test changes | OPEN for integrated baseline; F00 crosswalk is candidate evidence |
| F01A-06 | Review exact amended normative sources and machine-readable contracts before code | OPEN |
| F01A-07 | Native/MLS/provider interoperability, security, crash/restart and adversarial qualification | NOT_RUN |

CFW03 (five humans) cannot pass under draft.18 capacity; CFW13 (device replacement) cannot pass under current recovery restrictions. CFW02 requires actual multi-day asynchronous formation and CFW32 requires Apple/Android evidence, not design inspection. Preserve all prior evidence and distinguish design checks from product qualification. No tests are claimed by this document.

**Return decision:** progress to [CIR-F01B-A — Intentional Asynchronous Formation](CIR-F01B-formation-profile-candidate.md), the normative semantic amendment candidate and exact dependency inventory. This is a staged integration, not the effective successor edition. Keep CR-02 independent; complete F01B-B coordinated source changes and F02 wire/conformance qualification before a specification freeze or SDK bootstrap. No implementation, merge, freeze or deployment is implied.
