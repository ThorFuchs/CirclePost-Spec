# CIR-F02C — Integrated review and admission gates

**Status:** Materialized complete review edition; no allocation, release, effective baseline replacement, freeze or implementation admission.  
**Proposed edition:** 0.1.0-draft.19; profile cda-formation-async-v1.  
**Baseline:** 48fbd1985b72363482c49d00e0ec1860c587e50c. Review input e56160a2f8097473f04df454cb40900a56d9a272.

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

**Critical residual distinction:** this is one consolidated candidate edition, with all twelve CDA profiles materialized and a single replacement formation profile. Existing root draft.18 sources, effective OpenAPI, provider scaffold, original fixtures/CI and historical evidence are unchanged. Earlier review artifacts are provenance and design recipes, not alternative normative authorities in the candidate. Do not mix the two editions or advertise either as qualified. Historical design results remain scoped to their exact inputs, not promoted. The tentative edition token, specific local wire/QR/HPKE/Exporter construction, resource and freshness bounds are proposals requiring independent review. No runtime or cross-platform tests are claimed for this integration. The publication inventory was checked for file existence, and 82 relative file-link targets in 18 core/profile/support documents resolved in the candidate tree. Full document/link/anchor validation, publication builder, full schema validation and harness integration remain unqualified. References to old runner/scripts or historical review outside the materialized directory are baseline provenance, not commands to run the old harness on this candidate.
