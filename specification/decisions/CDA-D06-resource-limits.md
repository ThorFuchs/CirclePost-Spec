# CDA-D06 — Small, bounded, accountless V1 resource profile

**Status:** Proposed decision for review, not sealed.  
**Date:** 2026-11-30  
**Contract:** [CDA-RL-001](../profiles/CDA-RL-001-resource-limits.md)

## Product constraints

Preserve the accepted fixed-roster Circle, user-local long-term history, 90-day per-message transport window, no global accounts or server-side domain state. The service must not finance unbounded retained communication or sacrifice already accepted history to admit more traffic.

## Candidate defaults and rationale

- Adopt the candidate eight-Member ceiling and retain the existing 64 KiB message ceiling. Allow 100 rows or 512 KiB raw payload per page, whichever comes first. This targets small groups and short messages, not file hosting or bulk transfer; no fragmentation/reassembly extension.
- 16 MiB opaque retained bytes and 10000 rows per Circle. Row limit bounds metadata even for tiny messages; byte limit bounds payload. 120 genuinely new messages per Member per UTC day; 60 data and 12 control proof admissions per Member per UTC minute. Fixed buckets simplify durable accounting; isolated control lane preserves a path to Leave even when data budget is exhausted. No quota resets on key rotation.
- 64 lifetime key records per Member and one live Push subscription per Member (if supported); no ID recycling or silent key replacement. Retain all required nonce records through expiry. No idle auto-close. Strict signed 24-hour finalization/pending cutoff unchanged; no provider allocation during human formation. Requalify the full eight-member logical envelope: 512 lifetime key records, 3456 live nonces under CDA-RL-001 §3, 8 optional Push slots and 960 daily new appends before retained caps.
- The full logical Circle envelope and non-reuse slot are reserved before valid new provisioning; static namespace ceilings are discoverable, occupancy is not. Release live capacity only after retirement; permanent ID slots are never reused. This avoids global account quotas and unbounded anonymous allocations, but does not solve all abuse or guarantee zero cost.
- Quota rejection before acceptance, never early eviction or retention reduction; exact retry charges proof admission only. 429 + Retry-After for recoverable quota, 503 for namespace/physical capacity, permanent key and subscription conflicts explicitly distinct.

These are proposed defaults, not measured provider economics or additional owner approvals. Namespace ceilings in fixtures are illustrative. No live resources deployed, no production conformance claim; actual storage overhead, abuse protection, reservation coordination, backup and provider/consumer qualification remain open.
