# CIR-F03A — Comprehensive integrated specification review

**Status:** Review return complete for the inspected source scope; 12 open findings, specification freeze GATED.  
**Date:** 2026-12-03  
**Reviewed commit:** `0e2595ba4d570fb0d815315507e01190003ecd1c`  
**Reviewed tree:** `049beebff47f84618d7411032ae0ae4253cf8db1`  
**Candidate:** 0.1.0-draft.19 / cda-formation-async-v1; [materialized edition](../cir-f02c/edition/README.md).  
**Authority:** CIR-FORM-R1 owner-directed architecture, CIR-F00/F01/F02 and pinned root CDA draft.18.  
**Independence:** This is a critical, source-based second reading and executed review witness by the same assistant. It is not the independent human/third-party crypto/security review required by F03, a formal security proof or an actual product/CI qualification. No freeze or merge is claimed.

## 1. Executive decision

Conserve the architecture: accountless local-first fixed human membership, one initial MemberID per human, temporary initiator, direct pairing plus attested peer trust, protected asynchronous local formation, verified MLS group and complete readiness, opaque CDA with exact existing signed conditional Append, Pull-first 90-day retention, terminal closure, optional Push, no provider bootstrap/identity registry. No architecture-scale redesign or additional REST operation is indicated by the review. The proposed HPKE/Exporter construction and exact state/byte contracts require closure below.

**GO:** bounded F03B corrections and evidence work against this exact candidate.  
**NO GO:** specification freeze, effective root edition replacement, SDK runtime bootstrap, deployment or any conformance/security claim. Preserve root draft.18, both draft PRs and CR-02 boundary.

H = contract/security/interoperability decision required before specification freeze; M = conformance/product-scope/testable precision gate before relevant admission. These are review blockers, not assertions of exploited vulnerabilities. All 12 findings remain OPEN. Eight H, four M.

## 2. Verified positive conservation and executed evidence

| Check | Result | Scope |
|---|---|---|
| Integration receipt vs actual tree | 94/94 blob IDs match | custody |
| Publication inventory | 21/21 files present | file presence |
| Markdown inline relative file target sweep | 45 documents, 105/105 targets resolve | not anchors, HTML or rendered publication |
| OpenAPI vs wire operation/status sets | 12 operations, 15 schemas, 0 operation/status set mismatches | structural only |
| Capability fixtures | 2/2 match version, profile, every limit const and negative Welcome | structural only |
| Provision fixture | 10 fields; 747 ASCII bytes | prior checkpoint; not signature qualification |
| Catalogue and traceability | 236 unique CDA cases, status IDs exactly match, all NOT_RUN; five retired IDs, 28 FORM and 32 CFW | inventory |
| Local schema libraries | 31 F02A + 14 F02B definitions; all 21 distinct F02B reference targets resolve; ten transfer variants | reference presence, not full schema execution |
| Synthetic maximum initial-group ASCII shape | 168415 / 262144 bytes | length-only placeholder shape; not valid keys or actual MLS |
| Synthetic maximum outer envelope ASCII shape | 349743 / 360448 bytes | length-only |
| Nonce resource derivation | six 60-second buckets; 8×72×6=3456 | AP-001 §8 explicitly caps expires-now at 300, so +60 created tolerance does not enlarge bound |
| Historical executable suite paths within candidate | 0/30 present | expected separate integration blocker, F03A-11 |

A new [review witness](review-witness.py) was executed locally with Python 3.13.5 and cryptography 46.0.4. [Exact result](review-witness-result.json) and script Git blob identities match locally executed files. The witness reproduces X25519 primitive input alias equality, overlapping literal abandonment predicates, nonce bound and transfer-count arithmetic. Fixed public test seeds only. No actual provider/client state machine, MLS, HPKE alias exploit, native device or CI execution. Structural checks were executed directly on fetched exact GitHub contents; no general JSON Schema validation claim.

## 3. Findings and closure criteria

The [machine-readable findings ledger](findings.json) carries exact source scope, severity, state and closure criteria. Every finding must receive an explicit disposition; no silent defaults or removal of historic IDs.

### CIR-F03A-01 — Exact MLS binary commitments (H)

**Source:** CDA-FP-001 §§4.1–4.2, 5.2; CDA-MLS-001 §2; historical draft.18 CDA-FP-001 §§3–4.

