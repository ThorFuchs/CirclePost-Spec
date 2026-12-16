# Integrated review and admission gates

**Status:** F03B-4 guarded draft.19 working source; Q1 technical integration and evidence custody owner-ratified at its exact baseline; Q2 editorial review candidate. No release, freeze, merge or implementation admission. The initial F02C gate table and F03B-1/2/3/4 entries below record historical states at their respective commits.  
**Proposed edition:** 0.1.0-draft.19; profile cda-formation-async-v1.  
**Baseline:** 48fbd1985b72363482c49d00e0ec1860c587e50c. Review input e56160a2f8097473f04df454cb40900a56d9a272.

## Current qualification track

| Gate | State | Evidence / next boundary |
|---|---|---|
| Q1 technical integration and evidence custody | OWNER_RATIFIED | [Exact owner decision](review/cir-f03b4-q1/OWNER-RATIFICATION.json); original 30/30 design suites and full archive custody on the Q1 tree only |
| Q2 normative consistency and editorial closure | REVIEW_CANDIDATE | [Q2 review](review/cir-f03b4-q2/README.md); [Q2-T1 inventory and mapping seed](../protocol/conformance/traceability/README.md); complete semantic decomposition and independent reading before closure |
| Q3 independent security and cryptographic review | OPEN | Independent crypto, assurance, state/persistence and protocol security disposition |
| Q4 interoperability and implementability review | OPEN | Genuine engine, exact Swift/Kotlin JCS, native carrier and provider feasibility evidence as required; not product certification |
| Q5 formal specification freeze | GATED | Resolve mandatory conflicts and material open review findings, exact source admission and explicit separate owner decision |

All 236 actual CDA cases remain NOT_RUN; CFW13 is BLOCKED_BY_CR02. No certification. These qualification-wave identifiers Q1/Q2 are governance labels, not the Q1/Q2 QR pairing messages in CDA-FP-001.

## Historical F02C gate snapshot (not current qualification status)

| Gate | State | Required next evidence |
|---|---|---|
| F02C integrated specification sources | REVIEW_READY | Independent cross-profile reading, identify any remaining conflicting interpretation |
| F02C schema/fixtures | STRUCTURAL_CHECKS_ONLY | Full independent JSON Schema, strict canonical/raw byte, negative and semantic admission checks |
| F02C catalogue | INVENTORY_CONSERVED | All 236 CDA actual cases and 32 CFW remain NOT_RUN, actual adapters and evidence review |
| F02C provider design | REVIEW_PROJECTION_ONLY | Reconcile runtime/harness, SQL, resource and continuity validation against selected candidate; no deployment |
| F02B carrier completeness | OPEN | Exercise four additional transfer types; full role/phase/replay/abort and native path, QR proof/session, bounded input |
| F03 crypto and state review | OPEN | Independent review HPKE/MLS readiness, current/nonrollback persistence, package selection, actual engine and native interoperability |
| Swift-JSON / JCS | NOT_RUN | Swift and Kotlin exact-byte, parser and Unicode/JCS qualification |
| F03 edition freeze | GATED | Resolve material contract questions, explicit independent review and owner admission; migrate canonical sources and runner coherently |
| CR-02 device recovery | DEFERRED | Separate Stable Membership–Replaceable Device contract; no lost-key admission |
| CIR-S00/S01 | GATED | Separate SDK repository implementation authority; no automatic bootstrap |

**Historical F02C status at the materialized-candidate stage (superseded as current status by F03B-4 and Q1 above):** this was one consolidated candidate edition, with all twelve CDA profiles materialized and a single replacement formation profile. Existing root draft.18 sources, effective OpenAPI, provider scaffold, original fixtures/CI and historical evidence are unchanged. Earlier review artifacts are provenance and design recipes, not alternative normative authorities in the candidate. Do not mix the two editions or advertise either as qualified. Historical design results remain scoped to their exact inputs, not promoted. The tentative edition token, specific local wire/QR/HPKE/Exporter construction, resource and freshness bounds are proposals requiring independent review. No runtime or cross-platform tests are claimed for this integration. The publication inventory was checked for file existence, and 82 relative file-link targets in 18 core/profile/support documents resolved in the candidate tree. Full document/link/anchor validation, publication builder, full schema validation and harness integration remain unqualified. References to old runner/scripts or historical review outside the materialized directory are baseline provenance, not commands to run the old harness on this candidate.

## CIR-F03B-1 corrections (historical candidate state)

