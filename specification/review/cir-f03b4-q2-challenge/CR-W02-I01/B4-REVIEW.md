# CR-W02-I01-B4 — Integrated qualification review

**Date:** 2026-12-04
**Disposition:** BOUNDED_AUTHOR_INTEGRATED_REVIEW_COMPLETE; B4_ADMISSION_OPEN_PENDING_WITNESS_REPAIR. Two reproducible design-witness adequacy findings. No production-provider defect established, no new source-contract change, no independent acceptance, no Q1/Q2/Q3/Q4 closure or freeze. Proposed findings and next step require owner disposition.

## Exact inputs and custody

- Owner direction CR-W02-P01/P02: 7145d8e9bb1d056d956bf5dd93d45c118844153e.
- B2: 2298e56749afba55dc6d03912abb9824a883cace, whole tree 526dec2920ae483d1501a13ce1c6961e59165b8a.
- B3: c0dcea3503ff94cc46f4b7f925f4a5404856c1e8, whole tree 7a487d6f96f66c763aead4db4ecbaf3bcb6f98e5. Guarded branch spec/cir-f01a-profile-reconciliation resolved to that exact B3 commit at review.
- Complete recursive Git-tree comparison: B2 468 files, B3 493 files; 467 identical, one existing workflow changed, 25 files added, no deletion. Both trees untruncated. The normative draft.20 subtree remains exactly d9a0e10e742a61c95f75fd032419871bef768380. Root contract remains historical; do not activate the successor by this review.
- [Successor CI](https://github.com/ThorFuchs/Circle-Delivery-API/actions/runs/47389704111): both successor-design and successor-source-review jobs and all returned steps successful; the existing 30-suite staging/execution and evidence-preservation steps succeeded. [Local smoke CI](https://github.com/ThorFuchs/Circle-Delivery-API/actions/runs/47389704135) and [protocol/fixture CI](https://github.com/ThorFuchs/Circle-Delivery-API/actions/runs/47389704152) successful on the same head. Prior B3 detailed return records 30/30 suites (4 replaced, 8 migrated, 18 retained), 62/62 source/schema, 121/121 B2, 81/81 snapshots and 386/386 Git identity checks; the prior 28/30 first-run result remains historical. This review reread CI job metadata, not every archived log/artifact byte.
- Exact successor qualification-status.json readback: 236 actual cases all NOT_RUN, five retired IDs, 19 external probes NOT_RUN; independent acceptance OPEN, Q1 OPEN_SUCCESSOR_HARNESS, Q2/Q3/Q4 OPEN, Q5 GATED, CR-02/CFW13 BLOCKED. The B2-bound source's design inventory remains its pre-B3 status; B3 execution is a separately bound report, not a rewrite of the source candidate. Preserve all 30 suite IDs, 949 historical candidates, 121 author dispositions, 14 AC findings and 21 original Track A findings. SCR14 draft.19 remains immutable Track B input.
- Read [owner decision](../CR-W02-OWNER-DECISION.md), [impact baseline](IMPACT-AND-INTEGRATION.md), [B2 review](B2-REVIEW.md), [B3 harness scope](harness/README.md), draft.20 BR and RT, relevant resource/wire/auth/retention/incident/operational models and validators, and the Track A register. Bounded cross-profile review, not exhaustive atomic disposition of all obligations or 30 suite implementations.

## 1. Architecture and arithmetic

The minimal trusted-platform direction remains appropriate within its explicitly ratified fault model. Ordinary authenticated operations retain distinct proof/operation transactions and qualified output boundaries. No new external current-cut authority, distributed ticket service, provider recovery protocol, new wire endpoint, global identity or extra application persistence service is justified by this review.

Checked the two B3 boundary corrections independently with exact integer arithmetic: MAX_SAFE_INTEGER = 9007199254740991; 48 * (187649984473769 + 1) = 9007199254740960 is representable; increasing the control rate by one gives 9007199254741008 and must be rejected. Daily combined bound: 8 * 1125899906842623 = 9007199254740984; the next value gives 9007199254740992 and must be rejected. These are arithmetic boundaries, NOT feasible provider throughput. R minimum 86461 and maximum 7776000 preserve the strict first-admission/future-skew inequality; an accepted ID cannot become fresh again on ordinary expiry. The actual clock, representable timestamp horizons, state consistency, and physical resource envelope must independently qualify.

## 2. New witness adequacy findings

### B4-F01 — Qualification loss must irreversibly invalidate an old continuation

Classification: DESIGN_WITNESS_GAP, proposed blocking for B4 admission. Source: draft.20 BR §§2/4, AP §15 as reconciled in B2; B014/B015/H009. Reviewed incident-policy.mjs Git blob 5219280fb02f753fe904fcaaf6f4464d178ddf50 and validate-operation-once.mjs blob 4f07558ad6371fbe28415dcac101eacba612b37a.

requestFlow checks current qualification at admission, operation begin/finish and publication. The existing negative witness denies publication while the boolean is false, and then prevents reuse of the consumed token. It does not cover loss followed by regained qualification between two calls without a call observing the false value. With the B3 synthetic boolean adapter, the old continuation publishes after a loss/requalification in all three gaps: before begin, before finish, before publish. An epoch-bound adapter experiment denies all three at the next cut. This does not claim that a real qualified adapter necessarily has the defect; it shows that the current witness does not establish the necessary adapter/execution-identity contract.

Minimal repair: explicitly bind a continuation to its non-revivable qualified execution lifetime, including incident/clock/deployment loss. Drain/revoke or abandon on loss before fresh execution can serve; use the existing volatile lifetime/execution identity, not a new persistent distributed authority. Add six paired positive/negative cut witnesses (three interruption positions, old execution denied and freshly admitted proof on a qualified fresh execution permitted). Keep already authorized in-flight transmission distinct from a new publication authorization. Proof remains consumed, no guessed operation outcome, exact retry only under fresh proof. I01-C must qualify actual runtime fencing and output boundary. No claim to detect silent whole-domain rollback.

### B4-F02 — SQL witness must bind the admitted proof to the actual operation

Classification: DESIGN_WITNESS_GAP, proposed blocking for B4 admission. Source: AP §15, BR §2, RT §3; B014/H009 and immutable predecessor/retry boundary. Reviewed validate-operational-sql.py Git blob 51ae52f167292a887260b64fe9a10ec84f0301ff.

The SQL lab stores (scope, proof, binding) and checks the caller-supplied symbolic binding on execute, but the separately supplied record tuple selects mutation versus snapshot and its bytes/ID/predecessor. A snapshot grant with binding 'snapshot' and an unexpected record tuple is accepted as an Append; the actual SQLite head advances from 0 to 1 and the unexpected row is durably present. The original five-offer SQL checks still pass. This is a lab-oracle binding gap, not an actual HTTP-auth or SQLite transaction defect.

Minimal repair: capture a typed immutable operation and exact request inputs at admission, derive execution from it or compare actual operation/ID/predecessor/payload against it within the existing one-use transaction model. Snapshot-to-Append and Append-to-snapshot must deny; changed ID, predecessor, bytes must deny even if the symbolic label is unchanged. Check no head/row mutation, no proof refund, no token reuse, and fresh exact retry after lost acknowledgment remains eligible. Do not invent a production signature implementation in the lab.

### Reproduction

Run from the exact B3/B4 checkout: python3 specification/review/cir-f03b4-q2-challenge/CR-W02-I01/reproduce-b4-findings.py

The companion script pins both reviewed source Git blob hashes and runs the historical counterexamples (not a certification suite or successful security test). Executed locally against byte-exact copies, Node 22.16.0 and Python 3.13.5. F01: three boolean-adapter publications and three epoch-bound denials; F02: ('accepted', 1), durable head 1 and row ('unexpected', b'different body'). The B3 five-offer SQLite baseline also reran successfully. Do not rewrite these negative observations on repair.

## 3. Integrated challenge disposition (not independent acceptance)

| Original W02 finding | B4 bounded disposition | Remaining evidence |
|---|---|---|
| MCR-IR01-003 — Discovery/fleet compatibility | Stable selected offer and origin invariant are retained in source and model; no new wire field justified. | Mixed deployments/stale instances, rollback and compatible configuration across actual protected calls: I01-C. F01 applies. |
| CDA-IR04-M02 — Trustworthy UTC | Explicit fail-closed, serialized time, nondecreasing durable watermark, configured expiry. | Approved clock assurance profile and measured uncertainty, forward jumps and restoration, exact expiry and closure boundaries: I01-C; no tolerance silently selected. |
| CDA-IR04-R01 — Independent authority/fencing feasibility | P01 explicitly supersedes the former independent authority mechanism within narrowed fault scope; B2/B3 preserve proof and operation cuts. F01/F02 show two witness gaps. | Actual deployment privilege, stale execution, lost acknowledgments, physical/current-state durability and namespace custody: I01-C. Unflagged whole-domain rollback remains excluded, not detected. |

Do not close original findings in findings.json. W01 and W03–W08 remain separate, especially prepared MLS attempt semantics, stable applicability/evidence binding and AC-F014, native carrier and Push, and actual MLS engine. Cross-model Track B and independent human review are open. No publication-rights claim.

## 4. I01-C entry contract and next action

Five retained SQLite suite paths are single legacy-sized configured-offer regressions; the new operational SQL lab exercises five R values but not the complete configurable schema or distributed runtime. Full configured production schema, proof/rate quotas, record/row/byte/namespace admission, actual storage pressure (including SQLITE_FULL), bounded prefix expiry, alarms and cleanup, clock assurance, raw authenticated ingress, native durable output and compatible rollout/restore permissions remain I01-C evidence. The 1 GB example is not a qualified load or commercial setting. Two-app actual MLS/formation Pull-only vertical slice remains I01-D. No deployment, credentials, positive capability, production enablement, release, root promotion or freeze.

**Proposed next step: I01-B4-R1**, two minimal repairs in the existing isolated overlay, not a new conformance framework. Retain the historical reproducer as exact B3 evidence; add repaired negative/positive witnesses to the existing suites, rerun all 30 IDs against unchanged B2 subtree, preserve exact CI evidence and obtain a new bounded integrated readback. No change to normative draft.20 is presently proposed. I01-B4 design admission remains open pending those repairs and owner decision; I01-C implementation/qualification remains separately gated. No actual case or external probe promoted.
