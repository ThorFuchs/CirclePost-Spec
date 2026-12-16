# CIR-F03B-4-Q2 — Normative consistency and editorial closure candidate

**Date:** 2026-12-03  
**Status:** EDITORIAL_CORRECTIONS_REVIEW_READY; successor CI and full obligation-level mapping remain gated. Not an independent security review, freeze or product conformance.  
**Input:** 92d6b9ce9272d32b47acaba267c03af9f63638a9 / c8810eb60f2ebf7b2cf2775e1702a53b98d0bf84; [Q1 owner decision](../cir-f03b4-q1/OWNER-RATIFICATION.json). The F03B-4 integration receipt and Q1 evidence bind their original trees, not the new editorial tree.

## Findings and dispositions

| ID | Area | Correction and review boundary |
|---|---|---|
| Q2-01 | Authority and status | Current qualification table in REVIEW-GATES; mark F02C and sprint-at-creation states historical. Source authority stays root draft.19, not the materialized historical edition. Qualification status, publication metadata, README and OI status agree; no OI or independent finding closed. |
| Q2-02 | Formation profile header | Reflect actual F03B-1/2/3 owner ratifications and Q1 technical integration; no changed formation predicate. Governance wave Q1/Q2 distinct from QR pairing messages. |
| Q2-03 | Roster crosswalk | CFW03 previously said five members were blocked by the old limit. Align with CDA-0001/CDA-FP/CDA-MLS/CDA-RL 2–8 membership; CFW03 remains NOT_RUN and retains multi-peer native evidence requirement. |
| Q2-04 | Error catalogue | Draft.18 header corrected; reserved unknown-key diagnostic remains prohibited. Client guidance for inactive key, context conflict, active-only abort report, matching abort and first-provision expiry now points to existing CDA-FP §§5.5, 6.2.1, 6.3 and CDA-KL. No new status/code, proof class, route, field or state transition. |
| Q2-05 | Core formation gate | CDA-0001 §4.3 explicitly restates existing CDA-FP §5.5 conjunctive local payload gate (G03, matching active observation, AExp, no stop/conflict/uncertain continuity/closure); active-only error is not sufficient. No new normative predicate; reviewed clarification. |
| Q2-06 | Conformance evidence inventory | Correct current client/MLS count 29 and design suite count 30; historical inventories explicitly dated. Correct stale fixture/shape and publication pending statements; no model promotion. |
| Q2-07 | Structural traceability | Independently read the downloaded Q1 publication bundle, verified all 128 source hashes, compared 12 operations/142 response status-media-schema entries with OpenAPI, 34 wire error status-code pairs with catalogue (one additional reserved legacy diagnostic), all 17 numeric resource limits against Core/Push fixtures, 236 catalogue IDs/titles/expectations against manifest, exact case partition of 14 families, 41 family anchors, 28 FORM and 32 CFW IDs. These checks cover projections, not all behavioral semantics. Added reproducible publication-validator checks to repeat the structural audit on the successor. |
| Q2-08 | Obligation-level coverage | OPEN: requirement-family links are not individual obligation-to-evidence mapping. AC-F014 remains open (including publication rights). Need manual semantic obligation decomposition, negative/race cases and independent review; do not equate complete case inventory with complete obligation coverage. |

## Targeted cross-profile review matrix

| Profile | Cross-check and disposition |
|---|---|
| AP / KL | Core §5 and FP §6: initial/current key roles, rotation and historical proof rules, no automatic recovery; error guidance clarified; actual ingress/crypto review open. |
| FP / MLS | Core §§2/4, RL and local semantic index: singleton async profile, 2–8 Members, fixed finalization/epoch 1, exact selection/ready/custody; active-only response cannot unlock payload; exporter assurance, key admission, actual MLS and native evidence open. |
| CL / RT | Core §§4.5/6.7 and AP: terminal first Leave vs failed formation, reader/receipt exceptions, fixed finalHead and non-sliding retention; 90-day per-message transport unchanged; actual concurrency and erasure evidence open. |
| RL | Core §§3/9, capability fixtures and wire inventory: 17 equal numeric limits, one permanent reservation, independent proof lanes; physical capacity and abuse/continuity qualification open. |
| PT / PM | Core §7, RL and BR: optional content-free Push, per-member subscription, token/generation isolation; no claim of native platform behavior or secret custody. |
| BR | Core and AP/RT/RL: fail-closed nonrollback authority and metadata retention, no historical automatic restore; actual independent fence/operational review open. |
| DR | Core, CL and RT: ordinary Append/Leave evidence is not endpoint delivery/read acknowledgement; no receipt resource or shared cursor. |
| CF | Catalogue, manifest, wire inventory and publication: actual 236 NOT_RUN, 30 design identities, 14-family crosswalk, exact provenance; independent per-case evidence and AC-F014 open. |

All twelve profiles are represented in this targeted matrix. It records consistency checks and outstanding evidence boundaries, not exhaustive semantic verification or an independent finding disposition.

## Conservation and admission

No changes to OpenAPI, wire-contract.json, manifest case expectations, local F02A/B schemas, formation semantic index, fixtures, provider runtime/SQL or historical owner records. All 12 REST operation IDs, 15 schema names, 236 case identities (167 Core / 40 Push / 29 client-MLS), five retired IDs, 30 design suite identities, 28 FORM and 32 CFW remain conserved. Q2 changes wording and adds a structural validation witness; no new API surface or accepted product behavior. All actual case statuses NOT_RUN, CFW13 BLOCKED_BY_CR02, certification NONE.

Re-run both jobs on the successor tree, download the full publication bundle and verify inventory/digests, review exact source changes and identify any remaining conflicting interpretation. Q2 owner review and full obligation-level traceability are open; Q3 independent security review and Q4 genuine interoperability feasibility are separate gates. No merge, SDK bootstrap, public publication, deployment, or specification freeze.
