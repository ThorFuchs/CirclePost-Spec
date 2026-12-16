# Scale-to-Scope — CDA V1 remediation review lens

**Date:** 2026-12-04
**Status:** product-owner requested working review principle; technical alternatives and individual dispositions PROPOSED, not ratified. Supplement to [REMEDIATION-PLAN](REMEDIATION-PLAN.md), not a new normative profile. No changes to the specification, evidence contract, original returns or their baseline. Formal independent acceptance, actual execution, implementation admission, freeze, merge, deployment and publication remain open.

## 1. Product and standards boundary

CDA exists to exchange private encrypted records asynchronously between app endpoints (small fixed membership Circles). Peer-to-peer describes trust and data ownership, not a requirement for direct network connectivity. The provider is a bounded opaque delivery service, not an MLS endpoint, application database, user backup, global identity directory, or arbitrary distributed consensus service. Client-owned application history and local verified MLS state remain primary. First engineering slice: two endpoints, direct trust, existing formation protocol, one conforming common ordered log, Pull; no Push enabled. The full current candidate retains 2–8 members and optional Push. A two-person lab slice is not full Core conformance or a change to the roster limit. No second application domain or provider-side bootstrap store.

Preserve essential cryptographic and data-safety guarantees: existing RFC-based MLS/HPKE/Ed25519 and HTTP Message Signatures/Content-Digest; scoped trust and no provider decryption; exact authenticated sender/predecessor, replay defense, no generation/key reuse, atomic durable ordered integration, permanent closure and non-reuse; 90-day normal logical transport retention (not guaranteed delivery/uptime), no early quota eviction; fail closed on uncertainty. A design simplification cannot quietly weaken an invariant, broaden the admitted trust model, or redefine normal retention. No custom cryptography. Separate optional operational capability from security necessary under the declared fault model.

Sources at immutable SCR14 baseline 7347b56936b9cdb1ce659cc2d55d05d6521e6974, tree c8c7c932e44fd69a3bba1607d93bce9beaab9ce6: AGENTS.md; Core §§1/3/5 and Appendix G; CDA-AP/KL/FP/MLS/CL/RT/RL/BR/DR/PT/PM/CF; CDA-D12; security/THREAT-MODEL.md; reference scaffold providers/cloudflare/README.md. Exact Track A returns and 21 original IDs remain in [INTAKE](track-a-codex/INTAKE.json) and [findings.json](findings.json). This document supplements their proposed triage, does not dispose any original ID.

For each proposed change answer: (1) which actual app user journey or necessary invariant requires it? (2) what actor/fault and observable outcome are involved? (3) does an existing standard/platform primitive suffice? (4) can the change stay within the client, one Circle transaction domain, or deployment policy, with no wire expansion? (5) what is the least adequate witness and cost/latency/UX consequence? (6) what explicit owner decision or remaining qualification is required? Keep necessary guarantees, simplify realization, defer optional capability, or explicitly narrow a product promise; never silently drop a requirement. No additional bureaucracy or generalized framework for its own sake.

## 2. Primary architecture challenge — BR §7

CDA-D12 and BR §§1–5 prohibit production historical restore initially, accept unavailability instead of rollback, and defer future destructive recovery. BR §7 (AC-04 candidate) nevertheless requires an independent current-cut authority, an exclusive per-operation ticket, separate proof and operation cuts, finalization and enforced external-effect fences for normal private service. This is a material implementation/cost question even for a two-person Circle; the current scaffold is fail-closed and contains no such deployed authority. The premise is not that all fencing is optional. The question is whether the existing universal per-operation mechanism is necessary under a realistic explicitly bounded V1 fault model.

