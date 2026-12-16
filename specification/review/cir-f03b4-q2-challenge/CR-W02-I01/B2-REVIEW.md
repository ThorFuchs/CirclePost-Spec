# CR-W02-I01-B2 — Historical obligation reconciliation

**Date:** 2026-12-04
**Status:** Bounded author source reconciliation performed; every original B1 changed quote and both additional touched quote identities has a proposed disposition. Independent semantic acceptance, full atomic decomposition, current case adequacy and actual conformance remain OPEN. This is not a new normative profile or a freeze.

## Bound inputs and conservation

- Ratified architecture: CR-W02-P01/P02 at 7145d8e9bb1d056d956bf5dd93d45c118844153e.
- Historical publication/ledger baseline: e25df68cc79bd21aba9b4ee95c71f3366aa18276; publication archive 15856559376 SHA-256 8c5cfc2c644eb2c0d0fbcd2b5314b125f092adf23b1ae612a5c1d5c83abc8a78; traceability archive 15858236916 SHA-256 b6f46764223b42fe8f6816282a055fefbdc3976ee28569f5c6d1c492fab0192d.
- B1 candidate 676606b11a054bca0d12b9677bf4fc4cdb464620, whole repository tree 13cdaa078249df9fa815223c925d11cc355b291d, isolated subtree e6e4b1358943e58dce8b2d750ed9834830c27677. CI 47379213749 / 47379213713 / 47379213595 completed successfully. B1 migration archive 15862926784 SHA-256 12fd0ad7c90091f557a0b926defb952a5f5c412432016501db00adc2159ee131; its obligation-migration-queue.json SHA-256 3035694c07f22bd5cfaf935fa76ed530fcc14c56cb928eea3c6c057917225677. Verified archive checksums/CRC and exact equality of the local queue with CI. Verified all 949 prior current source hashes, byte slices and candidate occurrence counts against ledger and actual isolated source tree.
- B2 proposed successor subtree d9a0e10e742a61c95f75fd032419871bef768380. Nine exact Markdown source changes; 20 narrow text replacements. No manifest, OpenAPI, wire shape, runtime, old source, old ledger or case-ID changes. Preserve original SCR14 7347b56936b9cdb1ce659cc2d55d05d6521e6974 for blind Track B.
- [B2-DISPOSITIONS.psv](B2-DISPOSITIONS.psv) Git blob 13fa85603519b23d8ee4327b5d4adf28ad0b0842, SHA-256 150f6df9ec6fe6b854cb511449fbf18804d54bee64e5b4270e514f72c1aceeac. Each line is ID suffix (prefix CDA-OBL-), classification, current source line references, individual reasoning, delimited by vertical bars. Paths are relative to draft.20: CORE = specification/CDA-0001-circle-delivery-api.md; all other source keys are the unique CDA-{key}-001 Markdown profiles. The exact B2 subtree binds all line locations. Prior IDs, currentSource byte ranges, original requirement and prior case links are in the immutable historical ledger and B1 queue. No identity merge or deletion.

| Disposition | Count |
|---|---:|
| PRESERVED | 32 |
| PRESERVED_CLARIFIED | 16 |
| PARAMETERIZED | 15 |
| MECHANISM_REPLACED | 32 |
| MECHANISM_REMOVED | 12 |
| DEFERRED_HISTORICAL_RECOVERY | 9 |
| FAULT_SCOPE_NARROWED | 5 |
| Total | 121 |

Of these, 119 are exactly the original B1 changed quote IDs. PT-057 and CORE-006 were newly touched by B2 corrections and reviewed individually; new structural routing is 49 unchanged source, 779 exact relocated quotes, 121 changed quotes with explicit author disposition. The 828 unchanged/exact entries are not thereby independently reviewed. 236 active cases, 5 retired IDs, 30 historical suite IDs, 14 AC findings and all 21 Codex challenge findings remain traceable. Every B2 row has authorReview=PROPOSED_SOURCE_DISPOSITION, independentReview=OPEN, caseAdequacy=OPEN, actualEvidence=NOT_RUN. No canonical semantic requirement count claimed.

## Corrections that matter

