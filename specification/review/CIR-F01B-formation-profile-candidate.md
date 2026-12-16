# CIR-F01B-A — Intentional Asynchronous Formation: normative amendment candidate

**Document:** CIR-FP-001 candidate, revision A  
**Date:** 2026-12-02  
**Status:** Proposed normative text for the successor formation profile; NOT an effective amendment of CDA draft.18, NOT qualified.  
**Authority:** CIR-FORM-R1 ratified product direction; CIR-F01A owner go to continue as proposed, interpreted as approval of O1–O3 direction on 2026-12-02. Exact cryptographic constructions and wire fields remain review gates.  
**Baseline:** CDA 0.1.0-draft.18, `48fbd1985b72363482c49d00e0ec1860c587e50c`; preceding [F01A review](CIR-F01A-profile-reconciliation.md), `d47d8b4c12483e1f2bca7150fe6fc82d12e4474a`.  
**Scope:** Normative semantic integration, precise amendment inventory, traceability and negative admission gates. No runtime source, effective schema, capability, deployed provider, specification freeze or SDK bootstrap.  
**Target profile token:** `cda-formation-async-v1` (proposed exact token; not registered, advertised or accepted on the existing edition).

## 1. Normative scope and authority

The following MUST language specifies the candidate successor. Until an amended edition is consistently integrated and independently reviewed, current [CDA-0001](../CDA-0001-circle-delivery-api.md), [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md), [CDA-MLS-001](../profiles/CDA-MLS-001-circle-mls-profile.md) and their published fixtures remain unchanged. The old co-present profile MUST NOT be claimed to meet this candidate. No automatic fallback between profiles. The final specification MUST contain only one authoritative definition of each commitment, wire object and admission rule.

A Shared Circle is a local-first collaboration context with 2–8 fixed human memberships, initially exactly one authorized device instance per membership. A Personal Circle is outside this shared-formation and CDA contract. Formation is client-side trust and group establishment; CDA provisioning is technical routing admission; local activation requires the conjunction of qualified formation evidence and matching active CDA state. The provider MUST remain opaque to MLS and MUST NOT become the authoritative source of human identity, labels, invitations or local formation state.

The historical initiator coordinates formation only. No permanent administrator, membership voting, remote removal, global identity directory or application-domain object is added. No membership extension or implicit historic-data disclosure is authorized.

## 2. Identity, roster and immutable commitments

| Logical value | Meaning and invariants |
|---|---|
| CircleID | Fresh Circle scope; non-reusable; existing CDA canonical identifier encoding |
| FormationID | Fresh attempt scope distinct from CircleID; not reused on restart/new attempt |
| SlotID | Unique reserved human position within the immutable intended roster |
| MembershipID | Stable Circle-local identity of one human membership, associated with exactly one slot |
| Technical MemberID | CDA authorization and MLS BasicCredential identity in the initial profile |
| DeviceInstance | Authorized cryptographic client acting for one membership; initially exactly one |
| InvitationID / generation | Single-slot, attempt-scoped invitation freshness and reissue identity |

Do not invent an extra stable identifier solely to mirror an existing equivalent one. During F01B-B, decide whether MembershipID and initial Technical MemberID can be the same identifier under the recovery contract; the logical distinction MUST be conserved. Device-specific credential changes MUST NOT silently become human membership changes. All identifier representations and collision/uniqueness checks must be frozen at the wire gate.

The initiator MUST define the complete intended roster before any externally usable invitation, including its own slot. The manifest MUST bind CircleID, FormationID, initiator scope, profile/compatibility, provider origin, policy, canonical ordered slot identities and agreed identity representation, and human-formation deadline. Display labels may coincide; they MUST NOT authenticate identity. A committed label cannot be changed to circumvent roster immutability; a purely local alias has no protocol authority. The participant count is derived from slots, not a second mutable authority.

A draft can be edited. When the first invitation can leave the initiator's control, the exact intended agreement MUST be durably frozen before export. After that event, change to a person, committed label, policy or slot set requires a new attempt and fresh acceptance. An intended person may decline; no automatic smaller group. Neither a signed nickname nor a slot reservation proves civil identity.

