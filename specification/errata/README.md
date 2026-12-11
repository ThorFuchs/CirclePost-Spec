# CDA errata (post-freeze F1)

Normative changes after [Frozen Baseline F1](../decisions/CDA-F1-baseline-freeze.md) are recorded here as `CDA-E<nn>-<slug>.md`: exact old/new text, reason, classification (editorial / clarification / breaking), owner approval, and the commit that changes all affected sources, OpenAPI and fixtures together.

| Erratum | Classification | Affects | Status |
|---|---|---|---|
| [CDA-E01](CDA-E01-local-profiles-are-not-identities.md) local profiles are not identities | clarification | CDA-0001 §1.2 | IN FORCE 2026-12-11 |
| [CDA-E02](CDA-E02-direct-code-pairing.md) direct code pairing | breaking (additive), edition unchanged (Option A) | CDA-FP-001 §3.3–3.5, §5.6; new CDA-PC-001 | IN FORCE 2026-12-11 |
| [CDA-E03](proposed/CDA-E03-client-admission.md) optional client admission for Circle creation ([D15](../decisions/CDA-D15-client-admission.md), draft profile [CDA-CA-001](proposed/CDA-CA-001-client-admission.md)) | additive within draft.21, optional profile, builds on E04 (proposed) | CDA-0001 §3.2, §4.2, §4.3, §8, App. G.3; CDA-AP-001 §13, §15; CDA-RL-001 §3; OpenAPI; new CDA-CA-001 | PROPOSED 2026-12-11 |
| [CDA-E04](proposed/CDA-E04-provider-assigned-circle-ids.md) provider-assigned CircleIDs; formationID is the client scope | breaking, new edition 0.1.0-draft.21 (proposed) | CDA-0001 §§3.2, 4.1–4.3, 8, App. G; CDA-FP-001 §§1–6; CDA-MLS-001 §2; CDA-AP-001; CDA-RL-001; CDA-RT-001; CDA-BR-001; PC-001 vectors; threat model; OpenAPI, schemas, fixtures, conformance | PROPOSED 2026-12-11 |