1. **One admission, one operation.** AP §15 explicitly binds each admitted proof to at most one protected operation or read snapshot in its qualified execution; a replacement execution after abandonment/restart cannot reuse it. Fresh permitted retry uses fresh proof admission, immutable bytes/ID/predecessor. First provision's combined cut remains distinct. No external ticket service or persistent new global history. BR §§2/4 preserve stale output denial and no invented noncommit. A legitimate already authorized in-flight snapshot or hint may arrive after later state change. This residual from BR-058/063/066 matters even with native local transactions.
2. **Real fail-stop vs historical recovery.** BR makes quarantine operational, not a lifecycle state; no fabricated abort/Leave/receipt, public recovery/reset, guessed state/counters/floor or reused ID. Known/suspected uncertainty is not cured by a timestamp/head/stale bookmark alone. Confirm obsolete executions drained/revoked before administrative reconciliation. Undetected whole-domain rollback remains the explicit ratified excluded fault, not a safety pass.
3. **Privacy and retention housekeeping.** Restore sensitive export and residual-copy disclosure wording; bound scan/transaction work, monitor overdue cleanup, no promise of exact callback timing. Logical expiry independent of physical copies. No external authority mechanism reintroduced.
4. **Minimal admission.** RL explicitly refuses new allocation if either live/permanent slot cannot fit; no oversubscribed counts or orphan accepted Circle on failure/restart; keep uncertain custody and minimal coordinator data. Full empty-Circle payload reservation remains removed; actual headroom and per-Append accounting still qualified.
5. **Remove remaining old-contract wording.** Core uses qualified current state/execution rather than recovery authority, RT refers to R, the AC02/03/05 historical fixed-window references identify supersession, and PT explicitly excludes destructive same-Circle recovery, retains disabled-root and native credential restrictions, requires fresh registration in a fresh Circle. These are author-proposed successor corrections preserving ratified direction, not extra product features.

The B1 text was not entirely adequate; these corrections deliberately add back small residual clauses. Same 12 operations/15 schemas and case inventory. Local exact-source preflight on the new subtree: 62/62 source/schema checks, 21 complete documents, 81 published source snapshots, 30 modified case expectations (unchanged from B1), 66,234 -> 60,578 words (-8.54%); no actual provider/MLS execution. The local preflight publication used a synthetic local Git commit with this exact subtree; hosted CI must establish actual branch checkout binding. No report of a completed successor conformance harness.

## I01-B3 — Minimal witness migration (next)

Migrate the existing 30 design suite identities in a single successor harness, not a parallel general certification framework. Preserve actual NOT_RUN and history; no pass from old draft.19. First qualify bounded deterministic offer/time/resource semantics, then native local transaction/incident witnesses, then unchanged crypto/formation/wire checks only with exact source applicability and successor execution. The local workerd lab is useful design evidence but lacks actual HTTP proof/MLS, clocks/alarms, permissions, raw ingress and full namespace custody.

In particular B014/H009: one admitted proof cannot authorize two operations/snapshots (including internal duplicate execution/restart and fresh valid retry); maintain distinct proof and mutation cuts. B015/B002/B010: known uncertain commit, abandoned continuation, stale output and lost reply, no cached grant/no guessed state; test legitimate exact receipt and previously authorized in-flight snapshot separately. B001/T010: no sensitive exports/logs; residual copy disclosures. B016/R003/R010: bounded atomic prefix/expiry independent of delayed alarm, overdue cleanup monitoring. Q010/B008/F004: live/permanent slot exhaustion, first proof/slot/state cut, uncertain reservation, no orphan/oversubscription, no old namespace reset or member linkage. PT/B009: old disabled root or historical image cannot resume Push, fresh formation does not transfer subscription. R001/R002/R005/Q001/Q003/Q005/Q006/Q007/Q009: configured R/rates/caps, strict R>86460, correct derived bounds, exact arithmetic and no early eviction. Existing independent case-applicability issue CR-W03 remains open; these witness proposals do not make a case PASS.

P01/P02 ratified; B2 dispositions are bounded author review, not independent review or final owner acceptance of every obligation. I01-B3 harness migration and integrated B4 review remain OPEN. All 236 actual cases and 19 external probes NOT_RUN; Q2/Q3/Q4/AC-F014/publication rights, CR-02/CFW13 and Q5 freeze remain open. No merge, release, production credentials or deployment.
