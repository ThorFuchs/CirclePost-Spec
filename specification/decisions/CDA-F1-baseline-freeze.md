# CDA-F1 — Frozen Baseline F1

**Status:** IN FORCE
**Owner decision:** 2026-12-09 — "D14 annehmen, einfrieren als F1 und auf main geben"
**Edition:** 0.1.0-draft.20 · formation profile `cda-formation-async-v1` · MLS profile `circle-mls-v1` · API `/v1`

## 1. What is frozen

The normative sources on `main` at the freeze commit:

- `specification/CDA-0001-circle-delivery-api.md` and the twelve companion profiles in `specification/profiles/`
- the accepted decisions in `specification/decisions/`, including CDA-D14
- `specification/openapi/cda-v1.json`
- `protocol/ERROR-CODES.md`, `protocol/PROVIDER-CONFORMANCE.md`, `protocol/conformance/manifest.json` and `protocol/conformance/wire-contract.json`
- the wire fixtures in `protocol/fixtures/` and the formation schemas in `protocol/formation/`
- `security/THREAT-MODEL.md`

The edition identifier stays `0.1.0-draft.20`. Fixtures, validators and the capability document bind that exact string. "F1" names the freeze, not a new edition. Implementations target F1 and advertise `0.1.0-draft.20`.

## 2. What the freeze means

1. **Normative content is fixed.** SDKs and providers implement F1 without waiting for further review waves.
2. **Changes only through numbered errata.** Each erratum gets a file `specification/errata/CDA-E<nn>-<slug>.md` with:
   - the exact old and new text,
   - the reason (review finding, implementation or interop evidence),
   - a classification: *editorial* (no behavior change), *clarification* (resolves an ambiguity without changing conforming behavior) or *breaking* (changes wire or behavior).
   
   The owner approves each erratum. All affected sources, OpenAPI and fixtures change together in one commit.
3. **Breaking errata** require a new edition identifier and an explicit compatibility note. Otherwise, implementations built against F1 keep interoperating with any F1 plus non-breaking errata.
4. **Review continues.** Q2 semantic acceptance, Q3 independent security/cryptographic review and Q4 interoperability are not complete. Their findings enter only as errata. The freeze is an owner decision. It is not an independent acceptance, a security approval or a certification.
5. **Evidence rules are unchanged.** All 236 catalogue cases remain NOT_RUN until actual evidence exists. Design-suite results are not provider or client PASS. CR-02 (lost-device replacement) stays excluded and CFW13 blocked.

## 3. Explicitly not frozen

- Implementation choices: the reference provider code, the CircleCloudflare distribution, operator tooling and SDK APIs.
- The review archive under `specification/review/`. It is historical provenance, not normative.
- The proposed engineering parameters inside profiles that are marked as candidates for qualification (resource offers, timing bounds). They are normative values for F1, and evidence can change them only through errata.

## 4. Known open items carried into F1

- The `CIR/async/1/readiness` exporter label is not registered (RFC 9420 §17.8).
- The `CDA-Signature` challenge scheme is not registered with IANA. Both are publication gates, not implementation blockers.
- 14 AC findings and the Track A/B review findings remain open in the review archive. They are not normative.
