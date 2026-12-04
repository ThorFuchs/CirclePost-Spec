# Q2-CR — Track A challenge review intake and proposed remediation roadmap

**Status:** eight model-assisted returns received, exact source custody verified; proposed triage only. No owner decision on any proposed correction, no independent human acceptance, no Q2/Q3/Q4 closure, normative freeze, merge, implementation admission, deployment or publication. This is supplementary review material, not a normative edition or an SCR14 acceptance return.

## 1. Evidence baseline and custody

- Candidate: `7347b56936b9cdb1ce659cc2d55d05d6521e6974`; tree `c8c7c932e44fd69a3bba1607d93bce9beaab9ce6`; edition 0.1.0-draft.19.
- CI run 47335555297; reviewed publication merge checkout ccfc076d780ed2faedf86b5110c550f63f8f693b.
- [Intake record](track-a-codex/INTAKE.json) and [SHA256SUMS](track-a-codex/SHA256SUMS) bind all eight original, unchanged user-supplied Markdown files. Git blob identities are checked against local original bytes, with blob readback.
- The returns refer to the same candidate and tree. Their local /tmp links and any unavailable auxiliary working files are preserved as supplied; no claim that those auxiliary files are in custody. IR-01, IR-06 and IR-07 report early exposure of author findings; none establishes external independence or complete atomic review. Reviewers' claims remain claims, not a new verification of all source digests.
- The 21 explicit headings are each retained once in [findings.json](findings.json), with original local IDs and reported severity. Scope cross-links, case adequacy and identity observations are not discarded just because they lack separate IDs.

## 2. Sequencing and decision rules

Priority P1 denotes first reconciliation/architecture attention, not a security exploit or ratified severity. P2 denotes subsequent bounded work. The original reviewer severity is retained separately. Six primarily design/qualification risks (some already acknowledged), two product choices, one traceability issue, two evidence-contract issues, seven semantic and three editorial items are separately tracked. The counts are triage categories, not an accepted canonical requirement count.

| Wave | Scope | Source findings | Priority | Gate |
|---|---|---|---|---|
| CR-W01 | Prepared MLS attempt resolution | MCR-IR01-001, IR02-MC-001, IR05-F001 | P1 | Q2; Q3/Q4 follow-through |
| CR-W02 | Current authority, trusted time and deployment continuity | MCR-IR01-003, CDA-IR04-M02, CDA-IR04-R01 | P1 | Q2 architecture assumptions; Q3/Q4 feasibility |
| CR-W03 | Conformance applicability and traceability integrity | IR03-01, IR07-MACR-001, IR07-MACR-002 | P1 | Q2 evidence contract; AC-F014 |
| CR-W04 | Key rotation consistency | MCR-IR01-002, IR02-MC-002 | P2 | Q2 |
| CR-W05 | Formation carrier and readiness budget | IR03-02, IR03-03 | P2 | Q2 design choice; Q4 native feasibility |
| CR-W06 | Leave uncertainty, Push opt-out and capability minimality | CDA-IR04-M01, IR06-M01, IR06-M02 | P2 | Q2; Q4 client usability |
| CR-W07 | Privacy and observable history/security claims | IR08-C01, IR08-C02, IR08-C03 | P2 | Q2; Q3 |
| CR-W08 | Real MLS engine and transactional client feasibility | IR05-F002, IR05-F003 | P2 | Q3/Q4 engine/native admission |

Begin CR-W01 as the first source-level decision; start bounded design/feasibility work on W02 and contract modelling on W03 in parallel, without treating any proposal as accepted. W04 is a small follow-on. W05–W08 resolve respective dependencies; W08 can start its engine witness design while W01 is being reconciled, but cannot assume a new sender policy. No changes to the common SCR14 review input before Track B independently reads it.

### CR-W01 — Prepared MLS attempt resolution

**Coordination:** IR-01/02/04/05/07. **Gate:** Q2; Q3/Q4 follow-through.

First substantive decision. Compare preserving current blocking semantics, narrowly proven never-exposed cancellation, and separately qualified definitive rejection. Never make HTTP status alone a disposition. Prefer smallest state model and no new route/wire fields. F017's exact peer-slot path and sticky contradiction remain intact.

