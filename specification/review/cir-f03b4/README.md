# CIR-F03B-4 — Effective edition & executable qualification integration

**Date:** 2026-12-03  
**Status:** Root working-source integration candidate; actual full design CI/publication evidence pending. NOT frozen, merged, published, independently security-qualified or implementation-admitted.  
**Input:** ratified design input `58e9931f345e6fd1d037373b328895838bdd69c8` / `1c11f4a9086c2b5786f4a97d8b8c8897735030b6`.  
**Prior normative baseline:** draft.18 `48fbd1985b72363482c49d00e0ec1860c587e50c`.  
**Owner ratification:** [F03B-3 owner record](../cir-f03b3/OWNER-RATIFICATION.json), exact ratified candidate f5ca40e8a6d0847acdd8f37d71f9fa0b4847d902. Findings 01–10 and 12 are owner-ratified designs; F03A-11 receives the source integration candidate here.

## 1. One authoritative working source tree

Root [CDA-0001](../../CDA-0001-circle-delivery-api.md), twelve [profiles](../../profiles), root [OpenAPI](../../openapi/cda-v1.json), [publication inventory](../../publication/edition.json), [conformance manifest](../../../protocol/conformance/manifest.json), [threat model](../../../security/THREAT-MODEL.md), fixtures and formation schemas are now the current guarded-branch draft.19 sources. The previous materialized edition is retained byte-for-byte as historical evidence at the pinned input commit; it is not a second current specification. The base draft.18 remains unchanged. This source migration is not normative freeze or a merged effective edition.

Preserve exact F02A/B wire shape blobs and all twelve REST operations/fifteen schemas. Preserve 236 case identities, five retired IDs, 30 design suite identities, 28 FORM and 32 CFW, all actual case statuses NOT_RUN. The manifest harness revision advances to 0.1.7 because executable inputs changed. No provider/SDK release, credentials, deployment or new endpoint.

## 2. Concrete executable reconciliation

- Switch active edition and discovery profile to 0.1.0-draft.19 / cda-formation-async-v1; fix OpenAPI/fixtures, exact singleton profile gate and synthetic probes. Keep all normal provider contract semantics and independent HTTP authorization.
- Align logical resource bound, MLS policy model and SQL design roster trigger to 2–8 Members; 3456 live nonces under existing assumptions. First-provision semantic model explicitly checks F<=now<E, exact 86400 seconds, representable E+601; historical/active retry rules remain separate. No live database migration.
- Keep the exact F02A two-member projection and canonical bytes; a separately named three-member provider-only regression fixture preserves legacy key/ID/time and closure vectors with recomputed opaque C/R under the successor profile. It is not MLS state or readiness. Remove the obsolete formation-v1.json from active fixture inventory; its bytes remain in pinned draft.18.
- Replace the old co-present formation design test with scratch regeneration of F02A 2/3/5/8 graphs, independent Node commitment/signature verification, graph policy, independent Draft 2020-12 shape validation for all 15 named REST roots and all ten transfer variant shapes, real synthetic-scope HTTP signature primitives, and F03B-2/3 model result replay. New shape-only transfer examples are deliberately not signed or genuine MLS/HPKE inputs. F02B actual HPKE and F03B-1 native-library primitive reruns still require compatible environments; do not promote historical evidence.
- Keep all 30 historical suite IDs and paths and reconcile changed adapters, including SQLite resource/formation, closure, retention, HTTP, MLS, wire, discovery and conformance. All 30 remain actual successor design execution gates, not assumed PASS.
- Publication builder/validator now use the 21-document root edition and include cir anchors, exclude historical duplicate snapshot from source bundle; preserve 14 families, 236 catalogue IDs, 14 historic AC-01 anchors and clean reproducible build.
- CI uses Node 22, Python 3.13 and explicit design-only jsonschema/cryptography dependencies. It executes the design runner and twice builds/verifies the independent HTML publication. Exact direct dependency versions are pinned; transitive resolution is recorded, not claimed hermetically locked. Neither CI job enables the fail-closed Worker.

## 3. Evidence and limits

[Migration receipt](INTEGRATION-RECEIPT.json) records exact promoted/corrected Git blobs, predecessor snapshot receipt, owner ratification and historical evidence scope. [Dispositions](dispositions.json) separates owner-ratified design, integration candidate and actual qualification. The provider-only regression fixture was locally regenerated with SHA-256/JCS restricted ASCII and its Git blob identity verified on upload. Other successor validators are prepared for actual CI; no full design or publication PASS is inferred from creating source.

Remaining gates: exact-commit execution and review of all 30 design suites, reproducible publication build and source/anchor checks, full artifact/CI reconciliation, external independent cryptographic review (including exporter label/assurance), real Swift/Kotlin JCS, native QR and protected carrier UX, actual MLS/HPKE/provider transactions and persistent-state evidence. CFW13 NOT_RUN/BLOCKED_BY_CR02. No automatic SDK bootstrap, freeze, merge or deployment. The owner ratified a narrow formation/delivery scope excluding lost-device replacement; no full product recovery claim.

Reproduce on a clean exact checkout with Node 22, Python 3.13, jsonschema==4.26.0 and cryptography==46.0.4: `npm run conformance:design -- --out /tmp/cda-design.json`. Use the separate hash-pinned publication requirements and existing build/validate scripts. Only inspect actual workflow and artifact evidence bound to that checkout.
