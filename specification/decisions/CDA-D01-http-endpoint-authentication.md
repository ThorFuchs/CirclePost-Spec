# CDA-D01 — Circle-scoped Ed25519 HTTP Authentication

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D01-http-endpoint-authentication.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Accepted architecture and finalized CDA V1 HTTP authentication profile  
**Date:** 2026-11-30  
**Scope:** CDA-0001 OI-01 direction  
**Normative wire profile:** Finalized in CDA-AP-001 and CDA-KL-001

## Context

CDA requires Circle-scoped HTTP authorization without global user accounts, a global identity provider, global PKI or a public user-key directory. The Provider must verify a Member's permission to invoke a CDA operation without receiving the Member's private signing key.

MLS authentication and CDA HTTP authorization are distinct. The HTTP authorization key MUST NOT be treated as the MLS credential signing key.

## Decision

Each Circle membership uses a dedicated Ed25519 HTTP authorization key pair.

- The Member endpoint generates and retains the private signing key.
- The Provider stores only the public verification key in that Circle's roster. The public key is the raw 32-octet RFC 8032 Ed25519 public-key value.
- Key lookup is scoped to (CircleID, MemberID, keyID).
- The key is bound to the Member's roster entry through explicit QR/out-of-band Circle formation.
- No global PKI, global public-key directory, user account or cross-Circle identity is introduced.
- The HTTP authorization key pair is separate from the MLS credential signing key pair.
- HTTP requests use RFC 9421 HTTP Message Signatures.
- Requests with content use RFC 9530 Content-Digest; the digest is covered by the signature.
- The Ed25519 algorithm is fixed by the Circle-local key record. Runtime algorithm negotiation and bearer/HMAC fallback are not part of this selected profile.

## Consequences

The Provider can verify a request but cannot create a new valid signature for a Member using only the public key. The Provider still observes transport metadata and can deny, delay, suppress or equivocate about delivery. This decision does not provide metadata anonymity or protect a compromised client endpoint.

The local QR ceremony is the trust bootstrap. The Provider's stored roster is not an independent global source of identity truth; the members must verify the same roster commitment through the formation process.

## Finalized V1 profile

The HTTP authentication profile is finalized as follows:
- KeyID: 128 random bits, canonical unpadded base64url (22 characters), unique and never reused within a Circle membership.
- Nonce: 128 random bits, canonical unpadded base64url (22 characters), fresh for every request.
- Signature parameters: created, expires, keyid, nonce, tag, in the fixed CDA serialization order; tag is cda-v1.
- The RFC 9421 alg parameter is omitted; Ed25519 is fixed by the CDA profile and key record.
- Maximum signature age: 300 seconds; maximum future-created tolerance: 60 seconds; expiry is strict with no grace; expires-created and expires-now MUST each be at most 300 seconds.
- Replay nonce consumption is atomic and retained through expires.
- Key rotation is two-phase: old active key registers new public key; new pending key proves possession; the Provider atomically activates new and retires old. Pending rotation expires after 3,600 seconds.
- Loss of the current private key requires new QR pairing and a new Circle/MLS group unless the already authorized Phase 2 exception in CDA-KL-001 section 4 applies; no account or server-side key reset exists.

See [CDA-AP-001](../profiles/CDA-AP-001-http-authentication.md) and [CDA-KL-001](../profiles/CDA-KL-001-authorization-key-lifecycle.md) for normative details. OI-01 is resolved. The QR transcript, canonical roster commitment and mutual roster confirmation are specified in the CDA-FP-001 OI-02 candidate; review remains pending. Cross-platform private-key storage and library qualification are consumer implementation gates.

## References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).
- RFC 9750 — The Messaging Layer Security (MLS) Architecture.
- CDA-AP-001 — HTTP Authentication Profile.
- CDA-KL-001 — Authorization Key Lifecycle.