Findings CIR-F03A-01–03 have integrated correction candidate text for exact binary preimages, key admission, and temporal contracts; their local primitive/model witness is 77/77. Status is CORRECTED_CANDIDATE_REVIEW_READY, not independent closure or product conformance. Strict formation/provider F with zero future-issued tolerance, stricter public/signature point admission, and E+601 representability are proposed engineering choices subject to F03 review. The previous finding ledger remains pinned and OPEN. Findings 04–12, including activation/abandonment, abort authority, offer supersession, retries, assurance, UX, recovery and executable edition/harness, remain open. No freeze. No actual native/engine/provider case or full schema/CI/publication run.

## Owner ratification of CIR-F03B-1 (2026-12-03)

The owner explicitly ratified the technical design at commit e8d0e4622286c64d08ad80288e66385949634d64 / tree 5b59d966986de5a59ef2081a57db77da4f04622a and authorized F03B-2. Findings 01–03 are now OWNER_RATIFIED_DESIGN; independent security, real native/MLS/HPKE/provider evidence and effective edition admission remain OPEN. The exact ratification record is [OWNER-RATIFICATION.json](review/cir-f03b1/OWNER-RATIFICATION.json). The prior disposition and review evidence are immutable. No freeze, merge or implementation claim.

## CIR-F03B-2 correction candidate (historical, 2026-12-03)

Findings 04–07 and 09 now have integrated candidate corrections for sticky stop/exposure custody, bounded activation rendezvous, binding-scoped advisory stop, single revision-1 KeyPackage offer and phase-advanced exact retries. No new REST operation or local JSON shape. The F03B-1 owner ratification is conserved. F03B-2 is CORRECTED_CANDIDATE_REVIEW_READY, not yet owner-ratified or independently closed. Model observations (134: 108 base + 26 edge) do not qualify actual durable storage, cryptography, native/MLS/provider behavior or CI. Remaining untouched findings: 08, 10, 11, 12. Independent security and effective edition/freeze remain OPEN/GATED. Single-offer no-renewal, narrow prebinding abort authority and bounded scheduling/custody are newly selected engineering candidates.

## Owner ratification of CIR-F03B-2 (2026-12-03)

The owner explicitly ratified the technical F03B-2 design directions at commit `1cd366489bbffaab5be5b3033941b514b9f27d6d` / tree `69797d18305af74da89adfd3dbe70793a3c3c2ae`. Findings 04–07 and 09 are OWNER_RATIFIED_DESIGN; earlier findings 01–03 retain prior owner ratification. The exact ratification record is [F03B-2 OWNER-RATIFICATION.json](review/cir-f03b2/OWNER-RATIFICATION.json). Owner ratification does not close independent crypto/security review, native/provider/MLS conformance or effective edition admission. No freeze or merge.

## CIR-F03B-3 readiness, native UX and recovery candidates (historical)

Findings 08, 10 and 12 now have candidate assurance, human-journey and recovery-scope designs: epoch-1 MLS-Exporter is group-derived context evidence and not individual signer-exclusive possession; independently signed complete readiness is required; logical transfer cost is distinguished from manual user actions; current one-device Member recovery remains BLOCKED_BY_CR02. No new CDA endpoint, local wire schema, global identity or hidden mailbox. Native Swift/Kotlin UX, independent cryptographic review, real RFC 9420 exporter and carrier feasibility remain OPEN/NOT_RUN. The exact formation/delivery spec can be separately considered for qualified freeze only with explicit exclusion of lost-device replacement; the product V1 scope requires a further owner decision. Finding 11 remains OPEN for F03B-4. These F03B-3 choices are REVIEW_READY, NOT owner-ratified in this sprint and not independently closed. Source: CIR-F03B-3 ASSURANCE, NATIVE-JOURNEYS and RECOVERY-SCOPE review files. F03B-3's 99 model/real-signature witness cases are not MLS/native/product conformance. All 236 actual CDA cases remain NOT_RUN; F03 freeze, SDK bootstrap, deployment and release remain gated.

## Owner ratification of CIR-F03B-3 (2026-12-03)

The owner ratified findings 08, 10 and 12 at exact commit f5ca40e8a6d0847acdd8f37d71f9fa0b4847d902; [ratification record](review/cir-f03b3/OWNER-RATIFICATION.json). The conditional MLS assurance, native human journey direction and narrow one-device formation/delivery scope are accepted as design. CR-02 remains excluded; CFW13 NOT_RUN/BLOCKED. All eleven substantive review decisions are owner-ratified. No independent review, native/MLS/HPKE/provider product PASS or specification freeze.

## CIR-F03B-4 integrated working-source candidate (historical at source migration)