## 3. Time contract — O2

All deadline arithmetic MUST use checked exact integral UTC seconds in the representable CDA domain; no float conversion, wrap, clock rollback authorization or silent clamping. Local timed interactions use qualified monotonic elapsed time in addition to absolute expiry. A system with uncertain time or continuity MUST fail closed; restarting a process is not permission to reset a deadline.

| Window | Start | Strict upper boundary |
|---|---|---|
| Human formation | Durable roster freeze before first invitation export, time H | H + 604800 seconds (7 days) |
| Individual pairing | Local authenticated session start | 1800 elapsed seconds, and all applicable invitation/formation deadlines |
| Finalization | Durable start F after every slot is bound/accepted, F strictly before H + 604800 | F + 86400 seconds (24 hours) |
| CDA pending activation | Provisioning after local readiness is qualified | Same fixed F + 86400 cutoff, not receipt time + 24 hours |
| KeyPackage validity | Each actual package's admitted lifetime | Strictly valid at required RFC/profile use; at most qualified limit, no later than finalization cutoff for the material used |
| Active Circle | Qualified local activation | No formation timeout closes an already activated Circle |

These are upper bounds, not guaranteed availability. The maximum combined wall-clock window is less than eight days from H if F must start strictly before the first deadline; an accepted terminal outcome can be learned later. Both H and F, and exact cutoff arithmetic, MUST be bound into the agreed evidence before it is exported at the relevant phase. The chosen proposal retains CDA descriptor issuedAt/expiresAt for F/F+86400, not H/H+604800; human timing remains local. This semantic change MUST be bound to the new profile and exact edition. No provider resource reservation during human formation. Do not silently extend an exported invitation, formation, KeyPackage or finalization deadline. The finalization cutoff limits admission/activation, not the later local observation of an already valid activated outcome; after a deadline, uncertain outcome reconciliation follows the existing authenticated status/terminal rules and MUST NOT create a new activation.

## 4. Invitations, authenticated pairing and consent

An invitation authorizes exactly one slot in one immutable formation, binds the intended manifest commitment, issuer, selected profile, provider origin, invitation freshness/expiry and authenticated pairing bootstrap. Possession, scan, forwarding or import of the invitation alone MUST NOT establish a membership. The invited person MUST inspect the complete intended roster, their own slot, initiator and fixed policy, distinguish intended versus paired participants, and understand the initiator-mediated trust model.

A successful pairing MUST authenticate the peer through the existing qualified direct trust interaction; bind the participant's slot and acceptance to the same intended agreement; establish proof of possession of the relevant identity credentials; and durably record the association before emitting evidence. It MUST NOT be possible for one membership or initial technical MemberID/credential to occupy two slots. Duplicate keys, conflicting binding, substitution and cross-attempt replay fail closed. Repeated identical successful delivery is idempotent and MUST NOT allocate a new membership.

Reissue is permitted for an unbound slot only. The initiator MUST durably supersede the earlier invitation before issuing a new one and reject late consumption of older generations. An offline peer may not instantly know about supersession; its local provisional acceptance does not prove authoritative binding. Final evidence MUST exclude superseded, rejected, expired-at-admission or unresolved bindings. A bound slot's human membership MUST NOT be replaced through reissue. Uncertain durable binding or unrecoverable device material requires explicit safe restart, not silent replacement.

For n intended people, n−1 direct initiator pairings suffice for the direct trust topology. Participants verify the initiator's authenticated attestations of other slots, not fictitious direct personal authentication of those people. Additional direct verification may be optional in a later design. No claim is made that cryptography recognizes the intended natural person independently of honest human recognition and the initiator.

## 5. Finalization, MLS and readiness

### 5.1 G01 — Formation complete

Before starting F, all slots, including the initiator, MUST have unique accepted qualified bindings, one initial technical endpoint each and compatible credentials. The initiator MUST durably commit to the finalization attempt and fixed F cutoff before issuing finalization material. Each recipient MUST verify its own slot, original intended manifest, every attested binding, policy, provider origin and exact profile. A missing, extra or different member MUST block progress.

