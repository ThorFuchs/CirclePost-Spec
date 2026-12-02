# CIR-D22–D26 — Integrated formation decision record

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
