# OpenAPI document

cda-v1.json is the machine-readable OpenAPI 3.1 representation of CDA Draft 0.1.0-draft.2.

Protected operations use the accepted Ed25519-per-Circle-membership direction with RFC 9421 HTTP Message Signatures. OpenAPI models the `CDA-Member-ID`, `Signature-Input` and `Signature` headers as header security schemes. Requests carrying content also require the RFC 9530 `Content-Digest` header.

The exact keyID format, replay window, nonce retention, key rotation and QR roster-binding transcript remain open under OI-01/OI-02. The OpenAPI document is a draft and MUST be updated together with CDA-0001.
