# CIR-F01B-B — Coordinated formation profile amendment

**Status:** Review-only replacement contracts and CDA projection; not an effective edition amendment or security qualification.
**Date:** 2026-12-02
**Authority:** CIR-FORM-R1 product decision; F01A owner-directed O1–O3; [F01B-A](CIR-F01B-formation-profile-candidate.md).
**Pinned CDA baseline:** 0.1.0-draft.18, `48fbd1985b72363482c49d00e0ec1860c587e50c`.
**Preceding review commit:** `65900a4e3c97f302dccd7005cc2f30ff1e1b5065`.
**Candidate profile:** `cda-formation-async-v1`; provisional successor edition `0.1.0-draft.19` for the review projection only, not assigned or advertised. Reconcile any concurrent edition changes before admission.
**Scope:** Normative semantic replacement text, concrete identity and commitment projection, preferred crypto construction for review, state/abort contract and verified schema delta proposal. Existing draft.18 remains unchanged. No runtime, provider deployment, package bootstrap or merge.

## 1. Identity projection (decision candidate B-A2)

For the initial single-device-per-human profile, use one stable Circle-local MembershipID, encoded by the existing CDA MemberID. The human and technical membership are semantically distinct, but the identifier value is identical. Preserve the MLS BasicCredential identity as exactly the decoded 16 MemberID octets, not its textual encoding. MembershipID is not a device ID, key ID, natural-person identifier or global account.

The intended ParticipantSlotID MUST be a separate fresh 128-bit random value, reserved before pairing; it is local to the attempt and never sent to CDA. CircleID, FormationID, SlotID, MemberID, InvitationID and keyID use canonical unpadded base64url of 16 CSPRNG octets, with role-specific typed validation and appropriate scope/uniqueness. CircleID and FormationID MUST differ. A keyID is an authorization-key record identifier, not a MembershipID or DeviceInstanceID. The initial authorized device is identified by the immutable bound credential bundle, not another persistent wire UUID. A future recovery profile may introduce device-instance identifiers or a different projection only after CR-02 review; it MUST preserve stable membership and MUST NOT silently reinterpret an existing Circle.

Every slot MUST have exactly one qualified binding at G01; distinct slots MUST NOT share MemberIDs, authorization public keys, MLS signing keys or independently generated formation keys. Duplicate labels are legal. This prevents technical duplicate bindings, not a dishonest initiator pretending two slots represent different humans. Identity recognition remains the out-of-band human trust root.

Initial authorizationKey is the unchanged CDA object (keyID, algorithm=ed25519, publicKey). MLS signature and encryption keys remain distinct from CDA authorization material. The temporary formation signer and OOB encryption credentials proposed below are independent of both. Proof of possession of the formation signer and OOB key belongs to pairing; actual MLS credential/KeyPackage/Welcome validation belongs to G02; CDA authorization-key possession is proven by the existing signed provisioning/activation operations. Do not overload the dedicated CDA signing key with an unrelated application signing protocol or infer its possession solely from the QR. Initial binding pins all keys; activation fails if any required proof is missing.

## 2. Intended agreement and finalization timing

### 2.1 Immutable manifest

Candidate logical canonical object M contains exactly the following semantic fields, with field spelling and complete schema to be frozen in F02:

| Field | Rule |
|---|---|
| formationProfile | Exact successor profile token, no downgrade |
| circleID, formationID | Fresh non-reusable scope |
| providerOrigin | Exact canonical ASCII HTTPS origin, explicit participant approval |
| membershipPolicy | Fixed V1 token only; unsupported values reject |
| creatorMemberID, initiatorSlotID | Initiator identity and own intended position |
| humanIssuedAt, humanExpiresAt | H and H+604800; frozen before first external invitation |
| mlsVersion, cipherSuite | 1, 1 under admitted CDA-MLS-001 |
| slots | 2–8 distinct SlotIDs, sorted strictly by ASCII SlotID; each with its agreed display label |

Human labels are committed presentation values, not identity credentials. Proposed F02 bounds: valid Unicode scalar strings of 1–128 UTF-8 bytes per label, no control characters, no silent normalization or locale-sensitive ordering; assess spoofing/bidi rendering at the UI boundary. A local alias is not a mutation of M. No independent mutable participant count. Initiator's slot MUST occur exactly once.