- **MCR-IR01-001 (P2, SEMANTIC):** 413 advice does not preserve immutable prepared-attempt boundary. Proposed action: Clarify pre-preparation size rejection versus possible exposure; no change of bytes/ID/predecessor or replacement from a 413 alone. Minimum witness: Oversize before preparation; uncertain prior exposure followed by 413; exact retry; burned generations preserved.
- **IR02-MC-001 (High, SEMANTIC):** Definitive capacity denial can strand outbound slot. Proposed action: Evaluate narrowly scoped authoritative definitive rejection plus durable complete exposure history excluding every possible outstanding commit. Otherwise retain unresolved attempt and explicit abandonment/new Circle. Minimum witness: Q006/M016/M017: first 429; Retry-After beyond first-admission window; quiet slot; prior uncertainty; delayed conflicting receipt.
- **IR05-F001 (P2, SEMANTIC):** Provably never-exposed cancelled attempt may block indefinitely. Proposed action: Evaluate explicit durable never-exposed disposition separate from peer-slot resolution. Fence/cancel queued send before release; burn generations, discard only staged branch, never resend cancelled intent; uncertainty stays exposed. Minimum witness: Crash before/after durable preparation and handoff, cancellation race, quiet Circle, delayed callbacks/receipt and restart. No rollback or duplicate intent.

### CR-W02 — Current authority, trusted time and deployment continuity

**Coordination:** IR-01/02/04/06/08. **Gate:** Q2 architecture assumptions; Q3/Q4 feasibility.

Start feasibility analysis early in parallel, no production deployment. Compare concrete minimal platform options, fault model and operational cost. Do not turn known open gates into normative freeze blockers by silently inventing implementation promises; distinguish Q2 contract completeness from Q4 evidence. Any reduction in safety requires explicit decision.

- **MCR-IR01-003 (P2, DESIGN_QUALIFICATION):** Discovery not bound to fleet deployment. Proposed action: Prefer a provider-wide compatible-origin invariant across discovery and protected requests; only consider additional wire binding if necessary. Minimum witness: Mixed deployment, rollback, stale instance and incompatible observed response; no fallback or inferred Append nonacceptance.
- **CDA-IR04-M02 (Medium, DESIGN_QUALIFICATION):** Trustworthy UTC lacks assessable deployment criterion. Proposed action: Require reviewed clock assurance profile: source, bounded uncertainty, forward corrections, persisted watermark, recovery and relation of true retention promise to uncertainty. Do not select tolerance silently. Minimum witness: Forward jump, loss/restoration of confidence, expiry/closure boundary; no premature irreversible expiry or regressed clock.
- **CDA-IR04-R01 (High implementation and availability risk, DESIGN_QUALIFICATION):** Independent current-cut authority/fencing not realized. Proposed action: Known gate: compare minimal concrete platform realizations against exact safety contract and independent rollback/fence domains. Estimate operation cuts, latency/cost, availability and recovery; no fence weakening by assumption. Minimum witness: Revocation at storage/external-effect boundary, lost acquire/commit/finalize acknowledgments, outstanding ticket quarantine, reservation custody and administrative recovery.

### CR-W03 — Conformance applicability and traceability integrity

**Coordination:** IR-03/06/07/08 and all other scopes. **Gate:** Q2 evidence contract; AC-F014.

Design a finite, explicit applicability model with stable case IDs and scope/actor/target evidence. No vacuous PASS, arbitrary NOT_APPLICABLE or new blanket exemption. Distinguish whole-document migration from direct obligation finding. Preserve every historic SCR artifact; evaluate successor schema/validator changes atomically.

