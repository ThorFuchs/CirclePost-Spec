# CP-KL-001 — Authorization Key Lifecycle

**Status:** Normative CirclePost V1 profile  
**Version:** 1.1-draft.2  
**Applies to:** Circle-scoped Ed25519 HTTP authorization keys

## 1. Key states

A Member authorization key has exactly one of these states:

- pending: provisioned but not yet activated, or registered as a replacement awaiting proof of possession;
- active: the single key currently authorized for ordinary operations by this Member in this Circle;
- retired: replaced by a successfully confirmed new key;
- revoked: disabled by Circle leave or an explicit security/lifecycle operation;
- expired: a pending replacement key whose rotation expired without confirmation.

An activated, non-departed Member MUST have exactly one active key while the Circle is active or closed with readable retained history; a departed Member has none. A Member MUST NOT have more than one pending replacement rotation at a time. KeyIDs are never reused. After the 64-record lifetime budget is exhausted, a new key registration returns 409 circlepost.key_budget_exhausted; the existing current key and other permitted operations are not revoked by budget exhaustion. If a replacement is necessary, form a new Circle.

## 2. Initial registration

The initial Circle provisioning request includes one Ed25519 public authorization key and keyID for every roster Member. The creator signs the provisioning request using the private key corresponding to the creator's included public key.

The Delivery Service stores all initial keys in pending state. Each Member confirms the same roster commitment by signing the activation request with that Member's pending key. Pending initial keys are permitted only for the creator provisioning/retry, own activation and formation abort as specified in CP-FP-001. Aborted/expired formation keys are revoked; limited terminal-receipt verification does not restore authorization.

When all required confirmations have been accepted, the Delivery Service MUST atomically:
1. transition the Circle from pending to active;
2. transition every initial Member authorization key from pending to active.

The QR ceremony and roster commitment are specified by the CP-FP-001 candidate (OI-02 review pending).

## 3. Two-phase rotation

A normal key rotation replaces the active private key with a newly generated Ed25519 key pair. Both phases and their idempotent successes require an active Circle; see CP-CL-001 for closure precedence. The old key remains active until the new key proves possession. No period exists in which the Member has no active key.

### 3.1 Phase 1 — register replacement public key

The active old key signs this request:

PUT /v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}

The path newKeyID is a newly generated 128-bit random keyID encoded as canonical unpadded base64url (22 characters). The JSON request body contains:
- algorithm: exactly ed25519;
- publicKey: raw 32-octet Ed25519 public key, encoded as canonical unpadded base64url.

The Delivery Service MUST verify that:
- the request signature resolves to the current active key for the path Member;
- the CirclePost-Member-ID header matches the memberID path parameter;
- the new keyID has never been used in this membership;
- the new public key is correctly encoded and exactly 32 octets, is a qualified strictly validated Ed25519 public key, and is distinct from every authorization public key already recorded in this Circle (all Members and all key states), except the exact pending retry below;
- no other pending rotation exists for this Member;
- a genuinely new key registration does not exceed the lifetime 64-key-record budget (including initial key, retired, expired, revoked and pending keys) defined by CP-RL-001. An exact retained pending-registration retry does not allocate another key.

On success, the Delivery Service creates the new key in pending state and a pending rotation record. The Delivery Service's acceptance time is the rotation creation time. The pending rotation expires exactly 3,600 seconds (one hour) after that time.

The old key remains active and continues to authorize ordinary operations. The pending new key MUST NOT authorize any operation other than its matching confirmation endpoint.

The registration operation MUST be idempotent and use the following decision order:
- after scoped proof verification, current authorization, active-state/deadline recheck and proof admission, recheck current eligibility at the operation cut; validate the bounded strict control JSON representation (Appendix G of CP-0001), returning generic 400 for malformed JSON or invalid required closed-object shape/types or algorithm. For a correctly shaped request, invalid public-key string encoding or invalid Ed25519 public point MUST return 422 circlepost.semantic_error before inspecting reused-keyID, reused-public-material, pending-rotation or lifetime-budget diagnostics. Do not reveal stored-state details on this denial;
- only for valid canonical public-key material, classify an exact still-pending same Member/newKeyID/public key retry first: return original pending result/expiry, no new key slot;
- otherwise an already used keyID in this membership OR already recorded public key in this Circle (regardless of state or Member) returns 409 circlepost.authorization_key_rotation_conflict, with no identity or historical-key disclosure;
- then a different fresh ID/key while another rotation is pending returns 409 circlepost.authorization_key_rotation_pending;
- then enforce lifetime budget; if permitted, check that the new expiry deadline is representable and atomically insert the new immutable record and rotation. Known uncertain state, time or physical capacity still follows the generic 503 rule under CP-BR-001 and CP-AP-001. Concurrent duplicate public-key claims across Members: at most one registration commits. An expired/confirmed/cancelled registration is not a pending retry. No reset of deadline or budget.

### 3.2 Phase 2 — prove possession of replacement key

The new key signs this bodyless request:

POST /v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}/confirm

The signature's keyid MUST equal the path newKeyID. The Delivery Service resolves it to the pending public key created in Phase 1. A pending key is authorized only for this exact confirmation operation and only before its expiry.

On successful Ed25519 verification and nonce consumption, the Delivery Service MUST perform one atomic state transition:
1. set the previous active key to retired;
2. set the new key to active;
3. set the rotation to confirmed and record confirmation time.

After this transaction, the old key MUST fail authorization for every CirclePost operation. Exactly one active key remains.

The confirmation operation MUST be idempotent at the resource level. A retry signed by the now-active new key, with a fresh nonce, MUST return the already confirmed rotation result. A replayed nonce is still rejected.

