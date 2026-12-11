# CDA-E03 — Optional client admission for Circle creation

**Status:** IN FORCE. Owner approval of the exact text, of CDA-CA-001 and of the CDA-D15 §8 recommendations: 2026-12-11 ("Super, mein lieber Freund. Lass uns das jetzt genauso beschließen und freigeben und damit umsetzen.") Applied in the commit that moves this file to `specification/errata/`. Rationale: [CDA-D15](../decisions/CDA-D15-client-admission.md). **Builds on [CDA-E04](CDA-E04-provider-assigned-circle-ids.md)** (owner direction 2026-12-11) and is part of the same edition 0.1.0-draft.21.
**Classification:** **additive within draft.21**, optional profile. The edition change itself comes from E04. Within draft.21, a provider that does not advertise `client-admission` admits every client. A provider that does advertise it requires a token on first provisioning; a client without the profile cannot create Circles there, but that is the operator's explicit choice. Client capability `cda-client-admission-v1`.
**Affects:** CDA-0001 §3.2, §4.2, §4.3, §8 (problem codes), Appendix G.3; CDA-AP-001 §13, §15; CDA-RL-001 §3; OpenAPI (one path, one header, two problem codes, one capabilities object); new profile [CDA-CA-001](../profiles/CDA-CA-001-client-admission.md); publication edition and validation counts (23 documents, 14 profiles).
**Reason:** CDA-RL-001 §§3 and 6 leave anonymous Circle creation bounded only by unspecified pre-authentication controls. One caller can fill `maxLiveCircles` within seconds and block every legitimate formation for the 24-hour pending window (D15 §3, item 1). E04 removes the permanent non-reuse records (item 2); the live slots and storage remain to be protected here.

## Changes

### CDA-0001 §3.2, list of described items, new last bullet

> - whether the optional client admission profile cda-client-admission-v1 is supported, and if so its `clientAdmission` object (CDA-CA-001 §2).

### CDA-0001 §4.2, new last paragraph

> A provider that advertises `client-admission` additionally requires a valid single-use admission token for a first PUT /v1/formations/{formationID}, as CDA-CA-001 §5.1 defines. Identical authorized retries are unaffected.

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
- New optional header parameter `CDA-Admission-Token` on `PUT /v1/formations/{formationID}` and `POST /v1/formations/{formationID}/activation`.
- New optional `clientAdmission` capabilities schema.
- The two problem codes above.

No existing schema, path or fixture changes.

### Publication

- `edition.json` gains `cda-ca-001` (provider and client scope).
- `protocol/conformance/wire-contract.json` gains the issuance operation (13 operation IDs) and the new status/code pairs for provision and activation.
- `build-specification.py` and `validate-successor.py`: 23 documents, 14 profiles.
- A CA-001 vector checker joins CI.

## Compatibility

- Applied together with E04 in draft.21; draft.20 implementations do not interoperate with draft.21 anyway (E04).
- Within draft.21, a capabilities document without `clientAdmission` means open admission.
- A draft.21 client without the profile treats a provider that advertises `clientAdmission` as incompatible under the closed discovery object (CDA-0001 Appendix G.3) and stops at discovery. That is the intended outcome: such a provider would refuse its Circle creation anyway.