### 5.2 G02 — Group established

Conserve MLS RFC 9420 and current CDA-MLS-001 initial-group mechanics: MLS 1.0, suite 0x0001, raw CircleID group_id, BasicCredential containing the raw technical MemberID, distinct MLS and HTTP authorization signing keys, fresh independently generated credentials, creator-only epoch 0, one initial Commit containing all noncreator Add proposals by value and populated UpdatePath, common Welcome with ratchet_tree, verified epoch 1 and exact complete MLS leaf roster. These inherited choices are subject to actual engine qualification; do not implement a substitute cipher or infer MLS success from synthetic hashes. No old group state or external join.

A KeyPackage MUST be verified for signature, credential, leaf, suite/version, freshness and exact bytes by the admitted MLS engine; private init state MUST be single-use. If stale before final context lock, only an authenticated renewal preserving the same slot and membership binding may be considered under the separate renewal contract. A new KeyPackage is not a new person. Never reuse consumed, aborted or crash-uncertain state. If renewal or recovery is not qualified, fail safely and create a fresh formation; do not extend a locked context or its deadline.

The final authenticated formation manifest MUST bind the accepted intended manifest, all final slot-to-membership-to-device/credential associations, fixed policy, exact initial group context and technical routing descriptor. Each client independently derives and compares the same final commitment from its validated state. The technical CDA descriptor MUST be a projection of that evidence, not another human roster. The Provider receives only the existing style of technical descriptor and opaque context/roster commitments, not human labels, KeyPackages, Welcome, raw group secrets or transcript preimages. Reuse existing domain-separated SHA-256/JCS transcript and descriptor-commitment architecture where safe, with a new profile-bound transcript and explicit separation from the old profile. The exact preimages, domain strings, encodings, array ordering and bounded sizes are F02 work; this semantic text MUST NOT be used as a wire codec.

### 5.3 G03 — Activation qualified

Each participant MUST verify actual MLS epoch-1 membership/context, display or otherwise obtain the required explicit acceptance against the same intended agreement, and durably lock one final context before exporting its readiness statement. Readiness MUST authenticate the participant and bind profile/version, CircleID, FormationID, slot/member, authorized device credential, intended/final commitments and verified initial MLS context. Proof of access to the expected MLS cryptographic state is required under the qualified threat model; a public group-context hash, provider status or creator signature alone is insufficient.

The exact readiness construction is NOT admitted by this document. Compare an MLS-authenticated control-message approach and an established MLS-derived binding with independently authenticated per-member statements. A group-shared secret is not exclusive individual evidence; explicitly analyze collusion, forwarding and what possession can actually establish. No custom key agreement, no raw secret disclosure, no premature use of the normal CDA log. Every client MUST obtain and validate the complete unique set of readiness statements for the same final context, including its own. Authenticated evidence can be relayed without re-signing or changing its meaning. This does not imply guaranteed delivery or coordinator failover.

Durable one-context commitment MUST precede external readiness visibility. Identical retries are idempotent, incompatible contexts are refused and known conflicts block. This provides a single-finalization safety argument only for honest participants with qualified nonrollback persistence and verification; malicious signers, stale backups and partitions limit the guarantee. No universal consensus claim.

## 6. Out-of-band formation control — O3

The chosen direction is asynchronous, encrypted, recipient-bound artifact exchange after direct trust establishment, not a new CDA preactivation service. Native share/import is a feasibility candidate. Distinguish an invite/accept exchange, authenticated binding or renewal, final manifest and Welcome transfer, readiness statement distribution, and abort/conflict signaling. These are semantic message classes, NOT new wire object names or schemas. Messages MUST be scope- and recipient-bound where confidentiality requires, authenticate origin, protect confidentiality as required, reject invalid/expired/replayed/mismatched material and avoid plaintext fallback. Relays MUST NOT gain authority to impersonate a signer. Duplicate/reordered/delayed messages MUST NOT bypass state or expiry checks. Actual cryptographic carrier, allowed sharing paths, persistent pairing material, message envelope limits and UX need qualification.

