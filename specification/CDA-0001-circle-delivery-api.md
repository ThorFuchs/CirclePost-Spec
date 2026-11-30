# CDA-0001: Circle Delivery API

**A REST Protocol for Private, End-to-End Encrypted Communication Circles**

| Field | Value |
|---|---|
| Document | CDA-0001 |
| Version | 0.1.0-draft.2 |
| Status | Working Draft |
| Date | 2026-11-30 |
| API namespace | `/v1` |
| Optional module | CDA-PUSH |
| Reference provider | CircleCloudflare |
| Intended audience | SDK authors, Delivery Provider implementers, security reviewers |

> This document is a working specification, not an approved IETF RFC or W3C Recommendation. Open decisions are listed in [OPEN-ISSUES.md](OPEN-ISSUES.md). A provider MUST NOT claim CDA V1 conformance while mandatory profile decisions or conformance requirements remain unimplemented.

## Abstract

The Circle Delivery API (CDA) specifies a minimal HTTPS REST service for private, end-to-end encrypted Communication Circles.

A Circle is a deliberately established group of two or more cryptographically authenticated endpoints. Each Circle has a Circle-scoped membership roster and a persistent, ordered message log. Members retrieve messages non-destructively using independent local cursors.

CDA defines Circle provisioning and activation, endpoint authorization, append-only message delivery, ordered retrieval, log-head and retention-gap reporting, targeted MLS Welcome transport as an optional capability, and Circle leave/closure behavior.

CDA-PUSH is an OPTIONAL module within the same API endpoint and version namespace. It provides generic, content-free wake-up notifications through native platform providers such as APNs and FCM. Pull remains authoritative; Push is never required for Core conformance.

The Delivery Provider is an MLS Delivery Service. It MUST treat MLS messages as opaque bytes and MUST NOT decrypt application messages, generate MLS group secrets or interpret application-domain semantics.

## 1. Conventions and terminology

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **NOT RECOMMENDED**, **MAY** and **OPTIONAL** are to be interpreted as normative requirements.

### 1.1 Definitions

- **Circle:** A private communication group with a CircleID, a fixed active roster for the initial profile, and one persistent ordered log.
- **Member:** A cryptographically authenticated application endpoint within one Circle.
- **MemberID:** An opaque identifier scoped to exactly one Circle. It is not a global person or account identifier.
- **CircleID:** An opaque identifier for a Circle. It is an address, not an authorization credential.
- **HTTP Authorization Key:** A dedicated Ed25519 key pair for one Member's CDA HTTP requests. Its private key remains on that endpoint; its public verification key is registered only in the corresponding Circle roster. It is distinct from MLS credentials and MLS private keys.
- **MLS message:** A protocol message protected according to MLS RFC 9420. CDA does not define or modify its cryptographic content.
- **Circle Log:** The persistent, ordered sequence of appended MLS messages for a Circle.
- **Sequence:** A monotonically increasing, Circle-local position assigned by the Provider when a message is committed to the log.
- **Cursor:** A client-maintained sequence position. A fetch request with cursor N asks for entries with sequence strictly greater than N.
- **Retention Floor:** The lowest sequence still retained. For an empty log, the floor is 1.
- **Append receipt:** Evidence that the Provider durably committed an opaque message to the Circle Log. It is not evidence of delivery, reading or acceptance.
- **Welcome:** An MLS Welcome message intended for a specific joining Member.
- **Push Subscription:** An optional Circle-scoped association between a Member endpoint and a native notification destination.
- **Delivery Provider:** An implementation of this specification.

### 1.2 Identity boundaries

CDA MUST NOT require global user accounts, usernames, email addresses, telephone numbers, global user directories or social graphs.

A MemberID MUST be unique only within its Circle. The same human may use unrelated MemberIDs and display names in different Circles. The Provider MUST NOT infer that memberships in different Circles belong to the same person.

CircleID and MemberID MUST NOT be sufficient to authorize a request. Possession of an identifier is not proof of membership.

Endpoint credentials MUST be Circle-scoped. The exact proof format is an open issue (OI-01).

## 2. Architecture and security boundaries

### 2.1 Responsibilities

