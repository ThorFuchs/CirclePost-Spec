# CP-CA-001 — Client admission for Circle creation

**Status:** Normative optional profile, frozen with this edition; it changes only through numbered errata. Not a qualification. The design rationale is recorded in [RATIONALE.md](../RATIONALE.md); the errata in force are listed in [errata/README.md](../errata/README.md).
**Profile identifier:** `circlepost-client-admission-v1`; optional feature `client-admission`.
**Edition:** 0.1.0-draft.23 (service-assigned CircleIDs, formation routes under `/v1/formations/{formationID}`).

The keywords MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174.

## 1. Purpose and non-goals

This profile lets a Delivery Service restrict the creation of Circles, and optionally the activation of Memberships, to client software admitted by its operator. Its purpose is bounding namespace and storage abuse (CP-RL-001 §6).

It is not:
- a user account or a global identity (CP-0001 §1.2);
- an authorization for any operation other than those in §5;
- a confidentiality mechanism.

A Delivery Service that does not advertise this profile admits every client.

Admission proves possession of a token that was issued against evidence. It does not prove that a particular person or device is behind a request. Section 8 states the limits.

## 2. Discovery

A Delivery Service that supports the profile adds `client-admission` to `supportedOptionalFeatures` and the object `clientAdmission` to `GET /v1/capabilities`:

```json
"clientAdmission": {
  "profile": "circlepost-client-admission-v1",
  "required": ["provision"],
  "attesters": ["apple-app-attest", "android-key-attestation", "enrollment-token"],
  "tokenType": 2,
  "issuerKeys": [
    { "tokenKeyID": "<b64url 32 bytes>", "publicKey": "<b64url DER SubjectPublicKeyInfo, RSASSA-PSS 2048>", "notAfter": 1767225600 }
  ],
  "issuance": {
    "maxTokensPerRequest": 8,
    "tokensPerCredentialPerDay": 20,
    "requestsPerMinute": 600
  },
  "newCirclesPerHour": 1000
}
```

The fields:

| Field | Meaning |
|---|---|
| `required` | Exactly `["provision"]` or `["provision","activation"]`. |
| `attesters` | A nonempty subset of the attester names in §4.3. Which apps an attester accepts is operator configuration and is not advertised. |
| `tokenType` | Exactly 2: RFC 9578 §6, Blind RSA 2048, RSABSSA-SHA384-PSS-Deterministic (RFC 9474). |
| `issuerKeys` | Contains one or two keys, ordered by `notAfter`. `tokenKeyID` is SHA-256 of the DER SubjectPublicKeyInfo, as in RFC 9578 §6.5. `notAfter` is a CirclePost UTC second. A Delivery Service MUST NOT advertise more than two keys at once. This bounds the key-partitioning (tagging) of clients that RFC 9576 §6 describes. |
| `issuance` | Contains positive safe integers. `requestsPerMinute` is the namespace-wide bound of §4.5. |
| `newCirclesPerHour` | A positive safe integer: the namespace-wide bound on first provisions that are admitted per fixed UTC hour (floor(now/3600)). It applies in addition to `namespaceCapacity`. |

A client MUST treat a change of `required` or `attesters` like any other change of the Delivery Service offer pinned for that origin. Rotation of `issuerKeys` within the two-key bound is ordinary.

## 3. Admission token

The token is the RFC 9577 §2.2 `Token` structure for token type 0x0002. Its fixed TokenChallenge (RFC 9577 §2.1) is:

- `token_type` = 0x0002;
- `issuer_name` = the authority of the Delivery Service's pinned origin;
- `redemption_context` = empty;
- `origin_info` = the same authority.

The challenge is fixed per Delivery Service, so a client MAY obtain tokens before it needs them. The `challenge_digest` is SHA-256 over the encoded challenge. The `nonce` is 32 random bytes chosen by the client.

On a request, the token is carried as `CirclePost-Admission-Token: <base64url Token, unpadded>`. The value is 472 characters for type 2 (354 bytes). The field is not a covered component of the CirclePost signature: the CP-AP-001 §6 component list stays unchanged. It is a single-use bearer value, protected by TLS and the spent-token set. The field MUST NOT be sent in `Authorization` (CP-AP-001 §13).

## 4. Issuance

### 4.1 Endpoint

`POST /v1/admission/tokens`:
- `Content-Type: application/json`;
- body ≤ `maxControlBodyBytes`;
- no CirclePost proof.

