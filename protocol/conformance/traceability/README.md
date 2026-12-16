# CIR-F03B-4-Q2-T1 — Normative obligation inventory and traceability

**Status:** source inventory and curated mapping seed candidate; not semantic coverage closure, independent review, product qualification or freeze.  
**Input:** 65438dc2cf8ed699915e8299467ae8091c9f2efd / 5540c3989c79619c8f9590c0f908c0a0fdce4753 (qualified Q2 editorial candidate).  
**Authorization:** owner requested Q2-T1; no full Q2 or AC-F014 ratification inferred.

## 1. Four distinct layers

1. **Authority:** current root CDA-0001, its twelve profiles, Error Catalogue and the relevant machine contracts. The edition inventory distinguishes supporting security, evidence and informative documents. Historical materialized editions are not competing authorities.
2. **Source inventory:** every nonblank physical UTF-8 line of all 21 published documents; exact path, source and line SHA-256, line number, byte slice, heading context and signals. BCP 14 and implicit-language flags are discovery aids only, never automatic normative/non-normative classification. Tables, bare conditions, algorithms, metadata, headings and informative material are retained. The whole-file digest binds whitespace and line terminators, too. Ten explicit JSON inputs (OpenAPI, wire and formation indexes/schemas, manifest, family and qualification indexes, Core/Push capability projections) additionally receive a complete scalar/empty-container leaf inventory with JSON Pointer and deterministic value digest.
3. **Atomic obligation ledger:** human-curated IDs CDA-OBL-<profile>-<ordinal>, actor, precondition, requirement, exact unique source excerpt and source byte span, one or more family IDs, candidate case links, residual evidence/coverage notes. Seed source SHA-256 values bind to the Q2 baseline. A source line may support several obligations; a touched line is only partially decomposed and is never automatically closed.
4. **Cases and evidence:** many-to-many links to existing case identities, with positive/negative/boundary/race/review roles. Reverse index includes every case, even if not yet linked. Source coverage and product evidence are independent. DIRECT means the existing case specification directly addresses the curated behavior; PARTIAL means additional explicit witnesses or mapping work are required. NO_CASE_IDENTIFIED permits recording an obligation without a found case; it is not proof no applicable case exists. All links are candidate mappings pending independent semantic review; all actual case evidence NOT_RUN.

## 2. Identity and review discipline

- Source unit IDs use the document identity, a prefix of the SHA-256 of exact line bytes (excluding line terminator) and occurrence ordinal for identical lines within that document. They survive movement of an otherwise unchanged uniquely occurring line. Changed text receives a new source ID; insertion/removal/reordering of identical repeated lines may change occurrence binding and requires explicit review. Detect collisions. JSON source IDs use input identity and pointer digest; array reindexing must be reviewed. Neither kind is a permanent semantic obligation ID.
- Assign an atomic ID once. Keep it through nonsemantic source movement; on a semantic revision retain history and explicitly review the ID/requirement mapping, split/merge/supersession, and impacted witnesses; never recycle retired identities. The seed is explicit tracked data; the generator does not auto-create atomic IDs. The source digest pin forces deliberate re-review on edits to a seeded profile. Future waves need a migration/retirement ledger for semantic changes; this initial seed does not implement a history workflow for later revisions.
- Do not infer semantic obligations solely from capitalized keywords or assign a case merely by shared words. Enumerate actor, trigger, state, ordering, exact values, forbidden transitions, observable effects and exceptions. Decompose conjuncts with distinct testable effects and precedence rules; preserve compound conditions where inseparable. Cross-family links are visible rather than forced into a single family. Distinguish references/definitions/rationale from behavior during semantic review, with explicit dispositions rather than deletion.
- Do not convert a case link, design-suite result, synthetic cryptographic vector or source coverage into a product PASS. Independent security and actual native/MLS/HPKE/provider execution remain separate.

## 3. T1 seed and remaining gates

The curated seed in [obligations.json](obligations.json) contains 44 candidate obligations in three targeted areas: delivery receipt exclusion and evidence semantics (DR), selected formation custody/activation/retry rules (FP), and selected retention/Append rules (RT). Selection prioritizes implicit clauses, negative requirements, state and clock boundaries. It is not a complete decomposition of even those three profiles. Examples of partial coverage include exact retry-budget boundary witnesses, E+601 custody, pre-processing rejection side effects, response non-disclosure and native receipt presentation. These remain review/test-design findings, not new normative requirements or invented test IDs.