CDA separates three responsibilities:

1. **Client / MLS endpoint:** Owns MLS credentials, private keys, group state, epoch processing, application semantics and local durable state.
2. **Delivery Provider:** Owns Circle-scoped HTTP authorization, message persistence, append ordering, retrieval, declared retention and optional Push dispatch.
3. **Push platform:** APNs or FCM transports a generic best-effort wake-up indication. It does not transport CDA messages.

### 2.2 Delivery Service boundary

The Provider acts as an MLS Delivery Service as described by RFC 9750.

The Provider MUST NOT:
- possess MLS group secrets, MLS client private keys or CDA HTTP authorization private keys;
- decrypt or inspect MLS application messages;
- alter, normalize, re-encode or re-sign opaque MLS payload bytes;
- make MLS epoch or cryptographic validity decisions;
- infer human reading, agreement, responsibility or acceptance;
- store or project application-domain entities such as horses, JournalItems, tasks, matters or agreements.

The Provider MAY validate transport framing, payload size, request authentication and Circle membership. It MUST NOT claim that such validation establishes MLS message validity.

### 2.3 Ordering

The Provider MUST assign each accepted Circle message one unique, monotonically increasing sequence number. Assignment and durable append MUST be atomic.

The sequence order is the Provider's serialization order. It MUST NOT be represented as the sender's event time, human causality, or a globally synchronized wall-clock order.

A Circle Log provides a common transport order to all Members. Each Member's local application and MLS state remains independent.

### 2.4 Pull-first model

Core communication MUST work when Push is unsupported, disabled, denied by the operating system, delayed, throttled or lost.

Clients MUST be able to fetch the Circle Log on application launch, foreground activation, explicit refresh and other locally scheduled opportunities. Push MUST NOT be used as the source of truth.

## 3. Protocol versioning and provider discovery

### 3.1 Base URI

The initial API namespace is `/v1`. Core Delivery and CDA-PUSH MUST use the same provider origin, version namespace and Circle-scoped authorization model.

All network operations MUST use HTTPS. TLS 1.2 is the minimum deployment baseline; TLS 1.3 is RECOMMENDED.

### 3.2 Capability discovery

`GET /v1/capabilities` is public and MUST NOT require Member authentication.

The response MUST describe:
- CDA protocol and supported major version;
- supported Core features in `supportedCoreFeatures`;
- supported optional features in `supportedOptionalFeatures`;
- maximum message size, maximum page size and maximum roster size;
- the Provider's minimum retention guarantee and retention policy;
- whether targeted Welcome delivery is supported;
- whether CDA-PUSH is supported, including supported platforms and modes.

A Provider MUST NOT advertise a feature that it has not implemented and qualified. A client MUST NOT assume an optional feature that the Provider has not advertised.

A Core-conformant Provider MUST advertise all mandatory Core features. A development scaffold MUST NOT advertise Core conformance.

### 3.3 Version compatibility

The major version is encoded in the URL path. Additive optional fields MAY be introduced within a major version if older clients can safely ignore them. A change that alters required behavior, field meaning, authentication semantics or cursor semantics requires a new major version.

Unknown required features MUST cause a client to fail closed. Unknown optional features MAY be ignored.

## 4. Circle identity, provisioning and activation

### 4.1 Identifiers

CircleID and MemberID are opaque identifiers. Implementations SHOULD generate at least 128 bits of unpredictable identifier material. Identifiers are not secrets and MUST NOT be treated as credentials.

### 4.2 Provisioning

`PUT /v1/circles/{circleID}` provisions a Circle in `pending` state.

The request contains:
- a roster commitment;
- the initial roster of MemberIDs;
- one Circle-scoped Ed25519 authorization public-key record for each Member. Each record contains an opaque keyID, the fixed algorithm identifier ed25519 and the raw 32-octet public verification key. Private-key material MUST NOT be included.

The roster commitment is an opaque client-computed commitment to the exact initial roster and formation context. The Provider stores and compares it; it does not interpret it as an MLS credential or verify the MLS group state.

The provisioning request MUST be idempotent. Repeating the same CircleID and identical provisioning content MUST return the existing pending Circle. Reusing the same CircleID with different provisioning content MUST return `409 Conflict`.

