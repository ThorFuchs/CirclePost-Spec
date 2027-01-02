# CP-0001: CirclePost Protocol

**A REST Protocol for Private, End-to-End Encrypted Communication Circles**

| Field | Value |
|---|---|
| Document | CP-0001 |
| Version | 0.1.0-draft.23 |
| Status | **Consolidated baseline**, edition 0.1.0-draft.23 (2026-12-11), with errata CDA-E01–CDA-E06 and CP-E01–CP-E13 incorporated; frozen; changes only via numbered errata |
| Date | 2026-12-11 |
| API namespace | `/v1` |
| Optional module | CP-PUSH |
| Intended audience | SDK authors, Delivery Service implementers, security reviewers |
| Latest text | <https://thorfuchs.github.io/CirclePost-Spec/latest/> |
| Earlier editions | [HISTORY.md](../HISTORY.md) |
| Feedback | [GitHub issues](https://github.com/ThorFuchs/CirclePost-Spec/issues); a vulnerability privately, see [SECURITY.md](https://github.com/ThorFuchs/CirclePost-Spec/blob/main/SECURITY.md) |

> This edition is a frozen consolidated baseline; it changes only through numbered [errata](errata/README.md). It is not an approved IETF RFC or W3C Recommendation. Open decisions are listed in [OPEN-ISSUES.md](OPEN-ISSUES.md). A Delivery Service MUST NOT claim CirclePost V1 conformance while mandatory profile decisions or conformance requirements remain unimplemented.

No implementation qualification, certification or publication authorization follows from this edition. Design rationale is collected in [RATIONALE.md](RATIONALE.md); earlier design records are preserved under the Git tag `cda-history-draft21`.

## Abstract

The CirclePost Protocol (CirclePost) specifies a minimal HTTPS REST service for private, end-to-end encrypted Communication Circles.

A Circle is a deliberately established group of two to eight fixed human memberships (initially one cryptographically authenticated endpoint per membership) in the V1 profile. Each Circle has a Circle-scoped membership roster and a persistent, ordered message log. Members retrieve messages non-destructively using independent local cursors.

CirclePost defines Circle provisioning and activation, endpoint authorization, append-only message delivery, ordered retrieval, log-head and retention-gap reporting, and Circle leave/closure behavior. Initial MLS KeyPackage and Welcome exchange is exclusively out of band under CP-FP-001; service-assisted bootstrap is outside V1 (Section 6.6).

CP-PUSH is an OPTIONAL module within the same API endpoint and version namespace. It provides generic, content-free wake-up notifications through native platform providers such as APNs and FCM. Pull remains authoritative; Push is never required for Core conformance.

The Delivery Service is an MLS Delivery Service. It MUST treat MLS messages as opaque bytes and MUST NOT decrypt application messages, generate MLS group secrets or interpret application-domain semantics.

## Architectural context (informative)

CirclePost takes architectural inspiration from the replicated application model of Lotus Notes and the decentralized, relay-assisted workspaces of Microsoft Office Groove. It follows the local-first separation of primary endpoint information from collaboration infrastructure (GROOVE-2007, GROOVE-PROTOCOLS, NOTES-REPLICATION, NOTES-CONFLICTS and LOCAL-FIRST-2019 in the informative bibliography). CirclePost is not a general replicated database or workspace platform: it provides bounded authenticated ordered transport for opaque end-to-end protected records. Application-level ownership, conflict handling and explicit resynchronization remain outside CirclePost. Peer-to-peer describes endpoint trust and ownership; initial transport is asynchronous HTTPS store-and-forward. Historical products impose no normative cryptographic, wire or interoperability requirements.

## 1. Conventions and terminology

The capitalized requirement terms **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**, **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **NOT RECOMMENDED**, **MAY** and **OPTIONAL** have the meanings defined by BCP 14 (RFC 2119 and RFC 8174). Lowercase uses do not carry the special BCP 14 meanings. Normative algorithms and constraints also apply where their meaning is stated without these keywords.

### 1.1 Definitions

- **Circle:** A private communication group with a CircleID, a fixed active roster for the initial profile, and one persistent ordered log.
- **Member:** A cryptographically authenticated application endpoint acting for one fixed human membership within one Circle; initially one endpoint per human.
- **Membership:** A stable human Circle-local membership; V1 uses the same MemberID as its initial technical projection, not a device credential. Recovery remains separately gated.
- **Formation:** Client-side intended roster, pairing, group establishment and readiness, distinct from Delivery Service provisioning and active log access.
- **MemberID:** An opaque identifier scoped to exactly one Circle. It is not a global person or account identifier.
- **CircleID:** An opaque identifier for a Circle. It is an address, not an authorization credential.
- **HTTP Authorization Key:** A dedicated Ed25519 key pair for one Member's CirclePost HTTP requests. Its private key remains on that endpoint; its public verification key is registered only in the corresponding Circle roster. It is distinct from MLS credentials and MLS private keys.
- **MLS message:** A protocol message protected according to MLS RFC 9420. CirclePost does not define or modify its cryptographic content.
- **Circle Log:** The persistent, ordered sequence of appended MLS messages for a Circle.
- **Sequence:** A monotonically increasing, Circle-local position assigned by the Delivery Service when a message is committed to the log.
- **Cursor:** A client-maintained sequence position. A fetch request with cursor N asks for entries with sequence strictly greater than N.
- **Retention Floor:** The lowest sequence still logically retained. If no entries remain, the floor is head + 1 (1 for a never-written log).
- **Append receipt:** Evidence that the Delivery Service durably committed an opaque message to the Circle Log. It is not evidence of delivery, reading or acceptance.
- **Welcome:** The MLS formation artifact delivered out of band to joining Members; it is not a CirclePost resource or Circle Log entry.
- **Push Subscription:** An optional Circle-scoped association between a Member endpoint and a native notification destination.
- **Delivery Service:** An implementation of this specification.

### 1.2 Identity boundaries

CirclePost MUST NOT require global user accounts, usernames, email addresses, telephone numbers, global user directories or social graphs.

A MemberID MUST be unique only within its Circle. The same human may use unrelated MemberIDs and display names in different Circles. The Delivery Service MUST NOT create, store, query, use or disclose an association between memberships in different Circles, including through indexes, logs, telemetry or Push tokens. Transient pre-authentication abuse controls under CP-RL-001 §3 are permitted if they keep no permanent per-source record. A running Delivery Service necessarily observes metadata from which its operator could draw such conclusions; CirclePost does not claim to prevent that (Section 7.7).

A client MAY group memberships locally, for example into local profiles that separate personas or users of one device account. Such a grouping is local application state. Its identifiers and names MUST NOT be sent to the Delivery Service, placed in formation records, QR texts or MLS messages, or used to share keys between memberships. A local grouping is not a protocol identity and does not provide unlinkability: memberships of different local groups on one installation can still be correlated through network metadata and Push tokens (Section 7.7).

CircleID and MemberID MUST NOT be sufficient to authorize a request. Possession of an identifier is not proof of membership.

CirclePost HTTP authorization keys and their metadata MUST be Circle-scoped. The normative HTTP signature and key lifecycle contracts are defined in Section 5 and the companion profiles CP-AP-001 and CP-KL-001. OI-01 is resolved for CirclePost V1.

## 2. Architecture and security boundaries

### 2.1 Responsibilities

CirclePost separates three responsibilities:

1. **Client / MLS endpoint:** Owns MLS credentials, private keys, group state, epoch processing, application semantics and local durable state.
2. **Delivery Service:** Owns Circle-scoped HTTP authorization, temporary opaque transport persistence for the configured logical retention R per accepted message, append ordering, retrieval and optional Push dispatch. The Delivery Service is not the primary long-term store. See [CP-RT-001](profiles/CP-RT-001-retention-and-local-ownership.md).
3. **Push platform:** APNs or FCM transports a generic best-effort wake-up indication. It does not transport CirclePost messages.

### 2.2 Delivery Service boundary

The Delivery Service acts as an MLS Delivery Service as described by RFC 9750. [CP-MLS-001](profiles/CP-MLS-001-circle-mls-profile.md) defines the proposed V1 client cryptographic/interoperability profile, MLS 1.0 suite 0x0001, and ordered client processing. It adds no Delivery Service parsing, cryptographic state, route or MLS capability advertisement. [CP-CE-001](profiles/CP-CE-001-content-envelope.md) defines an optional envelope for application data between clients; the Delivery Service takes no part in it.

The Delivery Service MUST NOT:
- possess MLS group secrets, MLS client private keys or CirclePost HTTP authorization private keys;
- decrypt or inspect MLS application messages;
- alter, normalize, re-encode or re-sign opaque MLS payload bytes;
- make MLS epoch or cryptographic validity decisions;
- infer human reading, agreement, responsibility or acceptance;
- store or project application-domain entities such as horses, JournalItems, tasks, matters or agreements.

The Delivery Service MAY validate transport framing, payload size, request authentication and Circle membership. It MUST NOT claim that such validation establishes MLS message validity.

### 2.3 Ordering

The Delivery Service MUST assign each accepted Circle message one unique, monotonically increasing sequence number. Assignment and durable append MUST be atomic.

The sequence order is the Delivery Service's serialization order. It MUST NOT be represented as the sender's event time, human causality, or a globally synchronized wall-clock order.

A conforming Circle Log provides a common transport order to all Members. Under CP-MLS-001 clients resolve concurrent epoch updates by processing the first fully verified admissible Commit in this order; never apply a locally staged Commit merely because Append returned success. A malicious equivocating Delivery Service is outside the consistency guarantee. Each Member's local application and MLS state remains independent.

### 2.4 Pull-first model

Core communication MUST work when Push is unsupported, disabled, denied by the operating system, delayed, throttled or lost.

Clients MUST be able to fetch the Circle Log on application launch, foreground activation, explicit refresh and other locally scheduled opportunities. Push MUST NOT be used as the source of truth.

## 3. Protocol versioning and Delivery Service discovery

### 3.1 Base URI

The initial API namespace is `/v1`. Core Delivery and CP-PUSH MUST use the same Delivery Service origin, version namespace and Circle-scoped authorization model.

All network operations MUST use HTTPS. TLS 1.2 is the minimum deployment baseline; TLS 1.3 is RECOMMENDED.

### 3.2 Capability discovery

`GET /v1/capabilities` is public and MUST NOT require Member authentication.

The response MUST describe:
- CirclePost protocol and exact supported edition identifier, with the compatibility rules in section 3.3 and Appendix G;
- supported Core features in `supportedCoreFeatures`;
- supported optional features in `supportedOptionalFeatures`;
- implemented formation profiles in `formationProfiles` (exactly the singleton circlepost-formation-async-v1 for this edition);
- the exact V1 resource profile and the configured live-Circle namespace ceiling under CP-RL-001, including message/page bytes, roster, retained rows/bytes, per-Member request/append budgets and metadata bounds;
- the stable time-based retention offer R (86460 < R <= 7776000 seconds from durable message acceptance), matching minimum/maximum fields and first-admission MessageID window;
- the explicit V1 negative capability marker `welcomeDelivery: {"supported":false}`;
- whether CP-PUSH is supported, including supported platforms, modes and required token-protection and target profiles circlepost-push-token-v1 and circlepost-native-target-v1 when supported (CP-PT-001);
- whether the optional client admission profile circlepost-client-admission-v1 is supported, and if so its `clientAdmission` object (CP-CA-001 §2).

For V1, `welcomeDelivery` MUST be present and contain exactly `{"supported":false}`. Neither feature list may contain `welcome-delivery`. There is no optional Welcome extension in this version. A client MUST NOT interpret any conflicting advertisement as authorization to use service-assisted formation.

A Delivery Service MUST NOT advertise a feature that it has not implemented and qualified. A client MUST NOT assume an optional feature that the Delivery Service has not advertised.

A Core-conformant Delivery Service MUST advertise all mandatory Core features, including conditional-append. Before preparing or retrying any outbound MLS record, a client MUST establish compatibility with that contract. A development scaffold MUST NOT advertise Core conformance.

### 3.3 Version compatibility

The major version is encoded in the URL path. The current review edition is 0.1.0-draft.23; /v1 denotes the proposed major, not a released protocol. A client MUST require an explicitly implemented and qualified edition from its local allowlist, not infer compatibility from /v1 or a version prefix. During this pre-release series require exact edition equality. No implicit upgrade, downgrade, fallback or automatic retry to another version. A released V1 will use 1.0.0 after freeze; later explicitly approved compatible editions MAY be added to the client allowlist only after contract/evidence review. A change in required behavior, field meaning, authentication or cursor semantics after release requires a new major. See Appendix G for feature and discovery compatibility. Unknown required features or inconsistent capability facts fail closed; bounded unknown optional feature names may be ignored, never used as permission to invoke unknown endpoints.

## 4. Circle identity, provisioning and activation

### 4.1 Identifiers and trust bootstrap

The initial Circle Formation profile is [CP-FP-001](profiles/CP-FP-001-circle-formation.md). CircleID, formationID, MemberID and keyID retain canonical 128-bit encodings. The initiating client generates formationID and the Members generate their MemberIDs and keyIDs from a CSPRNG. The Delivery Service generates the CircleID from a CSPRNG at the first admitted provision (CP-FP-001 §6.1); a client never proposes a CircleID. Each MemberID is the stable Circle-local MembershipID, not a device/global account. The initiator authenticates each intended peer in direct physical QR pairing; each participant verifies the complete immutable intended agreement, initiator-attested bindings, actual MLS group and complete signed readiness. Delivery Service origin is pinned and approved; a service-supplied roster MUST NOT replace this trust evidence. The 7-day human formation and individual 30-minute pairing are client-only; fixed 24-hour finalization begins after all slots are bound. No server bootstrap or local payload before qualification.

### 4.2 Provisioning

PUT /v1/formations/{formationID} provisions a pending Circle after local formation readiness. The request body is the canonical RFC 8785 JCS serialization of the flattened routing descriptor plus formationContextCommitment and rosterCommitment defined in CP-FP-001. It includes the immutable technical roster, creatorMemberID, formationID, deliveryOrigin, formationProfile, issuedAt (finalization start F) and expiresAt (F+86400), and no CircleID. No server reservation in the human-formation window. Only the exact profile circlepost-formation-async-v1 is admitted; local manifest labels, slots and formation credentials are not CirclePost fields. The Delivery Service recomputes the outer rosterCommitment from the descriptor and opaque formationContextCommitment. It MUST NOT receive the local MLS transcript, raw epoch authenticator, KeyPackages or Welcome in this request. First verified admission requires E−F=86400, F<=Delivery Service now<E and representable E+601, with exact error precedence and atomic admission under CP-FP-001 §§3.2.1,6.1 and CP-AP-001. HTTP signature skew is independent. A matching already-active retry remains governed by existing current initial-key rules, not new-first-admission freshness.

For a formation without a current record, verify the creator's RFC 9421 proof against the submitted creator public key and atomically establish a live slot, generate the CircleID, consume the nonce and store the pending roster. For a formation with a current record, verify against the stored creator initial key; never replace it with a submitted key. A matching retry with a fresh signature returns 200 current status without resetting confirmations or expiry; first success returns 201. Every response carries the CircleStatus with the service-assigned circleID. Different content is 409 circlepost.circle_conflict for an authorized caller. CircleIDs are never accepted from a client, never derived from request content and never reissued while any record of them exists; their uniqueness rests on 128-bit randomness, not on a permanent reservation list (CP-FP-001 §6.1).

A Delivery Service that advertises `client-admission` additionally requires a valid single-use admission token for a first PUT /v1/formations/{formationID}, as CP-CA-001 §5.1 defines. Identical authorized retries are unaffected.

### 4.3 Activation and formation abort

POST /v1/formations/{formationID}/activation carries the canonical object {formationID,rosterCommitment}. Each Member, including the creator, independently confirms the exact commitment using its own initial authorization key. The Delivery Service counts distinct MemberIDs only and MUST atomically record the final confirmation, activate all initial keys and transition the Circle to active. Return 202 pending until unanimous confirmation, then 200 active. A mismatched commitment is 409. A matching retry with a fresh nonce and still-authorized key is idempotent. Each client MUST have independently validated G01–G03 before its confirmation; the creator requires complete readiness before provisioning. Local application or MLS log use requires the complete local activation gate of CP-FP-001 §5.5: durable G03, matching authenticated active status and prior own confirmation exposure (AExp), with no local stop, conflict, unknown continuity or verified closure. An active-only error report is not that status. Local abandonment is not authoritative Delivery Service abort; CP-FP-001 §§5.5,6.2.1 and 6.3 govern separate sticky local intent, exposure custody, bounded activation rendezvous and exact late retry. A noncreator with G03 may attempt its own activation before observing provision success; generic unknown-proof responses remain nondisclosing and do not establish nonexistence. No new status operation or server-side coordination.

POST /v1/formations/{formationID}/formation-abort carries the same body shape and allows any initial Member to abort a pending Circle. Abort and expiry are terminal, close the pending Circle and revoke all its keys; activation/abort/expiry must serialize against one another. The exact deadline, idempotent terminal-receipt exception and restart semantics are specified in CP-FP-001. Ordinary leave is not a pending-formation operation. Pending keys cannot access ordinary messages, rotate keys or register Push.

Every activation response carries the CircleStatus with the service-assigned circleID; each Member pins it from its first validated status and treats a later different circleID for the same formation as a conflict. All ordinary operations after activation use /v1/circles/{circleID}. If the Delivery Service's `clientAdmission.required` contains `activation`, a Member's first accepted activation also requires an admission token (CP-CA-001 §5.2).

### 4.4 Fixed-roster profile

After activation, the initial roster is fixed for CirclePost V1. The Delivery Service MUST NOT offer arbitrary member-add or member-remove operations under this profile. Fixed human membership cannot be weakened by an update. Recovery of a stable membership onto a new device requires a separately admitted CR-02 contract; no lost-key reattachment is enabled.

A changed participant composition requires a new Circle with a new CircleID and a fresh MLS group state. Existing locally held information is not automatically copied into the new Circle.

### 4.5 Circle state

The Delivery Service MUST expose one of:
- `pending`: formation is incomplete;
- `active`: members may append and retrieve messages;
- `closed`: terminal; no new messages may be appended and no reactivation is permitted.

A Circle closed by ordinary leave MUST continue to serve retained history and its frozen head to remaining non-departed Members with their current active keys, within the retention contract. Only Head, Fetch and a Member's own further Leave are authorized until the closed metadata retirement deadline in CP-RT-001; see [CP-CL-001](profiles/CP-CL-001-circle-closure.md). Aborted or expired formations have no ordinary log access. CircleStatus distinguishes formationOutcome pending, activated, aborted or expired as specified in CP-FP-001.

## 5. Authentication and authorization

### 5.1 Member identity and scope

All assigned protected Circle-specific operations MUST authenticate a Member and authorize that Member for the requested Circle and operation. Unassigned paths covered by Section 6.6 and CP-DR-001 return their prescribed generic 404 without Member authentication or Circle lookup.

The request identifies the Member using the `CirclePost-Member-ID` header. This value is an opaque MemberID scoped to the Circle addressed by the request target. It is not secret and MUST NOT be accepted as proof of authorization by itself.

### 5.2 Dedicated Circle-scoped Ed25519 authorization keys

Each Circle membership MUST have a dedicated Ed25519 HTTP authorization key pair generated by that Member endpoint.

- The private signing key MUST remain on the Member endpoint and MUST NOT be sent to the Delivery Service.
- The Delivery Service stores only the public verification key and its Circle-local key metadata.
- A key is resolved only within the tuple (CircleID, MemberID, keyID).
- The public key MUST NOT be published in a global directory or reused as a global user identity.
- The authorization key pair MUST be logically and cryptographically separate from the MLS credential signing key pair.

The public verification key is bound to the Member's roster entry during explicit QR/out-of-band Circle formation. The members MUST verify the same roster commitment through that trusted formation process. The transcript, canonicalization, confirmation and restart rules are specified by CP-FP-001; their qualification is tracked as OI-02.

An Ed25519 public key is represented as its raw 32-octet RFC 8032 public-key value. Its JSON representation in CirclePost provisioning is unpadded base64url. The Delivery Service MUST reject malformed key encodings and MUST NOT accept private-key material in a provisioning request.

### 5.3 Normative HTTP Message Signatures profile

Every protected CirclePost request MUST use RFC 9421 HTTP Message Signatures. The profile is fully specified by [CP-AP-001](profiles/CP-AP-001-http-authentication.md).

The request MUST carry exactly one occurrence of `CirclePost-Member-ID`, `Signature-Input` and `Signature` as HTTP header fields (not trailers). `Signature-Input` and `Signature` MUST each contain exactly one dictionary member with matching labels. `Content-Digest` and `Content-Type` MUST each occur exactly once for requests carrying HTTP content and MUST be absent on bodyless requests.

The signature entry label is an RFC 9421 dictionary label and MUST NOT be treated as a stable CirclePost identity. A request MUST contain exactly one Signature-Input dictionary member and exactly one Signature dictionary member, and their labels MUST match. The signature MUST include the fixed `tag="circlepost-v1"` parameter.

The Ed25519 algorithm is fixed by CirclePost and the Circle-local authorization-key record. The RFC 9421 `alg` parameter MUST be omitted. Algorithm negotiation, HMAC fallback and bearer-token fallback MUST NOT be accepted.

The signature parameters MUST include `created`, `expires`, `keyid`, `nonce` and `tag`. Their canonical serialization order is fixed by CP-AP-001.

The covered-component order is fixed:
1. `@method`;
2. `@target-uri`;
3. `circlepost-member-id`;
4. for a request with HTTP content, `content-digest` with the RFC 9421 `sf` component parameter, followed by `content-type`;
5. for Append only, `circlepost-message-id`.

A request without HTTP content MUST NOT carry `Content-Digest` or `Content-Type`. `Content-Encoding` MUST NOT be sent on CirclePost V1 requests. The Delivery Service MUST reject requests that violate these content rules.

For content-bearing requests, `Content-Digest` MUST contain exactly one RFC 9530 dictionary member, `sha-256`, using the Structured Fields byte-sequence representation. The Delivery Service MUST recompute SHA-256 over the actual received message content and compare it with the supplied digest before processing the request. The signature covers the strictly serialized Structured Field value using `"content-digest";sf`.

The target URI binds the full authority, path and query string. A reverse proxy or gateway MUST preserve the target URI semantics used by the verifier. For rotation routes, the `memberID` path parameter MUST exactly match the signed `CirclePost-Member-ID` header.

### 5.4 Signature time validity

`created` and `expires` MUST be RFC 9421 integer UNIX timestamps in whole seconds. A Delivery Service MUST use a trusted UTC clock and enforce all of the following at verification time `now`:

- `created` MUST NOT be later than `now + 60` seconds.
- `created` MUST NOT be earlier than `now - 300` seconds.
- `expires` MUST be strictly greater than `now`. No expiration grace period is permitted.
- `expires` MUST be strictly greater than `created`.
- `expires - created` MUST NOT exceed 300 seconds.
- `expires` MUST NOT be later than `now + 300` seconds.

Under the existing bounded ingress and ordered CP-AP-001 §§15–16 algorithm, only a cryptographically verified exact scoped proof evaluated under trustworthy current time and qualified current Circle/namespace state and execution under CP-BR-001 may receive 401 circlepost.signature_expired for a failed time predicate. Missing proof and malformed, unknown-scope or unverifiable proofs retain their existing generic authentication outcomes regardless of claimed timestamps; uncertainty in required current state, execution or time remains generic 503 under the applicable gate. Preserve every time predicate, pre-admission no-charge semantics, operation-time recheck and spent-proof conservation. The 60-second allowance applies only to a future `created` value; it MUST NOT extend `expires`.

### 5.5 Key identifiers, nonces and replay protection

`keyid` MUST be the canonical unpadded base64url encoding of exactly 16 cryptographically random octets (128 bits), yielding exactly 22 characters. A keyID is unique within one `(CircleID, MemberID)` membership and MUST never be reused, including after retirement, revocation or expiry.

`nonce` MUST be the canonical unpadded base64url encoding of exactly 16 cryptographically random octets (128 bits), yielding exactly 22 characters. A new nonce MUST be generated for every signed HTTP request. A nonce MUST NOT be reused by a Member/key pair.

The Delivery Service MUST resolve the verification key only by `(CircleID, MemberID, keyid)`. It MUST verify the signature, current proof eligibility, timestamp rules and request content digest before consuming the nonce. Recheck proof time and eligibility inside serialized admission and operation transactions or read snapshots under CP-AP-001 sections 15–16.

After successful cryptographic and policy verification, the Delivery Service MUST follow the proof-admission transaction defined by CP-AP-001 section 9 and CP-RL-001 section 3: atomically insert the nonce into a replay store whose uniqueness scope is `(CircleID, MemberID, keyid, nonce)` and charge the applicable Member request lane. A pre-admission quota rejection consumes neither nonce nor budget. Only one concurrent request using a given nonce may be accepted. A duplicate MUST be rejected with `401 circlepost.nonce_replayed`. The replay record MUST be retained through the signature's `expires` time and MAY be deleted only after that time. A nonce is consumed before the protected operation executes; a failed operation does not make the nonce reusable.

A retry after a lost response MUST use a new nonce and a new HTTP signature. For an Append retry, the client MUST reuse the original `CirclePost-Message-ID`, exact payload bytes and immutable signed `atHead` query value. While the Circle remains active and the idempotency record is retained, Append idempotency returns the original receipt without appending a duplicate. Closure takes precedence over all Append retries.

### 5.6 Authorization-key rotation and recovery

The key lifecycle is normative in [CP-KL-001](profiles/CP-KL-001-authorization-key-lifecycle.md).

An activated, non-departed Member MUST have exactly one active CirclePost HTTP authorization key, including while its closed Circle remains readable. A departed Member has none. Rotation is permitted only while the Circle is active; a Member MAY have one pending replacement key during rotation. A pending replacement key MUST be authorized only to confirm its own rotation; it MUST NOT authorize any other CirclePost operation.

A rotation is a two-phase operation:
1. The current active key signs a registration request for a new Circle-local Ed25519 public key.
2. The new private key signs a bodyless confirmation request. On successful proof of possession, the Delivery Service MUST atomically activate the new key and retire the old key.

A pending rotation expires 3,600 seconds (one hour) after the Delivery Service accepts its registration. If it expires without confirmation, the pending key becomes expired and the old active key remains active.

The rotation registration and confirmation endpoints are:
- `PUT /v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}`;
- `POST /v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}/confirm`.

A request signed by the pending new key MUST be accepted only at its matching confirmation endpoint while the Circle is active. After successful confirmation, the old key MUST NOT authorize any further operation. While the Circle is active, repeating an already completed confirmation with a fresh nonce and the now-active new key MUST return the original confirmed rotation result. Closure cancels all still-pending rotations and disallows further rotation operations (CP-CL-001).

If the current private key is lost, the Delivery Service MUST NOT provide account-based, email-based or administrative key replacement. Unless an already authorized, durably committed Phase 1 can be completed using its securely retained exact eligible pending replacement key under CP-KL-001 section 4, the Member MUST establish a new Circle through the QR/out-of-band formation process and a new MLS group. The Delivery Service MUST NOT silently transplant the old Circle roster or log into the new Circle.

### 5.7 Separation from MLS credentials

CirclePost HTTP authorization proves permission to invoke a Delivery Service operation. It does not establish human identity, professional authority or application-domain permissions.

MLS credentials continue to authenticate MLS protocol messages. The Delivery Service MUST NOT treat a valid HTTP signature as proof that an MLS message is cryptographically valid, and MUST NOT treat an MLS credential as a substitute for the CirclePost HTTP authorization key.

### 5.8 Information minimization

CP-AP-001 sections 13–16 define the canonical ingress, cache bypass, private challenge and ordered decision matrix. Missing proof is 401 circlepost.authentication_required; malformed, unknown-scope or unverifiable proof is uniform 401 circlepost.authentication_failed. Only a verified scoped proof can receive lifecycle-specific denials. Unassigned paths return generic 404 independently of proof or existence. A retired scope with no verification key follows the same unknown-proof rule.

## 6. Core Delivery API

### 6.1 Append

`POST /v1/circles/{circleID}/messages?atHead={expectedHead}`

The request body is the exact opaque MLS message byte sequence with media type `application/octet-stream`. Conforming V1 clients send one RFC 9420 MLSMessage carrying PrivateMessage, either application data or an allowed self-update Commit, with the authenticated-data binding of CP-MLS-001. This is a client obligation only; the Delivery Service MUST NOT parse or validate those bytes as MLS.

The request MUST include `CirclePost-Message-ID`, a sender-generated canonical `m1.<issuedAt>.<random>` identifier scoped to `(CircleID, MemberID)`. CP-RT-001 defines exact encoding, first-admission freshness, and why expired IDs cannot recreate a purged message.

The required atHead query is the canonical nonnegative decimal string of the last durably integrated log sequence (0 for a never-written log), bound by the existing RFC 9421 @target-uri. It is an immutable predecessor, not an epoch, cursor registration, clock or additional credential. Compare exact integers, never floating point.

The Delivery Service MUST:
1. authenticate, admit proof and revalidate current authorization, trustworthy time, active Circle and qualified current state/execution under CP-AP-001 and CP-BR-001;
2. enforce existing body limits and logical prefix expiry;
3. classify retained idempotency before first-admission freshness, then compare the predecessor under CP-RT-001;
4. for a genuinely new Append, require atHead=current head in the same serialized transaction that reserves the daily and retained-row/byte budget, assigns sequence=atHead+1, computes/records the digest and persists exact bytes and original acceptance time;
5. return 201 only after durable commit; a prior exact retained retry returns original 200 receipt even after head has advanced. No new append, daily charge or Push for a conflict/retry; previously admitted proof nonce/lane remains spent.

An absent fresh ID with atHead < current head returns 409 circlepost.head_changed; atHead > head returns 400 circlepost.invalid_request. No head value is disclosed in the error. A new prepared record MUST NOT be retargeted to another head. See CP-MLS-001 for verified slot reconciliation before re-preparation. No Delivery Service MLS parser or epoch state is introduced.

The Delivery Service MUST NOT inspect the MLS message body.

#### 6.1.1 Idempotency

While the Circle is active and the message remains logically retained, if the same authenticated Member retries the same CirclePost-Message-ID with byte-identical content and the original predecessor (retained sequence minus one), the Delivery Service MUST return the original append receipt and MUST NOT append a duplicate or refresh expiry. If no retained entry exists, require a fresh first-admission MessageID under CP-RT-001; an expired identifier is rejected with 410 circlepost.message_id_expired, not reinserted. No indefinite per-message deduplication index is retained. After closure even an otherwise identical retry MUST NOT succeed; an authorized remaining Member receives 410 circlepost.circle_closed and can reconcile via Pull, subject to retention. No receipt is implied by a failed retry.

If the same currently authorized Member reuses a retained CirclePost-Message-ID with different bytes or a different predecessor in an active Circle, the Delivery Service MUST return `409 Conflict` with `circlepost.message_id_conflict`. Closure and logical expiry take precedence under CP-CL-001 and CP-RT-001.

The unique idempotency scope is `(CircleID, MemberID, CirclePost-Message-ID)`.

#### 6.1.2 Append receipt

The receipt contains:
- CirclePost-Message-ID;
- assigned sequence as an unsigned decimal string;
- a payload digest object whose algorithm is `sha-256` and whose digest value is unpadded base64url encoding of the 32 digest bytes;
- Delivery Service storage timestamp in RFC 3339 UTC form.

The receipt attests Delivery Service persistence at commit only. It MUST NOT be described as proof that any other Member received, read, decrypted, processed or accepted the message. [CP-DR-001](profiles/CP-DR-001-delivery-receipts-boundary.md) excludes endpoint delivery/read acknowledgements, remote cursors and receipt storage from V1 (OI-13). An explicitly chosen application-level acknowledgement may travel as ordinary MLS application data, without any special Delivery Service semantics.

### 6.2 Fetch

`GET /v1/circles/{circleID}/messages?after={cursor}&limit={limit}`

`after` is REQUIRED and is an unsigned decimal string. The initial cursor is `0`. The operation returns retained messages with sequence strictly greater than `after`.

`limit` is OPTIONAL; default 100. The Delivery Service MUST validate a positive canonical decimal integer and cap it at 100. Select the longest contiguous retained prefix after the cursor fitting both the row limit and 524288 raw payload bytes; do not skip a row to fit. See CP-RL-001.

The response MUST include:
- ordered messages with exact payload bytes represented as base64url;
- `nextCursor`;
- `headAtRead`;
- `retentionFloorAtRead`;
- `hasMore`;
- `stateAtRead` (active or closed), and `closedAt` (UTC Unix seconds) exactly when stateAtRead is closed.

The Delivery Service MUST take a consistent snapshot of the authorized Member, Circle state, returned page and head/floor metadata. A closed page's headAtRead equals the frozen final head; closedAt is the original closure time. Retention may still advance the floor. A client MUST NOT interpret an earlier active snapshot as reactivation after observing closure.

`nextCursor` is the sequence of the last returned message. If no messages are returned, it equals the requested `after` value.

`hasMore` is true if `nextCursor` is less than `headAtRead`.

Retrieval is non-destructive. Repeating a fetch MUST NOT change the log or make a message unavailable to another Member.

A client MUST NOT advance its durable local cursor beyond verified application integration, verified epoch change or exact own echo under CP-MLS-001. A gap, stale or future epoch, unresolved authentication/position validation failure or uncertain local storage blocks progress; no silent skip. Conditional append prevents honest stale-epoch commits or application records entering a consistent log; a stale record is a protocol deviation, not an admissible rejection disposition.

### 6.3 Sequence semantics

Sequences start at 1 and increase monotonically within a Circle. Sequence values MUST be canonical decimal strings in JSON, never JSON numbers, bounded as specified in Appendix G. Exact UInt64 arithmetic is required, including beyond 2^53. The maximum assignable sequence reserves one final value for an empty retained floor; no wrap or sequence reuse.

Sequence numbers MUST NOT be reused, even after retention deletes old entries.

The Delivery Service MUST serialize concurrent appends so every Member observes the same total log order.

### 6.4 Log head

`GET /v1/circles/{circleID}/head`

The response contains:
- Circle state;
- current head sequence;
- current retention floor;
- the configured retention R, equal to the advertised retention value for this origin;
- `closedAt` (UTC Unix seconds), exactly when state is closed. The head of a closed Circle is its immutable final head.

For a never-written Circle Log, `head` is `0` and `retentionFloor` is `1`.

If no messages remain retained but historical sequences existed, `retentionFloor` is `head + 1`.

### 6.5 Retention and cursor gaps

The Delivery Service is a temporary delivery buffer, not a shared long-term data store. Apply the stable configured time-based retention R of CP-RT-001. Each accepted message MUST be logically available until storedAt+R, subject to authorization and normal service availability; at or after expiry it MUST NOT be returned. Read, retry, closure, departure, inactivity and quota MUST NOT reset or shorten the accepted window. Refuse admission before accepting a message that cannot be retained as promised. No ordinary delete, recall, per-user receipt purge, archive or history restore API. Irrecoverable transport loss is an incident under CP-BR-001, not ordinary early eviction. No guarantee of uptime, delivery or same-Circle recovery.

The Delivery Service MUST serialize expiry of a contiguous prefix and advancement of the retention floor with append and read snapshots. No sequence reuse, internal holes or silent cursor advancement is permitted. If after + 1 < floor return 410 circlepost.cursor_expired with requestedCursor, retentionFloor and head; if after > head return 400 circlepost.cursor_ahead. An authorized client MUST durably commit local MLS processing disposition, application data and cursor progress together (or via an equivalent crash-recoverable protocol) as CP-MLS-001 specifies; a gap is an explicit incomplete history, not permission to skip possibly required MLS messages.

Primary long-term copies, their deletion, organization, export and backup are solely local application/user responsibilities. A future local projection of several independently formed Circles is allowed but outside CirclePost. No successor linkage, cross-Circle query, identity reuse or history copying exists at the Delivery Service.

The precise configured window, clock and purge policy, MessageID admission, closed metadata retirement and backup boundary are defined by [CP-RT-001](profiles/CP-RT-001-retention-and-local-ownership.md) (OI-05; design rationale in [RATIONALE.md](RATIONALE.md)). [CP-BR-001](profiles/CP-BR-001-backup-and-recovery.md) defines controlled incident handling under the qualified trusted-platform fault model (OI-12): no historical production restore, fail-closed quarantine on uncertain continuity, no application-managed historical backups, and explicit distinction between logical expiry and physical deletion.

### 6.6 Formation bootstrap exclusion (V1)

CirclePost V1 MUST NOT provide server-assisted MLS KeyPackage or Welcome transport, invitation storage, bootstrap mailboxes, or recipient-scoped Welcome cursors. CP-FP-001 requires each Member to consume and validate its local/out-of-band formation artifacts and complete mutual readiness before provisioning. Initial MLS Welcome processing is therefore a client responsibility, not a CirclePost capability. Design rationale is in [RATIONALE.md](RATIONALE.md).

A conforming client MUST NOT send KeyPackages, Welcome bytes, local transcript material or the initial formation Commit to CirclePost, including via ordinary Append, Push, or diagnostic requests. A conforming Delivery Service MUST NOT create any dedicated bootstrap persistence, routing, authorization or notification path. The ordinary Circle Log remains opaque: this prohibition is a client contract and does not authorize or require the Delivery Service to inspect MLS payloads or claim detection of a malicious active Member embedding arbitrary bytes.

The path `/v1/circles/{circleID}/welcomes` is unassigned in V1. For a request matching that path (including a trailing-slash variant), the Delivery Service MUST return generic 404 `circlepost.resource_not_found` regardless of method, Circle existence, membership, signature or lifecycle state, without Circle lookup, nonce consumption, allocation, mutation, payload persistence, Push or disclosure of roster state. No request-body parsing or credential verification is needed for this unassigned route; infrastructure limits and generic rate limiting still apply. It is not a feature-unavailable (501) operation. The same prohibition applies to any private alias or alternate V1 bootstrap API. The capability marker is always negative, not a negotiated feature flag.

A failed or unavailable local bootstrap MUST NOT fall back to CirclePost. Follow CP-FP-001 abort/restart and fresh-key rules. A future remote-formation design would require a separately reviewed protocol/profile and version decision, including new trust, delivery, privacy, expiry, replay and interoperability requirements; it is not an implicit V1 extension.

### 6.7 Leave and closure

`POST /v1/circles/{circleID}/leave` is bodyless and signed by the Member's current active authorization key, except for the narrow receipt retry in [CP-CL-001](profiles/CP-CL-001-circle-closure.md). It affects only that Member's membership. The first accepted Leave atomically closes the active Circle, freezes its final head, revokes every key of the departing Member, cancels all pending rotations and removes all Circle Push subscriptions. Remaining Members retain their own current active key for read-only access and their own Leave. Further Leaves revoke only their own remaining access, never reopen the Circle or change its original closure time/head. Pending formations instead use formation-abort.

A 200 LeaveReceipt acknowledges durable departure and closure, not human consent, peer notification or deletion of local copies. Lost responses are recoverable only through a time-limited, fresh, same-key signed receipt retry, without restoring ordinary authorization. No close-by-timeout, administrator removal, rejoin or in-place roster change exists. Continued communication requires a fresh CircleID, MLS group and local trust ceremony. See CP-CL-001 for the complete operation/authorization matrix, receipt window, atomicity and race semantics (OI-04).

## 7. Optional CP-PUSH module

### 7.1 Status and namespace

CP-PUSH is OPTIONAL and belongs to the same CirclePost protocol, API origin, `/v1` namespace, authorization model and error model.

A Delivery Service without Push remains fully conformant to mandatory CirclePost Core. A client MUST discover Push capability before using Push operations and require both circlepost-push-token-v1 and circlepost-native-target-v1 as defined in CP-PT-001. An FCM registration token is not a valid target; circlepost-native-target-v1 uses the Firebase Installation ID.

Push MUST NOT be a dependency of Circle formation, append, fetch, MLS processing or application correctness.

### 7.2 Platforms

The initial platform profile recognizes:
- `apns` for iOS and macOS;
- `fcm` for Android.

Other platforms MAY use Pull without Push.

### 7.3 Registration

`PUT /v1/circles/{circleID}/push-subscriptions/{subscriptionID}` registers or updates one technical application installation for generic Circle activity notifications.

The request contains exactly platform, native token and a supported notification mode. Registration MUST be authorized by a current Member of an active Circle. The subscriptionID is a fresh, Circle-local canonical 128-bit base64url identifier. CP-PT-001 specifies exact token validation, encrypted storage, ownership, revision and dispatch behavior. No token is echoed or retrievable.

A subscription is Circle-scoped and installation-scoped. It is not a global user registration. The same app installation MAY register for multiple Circles; the Delivery Service MUST document that native tokens and subscription metadata may permit cross-Circle correlation.

Native token replacement MUST update the existing subscription ID. Each accepted PUT creates a fresh internal generation and randomized protected envelope, even for an identical retry; one current subscription remains. A definitively invalid native token MUST be removed only if the dispatched subscription generation is still current, by compare-and-delete; transient or ambiguous errors MUST NOT delete a newer registration. See CP-PT-001.

### 7.4 Unregistration

`DELETE /v1/circles/{circleID}/push-subscriptions/{subscriptionID}` removes the subscription. It MUST be idempotent.

A Member MAY disable Push independently of Circle membership while active. The first Leave MUST remove all Push subscriptions for the Circle atomically. No new dispatch authorization may linearize after closure; previously authorized/in-flight native requests may still arrive. Closed Circles cannot register or unregister Push, and no closure notification is guaranteed.

### 7.5 Two notification modes

Every Push Subscription selects exactly one mode at registration. The mode is part of its protected token context and generation. A mode change is a normal authorized PUT of the same subscriptionID, creating a new generation and protected envelope; the previous generation immediately loses new dispatch eligibility.

V1 defines exactly two modes:

**generic-alert** — a non-urgent, user-visible, content-free alert. Its only display text is supplied by app-bundled localization resources:
- `CIRCLEPOST_ACTIVITY_TITLE`: fallback English text "New activity";
- `CIRCLEPOST_ACTIVITY_BODY`: fallback English text "Open the app to check.".

The Delivery Service sends only localization keys, never Circle-specific or user-authored text. On Apple platforms, the keys map to APNs `title-loc-key` and `loc-key`; on Android, to FCM `title_loc_key` and `body_loc_key`. The client application owns translations and may suppress or replace presentation while foregrounded. In the background, the operating system may display the static generic alert. A tap opens the application normally; there is no deep link, Circle selector, custom action or per-Circle routing. The application then performs authenticated Pull across its locally known Circles.

The alert MUST NOT set sound, badge, category, thread ID, image, action, click URL, event time, message count or custom display content. On Android the app MUST create the fixed `circlepost_activity` notification channel at low importance, without configured sound or vibration; the user may change OS notification settings. The Android alert uses low notification-display priority and private lock-screen visibility. On Apple platforms no sound or badge is requested. User permission and platform settings control whether an alert is shown.

**background-wakeup** — a silent, non-user-visible hint that the application MAY use to schedule a best-effort Pull. It MUST NOT contain an alert, sound, badge, notification channel, image or interaction. Apple background payloads use only `content-available: 1` inside the `aps` dictionary; the fixed logical event is an outer custom key. Android uses a data-only FCM message containing the fixed event and no notification object. The client schedules background work within OS execution limits and performs authenticated Pull when permitted. A callback is not a guarantee of immediate execution, successful fetch or processing.

Both modes carry only the fixed logical event `circlepost.activity`. Neither mode conveys which Circle changed, how many messages exist, a cursor, sequence, sender, content or urgency. Duplicate, coalesced, reordered, delayed, stale or missing hints are normal. A client MUST treat every hint as a request to reconcile authoritative Pull state, never as evidence of delivery or log position.

### 7.6 Native platform mapping and delivery

The platform mappings are normative in [CP-PM-001](profiles/CP-PM-001-push-modes.md) and its fixtures. For both modes the default Delivery Service TTL/expiration is one hour (3600 seconds), and platform delivery priority is non-urgent:
- APNs uses push type `alert` for `generic-alert` and `background` for `background-wakeup`; both use `apns-priority: 5`. Background payloads use `content-available: 1` and require the app's remote-notification background capability.
- FCM HTTP v1 Android targets the FCM-registered Firebase Installation ID using message.fid (never the deprecated message.token), and uses explicit `priority: normal` and TTL `3600s`. Visible alerts use an Android notification payload; background wake-ups use data-only payloads and the normal-priority lane. High-priority or time-critical behavior is outside V1. CirclePost V1 does not depend on the preview AndroidConfigV2 API.
- APNs uses fixed app-wide collapse IDs `circlepost-alert` and `circlepost-wakeup`. FCM background data uses the single fixed collapse key `circlepost-wakeup`; visible Android notifications use the fixed notification tag `circlepost-alert`. The notification-message path is inherently collapsible. These identifiers are static across every Circle for the same deployment audience; they MUST NOT encode Circle or Member identity. The mode-specific identifiers are distinct; they are not a guarantee of separate native offline storage. A background hint may displace a visible alert or vice versa under native platform storage and scheduling policy.

The Delivery Service MUST NOT perform cross-Circle token deduplication or maintain a shared installation index. Native platforms may coalesce requests targeting the same token and app audience; the fixed identifiers do not override platform-specific storage limits. Coalescing is best effort; a later hint may replace an earlier pending hint. FCM supports a maximum of four simultaneous collapse keys per token; CirclePost uses only one for data-only background hints. No ordering or one-event-per-message guarantee exists.

APNs expiration and FCM TTL limit how long the services should retain a pending hint; they do not establish an exact delivery deadline. APNs may delay, throttle, reorder or fail to deliver, and may deliver late despite an expiration timestamp. Android normal-priority delivery may be delayed in Doze. Clients MUST reconcile on launch, foreground activation and explicit refresh regardless of Push. A one-hour hint expiry does not change CirclePost's configured message retention.

Push is best effort. The Delivery Service MAY omit a Push attempt if the native provider is unavailable or rate-limited. Only a committed new Append can trigger best-effort wake-up work; identical Append retries do not trigger another event. Dispatch eligibility MUST be checked against current active state and exact subscription generation before dispatch authorization; queued work not yet authorized is discarded after closure. No durable plaintext-token queue, and no retry of an old admitted generation. Pull is authoritative for learning closure.

A failed Push MUST NOT roll back, delay or otherwise affect a successfully committed Circle message. The Delivery Service MUST NOT claim that APNs or FCM acceptance proves device receipt, display, user attention or application processing. Core remains fully functional when permission is denied, background execution is disabled, Push is throttled, delayed, unsupported or lost.

### 7.7 Privacy and token handling

Native Push tokens are sensitive routing metadata. [CP-PT-001](profiles/CP-PT-001-push-token-protection.md) defines the V1 protection: randomized authenticated encryption at rest, fixed-size padding, deployment-separated root keys, scope-bound encryption, explicit key rotation and compare-and-swap updates, no token-derived index, no raw token/log/response, and narrow native adapter isolation. A Delivery Service MUST NOT advertise Push until this protection and actual platform integration are qualified. The two V1 modes and exact native payload/priority/coalescing mappings are defined by [CP-PM-001](profiles/CP-PM-001-push-modes.md); they remain optional and require real platform qualification. Design rationale for both is in [RATIONALE.md](RATIONALE.md).

The logical Push payload MUST contain only the generic circlepost.activity event; a native adapter receives only destination token, approved mode and the fixed event, never Circle/member/message identifiers, MLS material or application payloads. Platform-required static presentation fields are specified in CP-PM-001.

CirclePost does not claim metadata anonymity. A running Delivery Service, native Push service and traffic observer may correlate activity, and the same installation may register the same token across Circles. Randomized protection reduces equality leakage from stored ciphertext, not from a compromised endpoint or live Delivery Service. No global token directory or cross-Circle deduplication.

### 7.8 Unsupported Push

For an assigned Push operation, return 501 circlepost.feature_unavailable only after the existing applicable ingress, scoped proof, current authority, lifecycle eligibility and proof-admission/operation recheck gates under CP-AP-001 and CP-CL-001 have been satisfied. A prior applicable denial takes precedence, including generic authentication failure, closed-reader 410 and cutoff/retirement privacy rules; no feature-specific result restores access or waives required proof accounting. Preserve the existing unsupported-combination semantics for supported Push and the independence of Core from optional-only Push failures.

The absence of Push MUST NOT alter the response or behavior of any Core operation.

## 8. HTTP semantics and errors

### 8.1 Content types

- JSON request/response metadata: `application/json`.
- Problem responses: `application/problem+json`.
- Opaque MLS message request bodies: `application/octet-stream`.
- JSON message payload fields: base64url encoding without padding unless a future profile specifies otherwise.

### 8.2 Problem Details

Errors MUST follow RFC 9457 Problem Details. The CirclePost `code` extension is stable and machine-readable. Responses SHOULD include a request identifier and safe diagnostic detail.

### 8.3 Status codes

| Status | CirclePost meaning |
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
| 503 | Delivery Service temporarily unavailable |

For CP-RL-001 rate and Circle-capacity rejections, a 429 response MUST include `Retry-After` as a positive canonical decimal delay in seconds. A 503 response MAY include it when a reliable retry opportunity is known. Infrastructure-level pre-authentication rejections are a distinct boundary; see CP-RL-001.

The Delivery Service MUST NOT return cryptographic secrets or detailed authorization diagnostics in error bodies.

## 9. Resource limits and abuse protection

[CP-RL-001](profiles/CP-RL-001-resource-limits.md) defines fixed interoperability and security bounds and a stable configured Delivery Service offer (retention, retained rows/bytes and admission rates). Capability discovery MUST advertise exact effective values and namespace ceilings, never occupancy. Eight Members, 65536 opaque record bytes, 100 rows and 524288 raw payload bytes per Fetch remain fixed in this edition. Separate UTC-minute data/control proof budgets and daily new-Append budget are configured. Bounded ingress, lifetime metadata and namespace admission/non-reuse remain mandatory; no universal full empty-Circle payload reservation.

A Delivery Service MAY bound anonymous Circle creation further with the optional client admission profile [CP-CA-001](profiles/CP-CA-001-client-admission.md): single-use, unlinkable admission tokens on first provisioning (and optionally activation), issued against platform attestation or operator enrollment tokens, plus an advertised newCirclesPerHour window. It adds the problem codes 403 circlepost.admission_required and 403 circlepost.admission_rejected.

No account, global identity, cross-Circle Member quota, monetary charge or quota-based early eviction is introduced. Refuse before accepting capacity that cannot be reserved for the full promised retention; idempotent retries consume request admission but not new-message storage or daily new-append allowance. A temporary Member or Circle quota failure is 429 with Retry-After; permanent key/subscription conflicts and Delivery Service-wide capacity exhaustion have distinct documented behavior. Lifecycle operations are isolated from the data lane but not guaranteed against infrastructure outages. Service-specific pre-authentication abuse protection and physical capacity/operational cost qualification remain release gates. The signed formation deadline MUST NOT be silently shortened or extended after acceptance.

## 10. Delivery Service conformance

A **CirclePost Core Delivery Service** MUST pass every mandatory Core test in [PROVIDER-CONFORMANCE.md](../conformance/CATALOGUE.md).

A **CirclePost Push Delivery Service** MUST additionally pass every applicable optional Push case for every advertised platform/mode combination, with non-applicable scope independently reviewed. [CP-CF-001](profiles/CP-CF-001-provider-conformance.md) defines the evidence and reproducibility contract. A passing design suite, scaffold negative test or partial HTTP probe MUST NOT by itself qualify a Delivery Service.

A Delivery Service MUST NOT claim conformance solely because its endpoints return successful HTTP responses. The conformance suite MUST verify observable persistence, ordering, idempotency, authorization, isolation, retention-gap and Push privacy behavior.

## 11. Deployment

This specification names no hosting platform. A Delivery Service MAY be operated as a managed service or self-hosted, on any platform that meets the requirements of this document and its profiles. Conformance is defined by those requirements and the conformance catalogue, not by a platform or product.

Platform-specific storage layout, migrations, secrets and deployment procedures belong to the implementation. They MUST NOT redefine CirclePost wire semantics. The operator of a deployment carries the deployment obligations of [CP-BR-001](profiles/CP-BR-001-backup-and-recovery.md), including qualification of the platform's current-state durability, time and restore controls before private service.

## 12. Security considerations

Implementations MUST follow the threat model in [THREAT-MODEL.md](../spec/THREAT-MODEL.md).

In particular:
- TLS protects transport to the Delivery Service; MLS protects application content end to end.
- CircleID is not a credential.
- The Delivery Service sees Circle membership, traffic timing, sizes, sequence numbers and retention metadata.
- Push providers see native tokens and generic wake-up events.
- Delivery Service storage and backup deletion are not equivalent to immediate physical erasure. Restoring a historical image MUST NOT restore authority to serve; see CP-BR-001.
- A lost retention range may invalidate a client's ability to continue the MLS state safely.
- A departing Member may retain previously received plaintext and ciphertext.
- No transport receipt proves a human action. No Delivery Service endpoint delivery/read acknowledgement or shared cursor extension is defined in V1.

## 13. References

- BCP 14 (RFC 2119 and RFC 8174), normative requirement vocabulary.
- RFC 9420, *The Messaging Layer Security (MLS) Protocol*.
- RFC 9750, *The Messaging Layer Security (MLS) Architecture*.
- RFC 9110, *HTTP Semantics*.
- RFC 9457, *Problem Details for HTTP APIs*.
- RFC 9421, *HTTP Message Signatures*.
- RFC 9530, *Digest Fields*.
- RFC 8032, *Edwards-Curve Digital Signature Algorithm (EdDSA)*.
- RFC 8785, *JSON Canonicalization Scheme (JCS)*.
- RFC 6454, *The Web Origin Concept*.
- RFC 4648, *The Base16, Base32, and Base64 Data Encodings*.
- Apple, *User Notifications and APNs*.
- Google, *Firebase Cloud Messaging*.

## Appendix A. Normative route summary

| Method | Path | Capability |
|---|---|---|
| GET | `/v1/capabilities` | Core |
| PUT | `/v1/formations/{formationID}` | Core |
| POST | `/v1/formations/{formationID}/activation` | Core |
| POST | `/v1/formations/{formationID}/formation-abort` | Core |
| GET | `/v1/circles/{circleID}/head` | Core |
| POST | `/v1/circles/{circleID}/messages?atHead={expectedHead}` | Core |
| GET | `/v1/circles/{circleID}/messages` | Core |
| POST | `/v1/circles/{circleID}/leave` | Core |
| PUT | `/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}` | Core |
| POST | `/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}/confirm` | Core |
| PUT | `/v1/circles/{circleID}/push-subscriptions/{subscriptionID}` | Optional `push` |
| DELETE | `/v1/circles/{circleID}/push-subscriptions/{subscriptionID}` | Optional `push` |
| POST | `/v1/admission/tokens` | Optional `client-admission` |

## Appendix B. Design invariants

1. The Circle is the routing and authorization boundary.
2. The MLS group is the cryptographic boundary.
3. The Delivery Service is the transport boundary.
4. The application owns semantic meaning.
5. Pull is authoritative.
6. Push is optional and content-free.
7. The log is ordered and non-destructive within declared retention.
8. Cursor gaps are explicit.
9. No global user identity is required.
10. No shared application-domain state is created by the Delivery Service.
11. Initial MLS formation artifacts travel only out of band; no server-assisted bootstrap in V1.
12. Long-term information belongs locally to each user; the Delivery Service keeps only a bounded configured transport log and minimal lifecycle metadata. No server-side successor projection.

13. Recovery must not roll back security, retention, committed sequence or namespace state, and must never reissue a CircleID that any record still holds. Uncertain continuity fails closed; no automatic historical restoration.
14. No Delivery Service endpoint-delivery, processing or human-read receipt extension in V1. Local cursor is not a shared acknowledgement.


## Appendix C. Editorial publication and review status (informative)

The consolidated independent publication is generated from this text and the companion profiles listed in [the edition inventory](../tools/publication/edition.json). The open architecture review findings in [OPEN-ISSUES.md](OPEN-ISSUES.md) record unresolved release blockers and their required resolutions. The publication is not an implementation-ready security approval or a claim of independent certification. A conflict identified in the review MUST NOT be silently resolved by guessing precedence. The published HTML, OpenAPI and source bundle are tied to the same revision.

## Appendix D. HTTP security consolidation (AC-02 candidate)

Every /v1 response, including discovery, negative routes, errors and bodyless successes, MUST carry Cache-Control: no-store; every CirclePost client request MUST bypass caches and send Cache-Control: no-store, no-cache. No conditional or range requests or automatic redirect replay. Every CirclePost-generated 401 MUST carry the single challenge WWW-Authenticate: CirclePost-Signature realm="circlepost-v1"; this private scheme is not IANA-registered and signals the existing RFC 9421 profile, not an Authorization credential. Canonical request-target grammar and error precedence are specified in CP-AP-001 sections 13–16. These sections refine all lifecycle profiles. Design rationale is in [RATIONALE.md](RATIONALE.md). No signature-base change, new route or bearer credential.

## Appendix E. Offline and cryptographic continuity (AC-03 candidate)

See CP-MLS-001 and CP-KL-001; design rationale is in [RATIONALE.md](RATIONALE.md). Offline application intent is local, independent of transport submission. Every prepared MLS record binds its immutable predecessor in both the HTTP target and MLS authenticated_data. The Delivery Service remains opaque. Live and historical CirclePost authorization public keys are unique within a Circle's lifetime records, not across Circles. No old-epoch secret cache, no automatic re-encryption of uncertain sends, no key reuse or rollback. The configured logical retention and resource offer (CP-RT-001, CP-RL-001) do not change the signed predecessor or MLS AAD.

## Appendix F. Operational and native boundaries (AC-04 candidate)

CP-BR-001 defines qualified current-state native durability, compatible deployment, incident fail-stop and a bounded trusted-platform fault model. Historical production restore, automatic same-Circle recovery and an independent external per-operation ticket protocol are outside the initial architecture. Undetected rollback of the entire trusted platform/administration domain is not independently detectable; do not claim otherwise. No protected service when required continuity, execution or time is unqualified. No public recovery API or additional protocol state.

CP-PT-001 section 6 and CP-PM-001 section 6 retain the narrow native adapter, conservative invalidation, registered FID-only Android target and bounded local reconciliation. Optional Push does not delay or undo a durable Core Append. A failure only in native delivery or optional protection does not disable qualified Core; uncertainty in shared current state, execution or time invokes CP-BR-001 quarantine. Positive Push requires its separately qualified target profile.

## Appendix G. Wire representation and compatibility (AC-05 candidate)

### G.1 Exact representation

CirclePost JSON bodies are a bounded interoperable subset of RFC 8259 and RFC 7493. UTF-8 only, no BOM, no invalid UTF-8 or unpaired UTF-16 surrogate escapes, no duplicate object member names after JSON unescaping, no normalization of strings. JSON object order is immaterial except for explicitly JCS-canonical formation requests/commitments (RFC 8785). All wire JSON numeric tokens MUST be canonical nonnegative integer decimal tokens (0 or nonzero digit followed by digits), at most 9007199254740991, not fractions, exponent notation, negative zero, NaN or Infinity. Validate before conversion to a host numeric type. Exact required fields, types and bounds are specified by OpenAPI 3.1, JSON Schema 2020-12 and these behavioral rules; schema validity alone is insufficient. Verify exact signed body bytes before trusting content. Reject duplicate names, malformed syntax, excess nesting (>16 value levels), more than 128 members per object or more than 128 items per array before protected semantic processing; honor prior ingress/framing/proof error precedence. Reject invalid control JSON with generic 400, invalid schema/semantic content with applicable 400/422 (see operation/error matrix). No opaque Append payload parsing.

CirclePost sequence, head, floor, cursor and atHead are ASCII canonical unsigned decimal strings of 1..20 digits, exact values in 0..18446744073709551615. Assignable log sequences are 1..18446744073709551614; head/atHead are at most that value. The final UInt64 value is reserved for an empty retained floor, never assigned as sequence. after may express the full UInt64 domain; ahead remains 400 cursor_ahead. Reject invalid/out-of-domain representations before lookup; perform exact comparison/addition, no overflow/wrap, no implicit conversion through binary64 or signed SQLite INTEGER. After closure, logical retention, retained-id classification, absent-ID freshness and exact predecessor checks, an otherwise eligible genuinely new Append at maximum assignable head returns generic 503 circlepost.delivery_service_unavailable before new-message daily/retained quota checks. Do not assign the reserved floor value or consume new-message allowance, storage or Push; admitted proof remains spent. An eligible retained exact retry still returns the original receipt under the existing rules. No Retry-After promise for permanent sequence exhaustion. Floor in 1..head+1, empty suffix at floor=head+1. A Fetch limit may be a longer positive decimal within the original request-target byte limit: clamp to 100 by digit length/lexicographic comparison BEFORE numeric conversion, not unbounded BigInt construction. No silently shortened page.

All CirclePost UTC Unix-second timestamps (including MessageID issuedAt, HTTP signature timestamps, formation, rotation, receipt and watermark) are in 0..253402300799, corresponding to 1970-01-01T00:00:00Z through 9999-12-31T23:59:59Z. Use proleptic Gregorian UTC calendar and Unix-second arithmetic; no leap-second :60, offsets, lowercase t/z, fractional seconds, 24:00 or impossible calendar dates in RFC 3339 strings. Serialize dates exactly 20 ASCII characters and parse with calendar round-trip checks. Validate every computed deadline before new admission or mutation, including retention, formation, rotation, closure ordinary access, receipt and replay grace. If current time or a promised future deadline is unrepresentable or uncertain, fail closed with generic 503 (invalid input timestamp follows its prior syntax/semantic rule); do not shorten an accepted window. Plan operator service retirement before the calendar limit, preserve already committed deadlines and permit safe expiry/cleanup and authorized retained reads/retries as long as all relevant facts remain representable. Native APNs invalidation milliseconds and monotonic elapsed scheduler values have their separately specified safe-integer domains. Namespace ceilings and root versions remain safe integers, not timestamps. MLS epoch is its existing exact uint64, independent of CirclePost sequence.

### G.2 Byte and response limits

Maintain existing 4096-octet original request-target and 16384-octet request-header limits; for JSON control body <=16384 octets, Append <=65536 opaque octets, logical page <=100 rows and <=524288 decoded payload octets. Origin-generated response headers <=16384 aggregate name/value octets, MessagePage JSON <=1048576 content octets, all other CirclePost JSON/Problem responses <=16384 content octets, bodyless success exactly zero. Use no Content-Encoding, including on CirclePost responses; count streamed bytes and reject oversize before parsing. No response truncation or silent reduction of the required longest contiguous page. Compact JSON UTF-8 serialization suffices: for 100 rows, sum of unpadded base64url lengths <= floor(4*524288/3)+100 = 699150; each row's other fixed fields, quotes, delimiters and keys fit <=256 ASCII octets, page envelope <=512, hence compact upper bound 725262 <1048576. A payload must decode and re-encode exactly, be nonempty and <=65536 octets; bounds on individual encodings, metadata and array length apply before allocation. JSON escaping/whitespace cannot justify exceeding the byte cap. Verify decoded page total, contiguous sequence from after+1, floor/head, nextCursor, hasMore, nondecreasing storedAt and exact closed-state timestamp presence. Empty page permitted only at head. All missing needed history remains an error. Real parser/streaming, worst-case resource and native SDK qualification are separate gates.

### G.3 Discovery compatibility

Canonical edition grammar is major.minor.patch with canonical nonnegative decimal components <=9999; prerelease review identifiers only 0.1.0-draft.N (N in 1..9999). Current exact edition 0.1.0-draft.23 and /v1; no production 1.0.0 advertisement by a scaffold. Feature/profile lists are unique, <=32 items, canonical lowercase ASCII identifiers 1..64 bytes; order immaterial. Required Core feature set is exactly circle-provisioning, circle-activation, member-authorization, ordered-log, append-idempotency, non-destructive-fetch, retention-gap-detection, circle-leave, formation-abort, conditional-append. Unknown/missing/duplicate required feature fails compatibility. formationProfiles MUST be exactly ["circlepost-formation-async-v1"] in this edition; no implicit downgrade or legacy fallback. Compare the eleven fixed limits by exact named values and validate the six configured fields and their relationships under CP-RL-001/RT-001, not JSON object ordering. Require a stable offer for the pinned canonical origin, exact matching retention fields including Head, and a positive safe-integer namespace ceiling maxLiveCircles. Before first provision, durably pin the validated offer for the Circle at each endpoint (no new signed formation field). On every later discovery for that Circle compare the applicable fixed and configured fields and retention against that pinned offer; a mismatch is incompatible, not permission to reinterpret existing deadlines, quotas or prepared records. Check every received Head.minimumRetentionSeconds against pinned R. Namespace ceilings and optional capability may change only compatibly with the existing profile, security state and accepted obligations; no use of a stale or unqualified advertisement. Reject incompatible or unqualified changed offers without automatic migration. A distinct origin is required for an incompatible offer; existing Circles retain original accepted deadlines. A Delivery Service MUST ensure all instances at the origin enforce that offer and the same compatible protocol during rollout. No overlapping Core/optional names. Required negative Welcome marker exact, prohibited receipt/bootstrap feature aliases and marker stay forbidden. Positive Push requires optional push name, exact tokenProtectionProfile and targetProfile, nonempty unique qualified platform/mode sets; negative/absent Push forbids push name. Unknown optional names may be ignored only when not prohibited and without unknown fields in the closed discovery object; adding a new field requires explicit compatibility review. No unknown capability can enlarge authorization or permit alternative targets. The optional object `clientAdmission` is permitted if and only if `supportedOptionalFeatures` contains `client-admission`, and is then validated under CP-CA-001 §2; it is part of the pinned offer. Fetch current discovery with no-store before formation, resumption/first private request per app session and after compatibility/credential/deployment changes; incompatibility stops network preparation/transmission, preserves local data and unresolved attempt. Discovery is a declaration, not proof of actual conformance.

### G.4 Status and body contract

[wire-contract.json](../conformance/wire-contract.json) inventories all 13 operation IDs (including the optional issueAdmissionTokens of CP-CA-001), their allowed origin-generated status/code pairs, request/response body schemas/media types, and generic bounded ingress errors. All assigned routes use that matrix, prior authorization precedence and the owning lifecycle profiles. Every Problem has exact HTTP status, known allowed code, bounded type/title and optional safe fields; only cursor_expired may carry the three cursor fields, which are required together. Unknown fields in wire objects (including discovery/Problem) are rejected in this edition. Never use an unknown error or incompatible response as proof of acceptance or nonacceptance; stop/reconcile. Legacy key-unknown and scaffold-incomplete codes are not conformant. Bounded malformed ingress may use generic 400/413/414/431 independently of protected lookup; non-CirclePost intermediary errors remain untrusted failures, never success or lifecycle evidence. Origin 429 has positive canonical Retry-After seconds; 503 may include it. Preserve all no-store and 401 challenge rules of Appendix D. The optional admission route and its two named schemas belong to CP-CA-001; the three formation routes are under /v1/formations. Review of the exact field/status matrix against actual independently implemented clients/Delivery Services remains required.


The restricted schema validator is a local executable witness for the 17 named schemas and the explicit status inventory, not a general JSON Schema 2020-12 implementation. Actual independent standards validator, raw occurrence parser and native wire qualification remain required.
