# CDA-FP-001 — Circle Formation and Roster Binding

**Status:** Normative candidate for CDA V1; OI-02 review pending.
**Version:** 1.0-draft.7
**Date:** 2026-11-30

This profile defines the initial fixed-roster Circle formation ceremony and its binding to CDA provisioning and activation. It does not replace RFC 9420, select a production MLS engine, or qualify a native QR implementation. The Provider remains an opaque Delivery Service, not an Authentication Service for human identity or an MLS endpoint.

The key words MUST, MUST NOT, SHOULD and MAY have the meanings of BCP 14 (RFC 2119 and RFC 8174) when capitalized.

## 1. Invariants and trust assumptions

- Each Member controls a fresh, independent CDA Ed25519 authorization key and a distinct MLS credential signing key for this Circle. No global directory, accounts, shared private keys, or trust-on-server-roster is permitted.
- The initial roster is immutable. The creator coordinates formation only; after activation it has no special privileges.
- The initial profile is a small, physically co-present ceremony. Every participant independently scans the invitation from the intended creator and the offer and final ready record from every other intended participant's own device. A forwarded QR, server-supplied key or screenshot is not an authenticated substitute. Human recognition is the out-of-band trust root; the protocol does not certify civil identity.
- KeyPackages and Welcome bytes travel exclusively out of band in V1. QR may carry just the small authenticated descriptor; a local file or other local transfer may carry the bytes whose digest is pinned. QR fragmentation, NFC and remote pairing are outside this baseline. CDA-D03 (OI-03/OI-11 review candidate) excludes provider-assisted bootstrap from V1; a failed local transfer MUST NOT trigger a network fallback.
- A conforming client MUST finish local roster and MLS verification before provisioning or sending an activation confirmation. The Provider cannot establish that these human/client checks took place; it can verify signatures, roster consistency and unanimous technical confirmation only.
- An active malicious endpoint can disclose data and falsely assert that it performed local checks. A malicious Provider can withhold or equivocate about status. No claim of transparency, universal identity or guaranteed delivery follows from this ceremony.

## 2. Canonical encoding

Use RFC 8785 JCS, UTF-8 without BOM. The schema below uses only ASCII strings, nonnegative safe integers, null, arrays and objects. Reject duplicate properties, unknown properties, invalid UTF-8, invalid field types and noncanonical binary encodings before comparison. Local QR and formation request bodies MUST contain the exact JCS bytes of the respective object, not re-encoded display text. A JSON parser that discards duplicates without checking canonical byte equality is insufficient. Array order is not normalized by JCS: the roster and offers MUST be sorted by ASCII MemberID, strictly increasing; duplicates and noncanonical array order are rejected.

All CircleID, formationID, MemberID and keyID values are canonical unpadded base64url encodings of 16 fresh CSPRNG octets (22 characters). CircleID and formationID are distinct random values. Each Member independently generates its own MemberID and keyID. An authorizationKey is exactly {keyID, algorithm, publicKey}; algorithm is ed25519 and publicKey is canonical unpadded base64url of 32 raw Ed25519 octets. Decode and re-encode to check unused bits as well as length. Provider MUST strictly validate authorization public keys and reject duplicate canonical key bytes across the entire initial roster under CDA-KL-001 section 8 before first reservation/commit; no MLS-key parsing at Provider. All digest strings below are canonical unpadded base64url of 32 SHA-256 octets.

Provider origin is the exact canonical ASCII HTTPS origin (RFC 6454; lower-case ASCII host, no default port, no path, trailing slash, userinfo, query or fragment). The origin is explicitly selected/approved by each participant and pinned; no cross-origin redirects, rebinding or silently substituted provider is allowed. A Circle cannot be moved to another origin by changing a URL in the client.

Define H(label, object) = BASE64URL(SHA-256(ASCII(label) || 0x00 || JCS(object))). Labels are exact case-sensitive ASCII strings shown below. This is application transcript hashing, not a new cipher, MLS signature construction or replacement for HTTP Message Signatures. Digest of a binary artifact below means SHA-256 of exact bytes (unpadded base64url representation).

## 3. Invitation and offers

A QR contains the literal prefix CDA1: followed by unpadded base64url of the canonical JSON record. Three exact record types are supported. Reject unknown types/versions and noncanonical records; do not launch a URL from a scan.