The exact roster canonicalization, QR transcript, activation proof and MLS binding are open issues (OI-02). The authorization public key MUST be included in the roster commitment so a Provider cannot silently substitute a different key without causing a commitment mismatch.

### 4.3 Activation confirmation

`POST /v1/circles/{circleID}/activation` records an explicit confirmation from the authenticated Member.

Each initial Member MUST confirm the same roster commitment. The Provider MUST NOT activate the Circle until every roster Member has submitted a valid confirmation for that exact commitment.

Before all confirmations are present, the Provider returns `202 Accepted` and reports `pending`. After the final required confirmation, it returns `200 OK` and reports `active`.

The Provider verifies endpoint authorization and equality of the submitted commitment. It does not verify the cryptographic correctness of MLS state; that remains a client responsibility.

### 4.4 Fixed-roster profile

After activation, the initial roster is fixed for CDA V1. The Provider MUST NOT offer arbitrary member-add or member-remove operations under this profile.

A changed participant composition requires a new Circle with a new CircleID and a fresh MLS group state. Existing locally held information is not automatically copied into the new Circle.

### 4.5 Circle state

The Provider MUST expose one of:
- `pending`: formation is incomplete;
- `active`: members may append and retrieve messages;
- `closed`: no new messages may be appended.

A closed Circle MAY continue to serve retained messages to Members whose access has not been revoked by a leave operation.

## 5. Authentication and authorization

### 5.1 Member identity and scope

All Circle-specific operations MUST authenticate a Member and authorize that Member for the requested Circle and operation.

The request identifies the Member using the `CDA-Member-ID` header. This value is an opaque MemberID scoped to the Circle addressed by the request target. It is not secret and MUST NOT be accepted as proof of authorization by itself.

### 5.2 Dedicated Circle-scoped Ed25519 authorization keys

Each Circle membership MUST have a dedicated Ed25519 HTTP authorization key pair generated by that Member endpoint.

- The private signing key MUST remain on the Member endpoint and MUST NOT be sent to the Provider.
- The Provider stores only the public verification key and its Circle-local key metadata.
- A key is resolved only within the tuple (CircleID, MemberID, keyID).
- The public key MUST NOT be published in a global directory or reused as a global user identity.
- The authorization key pair MUST be logically and cryptographically separate from the MLS credential signing key pair.

The public verification key is bound to the Member's roster entry during explicit QR/out-of-band Circle formation. The members MUST verify the same roster commitment through that trusted formation process. The exact transcript, canonicalization, confirmation and recovery procedure remain part of OI-02.

An Ed25519 public key is represented as its raw 32-octet RFC 8032 public-key value. Its JSON representation in CDA provisioning is unpadded base64url. The Provider MUST reject malformed key encodings and MUST NOT accept private-key material in a provisioning request.

### 5.3 HTTP Message Signatures

Protected CDA requests MUST use HTTP Message Signatures as specified by RFC 9421.

The request MUST carry:
- `CDA-Member-ID`: the Circle-scoped MemberID;
- `Signature-Input` and `Signature`: the RFC 9421 signature metadata and signature value;
- `Content-Digest` for every request that carries HTTP content, computed over the actual message content according to RFC 9530.

The signature MUST cover at least:
- `@method`;
- `@target-uri`;
- `cda-member-id`;
- `content-digest` when present;
- `content-type` when present.

The signature parameters MUST identify the Circle-local authorization key using `keyid` and MUST include `created`, `expires`, `nonce` and `tag`. The CDA profile tag is `cda-v1`.

The Ed25519 algorithm is fixed by the registered authorization-key record. The `alg` signature parameter MUST be omitted; clients and providers MUST NOT use runtime algorithm negotiation or downgrade to HMAC or bearer authentication for this profile. This follows the RFC 9421 model in which the algorithm can be determined from key material and application policy.

`Content-Digest` MUST use the RFC 9530 Structured Fields byte-sequence serialization. The HTTP field value for SHA-256 therefore uses the `sha-256=:...:` form with standard Base64 byte-sequence encoding. This is distinct from the unpadded base64url encoding used for digest bytes in CDA JSON objects.