The CP-AP-001 §13 ingress rules apply, including the message framing and the refusal of `CirclePost-Message-ID`. The request carries no `CirclePost-Member-ID`, `Signature-Input`, `Signature` or `Content-Digest`: CP-AP-001 §7 does not apply, and a request with one of these fields gets generic 400. `Transfer-Encoding` without `Content-Length` is allowed, as on every operation with content.

Request body (canonical RFC 8785 JCS):

```json
{
  "attester": "apple-app-attest",
  "issuedAt": 1765450000,
  "tokenKeyID": "<b64url>",
  "blindedMessages": ["<b64url 256 bytes>", "..."],
  "evidence": { }
}
```

`blindedMessages` has 1 to `maxTokensPerRequest` entries, each the RFC 9578 §6.1 `blinded_msg`.

The request digest binds the evidence to this exact request:

```
requestDigest = SHA-256(P("CirclePost/admission/1/issuance", {attester, issuedAt, tokenKeyID, blindedMessages}))
```

Here `P(label, v) = label ‖ 0x00 ‖ JCS(v)`, as in CP-PC-001.

`issuedAt` MUST be within the CP-AP-001 signature time window of trusted Delivery Service time. The Delivery Service keeps each accepted `requestDigest` until the window has passed and rejects a repetition.

### 4.2 Response

`200` with:

```json
{ "tokenKeyID": "<b64url>", "blindSignatures": ["<b64url 256 bytes>", "..."] }
```

`blindSignatures` is in request order. The client finalizes each token (RFC 9474 `Finalize`) and MUST verify it against the advertised key before storing it.

### 4.3 Attesters and evidence

The operator configures, per admitted client: the Apple app IDs (`TEAMID.bundleID`), the Android package names with their signing-certificate SHA-256 digests, and the enrollment tokens. Trust roots are configured, not hard-coded, so that root rotations need no profile change.

**`apple-app-attest`.** The `evidence` is one of:
- `{"kind":"attestation","keyID":"<b64>","attestation":"<b64 CBOR>"}`, the first use of a key. The Delivery Service performs Apple's documented attestation validation with `clientDataHash = requestDigest`:
  - the certificate chain leads to the configured App Attestation root;
  - the nonce extension equals SHA-256(authData ‖ clientDataHash);
  - the key identifier matches;
  - `rpIdHash` matches a configured app ID;
  - the counter is 0;
  - the AAGUID is production, or development where the operator allows it.

  It then stores the credential: its public key, app ID and counter.
- `{"kind":"assertion","keyID":"<b64>","assertion":"<b64 CBOR>"}` for later refills. The signature over SHA-256(authenticatorData ‖ clientDataHash) must verify under the stored key, `rpIdHash` must match, and the counter must be greater than the stored one.

A second attestation for a stored `keyID` is rejected.

**`android-key-attestation`.** The `evidence` is one of:
- `{"kind":"attestation","certificateChain":["<b64 DER>", "..."]}`:
  - the chain leads to a configured Google attestation root;
  - no certificate is listed as revoked in the operator's current copy of the attestation status list;
  - the leaf's KeyDescription has `attestationChallenge = requestDigest` and `attestationSecurityLevel` TrustedEnvironment or StrongBox;
  - the `attestationApplicationId` names a configured package with a configured signing-certificate digest;
  - an operator-configured policy on `verifiedBootState` is satisfied.
- `{"kind":"assertion","keyHash":"<b64url SHA-256 of the leaf SubjectPublicKeyInfo>","signature":"<b64 ECDSA P-256 DER>"}` for refills with the same Keystore key: an ECDSA signature over `requestDigest`, verified with the stored key.

**`enrollment-token`.** The `evidence` is `{"token":"<b64url 32 bytes>"}`. The value is an operator-issued random secret. The Delivery Service stores only SHA-256 of the token, together with an optional expiry and revocation state. The token itself may be shipped in a build, handed to testers or sent as an invitation. Its strength is that of a shared secret.

### 4.4 Credential state

A credential is:
- an App Attest key ID;
- an Android leaf key hash; or
- an enrollment-token hash.

The Delivery Service stores per credential only its verification state and its daily issuance count. It MUST NOT store the credential with any CircleID, MemberID or token nonce. It SHOULD delete a credential that has not been used for 30 days. Its next use is then a new attestation.

### 4.5 Bounds and errors

Cheap checks come first: size, JSON shape, `issuedAt`, the replay digest and the global bound. Certificate-chain and signature verification follow.

