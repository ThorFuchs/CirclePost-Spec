# Circle Protocol & Delivery API — integrated specification review edition

**0.1.0-draft.19 · cda-formation-async-v1 · CIR-F02C**  
**Status: REVIEW_READY, NOT ALLOCATED, NOT FROZEN, NOT QUALIFIED**

This directory is a materialized successor review edition, not a patch list and not the effective root edition. Within this candidate, [CDA-0001](specification/CDA-0001-circle-delivery-api.md) and its twelve profiles are the coherent specification sources; prior review drafts are provenance only. The original root draft.18 remains unchanged. No mixed-edition use or fallback.

- [Core CDA-0001](specification/CDA-0001-circle-delivery-api.md)
- [Integrated formation CDA-FP-001](specification/profiles/CDA-FP-001-circle-formation.md)
- [Publication inventory and all twelve companion profiles](specification/publication/edition.json)
- [Integrated decisions CIR-D22–D26](specification/decisions/CIR-D22-D26-integrated-formation.md)
- [OpenAPI](specification/openapi/cda-v1.json) · [fixtures](protocol/fixtures/formation-async-v1.json)
- [CDA conformance catalogue](protocol/PROVIDER-CONFORMANCE.md) · [236-case manifest](protocol/conformance/manifest.json) · [FORM/CFW crosswalk](protocol/conformance/formation-crosswalk.md)
- [Threat model](security/THREAT-MODEL.md) · [Open issues](specification/OPEN-ISSUES.md) · [Admission gates](specification/REVIEW-GATES.md)
- [Portable local formation schemas and witness recipes](protocol/formation/README.md)
- [Design projections](design-projections/README.md) · [Integration receipt](INTEGRATION-RECEIPT.json)

The provider remains opaque, Pull-first, fixed-roster, 90-day retained delivery, optional Push, exact signed conditional Append and terminal closure. No new route, server bootstrap, identity service or recovery permission. All actual conformance cases remain NOT_RUN for this edition. No provider, SDK or CI changes. The [pinned predecessor](https://github.com/ThorFuchs/Circle-Delivery-API/tree/e56160a2f8097473f04df454cb40900a56d9a272) is the historical source for any runner/script references outside this materialized directory; link/anchor and publication-build qualification is still open.
