# CDA-01A — HTTP Endpoint Authentication Design Study

**Status:** Architecture study / proposal; non-normative  
**Related issue:** OI-01  
**Related specification:** CDA-0001, Sections 1.1, 2, 4 and 5  
**Date:** 2026-11-30

> This note evaluates authentication mechanisms for CDA's HTTP Delivery Provider. It does not resolve OI-01 and MUST NOT be treated as an approved wire profile. The recommendation below is a candidate for explicit review.

## 1. Problem statement

Every private CDA operation must establish that the caller is an authorized endpoint of the addressed Circle and that the request has not been altered or replayed outside the accepted request window.

The design must preserve the Circle product boundaries:

- no global user accounts;
- no global user directory;
- no global public-key directory;
- no central human identity provider;
- no application-domain identity or authorization semantics;
- one independently scoped endpoint identity per Circle membership;
- no provider access to MLS group secrets or application plaintext.

CircleID and MemberID are identifiers, not credentials. The Provider needs a Circle-local authorization record for each Member.

## 2. Keep three cryptographic roles distinct

### 2.1 MLS member authentication

MLS credentials bind a member identity to the MLS signature key used to authenticate MLS protocol messages. MLS peers must apply a consistent credential validation policy.

RFC 9750 describes an abstract Authentication Service (AS). Its functions include issuing credentials and enabling clients to validate credential-to-key and credential-to-identity bindings. The AS need not be a global online account service: for a small, deliberately formed Circle, an out-of-band pairing and verification process can provide the trust bootstrap.

### 2.2 CDA HTTP endpoint authentication

This is a narrower transport authorization question:

> May this Circle-scoped Member endpoint invoke this CDA operation now?

The HTTP authorization key is not an MLS credential and MUST NOT be treated as proof of a human identity. It authorizes requests to the Delivery Provider only.

### 2.3 MLS Delivery Service

The CDA Provider routes and stores opaque MLS messages. It does not become the MLS Authentication Service merely because it verifies an HTTP request signature.

The initial KeyPackage / Welcome bootstrap path is a separate formation and MLS Delivery Service question. OI-02 and the Welcome issues must specify whether initial keying material is exchanged out of band during pairing or delivered through CDA. This note does not silently introduce a global key directory.

## 3. Candidate mechanisms

### 3.1 Candidate A — bearer capability token

Each Circle membership receives a random high-entropy secret. The client sends it as a bearer credential over HTTPS.

**Advantages**
- Minimal client and server implementation.
- No signature canonicalization.
- No public verification key.

**Disadvantages**
- A stolen token can be replayed until revoked or rotated.
- The token does not intrinsically bind authorization to the HTTP method, target URI or body.
- The Provider must retain a verifier-capable secret or use a token-verification scheme with additional complexity.
- Token leakage from logs, crash reports or diagnostics is particularly damaging.

**Assessment:** Not recommended as the CDA default. It is the simplest wire mechanism, but it does not provide the request-level integrity and replay controls desirable for an interoperable delivery protocol.

### 3.2 Candidate B — HMAC-SHA-256 HTTP Message Signatures

RFC 9421 supports HMAC-SHA-256 as an HTTP Message Signature algorithm. The client and Provider share a secret for one Circle membership and sign the canonical HTTP signature base.

**Advantages**
- Symmetric cryptography.
- Standardized HTTP signature envelope.
- Can bind method, target URI, MemberID and body digest.
- No public key is required in the Provider roster.

**Disadvantages**
- The same secret must be available to both signer and verifier.
- A Provider that possesses the secret can generate valid request signatures itself.
- A compromise of the verifier side can therefore permit endpoint impersonation at the HTTP layer.
- The Provider must protect per-member shared secrets, not merely store a one-way hash of them.

A single shared Circle-wide HMAC secret MUST NOT be used for all members: any member possessing it could impersonate every other member at the HTTP layer.

If HMAC is selected, the secret must be unique per CircleID, MemberID and keyID, and separate from all MLS key material.

**Assessment:** A viable symmetric profile if the product explicitly accepts that the Delivery Provider can impersonate a Member at the HTTP authorization layer. MLS still protects message confidentiality and MLS sender authentication, but transport-level operations such as leave, Push registration or append authorization could be forged by a compromised Provider.

### 3.3 Candidate C — Ed25519 HTTP Message Signatures

RFC 9421 supports Ed25519 as a registered HTTP Message Signature algorithm.

Each Circle membership has a dedicated authorization key pair:

- private signing key remains on the Member endpoint;
- public verification key is stored in that Circle's roster at the Provider;
- key identifier is scoped to the tuple CircleID, MemberID and keyID;
- no global lookup, user account or public-key directory is introduced.

The public key is not secret. Its presence in the Provider's Circle-local roster does not make it a global identity directory. Ed25519 is listed as Active in the IANA HTTP Signature Algorithms registry.

**Advantages**
- The Provider can verify requests but cannot create new valid signatures for a Member.
- The private key never leaves the endpoint.
- No shared authentication secret needs to be stored by Cloudflare.
- The wire format uses an existing IETF standard.
- The same profile can be implemented by Swift, Kotlin and alternative providers.

**Disadvantages**
- Requires local private-key generation, storage and rotation.
- Requires a public-key binding during Circle formation.
- Platform library availability and key custody need qualification.
- The key must be distinct from the MLS signing key unless a separate security review approves key reuse.

**Assessment:** Recommended candidate for CDA V1. It preserves the accountless and no-global-directory architecture while avoiding the verifier-impersonation property inherent in shared-secret authentication.

## 4. Recommended candidate profile

### 4.1 Standards

Use:

- RFC 9421 — HTTP Message Signatures;
- RFC 9530 — Digest Fields, specifically Content-Digest;
- Ed25519 as the fixed signature algorithm for the initial profile.