The consumer MUST NOT manually synchronize keys or verify cryptographic byte strings. Demonstrate separate Monday/Wednesday pairing, later finalization distribution and independent readiness import. The n−1 pairing claim does not count additional artifact deliveries. A delayed or unavailable participant may prevent activation; never silently omit them. Retain the required negative Welcome capability and deny the unassigned route. No pending Append/Fetch/Push, provider-assisted KeyPackage/Welcome, formation registry or new REST operation. If OOB does not meet the user journey, return a separately reviewed bounded change proposal, not a hidden network fallback.

## 7. CDA projection and activation — conservation

Subject to coordinated wire/profile revision, retain the existing provisioning descriptor shape (technical fields only), same creator-signed provisioning operation, immutable exact committed descriptor, each Member's independently signed activation confirmation, distinct-member counting, atomic last confirmation with all-key activation, strict cutoff, authenticated terminal retries, non-reuse and status semantics. The candidate changes the profile and cardinality, not the basic operation model. Provider MUST NOT infer or claim MLS readiness merely from a commitment or confirmation count.

Each client MUST have validated complete readiness before sending its own activation confirmation. In particular, creator provisioning requires its complete readiness. Ordinary payload send/receive exposure and post-formation MLS log use require both local G01/G02/G03 and verified matching active CDA state (exact CircleID, FormationID, R, roster size, activated outcome and valid status). No provider status substitutes for a local evidence set. A client with late evidence can locally activate later, only if matching active-state and ordinary-access requirements remain satisfied; no simultaneous global transition. Keep the existing active-only signed conditional Append, exact predecessor and MLS AAD, strict cursor rules and local information ownership. No additional application data on the bootstrap path.

### 7.1 Local lifecycle and authoritative outcome

| Local state | Admission/transition | Authority and persistence |
|---|---|---|
| Draft | Editable intended roster | Initiator local draft |
| Forming | Freeze before first invite export; async pairing | Immutable local intended agreement, invitation generations, qualified bindings |
| Activating | All slots bound, F committed; establish group and readiness | Local evidence, exact finalization lock, staged crypto; provider pending only after valid provisioning |
| Active & Sealed | G01/G02/G03 AND matching verified active CDA state | Each local client independently; fixed human roster; initiator role expires |
| Abandoning / outcome uncertain | Local decision to stop or uncertain terminal race | Blocks local regular operations; not a new CDA state or assertion of global abort |
| Aborted / expired | Definitive local never-provisioned/never-externalized path or qualified terminal evidence, subject to reconciliation rules below | Persist tombstone and terminal evidence, no reuse; no subsequent activation of abandoned local state |
| Closed | Verified ordinary Leave/Closure | Existing CDA-CL-001 terminal semantics, no new send or reopening |

Local abandonment MUST block local readiness/activation and normal operations. Before externally visible readiness or possible provisioning, discard unfinished attempt state safely, preserve non-reuse/terminal metadata, and notify paired peers where possible. If evidence has escaped, a local abort signal is not proof every peer stopped; if the provider may have been contacted, retain protected credentials and reconcile the existing signed abort/activation/expiry operation. A matching server terminal outcome is required to claim authoritative CDA abort. If own activation confirmation has already escaped, activation may win despite local abort intent. If activation won, the existing ordinary Leave/Closure contract governs global closure. No unqualified local cancellation revokes remote state; no unknown outcome is reported as successful abort. If access is lost, the user may abandon local state but MUST NOT claim global closure. After a definitive terminal state, delayed/reordered artifacts or stale backups MUST NOT reopen it. Restart uses fresh attempt/Circle identities and fresh keys; never reuses prior acceptance or shares history automatically.

## 8. Persistence, recovery, closure and fixed membership