T1 completion scope is the reproducible inventory, stable explicit seed, referential integrity, negative tests of ledger admission and artifact readback. The rest of Q2 requires human semantic decomposition and explicit disposition of every normative obligation and relevant structured contract; complete exact case mapping and independently reviewed positive/negative/temporal/race coverage; classify informative source units; review proposed case additions explicitly and preserve all existing IDs. AC-F014 remains OPEN, including publication-rights review. CR-02/CFW13 remains blocked. Q3/Q4/Q5 are not admitted by this work.

## 4. Reproduction and evidence

The publication workflow builds the ledger twice from independently rebuilt, validated publication bundles, compares the complete outputs, regenerates during readback verification and checks every output SHA-256. It preserves a separate private artifact, cda-obligation-traceability. The generator is included in the hash-bound publication source bundle. No new design-suite or conformance-case identity is created.

Run against the downloaded/extracted publication bundle, using its own exact generator:

    python3 source/scripts/build-obligation-ledger.py . --out /tmp/cda-traceability
    python3 source/scripts/build-obligation-ledger.py . --out /tmp/cda-traceability --verify

Use empty output directory for build. The separate traceability artifact contains ledger.json (all source and machine units, curated obligations and reverse case index), summary.json, obligations.tsv, source-units.tsv, case-index.tsv, and SHA256SUMS. The artifact is bound to the exact publication evidence digest and CI checkout tree. Verify the archive and rerun independently before acceptance. The 13 negative mutation checks reject duplicate IDs/links, drifted or missing source binding, unknown/retired case or family, invalid link role, missing residual, false no-case state, empty direct links and evidence/review promotion. These are ledger validation tests, not protocol conformance cases.

All 236 cases (167 Core, 40 Push, 29 Client/MLS), 5 retired IDs, 14 families, 30 design-suite IDs, 28 FORM and 32 CFW remain conserved. Normative prose, actual case catalogue/manifest, wire contracts, schemas, fixtures and provider code are unchanged; only review/status, publication custody and traceability tooling are edited. No freeze, merge, SDK implementation, provider deployment or public publication.

## 5. Q2-T2 extension

The original T1 seed remains immutable. [T2 review](T2-REVIEW.md) documents the two source-pinned successor shards, 210 new candidate mappings and explicit residuals. The generator combines T1 and T2 in a single ledger with per-shard provenance, cross-shard ID and source-pin checks, per-wave counts and NO_CASE_IDENTIFIED inventory. The initial T1 counts above refer to that historical seed, not the combined ledger. Candidate IDs remain source-specific until reviewed semantic alias/split/merge disposition; no coverage percentage or full semantic decomposition is claimed.

## 6. Q2-T3 extension

[T3 review](T3-REVIEW.md) documents the two source-pinned delivery/lifecycle and MLS/recovery shards. All three T1/T2 input shards are now byte-pinned by SHA-256, with explicit changed/missing negative checks. Preserve IDs and original source bindings. The combined ledger is not a deduplicated atomic obligation inventory; all source-specific candidate mappings and remaining semantic gaps require review before Q2 closure. No actual product evidence is promoted.

## 7. Q2-T4 extension

[T4 review](T4-REVIEW.md) documents three source-pinned successor shards (RL/CORE, PT/PM and CF), 372 new candidates, explicit residuals and no-case-identified entries. All five qualified T1–T3 shards are now byte-pinned by SHA-256; changed and missing predecessor shard mutations are rejected. All twelve companion profiles now have targeted mappings, not complete semantic decomposition. T5 global closure remains gated by source/structured disposition, canonical alias/split/merge review, actual coverage analysis and independent review; AC-F014 remains OPEN. No product evidence promotion or freeze.

## 8. Q2-T5 consolidation candidate

[T5 review](T5-REVIEW.md) documents the additive residual shard, immutable eight-shard pins, proposed identity groups and non-equivalence relations, exact predecessor-unlinked case audit and explicit gap witness plans. The combined build emits a total physical-source and structured-input review worklist and an additive bidirectional case-association view. Proposed representatives are not approved aliases, and all 949 source-specific candidates remain distinct historical records. Every source/JSON unit is routed for review, not marked semantically complete. Every existing case is associated after audit, not demonstrated adequately covered. AC-F014, independent review, actual product evidence and Q2 semantic closure remain OPEN. No freeze.

## 9. Q2-SCR-01 focused semantic review

