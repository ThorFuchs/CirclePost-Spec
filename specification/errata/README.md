# CDA errata

The consolidated baseline is edition **0.1.0-draft.22**. Every normative change to it is recorded here as `CDA-E<nn>-<slug>.md`, with:

- the exact old and new text;
- the reason;
- the classification (editorial, clarification or breaking);
- the owner approval;
- the commit that changes all affected sources, OpenAPI and fixtures together.

A breaking erratum needs a new edition.

## Incorporated errata

Errata E01–E04 are part of the draft.22 text. Their original records are preserved under the Git tag `cda-history-draft21` (see [HISTORY.md](../../HISTORY.md)). The design rationale is summarized in [RATIONALE.md](../RATIONALE.md).

| Erratum | Content | Where it now lives |
|---|---|---|
| CDA-E01 | Local profiles are client state and are not identities | CDA-0001 §1.2 |
| CDA-E02 | Direct code pairing | [CDA-PC-001](../profiles/CDA-PC-001-direct-code-pairing.md), CDA-FP-001 |
| CDA-E03 | Optional client admission | [CDA-CA-001](../profiles/CDA-CA-001-client-admission.md), CDA-0001, CDA-AP-001, CDA-RL-001, OpenAPI |
| CDA-E04 | Provider-assigned CircleIDs; the FormationID is the client scope | CDA-0001, CDA-FP-001, CDA-MLS-001 and the dependent profiles, OpenAPI, schemas, fixtures |

## Errata on draft.22

| Erratum | Classification | Status |
|---|---|---|
| [CDA-E05](CDA-E05-consolidated-baseline.md) consolidated baseline | editorial; new edition 0.1.0-draft.22 | IN FORCE 2026-12-11 |
| [CDA-E06](CDA-E06-nine-field-provision-body.md) nine-field provision body in CDA-FP-001 §4.2 | editorial; edition unchanged | IN FORCE 2026-12-11 |
