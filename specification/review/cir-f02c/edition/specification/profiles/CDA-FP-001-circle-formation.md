# CDA-FP-001 — Intentional Asynchronous Circle Formation and Roster Binding

**Status:** Integrated normative review candidate, OI-02/OI-03/OI-11 and independent crypto review OPEN.  
**Edition:** 0.1.0-draft.19; **formation profile:** cda-formation-async-v1.  
**Source lineage:** CIR-FORM-R1, CIR-F01A/B, CIR-F02A/B. This profile replaces the prior co-present all-peer ceremony within this review edition only. The original draft.18 and its evidence remain separately pinned. No freeze, runtime admission or conformance claim.

## 1. Scope, invariants and identity

A Shared Circle is intentionally established for 2–8 fixed human memberships, initially one technical Member per human. A Personal Circle requires no shared MLS/CDA formation. The complete intended roster is defined before any usable invitation. Personal recognition and direct initiator-to-invitee pairing establish trust; other member bindings are initiator-attested, not falsely described as directly authenticated humans. Participants MUST inspect and explicitly accept the original agreement and fixed policy. The initiator has temporary coordination authority only; after activation all members are equal. No permanent administrator, voting, extension, global identity, server roster registry, automatic history disclosure or consumer-domain object. Formation and provider provisioning are distinct. No ordinary application payload before independent local qualification and matching active CDA state.

For the initial single-device-per-human profile, use one stable Circle-local MembershipID, encoded by the existing CDA MemberID. The human and technical membership are semantically distinct, but the identifier value is identical. Preserve the MLS BasicCredential identity as exactly the decoded 16 MemberID octets, not its textual encoding. MembershipID is not a device ID, key ID, natural-person identifier or global account.

The intended ParticipantSlotID MUST be a separate fresh 128-bit random value, reserved before pairing; it is local to the attempt and never sent to CDA. CircleID, FormationID, SlotID, MemberID, InvitationID and keyID use canonical unpadded base64url of 16 CSPRNG octets, with role-specific typed validation and appropriate scope/uniqueness. CircleID and FormationID MUST differ. A keyID is an authorization-key record identifier, not a MembershipID or DeviceInstanceID. The initial authorized device is identified by the immutable bound credential bundle, not another persistent wire UUID. The bundle is attempt-local evidence; ordinary authorized CDA key rotation remains governed by CDA-KL-001 and does not create another human membership. A future recovery profile may introduce device-instance identifiers or a different projection only after CR-02 review; it MUST preserve stable membership and MUST NOT silently reinterpret an existing Circle.

Every slot MUST have exactly one qualified binding at G01; distinct slots MUST NOT share MemberIDs, authorization public keys, MLS signing keys or independently generated formation keys. Preserve the initial Circle-wide distinct Ed25519 public-key requirement across CDA and MLS roles and extend the same non-reuse invariant to the temporary formation signer. Independently validate the X25519 recipient keys; no duplicate recipient key across the intended technical Members. Reject duplicate selected noncreator KeyPackage digests. These are admission checks, not a proof of independent secret generation or civil identity. Duplicate labels are legal. This prevents technical duplicate bindings, not a dishonest initiator pretending two slots represent different humans. Identity recognition remains the out-of-band human trust root.

Initial authorizationKey is the unchanged CDA object (keyID, algorithm=ed25519, publicKey). MLS signature and encryption keys remain distinct from CDA authorization material. The temporary formation signer and OOB encryption credentials proposed below are independent of both. Proof of possession of the formation signer and OOB key belongs to pairing; actual MLS credential/KeyPackage/Welcome validation belongs to G02; CDA authorization-key possession is proven by the existing signed provisioning/activation operations. Do not overload the dedicated CDA signing key with an unrelated application signing protocol or infer its possession solely from the QR. Initial binding pins all keys; activation fails if any required proof is missing.

## 2. Canonical record encoding and exact schemas

Use the closed local [F02A object library](../../protocol/formation/cir-f02a/CIR-F02A-wire-schema.json) and [F02B transfer library](../../protocol/formation/cir-f02b/CIR-F02B-wire-schema.json). The latter's F02A URN MUST resolve to the exact included adjacent schema, without network lookup. Select the specific root; neither library root validates arbitrary received data. Field, byte and cross-field rules below are conjunctive. These are local formation schemas, not additional CDA REST schemas.

### 2.1 Strict canonical encoding

Candidate objects MUST use RFC 8785 JCS restricted to nonnegative canonical integer tokens 0..9007199254740991, JSON strings of valid Unicode scalars, arrays, objects and explicit null (only where the schema permits). Boolean values may appear in general JCS witnesses but not where a formation field requires another type. UTF-8 only; no BOM, invalid UTF-8, surrogate escape that does not denote a scalar, duplicate decoded names, extra fields, trailing data, negative zero, exponent, fraction, NaN or Infinity. Compare original input bytes to canonical bytes, not a lossy normalization. Parse/validate limits before unbounded work or protected semantic processing: candidate local JSON record ceiling 262144 bytes, 16 value levels, 128 members or items per container. Production streaming/preparse enforcement, exact file envelope size and resource measurements are open. The Python witness bounds after JSON decoding and is not an untrusted production parser. No general-number JCS conformance is claimed.

JCS property-name comparison uses unsigned UTF-16 code units, not Swift Unicode scalar order, locale collation or host string equality that normalizes equivalent forms. Semantic array order is separately defined; JCS does not sort arrays. Strings are not normalized. Labels may coincide; require 1..128 UTF-8 bytes, no C0/C1 controls; UI spoofing/bidi checks remain required. Schema maxLength is a character bound, not a byte bound; the semantic byte rule is additional. The schema's broad HTTPS pattern does not establish canonical origin admission.

