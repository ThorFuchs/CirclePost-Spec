# CDA-D05 — Local-first ownership and fixed transport retention

**Status:** Product principle approved by owner 2026-11-30; CDA-RT-001 detailed candidate for review, not sealed.  
**Contract:** [CDA-RT-001](../profiles/CDA-RT-001-retention-and-local-ownership.md)

## Product decision

Long-term information belongs to each participant, not a server-side channel. The Provider is a temporary ordered encrypted delivery buffer with a fixed 90-day per-message window. A Circle opens, communicates and closes; local copies can remain, be deleted or organized according to each user/application. No recall of copies, no provider archive, no global identity or cross-Circle projection. A future user-local view of several independent Circles can be built entirely outside CDA; it creates no automatic relationship or history transfer on the Provider.

## Review candidate details

- Exactly 7776000 seconds from each durable UTC-second acceptance; not 90 days from closure or last read. Expiry is strict and prefix-only; no capacity-driven early purge or per-recipient acknowledgement. Logical access cutoff is independent of physical cleanup. Daily live cleanup while operational; before serving after outage, enforce overdue expiry. No physical deletion or backup claim.
- Use timestamp-bound canonical m1 MessageIDs; retained retries unchanged, absent IDs must be less than 24h old and at most 60s ahead. After purge the old ID can never be newly admitted under trustworthy time, so no indefinite message-level tombstone. This is a proposed wire change (draft V1 only); the client must not automatically replace an uncertain expired send.
- Closed ordinary access retires at closedAt+90 days. Previously earned receipt and nonce windows are honored, then live metadata is pruned to the permanent CircleID non-reuse tombstone. Active idle Circles do not auto-close. These metadata and MessageID choices, clock rules and cleanup cadence are proposals, not additional owner approvals.
- Provider refusal before acceptance rather than early eviction. No automatic client recovery after a cursor gap, no new user-data semantics or MLS cryptography. OI-06 sets quotas; OI-12 qualifies backups and physical deletion; actual provider/client/MLS and security review remain required.

## Evidence

CDA-R001–R011, OpenAPI/fixtures, exact-arithmetic/time/admission policy, independent SQLite transaction/retirement witnesses and regression CI. No production deployment or conformance claim.