The CDA profile should not invent its own signature-base canonicalization or signature serialization.

### 4.2 Key scope and roster binding

Each Member endpoint generates a dedicated CDA HTTP authorization key pair.

The Provider stores only:
- CircleID (through the enclosing Circle record);
- MemberID;
- keyID;
- algorithm identifier ed25519;
- public verification key;
- key status and lifecycle metadata.

The private key remains on the endpoint.

The authorization key pair MUST be logically separate from the MLS credential signing key pair. The two keys serve different protocol domains and have different compromise and rotation lifecycles.

The Circle Formation Profile (OI-02) must bind the public authorization key to the Member's confirmed roster entry. The Provider must not independently assert a human identity or issue an MLS identity credential.

### 4.3 Proposed request fields

The proposed HTTP fields are:

- CDA-Member-ID: Circle-scoped MemberID;
- Content-Digest: RFC 9530 digest of the exact HTTP content bytes;
- Signature-Input: RFC 9421 signature metadata and covered components;
- Signature: RFC 9421 signature value.

The previous placeholder CDA-Authorization header is superseded by Signature-Input and Signature.

The MemberID header is not secret. It selects a candidate roster entry; it does not grant access.

### 4.4 Proposed signature coverage

The signature MUST cover at least:

- @method;
- @target-uri;
- cda-member-id;
- content-digest;
- content-type whenever the request carries a content type.

The @target-uri component binds the authority, path (including CircleID) and query string. A deployment must ensure that proxy routing does not silently change the target URI used for verification.

The signature parameters MUST include:

- keyid: Circle-local authorization key identifier;
- created: signature creation time;
- expires: signature expiry;
- nonce: fresh per-request random value;
- tag: the fixed profile tag cda-v1.

The Ed25519 algorithm is fixed by the Circle-local authorization-key record. The RFC 9421 `alg` parameter MUST be omitted because the algorithm is determined by the key material and CDA profile. Clients and providers MUST NOT negotiate down to HMAC or bearer authentication.

### 4.5 Content digest

Every request carrying HTTP content MUST carry Content-Digest using SHA-256. Bodyless requests do not need a content digest.

The Provider must recompute the digest from the received HTTP content bytes and compare it with the supplied field. It must also verify the HTTP Message Signature over the digest field.

CDA does not require a Content-Digest field for a request with no HTTP content.

The RFC 9530 HTTP field uses Structured Fields byte-sequence serialization, i.e. standard Base64 between colons (for example `sha-256=:...:`). CDA JSON receipt fields use unpadded base64url for the same digest bytes. These encodings MUST NOT be confused.

### 4.6 Replay protection

The proposed profile uses:

- created and expires to bound signature validity;
- a fresh random nonce for every signed request;
- a Provider-side replay cache scoped to CircleID, MemberID, keyID and nonce.

A nonce is consumed only after signature verification succeeds. The Provider retains the nonce until the signature can no longer be valid, including clock-skew margin.

Exact maximum signature age and clock-skew tolerance remain open parameters. Candidate values for review are a maximum five-minute validity window and at most one minute of future clock skew; these are not approved requirements.

A client retry after a lost response must create a new nonce and a new HTTP signature.

For an Append retry, the client reuses the same CDA-Message-ID and exact body bytes but signs the retry with a fresh nonce. The existing append idempotency contract returns the original receipt without creating a duplicate log entry.

An exact replay of a previously accepted signature nonce is rejected.

### 4.7 Key rotation

The profile should allow multiple key IDs per Member during a bounded transition period.

A normal rotation should be authorized by the current key and register a new public key. If the current key is lost, the replacement path must require an out-of-band Circle re-verification or a new Circle formation; the Provider must not invent an identity recovery mechanism.

The exact rotation endpoint, overlap period and lost-key recovery remain open until OI-02 is designed.

## 5. Security consequences

### If Ed25519 is selected

A compromised Provider that only has the public verification key cannot create a new valid HTTP request signature for a Member.

It can still:
- deny service;
- suppress or delay messages;
- expose traffic metadata;
- return incomplete data;
- equivocate about log state unless a future consistency-proof mechanism is added.

It cannot decrypt MLS payloads or forge an MLS-authenticated application message merely by controlling the Delivery Provider.

### If HMAC is selected

A compromised Provider holding the HMAC verification secret can create valid HTTP request signatures for that Member. MLS still prevents the Provider from creating a valid MLS-authenticated message without the MLS signing key, but the Provider can impersonate the Member for CDA transport operations.

This is a deliberate trust trade-off, not an implementation detail.

## 6. Accepted architectural direction

Use RFC 9421 HTTP Message Signatures with Ed25519, plus RFC 9530 Content-Digest, using a dedicated authorization key pair per Circle membership. The user explicitly accepted this direction on 2026-11-30.

This preserves accountless operation, no global identity provider, no global public-key directory, Circle-local key binding through physical/out-of-band pairing, no shared authorization secret held by the Provider, and a standard cross-platform HTTP signature format.

## 7. Remaining OI-01 decisions

OI-01 remains OPEN for profile completion, not for the accepted algorithm/key-scope decision:
1. Exact key registration and keyID structure.
2. Signature age and clock-skew limits.
3. Nonce length, uniqueness storage and expiry.
4. Exact covered-component ordering and Structured Fields test vectors.
5. Cross-platform private-key storage/library qualification.
6. Key rotation and lost-key recovery behavior.
7. Exact QR roster transcript binding remains OI-02.

## References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 9750 — The Messaging Layer Security (MLS) Architecture.
- RFC 9420 — The Messaging Layer Security (MLS) Protocol.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).

End of CDA-01A design study.

