# CP-01A — HTTP Endpoint Authentication Design Study

**Status:** Non-normative design note explaining the choice of HTTP endpoint authentication  
**Related issue:** OI-01 (resolved)  
**Related specification:** CP-0001, Sections 1.1, 2, 4 and 5

> This note explains the options considered for CirclePost HTTP endpoint authentication and why Ed25519 HTTP Message Signatures are used. The normative wire and key-lifecycle rules are in [CP-AP-001](../profiles/CP-AP-001-http-authentication.md) and [CP-KL-001](../profiles/CP-KL-001-authorization-key-lifecycle.md). This note MUST NOT be used as an implementation contract.

## 1. Problem statement

Every private CirclePost operation must establish that the caller is an authorized endpoint of the addressed Circle and that the request has not been altered or replayed outside the accepted request window.

The design must preserve the Circle product boundaries:

- no global user accounts;
- no global user directory;
- no global public-key directory;
- no central human identity provider;
- no application-domain identity or authorization semantics;
- one independently scoped endpoint identity per Circle membership;
- no Delivery Service access to MLS group secrets or application plaintext.

CircleID and MemberID are identifiers, not credentials. The Delivery Service needs a Circle-local authorization record for each Member.

## 2. Keep three cryptographic roles distinct

### 2.1 MLS member authentication

MLS credentials bind a member identity to the MLS signature key used to authenticate MLS protocol messages. MLS peers must apply a consistent credential validation policy.

RFC 9750 describes an abstract Authentication Service (AS). Its functions include issuing credentials and enabling clients to validate credential-to-key and credential-to-identity bindings. The AS need not be a global online account service: for a small, deliberately formed Circle, an out-of-band pairing and verification process can provide the trust bootstrap.

### 2.2 CirclePost HTTP endpoint authentication

This is a narrower transport authorization question:

> May this Circle-scoped Member endpoint invoke this CirclePost operation now?

The HTTP authorization key is not an MLS credential and MUST NOT be treated as proof of a human identity. It authorizes requests to the Delivery Service only.

### 2.3 MLS Delivery Service

The CirclePost Delivery Service routes and stores opaque MLS messages. It does not become the MLS Authentication Service merely because it verifies an HTTP request signature.

The initial KeyPackage / Welcome bootstrap is a separate formation question. Initial keying material is exchanged out of band during formation (CP-FP-001); CirclePost V1 provides no server-assisted bootstrap (CP-0001 Section 6.6). This note does not introduce a global key directory.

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
- The Delivery Service must retain a verifier-capable secret or use a token-verification scheme with additional complexity.
- Token leakage from logs, crash reports or diagnostics is particularly damaging.

**Assessment:** Not recommended as the CirclePost default. It is the simplest wire mechanism, but it does not provide the request-level integrity and replay controls desirable for an interoperable delivery protocol.

### 3.2 Candidate B — HMAC-SHA-256 HTTP Message Signatures

RFC 9421 supports HMAC-SHA-256 as an HTTP Message Signature algorithm. The client and Delivery Service share a secret for one Circle membership and sign the canonical HTTP signature base.

**Advantages**
- Symmetric cryptography.
- Standardized HTTP signature envelope.
- Can bind method, target URI, MemberID and body digest.
- No public key is required in the Delivery Service roster.

**Disadvantages**
- The same secret must be available to both signer and verifier.
- A Delivery Service that possesses the secret can generate valid request signatures itself.
- A compromise of the verifier side can therefore permit endpoint impersonation at the HTTP layer.
- The Delivery Service must protect per-member shared secrets, not merely store a one-way hash of them.

A single shared Circle-wide HMAC secret MUST NOT be used for all members: any member possessing it could impersonate every other member at the HTTP layer.

If HMAC is selected, the secret must be unique per CircleID, MemberID and keyID, and separate from all MLS key material.

**Assessment:** Considered but not selected. A Delivery Service holding the HMAC verification secret could impersonate a Member for CirclePost transport operations.

### 3.3 Candidate C — Ed25519 HTTP Message Signatures

RFC 9421 supports Ed25519 as a registered HTTP Message Signature algorithm.

Each Circle membership has a dedicated authorization key pair:

- private signing key remains on the Member endpoint;
- public verification key is stored in that Circle's roster at the Delivery Service;
- key identifier is scoped to the tuple CircleID, MemberID and keyID;
- no global lookup, user account or public-key directory is introduced.

The public key is not secret. Its presence in the Delivery Service's Circle-local roster does not make it a global identity directory. Ed25519 is listed as Active in the IANA HTTP Signature Algorithms registry.

**Advantages**
- The Delivery Service can verify requests but cannot create new valid signatures for a Member.
- The private key never leaves the endpoint.
- The Delivery Service operator stores no shared authentication secret.
- The wire format uses an existing IETF standard.
- The same profile can be implemented by Swift, Kotlin and alternative Delivery Service implementations.

**Disadvantages**
- Requires local private-key generation, storage and rotation.
- Requires a public-key binding during Circle formation.
- Platform library availability and key custody need qualification.
- The key must be distinct from the MLS signing key unless a separate security review approves key reuse.

**Decision:** Selected for CirclePost V1 architecture. It preserves the accountless and no-global-directory architecture while avoiding the verifier-impersonation property inherent in shared-secret authentication.

## 4. Recommended candidate profile

### 4.1 Standards

Use:

- RFC 9421 — HTTP Message Signatures;
- RFC 9530 — Digest Fields, specifically Content-Digest;
- Ed25519 as the fixed signature algorithm for the initial profile.

