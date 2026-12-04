# SCR14 — Independent semantic review preparation

**State:** prepared static source-review material; no independent reviewer appointed or accepted by this artifact, and no independent verdict recorded.

## Purpose and exact input

SCR14 turns the existing bounded source/structured review inventory into a finite set of substantive review packages. The current root draft.19 sources are the candidate; older materialized editions, historical findings and prior reports keep their original provenance. Every package is generated from the same publication bundle as the obligation ledger. Its checkout commit, source tree, publication-evidence digest and exact source hashes must match the candidate under review. A pull-request merge checkout is acceptable only after its tree is confirmed equal to the intended candidate tree and its parent relationship is verified. Record the candidate commit and actual checkout separately.

The CI artifact `cda-obligation-traceability` contains `scr14-independent-review-packages.json`, `scr14-findings-register.json`, `scr14-review.json`, work-package progress and the original ledger/identity/gap material. Verify `SHA256SUMS`, publication source hashes and exact candidate identity before assigning a package. Any source change requires a new bound package and explicit review of what it invalidates; a prior decision does not silently transfer to a changed input.

## Review scope

The scope table below partitions the 21 inventoried source documents and ten structured inputs. All current work-package IDs and unit IDs are assigned exactly once. Cross-scope candidate, case, shared-identity, relation and gap references may overlap because their semantics compose; they are references, not additional inventory units. Scope dependencies identify required cross-review coordination, not a serial scheduling prerequisite. Specialist readings can proceed concurrently; cross-scope reconciliation is a separate final step.

| Scope | Primary review responsibility |
|---|---|
| IR-01 | Core contract, HTTP wire and public discovery |
| IR-02 | Scoped authentication, key lifecycle and admission resources |
| IR-03 | Formation, trust binding and local transfer admission |
| IR-04 | Delivery lifecycle, retention and current authority |
| IR-05 | MLS engine, ordered client state and native qualification |
| IR-06 | Optional Push protection, native mapping and isolation |
| IR-07 | Conformance, case adequacy and semantic identity |
| IR-08 | Security composition, governance and publication authority |

## What each reviewer must return

The review coordinator must obtain an explicitly authorized independent reviewer with suitable expertise and establish actual independence outside these generated files. Neither a different assistant execution nor a name or key in an artifact proves independent judgment. Reviewers receive the exact bound sources and historical decisions, rather than only the author conclusions.

Each return must identify the reviewer and their authorized scope, exact candidate commit/tree, package digest, source digests and every assigned work-package ID. For each package, record the examination performed, the material source passages, reasoning, unresolved questions and proposed disposition. Merely ticking every unit or confirming a digest is insufficient. Report findings with stable IDs, severity, exact source evidence and the acceptance gate they block. An unreviewed unit or unresolved mandatory conflict stays open.

The semantic review must establish the atomic obligations, conditions, exceptions, actors and normative/informative classification in the full assigned source, including text or schema interactions not represented among the 949 curated candidates. Explain any proposed new obligation or split/merge through a source-bound mapping that preserves historical identities; do not treat line counts or existing IDs as a canonical requirement count. Assess shared-nucleus equivalence proposals and directed non-equivalence relations explicitly, including each member's residual conditions. Keep the 14 candidate groups, 40 relations, four known gap witness plans and prior case-audit records traceable until a reasoned decision is accepted. These existing records are a starting inventory, not a claim that no further gap exists.

For case adequacy, assess the complete expected behavior and applicable negative, concurrency, boundary and cross-profile conditions. A candidate-to-case link, a case title, a passing model or a structural assertion does not establish full coverage or actual case execution. Preserve all 236 active and five retired identities. Review the current 29-case REQ-MLS assignment and relevant native/formation/engine scopes using F023; retain the distinct FORM and CFW witness plans and the CR-02/CFW13 exclusion.

The final return must distinguish a source-consistency judgment, a coverage/identity judgment, an unresolved security or feasibility question, and actual implementation evidence. An authorized review decision can only apply to the explicitly examined scope. Record dissent, missing evidence and limitations. The coordinator reconciles overlapping conclusions, requires an explicit response to every blocking finding and produces an exact-input acceptance proposal for the owner. None of those acceptances is prefilled by SCR14.

## Separate actual execution evidence

These are static semantic work packages. They are not executor statements, reviewer signatures or deployable-target evidence under [AC-05 review evidence](../review-evidence.md). That separate contract requires actual implementation/build/configuration/target binding, applicable case cells, actual evidence, independently obtained trust context and distinct authorized executor/reviewer keys. No such deployment, key assignment or actual PASS is created by SCR14. All 236 actual cases and 19 external probes retain NOT_RUN. The publication and design CI establish their recorded technical scope only.

## Finite completion route

1. Assign the generated scopes and exact input to authorized independent reviewers; declare all unanswered questions and evidence limitations at intake.
2. Obtain the bounded specialist returns for every assigned work package and the explicit identity/coverage/gap dispositions. Escalate a new material protocol choice for owner decision instead of selecting it silently.
3. Reconcile cross-scope decisions and produce one Q2 acceptance proposal that identifies the accepted semantic inventory, residual obligations, case adequacy, historical migrations and all remaining blockers. Preserve failed or incomplete returns.
4. Evaluate the separate Q3 security and Q4 implementability gates using the required independent and actual evidence; Q2 source acceptance alone does not close either gate.
5. Consider Q5 only after the required gates and mandatory conflicts have explicit dispositions. Publication rights, licensing/editor attribution and AC-F014 traceability require separate documented decisions. Freeze remains a separate owner authorization for an exact admitted source tree.

All fourteen original AC findings remain open until their own closure criteria are satisfied. SCR-F004 and SCR-F005 remain source-consistent execution-open; the 22 owner-ratified wording findings settle their recorded wording choices, not independent evidence. CR-02/CFW13 remains separately blocked. This procedure grants no merge, SDK/provider implementation, deployment, external standards publication or release authority.