- **IR03-01 (P2, TRACEABILITY):** Document rebinding looks like obligation-level ratification. Proposed action: Separate migration provenance from explicit direct finding-to-obligation association in a successor view. Preserve historical fields/bytes and avoid accidental acceptance. Minimum witness: Unchanged FP-001 quote must not appear directly ratified merely due to F007 document migration; changed span/direct mapping requires explicit reason.
- **IR07-MACR-001 (High, EVIDENCE_CONTRACT):** All selected Push cells lack meaningful inapplicability semantics. Proposed action: Define deterministic source-bound case/sub-obligation applicability by platform/mode/target and evidence-backed exclusion; no vacuous PASS or omitted row. Prefer minimal applicability policy over generic extra outcomes; if needed revise signed schema, policy and verifier together. Minimum witness: Core-only negative discovery; APNs-only background vs generic alert/FCM-specific cases; false applicability, missing row, wrong build/config/target binding; independently accepted scope decisions.
- **IR07-MACR-002 (Medium, EVIDENCE_CONTRACT):** Provider Core includes unbound client obligations. Proposed action: Distinguish provider-observable predicates, joint reference-client witnesses (explicit binding) and product-only predicates within stable case IDs. No unbound client claim or provider omission of mandatory behavior. Minimum witness: Provider-only exact build/config and reference client where required; product client binding; deny null/unrelated client evidence for applicable joint predicate.

### CR-W04 — Key rotation consistency

**Coordination:** IR-01/02/07. **Gate:** Q2.

Small coordinated repair candidate: F020 alignment on expired rotation and overlapping-invalidity ordering. Verify all gate/receipt/nonce/diagnostic ordering; no new key recovery.

- **MCR-IR01-002 (P3, EDITORIAL):** Expired rotation advice omits fresh key material. Proposed action: Align 410 advice with F020: eligible new rotation requires fresh never-used ID and independent fresh qualified key pair. Minimum witness: A021/A018/C006: expired replacement material reuse denied; fresh eligible registration subject to all gates.
- **IR02-MC-002 (Medium, SEMANTIC):** Reused ID and invalid Ed25519 point error precedence. Proposed action: Propose deterministic strict point-validation before new-registration reuse/pending/budget diagnostics after existing ingress, proof and lifecycle gates, preserving exact valid pending retry. Owner must decide precedence. Minimum witness: Malformed encoding versus syntactically valid invalid point; reused ID/material; pending and exhausted budget; no additional disclosure or mutation.

### CR-W05 — Formation carrier and readiness budget

**Coordination:** IR-02/03/04/05/07/08. **Gate:** Q2 design choice; Q4 native feasibility.

Keep native carrier qualification separate from admitted protocol and avoid mailbox, batch format or global identity by default. Assess whether one authenticated semantic readiness admission per signer/recipient suffices, preserving stop/conflict/retry semantics and limits.

- **IR03-02 (P2 feasibility gate, DESIGN_QUALIFICATION):** Native formation carrier/completion not demonstrated. Proposed action: Known gate: qualify common minimal recipient-specific carrier and actual automation; no new provider mailbox or batch wire format without owner decision. Minimum witness: Measured 2/3/5/8-member journeys; 112 logical transfers at eight, interruption, reordering, size, accessibility, 30-minute/24-hour bounds.
- **IR03-03 (P3, PRODUCT_CHOICE):** Repeated valid readiness rewraps can exhaust shared budget. Proposed action: Evaluate whether semantic deduplication can avoid repeated allocation while retaining authentication, conflicting statements, exact retries, stop and hard resource limits; compare explicit accepted DoS tradeoff. Minimum witness: Repeated valid wrappers vs unseen signer and authorized stop; exact cached retry; bounded storage and conflict handling.

### CR-W06 — Leave uncertainty, Push opt-out and capability minimality

**Coordination:** IR-01/02/04/06/07/08. **Gate:** Q2; Q4 client usability.

Distinguish local desired state, unknown remote state and confirmed result for Leave/unregister; no new remote recall or authority path. Retain rectangular support in V1 unless demonstrated need; separate advertisement from case applicability.

