# CDA-RL-001 — Bounded, accountless resource profile

**Status:** Normative candidate for CDA V1; OI-06 review pending.  
**Version:** 1.0-draft.5  
**Date:** 2026-11-30

The design preserves local long-term ownership and the fixed CDA-RT-001 90-day transport promise. All numeric resource limits below are candidate engineering choices. They are not IETF requirements, measured cloud costs, a free-tier guarantee or additional owner-approved product decisions.

## 1. Fixed V1 profile

A conforming V1 provider MUST advertise and enforce exactly the following normal per-Circle/per-Member ceilings. Bytes mean octets, not characters; MiB/KiB are binary units. No per-user account, service plan or cross-Circle identity quota exists.

| Capability field in limits | Value | Scope |
|---|---:|---|
| maxMembers | 8 | immutable technical roster; min 2 |
| maxMessageBytes | 65536 | nonempty exact opaque Append content |
| maxControlBodyBytes | 16384 | each non-Append request with content |
| maxRequestTargetBytes | 4096 | ASCII request target path/query before decoding |
| maxRequestHeaderBytes | 16384 | sum of uncompressed request header name/value octets, every occurrence |
| maxPageSize | 100 | default and maximum returned rows |
| maxPagePayloadBytes | 524288 | sum of raw decoded payload bytes in one page |
| maxRetainedMessages | 10000 | live retained rows per Circle |
| maxRetainedPayloadBytes | 16777216 | live retained opaque bytes per Circle |
| dataRequestsPerMemberPerMinute | 60 | proof-admission data lane |
| controlRequestsPerMemberPerMinute | 12 | independent control lane |
| newAppendsPerMemberPerDay | 120 | newly committed distinct messages only |
| maxLifetimeKeysPerMember | 64 | initial plus all ever registered replacement keys |
| maxPushSubscriptionsPerMember | 1 | if optional Push supported |
| maxPushTokenBytes | 4096 | UTF-8 bytes of decoded native token |
| pendingFormationSeconds | 86400 | signed fixed formation deadline, not sliding |
| minimumRetentionSeconds | 7776000 | exact normal retention per CDA-RT-001 |

The Provider MUST NOT silently lower these advertised normal ceilings or change an accepted retention or formation deadline. Additional provider-wide admission and transient overload protection may refuse a request before accepting it; no guarantee of uptime or unlimited formation is implied. A conforming client may operate below these limits. Different static limits would require a separately reviewed profile/version decision.

For the eight-Member envelope the derived maxima are 512 lifetime authorization key records, 8 optional active Push subscriptions and 960 new daily appends before retained-row/byte caps; 3456 live nonces under §3's assumptions. These are logical design bounds, not measured capacity. Client-side 7-day/30-minute formation windows do not reserve provider state; the signed F/E pending deadline remains 86400 seconds.

## 2. Bounded ingress, Fetch and formation

Apply target/header and content size bounds before unbounded buffering, decoding, expensive signature/MLS-independent parsing or allocating durable state; enforce byte limits during streaming even without a reliable Content-Length. Transport intermediaries may reject oversized targets/headers with generic HTTP 414/431 or equivalent pre-authentication failures; do not reveal Circle existence. A content body larger than the applicable bound returns 413 cda.payload_too_large; empty Append is 400 cda.invalid_request. CDA signature/digest/framing rules remain mandatory. Valid bodies are never silently truncated, decompressed or re-encoded. The roster MUST have 2–8 unique Members in the canonical formation descriptor; invalid size is 422 cda.semantic_error after applicable proof checks. Reject invalid or oversized formation without durable Circle allocation; first verified admission also needs Section 6 reservation.

Fetch validates a positive canonical decimal limit, defaults to 100 and clamps larger values to 100 using exact arithmetic. Select the longest contiguous prefix of the authorized retained suffix after the cursor that fits the requested/clamped row count AND 524288 raw payload bytes. Each accepted message individually fits this budget, so a valid nonempty suffix always yields at least one entry. Do not skip a row to fit smaller later rows. Use actual payload byte lengths, not base64url text length. Existing snapshot head/floor/state, nextCursor and hasMore semantics remain; expired/ahead cursor errors take precedence over page selection. Response serialization has bounded base64url overhead and bounded metadata under this profile; physical response bytes and parsing/CPU must be qualified separately.

## 3. Proof admission and lifecycle lane