- More than `requestsPerMinute` issuance requests in the current UTC minute, across the namespace: `429 circlepost.rate_limited` with Retry-After.
- More than `tokensPerCredentialPerDay` tokens for one credential in the UTC day: `429 circlepost.rate_limited` with Retry-After to the next UTC day. A request that would exceed the count is rejected whole.
- Any evidence failure, an unknown `tokenKeyID`, an expired key, an unadvertised attester, an `issuedAt` outside the window of §4.1 or a repeated `requestDigest`: `403 circlepost.admission_rejected`, without detail.
- Malformed request: `400 circlepost.invalid_request`.
- Uncertain state: `503 circlepost.delivery_service_unavailable`.

## 5. Redemption

### 5.1 Provisioning

For a `PUT /v1/formations/{formationID}` that would perform a first provision (CP-RL-001 §6):

1. After the creator proof and the descriptor are verified (CP-AP-001 §15 steps 1–3), and before the live slot is reserved, the Delivery Service requires exactly one `CirclePost-Admission-Token`.
2. It verifies:
   - `token_type` = 2;
   - a currently advertised `token_key_id`;
   - the fixed `challenge_digest`;
   - the RSASSA-PSS `authenticator` (RFC 9578 §6.4).
3. It checks that the nonce has not been spent and that the current `newCirclesPerHour` window has room.
4. In the same transaction as the reservation and the generation of the CircleID, it inserts the nonce with `(token_key_id, nonce)` into the spent set and increments the window.

Missing, malformed, invalid or spent tokens all return the single code `403 circlepost.admission_required`, so that the response is no oracle. A full `newCirclesPerHour` window returns `503 circlepost.delivery_service_unavailable` with Retry-After to the next hour. A denial reserves nothing.

An identical authorized provision retry for a formation that already has a record (CP-AP-001 §16) does not evaluate the field and consumes no token.

### 5.2 Activation

If `required` contains `activation`, the same check applies to a Member's first accepted `POST /v1/formations/{formationID}/activation`, after its proof admission and before the activation is recorded. The nonce is inserted into the same spent set as in §5.1, in the same transaction that records the activation. A Delivery Service that cannot perform this insertion atomically with recording the activation MUST NOT advertise `activation` in `required`. Retries of an already recorded activation do not evaluate the field. A failed check returns `403 circlepost.admission_required`. The proof admission stays consumed, as for every other later denial (CP-RL-001 §3).

### 5.3 Spent set

The spent set is one set per Delivery Service namespace, shared by provisioning and activation. It holds `(token_key_id, nonce)` until the key's `notAfter` plus 300 seconds. After that, tokens of that key are rejected anyway. Its size is bounded by the tokens issued per key period. Uncertainty about the spent set is `503`, never acceptance.

## 6. Privacy requirements

1. The Delivery Service MUST NOT record any association between issuance (credential, requestDigest, time, network address) and redemption (token nonce, CircleID). Logs follow CP-0001 §5.8.
2. Each key the Delivery Service advertises is used for all clients. Per-client keys are forbidden.
3. A client keeps tokens per pinned origin and per local profile. It uses a separate attestation credential per local profile, so that profiles stay unlinkable (CSDK-LP-001).
4. Admission adds no new identifier to CirclePost requests other than the single-use token.

## 7. Relation to other parts

- Push: unchanged. Native push credentials are already bound to the operator's apps (CP-0001 §7).
- Envelope deployments that authenticate users or devices before the Delivery Service are outside this profile. They follow the non-normative [CP-02B](../design-notes/CP-02B-deployment-envelope.md).
- All other CirclePost rules, limits and error orders stay as they are.

## 8. Limits of the guarantee

- Attestation proves a genuine app on genuine hardware. It does not bound how many credentials one device can create.
- Enrollment tokens can be passed on.
- Issuance quotas and `newCirclesPerHour` bound the rate of abuse; they do not prevent it.
- Pre-authentication network protection (CP-RL-001 §3) remains mandatory, including for the issuance endpoint.

## 9. Qualification

All catalogue evidence is NOT_RUN. Implementations exist in CirclePost-SDK (Swift and Kotlin clients), CirclePost-Server (provision and activation) and the CirclePost-Cloudflare local harness (provision only). Their development interop runs are implementation evidence, not conformance. Open:
- token vectors against RFC 9578 test vectors as catalogue evidence;
- App Attest on a physical iPhone;
- Key Attestation on an Android device;
- a qualified run of the enrollment-token path;
- activation redemption on the Cloudflare deployment, which needs §5.2 atomicity.
