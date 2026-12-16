# CR-W02-I01-B4-R1 — Owner ratification and witness repair

Date: 2026-12-04.
Owner authorization: "Lass uns B4 Bindestrich F01 und B4 Bindestrich F02 gemeinsam ratifizieren. Und dann unmittelbar zusammen nach I01 Bindestrich B4 Bindestrich R1 gehen"
Input: B4-REVIEW.md at fb9ce7a34d59040766c074af99fd216eea70189c (tree 770649fadc2d52e36981e20b884cdd5ac7bd8867).

| Finding | Owner disposition | Admission |
|---|---|---|
| B4-F01 | OWNER_RATIFIED_DESIGN_WITNESS_GAP | Mandatory repair and fresh execution evidence |
| B4-F02 | OWNER_RATIFIED_DESIGN_WITNESS_GAP | Mandatory repair and fresh execution evidence |

R1 implements the two witness corrections in the existing isolated overlay. No new normative profile, production implementation, persisted external authority, wire operation, or parallel conformance framework. The normative source tree d9a0e10e742a61c95f75fd032419871bef768380 and historical review/reproducer are immutable. F01 explicitly depends on delivery of known loss to the execution lifetime; actual platform detection/drain/output fencing is I01-C and silent whole-domain rollback remains excluded. F02 binds only the synthetic lab operation; real HTTP proof/MLS/storage/clock and deployment remain unqualified.

Evidence required on the exact candidate: all original 30 design suite IDs rerun; new F01 cut pairs and F02 substitution checks in the existing suite paths; exact source and overlay identities and actual NOT_RUN preserved. Historical B4 negative reproducer must be run at its pinned checkout, not on the repaired files. Status at commit: repair candidate, qualification and bounded integrated readback OPEN. All 236 actual cases and 19 external probes NOT_RUN; Q1/Q2/Q3/Q4 OPEN, Q5 GATED; CR-02/CFW13 BLOCKED. No original challenge finding closure, independent acceptance, merge, production enablement, credentials, deployment or freeze.
