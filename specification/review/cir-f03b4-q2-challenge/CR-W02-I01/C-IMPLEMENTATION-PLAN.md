# I01-C — Cloudflare reference-provider implementation

**Status:** STARTED under I01-B admission, not actual conformance or deployment authorization.
**Authoritative input:** draft.20 source subtree d9a0e10e742a61c95f75fd032419871bef768380; B4-R1 evidence tree 4bc161075b0d0d8e42468025093a0ebb27721d4b; CR-W02-P01/P02 owner direction. Historical root draft.19 remains the effective review baseline pending a separate coordinated successor admission. No production service is enabled.

## Existing implementation inventory

Root `providers/cloudflare/src/index.ts` and `circle-object.ts` intentionally return 501 for private routes; former Welcome and receipt/cursor families are denied without Circle lookup. Root schema has legacy fixed 90-day timestamp horizons, retained 10000 rows/16 MiB and per-Member 60/12/120 bounds. Root pure retention/resource/closure/continuity models and the independent SQLite suites are design material; the isolated B3/R1 overlay is not a production implementation. Existing CR-W02 workerd smoke exercises native transactionSync with synthetic proof/time, safe-integer toy sequences and no full production schema. Reuse the useful primitives and patterns, not the lab's synthetic admission surface.

## Implementation increments (proposed engineering sequence)

| Increment | Build | Bounded exit evidence |
|---|---|---|
| C01 | Stable typed origin offer and successor SQLite schema; one immutable offer pin per Circle, configured retained and lane bounds, dynamic time horizons, exact sequence preservation | Exact configuration and schema tests including legacy/new offers, mismatch, caps, integer boundaries, rollback and reopen. Candidate schema not applied to historical stores. |
| C02 | Native transactional storage for ordered append/head/fetch, prefix expiry, exact receipts, durable replay and lane/daily accounting with actual operation binding | Native SQLite DO transactionSync, strict exact sequence/MessageID handling, bounded work, crash/rollback/restart and quota/expiry witnesses. No public admission. |
| C03 | Verified ingress and actual HTTP signatures/digest, proof/lifecycle/key rechecks, formation/provision and bounded namespace custody, native current-execution and output gate | Real Ed25519 verification, raw target/header preservation, unauthorized no-allocation, lifecycle/receipt ordering, namespace concurrency/uncertain custody; fail-closed if platform boundary cannot qualify. |
| C04 | Operational qualification: trusted clock, physical headroom and SQLITE_FULL, bounded cleanup/alarm, compatible rollout, restore privilege controls, exact build/config and residual incident reporting | Isolated authorized deployment evidence only with separate permission; no production PITR, no app-managed historical backup, no external per-operation ticket. |
| I01-D | Actual two-endpoint Core/Pull-only integration and full supported scope; optional Push later | Real MLS/formation, native persistence, actual applicable cases with evidence contract; independent acceptance/freeze still separate. |

C01 starts with one explicit configured offer, immutable persisted pin and schema backstops, not a second Worker. The historical schema remains unchanged until coordinated root promotion; the candidate file is its successor, not a parallel deployed database or a live migration. Do not copy the full-suffix design scan into production. No permanent duplicate policy engines: replace the legacy design paths when the successor is admitted. No guessed production tier, clock tolerance, platform guarantees or credentials. All operations remain fail closed. No actual case is promoted by C01 design/storage evidence.
