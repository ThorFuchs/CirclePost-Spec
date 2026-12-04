# CDA-AC05 — Wire contract and conformance completeness

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-AC05-wire-and-conformance.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Candidate decision for owner and independent review; not sealed.  
**Date:** 2026-12-02  
**Scope:** AC-F011–F013.

Choose exact UInt64 sequences with reserved final floor value, canonical UTC seconds through 9999-12-31, strict UTF-8 JSON with duplicate-name rejection before numeric conversion, bounded request/response framing and explicit compact page bound. These are narrower pre-release representations; do not lower logical resource/retention budgets or allow overflow/early expiry. Exact current draft equality, known Core features and bounded optional names, closed capability shape, no downgrade; a future released edition requires explicit reviewed compatibility. Inventory allowed status/code/body per operation, preserve 12 operations/15 schemas and existing signed components, conditional Append/AAD, retention (the original fixed 90-day choice is superseded by CR-W02-P02 configured R), FID-only optional Push and operational authority. Independent JSON Schema 2020-12 engine/actual cross-platform parser qualification remains required; local restricted keyword validator fails on unknown schema keywords and tests the exact used subset only.

Separate portable observations from accepted normative case evidence. Require exact reviewed manifest bytes, source/build/config/environment binding, scoped case coverage, byte custody and detached signatures from distinct out-of-band trusted executor and reviewer keys. Do not treat signatures as proof of independence or semantic truth; the independent reviewer must actually inspect evidence. No external PASS ingestion into design runner, automatic certificate, deployment or standards endorsement. This is a proposed review procedure, not a completed independent review. AC-F014 obligation-level traceability and formal freeze remain AC-06.

References: https://www.rfc-editor.org/rfc/rfc8259.html ; https://www.rfc-editor.org/rfc/rfc7493.html ; https://www.rfc-editor.org/rfc/rfc3339.html ; https://www.rfc-editor.org/rfc/rfc8785.html ; https://spec.openapis.org/oas/v3.1.0 ; https://json-schema.org/draft/2020-12/ .
