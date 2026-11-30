# OpenAPI document

cda-v1.json is the machine-readable OpenAPI 3.1 representation of CDA Draft 0.1.0-draft.4.

Protected operations use the accepted Ed25519-per-Circle-membership direction with RFC 9421 HTTP Message Signatures. OpenAPI models the `CDA-Member-ID`, `Signature-Input` and `Signature` headers as header security schemes. Requests carrying content also require the RFC 9530 `Content-Digest` header.

The V1 keyID, nonce, time window, replay retention and two-phase rotation rules are finalized in CDA-AP-001 and CDA-KL-001. The formation schema and activation/abort routes implement the CDA-FP-001 review candidate; OpenAPI alone cannot express JCS canonicalization, cross-field digest equality, physical trust or atomic state transitions. The OpenAPI document is a draft and MUST be updated together with CDA-0001.