At freeze H persist M and its commitment before export; invitations bind that commitment, their own slot, issuer, generation, expiry and pairing bootstrap. An unbound slot can receive a new invitation generation after durable supersession; an accepted bound slot cannot be reassigned. Pairing has its own 1800-second monotonic session bound and must complete before all applicable absolute expiries. A late imported historical acceptance is not evidence that the binding occurred before expiry. Require actual admission before H+604800. Expiry is strict, including equality. A previously admitted binding does not become unbound merely because its used invitation later expires.

### 2.2 Single finalization start

After all slots are accepted and bound, the initiator durably fixes one finalization record FStart including intended manifest commitment, complete binding commitment set, F and E=F+86400. F MUST be strictly before H+604800. No second FStart with a different context, no sliding deadline on retry and no replacement of the roster. Recipients verify the original H interval, pinned agreement and FStart signature, require a locally trusted clock and reject future timestamps beyond the existing qualified skew policy; skew never extends expiry. An honest initiator emits FStart before the H cutoff. A remote signed timestamp is an assertion, not independent proof of when a malicious initiator actually emitted the record. A late recipient may accept the already committed FStart while E is still valid, subject to all binding and local state checks.

All new group formation/readiness emission and pending CDA provisioning/confirmation must occur before E. A response observing a previously valid active/terminal outcome can arrive after E; it does not renew or create a pending activation. Absolute times use checked integral UTC seconds in the CDA domain, with all downstream grace/deadline calculations also representable. Under clock uncertainty fail closed; a reboot never restarts a window.

Reuse the provider descriptor's existing issuedAt/expiresAt fields as F/E. The 7-day H window is client-only, not a server reservation. The provider cannot attest H or human consent. Its existing immutable 86400-second pending cutoff remains intact. Maximum honest elapsed formation time is strictly less than 8 days from H to new activation; observation may occur later.

## 3. Binding and protected artifact exchange (preferred construction, not admitted)

### 3.1 Minimal cryptographic roles

| Credential | Purpose | Lifecycle |
|---|---|---|
| CDA Ed25519 | Existing RFC 9421 HTTP authorization | Current membership key lifecycle |
| MLS Ed25519 and MLS encryption material | Existing RFC 9420 credential and group state | Admitted MLS engine |
| Formation Ed25519 | Independently verifiable participant attestations/acceptance/readiness | Fresh per attempt, no cross-Circle reuse |
| Formation HPKE recipient key | Protected asynchronous OOB artifact import | Fresh per attempt; no cross-Circle reuse |

The last two are candidate temporary roles, not persistent application identities. Prefer reusing an existing admitted pairing facility if it supplies the same independent signature, recipient protection, key isolation and lifetime semantics; otherwise qualify fresh temporary signing and recipient keys. Do not claim that such a facility already exists. The cost of the temporary roles is justified only if needed for transferable readiness and independently protected asynchronous exchange; compare with the MLS control-message alternative before final admission.

Use direct mutual QR-based authentication with human recognition as the root, binding complete key fingerprints, scope, slot and fresh challenge-response to the actual paired devices. Proof of possession of the formation signing and recipient keys MUST be obtained during the qualified session; scanning a forwarded descriptor alone is not trust. The exact pairing transcript and challenge format require F02/native review, no new custom key agreement.

Each invited member's signed acceptance binds M commitment, slot, invitation identity/generation, MemberID, initial authorizationKey, MLS signing-key binding, formation signing/recipient public keys and qualified session. The initiator attests the exact accepted binding; the member's original evidence is retained, not replaced by a creator statement. The initiator supplies an analogous bound own-slot record without an invited-member invitation. In the complete final binding manifest all clients verify each acceptance and initiator attestation against M, the exact scope, pinned creator key and their own record. Remote peers rely on the initiator's attestation for personal identity association; they do not have direct trust with every other person.

A protected OOB import carrier is proposed using RFC 9180 single-shot HPKE Base mode with X25519/HKDF-SHA-256/AES-128-GCM (KEM 0x0020, KDF 0x0001, AEAD 0x0001), plus a separately signed immutable inner artifact under the pinned formation signing key. HPKE Base mode alone does NOT authenticate the sender. Sender identity is verified by the inner signature; recipient/scope/purpose are bound by the reviewed HPKE info/AAD and inner artifact. A recipient key is authenticated by the paired evidence or the qualified initiator-attested binding, never by an untrusted file. Each message uses an independent one-shot context; retries may relay the exact protected bytes. A relay may rewrap a verified signed artifact for another authorized recipient without replacing the original signer, only where the inner artifact's intended audience permits it. Do not assume replay protection from HPKE. Retain attempt-scoped bounded deduplication and state checks; reject substitutions, invalid signature, recipient mismatch, excessive length, invalid encodings, expiry and stale generation. HPKE recipient compromise can expose past artifacts encrypted to that key; do not claim MLS forward secrecy for this preactivation carrier. Erase temporary private keys when no longer needed, subject to bounded authorized readiness/reconciliation evidence and the qualified persistence contract.

