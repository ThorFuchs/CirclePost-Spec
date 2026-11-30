# Protocol artifacts

This directory contains provider-observable examples and conformance materials.

- PROVIDER-CONFORMANCE.md is the behavioral test catalogue.
- fixtures/ contains illustrative JSON examples for the draft.
- These fixtures are not cryptographic test vectors. Public key values, digests and IDs are placeholders; the Ed25519 public-key example is not a valid deployable key.
- `http-signature-request.json` illustrates RFC 9421/RFC 9530 field shape only; it is not a valid signature or conformance vector.
- Sequence values are decimal strings.
- Opaque MLS payload examples use base64url only to represent bytes in JSON.
- Do not use fixture credentials or IDs in a deployed service.