Separate recoverable metadata from device-bound live crypto and irreversible one-use state. Ordinary supported process/device restart MUST preserve accepted commitments, freshness, terminal facts and finalization locks; resumability requires qualified secure persistence, not restoration of a historical image. Missing or uncertain key material blocks and may require restart. Preserve CDA-BR-001 provider fencing/current-cut authority and no production historical restore. These are separate from client rollback qualification.

The immutable human roster and fixed policy remain bound for the Circle lifetime. No Add/Remove, ReInit, external join or policy upgrade that circumvents the current pinned roster and postactivation MLS rules; valid MLS cryptography does not authorize an application-disallowed operation. The initial one-device-per-membership restriction is effective for this candidate until recovery is separately qualified. Stable Membership – Replaceable Device is the product direction, not permission to replace a lost key now. CIR-CDA-CR-02 must define recovery credential authority, fresh device key/leaf binding, old-device revocation, concurrent recovery and history handling without admission of a new person. Current-key CDA rotation remains independent of MLS epochs; preserve lost-key new-Circle behavior until a qualified replacement contract. No automatic restoration of the initiator's expired coordination authority. Ordinary self-Leave closes the active Circle under CDA-CL-001, with read-only authorized retained history for remaining members; no new membership, no reopening, no provider-side history projection.

## 9. Exact CDA amendment inventory — CIR-F01B-B and F02

This inventory is based on the pinned draft.18 sources; file names below identify actual baseline artifacts, not claimed modified files. Before an effective edition change, expand the dependency search over the entire tree and reconcile every hard-coded old profile, bound and fixture. Do not merely substitute a literal or re-label old evidence.

| Area / baseline artifact | Required delta or conservation |
|---|---|
| [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md) §§1–5 | Replace co-present all-peer invitation/offers/ready QR model with intended manifest, slot binding, per-pair trust, finalization and asynchronous evidence. Reuse commitment architecture with explicit new profile and wire semantics. |
| CDA-FP-001 §6; [CDA-0001](../CDA-0001-circle-delivery-api.md) §§3.2–4, 5.2, 6.6, 9 and Appendix G | Exact profile/edition, F time mapping, 2–8 technical endpoints, existing provisioning/activation/abort mechanics and negative bootstrap boundary; no wire fallback. |
| [CDA-MLS-001](../profiles/CDA-MLS-001-circle-mls-profile.md) §§2, 8 | Replace all-peer trust and timing references; qualify new initial roster/Welcome/readiness; preserve cryptographic suite, framing and postactivation contracts. |
| [CDA-RL-001](../profiles/CDA-RL-001-resource-limits.md) | maxMembers=4 becomes proposed 8; prove all derived bounds and reserve full admitted envelope. 16384-byte control body, 65536 message bytes, 90-day retention and fixed 86400-second pending cutoff remain unless separately justified. |
| [OpenAPI](../openapi/cda-v1.json) | Capabilities.limits.maxMembers, formationProfiles, CircleProvision.formationProfile and roster.maxItems, CircleStatus.rosterSize and confirmations bounds, description and version compatibility. Preserve 12 operations/15 schemas unless a separately approved need changes inventory. |
| providers/cloudflare/schema.sql | formation_profile CHECK currently old literal; preserve exact 86400-second issued/expires CHECK, member/confirmation uniqueness, immutable descriptor and lifecycle transaction rules. Design-only, no live database migration authorized. |
| providers/cloudflare/src/resource-policy.ts | maxMembers and derived MAX_LIVE_NONCES, roster checks and namespace reservation. Existing nonce ceiling formula 4*(60+12)*6=1728 becomes 3456 for 8; per-member lifetime key envelope 256→512, optional push slots 4→8, aggregate daily admission 480→960 before retained caps. Requalify physical cost and reservation arithmetic rather than asserting capacity. |
| protocol/fixtures/formation-v1.json, capabilities-core.json, capabilities-push.json, circle-mls-profile.json | Preserve original immutable evidence; new profile-bound positive/negative vectors, exact boundary values and native cross-language agreement. Synthetic MLS fields are not actual MLS evidence. |
| protocol/conformance/manifest.json, protocol/PROVIDER-CONFORMANCE.md, protocol/conformance/wire-contract.json and wire/MLS policy modules | Preserve all existing 236 case IDs and 5 retired IDs from pinned manifest; explicitly map changed expectations; add async witnesses without repurposing retired IDs. |
| scripts/validate-formation.mjs, validate-formation-sql.py, validate-resources.mjs, validate-resource-sql.py, validate-openapi.mjs, validate-mls-policy.mjs, validate-wire-policy.mjs, validate-wire-sql.py | Update with exact coherent candidate semantics when authorized; rerun design checks, independent security and actual provider/native/MLS qualification separately. |
| specification/decisions/CDA-D02, D03, D06, D10; OPEN-ISSUES.md; README.md; AGENTS.md; security/THREAT-MODEL.md | Explicit supersession and scope, residual limitations and no new provider identity authority; preserve existing accepted HTTP authentication. |
| specification/publication/edition.json, requirement-families.json, build and validator | Coordinated source inventory, stable anchors, evidence mapping and explicit successor edition only after reviewed integration. No implied freeze. |