- **CDA-IR04-M01 (Medium, SEMANTIC):** Lost Leave response leaves unknown receipt deadline. Proposed action: Distinguish unresolved original exact Leave intent from retry of known receipt. Client never guesses authoritative expiry; server classifies first Leave, eligible receipt, cutoff or privacy denial. Bound local retry/abandonment policy. Minimum witness: Lost reply after commit, never committed first request, cutoff race, old key after rotation, 404/401 not proof of departure.
- **IR06-M01 (P2, SEMANTIC):** Failed opt-out unregister has no explicit recovery. Proposed action: Define durable unregister intent while disabled, bounded retry when authorized, uncertain response and local-disabled versus remote-removal state; app removal/lost authority cannot guarantee removal. Pull independent. Minimum witness: Offline disable, restart, permission loss, lost DELETE response, late hints/new admission until confirmed unregister, closure.
- **IR06-M02 (P3, PRODUCT_CHOICE):** Discovery rectangular capability cannot represent sparse pairs. Proposed action: Prefer retain deliberate Cartesian restriction for V1; ratify trade-off. Do not introduce pairs or wire shape unless actual product/rollout need justifies coordinated edition change. Minimum witness: Sparse-qualified example cannot over-advertise; choose qualified rectangle or Pull. Separate from evidence-cell applicability.

### CR-W07 — Privacy and observable history/security claims

**Coordination:** IR-01/04/05/06/07/08. **Gate:** Q2; Q3.

Clarify observable conforming-provider obligations, malicious-provider limits and threat-model summaries; retain no global correlation and common-log assumption. No anonymity or universal consistency claim.

- **IR08-C01 (Medium, SEMANTIC):** Cross-Circle mental inference prohibition not observable. Proposed action: Define observable prohibition on cross-Circle correlation indexes, persistence, lookup, use, disclosure and telemetry; separately acknowledge live-provider/native metadata correlation. No account/global directory, no anonymity promise. Minimum witness: Same destination across memberships; no cross-Circle data access or token fingerprint/index; storage/log/telemetry inspection; malicious-provider limitation.
- **IR08-C02 (Low, EDITORIAL):** Stale-record threat summary omits blocking outcome. Proposed action: Align summary: diagnostic unverified, block at last durable cursor, stop new sends; no stale skip. Minimum witness: Stale/future/gap invalid record; cursor and live state unchanged, sends blocked.
- **IR08-C03 (Low, EDITORIAL):** Missing-history objective omits observable-gap limit. Proposed action: Qualify detection of observable gaps under conforming common nonregressing log, not malicious tail withholding or universal consistency; no new transparency system. Minimum witness: Observable retention/sequence gap versus shorter internally consistent malicious view; no overstated detection claim.

### CR-W08 — Real MLS engine and transactional client feasibility

**Coordination:** IR-03/04/05/06/07/08. **Gate:** Q3/Q4 engine/native admission.

Known qualification questions, not evidence of broken primitives: speculative receive, real persistent transaction boundary and contention/generation tests; no engine selected or qualified. Coordinate with W01.

- **IR05-F002 (P2, DESIGN_QUALIFICATION):** Receive transaction feasibility not established. Proposed action: Known atomicity contract; require real engine witness of speculative receive or verified crash-recoverable equivalent. Reject unsuitable engine. Minimum witness: Authentic MLS but invalid CDA AAD/profile, no live-state advance/application effect, process death both sides of commit, same-cursor valid retry.
- **IR05-F003 (P2, DESIGN_QUALIFICATION):** Sender bounds/contended recovery remain unqualified. Proposed action: Known risk: measure current candidate bounds, burned generations and mixed-engine behavior; do not silently change thresholds or assume fairness. Minimum witness: 1023/1024/1025 forward distance, 4095/4096 generations, peer wins, handshake/application lanes, failed/successful self-update and new Circle outcome.

## 3. First decision packet: W01, not a ratification

The primary sources were spot-checked at the immutable baseline: MLS §§4/6/9, RL §4 and the 413/410 error catalogue. Current rules are intentional: one prepared unresolved record; original ID/bytes/predecessor unchanged; exact own echo or the narrow F017 different-member successor; preserve burned generations. A retained-capacity 429 delay may be as long as 7,776,000 seconds whereas first-admission freshness is 24 hours. An absent/expired ID alone is not general proof of nonacceptance. The reports expose a real *liveness* question, not a demonstrated cryptographic break.