Invitation fields:
- type: invite
- formationProfile: cda-formation-v1
- circleID, formationID, providerOrigin, creatorMemberID
- issuedAt and expiresAt: integer UTC Unix seconds, expiresAt = issuedAt + 86400, within JSON safe integer range; future-issued tolerance at most 60 seconds; expiry strict.
- mlsVersion: 1 (MLS 1.0); cipherSuite: 1 (0x0001), exactly, under CDA-MLS-001 / circle-mls-v1. The existing cda-formation-v1 identifier binds this candidate profile; no extra negotiation field, alternate suite, downgrade or fallback. Reject any other value even if all offers would support it. Engine and native qualification remain open.

I = H("CDA/1/invitation", invitation).

Each Member's own device generates an offer with exactly:
- type: offer
- invitationCommitment: I
- memberID, authorizationKey
- mlsCredentialDigest: SHA-256 of the RFC 9420 TLS-serialized Credential;
- mlsSignatureKeyDigest: SHA-256 of the raw MLS signature public-key octets (without the TLS vector length);
- keyPackageDigest: SHA-256 of the exact RFC 9420 TLS-serialized MLSMessage containing its KeyPackage; null only for the creator, whose initial leaf credential and signing key are still pinned.

The initial local credential policy is MLS BasicCredential with identity equal to the raw 16 MemberID octets. Clients MUST validate the binding to the MLS signing key using the individually scanned offer, not just trust the BasicCredential or its self-signature. The provider never receives offers or MLS public keys through formation endpoints. The MLS credential and key pair MUST be distinct from the CDA key. A client MUST reject duplicate MemberIDs, duplicate CDA public keys, duplicate MLS signing-key digests, duplicate non-null KeyPackage digests, a missing creator, or a peer not personally verified. All non-creator KeyPackages are single-use, fresh for the attempt, and validated under RFC 9420 (including signature, lifetime, suite, credential and leaf checks). No last-resort packages.

The local ceremony MUST complete within 1800 seconds measured monotonically by each device from its first invitation creation/scan, and before the invitation expiry. A restart, uncertain monotonic continuity, clock rollback, roster change, failed verification or expiry requires a fresh attempt. Once the locally verified ceremony completes, its durable state MAY be used to activate over the network until expiresAt (24 hours from issuedAt). These are candidate profile defaults, not provider message retention or key-rotation timeouts.

## 4. Roster descriptor and MLS formation

Every client constructs identical descriptor D with exactly the following fields copied from the verified invitation: formationProfile, circleID, formationID, providerOrigin, creatorMemberID, issuedAt, expiresAt; plus roster, the strictly sorted array of {memberID, authorizationKey} projected from the individually verified offers. The creator occurs exactly once and has no administrative authority.

R0 = H("CDA/1/routing-roster", D).

The creator initializes an MLS group at epoch 0 with group_id equal to the raw 16 CircleID octets. It adds all other verified members in one Commit with all Add proposals by value and a populated UpdatePath (CDA-MLS-001; no external joins, PSK, preexisting groups or other membership operations). All peers MUST reach epoch 1, using the invitation's version and suite. The creator supplies the same exact MLSMessage Welcome bytes to every joining Member, including the ratchet_tree extension in GroupInfo. Each joining client validates its Welcome and tree using RFC 9420 and verifies the exact set of nonblank leaves against its locally pinned offers: the identity and signature key of every leaf, including its own and the creator's, must match. The creator performs the same roster check on its resulting state. The creator's sole initial leaf and resulting leaf MUST preserve its pinned credential and signature key.

The exact KeyPackage and Welcome objects MUST be consumed/validated by the MLS engine; a matching digest alone is insufficient. Require single-use KeyPackage private state; if the attempt aborts, discard it and the unfinished group. The chosen MLS engine MUST expose enough verified state to perform all these checks (CDA-MLS-001 engine admission and native qualification gates).

Each client independently constructs local transcript T with exactly:
- invitation (the exact verified object);
- offers (the exact verified offer records sorted by MemberID);
- routingCommitment: R0;
- mlsGroupID: circleID (base64url of actual verified MLS group_id);
- mlsEpoch: "1" (string);
- groupContextDigest: SHA-256 of the exact RFC 9420 TLS serialization of the verified GroupContext at epoch 1;
- welcomeDigest: SHA-256 of the exact common MLSMessage Welcome bytes;
- epochAuthenticator: canonical unpadded base64url of the verified RFC 9420 Section 8.7 epoch_authenticator (length dictated by the negotiated suite).

C = H("CDA/1/formation-context", T).
R = H("CDA/1/roster-commitment", {"descriptor":D,"formationContextCommitment":C}).