The carrier MAY be native share/import of encrypted artifacts. Message classes are invitation/acceptance, qualified binding, finalization start, fresh KeyPackage offer, final manifest/Welcome, readiness and abort/conflict. The actual envelope byte grammar, signature preimage, info/AAD domain labels, limits and negative vectors remain F02 gates. No CDA mailbox, ordinary Append/Fetch/Push before activation, or plaintext fallback. Users should not inspect or manually synchronize keys. If native UX or cryptographic review fails, return a separately scoped transport proposal; do not silently add an endpoint.

### 3.2 KeyPackage selection and final context

Generate fresh KeyPackages close to the finalization window rather than requiring Monday's package to survive until Wednesday. Each noncreator's offer is authenticated to FStart and the immutable membership/MLS signing key, binds the digest of the exact RFC 9420 KeyPackage bytes and has a strictly monotone offer revision within the attempt. The creator need not provide an Add KeyPackage for itself. No expired or previously consumed package or uncertain private state. Any reissue before selection/lock must preserve credential identity, invalidate the old offer for new selection and retain qualified non-reuse state. The creator must select only a current valid package; recipients must verify the selected package and reject a superseded own offer. If the context has been locked or an initial group artifact exported, do not change the selected offers and rerun finalization under the same FormationID; safe failure/restart with fresh IDs and keys instead. Exact package lifetime remains within the admitted MLS profile and E; actual MLS engine validates at use. No custom group key establishment.

Conserve creator epoch 0, one initial Add Commit of all other members by value with populated UpdatePath, exact common Welcome and embedded ratchet_tree, verified epoch 1, exact leaves, BasicCredential/raw MemberID and signing-key binding. Each endpoint verifies actual MLS state, not only signed JSON or hash equality. No application or ordinary log generation is consumed by readiness in the preferred exporter variant.

## 4. Commitment graph — concrete CDA projection

Reuse existing CDA-FP-001 H(label, object) construction: SHA-256 over ASCII domain label, NUL separator, RFC 8785 JCS bytes, then canonical unpadded base64url digest. Local records are bounded strict UTF-8 JSON, decoded duplicate-free, scalar-valid, without normalization; canonicalize object names using RFC 8785 and explicitly sort semantic arrays. Binary MLS artifacts remain exact TLS bytes. The labels below are explicit private candidate domains, not registry claims or finalized wire standards.

| Symbol | Candidate binding |
|---|---|
| I | H("CIR/async/1/intended-manifest", M) |
| B | H("CIR/async/1/bound-roster", object containing I and ordered signed acceptance/attestation binding records) |
| F0 | H("CIR/async/1/finalization-start", authenticated FStart body binding I, B, F, E) |
| D | Exact existing CDA routing descriptor: formationProfile, circleID, formationID, providerOrigin, creatorMemberID, issuedAt=F, expiresAt=E, roster |
| R0 | H("CDA/1/routing-roster", D), unchanged outer descriptor hash contract |
| T | Local final transcript described below |
| C | H("CIR/async/1/formation-context", T) — new inner domain |
| R | H("CDA/1/roster-commitment", {"descriptor":D,"formationContextCommitment":C}) — unchanged outer computation |

D.roster is strictly sorted by ASCII MemberID and contains exactly one {memberID, authorizationKey} for each qualified slot, creator once. No label, SlotID, device ID, formation credential or human-formation timestamp is serialized into D. The fixed profile token in D and new local domain distinguish the successor from the co-present candidate. There is one authoritative intended agreement, one verified final binding roster and one deterministic provider projection, not three independently editable rosters.

T is a canonical logical object containing I, B, F0, R0, selected per-member offer digests in canonical MemberID order (creator absent or explicit null to be fixed in F02), actual MLS group ID, exact epoch string "1", group-context digest, common Welcome digest, and the locally computed epochAuthenticator. Each client derives T independently from verified state. Raw authenticator, selected packages, Welcome, human records and MLS secrets never go to CDA, logs or diagnostics. The digest C is opaque to CDA and does not prove actual MLS validity to it. Do not accept a creator-supplied C in lieu of deriving it locally. R is computed before readiness, never over readiness records; readiness binds R so there is no circular hash dependency. Final context and its exact bytes/ordering/domain labels require F02 canonical vector review. Do not conflate commitment equality with authorization.