Baseline manifest: blob `30347fc727197653da246fd614c70847674ef23d` (236 cases, 30 design suites, 5 retired W001–W005). In particular inspect CDA-F001–F012, F101–F107, W006–W010, M001–M022, Q001–Q012 and G discovery/capability witnesses; preserve unaffected auth, leave, retention, push, continuity and evidence families. No existing case PASS is inferred. Full per-case crosswalk, affected source inventory and exact wire vectors remain F02 deliverables.

## 10. FORM requirement conservation

Each external ID is retained; mapping to candidate sections below does not mean implemented or qualified. FORM-17–28 remain precision requirements to reconcile with existing normative IDs. FORM-13 and recovery portions are gated by CR-02.

| ID | Candidate section and obligation |
|---|---|
| FORM-01 | §1 initiator scope |
| FORM-02 | §2 full intended roster before invitation |
| FORM-03 | §§2,4 distinct slots |
| FORM-04 | §4 invitation scope |
| FORM-05 | §§3,4,6 asynchronous pairing |
| FORM-06 | §4 bound acceptance |
| FORM-07 | §§2,4 roster freeze |
| FORM-08 | §4 authenticated initiator coordination |
| FORM-09 | §5 final bindings and MLS context |
| FORM-10 | §§5–7 local activation gate |
| FORM-11 | §§1,7,8 temporary initiator |
| FORM-12 | §§1,8 fixed human membership |
| FORM-13 | §§2,8 separate device recovery; CR-02 |
| FORM-14 | §§1,8 immutable original policy |
| FORM-15 | §§1,8 history disclosure separate |
| FORM-16 | §1 no global account |
| FORM-17 | §§2,4 labels not identity evidence |
| FORM-18 | §4 invitation possession insufficient |
| FORM-19 | §4 replay/idempotence |
| FORM-20 | §5 common final context |
| FORM-21 | §§5,8 durable one-context lock and threat model |
| FORM-22 | §7 locally validated evidence plus CDA active |
| FORM-23 | §7 sticky abandonment/terminal semantics |
| FORM-24 | §8 qualified restart/persistence |
| FORM-25 | §§3,4,6 no simultaneous presence/online requirement |
| FORM-26 | §4 direct vs attested trust |
| FORM-27 | §§1,2,8 reject unsupported policy |
| FORM-28 | §§5,8 app-level authorization independent of MLS validity |

## 11. CFW qualification crosswalk

All cases are NOT_RUN. Distinguish deterministic semantic model (S), persistence/adversarial witness (P), genuine MLS/crypto (M), native/cross-platform/OOB (N), provider (D). Each combined case requires all applicable evidence, not one mock result.