T, epochAuthenticator, credentials, KeyPackages, GroupContext and Welcome bytes are local/out-of-band only in this profile. Do not send them in CDA provisioning, activation, Push, logs or diagnostics. Erase the standalone authenticator/transient transcript when no longer needed; retain the commitment and minimum verified trust evidence securely. The Provider receives C and R, not the preimage T. These hashes are equality/binding witnesses; they do not prove MLS conformance to the Provider.

## 5. Mutual readiness

Each participant displays its complete intended roster with locally verified human labels and allows explicit confirmation only after all checks in Sections 3–4 succeeded. After that confirmation its device displays a ready QR with exactly {type:"ready", invitationCommitment:I, memberID, rosterCommitment:R}. Every participant directly scans every other participant's ready QR from that participant's device and compares the full 32-octet commitment with its own; its own confirmed ready record completes the set. Do not count duplicates or accept a QR from an unverified Member. A short displayed code MAY aid recognition but MUST NOT replace the full comparison.

All devices must persist their own immutable local readiness and pinned D, C and R before using CDA. A peer that aborts or discovers disagreement MUST NOT send activation. No Provider status or roster may set the client's local readiness flag. The Provider does not collect ready QRs. The independently signed HTTP confirmations in Section 6 are separate technical attestations of each Member's locally completed ceremony, not a server verification of MLS or a proof of human identity.

## 6. Provider contract

All requests below use CDA-AP-001 including RFC 9421 signatures, fresh nonces and RFC 9530 digests. Formation JSON requests are JCS canonical (Content-Type application/json). Check origin, exact path CircleID, formationProfile, schema, canonical encodings, creation/expiry and advertised capacity before allocating storage. CDA-RL-001 requires 2–4 Members, pre-authentication bounds and a namespace reservation for the full Circle envelope and permanent non-reuse slot before first durable provisioning; no reservation for an invalid proof, and no new reservation for an authorized retry. The signed 86400-second formation deadline is unchanged. The server independently recomputes R from D and C, and never accepts an arbitrary commitment paired with a different routing roster. It cannot recompute C.

### 6.1 Provision

PUT /v1/circles/{circleID} body: D's fields flattened, plus formationContextCommitment:C and rosterCommitment:R. No extra fields. Header MemberID MUST equal creatorMemberID. For a previously nonexistent Circle, verify the signature against the creator's included public key and keyID, and atomically consume its nonce and reserve the CircleID, persist immutable descriptor, C, R, initial pending keys and empty confirmation set. No other Member may provision. No unauthenticated allocation.

Return 201 pending on first success. For an existing Circle, only the registered creator's initial key while pending (or that same key still active after activation) can retry; validate against the stored key, never a replacement key from the body. Byte-identical JCS body with fresh HTTP signature returns 200 current status, without clearing confirmations or resetting time. A different body returns 409 cda.circle_conflict to an authorized caller; unknown/unauthorized callers get the normal nondisclosing authentication failure. Circle IDs cannot be recycled. Never recreate expired or aborted Circles. The deadline is fixed by the signed descriptor, not by first network receipt.

### 6.2 Activation

POST /v1/circles/{circleID}/activation body exactly {formationID,rosterCommitment}. Each Member, including the creator, independently signs with its initial pending key after local readiness. The Provider MUST check both values against the immutable provisioning record; a mismatch is 409 cda.roster_commitment_conflict and never counts. The signed target binds the origin and CircleID; the body digest binds the agreed formation. One valid confirmation per unique MemberID is durably recorded with initial keyID and commitment. Duplicate matching confirmations with fresh nonces are idempotent and do not increase the count. The last unique confirmation and activation of all initial keys and the Circle MUST be one serializable transaction, with current deadline and state checked in that transaction. Return 202 pending until all Members have confirmed, then 200 active. A lost final response is recovered by the same confirmation, newly signed by the initial key if still active; return 200 without reactivation. A subsequently retired/revoked key is not authorized by this retry rule. After ordinary closure, even a still-active initial reader key cannot retry provisioning or activation; return 410 cda.circle_closed to that authorized reader.

A pending Circle cannot append, fetch ordinary messages, rotate keys, register Push, or use ordinary leave. V1 has no server Welcome operation in any lifecycle state (CDA-D03). Pending initial keys are authorized only for creator provisioning retry, own activation and formation abort. No ordinary application message or post-formation MLS Commit is appended to the Circle Log before the client verifies matching active status and its local readiness. The initial out-of-band formation Commit, KeyPackages and Welcome bytes MUST NOT be sent via the Circle Log, Push or any CDA route. This is a client obligation; the Provider MUST NOT inspect opaque MLS messages to enforce their cryptographic type. Reject a status inconsistent with the pinned CircleID, formationID, R, roster size or activation outcome; do not accept a mismatched status as a new trust binding.