Provider origin is the exact canonical ASCII HTTPS origin (RFC 6454; lower-case ASCII host, no default port, no path, trailing slash, userinfo, query or fragment). The origin is explicitly selected/approved by each participant and pinned; no cross-origin redirects, rebinding or silently substituted provider is allowed. A Circle cannot be moved to another origin by changing a URL in the client. The encoded origin MUST fit the existing 512-byte ASCII bound; apply the exact ingress and no-redirect contract of CDA-AP-001.

IDs are 16 raw octets, digests and raw Ed25519/X25519 public keys 32, signatures 64, encoded unpadded canonical base64url with decode/re-encode checks (22, 43 and 86 characters respectively). Strict actual key/point validation and proof of possession are separate. Random production identifiers and distinct per-attempt independent credentials are required; the deterministic witness intentionally reuses public test seeds across isolated graph recipes and is never a production multi-Circle/key-isolation witness. Timestamps use exact integers 0..253402300799 with checked downstream arithmetic; CDA sequence/cursor values retain canonical UInt64 decimal strings and reserved floor, not JSON numbers.

### 2.2 Signed records

The JSON schema defines the closed field sets and required root types, including both body and signed wrapper definitions. Six signed record classes use exactly {body, signature}. The raw 64-byte Ed25519 signature is computed over:

    ASCII("CIR/async/1/sign/" + body.type) || 0x00 || JCS_UTF8(body)

Only the six exact case-sensitive type values below are allowed. The signature key is the pinned temporary formation key for the authorized signer, not a CDA HTTP key, MLS credential key or arbitrary key asserted by the received body. Verify proof, canonical bytes, scope, field invariants and phase; no signature alone authorizes admission. The signer IDs are stable MembershipID / technical MemberID in the one-device profile.

| Type | Authorized signer | Bound purpose and fields |
|---|---|---|
| invite | Initiator | I, slotID, unique invitationID, generation, issuedAt, expiresAt. The directly authenticated initial manifest pins the initiator's formation signing and recipient public keys; actual QR/pairing bootstrap still requires its reviewed transcript. |
| accept | Member owning that slot | I, slotID, exact signed invitation commitment, actual pairing transcript digest, acceptedAt, authorizationKey, MLS signing key, formation signing key, recipient key. |
| attest | Initiator | I, slotID, bound memberID, exact signed acceptance commitment, boundAt. |
| start | Initiator | I, B, F issuedAt, E expiresAt. |
| offer | Each noncreator | F0, own slot, revision, offeredAt, exact KeyPackage byte digest. Actual MLS bytes and lifetime checked by engine. |
| ready | Each qualified member | I, R, own slot, verified groupContextDigest, pinned formation signing key, issuedAt, purpose-specific exporterWitness. |

Every body also contains formationProfile, circleID, formationID and signerMemberID. The own-slot acceptance and attestation remain explicit; only the initiator own-slot binding has null invitation, invitationCommitment and pairingTranscriptDigest. All other bindings have a nonnull signed invitation and actual pairing digest. Own-slot keys MUST equal manifest-pinned creator keys. A signed invitation's generation and identity are bound by its exact wrapper hash in acceptance; they are not duplicated as separate mutable fields. Candidate generation/revision bound 1..32 per slot/member is a new bounded-work recommendation, not an earlier owner decision. Durable high-water, supersession, same-context retry and exhaustion handling remain lifecycle gates. Human labels, formation keys and signed pairing records never enter CDA.

M is the intended manifest (including creator formation signing/recipient public keys as a concrete freeze-time refinement). B object contains exactly I and the signed invitation/acceptance/attestation binding records. Require complete unique slot set, strictly increasing ASCII SlotID in M and B, exactly one creator, distinct MemberIDs and independent key material, exact scope and commitment equality. Actual key independence across roles, live possession, freshness, authorization and local antirollback cannot be inferred from these static records.

## 3. Intended roster, deadlines and direct pairing

### 3.1 Immutable manifest

Canonical object M is the closed manifest root in the F02A schema library. Its exact required fields are:

| Field | Rule |
|---|---|
| formationProfile | Exact successor profile token, no downgrade |
| circleID, formationID | Fresh non-reusable scope |
| providerOrigin | Exact canonical ASCII HTTPS origin, explicit participant approval |
| membershipPolicy | Fixed V1 token only; unsupported values reject |
| creatorMemberID, initiatorSlotID | Initiator identity and own intended position |
| initiatorFormationSigningKey, initiatorRecipientKey | Independently generated creator formation keys, pinned at freeze and in Q1 |
| humanIssuedAt, humanExpiresAt | H and H+604800; frozen before first external invitation |
| mlsVersion, cipherSuite | 1, 1 under admitted CDA-MLS-001 |
| slots | 2–8 distinct SlotIDs, sorted strictly by ASCII SlotID; each with its agreed display label |

Human labels are committed presentation values, not identity credentials. Proposed F02 bounds: valid Unicode scalar strings of 1–128 UTF-8 bytes per label, no control characters, no silent normalization or locale-sensitive ordering; assess spoofing/bidi rendering at the UI boundary. A local alias is not a mutation of M. No independent mutable participant count. Initiator's slot MUST occur exactly once.

At freeze H persist M and its commitment before export; invitations bind that commitment, their own slot, issuer, generation, expiry and pairing bootstrap. An unbound slot can receive a new invitation generation after durable supersession; an accepted bound slot cannot be reassigned. Pairing has its own 1800-second monotonic session bound and must complete before all applicable absolute expiries. A late imported historical acceptance is not evidence that the binding occurred before expiry. Require actual admission before H+604800. Expiry is strict, including equality. A previously admitted binding does not become unbound merely because its used invitation later expires.