The exact existing PUT body remains D flattened plus formationContextCommitment=C and rosterCommitment=R, ten fields. Activation and formation-abort request bodies remain exactly {formationID, rosterCommitment}. Provider recomputes R from canonical descriptor and opaque C, independently verifies creator authorization, then pins the immutable bytes and exact scope. No change to HTTP signature profile, nonce semantics, key uniqueness or payload opacity.

## 5. Readiness: separate group context and individual attestation

Preferred review construction: derive a purpose-specific 32-byte value with the admitted RFC 9420 §8.5 MLS-Exporter using a unique proposed label "CIR/async/1/readiness" and canonical context binding profile, CircleID, FormationID, R and signer MemberID. Sign an immutable ready body that binds I, R, the actual initial context digest, MemberID, SlotID, authenticated formation credential and that purpose-limited derived value. The exact signed preimage and encoding belong to F02. Each client independently derives its expected value from its own verified epoch-1 state for the claimed signer and verifies the signature against the pinned formation key. No raw MLS exporter secret or epochAuthenticator is exported. A purpose-limited derived witness is not reused as a cryptographic key. Protect the ready artifact OOB, retain minimal verified evidence, no diagnostic leakage. Review the exporter label against RFC 9420 §17.8 and registry/standardization needs before publication.

This gives a context/epoch binding plus independent member authentication under the honest-client and noncollusion assumptions. Any member of the same MLS group can derive another member's expected exporter value; the value alone is not per-member proof, and a malicious member may transfer it to a colluding signer. A public context hash alone also fails the intended requirement. Do not claim nontransferable possession, remote attestation, unconditional Byzantine agreement or identity authentication beyond the trust model. The preferred construction is not admitted until independent crypto review and actual engine/native evidence. Compare MLS-authenticated control messages as an alternative, including sender authentication, preactivation ratchet effects, exact retries, reordering and independence of ordinary CDA log; do not use that log before activation.

Every participant MUST durably lock a single final context (I, B, F0, R, actual verified initial state) before exporting readiness. A second different context for the same attempt is refused; exact retry of the same statement is allowed. Persist own statement and complete verified unique signer set before issuing CDA confirmation. The initiator must possess the same complete evidence before provisioning. Complete evidence can be relayed without re-signing or requiring permanent creator availability; asynchronous distribution does not guarantee delivery. A known conflict blocks; a same-context duplicate does not inflate the set.

For conflicting contexts with the same intended roster and common honest bound signer, durable nonrollback single-context signing prevents both complete sets under the specified verification assumptions. If a malicious initiator substitutes different identities for intended slots, it may fabricate different apparent rosters or disjoint signer sets; no global identity service guarantees intersection or detection. A conforming non-equivocating CDA instance pins one immutable D/C/R for the CircleID, providing an additional admission boundary, not universal fork prevention. Stale backups, compromised signers, malicious provider and partitions remain explicit limits.

## 6. State, abort and persistence replacement contract

Separate local client phase from provider authoritative lifecycle. Persist monotone local intent and observed terminal facts; no local cancellation is asserted to be a global terminal transition. Store device-bound live MLS/one-use material separately from ordinary local domain history and recoverable metadata.

| Event | Required local effect | Provider effect / allowed response |
|---|---|---|
| First invitation export | Persist H/I/roster freeze; Forming | None |
| Successful individual binding | Persist acceptance/binding and invitation consumption | None |
| All slots bound and FStart committed | Activating; lock one FStart and E | None |
| Group validated; readiness externalized | Persist final context, own exact statement, irreversible consumption before I/O | None |
| Complete verified readiness | Persist G01–G03 evidence; creator may provision, members may confirm when provisioned | Existing signed pending operations only |
| Last valid distinct confirmation before E | Await matching active evidence locally | Atomic activation of all keys and Circle |
| Matching active response observed | Enable regular operations only with local complete evidence and no abandonment/closure/conflict | Existing active authorization |
| Local abandonment before provider contact or readiness export | Sticky stop and non-reuse record; safe discard | No global abort claim; notify peers if possible |
| Abandonment after escaped readiness or possible provision | Sticky no-send/no-local-activation; retain protected credentials where needed to reconcile | Existing formation-abort, scoped retry; pending abort vs activation serialize |
| Deadline reached, pending | No new admission or fresh readiness/confirmation | Pending expires terminally; scoped receipt rules |
| Activation won before abort | Never silently reactivate abandoned local state; reconcile outcome; explicit user Leave if requested | Existing active or closure contract; abort is not Leave |
| Verified closed/aborted/expired | Sticky terminal, delayed messages cannot revive it | Existing terminal receipts/retained history as applicable |