The root specification/protocol sources, OpenAPI, fixture and harness now form the sole current working candidate within the guarded branch. Earlier materialized draft.19 copies are immutable historical provenance; original draft.18 remains on the pinned base commit. F03A-11 has source and harness integration candidate changes; actual full design CI/publication evidence and independent qualification are still required. The old 30 suite identities are conserved; actual runner outcomes must not be inferred from this source migration. See [F03B-4 review](review/cir-f03b4/README.md). No live provider migration, deployment or SDK admission. Prior snapshots describing 'root unchanged' refer to their original commits only.

## Q1 owner ratification and Q2 scope (2026-12-03)

The Q1 owner decision is bound to the exact candidate and tree in the record above; subsequent edits require their own technical qualification. Historical F03B-4 receipts retain their original scope, not the status of the Q2 successor. Q2 is an editorial consistency candidate; no material protocol decision or independent security finding is closed by this work. AC-F014 full obligation-level coverage and the independent review gates remain explicit.

## Q2-T1 inventory and traceability build candidate

The owner authorized Q2-T1 after reviewing the Q2 editorial qualification report; this is not full Q2 owner ratification. The exact predecessor Q2 tree is preserved. T1 creates a deterministic physical-source and structured-input inventory, manually curated atomic mapping candidates and separate coverage/evidence states. It does not declare the total count of normative obligations or full semantic coverage. See [traceability procedure](../protocol/conformance/traceability/README.md). Successor execution and independent semantic review remain gated. AC-F014 stays OPEN, actual case results remain NOT_RUN, certification NONE, no freeze.

## Q2-T2 identity, authentication and formation mapping candidate

The owner authorized T2. [T2 review](../protocol/conformance/traceability/T2-REVIEW.md) records the source-bound AP/KL/FP/MLS expansion, distinct shard provenance and residual semantic gaps. This is not exhaustive semantic mapping, independent acceptance, or a full Q2 ratification. T1-R1 and historical evidence remain pinned. Actual cases stay NOT_RUN; AC-F014 OPEN; no freeze. The next planned mapping area is Delivery, Persistence & Lifecycle (T3), with remaining T2 coverage and deduplication to be reviewed before global closure.

## Q2-T3 delivery, persistence and lifecycle mapping candidate

The owner authorized T3. [T3 review](../protocol/conformance/traceability/T3-REVIEW.md) records the CORE/RT/CL/MLS/BR mapping extension and prior-shard conservation. This is not exhaustive semantic coverage or a full Q2 ratification. Prior T1/T2 evidence remains pinned; actual cases NOT_RUN, AC-F014 OPEN, no freeze. T4 is the next planned mapping area; complete T2/T3 semantic dispositions and independent review remain required before global closure.

## Q2-T4 resources, Push and conformance mapping candidate

The owner authorized T4. [T4 review](../protocol/conformance/traceability/T4-REVIEW.md) records RL/CORE, PT/PM and CF mappings and conservation of all T1–T3 shards. All twelve companion profiles have targeted mappings; no complete semantic obligation inventory, independent acceptance or full Q2 ratification inferred. Actual cases remain NOT_RUN, AC-F014 OPEN, no freeze. T5 global traceability closure is next; unresolved T1–T4 conditions and independent reviews remain gated.

## Q2-T5 global traceability consolidation candidate

The owner authorized T5. [T5 review](../protocol/conformance/traceability/T5-REVIEW.md) records the source-bound residual shard, immutable predecessor inventory, proposed shared-nucleus identities, distinct relations, exact predecessor-unlinked case audit, gap witness plans and total review routing. Technical consolidation is not semantic disposition acceptance or independent review; AC-F014 remains OPEN, actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze. Full canonical equivalence, source/structured semantic review, coverage adequacy, independent review and publication rights still require explicit acceptance.

## Q2-SCR-01 focused semantic closure review candidate

The owner authorized the Q2 Semantic Closure Review. [SCR-01 review](../protocol/conformance/traceability/SCR01-REVIEW.md) and additive dispositions examine the T5 proposed identity groups, relations, previously unlinked case associations, gap plans and mapping corrections. Three proposed wording clarifications require owner disposition; the underlying normative sources and prior mapping records remain unchanged. No independent acceptance, global semantic closure or Q2 ratification inferred. Remaining source/structured obligations, case adequacy and publication rights must be reviewed before AC-F014 closure; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze.

## Q2-SCR-01 owner ratification and SCR-02 focused lifecycle review