The CirclePost profile should not invent its own signature-base canonicalization or signature serialization.

### 4.2 Key scope and roster binding

Each Member endpoint generates a dedicated CirclePost HTTP authorization key pair.

The Delivery Service stores only:
- CircleID (through the enclosing Circle record);
- MemberID;
- keyID;
- algorithm identifier ed25519;
- public verification key;
- key status and lifecycle metadata.

The private key remains on the endpoint.

The authorization key pair MUST be logically separate from the MLS credential signing key pair. The two keys serve different protocol domains and have different compromise and rotation lifecycles.

The Circle Formation Profile (CP-FP-001) binds the public authorization key to the Member's confirmed roster entry. The Delivery Service does not independently assert a human identity or issue an MLS identity credential.

### 4.3 Proposed request fields

The HTTP fields are:

- CirclePost-Member-ID: Circle-scoped MemberID;
- Content-Digest: RFC 9530 digest of the exact HTTP content bytes;
- Signature-Input: RFC 9421 signature metadata and covered components;
- Signature: RFC 9421 signature value.

The MemberID header is not secret. It selects a candidate roster entry; it does not grant access.

### 4.4 Proposed signature coverage

The covered components and their order are fixed by CP-AP-001:

- @method;
- @target-uri;
- circlepost-member-id;
- for a request with HTTP content, content-digest (with the `sf` parameter) followed by content-type;
- for Append only, circlepost-message-id.

The @target-uri component binds the authority, path (including CircleID) and query string. A deployment must ensure that proxy routing does not silently change the target URI used for verification.

The signature parameters MUST include:

- keyid: Circle-local authorization key identifier;
- created: signature creation time;
- expires: signature expiry;
- nonce: fresh per-request random value;
- tag: the fixed profile tag circlepost-v1.

The Ed25519 algorithm is fixed by the Circle-local authorization-key record. The RFC 9421 `alg` parameter MUST be omitted because the algorithm is determined by the key material and CirclePost profile. Clients and Delivery Services MUST NOT negotiate down to HMAC or bearer authentication.

### 4.5 Content digest

Every request carrying HTTP content MUST carry Content-Digest using SHA-256. A bodyless request carries no Content-Digest and no Content-Type.

The Delivery Service must recompute the digest from the received HTTP content bytes and compare it with the supplied field. It must also verify the HTTP Message Signature over the digest field.

The RFC 9530 HTTP field uses Structured Fields byte-sequence serialization, i.e. standard Base64 between colons (for example `sha-256=:...:`). CirclePost JSON receipt fields use unpadded base64url for the same digest bytes. These encodings MUST NOT be confused.

### 4.6 Replay protection

The profile uses:

- created and expires to bound signature validity;
- a fresh random nonce for every signed request;
- a service-side replay cache scoped to CircleID, MemberID, keyID and nonce.

A nonce is consumed only after signature verification succeeds. The Delivery Service retains the replay record through the signature's `expires` time.

CP-AP-001 fixes a maximum signature lifetime and age of 300 seconds, at most 60 seconds of future `created` tolerance and strict expiry without grace period.

A client retry after a lost response must create a new nonce and a new HTTP signature.

For an Append retry, the client reuses the same CirclePost-Message-ID and exact body bytes but signs the retry with a fresh nonce. The existing append idempotency contract returns the original receipt without creating a duplicate log entry.

An exact replay of a previously accepted signature nonce is rejected.

### 4.7 Key rotation

Rotation is two-phase (CP-KL-001): the current active key registers a new public key, which becomes active only after it proves possession in a confirmation request; the old key is then retired. A pending replacement expires 3600 seconds after registration.

If the current key is lost, the Member establishes a new Circle through out-of-band formation, unless an already committed rotation can be completed with its retained pending key (CP-KL-001 section 4). The Delivery Service does not invent an identity recovery mechanism.

## 5. Security consequences

### If Ed25519 is selected

A compromised Delivery Service that only has the public verification key cannot create a new valid HTTP request signature for a Member.

It can still:
- deny service;
- suppress or delay messages;
- expose traffic metadata;
- return incomplete data;
- equivocate about log state unless a future consistency-proof mechanism is added.

It cannot decrypt MLS payloads or forge an MLS-authenticated application message merely by controlling the Delivery Service.

### If HMAC is selected

A compromised Delivery Service holding the HMAC verification secret can create valid HTTP request signatures for that Member. MLS still prevents the Delivery Service from creating a valid MLS-authenticated message without the MLS signing key, but the Delivery Service can impersonate the Member for CirclePost transport operations.

This is a deliberate trust trade-off, not an implementation detail.

## 6. Accepted architectural direction

Use RFC 9421 HTTP Message Signatures with Ed25519, plus RFC 9530 Content-Digest, using a dedicated authorization key pair per Circle membership.

This preserves accountless operation, no global identity provider, no global public-key directory, Circle-local key binding through physical/out-of-band pairing, no shared authorization secret held by the Delivery Service, and a standard cross-platform HTTP signature format.

## 7. Status after OI-01 resolution

OI-01 is resolved for CirclePost V1: the normative rules are CP-AP-001 and CP-KL-001, the roster binding of the public key is CP-FP-001, and cross-platform private-key custody is a client implementation qualification.

## References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 9750 — The Messaging Layer Security (MLS) Architecture.
- RFC 9420 — The Messaging Layer Security (MLS) Protocol.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).

End of CP-01A design note.