For a request without HTTP content, `Content-Digest` is not required; the method, target URI and MemberID remain covered by the signature.

The exact `keyid` format, key-registration exchange, covered-component ordering, maximum signature age, clock-skew tolerance, nonce length and replay-cache retention remain OI-01 profile parameters. Until those parameters are finalized, implementations MUST fail closed rather than invent incompatible defaults.

### 5.4 Replay protection and retries

Every signed request MUST carry a fresh, single-use nonce. A Provider MUST reject a previously accepted nonce within the validity period of the associated signature.

The Provider MUST verify the signature, time bounds and key status before consuming the nonce. Nonce acceptance and consumption MUST be atomic to prevent concurrent replay races. Replay-cache scope is at least (CircleID, MemberID, keyID, nonce).

Exact time windows and nonce retention parameters remain open under OI-01.

A retry after a lost response MUST use a new nonce and a new HTTP signature. For an Append retry, the client MUST reuse the same CDA-Message-ID and exact body bytes so the existing append-idempotency contract returns the original receipt without appending a duplicate.

### 5.5 Key lifecycle

The Member endpoint owns its private-key lifecycle. The Provider stores only public verification keys and key status.

Key rotation, overlapping key validity, key revocation, lost-device recovery and replacement-key authorization MUST be specified by the CDA Authentication Profile and Circle Formation Profile before production use. The Provider MUST NOT invent a global identity-recovery mechanism.

### 5.6 Separation from MLS credentials

CDA HTTP authorization proves permission to invoke a Delivery Provider operation. It does not establish human identity, professional authority or application-domain permissions.

MLS credentials continue to authenticate MLS protocol messages. The Provider MUST NOT treat a valid HTTP signature as proof that an MLS message is cryptographically valid, and MUST NOT treat an MLS credential as a substitute for the CDA HTTP authorization key.

### 5.7 Information minimization

A Provider SHOULD return indistinguishable `404 Not Found` responses for an unknown Circle and a Circle the authenticated Member is not authorized to discover, where practical, to reduce membership enumeration.

## 6. Core Delivery API

### 6.1 Append

`POST /v1/circles/{circleID}/messages`

The request body is the exact opaque MLS message byte sequence with media type `application/octet-stream`.

The request MUST include `CDA-Message-ID`, a sender-generated identifier unique within the scope `(CircleID, MemberID)`.

The Provider MUST:
1. authenticate and authorize the sender;
2. verify that the Circle is active;
3. enforce the advertised message-size and rate limits;
4. compute SHA-256 over the exact request-body bytes;
5. atomically assign the next sequence and persist the exact bytes and required transport metadata;
6. return an append receipt only after durable commit.

The Provider MUST NOT inspect the MLS message body.

#### 6.1.1 Idempotency

If the same authenticated Member retries the same CDA-Message-ID with byte-identical content, the Provider MUST return the original append receipt and MUST NOT append a duplicate.

If the same Member reuses a CDA-Message-ID with different bytes, the Provider MUST return `409 Conflict` with `cda.message_id_conflict`.

The unique idempotency scope is `(CircleID, MemberID, CDA-Message-ID)`.

#### 6.1.2 Append receipt

The receipt contains:
- CDA-Message-ID;
- assigned sequence as an unsigned decimal string;
- a payload digest object whose algorithm is `sha-256` and whose digest value is unpadded base64url encoding of the 32 digest bytes;
- Provider storage timestamp in RFC 3339 UTC form.

The receipt proves Provider persistence only. It MUST NOT be described as proof that any other Member received, read, decrypted, processed or accepted the message.

### 6.2 Fetch

`GET /v1/circles/{circleID}/messages?after={cursor}&limit={limit}`

`after` is REQUIRED and is an unsigned decimal string. The initial cursor is `0`. The operation returns retained messages with sequence strictly greater than `after`.

`limit` is OPTIONAL. The Provider MUST cap it at the advertised maximum page size.

The response MUST include:
- ordered messages with exact payload bytes represented as base64url;
- `nextCursor`;
- `headAtRead`;
- `retentionFloorAtRead`;
- `hasMore`.

