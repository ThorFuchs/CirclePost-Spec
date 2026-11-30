# CDA-AP-001 — HTTP Authentication Profile

**Status:** Normative CDA V1 profile  
**Version:** 1.0  
**Applies to:** Every protected CDA V1 HTTP request

## 1. Scope

This profile defines the HTTP request authentication and replay-protection rules for CDA V1. It uses RFC 9421 HTTP Message Signatures and RFC 9530 Digest Fields with Ed25519.

The profile does not establish human identity, professional authority or application-domain permissions. It proves that a request is authorized by a Circle-scoped Member endpoint.

## 2. Key and trust model

Each Circle membership has one active Ed25519 HTTP authorization key pair. The private key remains on the Member endpoint. The Provider stores only the corresponding raw 32-octet public verification key in that Circle's roster.

Key lookup is exclusively scoped to (CircleID, MemberID, keyID). There is no global PKI, public-key directory, user account or cross-Circle key identity. The HTTP authorization key MUST be separate from the MLS credential signing key.

The public key is bound to the Member's roster entry by the QR/out-of-band formation process. The candidate transcript and canonical roster commitment are specified in CDA-FP-001 (OI-02 review pending).

## 3. KeyID and public-key encoding

A keyID MUST be generated from 16 cryptographically random octets using a cryptographically secure random number generator. It MUST be encoded as canonical unpadded base64url, exactly 22 characters. It is unique within one (CircleID, MemberID) membership and MUST never be reused.

An Ed25519 public key MUST be the raw 32-octet RFC 8032 public-key value. CDA JSON represents it as canonical unpadded base64url, exactly 43 characters. The Provider MUST reject any other length, encoding, algorithm or private-key material.

## 4. Required HTTP fields

Every protected request MUST include exactly one occurrence of each of these HTTP header fields:
- CDA-Member-ID: the Circle-scoped MemberID;
- Signature-Input: exactly one RFC 9421 signature dictionary member;
- Signature: exactly one RFC 9421 signature dictionary member with the same label.

Signature-Input and Signature MUST be sent as header fields, not trailers. Duplicate field occurrences or multiple dictionary members MUST be rejected.

The signature entry label is not fixed by CDA. A verifier MUST require exactly one entry in each field and matching labels. It MUST NOT assign protocol identity or trust to the label. The application-specific tag parameter is the stable CDA discriminator and MUST equal cda-v1.

The RFC 9421 alg parameter MUST be absent. Ed25519 is selected by the CDA profile and the Circle-local key record. The Provider MUST reject any non-Ed25519 key or attempt at algorithm downgrade/substitution. Signing and verification MUST follow RFC 9421 Section 3.3.6 and RFC 8032 Ed25519 over the signature base with no prehash. The resulting signature MUST be exactly 64 octets and is carried as an RFC 9421 Structured Fields Byte Sequence in Signature.

The keyid parameter MUST contain the exact 22-character keyID registered for the addressed Circle and Member.

## 5. Signature parameters

The signature parameters MUST be serialized in this order:
1. created;
2. expires;
3. keyid;
4. nonce;
5. tag.

All five parameters are REQUIRED. created and expires are integer UNIX timestamps in whole seconds. nonce is a fresh 128-bit CSPRNG value encoded as canonical unpadded base64url, exactly 22 characters. tag is exactly cda-v1.

The signature parameters are part of the RFC 9421 signature base. The covered-component order and parameter order MUST NOT be changed within CDA V1.

## 6. Covered components and order

For every protected request, the covered components MUST begin in exactly this order:
1. @method;
2. @target-uri;
3. cda-member-id.

For a request carrying HTTP content, append exactly:
4. content-digest with the RFC 9421 sf component parameter;
5. content-type.

For the Append operation only, append:
6. cda-message-id.

No other component is required by this profile. A verifier MUST reject a request with a missing, duplicated, reordered or additional covered component.

@target-uri covers the complete target URI, including authority, path and query. The signer and verifier MUST use RFC 9421 derivation and canonicalization; CDA does not define a custom signature-base format.

The CDA-Member-ID header MUST equal the MemberID addressed by the operation. For key-rotation routes that also contain a memberID path parameter, the header and path value MUST match exactly.

## 7. Content integrity

A CDA request carrying HTTP content MUST include exactly one Content-Digest field and exactly one Content-Type field. Requests without HTTP content MUST NOT include either field. CDA-Member-ID MUST occur exactly once; CDA-Message-ID MUST occur exactly once on Append and MUST NOT be duplicated.

