# CDA-CL-001 — Circle Leave and Terminal Closure

**Status:** Normative candidate for CDA V1; OI-04 review pending.  
**Version:** 1.0-draft.4  
**Date:** 2026-11-30

The owner-approved fixed-roster principle is that one Member's self-Leave ends active communication for everyone. This profile specifies the transport and authorization consequences. It does not change MLS cryptography or application-domain permissions. BCP 14 terms apply.

## 1. State and invariants

A Circle progresses from pending to active or terminal formation abort/expiry, and from active to terminal closed/activated through the first Leave. No closed Circle can reopen, add a Member, change the original roster/formation commitment, or reuse its ID. Ordinary closure preserves formationOutcome=activated and distinct formation confirmations. The immutable closure facts are closedAt (server UTC Unix seconds) and finalHead (current exact decimal-string head at first closure, including 0). All subsequent retention and self-departure operations preserve them. The current head equals finalHead forever. No new sequence or MLS Remove Commit is created by Leave. CDA-MLS-001 forbids further local MLS sends after verified closure and permits remaining readers only ordered processing of already accepted retained entries through finalHead. Erase live group secrets after completed drain or explicit local abandonment; local application history remains individually owned. A departure receipt is not cryptographic eviction. A changed roster or renewed communication requires a new CircleID, fresh keys and new MLS group via CDA-FP-001. No automatic history migration. Ordinary closure is distinct from pending formation abort/expiry.

## 2. Wire contract

POST /v1/circles/{circleID}/leave is bodyless, uses CDA-AP-001 and has no target Member parameter or body; the signed CDA-Member-ID is the departing Member. Reject any query or request content (including Content-Type/Content-Digest) with 400 cda.invalid_request; normal authentication and non-disclosure rules apply. Content-Encoding remains forbidden. The first and subsequent accepted self-Leaves return HTTP 200 application/json only after durable commit, with exactly:

- circleID and memberID: canonical 128-bit IDs of this Circle and departing Member;
- state: closed;
- closedAt: immutable first closure timestamp;
- finalHead: immutable first closure head as a canonical nonnegative decimal string;
- departedAt: server UTC Unix seconds of this Member's accepted departure, >= closedAt;
- receiptExpiresAt: departedAt + 86400, a strict, non-sliding receipt deadline.

Times are safe nonnegative JSON integers; provider time MUST be reliable, not client-supplied. If clock rollback/uncertainty would violate timestamps or extend a deadline, fail closed. No human receipt, deletion assertion, other Member identity, roster, payload or live retention floor is in the receipt. The first Member's departedAt equals closedAt; later departures may share the same second. The receipt is bound to the exact keyID that authorized departure. It is not a new token or signature scheme.

## 3. Authorization and races

A valid proof is not authorization. At each durable mutation or read snapshot, recheck Circle state, Member state, current key identity/state, operation, and applicable time; serialize with Leave, rotation, append, retention and Push dispatch admission. Verify signature and consume nonce according to CDA-AP-001, retaining consumed nonce through expiry even if the operation subsequently fails. No prior check grants permission to bypass this recheck.

- Pending formation: only the CDA-FP-001 formation operations are permitted; ordinary Leave is denied. Aborted/expired formation: only its existing terminal formation proof exception applies.
- Active: only an activated Member's current active key can initiate its own Leave. A pending replacement cannot Leave. Existing formation retry and rotation rules apply only where independently authorized.
- Closed/activated, non-departed Member: only Head, Fetch and own Leave using that Member's still-current active key are authorized. All other otherwise valid operations, including Append retries, provisioning/activation retries, abort, Push changes, and both phases or retries of rotation, return 410 cda.circle_closed to that active reader. No new mutation of communication state. An unsupported optional Push endpoint may return its feature-unavailable result only for an active Circle; closure denial takes precedence for an authenticated current reader.
- Closed/activated, departed Member: no operational access. Only the exact historical key that authorized its own committed Leave can prove eligibility for that Member's immutable receipt (Section 5). Other known but ineligible departure proofs receive nondisclosing 404 cda.resource_not_found after verification; unknown keys/circles and invalid/missing proofs follow CDA-AP-001 non-disclosure rules. A pending, retired, expired or revoked key never acquires reader rights. No cross-Circle lookup.
- A known still-non-departed inactive key cannot authorize a closed operation; return 403 cda.authorization_key_inactive after valid proof, with no closure metadata. Ordinary errors follow CDA-AP-001.

The first successful Leave is the serialization point for terminal closure. A competing append that committed earlier is included; an append that loses the race is denied, even with an existing MessageID. A previously returned receipt remains valid historical evidence. A lost Append reply may be reconciled by an authorized reader using retained log entries; no post-close Append success is available. If retention removed the witness, the outcome may remain unknown. If rotation confirms first, only its new active key can Leave; if Leave closes first, the pending replacement is cancelled and revoked. A read selected and authorized atomically before departure can finish transmitting later; no new snapshot may be selected for that departed Member. A prior active snapshot can arrive after closure. Closure is sticky in clients, never reversed by stale responses. No instantaneous remote erasure or recall of network responses is promised.