For a currently eligible, cryptographically verified proof, use Circle-local MemberID, not keyID or network address, for quota state. Data lane: Head, Fetch, Append, Push register/unregister. Control lane: provision/retry, activate, formation-abort, Leave and receipt retry, key rotation register/confirm including eligible retries. Public discovery has no Member quota; protect at infrastructure level. Both lanes use fixed UTC minute floor(now/60), no rolling window or stored request log. Data lane 60, control lane 12 admissions per Member per minute. Fixed windows allow boundary bursts; no additional burst guarantee. Sample trustworthy time at admission and revalidate all signature time bounds and exact lifecycle/proof eligibility inside serialized admission under CDA-AP-001 sections 15–16; do not roll buckets backwards or reset on key rotation, restart or retry. At first valid provision initialize only creator admission within the reservation transaction.

After verifying signature/time/digest and current eligibility, in a serializable durable proof-admission transaction: reject already consumed nonce with 401 cda.nonce_replayed; if the relevant lane is full, return 429 cda.rate_limited and Retry-After (positive canonical decimal delta seconds to next UTC minute, 1..60), without consuming nonce or charging either lane; otherwise atomically consume nonce and increment that lane. No durable allocation for unauthenticated claimed IDs, no quota metadata disclosure to unauthorized callers. Eligibility is rechecked at the protected operation's own transaction/snapshot after proof admission; a later failure/closure/rollback retains admitted nonce and lane charge. A quota-rejected client uses a fresh signature and nonce after waiting. The accepted nonce remains until after its signature expiry as CDA-AP-001 requires. At most six UTC-minute buckets can overlap a 300-second nonce validity interval inclusive of its boundary, so at most 8*(60+12)*6=3456 admitted still-required nonces per Circle under trustworthy time; prune expired nonces before admission, never evict still-required entries. Rate accounting includes eligible historic receipt proofs and all admitted idempotent retries. Keep bounded per-Member window counters until lifecycle retirement; no counter reset by credential replacement.

Data saturation MUST NOT charge any control lane or another Member's lane. A malicious Member may still exhaust its own control budget. The protocol is not denial-of-service-proof and cannot guarantee an immediate Leave when infrastructure is overloaded. Pre-authentication global/network protections MUST bound parsing, CPU, concurrent requests, public discovery and anonymous formation attempts without creating a global user identity, relying on claimed IDs or introducing permanent per-source records. Such controls may temporarily reject otherwise eligible traffic; document deployment policy and qualify it separately.

## 4. New Append budget, idempotency and retention

After proof admission, recheck authorization, active state and trusted time; enforce CDA-RT-001 prefix expiry before storage/ID lookup. A retained identical ID, exact bytes and original atHead returns its original receipt without new allowance or storage charge; conflicting bytes or predecessor return 409 message_id_conflict. An absent stale/invalid MessageID remains a 410/400 as specified by CDA-RT-001 before new-message quota checks. For an absent fresh ID, enforce exact atHead=current head before daily or retained budget admission in the same serialized transaction; stale predecessor is 409 head_changed, ahead is 400 invalid_request. A conflict consumes already-admitted proof only. A newly admissible ID requires all of:

- fewer than 120 newly committed messages by this Member in UTC day floor(now/86400);
- retained row count + 1 <= 10000;
- retained raw payload bytes + exact content byte length <= 16777216;
- the existing namespace reservation remains valid and durable storage can honor the retention promise.

Charge the daily counter and reserve/update row/byte usage in the same serializable transaction as the new message and sequence. A rolled-back new append consumes no daily allowance, sequence or storage; separately admitted proof still counts. Purge decrements retained counters exactly with prefix/floor commit. Reconcile counters with authoritative rows during qualified recovery; inconsistent, negative, overflowed or regressed state fails closed (503), never silent reset or quota bypass. Count rows even for tiny messages. No early deletion, payload truncation, per-reader eviction or sliding expiry.

For exhausted daily allowance return 429 cda.rate_limited with Retry-After to next UTC day. For insufficient retained row/byte capacity return 429 cda.circle_capacity with Retry-After derived from earliest expiry of a sufficient retained prefix. If both are exhausted use cda.circle_capacity with the maximum of the two delays. The delay is a snapshot-based earliest opportunity (1..7776000 seconds), not a reservation or guarantee that capacity will still be available. Do not expose per-Member counts, retained bytes, identities or occupancy in errors. Clients respect Retry-After, back off with jitter, reuse the exact original ID/body only while permitted; do not automatically replace an expired or uncertain ID. A namespace/physical capacity failure is 503, not permission to shorten retention.

