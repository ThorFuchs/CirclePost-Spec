# CDA-E03 — Optional client admission for Circle creation

**Status:** PROPOSED. Not in force; owner approval of the exact text is pending. Rationale: [CDA-D15](../../decisions/CDA-D15-client-admission.md).
**Classification:** proposed **breaking (additive)**, optional profile. A provider that does not advertise `client-admission` behaves exactly as under F1. A client that implements only F1 still works with every such provider. A provider that does advertise the profile requires a token on first provisioning; an F1-only client cannot create Circles there, but that is the operator's explicit choice. Edition unchanged at 0.1.0-draft.20 (as E02 Option A); client capability `cda-client-admission-v1`.
**Affects:** CDA-0001 §3.2, §4.2, §4.3, §8 (problem codes), Appendix G.3; CDA-AP-001 §13, §15; CDA-RL-001 §3; OpenAPI (one path, one header, two problem codes, one capabilities object); new profile [CDA-CA-001](CDA-CA-001-client-admission.md); publication edition and validation counts (23 documents, 14 profiles).
**Reason:** CDA-RL-001 §§3 and 6 leave anonymous Circle creation bounded only by unspecified pre-authentication controls. One caller can fill `maxLiveCircles` within seconds and grow the permanent non-reuse records without bound, up to the configured `maxLifetimeCircleIDs` (D15 §3). The 128-bit ID space itself is not at risk.

## Changes

### CDA-0001 §3.2, list of described items, new last bullet

> - whether the optional client admission profile cda-client-admission-v1 is supported, and if so its `clientAdmission` object (CDA-CA-001 §2).

### CDA-0001 §4.2, new last paragraph

> A provider that advertises `client-admission` additionally requires a valid single-use admission token for a first provision, as CDA-CA-001 §5.1 defines. Identical authorized retries are unaffected.

### CDA-0001 §4.3, new last paragraph

> If the provider's `clientAdmission.required` contains `activation`, a Member's first accepted activation also requires an admission token (CDA-CA-001 §5.2).

### CDA-0001 §8, problem codes

New codes:
- `403 cda.admission_required`: the token for a first provision or a gated activation is missing, invalid or spent;
- `403 cda.admission_rejected`: the issuance evidence was rejected.

### CDA-0001 Appendix G.3, after "No unknown capability can enlarge authorization or permit alternative targets."

> The optional object `clientAdmission` is permitted if and only if `supportedOptionalFeatures` contains `client-admission`, and is then validated under CDA-CA-001 §2; it is part of the pinned offer.

### CDA-AP-001 §13, after "Proxy authentication at its own hop is not a CDA credential."

> The CDA-Admission-Token field of CDA-CA-001 is not a CDA authorization credential and not a covered component. It is permitted only on the requests CDA-CA-001 §5 names, at most once; on other assigned requests it is ignored. POST /v1/admission/tokens carries no CDA proof.

### CDA-AP-001 §15, step 3, new final sentence

> For a first provision or a gated activation at a provider advertising client admission, evaluate CDA-CA-001 §5 after these checks and before any namespace reservation or recorded activation.

### CDA-RL-001 §3, after "Such controls may temporarily reject otherwise eligible traffic; document deployment policy and qualify it separately."

> A provider MAY bound anonymous Circle creation further with the optional client admission profile CDA-CA-001. Its `newCirclesPerHour` window and issuance bounds are part of the advertised offer.

### OpenAPI

- New path `POST /v1/admission/tokens` with request and response schemas (CDA-CA-001 §4).
- New optional header parameter `CDA-Admission-Token` on PUT provision and POST activation.
- New optional `clientAdmission` capabilities schema.
- The two problem codes above.

No existing schema, path or fixture changes.

### Publication

- `edition.json` gains `cda-ca-001` (provider and client scope).
- `protocol/conformance/wire-contract.json` gains the issuance operation (13 operation IDs) and the new status/code pairs for provision and activation.
- `build-specification.py` and `validate-successor.py`: 23 documents, 14 profiles.
- A CA-001 vector checker joins CI.

## Compatibility

- Existing fixtures, F1 conformance cases and the frozen record CDA-F1 stay as they are.
- A capabilities document without `clientAdmission` means open admission and is byte-for-byte what F1 allows, so F1-only clients are unaffected there.
- The discovery object is closed (CDA-0001 Appendix G.3). An F1-only client therefore treats a provider that advertises `clientAdmission` as incompatible and stops before any network preparation. That is the intended outcome: such a provider would refuse its Circle creation anyway, and the client fails cleanly at discovery instead of at provisioning.