| Alternative | Contract | Scope and tradeoff |
|---|---|---|
| A — retain current BR §7 | Independently durable current authority and fenced operation ticket for normal operations | Strong existing continuity contract; must prove cross-domain storage and external-effect enforcement; extra cuts, dependency, incident/quarantine cost. Retain if required for agreed faults. |
| B — investigate minimal fail-stop reference deployment | One authoritative per-Circle transactional store; platform-native serialization/durability; no intentional historical restore or automatic failover to older state; qualified compatible deployment, stale-execution controls, trusted time and bounded reservation/non-reuse; quarantine/retire affected scope when continuity unproved | Candidate only. Can avoid custom per-operation external authority only after explicit decision about the exact covered faults and evidence that necessary guarantees survive (or an explicit narrower product promise). Native transactions cannot prove protection against silent historical rollback of the whole trust domain. Never resume from an uncertain image or recycle IDs. |
| C — periodic checkpoint/lease/simple same-domain witness | Merely check a cached epoch, timestamp, bookmark, or second store in same rollback domain | Reject as a substitute for existing BR §7; does not establish current cut or prevent stale effects. Not an approved simplification. |

Provisional preference: investigate B before committing engineering to A. If the agreed nonrollback contract cannot be justified with B's verified guarantees, retain A or do not enable the affected service. No automatic restore, fake closure, namespace reset/reuse or client-only assumption of safety. If scope of uncertainty is unknown, stop the namespace. New independent Circle only through existing explicit formation/namespace admission. Keep logical expiry and qualified cleanup; if safe cleanup is impossible, isolate/report deviation; no false deletion claim. No new recovery capability.