An unknown or lost response is not proof of abort, provisioning failure or nonacceptance. A peer can abandon before knowing the creator provisioned; escaped evidence cannot be recalled. If own activation confirmation was externally visible, it may win the serialized provider race even after local stop. Preserve original protected credential until qualified terminal reconciliation/receipt window where needed; after active wins, ordinary Leave/Closure applies, with existing authorization and user intent. Do not automatically perform Leave, add a new Member or form a successor. If safe reconciliation is impossible, communicate local abandonment and unknown remote outcome.

A locally late active observation after E is admissible only as observation of already committed activation under the existing exact scope and authenticated active/retry contract, with durable local readiness and no local stop or known terminal conflict. It MUST NOT cause a pending formation to become newly active after E. Preserve exact active retry and historical receipt rules of CDA-FP-001 §6, including expiry/abort transaction ordering and bounded receipt grace. A prior active snapshot cannot reopen a closed Circle.

Crash/restart witnesses must cover cuts immediately before/after freeze export, binding commit, FStart export, package selection/burn, initial group staging, readiness lock/export, provision request, activation confirmation, abort request, receipt integration and terminal persistence. A storage mechanism must prove one-context durability and no unsafe restore; historical backups cannot self-authorize. If state is missing, corrupted or uncertain, block and restart if appropriate. Retain minimal non-reuse/terminal metadata under the approved retention policy; do not invent indefinite storage of all private formation transcripts. Device recovery of an active Circle remains CR-02; no lost-key reattachment is enabled.

## 7. Coordinated replacement instructions (staged, not applied)

The following replaces or amends specific source sections only as one coherent successor edition. Inconsistencies MUST be resolved before effective source admission, not by implicit precedence. The [machine-readable projection](CIR-F01B-B-cda-openapi-projection.json) contains 12 test/replace paths checked against the exact draft.18 OpenAPI blob. This review artifact does not modify the effective OpenAPI file.

| Baseline source | Replacement scope | Conserve |
|---|---|---|
| CDA-FP-001 §§1–5 | §§1–6 above: single-device MembershipID projection, intended manifest, per-slot pairing, separate clocks, FStart, exact technical projection, protected OOB and readiness | Existing ID encoding, origin pinning, cryptographic separation and outer descriptor commitment |
| CDA-FP-001 §6 | Same shape and transactions; profile token, F/E interpretation, 2–8 endpoint bound, local complete readiness, clarified late/abort reconciliation | Creator provisioning, independent Member confirmations, immutable scope, current-key proof, expiry/abort serialization, terminal receipt and non-reuse |
| CDA-MLS-001 §2 and engine admission | Replace all-peer QR trust and single ceremony timing with attested binding/selection and independently verified initial state; add separate readiness/carrier qualification | Suite 0x0001, MLS TLS framing, epoch 0→1, one initial Add Commit, common Welcome, fixed postactivation roster and strict ordered log |
| CDA-RL-001 §1 and derived accounting | maxMembers=8; 512 lifetime key slots, 8 optional Push slots, 3456 live nonces under existing formula, aggregate 960 daily new appends before retained caps | Per-Member limits, 16384-byte control body, 65536 message limit, 10000 rows/16 MiB retention, 86400-second pending deadline and 7776000-second retention |
| CDA-0001 §§3–4, 5.2, 6.6, 9, Appendix G | One exact successor profile in the candidate edition; new descriptor meaning and cardinality; no downgrade; keep current provider boundary | All 12 operations, 15 schemas, no Welcome resource, no new provider state |
| CDA-D02/D03/D06/D10, OI register, threat model, README, AGENTS, publication | Record explicit supersession/unchanged decisions, crypto limits and unresolved qualification; generate consistent publication only after admission | No change to resolved OI-01, AC-01–05, closure/retention/push/continuity/evidence guarantees |
| OpenAPI, wire fixtures, provider design SQL/resource policy, validators, conformance manifest/catalogue | Apply exact coordinated schema delta and all affected fixtures/checks in F02; update edition consistently; preserve old evidence and retired IDs | No live migration, deployment or new operation; no actual conformance promotion |