**Finding:** The integrated profile names groupContextDigest, welcomeDigest, KeyPackage bytes and actual mlsGroupID, but no longer explicitly fixes every serialization boundary. The original FP fixed SHA-256 of exact TLS-serialized verified GroupContext at epoch 1, exact common MLSMessage Welcome bytes, and exact MLSMessage containing the KeyPackage. A bare TLS KeyPackage and a wrapping MLSMessage are not the same bytes. This is a conservation regression, not evidence that an implementation accepted a malformed artifact.

**Closure criteria:** Restore exact definitions and lengths/encoding for KeyPackage and Welcome as complete RFC 9420 TLS MLSMessage of the expected type, GroupContext as the verified TLS structure, group_id as raw 16-byte CircleID encoded once in transcript, epoch exactly 1 and authenticator as verified 32-byte value. Reject wrong type, bare/wrapped substitution, trailing bytes, mismatched digest and tree/credential. Reconcile local schemas and fixture recipes; real engine vectors are a separate required gate.

### CIR-F03A-02 — Canonical X25519 public-key identity (H)

**Source:** CDA-FP-001 §§1, 2.1, 3.3–3.5, 5.1; F02A digest and F02B credentialBundle/envelope definitions; RFC 7748 §§5, 7; RFC 9180 §7.1.4.

**Finding:** Canonical base64url of 32 bytes is not canonical X25519 field-element admission. RFC 7748 masks a bit and accepts nonminimal field representations; raw-string distinctness is insufficient for the intended no-duplicate recipient-key rule and unique routing hint. A local cryptography witness reproduced two different public strings giving the same X25519 DH output. This does not establish a successful HPKE alias attack (HPKE also binds its KEM context), a malicious client implementation, or nontransferable possession.

**Closure criteria:** Specify Circle application-level canonical admitted X25519 public bytes (32 octets, high bit zero, little-endian u < 2^255−19), verify raw encoding before pin/commit/hint, reject invalid/low-order/all-zero shared secret according to admitted HPKE validation; retain RFC primitive behavior rather than patching it. Review equivalent-key/role independence limitations separately. Define strict Ed25519 canonical point/signature verification and cross-role uniqueness policy for formation keys. Test alternate bit/nonminimal encodings, invalid/low-order inputs, role substitution, exact QR/HPKE context and independent native libraries.

### CIR-F03A-03 — Formation time and exact first admission (H)

**Source:** CDA-FP-001 §§3.2, 4.2, 5.3, 6; CDA-AP-001 §§8,15–16; CDA-0001 Appendix G.

**Finding:** FStart refers to an existing qualified skew policy, fresh OOB transfers have no future-issued tolerance, and first CDA provision requires a fresh valid descriptor without an explicit F-vs-provider-now predicate. AP-001 HTTP-signature created/expires predicates authenticate request freshness, not the descriptor's F. The old invitation had its own ≤60-second future tolerance. The successor must not silently conflate these clocks.

**Closure criteria:** Choose one explicit time matrix for Q/session, invitation, acceptance/binding, FStart, each outer transfer, offer/readiness, first CDA provision, retry and historical receipt. Define F/E equality, inner-versus-outer signed times, permitted skew (recommend strict OOB; explicitly decide provider F <= now or now+60), exact pre-transaction resampling, expiry equality, checked E+300 and outstanding nonce grace. Include boundary tests at H, H+604800, F, E, skew and maximum representable time, plus active retry after E. No sliding window.

### CIR-F03A-04 — Abandonment, uncertain activation and credential custody (H)

**Source:** CDA-FP-001 §5.5 lines 229–237, §6.3; CDA-AP-001 §16; CDA-RT-001 §5.

**Finding:** The local lifecycle discard row uses 'before provider contact or readiness export', while the following retain row uses 'after escaped readiness or possible provision'. Literal disjunction permits both when readiness escaped but local provider contact has not happened. §6.3 expresses the conservative intent. Further, E+300 governs terminal pending proof, not already activated Circle membership. A lost final response can leave the Circle active indefinitely; local expiry cannot erase proof of uncertain active membership or establish remote abort.

**Closure criteria:** Use mutually exclusive durable predicates: safe discard only if neither readiness nor provisioning/confirmation could have escaped; otherwise persist sticky local stop, exact scope and protected reconciliation material. Define unknown/pending/active/closed outcomes and confirmation exposure separately, including late active observation after E and user-directed Leave only. No destruction merely because E+300 passed if active is still possible; define bounded user-visible abandonment/custody policy without implying global closure. Witness all race orders, crash cuts, lost replies and late observations; no new endpoint.