### 3.2 Single finalization start

After all slots are accepted and bound, the initiator durably fixes one finalization record FStart including intended manifest commitment, complete binding commitment set, F and E=F+86400. F MUST be strictly before H+604800. No second FStart with a different context, no sliding deadline on retry and no replacement of the roster. Recipients verify the original H interval, pinned agreement and FStart signature, require a locally trusted clock and reject future timestamps beyond the existing qualified skew policy; skew never extends expiry. An honest initiator emits FStart before the H cutoff. A remote signed timestamp is an assertion, not independent proof of when a malicious initiator actually emitted the record. A late recipient may accept the already committed FStart while E is still valid, subject to all binding and local state checks.

All new group formation/readiness emission and pending CDA provisioning/confirmation must occur before E. A response observing a previously valid active/terminal outcome can arrive after E; it does not renew or create a pending activation. Absolute times use checked integral UTC seconds in the CDA domain, with all downstream grace/deadline calculations also representable. Under clock uncertainty fail closed; a reboot never restarts a window.

Reuse the provider descriptor's existing issuedAt/expiresAt fields as F/E. The 7-day H window is client-only, not a server reservation. The provider cannot attest H or human consent. Its existing immutable 86400-second pending cutoff remains intact. Maximum honest elapsed formation time is strictly less than 8 days from H to new activation; observation may occur later.

### 3.3 Pair trust and credentials

Direct human recognition and mutual physical QR scanning remain the trust root. QR records are public bootstrap data, not bearer membership credentials or evidence of successful pairing. Never accept a forwarded QR screenshot or remotely asserted key as equivalent to direct recognition. Actual native capture, explicit consent, anti-relay assumptions and privacy UX require qualification. Cryptography cannot establish civil identity or prevent colluding humans from transferring secrets.

Use fresh temporary independent per-attempt Ed25519 formation signing and X25519 formation recipient keys, distinct from CDA and MLS credentials. QR-pinned key bytes and complete credential-bundle commitments are immutable during a pairing. Strict public-key and proof validation require admitted libraries. An initial signing-key signature alone is not proof of HPKE recipient-key possession. The proposed encrypted challenge exchange tests both roles without inventing a key-agreement primitive.

### 3.4 Exact QR roots

Each QR text is ASCII CIR1: followed by canonical unpadded base64url of the exact JCS UTF-8 QR object. No URI opening, implicit network action or normalization. Maximum candidate text length 2048 bytes. The two closed roots are:

- Q1 / qrInit: type=pair-qr-init; formationProfile, circleID, formationID, sessionID, slotID, intendedManifestCommitment (I), invitationCommitment, creatorMemberID, formationSigningKey, recipientKey, expiresAt.
- Q2 / qrResponse: type=pair-qr-response; same formationProfile, circleID, formationID, sessionID and slotID; q1Commitment, memberID, formationSigningKey, recipientKey, credentialCommitment.

The initiator creates Q1 for one unbound slot and a single fresh 16-byte sessionID. Before externalizing it, lock the selected signed invitation and its generation. Q1 keys MUST equal the immutable manifest's creator keys. Q2 MUST bind H("CIR/async/1/qr-init", Q1), the same scope and a distinct noncreator MemberID. The invitee generates its own bound credential bundle; credentialCommitment = H("CIR/async/1/pair-credentials", {memberID,authorizationKey,mlsSignatureKey,formationSigningKey,recipientKey}). Q2 signing and recipient public keys MUST equal the acceptance bundle keys. The creator authenticates Q2 through direct scanning of the intended participant's device.

Q1/Q2 reveal technical attempt-local identifiers and public keys to the direct observer, but no labels, full roster, secret challenges or domain content. Do not claim anonymity or unlinkability. Never export private keys in QR data.

### 3.5 Encrypted mutual challenge and membership admission

After both QR observations are locally pinned, derive Q = H("CIR/async/1/pair-qr", {q1:Q1,q2:Q2}). H is the existing F02A domain-separated JCS/SHA-256 function. The following transfers are exact ordered pair-session messages, not new independent membership authorities.

| Step | Sender → recipient | Kind | Closed payload |
|---|---|---|---|
| 1 | Initiator → invitee | pair-challenge | qrCommitment=Q, fresh secret 32-byte challenge, manifest M, signed invitation |
| 2 | Invitee → initiator | pair-response | qrCommitment=Q, challengeCommitment=H("CIR/async/1/transfer", exact step-1 signed wrapper), echo=step-1 challenge, fresh independent secret 32-byte challenge |
| 3 | Initiator → invitee | pair-confirm | qrCommitment=Q, responseCommitment=H("CIR/async/1/transfer", exact step-2 signed wrapper), echo=step-2 challenge |
| 4 | Invitee → initiator | acceptance | Exact F02A signed accept wrapper |
| 5 | Initiator → invitee | attestation | Exact F02A signed attest wrapper |

Before sending step 2, the invitee verifies the initiator's pinned signature and actual decrypted challenge, canonical M/I, intended roster, signed invitation, QR scope and own slot. Human participation consent is required before step 4, not inferred from challenge response. Before step 3 the initiator verifies the invitee's pinned signature, exact response link and echo. Before step 4 the invitee verifies step 3 and its own challenge echo. All three messages are signed by the direct QR-pinned key and protected to the other pinned recipient key. Echo values MUST remain encrypted in transit, never publicly displayed or forwarded as proof to other members. Under honest noncollusion/direct-session assumptions this binds access to both recipient keys and formation signers; it does not prove a nontransferable private key or defeat a malicious cooperating relay.