The owner explicitly ratified SCR-F001/F002/F003 at the exact SCR-01 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr01/OWNER-RATIFICATION.json). The three exact CL/KL/PT source clarifications are integrated in the SCR-02 candidate; nine historical shards and old source bytes are conserved by a checked migration and current-binding overlay. [SCR-02 review](../protocol/conformance/traceability/SCR02-REVIEW.md) documents focused AP/FP decision-table review, witness plans and additional findings: F004/F005 source-consistent execution still open, F006/F007 proposed wording only. This is not ratification of the remaining SCR-01 mapping proposals or Q2 semantic closure. Independent qualification, all remaining source/case/structured review and publication rights remain open. AC-F014 OPEN, all actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-02 owner ratification and SCR-03 focused contract composition

The owner explicitly ratified SCR-F006/F007 at exact SCR-02-R1 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr02/OWNER-RATIFICATION.json). The exact CL/FP clarifications are integrated in the SCR03 candidate with explicit reversible migration, preserving SCR02 and original source bindings and all nine immutable shards. [SCR-03 review](../protocol/conformance/traceability/SCR03-REVIEW.md) documents focused delivery, retention, MLS, authority, resource, Push, wire and evidence composition. F008/F009/F010 await owner decisions. Five ratified clarifications in total; no independent acceptance or global semantic closure inferred. Remaining source/structured and case review, independent qualification, publication rights and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-03 owner ratification and SCR-04 bounded semantic dispositions

The owner explicitly ratified SCR-F008/F009/F010 at the exact SCR03 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr03/OWNER-RATIFICATION.json). The three exact CORE/PT/CF clarifications are integrated in the SCR04 candidate with reversible source migration and immutable prior source views/shards. [SCR-04 review](../protocol/conformance/traceability/SCR04-REVIEW.md) documents full bounded author disposition of CDA-DR-001 and the two synthetic capability fixture projections; residual candidates, case scope, relations and remaining witnesses remain review-pending. Eight findings owner-ratified in total; F004/F005 source-consistent execution-open. No independent acceptance, canonical semantic count or Q2 closure. Remaining source/structured and case review, independent qualification, publication rights and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-05 bounded Conformance, Discovery & Evidence review

The owner authorized SCR05 following the Q1–Q5 roadmap review. [SCR05 review](../protocol/conformance/traceability/SCR05-REVIEW.md) records complete bounded CF and selected CORE source review, the supporting Evidence contract, exact rule-checked manifest/family/status/discovery projections, and explicit residual case/identity work. Projection validation is separate from semantic adequacy and independent acceptance. SCR-F011/F012 await owner decisions; all eight previously ratified clarifications and historical mappings are conserved. No normative text, wire, catalogue or runtime changes. Remaining semantic, independent qualification, implementability, publication rights and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-05 owner ratification and SCR-06 resource/retention review

The owner explicitly ratified SCR-F011/F012 at the exact SCR05-R1 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr05/OWNER-RATIFICATION.json). The exact approved supporting Evidence clarifications and two recorded editorial compositions are integrated; previous source/review/status views remain reconstructible. [SCR06 review](../protocol/conformance/traceability/SCR06-REVIEW.md) documents RL/RT bounded author dispositions, case adequacy, exact resource/retention and wire projections and selected design-only boundary models. Ten findings owner-ratified in total; F013 proposed only. No independent acceptance, canonical semantic count or Q2 closure. Remaining semantic, independent qualification, implementability, publication rights and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-06 owner ratification and SCR-07 authorization/terminal lifecycle review

The owner explicitly ratified SCR-F013 at the exact SCR06-R1 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr06/OWNER-RATIFICATION.json). The full approved RL section 4 clarification is integrated with reversible source migration and immutable prior review views. [SCR07 review](../protocol/conformance/traceability/SCR07-REVIEW.md) documents bounded AP/KL/CL author dispositions, case adequacy and selected structural projections. Eleven findings owner-ratified in total; F014 proposed only. No independent acceptance, canonical semantic count or Q2 closure. Remaining semantic, independent qualification, implementability, publication rights and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-07 owner ratification and SCR-08 recovery/monotonic authority review

The owner ratified SCR-F014 at the exact SCR07 candidate in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr07/OWNER-RATIFICATION.json). The approved KL section 4 wording, Core and decision cross-references, and A023 catalogue/manifest expectations are integrated with reversible source migration. [SCR08 review](../protocol/conformance/traceability/SCR08-REVIEW.md) covers CDA-BR-001 and existing recovery cases; SCR-F015 proposed only. Twelve clarifications owner-ratified cumulatively. Independent review, semantic closure and AC-F014 OPEN; actual cases NOT_RUN, CR-02/CFW13 blocked, no freeze, merge or implementation admission.

## Q2-SCR-08 owner ratification and SCR-09 Push token/native modes review