### CIR-F03A-05 — Activation rendezvous without a new REST operation (H)

**Source:** CDA-FP-001 §§5.5,6.1–6.2; CDA-AP-001 §§15–16; CDA-0001 §4.

**Finding:** Only the creator obtains first provision success. Other members are told they may confirm 'when provisioned', but there is no dedicated pending status read, provisioning notice or specified retry transition. An early correctly scoped confirmation can encounter unknown state and generic 401; that response intentionally does not prove nonexistence. This is an interop/progress gap, not an authorization bypass.

**Closure criteria:** Select a bounded, privacy-preserving rendezvous contract using existing operations: prefer explicit permission to attempt own exact activation after durable G03, bounded retries with fresh HTTP proofs and backoff only for defined uncertain outcomes before E; or an authenticated advisory OOB hint, not a new CDA operation. Specify terminal, incompatible, invalid-proof and provider-unavailable distinctions without revealing unknown Circle status or fallback credentials. A hint never proves authorization/active. Test creator delay, lost provision response, retry/duplicate confirmations, E and creator loss.

### CIR-F03A-06 — Advisory abort authority and phase scope (H)

**Source:** CDA-FP-001 §§3.5,5.2–5.5; F02B abort and transferBody schema.

**Finding:** An abort has nullable F0/R, the attempt-level I and signer/recipient, but no slot/session discriminator. Before finalization the text permits a direct counterpart or bound member and pair/human deadlines. It does not fully decide how a previously authenticated but superseded/unbound pairing, asymmetric knowledge of F0/R, or a late abort from an earlier phase is admitted. No exploit is established; receivers could implement incompatible authority rules.

**Closure criteria:** Specify phase × signer authority × currently pinned session/binding × local context × cutoff × effect matrix. Distinguish an invitee declining its own current intended slot (forces no reduced roster), initiator stopping the attempt, and bound member advisory stop; stale/superseded/unbound proof must not gain wider authority. Decide whether current fields plus durable scope suffice or add a minimal session/slot context to the OOB abort schema. Define unknown vs conflicting commitment, no effect on verified active/closed, reconciliation of possibly active status; test re-signed stale/current/adversarial aborts.

### CIR-F03A-07 — KeyPackage supersession and durable final selection (H)

**Source:** CDA-FP-001 §§4.1,4.2,5.2–5.5; CDA-MLS-001 §2; F02A offerBody and F02B initialGroup.

**Finding:** The creator must select a 'current valid' package, but asynchronous delivery cannot reveal an undelivered higher signed revision. The selected peer can reject a superseded own offer, yet the exact distinction between local high-water, acknowledged selection, lock/export and burn is not specified. Do not promise impossible instantaneous latest-state agreement.

**Closure criteria:** Define monotonic offer revision and exact idempotent retry per member, creator's highest authenticated admitted offer, participant's durable own high-water/one-use state, selection lock before group export, and rejection if own newer revision conflicts. Pick a safe preselection renewal rule or prohibit renewal in the final window and require fresh attempt. No second selected context or reused init state. Test delayed reordered offers, concurrent renewal/selection, lost ack, restart before/after package consumption and expiry; actual engine checks required.

### CIR-F03A-08 — Readiness cryptographic assurance and independent review (H)

**Source:** CDA-FP-001 §§4.2,5.4,7; CDA-MLS-001 §§2,8; THREAT-MODEL §8; FORM-09/20/21/22; CFW09/10/25/30; RFC 9420 §§8.5,8.7,17.8.

**Finding:** The proposed epoch-bound exporter + independently signed statement has a sound role separation as a review construction, and the text correctly admits shared-group derivability. It does not prove exclusive individual MLS-secret possession, independently recognize humans, prevent colluding signers, or supply global fork detection. The actual choice and label/engine admission remain open. No finding of broken MLS or HPKE primitives.

**Closure criteria:** Owner/security reviewer explicitly ratify the noncollusion, honest common signer, verified actual epoch and durable nonrollback assurance target; if stronger assurance required, revise construction before freeze. Review exact MLS-Exporter input/label, separate signing key authority, common context, adversarial alternate contexts, no premature payload and collusion limitations; evaluate MLS-authenticated control alternative without silently consuming normal log generations. Independent cryptographic review must accept the chosen contract; real MLS/native proof remains a separate implementation gate.

