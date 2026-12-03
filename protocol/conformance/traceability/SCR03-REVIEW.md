# Q2-SCR-03 — Remaining Contract Composition

**Status:** focused author semantic review and owner-ratified clarification integration candidate; NOT global semantic closure or independent acceptance.  
**Input:** 236ee8874c87f76983a3513fe5c88090e1b89b95 / 7935362b726035e01e1bfcc853e68b03e8b89736 (SCR-02-R1).  
**Authorization:** owner explicitly ratified SCR-F006/F007 and requested SCR-03.

## 1. Owner decision and exact migration

The [owner ratification](../../../specification/review/cir-f03b4-q2-scr02/OWNER-RATIFICATION.json) preserves the exact statement, reviewed commit/tree, SCR02 policy digest, accepted proposed texts and explicit source migration. F006 replaces the inactive-reader sentence in CL §3 with the approved before/at/after-C rule. F007 inserts the complete approved never-reserved proof rule verbatim in FP §6.1, joins the existing atomic provisioning clause with the editorial connector "On eligible first provisioning, " and replaces the conflicting blanket unauthorized-caller denial with an explicit reference to the approved AP §§15–16 decision. No other normative text, operation, schema, error code, lifetime, case ID/expectation or provider implementation is changed.

The generator reverses exactly these three replacement spans in two documents, verifies the full old and new SHA-256 values, and independently reconstructs the earlier SCR01 migration from that intermediate view. The earlier owner record, both review policies, all nine seed shards and 949 original obligation records remain immutable. SCR02 review and its binding TSV use the reconstructed SCR02 normative source view; currentBindings and the SCR03 binding TSV use the current sources. The historical T5 identity-index retains original references. In this migration 784 unaffected bindings stay identical, 164 unchanged quotes rebind and one exact quote (CL-018) is replaced. FP's two text changes do not replace any existing quoted candidate, but all 116 FP candidates receive current source bindings and the exact ratified edit record remains inspectable. Cumulative original-to-current dispositions: 643 unchanged, 302 rebound unchanged quote, four replaced quote. These are source bindings, not a proof of complete semantic review. No prior proposal or ratification is silently extended.

## 2. Focused review scope and results

[SCR03 dispositions](scr03-dispositions.json) record 35 source-bound cross-contract composition rows (Delivery, Retention, MLS, Recovery, Resources, Push, Evidence, Wire), nine structured wire-value comparisons, and 22 candidate HTTP outcome witnesses. Each applicable row links existing case IDs and exact source excerpts. Review findings are author-side; all actual evidence remains NOT_RUN and independent review PENDING. The generator checks exact inventories, references, wire outcome membership and the historical/current migration. Arithmetic and policy examples are design-only observations; no actual Provider, MLS, native, clock, evidence package or external service is executed by those examples.

### Contract composition

| Area | Focused interpretation | Remaining witness |
|---|---|---|
| Delivery | Eligibility/closure and authority, expiry, retained-id classification, absent-ID freshness, exact predecessor and new-only admission; durable result plus independent finalization | Actual concurrent transactions, proof and quota cuts; mixed max-head precedence F008 |
| Retention / wire | Exact logical expiry distinct from physical deletion; atomic prefix/floor/counters; ahead cursor before addition; longest contiguous page bounded by raw bytes and response size | Real parser, storage, clock, maintenance and residual copies |
| MLS | Provider opacity; exact signed predecessor/AAD; local verified cursor, own echo or durably verified losing slot, no blind re-protection or reuse; cancellation not recall | Actual native engine, storage, crash, interoperability and compromised/equivocating endpoint limits |
| Recovery | Independent current-cut authority, actual execution fence, exclusive ticket, exact local binding, independent finalization and one-time publication; unresolved ticket quarantines | Actual independent failure domains, stale continuation and cross-store cut qualification |
| Resources | Independent UTC-minute proof lanes, separate atomic new-message allowance; exact live nonce envelope and maximum of combined quota delays | Physical resource, clock, overload and concurrent capacity qualification |
| Push | Fresh generation on each PUT, rewrap CAS preserving generation, finalized current dispatch admission, exact typed invalidation and APNs clock threshold; Pull independent of optional hint | Actual crypto/native/transport/storage and shared-authority failure isolation F009 |
| Evidence | Technical transport facts are not human receipt; runner case IDs vs reviewed scoped cells; no model promotion or signature-as-truth claim | Actual reviewer independence, scope/case adequacy and package custody; F010 |

Do not mistake these selected 35 composition rows and nine values for a complete source, structured schema or case audit. The 22 outcome plans are candidate expectations; they deliberately do not decide the combined exhausted-sequence and quota branch before owner review. No new actual case ID is allocated.

## 3. New findings requiring owner review

- **SCR-F008 — Error precedence at maximum head.** Appendix G mandates generic 503 for new Append at maximum assignable head; RL §4 specifies 429 when daily/retained allowance is exhausted. Their simultaneous case needs explicit precedence. Proposed: after existing closure, logical retention, retained-id classification, absent-ID freshness and exact predecessor checks, new-only sequence exhaustion takes precedence over new-message quota checks, with no new-message effects and no Retry-After promise for permanent exhaustion. Retained exact retry and earlier rejection branches unchanged. Actual combined-case witness not executed.
- **SCR-F009 — Optional Push failure versus shared authority uncertainty.** PT §4's Core-functional statement is qualified by BR shared current-cut/fencing rules. Isolated optional failure must not roll back accepted Append or block an otherwise qualified Core. Uncertainty in shared authoritative state must quarantine the affected scope, including when arising during a Push mutation. Do not bypass the common gate. Actual fault boundaries remain open.
- **SCR-F010 — Case ID versus case/scope cell cardinality.** CF §1's exactly-once case ID rule belongs to design/portable runner reports. Independently reviewed package requires exactly one row per required (caseID, scope) cell, including selected platform × mode combinations, explicit NOT_RUN/NOT_SELECTED. Never collapse scope multiplicity or infer PASS for nonselected scope. Exact proposed wording, source excerpts and witness designs in the policy.

F008–F010 are proposed clarifications only; not owner-ratified, not integrated into normative sources, and not passed cases. F004/F005 retain source-consistent execution-open dispositions. F001–F003 and F006/F007 are the five owner-ratified clarifications integrated to date.

## 4. Closure boundary

All 236 actual cases remain NOT_RUN; certification NONE; CR-02/CFW13 blocked. The remaining review includes full semantic source/structured disposition, canonical alias/overlap and standalone candidate review, exact adequacy of all original case associations, independent security/crypto and implementation feasibility, and publication rights. AC-F014 OPEN. SCR-03 is a focused tranche, not Q2 closure. No freeze, merge, SDK implementation, provider enablement, release or deployment.