Both sides independently derive pairingTranscriptDigest = H("CIR/async/1/pair-transcript", {qrCommitment:Q,challengeCommitment:H("CIR/async/1/transfer", step1),responseCommitment:H("CIR/async/1/transfer", step2),confirmCommitment:H("CIR/async/1/transfer", step3)}). Here step1/2/3 are complete exact signed transfer wrappers, including their envelope IDs and payloads, not ciphertext or a newly signed replacement. This avoids a cycle through acceptance. F02A acceptance binds that digest and exact invitation wrapper commitment; initiator verifies the Q2 credential bundle, consent evidence, durable invitation generation and all scope/uniqueness rules before atomically consuming the slot and signing attestation. Invitee remains provisional until validated attestation or the same authenticated binding is included in complete B. Creator own-slot handling remains F02A's explicit null-invitation rule.

Persist exact outbound messages and their consumed state before I/O, and accepted steps before responding. No competing in-flight pairing for the same slot. Same exact transfer retry is idempotent while admissible; a restart with uncertain in-progress state requires a fresh session and, if necessary, a fresh invitation generation. A different signed pairing transcript for an already admitted slot never overwrites it. Invitation reissue/supersession follows F02A/F01B-B. The initiator's slot binding is not global proof of real-world identity.

No more than one live pairing session for a slot. If an invitation is declined or a committed person/label/policy changes, no automatic smaller group; abandon and start afresh. Invitation possession alone MUST NOT confer membership. A duplicate display label is legal. A bound slot is immutable and cannot be substituted by reissue. At G01 every intended slot MUST have exactly one qualified acceptance and binding, with full signed evidence and durable high-water checks.

## 4. Finalization, MLS and formation commitments

### 4.1 KeyPackage selection and verified initial state

Generate fresh KeyPackages close to the finalization window rather than requiring Monday's package to survive until Wednesday. Each noncreator's offer is authenticated to FStart and the immutable membership/MLS signing key, binds the digest of the exact RFC 9420 KeyPackage bytes and has a strictly monotone offer revision within the attempt. The creator need not provide an Add KeyPackage for itself. No expired or previously consumed package or uncertain private state. Any reissue before selection/lock must preserve credential identity, invalidate the old offer for new selection and retain qualified non-reuse state. The creator must select only a current valid package; recipients must verify the selected package and reject a superseded own offer. If the context has been locked or an initial group artifact exported, do not change the selected offers and rerun finalization under the same FormationID; safe failure/restart with fresh IDs and keys instead. Exact package lifetime remains within the admitted MLS profile and E; actual MLS engine validates at use. No custom group key establishment.

Conserve creator epoch 0, one initial Add Commit of all other members by value with populated UpdatePath, exact common Welcome and embedded ratchet_tree, verified epoch 1, exact leaves, BasicCredential/raw MemberID and signing-key binding. Each endpoint verifies actual MLS state, not only signed JSON or hash equality. No application or ordinary log generation is consumed by readiness in the preferred exporter variant.

### 4.2 Commitment graph and provider projection

Define H(label, object) = BASE64URL(SHA-256(ASCII(label) || NUL || JCS_UTF8(object))). Binary artifact digests use SHA-256 over exact raw bytes, not a textual reencoding. All labels are exact private review domains. No registration claim.

| Value | Label | Exact preimage object |
|---|---|---|
| I | CIR/async/1/intended-manifest | M (manifest) |
| Invitation commitment | CIR/async/1/invitation | signed invite wrapper |
| Acceptance commitment | CIR/async/1/acceptance | signed accept wrapper |
| B | CIR/async/1/bound-roster | boundRoster object |
| F0 | CIR/async/1/finalization-start | start body, not wrapper; verify its signature separately |
| Offer commitment | CIR/async/1/offer | signed offer wrapper |
| R0 | CDA/1/routing-roster | descriptor D |
| C | CIR/async/1/formation-context | transcript T |
| R | CDA/1/roster-commitment | {descriptor:D,formationContextCommitment:C} |

D is the eight-field existing routing descriptor; project each accepted member's initial authorizationKey, strictly sort by ASCII MemberID, include creator exactly once, issuedAt=F and expiresAt=E. No human-only fields are projected. T contains the four preceding commitments, selectedOffers (exactly one signed-offer commitment per noncreator, no creator or null placeholder, strictly sorted by ASCII MemberID), actual mlsGroupID, mlsEpoch="1", groupContextDigest, welcomeDigest and epochAuthenticator. Compute from verified actual group state, not from an asserted digest. R is computed before readiness, never over readiness records. A complete readiness set contains one verified distinct member statement for every slot and the same R; order is immaterial for the set and does not feed back into R. The fixture graph's ready/offer list order is recipe order, not an additional wire collection rule.

The existing ten-field CDA provision body is D flattened plus C and R, and existing activation/abort body {formationID,rosterCommitment}. Provider independently validates and recomputes outer R; it does not receive T, its secret inputs, actual MLS artifacts, slot labels or formation transcripts. Existing HTTP proof and atomic activation/abort/expiry stay authoritative. H=freeze, F after full bindings, H<=F<H+604800; E=F+86400. Each binding's admitted time precedes relevant invite/H expiries; acceptedAt<=boundAt<=F. Offers/readiness emitted within F<=time<E. Remote signed timestamps are assertions, not proof of actual timely admission; qualified durable state and clock checks are necessary.

The complete original intended agreement and qualified roster MUST remain locally available until verification; the provider receives only D, C and R. Each endpoint MUST compare its own verified MLS initial state, including all expected leaves and credential keys, to that exact roster. G01 is full binding and acceptance, G02 is actual verified group establishment. G03 additionally requires the complete readiness set under §5.4. No own readiness statement before G01 and G02; no G03 until all distinct valid readiness statements for the same context are present. No activation before G03.

## 5. Protected control transport, readiness and local lifecycle

