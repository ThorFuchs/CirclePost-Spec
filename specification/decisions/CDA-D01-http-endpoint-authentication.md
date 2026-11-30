# CDA-D01 — Circle-scoped Ed25519 HTTP Authentication

**Status:** Accepted architecture decision  
**Date:** 2026-11-30  
**Scope:** CDA-0001 OI-01 direction  
**Normative wire profile:** Not yet final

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

## Still open

This decision does not finalize:
- keyID syntax and registration wire operation;
- exact RFC 9421 covered-component ordering and signature parameters;
- signature validity window and clock-skew tolerance;
- nonce size, replay-cache retention and storage design;
- key rotation, revocation and lost-device recovery;
- the QR transcript, canonical roster commitment and activation confirmation (OI-02);
- platform key storage and library qualification.

These items remain OI-01 and OI-02 work. The Cloudflare reference provider MUST remain fail-closed until the wire and formation profiles are finalized and qualified.

## References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).
- RFC 9750 — The Messaging Layer Security (MLS) Architecture.