## 4. Atomic mutation

For the first accepted Leave in active state, in a single serializable durable transaction:

1. Recheck proof eligibility/current key, active state and server time. Freeze closedAt and finalHead from that transaction's current head; set Circle closed with formationOutcome unchanged.
2. Mark the requesting Member departed; revoke ALL its authorization keys (active, pending, retired, expired, already revoked). Cancel every pending rotation in the Circle, revoke its pending replacement key; preserve historical confirmed/expired rotation records as history, never authorization.
3. Remove all Circle Push subscriptions and invalidate dispatch work not yet admitted. CDA-PT-001 requires exact current-generation dispatch admission, compare-and-delete for late invalidation and compare-and-swap for token rewrapping. No new dispatch admission after closure. Native dispatch admitted before closure may still arrive, including after departure. No special closure Push or guaranteed peer notification.
4. Persist the exact Member receipt and authorizing keyID/deadline. Commit before returning success.

For subsequent authorized Leave by a remaining current Member, atomically mark that Member departed, revoke all its keys, store its own receipt, preserve the original closedAt/finalHead and all other Members' states. Last departure leaves no operational keys. No further communication or ordinary read is possible; storage/deletion is governed by CDA-RT-001 and OI-12, not an implicit immediate purge. An operation that rolls back MUST NOT report success. Nonce consumption remains durable if accepted before a failed mutation. No event of closure is added to the opaque log.

## 5. Lost response and receipt retry

Before sending Leave, persist a local leave intent, suspend new sends/rotation/Push for this Circle and keep the exact signing credential securely until outcome reconciliation. A lost reply is not proof of departure. Retry only with a fresh valid RFC 9421 signature and nonce, same origin/Circle, same signed MemberID, exact authorizing keyID, bodyless POST Leave, while now < receiptExpiresAt. Return exactly the original receipt with no live state or fresh timestamp and no privilege restoration. Do not mutate departure, closure or receipt facts; the normal atomic nonce and applicable control-lane proof admission under CDA-AP-001 §§15–16 and CDA-RL-001 §3 remains mandatory, with required continuity/maintenance bookkeeping under CDA-BR-001. Repeated nonce is denied; mismatched key, method, Member or Circle never receives the receipt. At or after expiry, deny with generic 404 to a valid former departure proof, with no membership or closure detail. Retain the receipt and required public verification/replay metadata through the window; after it, may prune receipt-specific metadata subject to OI-05/OI-12 and nonce retention. The permanent Circle non-reuse tombstone and terminal state cannot be erased in a way that permits reopening. No indefinite retry or recovery with another key. If rotation won before the first Leave, an old-key attempt cannot leave; the client may reconcile using its actual current key, never treating a rejected old-key attempt as committed. If outcome cannot be established, report unconfirmed local abandonment rather than confirmed remote departure. Erase the departing local CDA private credential after verified receipt or explicit abandonment, subject to local policy; this is not a claim that peer copies were erased.

## 6. Retained reading and discovery

Until the closed metadata retirement deadline in CDA-RT-001, remaining non-departed Members retain their existing current active key solely for GET head, GET messages and own Leave. At closedAt + 7776000 seconds, ordinary access ends, including new Leave; generic 404, with only previously earned exact-key LeaveReceipt recovery still possible during its original window. This does not constitute a Member's voluntary Leave. No rotation or new credentials after closure; losing that reader key means losing Provider access, with no administrator recovery. Per-message retention continues for the original fixed 90 days, not reset, shortened or extended by closure. Once the ordinary closed-resource deadline and outstanding proof windows end, only the non-reuse tombstone remains, under CDA-RT-001. Head returns state closed, head=finalHead, closedAt and current floor. Fetch returns stateAtRead=closed, headAtRead=finalHead and closedAt in the same consistent authorized snapshot. Active responses omit closedAt and Fetch has stateAtRead=active. Normal cursor gaps and ahead errors remain; an authorized reader can query Head to discover closure even when Fetch reports a gap. Do not silently skip missing MLS history. No log read is authorized for pending or aborted/expired formations. Pull is authoritative for observing closure. No implication of peer notification, human reading/acceptance or MLS membership removal follows from state or receipt.

## 7. Qualification

CDA-D04 records review choices. CDA-L001–L012 plus prior Core/formation/auth/Push tests apply. Design-model and SQLite transaction witnesses alone do not qualify actual HTTP signature parsing/nonce persistence, authenticated Durable Object dispatch, backup rollback, MLS, client durable state or production security. Provider remains fail-closed until qualified.

AC-02 composition: CDA-AP-001 sections 15–16 define proof eligibility, nonce/lane admission and operation-time rechecks. Known verified proofs at cutoff may receive 404; after key metadata retirement, unknown or unverifiable proofs uniformly receive generic 401 without closure or tombstone facts. No denial restores authority.