### 5.1 Exact protected envelope

Candidate format cir-oob-v1 is one canonical JSON object: {format,recipientKeyDigest,envelopeID,enc,ciphertext}. format is fixed, recipientKeyDigest=BASE64URL(SHA-256(raw 32-byte recipient public key)), envelopeID=fresh 16-byte CSPRNG identifier, enc=32-byte RFC 9180 encapsulated key, ciphertext=exact AEAD output with its 16-byte tag. All binary values use canonical unpadded base64url. No nonce field, suite negotiation, clear sender ID, Circle ID, roster or artifact kind. The recipient key digest is a routing hint and permits same-key correlation to an observer; it is not authentication or a global key directory. Select at most one matching locally known attempt/recipient key; ambiguous or unknown scope fails closed, no unbounded key search or network lookup.

Use RFC 9180 single-shot Base mode, KEM 0x0020 / KDF 0x0001 / AEAD 0x0001. Each new envelope uses fresh cryptographic randomness and one independent context at sequence 0; never reuse an ephemeral test seed or HPKE context in production. Exact info bytes:

    ASCII("CIR/async/1/hpke-info") || NUL || JCS_UTF8(hpkeInfo)

hpkeInfo is {format,formationProfile,circleID,formationID,recipientMemberID,recipientKeyDigest,envelopeID}. The receiver reconstructs private scope from local pinned state and visible routing fields, never trusts the decrypted body to select a different key. AAD is exactly empty (RFC 9180 §9.7 single-shot auxiliary-context guidance). All corresponding inner/outer fields MUST agree. No raw recipient key or HPKE/MLS secrets enter CDA.

HPKE Base provides confidentiality to the recipient, not sender authentication. Its plaintext is exact JCS_UTF8({body,signature}), where signature is raw Ed25519 under the independently authorized formation signing key over ASCII("CIR/async/1/sign/transfer") || NUL || JCS_UTF8(body). The closed body has exactly type=transfer, formationProfile, circleID, formationID, signerMemberID, recipientMemberID, recipientKeyDigest, envelopeID, intendedManifestCommitment, issuedAt, expiresAt, kind, payload. All keys use F02A exact encodings. Validate with the selected transfer schema root, strict JCS, exact role/phase and the authorized local key; never verify against an untrusted key merely supplied by the payload. Original F02A signed records keep their own independently verified signatures and exact preimages.

Before decrypt: enforce byte/structure ceilings, canonical base64url and exact decoded lengths, resolve one pinned recipient key. After authenticated decryption: enforce strict canonical inner bytes, closed schema, exact context/time, pinned signature, original inner evidence, phase and lifecycle before admission or mutation. Unknown format, scope, kind, recipient, invalid signature, malformed ciphertext or terminal state MUST NOT trigger plaintext fallback or a network request. A successfully opened outsider ciphertext is still rejected if its transfer signer is not authorized. No user-visible plaintext error/log leakage. Use reviewed constant-time cryptographic operations and qualified secret storage; no custom HPKE.

| Proposed local bound | Value |
|---|---:|
| QR text | 2048 bytes |
| Signed transfer plaintext | 262144 bytes |
| Decoded HPKE ciphertext | 16..262160 bytes |
| Outer canonical JSON | 360448 bytes |
| Exact HPKE info | 1024 bytes maximum |
| One TLS KeyPackage | 8192 bytes maximum |
| One common TLS Welcome | 65536 bytes maximum |
| Accepted distinct envelope IDs per local recipient/attempt | 1024 |

The record-depth and per-container limits of F02A remain. The envelope has its own outer byte ceiling. Decode/re-encode checks and byte limits are additional to JSON Schema string-length checks. The limits are candidate engineering choices; measure actual engine sizes, parser preallocation/work, ciphertext expansion, mobile carrier/QR viability and bounded retry under the full eight-member profile. Do not truncate to fit; fail safely if not supported. No change to CDA maxControlBodyBytes, payload limits or retention.

### 5.2 Transfer authority

The schema has ten closed discriminated transfer variants. The first five are pairing-specific and use the exact pair session and direct QR-pinned counterpart only. No relay or rewrapping of those five messages. After pairing, only authenticated complete bound-roster evidence permits a participant to resolve another member's temporary keys; a relayer never establishes a new identity association.

| Kind | Exact payload | Authorization and phase |
|---|---|---|
| pair-challenge / pair-response / pair-confirm | §3.5 | Direct ordered session only |
| acceptance / attestation | F02A wrapper | Direct session; historical signed evidence may appear later in B, not as fresh binding |
| finalization-start | {boundRoster,start} | Initiator → every bound member; verify B and signed start against pinned M, complete roster, F/E |
| keypackage-offer | {offer,keyPackage} | Noncreator → initiator; verify current signed offer and exact decoded TLS KeyPackage digest/engine validity under F0 |
| initial-group | {finalizationCommitment,selectedPackages,welcome,groupContextDigest,formationContextCommitment,rosterCommitment} | Initiator → each noncreator, after exact selection lock; selectedPackages contains exactly one {offer,keyPackage} per noncreator in ASCII MemberID order; no creator placeholder |
| readiness | Exact F02A signed ready wrapper | Original bound signer, or authorized bound relay to another bound recipient, only for the same verified formation; preserve original wrapper/signature |
| abort | {finalizationCommitment,rosterCommitment}, each nullable | Own signed advisory stop to an authenticated counterpart/bound member; no relay or authoritative global abort |

An initial-group recipient verifies its pinned B/start, each selected signed offer and exact package bytes/digests, own current selection, complete group scope and actual MLS Welcome/tree/context. Derive T locally, including actual epochAuthenticator; reconstruct C/R and compare the claims. Never transport raw T or MLS secrets. Creator performs the same actual-state verification. Selected offer/package list and Welcome are not alternate editable rosters. Both keypackage-offer and initial-group carry actual binary MLS objects encoded base64url, not JCS-reencoded TLS. Actual parsing/validation, maximum sizes and package supersession remain real engine gates.