## 5. Bounded lifecycle metadata

The initial key counts against the lifetime 64 key records per Member, including all pending/confirmed/retired/expired/revoked IDs; rotation history and unique IDs cannot be discarded to make room. Only one pending rotation per Member; identical pending-registration retry consumes proof admission but not another key slot. A genuinely new registration beyond the cap returns 409 cda.key_budget_exhausted, does not revoke the current key and does not prevent Head/Fetch/Leave. If replacement becomes necessary, form a new Circle. No post-closure rotation.

For Push providers, at most one current subscription per Member per Circle. Identical ID update is permitted within its owner scope; new different ID while one exists returns 409 cda.push_subscription_limit; explicitly unregister old ID before creating a new one. Delete is idempotent for own/absent subscription, never deletes another Member's. Token must be nonempty and <=4096 UTF-8 octets; oversized token is 413, malformed/empty 400. CDA-PT-001 specifies token encoding, protected record size, storage and generation-safe dispatch; CDA-PM-001 defines native mode mapping. Each live Member subscription has one fixed 4159-byte envelope plus bounded routing metadata; no durable token history or plaintext queue. No subscription for unsupported Push or after closure. Retire counters and routing metadata under CDA-RT-001 only after all applicable proof and nonce windows; never delete the permanent non-reuse slot. No implicit idle closure.

## 6. Namespace capacity: reserve before first provisioning

Each provider advertises static configured namespaceCapacity.maxLiveCircles and maxLifetimeCircleIDs, positive safe integers, maxLiveCircles <= maxLifetimeCircleIDs; these are total namespace ceilings, not per-user quotas or current occupancy. Live counts include reserved/in-flight first provisioning, pending, active, closed, and terminal formations until logical metadata retirement and outstanding receipt/nonce windows end. Lifetime slots include permanently reserved CircleIDs, including recoverably in-flight reservations. Before first durable provisioning and only after verified creator proof and canonical descriptor, atomically reserve one live slot, a complete per-Circle logical envelope (payload + record/key/nonce/control metadata + measured storage/operational safety margin), and one permanent ID slot. Never admit a new Circle if the envelope or tombstone budget cannot be honored. CDA-BR-001 quarantine preserves existing live and lifetime reservations; if the authoritative namespace ledger is uncertain, disable new provisioning, and never reconstruct it from an older image or infer free slots from missing objects. An authorized identical existing provisioning retry uses its existing reservation, never another. A conflicting/tombstoned ID cannot become a new Circle. Atomicity may use a qualified coordinator/recoverable reservation protocol; crash recovery must neither oversubscribe nor orphan accepted Circles or permit ID reuse. Do not release an in-flight reservation until it is conclusively safe; retire live slot/envelope only after CDA-RT-001 logical retirement and safe cleanup accounting. Permanent non-reuse slot survives until namespace decommissioning; never recycle after restore. A namespace full or storage/operational reservation failure is 503 cda.provider_unavailable; Retry-After may be supplied if a reliable next opportunity exists. Permanent lifetime exhaustion is not a promise of recovery; operators must stop admitting new Circles rather than recycle IDs. No public occupancy or cross-Circle Member linkage in this coordinator; store only CircleID, reservation facts and resource totals. This is a conservative envelope policy, not an actual cloud storage reservation mechanism or guarantee of free service.

## 7. Qualification

CDA-Q001–Q012 and all prior witnesses apply. Pure policy and independent SQLite tests check exact limits/atomicity but do not qualify authenticated dispatch, a distributed namespace coordinator, pre-auth abuse limits, physical backup/free-page retention, actual CPU/bandwidth/storage/price, native Push, or MLS/client storage. The Worker remains fail-closed. OI-07/08, OI-09, OI-10 and OI-12 remain independent. Actual deployment configuration and safety margins require evidence before any production claim.

AC-05 bounds the wire representations and response bytes in CDA-0001 Appendix G, including 1 MiB MessagePage and 16 KiB other JSON responses. Clamp oversized positive limit by digits before conversion. These serialization caps do not lower the existing normal page/retention budgets or establish measured physical capacity. All origin 429s carry canonical positive Retry-After; other intermediary failures are not CDA evidence.