[SCR-01 review](SCR01-REVIEW.md) and its [dispositions](scr01-dispositions.json) record the author-side semantic examination of the 14 T5 group proposals, 40 relation proposals, 21 previously unlinked case audits, four gap plans and four mapping corrections. Three clarification findings await owner disposition. All nine prior shards and the T5 policy are pinned; no canonical aliases, source-unit closure or effective case-link amendments are inferred from the overlay. Static harness inspection is not execution or actual conformance. All remaining semantic review work packages and AC-F014 stay open. No independent review, freeze or product PASS.

## 10. Q2-SCR-02 ratified source migration and focused lifecycle review

[SCR-02 review](SCR02-REVIEW.md), [dispositions](scr02-dispositions.json) and the [owner record](../../../specification/review/cir-f03b4-q2-scr01/OWNER-RATIFICATION.json) preserve the three ratified wording clarifications and exact source migration. All nine shards, original obligation records and T5/SCR-01 policy history stay immutable. Current source spans and effective replacement requirements are in currentBindings; original obligation source fields retain historical meaning. The 17 AP and 52 FP table rows, 46 outcome plans and selected design-only boundary observations do not constitute actual product evidence. F004/F005 source-consistent, F006/F007 await owner decisions. No global semantic acceptance, independent review or AC-F014 closure.

## 11. Q2-SCR-03 second ratified migration and contract composition

[SCR-03 review](SCR03-REVIEW.md), [dispositions](scr03-dispositions.json) and [owner record](../../../specification/review/cir-f03b4-q2-scr02/OWNER-RATIFICATION.json) record F006/F007, the second exact reversible migration and 35 focused composition rows, nine wire-value checks, 22 outcome plans and selected design-only boundary calculations. Historical original source fields and SCR02 bindings preserve their earlier scope; currentBindings and scr03-current-bindings.tsv are the current source view. All original 949 records and nine shards, T5/SCR01/SCR02 policies and both owner records remain pinned. F008–F010 are proposed only; no complete semantic review, new conformance IDs, independent acceptance, AC-F014 closure, product PASS or freeze.

## 12. Q2-SCR-04 third ratified migration and bounded semantic dispositions

[SCR-04 review](SCR04-REVIEW.md), [dispositions](scr04-dispositions.json) and [owner record](../../../specification/review/cir-f03b4-q2-scr03/OWNER-RATIFICATION.json) preserve F008/F009/F010 and the third exact reversible source migration. Prior SCR02/SCR03 source views and all nine original shards remain conserved. Current source bindings are in currentBindings and scr04-current-bindings.tsv. All 13 DR profile units and both synthetic capability fixtures (86 leaf units) receive explicit bounded author dispositions, including 16 original candidate reviews, 18 additive proposed residual candidates, six case adequacy reviews and twelve relations. The new progress overlay separates author work from independent acceptance. No full semantic/canonical closure, new actual case ID, product evidence or freeze; AC-F014 OPEN.

## 13. Q2-SCR-05 Conformance, Discovery & Evidence

[SCR05 review](SCR05-REVIEW.md) and [policy](scr05-dispositions.json) add 53 published text and 17 separately inventoried supporting Evidence source dispositions, 76 prior-candidate reviews, 47 proposed residual candidates, six case adequacy reviews and twelve relations. The 2981 rule-checked structural leaf projections are counted separately from the 152 cumulative bounded author-disposed original inventory units; neither category implies accepted case adequacy, complete canonical semantic obligations, actual evidence or independent review. Historical records and ratified normative sources remain unchanged. SCR-F011/F012 are owner-review proposals only. AC-F014 OPEN, all actual cases NOT_RUN, no freeze.

## 14. Q2-SCR-06 Resource Limits & Retention

[SCR06 review](SCR06-REVIEW.md), [policy](scr06-dispositions.json) and [owner record](../../../specification/review/cir-f03b4-q2-scr05/OWNER-RATIFICATION.json) preserve F011/F012 and the exact supporting Evidence source migration. SCR05 historical review view is reconstructed and pinned; current supplementary Evidence lines and prior/current projection source bindings are separate. All 74 RL/RT source units, 141 original candidates, 24 additional review candidates, 23 Q/R case adequacy reviews and twelve relations are scoped author work. The 445 new rule-checked leaves are separate from 2981 prior projection leaves and 226 cumulative author-disposed inventory units. F013 awaits owner disposition. No complete semantic or canonical closure, independent acceptance, actual case promotion or freeze; AC-F014 OPEN.