A readiness relay creates a new recipient-specific signed transfer and fresh HPKE envelope but MUST preserve the nested original ready wrapper and its signer. Verify both signatures separately. A relayer cannot count for the original signer, create readiness for another member or replace the locally computed group evidence. The candidate uses one original ready statement per transfer, allowing creator distribution or later bound peer relay without a permanent administrator. No relay for other kinds. Before all participants have obtained and validated B, direct counterpart trust alone is insufficient to authorize a third-party relay.

Abort is advisory to the recipient; it never replaces existing CDA formation-abort/Leave operations. Null F0 and R are allowed only before the corresponding local contexts exist, nonnull R requires nonnull F0. Compare nonnull commitments against known local state; a conflicting context is a safety conflict, not a trusted global terminal outcome. A signed valid abort signal blocks the unfinished local attempt as specified by the reviewed lifecycle; unknown signers cannot stop it. Notify user and reconcile possible CDA provisioning/activation under the existing authoritative transaction contract. No automatic Leave, no resurrection, no assertion of remote cancellation.

### 5.3 Time, idempotency, privacy and persistence

H/F/E retain F01B-B meanings. For direct pairing, Q1.expiresAt is at most the minimum of creator pairing start+1800 seconds, invitation expiry and human-formation cutoff. Each peer also enforces its own monotonic 1800-second session bound. Candidate OOB fresh-transfer admission has no future-issued tolerance: trusted issuedAt <= now < expiresAt, with issuedAt/expiresAt within the relevant committed window; expiry equality rejects. Direct transfer expiry equals Q1 expiry; finalization transfers expire at E. Before finalization, an advisory abort may use the currently authorized pair/human deadline; after F it uses E. No fresh admission past a local stop or relevant cutoff. A late observation of an already valid CDA active outcome is not fresh OOB admission or new activation.

Distinguish a newly admitted message from historical signed evidence inside B/start/other authenticated artifacts; a previously bound invitation expiring does not undo its accepted historical binding. Historic evidence cannot authorize a new slot, refresh a deadline or bypass actual monotonic/durable admission. Clock uncertainty or uncertain restart state fails closed. Time semantics remain subject to native clock/persistence qualification.

Persist accepted envelope identity scoped to recipient and attempt with exact canonical envelope digest, signer, phase and semantic effect. Only authenticated/authorized/admitted messages consume the finite accepted-ID budget. Exact same ID and bytes while eligible has no second effect. A valid same-ID different envelope conflicts and MUST NOT overwrite existing state. A new envelope carrying an already accepted original statement is semantically idempotent, not a second signature or new membership. Superseded generations, reordered challenge stages, late records and terminal contexts cannot reopen. Untrusted failures do not allocate unbounded durable replay state. The proposed 1024 bound is a design ceiling, not a proved capacity/availability guarantee; exhaustion fails safely. Retain only minimal necessary evidence and non-reuse facts for the qualified attempt/terminal lifetime. Do not store all sensitive transcripts indefinitely or export operational secrets to backups.

Native share/import of opaque artifacts is the preferred feasibility carrier; the actual experience, artifact opening, transfer order, recovery prompts and platform routing require UX/native evidence. No hidden file-sharing service, automatic plaintext downgrade, CDA mailbox or preactivation Append/Fetch/Push. Visible key hint/size/timing and transport metadata may correlate, and compromise of a temporary recipient key may expose previously encrypted artifacts. HPKE does not supply MLS forward secrecy for stored formation artifacts or replay protection by itself. Erasure and backup boundaries require qualified native storage; delete temporary private material once no longer required, without compromising authorized reconciliation.

### 5.4 Readiness and security limits

Keep the F02A exporterContext and ready body: MLS-Exporter (RFC 9420 §8.5), Label="CIR/async/1/readiness", Context=JCS_UTF8(exporterContext), Length=32. Derive only from verified actual epoch-1 state and compare the purpose-specific witness in each individually signed ready record. Preserve independent formation signing key, complete member set, I/R/groupContext/slot checks, durable single-context lock before externalization and no application messages before matching active CDA state. Do not derive from a supplied digest or export raw exporter_secret/epochAuthenticator.

Comparison: genuine MLS-authenticated control messages carried OOB would also require individual authenticated signatures and correct group context, ordering, replay/crash semantics and engine support; they may consume MLS sending generations before CDA activation. The exporter + separately signed record is preferred for keeping regular message ratchets untouched. This is a review recommendation, not an admitted construction. Shared group exporter values do not prove exclusive individual possession; another member can derive another signer's expected witness and collude. Neither option establishes human identity, nontransferability or global fork detection. Honest common signer + durable nonrollback single-context lock provides the stated conditional conflicting-finalization protection; malicious substituted identities, collusion, stale backups and provider equivocation remain limitations. Independent review, actual RFC 9420 engine/vector and native interoperability evidence, label registry review (§17.8) and adversarial persistent traces are mandatory.

### 5.5 Local state, abort and persistent terminal facts

Separate local client phase from provider authoritative lifecycle. Persist monotone local intent and observed terminal facts; no local cancellation is asserted to be a global terminal transition. Store device-bound live MLS/one-use material separately from ordinary local domain history and recoverable metadata.