The Provider MUST take a consistent snapshot of the returned page and its head/floor metadata.

`nextCursor` is the sequence of the last returned message. If no messages are returned, it equals the requested `after` value.

`hasMore` is true if `nextCursor` is less than `headAtRead`.

Retrieval is non-destructive. Repeating a fetch MUST NOT change the log or make a message unavailable to another Member.

A client MUST NOT advance its durable local cursor beyond messages whose MLS processing and local persistence have completed successfully.

### 6.3 Sequence semantics

Sequences start at 1 and increase monotonically within a Circle. Sequence values MUST be serialized as decimal strings in JSON to avoid integer precision loss across platforms.

Sequence numbers MUST NOT be reused, even after retention deletes old entries.

The Provider MUST serialize concurrent appends so every Member observes the same total log order.

### 6.4 Log head

`GET /v1/circles/{circleID}/head`

The response contains:
- Circle state;
- current head sequence;
- current retention floor;
- minimum retention guarantee.

For an empty Circle Log, `head` is `0` and `retentionFloor` is `1`.

If no messages remain retained but historical sequences existed, `retentionFloor` is `head + 1`.

### 6.5 Retention and cursor gaps

The Provider MUST publish a minimum retention guarantee in `GET /v1/capabilities`. It MUST NOT silently shorten that guarantee for already accepted messages, except where a separately documented legal or security emergency policy applies.

A fetch request has a retention gap if `after + 1` is less than the current retention floor.

In that case the Provider MUST return `410 Gone` with problem code `cda.cursor_expired`. It MUST NOT silently skip the missing range.

If `after` is greater than the current head, the Provider MUST return `400 Bad Request` with `cda.cursor_ahead`.

A client that encounters a retention gap MUST treat its retrieved transport history as incomplete. It MUST NOT silently continue an MLS state that may have missed required Commit or other state-changing messages. A new Circle or a separately qualified MLS recovery procedure may be required.

Exact retention duration and backup-erasure policy remain open (OI-05).

### 6.6 Targeted Welcome delivery (OPTIONAL capability)

A Provider MAY advertise `welcome-delivery`.

If supported:
- `POST /v1/circles/{circleID}/welcomes` stores an opaque MLS Welcome targeted to one roster MemberID;
- `GET /v1/circles/{circleID}/welcomes?after={cursor}` returns only Welcome messages addressed to the authenticated Member;
- Welcome retrieval is non-destructive and uses a recipient-scoped cursor;
- Welcome bytes MUST NOT be exposed to other Members;
- Welcome storage and expiry MUST be disclosed by the Provider.

The Provider MUST NOT parse or decrypt Welcome content. A Welcome receipt identifies the WelcomeID, intended recipient, recipient-scoped sequence and storage timestamp. A Welcome page uses the same exclusive cursor, snapshot-head and retention-gap rules as the Circle Log, but its sequence space is scoped to the recipient.

The precise invitation-capability and pending-roster lifecycle is open (OI-03). Clients MAY instead exchange Welcome data out of band where the formation profile permits.

### 6.7 Leave and closure

`POST /v1/circles/{circleID}/leave` is an explicit operation by an authenticated Member.

Under the fixed-roster profile, a successful leave:
- marks the requesting Member as departed;
- revokes that Member's future Provider access;
- transitions the Circle to `closed`;
- prevents further appends;
- leaves retained history available to remaining authorized Members until normal retention expiry.

The Provider MUST NOT claim that leave deletes information already retrieved by the departing Member.

Because membership is fixed, remaining Members MUST establish a new Circle to continue communication with a changed roster. The exact atomicity and closure receipt are specified in the implementation profile before V1 finalization (OI-04).

## 7. Optional CDA-PUSH module

### 7.1 Status and namespace

CDA-PUSH is OPTIONAL and belongs to the same CDA protocol, API origin, `/v1` namespace, authorization model and error model.

A Provider without Push remains fully conformant to mandatory CDA Core. A client MUST discover Push capability before using Push operations.

Push MUST NOT be a dependency of Circle formation, append, fetch, MLS processing or application correctness.

### 7.2 Platforms

