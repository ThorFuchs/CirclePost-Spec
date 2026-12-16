# CIR-D22–D26 — Integrated formation decision record

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CIR-D22-D26-integrated-formation.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Owner-directed architecture and technical review candidate; no effective freeze.  
**Provenance:** [F01A decision register](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e56160a2f8097473f04df454cb40900a56d9a272/specification/review/CIR-F01A-profile-reconciliation.md), CIR-FORM-R1 and F01B/F02A/B.

| Decision | Integrated direction | Qualification boundary |
|---|---|---|
| CIR-D22 | Intentional frozen human roster; 2–8, initial single-device membership; individual slot invitations, n−1 direct initiator pairings, attested peer trust; equal rights after local activation | G01/G02/G03, provider confirmation, no premature payload |
| CIR-D23 | One successor asynchronous V1 profile, 7-day human, 30-minute individual pairing, fixed 24-hour finalization; protected asynchronous OOB, no CDA bootstrap | Exact profile/edition review; actual OOB/native feasibility and security open |
| CIR-D24 | CDA wire authority; Swift-JSON 1.10.0 candidate, separate JCS qualification, MLS binary unchanged | Swift/Kotlin exact-byte and strict parsing NOT_RUN |
| CIR-D25 | Stable human MembershipID represented by initial CDA MemberID, distinct replaceable device concept | CR-02 gated; existing lost-key restrictions remain |
| CIR-D26 | Two repositories: Circle-Delivery-API authoritative spec and reference provider; Circle-SDK implementation | No independent normative fork or runtime bootstrap before admission |

Concrete HPKE, QR, formation signing/recipient credentials, MLS-Exporter, exact wire labels, resource and freshness bounds are proposed technical details, not independently qualified owner decisions. All former CDA security guarantees remain subject to their own evidence. See [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md) and [review gates](../REVIEW-GATES.md).

## CIR-F03B-3 product/security design candidates (NOT owner-ratified by this record)

The owner-ratified D22–D26 directions and F03B-1/F03B-2 decisions are unchanged. For F03A-08, the proposed signed MLS-Exporter readiness assurance must be scoped to honest-client group epoch/context agreement, not individual exclusive proof or global consensus. For F03A-10, the native UX must show intended/paired/G01/G02/G03/provider-active states truthfully and avoid requiring 112 manual sharing actions at eight Members; no batch wire grammar is admitted. For F03A-12, stable human membership and replaceable-device *direction* do not authorize lost-phone reattachment: current Circle recovery remains CR-02 gated and CFW13 NOT_RUN. These proposal-level scope choices require explicit owner/independent reviewer disposition before first product release, not a presumed ratification or provider feature. The integrated CDA-FP-001 remains the normative semantic source for this review edition.

## Owner ratification of F03B-3

The owner ratified the three proposed security, human journey and recovery-scope directions at exact commit f5ca40e8a6d0847acdd8f37d71f9fa0b4847d902. See [F03B-3 owner record](../review/cir-f03b3/OWNER-RATIFICATION.json). The first protocol freeze candidate explicitly excludes same-membership lost-device recovery; CR-02 remains gated. Actual native UX, independent cryptographic review, genuine MLS exporter and carrier qualification still required. Root F03B-4 sources on the guarded branch are the current candidate, not an effective released edition.