| Event | Required local effect | Provider effect / allowed response |
|---|---|---|
| First invitation export | Persist H/I/roster freeze; Forming | None |
| Successful individual binding | Persist acceptance/binding and invitation consumption | None |
| All slots bound and FStart committed | Activating; lock one FStart and E | None |
| Group validated; readiness externalized | Persist final context, own exact statement, irreversible consumption before I/O | None |
| Complete verified readiness | Persist G01–G03 evidence; creator may provision, members may confirm when provisioned | Existing signed pending operations only |
| Last valid distinct confirmation before E | Await matching active evidence locally | Atomic activation of all keys and Circle |
| Matching active response observed | Enable regular operations only with local complete evidence and no abandonment/closure/conflict | Existing active authorization |
| Local abandonment before provider contact or readiness export | Sticky stop and non-reuse record; safe discard | No global abort claim; notify peers if possible |
| Abandonment after escaped readiness or possible provision | Sticky no-send/no-local-activation; retain protected credentials where needed to reconcile | Existing formation-abort, scoped retry; pending abort vs activation serialize |
| Deadline reached, pending | No new admission or fresh readiness/confirmation | Pending expires terminally; scoped receipt rules |
| Activation won before abort | Never silently reactivate abandoned local state; reconcile outcome; explicit user Leave if requested | Existing active or closure contract; abort is not Leave |
| Verified closed/aborted/expired | Sticky terminal, delayed messages cannot revive it | Existing terminal receipts/retained history as applicable |

An unknown or lost response is not proof of abort, provisioning failure or nonacceptance. A peer can abandon before knowing the creator provisioned; escaped evidence cannot be recalled. If own activation confirmation was externally visible, it may win the serialized provider race even after local stop. Preserve original protected credential until qualified terminal reconciliation/receipt window where needed; after active wins, ordinary Leave/Closure applies, with existing authorization and user intent. Do not automatically perform Leave, add a new Member or form a successor. If safe reconciliation is impossible, communicate local abandonment and unknown remote outcome.

A locally late active observation after E is admissible only as observation of already committed activation under the existing exact scope and authenticated active/retry contract, with durable local readiness and no local stop or known terminal conflict. It MUST NOT cause a pending formation to become newly active after E. Preserve exact active retry and historical receipt rules of CDA-FP-001 §6, including expiry/abort transaction ordering and bounded receipt grace. A prior active snapshot cannot reopen a closed Circle.

Crash/restart witnesses must cover cuts immediately before/after freeze export, binding commit, FStart export, package selection/burn, initial group staging, readiness lock/export, provision request, activation confirmation, abort request, receipt integration and terminal persistence. A storage mechanism must prove one-context durability and no unsafe restore; historical backups cannot self-authorize. If state is missing, corrupted or uncertain, block and restart if appropriate. Retain minimal non-reuse/terminal metadata under the approved retention policy; do not invent indefinite storage of all private formation transcripts. Device recovery of an active Circle remains CR-02; no lost-key reattachment is enabled.

An advisory abort applies only to unfinished local formation; it MUST NOT change Active or Closed, and MUST NOT be construed as provider closure. Preserve actual terminal outcomes and do not reactivate abandoned local state. Before sending or exposing ordinary application payload, the local client MUST validate G01, G02, G03, exact matching authenticated active CDA state, and absence of known abandonment/closure/conflict. Confirmations count distinct technical Members, not human reading or consent. Once active, initiator coordination authority terminates. Stable human membership remains fixed; CR-02 device recovery is not admitted in this edition, and current lost-key/new-Circle restrictions remain in effect.

## 6. Provider contract

All requests below use CDA-AP-001 including RFC 9421 signatures, fresh nonces and RFC 9530 digests. Formation JSON requests are JCS canonical (Content-Type application/json). Check origin, exact path CircleID, formationProfile, schema, canonical encodings, creation/expiry and advertised capacity before allocating storage. CDA-RL-001 requires 2–8 Members, pre-authentication bounds and a namespace reservation for the full Circle envelope and permanent non-reuse slot before first durable provisioning; no reservation for an invalid proof, and no new reservation for an authorized retry. The descriptor issuedAt is F and expiresAt is E=F+86400, committed before readiness; the provider MUST NOT derive E from first receipt or reserve during the local H window. Require all deadline/grace arithmetic representable before admission. Only cda-formation-async-v1 is admitted in this candidate edition. The server independently recomputes R from D and C, and never accepts an arbitrary commitment paired with a different routing roster. It cannot recompute C.

### 6.1 Provision

PUT /v1/circles/{circleID} body: D's fields flattened, plus formationContextCommitment:C and rosterCommitment:R. No extra fields. Header MemberID MUST equal creatorMemberID. For a previously nonexistent Circle, verify the signature against the creator's included public key and keyID, and atomically consume its nonce and reserve the CircleID, persist immutable descriptor, C, R, initial pending keys and empty confirmation set. No other Member may provision. No unauthenticated allocation.

Return 201 pending on first success. For an existing Circle, only the registered creator's initial key while pending (or that same key still active after activation) can retry; validate against the stored key, never a replacement key from the body. Byte-identical JCS body with fresh HTTP signature returns 200 current status, without clearing confirmations or resetting time. A different body returns 409 cda.circle_conflict to an authorized caller; unknown/unauthorized callers get the normal nondisclosing authentication failure. Circle IDs cannot be recycled. Never recreate expired or aborted Circles. The deadline is fixed by the signed descriptor, not by first network receipt.

### 6.2 Activation