The initial platform profile recognizes:
- `apns` for iOS and macOS;
- `fcm` for Android.

Other platforms MAY use Pull without Push.

### 7.3 Registration

`PUT /v1/circles/{circleID}/push-subscriptions/{subscriptionID}` registers or updates one technical application installation for generic Circle activity notifications.

The request contains platform, native token and a supported notification mode. The registration MUST be authorized by a current Member of that Circle.

A subscription is Circle-scoped and installation-scoped. It is not a global user registration. The same app installation MAY register for multiple Circles; the Provider MUST document that native tokens and subscription metadata may permit cross-Circle correlation.

Token rotation MUST update the existing subscription ID. A stale or invalid native token SHOULD be removed after the native provider reports it invalid.

### 7.4 Unregistration

`DELETE /v1/circles/{circleID}/push-subscriptions/{subscriptionID}` removes the subscription. It MUST be idempotent.

A Member MAY disable Push independently of Circle membership. Leaving a Circle MUST remove or invalidate the leaving Member's Push subscriptions for that Circle.

### 7.5 Generic wake-up payload

The Provider MUST send only a generic wake-up event. The payload MUST NOT contain:
- CircleID;
- MemberID;
- MessageID;
- sender identity;
- application-domain information;
- MLS ciphertext or group state;
- message count or message content.

The recommended logical event is `circle.activity`.

The application MUST identify changed Circles by performing authenticated Pull operations. A Push payload MUST NOT be treated as a delivery receipt or authoritative log cursor.

### 7.6 Delivery semantics

Push is best effort. The Provider MAY coalesce multiple events for one Circle and installation. The Provider MAY omit a Push attempt if the native provider is unavailable or rate-limited.

A failed Push MUST NOT roll back, delay or otherwise affect a successfully committed Circle message.

The Provider MUST NOT claim that APNs or FCM acceptance proves device receipt, display, user attention or application processing.

The initial profile SHOULD use ordinary non-urgent platform delivery priorities. High-priority or time-critical notification behavior is outside CDA-PUSH V1.

### 7.7 Privacy and token handling

Native Push tokens are sensitive routing metadata. Providers MUST protect them against unauthorized disclosure and SHOULD minimize retention and logging.

Push payloads SHOULD be identical in semantic content across all members and installations: only generic Circle activity is indicated.

CDA does not claim metadata anonymity. A Provider and native Push service may observe subscription, timing and installation metadata.

### 7.8 Unsupported Push

If a client calls a Push operation that the Provider does not support, the Provider MUST return `501 Not Implemented` with `cda.feature_unavailable`.

The absence of Push MUST NOT alter the response or behavior of any Core operation.

## 8. HTTP semantics and errors

### 8.1 Content types

- JSON request/response metadata: `application/json`.
- Problem responses: `application/problem+json`.
- Opaque MLS message request bodies: `application/octet-stream`.
- JSON message payload fields: base64url encoding without padding unless a future profile specifies otherwise.

### 8.2 Problem Details

Errors MUST follow RFC 9457 Problem Details. The CDA `code` extension is stable and machine-readable. Responses SHOULD include a request identifier and safe diagnostic detail.

### 8.3 Status codes

| Status | CDA meaning |
|---|---|
| 200 | Successful operation or idempotent replay |
| 201 | Resource/message created |
| 202 | Formation confirmation accepted; Circle still pending |
| 204 | Subscription removed |
| 400 | Invalid request, cursor ahead or malformed parameter |
| 401 | Missing or invalid authentication proof |
| 403 | Authenticated Member is not permitted to perform the operation |
| 404 | Unknown or intentionally undiscoverable Circle/resource |
| 409 | Identifier, roster or idempotency conflict |
| 410 | Expired cursor or closed-for-append condition |
| 413 | Payload exceeds advertised limit |
| 415 | Unsupported content type |
| 422 | Syntactically valid but semantically invalid request |
| 429 | Rate limit exceeded |
| 501 | Optional capability unavailable |
| 503 | Provider temporarily unavailable |

A Provider SHOULD include `Retry-After` for 429 and 503 responses.

The Provider MUST NOT return cryptographic secrets or detailed authorization diagnostics in error bodies.

