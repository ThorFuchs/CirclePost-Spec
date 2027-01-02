# CirclePost errata

The current edition is **0.1.0-draft.23**, frozen baseline F3 ([CP-F3](CP-F3-frozen-baseline.md)). Every normative change to it is recorded here as `CP-E<nn>-<slug>.md`, with:

- the exact old and new text;
- the reason;
- the classification (editorial, clarification or breaking);
- the owner approval;
- the commit that changes all affected sources, OpenAPI and fixtures together.

A breaking erratum needs a new edition.

## Incorporated errata

Errata CDA-E01–CDA-E04 are part of the text since draft.22; the document names in the table below are the names at that time (now CP-…). Their original records are preserved under the Git tag `cda-history-draft21` (see [HISTORY.md](../../HISTORY.md)). The design rationale is summarized in [RATIONALE.md](../RATIONALE.md).

| Erratum | Content | Where it now lives |
|---|---|---|
| CDA-E01 | Local profiles are client state and are not identities | CDA-0001 §1.2 |
| CDA-E02 | Direct code pairing | [CDA-PC-001](../profiles/CP-PC-001-direct-code-pairing.md), CDA-FP-001 |
| CDA-E03 | Optional client admission | [CDA-CA-001](../profiles/CP-CA-001-client-admission.md), CDA-0001, CDA-AP-001, CDA-RL-001, OpenAPI |
| CDA-E04 | Provider-assigned CircleIDs; the FormationID is the client scope | CDA-0001, CDA-FP-001, CDA-MLS-001 and the dependent profiles, OpenAPI, schemas, fixtures |

## Errata on draft.22 (historical names)

| Erratum | Classification | Status |
|---|---|---|
| [CDA-E05](CDA-E05-consolidated-baseline.md) consolidated baseline | editorial; new edition 0.1.0-draft.22 | IN FORCE 2026-12-11 |
| [CDA-E06](CDA-E06-nine-field-provision-body.md) nine-field provision body in CDA-FP-001 §4.2 | editorial; edition unchanged | IN FORCE 2026-12-11 |

## CirclePost errata

| Erratum | Classification | Status |
|---|---|---|
| [CP-E01](CP-E01-circlepost-rename.md) CirclePost name, Delivery Service role, provider-neutral specification | breaking; new edition 0.1.0-draft.23 | IN FORCE 2026-12-11 |
| [CP-E02](CP-E02-client-admission-clarifications.md) client admission: issuance error codes, activation atomicity, qualification text | clarification and editorial; edition unchanged | IN FORCE 2026-12-12 |
| [CP-E03](CP-E03-cpace-ristretto255.md) CP-PC-001 uses CPace-Ristretto255-SHA512 | candidate profile revision; edition unchanged | IN FORCE 2026-12-14 |
| [CP-E04](CP-E04-cpace-roles.md) CP-PC-001 fixes the CPace setting: initiator-responder, invitee is party A | clarification; edition unchanged | IN FORCE 2026-12-14 |
| [CP-E05](CP-E05-leftover-text.md) leftover text of earlier editions | editorial; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E06](CP-E06-client-outcome-clarifications.md) client outcomes after lost or refused requests; disposition of the 21 challenge findings | clarification with one new client permission; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E07](CP-E07-case-applicability.md) which conformance cases apply to a Delivery Service, a client and a Push target | evidence contract; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E08](CP-E08-architecture-findings.md) decisions behind the 14 architecture findings, states a client must keep apart, license text | clarification with one new client requirement; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E09](CP-E09-boundary-values.md) shared boundary values for sequence, cursor and time | test data for existing rules; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E10](CP-E10-http-request-cases.md) shared request cases for header fields, signature and digest | test data for existing rules; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E11](CP-E11-request-spellings-and-framing.md) accepted spellings of signature fields, answers for missing or forbidden fields, message framing | clarification; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E12](CP-E12-token-issuance-requests.md) request rules and shared cases for the admission token issuance | clarification with test data; edition unchanged | IN FORCE 2026-12-22 |
| [CP-E13](CP-E13-status-lines.md) status lines of the profiles and header of CP-0001 | editorial; edition unchanged | IN FORCE 2026-12-25 |
| [CP-E14](CP-E14-content-envelope.md) optional content envelope for application messages (CP-CE-001) | new optional client profile and one clarification; edition unchanged | IN FORCE 2026-12-30 |
| [CP-E15](CP-E15-file-store.md) file store for large encrypted files (CP-FS-001), second draft | new optional feature; needs a new edition | PROPOSED 2026-12-30 |
| [CP-E16](CP-E16-noncharacters.md) Unicode noncharacters in the content envelope | clarification with test data; edition unchanged | PROPOSED 2027-01-02 |

## Freeze records

| Record | Content | Status |
|---|---|---|
| [CP-F2](CP-F2-frozen-baseline.md) | Freeze edition 0.1.0-draft.23 as frozen baseline F2, replacing F1 (draft.20) | IN FORCE 2026-12-12, replaced by F3 |
| [CP-F3](CP-F3-frozen-baseline.md) | Freeze edition 0.1.0-draft.23 with the errata up to CP-E13 as frozen baseline F3, replacing F2 | IN FORCE 2026-12-25 |