CDA V1 supports only the sha-256 member in Content-Digest. The field MUST contain exactly one Structured Fields Dictionary member and MUST use RFC 9530 byte-sequence syntax, for example sha-256=:BASE64:. The Provider MUST recompute SHA-256 over the exact received HTTP message content and compare the result before executing the operation.

The signature MUST cover content-digest with the RFC 9421 sf parameter and content-type. The sf parameter requires RFC 9421 strict Structured Fields serialization of the Content-Digest value.

Content-Encoding MUST NOT be sent. A Provider MUST reject a request containing it. Content-Digest and Content-Type MUST be header fields, not trailers. CDA V1 therefore avoids ambiguity between the bytes hashed by the client and the bytes delivered to the Provider.

CDA JSON digest values use unpadded base64url for the digest bytes. This is distinct from the standard Base64 byte sequence inside the HTTP Content-Digest field.

## 8. Signature time validation

Let now be the Provider's trusted UTC time expressed as integer UNIX seconds. A request is time-valid only when every condition below holds:

- created <= now + 60;
- created >= now - 300;
- expires > now;
- expires > created;
- expires - created <= 300;
- expires - now <= 300.

created and expires MUST be integers with no sub-second precision. A Provider MUST reject a signature that fails any condition. There is no expiry grace period. The 60-second tolerance applies only to a future created timestamp; it does not extend expires.

A timestamp syntax or type error is an authentication failure. A well-formed signature outside the accepted time window MUST return 401 cda.signature_expired.

## 9. Replay protection

After parsing, key resolution, time validation, content-digest validation and successful Ed25519 verification, the Provider MUST perform CDA-RL-001 proof admission: recheck current proof eligibility, reject any previously accepted nonce, and atomically consume the fresh nonce and charge the appropriate per-Member request lane before executing the protected operation. A rate rejection before this atomic admission consumes neither nonce nor budget; a failure after admission consumes both. Never allocate per-claimed-Member quota state for an unauthenticated proof.

The replay uniqueness scope is (CircleID, MemberID, keyid, nonce). A unique constraint or equivalent atomic compare-and-insert MUST ensure that concurrent requests using the same nonce result in at most one accepted request. A duplicate nonce MUST return 401 cda.nonce_replayed.

The Provider MUST retain each accepted nonce until the corresponding expires timestamp. It MAY delete the record only after expiry. A request that fails after nonce consumption still consumes the nonce.

A retry after a lost response MUST be signed with a fresh nonce and fresh Signature-Input/Signature values. Append retries MUST reuse the same CDA-Message-ID and exact body bytes; append idempotency applies only while active and retained. The timestamp-bound MessageID and absent-entry first-admission window in CDA-RT-001 are application transport rules, distinct from signature expiry and nonce replay. The closure gate takes precedence. Leave retries are bodyless and use the exact departing key under CDA-CL-001's narrowly scoped receipt exception.

## 10. Provisioning and activation bootstrap

For the initial PUT /v1/circles/{circleID} request, the Provider verifies the creator's signature against the public key for the creator's MemberID included in the submitted roster. This proves possession of the corresponding private key; it does not establish trust in the other roster entries.

All initial roster keys remain pending while the Circle is pending. The initial formation authorization paths are exactly those in CDA-FP-001: creator provisioning/retry, each Member's own activation and formation abort. Existing Circle retries MUST use the stored initial creator key. Terminal receipt/error verification against retained historical keys is restricted to CDA-FP-001 and grants no operational access. When every roster Member has confirmed the exact roster commitment, the Provider MUST atomically activate the Circle and all initial Member keys.

The OI-02 candidate CDA-FP-001 defines these bindings. Its pending/terminal rules and CDA-CL-001's ordinary Leave/closure rules supplement this profile without changing Ed25519 signatures, digests, nonce or time parameters. At durable mutation or read-snapshot selection, recheck current authorization, state and applicable deadline. The only proof against a revoked departure key is exact same-key, same-Member, same-Circle, bodyless POST Leave receipt recovery within its strict window; ordinary authorization is never restored.

## 11. Error handling

Implementations MUST use the CDA error codes in protocol/ERROR-CODES.md. Invalid signatures, missing required fields, unknown keyIDs and invalid key states MUST fail closed. Providers MUST NOT reveal private keys, signature bases containing secrets, or raw authentication diagnostics.

## 12. References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).