### CIR-F03A-09 — Ordered pairing retries and bounded replay (M)

**Source:** CDA-FP-001 §§3.5,5.1,5.3; F02B review witness and schema.

**Finding:** Exact retry is idempotent 'while admissible', but retransmission after the receiver durably advanced to its next phase is not defined. Losing pair-confirm, acceptance or attestation can strand an honest session despite the intended retry semantics. The 1024 accepted-ID budget is global per recipient/attempt, and repeated valid newly wrapped evidence can consume it. This is bounded but availability and crash behavior are unproven.

**Closure criteria:** Define duplicate-after-phase-advance behavior (no duplicate mutation; safely return/retransmit the exact previously persisted response when authorized), state and retry expiry, semantic replay key versus envelope ID, bounded response custody, same-ID conflicts and exhaustion. Preserve safe restart; no unauthenticated allocation or extension of deadlines. Add isolated re-signed/re-encrypted negatives and real persisted cut witnesses.

### CIR-F03A-10 — Minimality and user experience (M)

**Source:** CDA-FP-001 §§3.5,5.2; FORM-05/25; CFW02/03/32; original handover §21–22.

**Finding:** n−1 personal pairings do not imply n−1 transfers. With five protected direct-pair messages, three finalization deliveries per invitee and one ready statement per recipient, a successful no-retry run has (n+8)(n−1) protected one-recipient deliveries: 22 for 3 and 112 for 8. This does not mean 112 manual actions. Native share/import UX feasibility is materially important; no carrier orchestration is yet demonstrated.

**Closure criteria:** Demonstrate the two-device pairing and three-/five-/eight-member asynchronous journey with actual interaction counts, not a manual key-sync workflow. Review whether compact bounded batching of original independently signed readiness statements or qualified native local transport is warranted; any changed envelope must be reviewed and vectorized. Preserve no CDA bootstrap unless a separately approved bounded change request is required. Measure QR readability, carrier bytes and interruption/retry usability.

### CIR-F03A-11 — Executable edition and independent source qualification (M)

**Source:** edition/INTEGRATION-RECEIPT.json; edition/specification/publication/edition.json; edition/protocol/conformance/manifest.json; edition/specification/REVIEW-GATES.md; design-projections/.

**Finding:** Review tree and all 21 publication document paths are present, but none of the 30 historical design-suite script paths is materialized in the successor directory. Design projection resource-policy.ts imports a sibling retention-policy.ts not included there; this is declared a projection, not a runnable provider. Full JSON Schema validation, publication builder/anchors, full fixture and runner migration are NOT_RUN. The new exact profile and 19 revised case expectations cannot be qualified by running the root draft.18 harness.

**Closure criteria:** After contract corrections, materialize one coherent authoritative successor source/harness state on a guarded review branch. Bind exact publication inputs and anchors, JSON Schema and strict semantic parser tests, new HTTP proof and 2/8 member resource/transaction witnesses, all ten OOB transfer variants and per-case evidence scope. Reconcile all 30 suites, all 236 cases and five retired IDs without evidence promotion. Full CI, publication reproduction and independent readback before admission; no deployment.

### CIR-F03A-12 — Recovery scope and product release boundary (M)

**Source:** CIR-FORM-R1 §19, FORM-13, CFW13; CDA-FP-001 §§1,5.5; CDA-KL-001 §6; CIR-D25 / CR-02.

**Finding:** Stable human MemberID is conserved, but qualified device replacement and lost-key reattachment are intentionally not admitted. The source handover preserves Stable Membership–Replaceable Device and leaves exact recovery contract separate; CFW13 is not satisfiable by ordinary CDA key rotation or new-Circle creation. Do not equate the formation specification freeze with a complete product recovery claim.

**Closure criteria:** Explicitly decide scope of first SDK specification/admission: preserve no lost-key reattachment until CR-02, record CFW13 blocked and release limits, or complete the separate reviewed recovery contract before product V1 completeness. No live-state clone, global account, automatic history copy or weakening of fixed human membership.

## 4. Minimality witness

| Members n | Direct personal pairings | Pair transfers | Finalization transfers | Readiness deliveries | Total protected deliveries |
|---:|---:|---:|---:|---:|---:|
| 2 | 1 | 5 | 3 | 2 | 10 |
| 3 | 2 | 10 | 6 | 6 | 22 |
| 5 | 4 | 20 | 12 | 20 | 52 |
| 8 | 7 | 35 | 21 | 56 | 112 |