### 3.3 Expiry

If confirmation has not been accepted by the expiry time:
- the pending rotation becomes expired;
- The new key becomes expired and MUST NOT authorize an operational request or a successful rotation confirmation. Only the exact retained historical error proof specified below is eligible, under CP-AP-001 §§15–16; no activation or other operational authority follows.
- the old key remains active;
- the Member MAY begin another rotation using the current active key with a fresh never-before-used keyID and fresh independent qualified key pair, subject to the lifetime budget and §3.1.

While active, only an exact matching confirmation signed with the retained expired replacement key establishes the historical 410 circlepost.authorization_key_rotation_expired error under CP-AP-001 sections 15–16, including fresh signature/nonce and proof-lane admission. It cannot authorize confirmation. After closure use the closure matrix; unknown or unverifiable proof remains generic.

## 4. Key loss and compromise

If the old private key is lost before rotation completes, the Delivery Service MUST NOT replace it through an account, email, administrator override or server-side recovery secret. Loss of the old private key MUST NOT authorize starting a new rotation, account or administrator recovery, server-side recovery secrets or same-MemberID device replacement. If Phase 1 was already validly authorized and durably committed, a still-eligible exact matching pending replacement-key proof MAY complete only that existing Phase 2 under CP-AP-001 and this profile, before its original strict expiry and only while active; no new registration, deadline extension, credential transfer, device replacement or privilege restoration is authorized by this rule. If the old private key is unavailable and no securely retained eligible replacement credential for an already authorized rotation exists, establish a new Circle through direct trust and a fresh MLS group. Suspected compromise and CR-02 remain separately gated.

The Delivery Service MUST NOT copy the old Circle roster or message log into the new Circle automatically. Any application-level transfer of user-owned information is outside this key lifecycle contract.

This rotation design assumes the current active private key has not been compromised. An attacker controlling that key can authorize a replacement key. CirclePost V1 does not claim to recover securely from compromise of the active endpoint key; Circle peers may require a new out-of-band pairing and new Circle if compromise is suspected.

**Release boundary:** Stable human MemberID is not permission to load the old Circle's MLS and CirclePost private state on a new phone. Starting ordinary authorized rotation under this section needs the current signing key; confirmation of an already authorized rotation is governed by sections 3.2 and 4; reinstalls, cloud-synced app data, losing the original device or adding a second device cannot substitute for that proof. CR-02 must separately qualify any future same-MemberID device replacement and old-device revocation. A fresh Circle does not automatically close, copy roster/history from or cryptographically recover an old Circle. See CP-FP-001 §7.1; CFW13 remains NOT_RUN/BLOCKED_BY_CR02. This boundary does not change any server operation, authorization rule or key budget.

## 5. Member leave

CP-CL-001 defines Leave and terminal closure. Revoke every key state (including expired and retired) of the departing Member. Cancel every pending rotation at first closure, revoke its pending replacement key, and retain only the other non-departed Members' existing active keys for Head, Fetch and their own Leave. A departed Member MUST NOT regain operational access. The only post-departure proof exception is the exact key that authorized that Member's Leave, for the immutable LeaveReceipt and its strict receipt window; this is not operational authorization. Rotation cancellation is terminal; no rotation is possible after closure.

## 6. Delivery Service persistence requirements

The Delivery Service MUST persist:
- MemberID and keyID;
- fixed algorithm identifier ed25519;
- raw 32-octet public key;
- key state and lifecycle timestamps;
- old/new key IDs and rotation state;
- rotation creation and expiry times.

The Delivery Service MUST NOT persist private key material.

The Delivery Service MUST enforce:
- exactly one active key per activated, non-departed Member; zero for departed Members;
- at most one pending rotation per Member;
- unique, never-reused keyIDs per membership;
- atomic old/new key state transition;
- atomic nonce consumption as specified by CP-AP-001.

## 7. References

- CP-AP-001 — HTTP Authentication Profile.
- RFC 9421 — HTTP Message Signatures.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).

## 8. Lifetime authorization public-key continuity (AC-03 candidate)

Every authorization public key in a Circle, including formation and replacement keys, MUST be a strictly validated canonical Ed25519 public key (canonical point encoding, valid nonidentity prime-order point), distinct from every other authorization key record in that Circle, including across Members and pending, retired, expired and revoked records. This is a Circle-local invariant, not a global lookup or identity index. Actual point validation MUST use a qualified cryptographic library; length and encoding checks, SQL uniqueness and a synthetic validation fact do not establish point validity. Clients MUST generate fresh independent key material and MUST NOT reuse known MLS signing or other Circle keys. The Delivery Service does not inspect MLS keys.

After applicable proof admission and current active-state rechecks, apply the exact representation and public-key validity-first ordering of §3.1. Invalid public-key encoding or invalid public point in a correctly shaped rotation request returns 422 circlepost.semantic_error even if the submitted keyID is reused, a rotation is pending or the budget is exhausted. For valid canonical key material, an exact still-pending same Member/newKeyID/public key registration retry returns its original result, without consuming another key slot or renewing expiry. All genuinely new registrations require a never-used keyID within that Member and a public key never recorded in the Circle. Reused keyID or public key returns 409 circlepost.authorization_key_rotation_conflict, before checking a different pending rotation and the lifetime key budget. Strict point validation remains an actual crypto-library qualification gate. Atomically claim the immutable identity and key material across competing Member registrations. Historical records remain until permitted Circle retirement; no early deletion, material change, reactivation or restore rollback. This does not secure an already compromised active signing key. Require native key custody, real point-validation negative vectors, transactional race and nonrollback recovery evidence before qualification.