The owner explicitly ratified SCR-F015 at the exact SCR08 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr08/OWNER-RATIFICATION.json). The full approved BR section 5 clarification and narrow cross-references are integrated with reversible source migration and immutable prior review views. [SCR09 review](../protocol/conformance/traceability/SCR09-REVIEW.md) documents bounded PT/PM author dispositions, case adequacy and selected structural projections. Thirteen findings owner-ratified in total; F016 proposed only. Independent review, semantic adequacy, actual execution, Q2 closure, AC-F014 and implementation admission remain open. No normative freeze, merge or release; CR-02/CFW13 blocked.

## Q2-SCR-09 owner ratification and SCR-10 formation/trust/MLS review

The owner ratified SCR-F016 in the context of SCR09-R1; [OWNER-RATIFICATION](review/cir-f03b4-q2-scr09/OWNER-RATIFICATION.json) preserves the exact statement, interpretation and reversible PT §1 migration. [SCR10 review](../protocol/conformance/traceability/SCR10-REVIEW.md) documents bounded FP/MLS dispositions, case adequacy and selected structural projections. Fourteen clarifications owner-ratified cumulatively; F017 proposed only. Independent review, semantic adequacy, actual execution, Q2 closure, AC-F014 and implementation admission remain open. No normative freeze, merge or release; CR-02/CFW13 blocked.

## Q2-SCR-10 owner ratification and SCR-11 Core/cross-profile review

The owner ratified SCR-F017 at exact SCR10 candidate identity; [OWNER-RATIFICATION](review/cir-f03b4-q2-scr10/OWNER-RATIFICATION.json) preserves the complete approved wording and reversible MLS §§4, 6, 9 migration. [SCR11 review](../protocol/conformance/traceability/SCR11-REVIEW.md) covers the remaining Core source inventory and formation admission index, with bounded case-adequacy reviews. Fifteen clarifications owner-ratified cumulatively; F018 and F019 proposed only. Independent review, semantic adequacy, actual execution, Q2 closure, AC-F014 and implementation admission remain open. No normative freeze, merge or release; CR-02/CFW13 blocked.

## Q2-SCR-11 owner ratification and SCR-12 formation schema/supporting contract review

The owner explicitly ratified SCR-F018/F019 at the exact SCR11 commit/tree in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr11/OWNER-RATIFICATION.json). The two approved Core clarifications are integrated with reversible source migrations and preserved historical reports. [SCR12 review](../protocol/conformance/traceability/SCR12-REVIEW.md) documents bounded support-text and formation-schema review. Seventeen findings owner-ratified cumulatively; F020/F021/F022 proposed only. Independent review, semantic adequacy, actual execution, Q2 closure, AC-F014 and implementation admission remain open. No normative freeze, merge or release; CR-02/CFW13 blocked.

## Q2-SCR-12 owner ratification and SCR-13 residual inventory/governance review

The owner ratified SCR-F020/F021/F022 at the exact SCR12 candidate in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr12/OWNER-RATIFICATION.json). The exact error-catalogue, threat-model and conformance-catalogue migrations preserve historic evidence and current case identities. [SCR13 review](../protocol/conformance/traceability/SCR13-REVIEW.md) documents the residual source/qualification inventory and remaining OpenAPI/wire projections; F023/F024 proposed only. Twenty clarifications owner-ratified cumulatively. Inventory disposition is not semantic closure, independent acceptance, actual execution or AC-F014 closure. No freeze, merge, implementation admission or release; CR-02/CFW13 blocked.

## Q2-SCR-13 owner ratification and SCR-14 final integration/review preparation

The owner ratified SCR-F023/F024 at the exact SCR13 candidate in [OWNER-RATIFICATION](review/cir-f03b4-q2-scr13/OWNER-RATIFICATION.json). The complete engine evidence scope and historical case-count clarifications are integrated with reversible source migrations. [SCR14 review](../protocol/conformance/traceability/SCR14-REVIEW.md) binds the final integration checks, full bounded inventory disposition and static semantic review packages. Twenty-two wording clarifications are owner-ratified; SCR-F004/F005 remain source-consistent execution-open. All 24 SCR findings retain distinct decisions and historical evidence. [Independent review preparation](../protocol/conformance/traceability/SCR14-INDEPENDENT-REVIEW.md) assigns every current work package once, including canonical identity, residual obligations, case adequacy and publication-rights questions. These are preparation artifacts, not signed actual case evidence or accepted independent reviews. Q2 semantic closure, all fourteen AC findings including AC-F014, Q3 security and Q4 implementability remain open; Q5 requires a separate owner decision. Actual cases NOT_RUN; CR-02/CFW13 blocked; no freeze, merge, implementation admission or release.
