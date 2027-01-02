# Changelog

What changed for a reader of the specification. The [errata](spec/errata/README.md) hold the exact wording of every change, and [HISTORY.md](HISTORY.md) leads to the editions before 0.1.0-draft.23. A tag is a frozen baseline and a pre-release, not a certification.

## Unreleased

No change between a client and a Delivery Service.

- **Added:** an optional envelope that names the kind of content in an application message, with test data ([CP-E14](spec/errata/CP-E14-content-envelope.md), [CP-CE-001](spec/profiles/CP-CE-001-content-envelope.md)).
- **Clarified:** authenticated content that an application does not support never blocks the log ([CP-E14](spec/errata/CP-E14-content-envelope.md)).
- **Clarified:** the envelope has no Unicode noncharacters such as U+FFFF, with four more cases ([CP-E16](spec/errata/CP-E16-noncharacters.md)).

## cp-f3 (2026-12-26)

Edition 0.1.0-draft.23, frozen baseline [F3](spec/errata/CP-F3-frozen-baseline.md) of 2026-12-25. The edition identifier stays the same.

- **Changed:** direct code pairing uses CPace-Ristretto255-SHA512, with fixed roles ([CP-E03](spec/errata/CP-E03-cpace-ristretto255.md), [CP-E04](spec/errata/CP-E04-cpace-roles.md)). An implementation from the bundle of F2 cannot pair with one from F3.
- **Clarified:** what a client does after a lost or refused request, and which states it keeps apart ([CP-E06](spec/errata/CP-E06-client-outcome-clarifications.md), [CP-E08](spec/errata/CP-E08-architecture-findings.md)).
- **Clarified:** spellings of signature fields, message framing and the issuance of admission tokens ([CP-E11](spec/errata/CP-E11-request-spellings-and-framing.md), [CP-E12](spec/errata/CP-E12-token-issuance-requests.md)).
- **Added:** test data for boundary values and for request cases ([CP-E09](spec/errata/CP-E09-boundary-values.md), [CP-E10](spec/errata/CP-E10-http-request-cases.md)).
- **Added:** which conformance case applies to which subject ([CP-E07](spec/errata/CP-E07-case-applicability.md)).
- **Editorial:** leftover text of earlier editions, status lines and document header ([CP-E05](spec/errata/CP-E05-leftover-text.md), [CP-E13](spec/errata/CP-E13-status-lines.md)).

## cp-f2 (2026-12-12)

Edition 0.1.0-draft.23, frozen baseline [F2](spec/errata/CP-F2-frozen-baseline.md).

- **Changed:** the protocol is called CirclePost, and the specification names no hosting platform ([CP-E01](spec/errata/CP-E01-circlepost-rename.md)). This needed a new edition.
- **Clarified:** client admission ([CP-E02](spec/errata/CP-E02-client-admission-clarifications.md)).