### 6.3 Abort, expiry and restart

POST /v1/circles/{circleID}/formation-abort body exactly {formationID,rosterCommitment}. Any initial Member may explicitly abort while pending, by signing with its own initial key. No permanent creator privilege. Serialize abort, activation and expiry: at now >= expiresAt a pending Circle expires; at earlier times the first committed terminal transition wins. A successful abort atomically closes the pending Circle, marks formationOutcome aborted, revokes all initial keys, and prevents future activation and appends. Expiry does the same with formationOutcome expired. Abort after activation returns 409 cda.formation_already_active for an authorized caller; use ordinary leave for active Circles. A closed Circle never becomes pending or active again.

To handle lost replies without reauthorizing revoked keys, the Provider MUST, within the defined terminal receipt window, verify a fresh signature against the retained historical initial public key solely to return a terminal formation response for the matching original formation. This exception is not operational authorization. The original aborting Member's matching abort retry returns 200 closed/aborted; other matching formation requests after abort/expiry return 410 cda.formation_aborted or cda.formation_expired. This is receipt/error access only; never authorize another operation or change the terminal outcome. Retain the minimal terminal record and verification keys for these retries through expiresAt + 300 seconds; after that, a still-verifiable proof receives generic 404; after verification metadata retirement, generic unknown-proof 401 applies under CDA-AP-001 sections 15–16, without identity disclosure. Retain a minimal CircleID non-reuse tombstone while the provider namespace remains operational. CDA-RT-001 and CDA-RL-001 define logical retirement and reserved namespace non-reuse capacity; OI-12 still gates restore. If unable to honor these rules, reject new provisioning, not silently recycle IDs.

A client can abort locally before any server contact; discard unfinished MLS state and pending credentials, never reuse the attempt or KeyPackages. If provisioning may have reached the Provider, stop ordinary communication and keep the initial credential and pinned formation record protected for abort retry and reconciliation until terminal status is confirmed or the terminal receipt window ends. Do not equate loss of a response with confirmed abort. If activation won the race, the client retains the credential and must use ordinary leave (OI-04) to close the active Circle if desired; the formation timeout does not close an active Circle. Explicit local abandonment/key loss is possible but cannot claim remote closure. Server expiry handles still-pending resources; no administrative replacement. A restart uses fresh CircleID, formationID, MemberIDs, keyIDs and MLS keys/group. No automatic migration of history. Formation expiry and later HTTP authorization-key rotation expiry are unrelated.

### 6.4 Status and capability

CircleStatus contains circleID, formationID, rosterCommitment, rosterSize, confirmationsReceived, expiresAt, state and formationOutcome (pending, activated, aborted, expired). State pending implies outcome pending; state active implies activated and count == size; state closed may have activated (ordinary leave), aborted or expired. Count is of distinct MemberIDs. Terminal status cannot be used to infer human identity, reading or professional consent. Capabilities MUST advertise formationProfiles including cda-formation-v1 for this candidate; no unqualified scaffold may claim it.

## 7. Security and qualification

- Pin the entire verified local roster, invitation/provider scope and MLS state; reject any substituted key, artifact, member, group, epoch, suite, commitment or stale attempt. Compare full commitments through the physical channel; never send raw epochAuthenticator to the Provider.
- Require fresh, isolated keys and no cross-Circle lookup. Protect in-progress secrets, QR inputs, local trust records and MLS state; handle crash recovery without reusing a KeyPackage or undoing terminal state.
- HTTP signature verification and nonce checks are unchanged from OI-01. The narrow pending/terminal formation authorization paths above and CDA-CL-001's separate ordinary Leave receipt exception are the only lifecycle amendments. The exceptions never overlap (aborted/expired versus activated formation). Recheck authorization and deadline at durable mutation to prevent races with revocation, rotation or expiry.
- Provider ordering does not guarantee resistance to malicious log forks. Actual MLS processing, native QR UX, KeyPackage/Welcome interoperability, secure local storage, concurrency/rollback, abuse protection, and independent security review remain release gates.

## 8. References

- RFC 9420, Sections 5.3, 8.7, 10, 11, 12.4.3, 16.8.
- RFC 9750, Sections 5.2, 8.4.2, 8.4.3.
- RFC 8785 (JCS); RFC 6454 (origin); RFC 4648 (base64url).
- RFC 9421 and RFC 9530; CDA-AP-001 and CDA-KL-001.

End of CDA-FP-001 candidate.