The existing OpenAPI has 10 path objects, 12 operations and 15 schemas. The projection preserves these inventories and all required provision, confirmation and status field sets. Proposed singleton formationProfiles is exactly the successor for this edition, not a future multi-profile negotiation rule. The measured synthetic ASCII JSON shape bound for an eight-member provisioning body at the 512-byte origin and maximum timestamp widths is 2271 bytes, below 16384. This is a length check using placeholders, not actual valid-key JSON, JCS, signature, JSON Schema, provider or MLS qualification. Reserve full provider capacity and prove all derived bounds in F02, not just body length. Changes must be consistent across source, OpenAPI, fixtures, SQL design policy, validators and edition inventory under AGENTS.md.

## 8. Qualification and traceability continuation

Conserve the F01B-A FORM-01–28 and CFW01–32 crosswalk. All actual product cases remain NOT_RUN; the baseline conformance manifest contains 236 cases and 5 retired IDs. Preserve the historic evidence and case identifiers; change the expectations explicitly for the successor edition, rather than relabeling historical results.

| Case(s) | Successor review focus |
|---|---|
| FORM-02/03/06/07/17–19; CFW04–08,17–20 | Immutable I, slot-bound invitation, acceptance, supersession, duplicate tech identity vs duplicate label |
| FORM-05/25/26; CFW01–03,32; CDA-F101/F102/F107 | 2, 3, 5, 8 humans; direct initiator pairing, attested peer trust, asynchronous OOB and native interop |
| FORM-09/20/21/22; CFW09/10/23/25/26/30/31; CDA-F103–F105, M001–M003, M013 | Actual engine context, package selection, independent signer proof, exporter limits, conflict/restart, local activation |
| FORM-10/11/23/24; CFW12/14/16/22/24/29; CDA-F001–F012/F106, W006–W010 | No payload before readiness and active status; immutable provider projection; abort/activation race and no revival; no mailbox |
| FORM-12–15/27/28; CFW11/13/15/27/28; CDA-M006/M012/M020 | Fixed roster, unsupported policy, closure, CR-02 recovery blocked until separately qualified |
| CDA-Q001/Q009/Q010/Q012, CDA-G capability and AC-05 wire cases | Bounds at 2/8, reject 1/9, count cross-check, exact profile/edition, derived reservation and nonce limits |

F02 MUST produce complete local object schemas and canonical signing/commitment preimages, independent test vectors across Swift/Kotlin/TypeScript, exact readiness/HPKE/pairing qualification gates, candidate edition source consistency, and per-case catalogue reconciliation. Use Swift-JSON 1.10.0 as strict Swift parser candidate, not claimed JCS conformance. All RFC 8785, decoded duplicate key, Unicode ordering, exact numeric and binary edge tests remain open. No old profile fallback. Reference provider remains fail-closed; design and actual qualification evidence distinct.

## 9. Return decision and residual gates

| Gate | State |
|---|---|
| Identity projection | Candidate specified; stable MemberID reused, CR-02 independent |
| Commitment and provider projection | Candidate graph specified; no new provider fields or operations |
| Timing and terminal contract | Candidate specified; independent race/rollback qualification open |
| OOB/readiness construction | Preferred HPKE + signed artifact / MLS-exporter design identified; independent review and real engine/native qualification open |
| OpenAPI projection | Structural checks executed; 12 baseline paths matched; effective schema not changed |
| B-B1 coordinated effective amendment | OPEN until F02 consistent source/schema/fixture update and review |
| F02 wire and conformance | Entry scope ready; full checks NOT_RUN |
| F03 freeze, S00 and S01 | GATED |

The proposed choices of identifier projection, temporary formation credentials, commitment labels, exporter variant, HPKE suite and tentative edition token are engineering recommendations, not prior explicit owner decisions. This document does not establish cryptographic soundness, actual app UX, provider capacity or conformance. No runtime or effective protocol source was changed. Do not seal this work as a published edition.

References: RFC 9420 §§5, 8.5, 8.7, 17.8 (https://www.rfc-editor.org/rfc/rfc9420.html); RFC 9180 §§5–6, 7, 9.7 (https://www.rfc-editor.org/rfc/rfc9180.html); existing CDA-FP-001, CDA-MLS-001, CDA-AP-001, CDA-KL-001, CDA-RL-001, CDA-CL-001, AC-01–05, CIR-FORM-R1 and F01B-A.