POST /v1/circles/{circleID}/activation body exactly {formationID,rosterCommitment}. Each Member, including the creator, independently signs with its initial pending key after local readiness. The Provider MUST check both values against the immutable provisioning record; a mismatch is 409 cda.roster_commitment_conflict and never counts. The signed target binds the origin and CircleID; the body digest binds the agreed formation. One valid confirmation per unique MemberID is durably recorded with initial keyID and commitment. Duplicate matching confirmations with fresh nonces are idempotent and do not increase the count. The last unique confirmation and activation of all initial keys and the Circle MUST be one serializable transaction, with current deadline and state checked in that transaction. Return 202 pending until all Members have confirmed, then 200 active. A lost final response is recovered by the same confirmation, newly signed by the initial key if still active; return 200 without reactivation. A subsequently retired/revoked key is not authorized by this retry rule. After ordinary closure, even a still-active initial reader key cannot retry provisioning or activation; return 410 cda.circle_closed to that authorized reader.

A pending Circle cannot append, fetch ordinary messages, rotate keys, register Push, or use ordinary leave. V1 has no server Welcome operation in any lifecycle state (CDA-D03). Pending initial keys are authorized only for creator provisioning retry, own activation and formation abort. No ordinary application message or post-formation MLS Commit is appended to the Circle Log before the client verifies matching active status and its local readiness. The initial out-of-band formation Commit, KeyPackages and Welcome bytes MUST NOT be sent via the Circle Log, Push or any CDA route. This is a client obligation; the Provider MUST NOT inspect opaque MLS messages to enforce their cryptographic type. Reject a status inconsistent with the pinned CircleID, formationID, R, roster size or activation outcome; do not accept a mismatched status as a new trust binding.

### 6.3 Abort, expiry and restart

POST /v1/circles/{circleID}/formation-abort body exactly {formationID,rosterCommitment}. Any initial Member may explicitly abort while pending, by signing with its own initial key. No permanent creator privilege. Serialize abort, activation and expiry: at now >= expiresAt a pending Circle expires; at earlier times the first committed terminal transition wins. A successful abort atomically closes the pending Circle, marks formationOutcome aborted, revokes all initial keys, and prevents future activation and appends. Expiry does the same with formationOutcome expired. Abort after activation returns 409 cda.formation_already_active for an authorized caller; use ordinary leave for active Circles. A closed Circle never becomes pending or active again.

To handle lost replies without reauthorizing revoked keys, the Provider MUST, within the defined terminal receipt window, verify a fresh signature against the retained historical initial public key solely to return a terminal formation response for the matching original formation. This exception is not operational authorization. The original aborting Member's matching abort retry returns 200 closed/aborted; other matching formation requests after abort/expiry return 410 cda.formation_aborted or cda.formation_expired. This is receipt/error access only; never authorize another operation or change the terminal outcome. Retain the minimal terminal record and verification keys for these retries through expiresAt + 300 seconds; after that, a still-verifiable proof receives generic 404; after verification metadata retirement, generic unknown-proof 401 applies under CDA-AP-001 sections 15–16, without identity disclosure. Retain a minimal CircleID non-reuse tombstone while the provider namespace remains operational. CDA-RT-001 and CDA-RL-001 define logical retirement and reserved namespace non-reuse capacity; OI-12 still gates restore. If unable to honor these rules, reject new provisioning, not silently recycle IDs.

Local abandonment and authoritative terminal reconciliation follow §5.5. If readiness or provisioning may have escaped, keep the exact protected initial credential and formation scope for eligible reconciliation; do not infer remote cancellation. After activation won, ordinary Leave/Closure applies only on explicit user intent. If no external readiness or provisioning could have occurred, safely discard unfinished operational state and persist local non-reuse facts. A restart is a fresh CircleID, FormationID, MemberIDs, keys and MLS group; never reuse old acceptance or migrate history automatically. Formation expiry and later HTTP key-rotation expiry are unrelated.

### 6.4 Status and capability

CircleStatus contains circleID, formationID, rosterCommitment, rosterSize, confirmationsReceived, expiresAt, state and formationOutcome (pending, activated, aborted, expired). State pending implies outcome pending; state active implies activated and count == size; state closed may have activated (ordinary leave), aborted or expired. Count is of distinct MemberIDs. Terminal status cannot be used to infer human identity, reading or professional consent. Capabilities of a qualified implementation of this candidate MUST contain exactly formationProfiles=["cda-formation-async-v1"]; no old-profile fallback or unqualified advertisement.

## 7. Security and qualification

Preserve CDA-AP-001 and CDA-KL-001 proof/nonce/key rules, CDA-CL-001 ordinary closure, CDA-RL-001 exact limits and CDA-BR-001 provider continuity. Pin complete local trust, exact scope and actual MLS state; reject mismatches, replay and unsupported policy. Protect temporary keys, one-use state, commitment lock, transcript and non-reuse facts. No historical live-state restore, secret logs, provider parsing, global identity authority or hidden bootstrap path. A malicious initiator can misidentify another human, an authorized member may collude or disclose content, and a malicious provider may equivocate or withhold. No unconditional consensus, nontransferable possession, delivery or erasure claim. See [Threat Model](../../security/THREAT-MODEL.md).

The selected HPKE/QR/MLS-Exporter design and all wire bounds are review candidates. The executable F02A/B design witnesses are archived at the preceding commit and included as recipes, not actual device/engine/provider evidence. Real pairing UX, authenticated session, independent HPKE implementation, actual KeyPackage/Welcome/epoch/exporter, full transfer matrix, state and rollback/expiry races, exact native Swift/Kotlin JCS, provider limits/transactions, independent review and catalogue execution remain open. No automatic SDK bootstrap, specification freeze or deployment. [Requirement and witness crosswalk](../../protocol/conformance/formation-crosswalk.md).

## 8. References

RFC 9420 (including §§8.5, 8.7, 17.8), RFC 9750, RFC 9180 (including §9.7), RFC 8032, RFC 8785, RFC 6454, RFC 4648, RFC 9421 and RFC 9530; CDA-AP-001, CDA-KL-001, CDA-MLS-001, CDA-RL-001 and CDA-D03.