| Witness | Candidate sections | Required evidence |
|---|---|---|
| CFW01 | §§4–7 | S/M/N/D two participants |
| CFW02 | §§3–7 | P/M/N/D multi-day, no all-peer simultaneous presence |
| CFW03 | §§1,4,9 | S/M/N/D five participants; current CDA limit blocks |
| CFW04 | §§5,7 | S/D missing slot blocks |
| CFW05 | §§2,4 | S/P frozen roster |
| CFW06 | §4 | S/M/N unintended invitation presentation, not proof of natural-person identity |
| CFW07 | §4 | S/P replay and exact retry |
| CFW08 | §§2,4 | S/P declined slot |
| CFW09 | §5 | S/M wrong actual MLS roster |
| CFW10 | §§5,8 | P/M conflicting finalization and restart |
| CFW11 | §8 | S/M/D postactivation Add denial |
| CFW12 | §§5–7 | S/M/D preactivation payload denial |
| CFW13 | §8 | M/P/N/D recovery; CR-02 BLOCKED |
| CFW14 | §§5,7 | N/D initiator absent after activation |
| CFW15 | §§1,8 | S/M unsupported policy/upgrade |
| CFW16 | §§5–7 | P/M/N/D late evidence |
| CFW17 | §§2,5 | S/M manifest tamper |
| CFW18 | §4 | S/M cross-attempt acceptance |
| CFW19 | §2 | S/N duplicate labels |
| CFW20 | §§4,5 | M/P bound key substitution |
| CFW21 | §§3,5 | M/P expired/consumed package |
| CFW22 | §§3,8 | P/N process interruption |
| CFW23 | §§5,8 | P/M durable readiness lock |
| CFW24 | §7 | P/M/D delayed Welcome after abort |
| CFW25 | §§5,7 | S/M/D incomplete proof |
| CFW26 | §§5–7 | P/M/N/D duplicate/reordered proof |
| CFW27 | §§5,8 | M unauthorized external join |
| CFW28 | §8 | M/D valid crypto but forbidden Add |
| CFW29 | §8 | P/M/N stale backup |
| CFW30 | §§5,7 | P/M/D provider equivocation/nonactivation |
| CFW31 | §7 | M/N/D independent local activation times |
| CFW32 | §§4–7 | M/N/D Apple–Android end-to-end |

## 12. Admission gates and return

| Gate | State | Next evidence |
|---|---|---|
| B-A1 | DOCUMENTED | Owner-directed O1–O3, normative semantic candidate and traceability |
| B-A2 | OPEN | Exact logical identity projection and definition of immutable context/labels and time fields |
| B-A3 | OPEN | Admitted OOB carrier, freshness/renewal, cryptographic readiness and antirollback proof |
| B-A4 | OPEN | Exact client persistence/terminal race specification and adverse traces |
| B-B1 | OPEN | Coordinated effective source amendment: CDA-FP/MLS/RL/core, decisions and exact profile token/edition |
| F02 | OPEN | Exact JCS/JSON/binary wire objects, OpenAPI/fixtures, resource-bound witnesses, full catalogue mapping |
| F03 | NOT_RUN | Design/independent security and specification qualification; explicit freeze decision |
| S00/S01 | NOT_RUN | SDK bootstrap and native implementation against admitted specification |

The semantic candidate is reviewable now; it is not a closed normative edition. No live provider, cryptographic engine, persistence, platform or cross-platform test was executed for this document. Current draft.18 semantics and files remain intact. No claim of interoperability or security qualification.

## 13. F01B-B continuation (review only)

The [coordinated formation profile amendment](CIR-F01B-B-coordinated-amendment.md) specifies the candidate stable-MemberID projection, timing, commitment graph, preferred protected artifact/readiness construction, terminal contract and coordinated replacement scope. The [OpenAPI projection](CIR-F01B-B-cda-openapi-projection.json) checks twelve proposed replacement paths against the pinned draft.18 schema and preserves its operation, schema and required-field inventories. These are staged review artifacts, not effective source amendments. B-A2 and B-A4 now have concrete candidate text; B-A3 has a preferred design but security/engine/native evidence remains open. B-B1 remains open until coordinated source/schema/fixture integration and review in F02. The provisional successor edition is not allocated or published. All qualification gates remain NOT_RUN where no actual evidence exists.
