# CIR-F03B-2 — Formation state and progress

**Date:** 2026-12-03  
**Status:** Five integrated correction candidates, review-ready; not independently closed or owner-ratified in this wave.  
**Input:** `fcf622cf8b33e5a6781ce64219695233f53487b8` / `a6b5b0618fc5e55f44a8ef51ffce05a2f47e6091`.  
**Owner ratification:** [F03B-1 OWNER-RATIFICATION.json](../cir-f03b1/OWNER-RATIFICATION.json), exact ratified candidate `e8d0e4622286c64d08ad80288e66385949634d64`.  
**Scope:** F03A-04, 05, 06, 07, 09. Existing root draft.18 and both unmerged PRs remain unchanged except review-branch commits. No freeze, deployment, SDK implementation or product claim.

## 1. Design decisions

| Finding | Integrated correction | Review boundary |
|---|---|---|
| F03A-04 | Separate local phase, sticky stop, monotone exposure flags RExp/PExp/AExp/U and authoritative provider observations. Safe discard only when none could have escaped and continuity is certain; otherwise retain minimal protected custody or explicitly discard with loss-of-reconciliation warning. E+300 is not active-member expiry. | Actual nonrollback persistence, crash cuts and user-controlled custody evidence open. |
| F03A-05 | Noncreator with durable G03 may attempt its own activation before observing provision. Creator first obtains matching provision result. Exact body retries use fresh HTTP proofs, nondisclosing errors, bounded foreground scheduler and persistent next-not-before. | No guaranteed progress. Actual provider/native rendezvous, timing, proof and race evidence open. |
| F03A-06 | Advisory abort only from immutable bound signer in exact attempt/scope; prebinding decline local, no relay, explicit current/historical context and time rules; unknown authenticated context halts without adoption. No automatic provider abort or Leave. Active abort error requires exact stored commitment match. | Actual signature/HPKE and phase-authority adversarial evidence open. |
| F03A-07 | One signed revision-1 offer per noncreator per finalization; no renewal in same attempt. Exact retries, durable complete selection lock and consume-intent; no uncertain one-use reuse or second group. | Availability trade-off: expiry or unusable/uncertain package requires fresh formation. Genuine engine/storage evidence open. |
| F03A-09 | Envelope and semantic identities, exact cached response after phase advance only while eligible, no repeat mutation, finite accepted-ID budget, no insecure rewrap/reset. | Actual persistent response custody, resource and re-signed/re-encrypted negatives open. |

[Formation profile](../cir-f02c/edition/specification/profiles/CDA-FP-001-circle-formation.md) is the authoritative integrated candidate text; [semantic index](../cir-f02c/edition/protocol/formation/wire-admission-contract.json) maps it to unchanged local schema shapes. Core, MLS, AP authorization, security model and case catalogue are reconciled. The current schema's broader revision integer shape is not semantic authorization for revision 2–32 in an offer.

## 2. Bounded progress

- 64 total pre-E provision/activation attempts per local formation, at most 12 in an episode; persist counts and next-not-before, no restart reset.
- After E only previously exposed exact operations may be reconciled with eligible current proof, explicitly user-requested, at most eight attempts per episode. No fresh confirmation after E and no automatic polling or Leave.
- The accepted-ID ceiling stays 1024; exact eligible duplicates do not consume new slots or repeat mutation. Rewrap only authorized readiness relay preserving the original signed statement. Deadline and phase checks remain mandatory.

These numbers, single-offer no-renewal and narrowing prebinding abort are proposed engineering choices, not previous owner decisions. They do not prove adequate native usability. No server status operation, new state, mailbox or administrator.

## 3. Executed review models

Run `node check.mjs` and `node edge-check.mjs` and compare JSON to the respective checked result files. The two JavaScript functions were executed directly in the review environment, not claimed as Node CI execution. Their exact emitted source and results are stored.

| Base group | Expected observations matched |
|---|---:|
| Exposure/custody partition and local outcomes | 28 |
| Serialized provider race model | 7 |
| Activation rendezvous and retry scheduling | 26 |
| Advisory abort authority | 18 |
| Offer/selection one-use model | 15 |
| Replay and duplicate response model | 14 |
| Additional unknown context, correlated responses, persisted deadlines, active abort scope | 26 |
| **Total** | **134** |

[Base source](check.mjs) · [Base result](result.json) · [Edge source](edge-check.mjs) · [Edge result](edge-result.json). These directed examples and exhaustive four-bit exposure partition abstract authenticated inputs, provider transitions, state locks and clocks. They do not execute real HTTP, persistence, cryptography, MLS engine, HPKE, native platforms or actual conformance cases. The models are neither a complete formal state machine nor independent security verification.

## 4. Conservation and next gate

All 236 CDA case IDs, 5 retired IDs, 30 design-suite identities, 28 FORM and 32 CFW remain conserved. Twelve existing expectations were refined in this wave; 28 unique existing IDs differ from original draft.18 after the correction waves. The catalogue and manifest matched for all 236 cases. All actual case statuses remain NOT_RUN. The candidate OpenAPI and both formation schema libraries are byte-identical to F03B-1; no new REST operation or schema. The original F03A ledger and exact F03B-1 ratification are preserved.

[Dispositions](dispositions.json) record 3 owner-ratified designs, 5 new correction-ready findings, 4 untouched open findings, zero independently closed. Next F03B-3 addresses F03A-08, 10, 12 (readiness assurance, transport UX, recovery scope); F03B-4 addresses 11 (effective edition/harness and publication qualification). Independent crypto/security, real native/provider/MLS, full schema/CI/publication and explicit freeze remain gated.