Three separate classes must not be collapsed:
1. No prepared record: preflight rejection or local editing may change intent before preparation.
2. Prepared but provably never exposed: evaluate a minimal local, crash-safe fenced handoff/abort contract, with durable non-exposure and no pending queued effect. Cancellation forbids retransmission of the cancelled intent. Generation burns remain; no rollback. Any uncertainty remains exposed.
3. Possibly exposed: 413, 429, 410, timeout, lost response or elapsed window alone do not release an unresolved attempt. A definitive correlated rejection is only a candidate additional path if the exact authority outcome and durable history exclude all earlier/concurrent or future commit of that attempt; otherwise current F017 remains controlling. Do not add a provider rejection receipt, new API or status without demonstrated necessity and explicit owner decision. A new attempt, if allowed after a valid nonacceptance disposition and catch-up, must use fresh ID/protection/predecessor for a still-valid non-cancelled intent. A contradictory receipt is a sticky safety conflict; no rollback.

Compare: A preserve intentional blocking and explicit abandonment/new Circle; B add only qualified never-exposed local cancellation; C extend B with narrowly proven authoritative rejection, if the safety proof and practical witness are feasible. Provisional preference: B as smallest useful improvement, keep C a separate proof obligation rather than assume it. Check whether a practical B/C proof is achievable on both native clients under process death and asynchronous I/O. No source edit or status promotion in this intake.

## 4. Track B isolation and reconciliation

Use Claude Code on the exact candidate 7347b56936b9cdb1ce659cc2d55d05d6521e6974, not the live branch HEAD or any remediation commit. Checkout detached; deliver a source allowlist and neutral scope prompt without the Codex returns, historical author dispositions, finding list or diffs during Phase A. Do not use a commit-inspection endpoint that reveals a diff; read commit/tree metadata only and exact source paths. Record initial findings separately before opening the SCR14 package/author evidence for Phase B. Do not share Track A findings until both tracks' independent initial returns have been captured. If blindness is compromised, report it honestly. No credentials, real tokens or private keys in the supplied materials. Any external processing of private repository material must be explicitly authorized by the owner; no automatic transfer or external review execution here.

If budget limits eight Track B sessions, prioritize IR-02/03/04/05/08, plus IR-07 for the high-severity evidence contract question and IR-01/06 if feasible. Model agreement is not a correctness proof; dissent and unique findings must be evaluated against exact sources. Record each as new, convergent, conflicting, already covered, or not substantiated, with reasoning. Keep all original IDs even when grouped. No model return is independent human acceptance.

## 5. Per-wave completion discipline

- Read exact affected sources and residual conditions; adjudicate the findings and distinguish normative, evidence-policy, implementation qualification, product and editorial decisions.
- Compare alternatives against the same security/liveness/operability constraints; prefer justified minimum complexity. Present concrete proposed normative text and witnesses for owner decision. No silent policy weakening or expansion.
- Only after owner ratification, perform coordinated normative/schema/wire/case/validator changes as applicable. Preserve original 949 candidate identities, 236 active and five retired case IDs; explicitly map new/split obligations and expectations. Retain historical review bytes and source migrations. New qualified successor packages bind new tree and identify invalidated prior results.
- Qualify design and publication; verify CI and downloaded evidence on the exact successor. Model/design PASS never equals actual provider/client/native PASS. Keep 14 identity proposals, 40 typed relations, four gap plans, all detailed unreviewed obligations/cases and 14 original AC findings open until adjudicated.
- Reconcile Track B; record dissent and owner decisions per original local finding. A change to baseline requires a separately bound targeted re-review. Formal independent human semantic/security acceptance, real MLS/provider/clock/fencing/native evidence, Q4 feasibility, publication rights/attribution, CR-02/CFW13 and Q5 freeze remain separate gates.

## 6. Status

Q2-CR-A: intake complete once readback verified. All 21 entries: proposed triage, none closed or ratified by this record. Q2-CR-B/C: pending. SCR14 remains the common immutable review input. No actual case or external probe was executed by these returns; 236 cases and 19 external probes retain NOT_RUN. Certification NONE, normativeFreeze false. Draft PR remains unmerged.
