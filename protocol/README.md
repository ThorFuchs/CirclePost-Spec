# Protocol artifacts

This directory contains provider-observable examples and conformance materials.

- PROVIDER-CONFORMANCE.md is the behavioral test catalogue.
- fixtures/ contains illustrative JSON examples for the draft.
- These fixtures are not cryptographic test vectors. Public key values, digests and IDs are placeholders; the Ed25519 public-key example is not a valid deployable key.
- `http-signature-request.json` is a valid, reproducible RFC 9421 Ed25519/RFC 9530 Content-Digest test vector using the public RFC 8032 test seed #1. The private seed is test-only and MUST NEVER be used in a deployed service.
- `scripts/validate-http-signature-vector.mjs` verifies the signature, digest and tampering cases using Node's built-in Ed25519 implementation.
- Sequence values are decimal strings.
- Opaque MLS payload examples use base64url only to represent bytes in JSON.
- Do not use fixture credentials or IDs in a deployed service.