## 9. Resource limits and abuse protection

A Provider MUST advertise and enforce:
- maximum Circle roster size;
- maximum opaque message size;
- maximum page size;
- minimum retention guarantee;
- request and append rate limits;
- pending Circle expiry policy;
- maximum outstanding retained data per Circle or an equivalent resource policy.

Exact numeric defaults remain open (OI-06). Providers MAY impose stricter deployment limits, but MUST report them through capability discovery and MUST NOT silently truncate accepted messages.

## 10. Provider conformance

A **CDA Core Provider** MUST pass every mandatory Core test in [PROVIDER-CONFORMANCE.md](../protocol/PROVIDER-CONFORMANCE.md).

A **CDA Push Provider** MUST additionally pass the optional Push suite.

A provider MUST NOT claim conformance solely because its endpoints return successful HTTP responses. The conformance suite MUST verify observable persistence, ordering, idempotency, authorization, isolation, retention-gap and Push privacy behavior.

## 11. Cloudflare reference provider

CircleCloudflare is the default reference implementation, not a normative requirement.

The reference provider is expected to use:
- Cloudflare Workers for HTTP routing;
- one SQLite-backed Durable Object per Circle;
- an ordered persistent log;
- protected endpoint credentials;
- optional APNs and FCM adapters.

Cloudflare-specific storage layout, migrations, secrets and deployment procedures belong under `providers/cloudflare/`. They MUST NOT redefine CDA wire semantics.

The current repository scaffold is intentionally fail-closed and is not yet a conforming provider.

## 12. Security considerations

Implementations MUST follow the threat model in [THREAT-MODEL.md](../security/THREAT-MODEL.md).

In particular:
- TLS protects transport to the Provider; MLS protects application content end to end.
- CircleID is not a credential.
- The Provider sees Circle membership, traffic timing, sizes, sequence numbers and retention metadata.
- Push providers see native tokens and generic wake-up events.
- Provider storage and backup deletion are not equivalent to immediate physical erasure.
- A lost retention range may invalidate a client's ability to continue the MLS state safely.
- A departing Member may retain previously received plaintext and ciphertext.
- No transport receipt proves a human action.

## 13. References

- RFC 9420, *The Messaging Layer Security (MLS) Protocol*.
- RFC 9750, *The Messaging Layer Security (MLS) Architecture*.
- RFC 9110, *HTTP Semantics*.
- RFC 9457, *Problem Details for HTTP APIs*.
- RFC 9421, *HTTP Message Signatures*.
- RFC 9530, *Digest Fields*.
- RFC 8032, *Edwards-Curve Digital Signature Algorithm (EdDSA)*.
- Apple, *User Notifications and APNs*.
- Google, *Firebase Cloud Messaging*.
- Cloudflare, *Durable Objects and SQLite storage*.

## Appendix A. Normative route summary

| Method | Path | Capability |
|---|---|---|
| GET | `/v1/capabilities` | Core |
| PUT | `/v1/circles/{circleID}` | Core |
| POST | `/v1/circles/{circleID}/activation` | Core |
| GET | `/v1/circles/{circleID}/head` | Core |
| POST | `/v1/circles/{circleID}/messages` | Core |
| GET | `/v1/circles/{circleID}/messages` | Core |
| POST | `/v1/circles/{circleID}/welcomes` | Optional `welcome-delivery` |
| GET | `/v1/circles/{circleID}/welcomes` | Optional `welcome-delivery` |
| POST | `/v1/circles/{circleID}/leave` | Core |
| PUT | `/v1/circles/{circleID}/push-subscriptions/{subscriptionID}` | Optional `push` |
| DELETE | `/v1/circles/{circleID}/push-subscriptions/{subscriptionID}` | Optional `push` |

## Appendix B. Design invariants

1. The Circle is the routing and authorization boundary.
2. The MLS group is the cryptographic boundary.
3. The Provider is the transport boundary.
4. The application owns semantic meaning.
5. Pull is authoritative.
6. Push is optional and content-free.
7. The log is ordered and non-destructive within declared retention.
8. Cursor gaps are explicit.
9. No global user identity is required.
10. No shared application-domain state is created by the Provider.
