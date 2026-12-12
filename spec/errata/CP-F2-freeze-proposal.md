# CP-F2: Frozen baseline F2 (edition 0.1.0-draft.23)

**Status:** IN FORCE, 2026-12-12. Owner approval: "Perfekt, F2 freigegeben, CA-001 einfrieren, CP-E02 annehmen" (2026-12-12). CP-CA-001 is frozen as an optional profile (§4 option 1); CP-E02 is part of F2.

**Decision.** Freeze edition **0.1.0-draft.23**, with [CP-E02](CP-E02-client-admission-clarifications.md) if it is approved, as frozen baseline **F2**. F2 replaces F1 (edition 0.1.0-draft.20, owner freeze 2026-12-09) as the target for SDKs and Delivery Services. The edition identifier stays unchanged; "F2" names the freeze, as "F1" did.

## 1. Why now

- Since F1, five errata have changed the baseline. Two of them are breaking: CDA-E04 (provider-assigned CircleIDs) and CP-E01 (CirclePost name and wire identifiers). Implementations no longer target F1.
- All three implementations now target draft.23 and interoperate in development runs (§5).
- `normativeFreeze: true` is already set in `tools/publication/edition.json`, and REVIEW-GATES Q5 reads FROZEN. That state carries over from F1 without a named freeze for draft.23. F2 makes the frozen edition explicit.

## 2. What is frozen

The normative content of the following, at the freeze commit:

- CP-0001 CirclePost Protocol and the 14 profiles: CP-AP-001, CP-BR-001, CP-CA-001 (subject to §4), CP-CF-001, CP-CL-001, CP-DR-001, CP-FP-001, CP-KL-001, CP-MLS-001, CP-PC-001, CP-PM-001, CP-PT-001, CP-RL-001, CP-RT-001;
- `spec/ERROR-CODES.md` and `spec/THREAT-MODEL.md`;
- the OpenAPI document, `conformance/CATALOGUE.md`, `conformance/manifest.json` and `conformance/wire-contract.json`;
- the JSON schemas, the test vectors and the fixtures.

Derived registers (`schemas/error-codes.json`, `schemas/requirements.json`, `test-vectors/SHA256SUMS`) follow their sources.

## 3. Changes since F1

| Erratum | Classification | Content |
|---|---|---|
| CDA-E04 | breaking; edition draft.21 | Provider-assigned CircleIDs; FormationID as client scope |
| CDA-E03 | normative addition; edition draft.21 | Optional client admission (CP-CA-001) |
| CDA-E05 | editorial; edition draft.22 | Consolidated baseline |
| CDA-E06 | editorial | Nine-field provision body |
| CP-E01 | breaking; edition draft.23 | CirclePost name, Delivery Service role, provider-neutral text |
| CP-E02 | clarification and editorial | Client admission error codes, activation atomicity, qualification text |

## 4. CP-CA-001

Decided 2026-12-12: option 1.


- **Option 1 (recommended): freeze CP-CA-001 as an optional profile.** Its text is frozen like every other profile. A Delivery Service that does not advertise `circlepost-client-admission-v1` is unaffected. Two server implementations and two clients exist, and the open evidence (App Attest, Android Key Attestation) does not block the text. Later findings go through errata.
- **Option 2: keep CP-CA-001 out of F2** as a candidate that may still change without the erratum procedure. Then the 403 codes `circlepost.admission_required` and `circlepost.admission_rejected`, the header `CirclePost-Admission-Token`, the `clientAdmission` capability and the `issueAdmissionTokens` operation are also unfrozen.

## 5. Implementation evidence (not conformance)

Development interop runs on 2026-12-12, recorded in the implementation repositories:

| Pairing | Result |
|---|---|
| Swift client (CirclePost-SDK 4bfa7c3) vs CirclePost-Server (5daaec4) | 10/10 scenarios, 335 requests |
| Kotlin client vs CirclePost-Cloudflare local harness (6381a5d) | 3/3 scenarios, 64 requests |
| Client admission, Swift and Kotlin client vs CirclePost-Server, `provision,activation` | 1/1 per client |
| Client admission, Swift and Kotlin client vs Cloudflare local harness, `provision` | 1/1 per client |

These runs show that the text is implementable. They are not catalogue evidence: all 235 catalogue cases and 19 external probes remain NOT_RUN.

## 6. What the freeze means

Unchanged from F1:

- The normative content is fixed.
- It changes only through numbered errata `CP-E<nn>` in `spec/errata/`, each with exact old and new text, reason, classification (editorial, clarification or breaking), owner approval and one commit that changes all affected artifacts together.
- A breaking erratum needs a new edition identifier and a compatibility note. Clients and Delivery Services keep exact edition equality at discovery.
- Review continues: Q1–Q4 remain OPEN. The freeze is not an acceptance, a security approval or a certification (`certification: NONE`).
- The evidence rules are unchanged: no case is promoted from design evidence, CR-02 stays excluded.

## 7. Not frozen

- Implementations: CirclePost-SDK, CirclePost-Server, CirclePost-Cloudflare.
- SDK APIs and the CSDK documents and SDK decision records.
- The design notes CP-01A and CP-02B.
- Candidate engineering parameters that the text marks as configured offers.

## 8. Open items carried into F2

- Publication gates: the `CirclePost/formation/1/readiness` exporter label and the `CirclePost-Signature` challenge scheme are not registered.
- 14 AC findings OPEN, 21 challenge findings pending, CR-02 excluded, Q1–Q4 OPEN.
- App Attest on a physical iPhone and Key Attestation on Android: not run.
- Name and domain check before any publication (owner action).

## 9. Applied with approval

In the approval commit:

- this record: status IN FORCE with the owner's words and date;
- CP-E02 applied, if approved;
- `spec/RATIONALE.md`: section "CP-F2 — Baseline freeze", replacing the F1 section, which moves to a one-line reference;
- `spec/REVIEW-GATES.md` Q5: "FROZEN (F2, edition 0.1.0-draft.23)";
- `HISTORY.md`: the draft.23 row names "Frozen Baseline F2";
- `README.md`, `spec/errata/README.md` and the `status` text in `tools/publication/edition.json` name F2.