This counts successful one-recipient logical transfers under the exact ten-kind, single-ready-statement contract, excludes retries, aborts, QR scans (2(n−1)) and HTTP calls; assumes every original ready delivered to every other member, direct or relayed. It is not a measured native UX, packet count or required manual action count. A compact carrier may batch transports without changing signed records only if its authenticated framing, admission and limits are specified/reviewed. Do not add a server mailbox merely to optimize the count.

## 5. F03B correction waves and evidence gates

| Wave | Findings | Deliverables and admission |
|---|---|---|
| F03B-1 — Exact encoding and temporal contracts | 01–03 | Restore binary preimages; strict canonical key admission; explicit time predicates; guarded successor prose/schema and negative vectors |
| F03B-2 — Formation state and progress | 04–07,09 | Durable local/provider outcome and credential table, bounded activation rendezvous, abort scope, offer selection/renewal and exact reply retry; model traces with actual native/engine qualification kept separate |
| F03B-3 — Crypto and product design review | 08,10,12 | Independent security reviewer disposition of assurance target, selected exporter/HPKE, actual carrier feasibility and recovery scope; owner decision on CR-02/product V1 completeness |
| F03B-4 — Effective source and qualification integration | 11 plus all preceding fixes | One guarded authoritative successor edition, full fixture/runner/CI/publication consistency and no evidence promotion; every case linked to exact inputs and actual required scope |

Retain 236 existing CDA IDs, five retired IDs, 28 FORM, 32 CFW and all original qualification obligations. Product gates that can only be executed against a real SDK/provider remain distinct from specification review. A specification freeze is an explicit decision after contract closure and independent security/specification review; it does not by itself establish actual implementation conformance. SDK bootstrap remains gated until separately authorized; live provider service and release remain gated until implementation qualification. CR-02 remains independent.

## 6. Reproduction and sources

Pinned [Core](../cir-f02c/edition/specification/CDA-0001-circle-delivery-api.md), [Formation](../cir-f02c/edition/specification/profiles/CDA-FP-001-circle-formation.md), [MLS](../cir-f02c/edition/specification/profiles/CDA-MLS-001-circle-mls-profile.md), [HTTP](../cir-f02c/edition/specification/profiles/CDA-AP-001-http-authentication.md), [Key Lifecycle](../cir-f02c/edition/specification/profiles/CDA-KL-001-authorization-key-lifecycle.md), [Limits](../cir-f02c/edition/specification/profiles/CDA-RL-001-resource-limits.md), [Retention](../cir-f02c/edition/specification/profiles/CDA-RT-001-retention-and-local-ownership.md), [Threat Model](../cir-f02c/edition/security/THREAT-MODEL.md), [OpenAPI](../cir-f02c/edition/specification/openapi/cda-v1.json), [wire matrix](../cir-f02c/edition/protocol/conformance/wire-contract.json), [manifest](../cir-f02c/edition/protocol/conformance/manifest.json), [formation crosswalk](../cir-f02c/edition/protocol/conformance/formation-crosswalk.md), [admission gates](../cir-f02c/edition/specification/REVIEW-GATES.md). Historical [draft.18 Formation](https://github.com/ThorFuchs/Circle-Delivery-API/blob/48fbd1985b72363482c49d00e0ec1860c587e50c/specification/profiles/CDA-FP-001-circle-formation.md).

External standards inspected: [RFC 7748 §§5,7](https://www.rfc-editor.org/rfc/rfc7748.html), [RFC 9180 §§6,7.1.4,9](https://www.rfc-editor.org/rfc/rfc9180.html), [RFC 9420 §§8.5,8.7,17.8](https://www.rfc-editor.org/rfc/rfc9420.html). The source handover was checked against FORM/CFW requirements and §19 recovery and §§21–22 consumer journey; it does not qualify the current technical choices.

Run `python review-witness.py` in an isolated environment with cryptography installed; compare output to the checked public-test-only result. Review artifacts only, no effective source changes.

**Limitations:** no full obligation-by-obligation formal proof, independent reviewer signoff, full schema validator, publication build, CI, actual provider, native Swift/Kotlin, real MLS/HPKE carrier or persisted state execution. The classifications and closure strategies are review recommendations, not new ratified wire contracts. No product PASS.