External reference check 2026-12-04 (design inputs, not qualification): RFC 9750 §§5.2, 8.4.2 (https://www.rfc-editor.org/rfc/rfc9750.html) distinguishes common ordering and limits of malicious DS detection. Cloudflare SQLite Durable Object storage (https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/) documents strongly consistent transactional storage and a 30-day whole-object PITR facility; documented support does not prove a deletion deadline or no rollback. Runtime lifecycle (https://developers.cloudflare.com/durable-objects/concepts/durable-object-lifecycle/) describes global uniqueness at storage access and that old in-flight HTTP/RPC work can finish without storage; native output gates (https://developers.cloudflare.com/durable-objects/best-practices/rules-of-durable-objects/) cover pending storage writes, not arbitrary independently fenced external effects. Code-update deferral can run old versions (https://developers.cloudflare.com/durable-objects/best-practices/access-durable-objects-storage/). Check precise production permissions, no historical restore, actual native persistence, fault model and compatible-origin rollout, not just vendor documentation. No platform resources created.

## 3. Scale from the actual envelope

RL currently proposes 2–8 members, 64 KiB exact protected record ceiling, 10,000 retained rows, 16 MiB retained raw payload, 120 new Appends/member/UTC day, 90-day normal logical retention, 64 lifetime key records/member. These are candidate bounds, not measured app usage or uptime. At two members the daily ceiling totals 240, or 21,600 in 90 days, greater than retained row cap; at eight it totals 960/day. At full 64 KiB size the raw byte cap is only 256 records; at 2 KiB it is 8,192 records, about 91 aggregate per day over a full 90-day window. These are illustrative exact arithmetic, not traffic forecasts. No early deletion. A conforming refusal under existing limits is not a storage failure; choose limits only after measuring representative encrypted app payloads and backlog. Do not add attachments/streaming, per-user billing, sharded log or extra index without evidenced need. Do not silently lower advertised ceilings, alter deadline or relax existing reserve/cap/non-reuse contract.

## 4. Apply the lens to every remediation wave

### CR-W01 — Prepared MLS attempt resolution

**Class:** A+B — cryptographic safety and user liveness. **Source findings:** MCR-IR01-001, IR02-MC-001, IR05-F001.

**Proposed treatment:** Keep immutable prepared bytes, exact predecessor and F017 contradiction handling. Prefer local preflight and durable PREPARED_NOT_EXPOSED -> MAY_HAVE_EXPOSED before asynchronous handoff; release only on qualified proof of never exposed/no outstanding effect, with burned generations preserved. Investigate definitive rejection only if existing contract plus durable flight history proves nonacceptance; do not introduce new receipt/route merely to avoid rare blocking. Explicit abandonment/new Circle is the fallback, not hidden re-encryption.

**Minimal evidence / decision:** Small local crash/race model and actual native witness; cover 413 before/after exposure, 429 beyond 24h, quiet slot and delayed contradiction. Any exception to F017/RT requires explicit ratification and coordinated case changes.

### CR-W02 — Current authority, trusted time and deployment continuity

**Class:** A+B+C — operational assumptions vs necessary security. **Source findings:** MCR-IR01-003, CDA-IR04-M02, CDA-IR04-R01.

**Proposed treatment:** Reopen the need for the always-on external current-cut ticket protocol as an architecture choice, not a normative waiver. Compare existing independent authority (A) to a strictly bounded no-historical-restore, fail-stop platform-native initial deployment (B). B is admissible only if the agreed fault model and actual platform/operational controls prevent stale execution/rollback or explicitly narrow a promise with owner decision; unknown continuity stops service. No periodic checkpoint, lease, same-domain witness or DO transaction alone proves the current contract. Retain logical retention/non-reuse, trusted time and full resource admission, examine simpler bounded reservation in the same scope. Prefer a single compatible origin/contract deployment invariant over new discovery wire fields.

**Minimal evidence / decision:** Design spike first: exact fault/trust matrix and minimal state/operation cuts, independent domains, clock confidence, stale storage/effect gates, interrupted deployment, provider-native persistence, lost ack and quarantine. Compare real measured cost/latency later on isolated synthetic environment only; no provider enabled before admission.

### CR-W03 — Conformance applicability and traceability integrity

**Class:** A — trustworthy evidence; process is not runtime. **Source findings:** IR03-01, IR07-MACR-001, IR07-MACR-002.

**Proposed treatment:** Keep stable case IDs, explicit required predicates by actor/platform/mode, exact build/configuration/target evidence and truthful NOT_RUN. Use one small deterministic applicability policy rather than a generalized certification engine. No arbitrary N/A, omitted rows, or vacuous PASS; distinguish provider witness client from product client. Separate source-migration provenance from direct finding association in successor view, preserving historical records.

**Minimal evidence / decision:** Enumerate 40 Push cases across qualified cells and 167 Core cases by actor; demonstrate correct positive/negative scope and binding, including P001/P014-P017/W009/E006. Keep 236/5 IDs and actual execution claims separate.

### CR-W04 — Key rotation consistency

**Class:** A — key lifecycle. **Source findings:** MCR-IR01-002, IR02-MC-002.

**Proposed treatment:** Keep existing dedicated Ed25519 keys, exact eligible pending retry, no account recovery, deterministic strict validation/error order and fresh ID plus fresh keypair after expiry; no new rotation mechanism or wire code.

**Minimal evidence / decision:** Check overlap invalid point/reused ID, pending and exhausted budget, current proof order. Scaffold note: continuity-policy.ts checks records.length>4*64, while RL maxMembers=8 and 64 keys/member imply 512 lifetime keys per Circle; investigate and align actual scope with existing V1 requirements before implementation qualification.

### CR-W05 — Formation carrier and readiness budget

**Class:** A+B — trustworthy small-group formation. **Source findings:** IR03-02, IR03-03.

**Proposed treatment:** Keep direct trust and fixed roster, existing OOB protected transfers, no provider-side bootstrap mailbox and no new custom crypto. Use the two-person journey as first engineering slice (10 logical protected transfers, not 10 taps); qualify 3/5/8 before claiming the full 2–8 V1 scope. Test whether semantic readiness deduplication can avoid wrapper-starvation without weakening authenticated conflict, retry, stop or budget rules. Do not prescribe a batch wire format until carrier feasibility demonstrates need.

**Minimal evidence / decision:** Actual measured pairing/carrier UX and fault witnesses; compare reuse of existing native share/import mechanisms with additional carrier only if needed. No reduction of advertised roster capacity or new route without decision.

### CR-W06 — Leave uncertainty, Push opt-out and capability minimality

**Class:** B+C — lifecycle and optional UX. **Source findings:** CDA-IR04-M01, IR06-M01, IR06-M02.

**Proposed treatment:** Keep single local unresolved Leave intent, fresh proof and exact known receipt semantics; server decides deadlines, UI distinguishes unknown from confirmed. Optional Push disabled in first vertical slice; retain existing optional V1 contract and rectangular advertisement (only qualified combinations). If/when enabled, durable bounded unregister intent with local-vs-remote status; no promise of instantaneous recall or eventual deletion without authorization.

**Minimal evidence / decision:** Lost first Leave response, no prior commit, expiry/key race; offline opt-out/restart/lost DELETE, native late hints. No additional endpoint, no global account, no unsupported capability advertised.

### CR-W07 — Privacy and observable history/security claims

**Class:** A — testable privacy and honest limits. **Source findings:** IR08-C01, IR08-C02, IR08-C03.

**Proposed treatment:** Replace impossible-to-observe mental inference wording with concrete forbidden provider-side correlation storage/index/query/use/disclosure/telemetry, retain no global directory. Threat model must state malicious-provider metadata and withholding/equivocation limits; stale and invalid log records block. No transparency log, global consensus, or anonymity mechanism added merely to support an unsupported claim.

**Minimal evidence / decision:** Inspect same-token/different-Circle behavior, logs and storage; verify observable gaps/blocking and distinguish silent withheld tail from detectable gap. Explicit review of privacy claims against current threat model.

### CR-W08 — Real MLS engine and transactional client feasibility

**Class:** A+B — real client crypto feasibility. **Source findings:** IR05-F002, IR05-F003.

**Proposed treatment:** Move engine/transaction feasibility to the earliest engineering work, jointly with W01/W05. Use an existing RFC-compliant engine that can enforce verified policy, staging, rollback-safe sender state and atomic/crash-recoverable receive integration. Prefer existing native persistence boundaries; no custom cryptographic implementation. Keep candidate generation bounds pending measurement, reject unsuitable engines rather than emulate unsafe state.

**Minimal evidence / decision:** Actual independent vectors/engine and native transaction witnesses, authentic-but-policy-invalid receive, kill/restart around commit, replay, contention and generation-boundary measurements. No engine admission or product claim from paper or model evidence.

## 5. Execution order and readiness gates

Not a new serial governance wave: use the above filter directly in all eight existing waves. Prioritize W02 architecture/fault-model feasibility and W08 engine/persistence feasibility early in parallel with W01 source-level liveness analysis; W03 resolves actual evidence scope, W04/W07 bounded clarifications, W05/W06 product and native flow. Before large implementation work, prove a small isolated two-app vertical slice: formation -> authentic ordered encrypted Append -> Pull -> durable MLS integration -> offline/duplicate/crash -> closure, with simulated faults first and real engine/target evidence separately. The slice may not advertise Core or Push until all applicable full V1 gates are met. Explicitly review three separate stages: V1 contract clarity, implementability of the minimum architecture, actual release evidence. No real service, credential, destructive production test, deployment or conformance claim authorized here.

Track B remains blind to Track A during first pass, on detached immutable SCR14 input 7347b56936b9cdb1ce659cc2d55d05d6521e6974; do not include this document or proposed alternatives in the blind source package. Reconcile cross-model results before final dispositions and targeted successor source review. No ratification of B, new outbox exception, numerical limits or reduced scope by this record. All 21 findings remain proposed/open; 236 actual cases and 19 external probes NOT_RUN; 949 original candidate identities, 236 active and five retired IDs, historical reports and AC findings retained. Independent acceptance, Q2/Q3/Q4, AC-F014, CR-02/CFW13 and Q5 freeze remain separately gated.
