# I01-C02 — Native Transactional Delivery Store

**Status:** STARTED under I01-B admission and C01 storage-component admission.
**Scope:** Native SQLite Durable Object store internals only. No public private route, capability advertisement, actual cryptographic verification or deployment.

## C02 responsibilities

1. Fresh-store, schema-hash-pinned initialization under constructor `blockConcurrencyWhile`; no automatic migration or fallback for legacy/unversioned state.
2. One-use volatile operation grants, bound to the exact operation and immutable inputs. Durable nonce and data-lane admission commits separately; a later operation failure never refunds the proof. A DO restart loses grants while persisted nonce remains spent. Known execution/clock loss irreversibly revokes the store instance; real event detection/fencing is I01-C04.
3. Native `transactionSync` operation cuts for Head, Fetch snapshot and conditional Append. All cursors consumed synchronously, no awaits inside SQL transactions.
4. Exact decimal UInt64 sequence/floor arithmetic, contiguous suffix/accounting checks, timestamp-bound MessageID freshness, retained exact retry, predecessor conflicts, daily and retained row/byte budgets.
5. Prefix expiry serialized with protected snapshots and append, exact cursor gap behavior, immutable closure head and no early eviction.

## Evidence boundary

The workerd test worker uses synthetic preverified proof and trusted-clock adapters against local SQLite Durable Objects. It is not an HTTP verifier, deployment, actual qualified clock, rollback/fencing proof, MLS or live conformance. The native DeliveryStore is the shared provider candidate component, exercised in an isolated SQLite Durable Object. Its schema initialization runs under `blockConcurrencyWhile` in that harness. The production-facing Worker and Circle Durable Object remain disabled no-lookup shells: C03 must create the store after trusted routing and qualified namespace/formation admission, not eagerly allocate storage for unauthenticated input. The canonical SQL file is the sole schema source; the generated JavaScript text module is verified byte-identical in CI. The C02 implementation must not change normative Draft.20 or enable routes. The generated schema module is a build artifact, verified against the canonical SQL source in CI, not a second schema authority.

C02 is complete only after the actual workerd-backed store tests pass for replay, grant single-use/restart, Append exact retry/conflict/predecessor, atomic rollback, competing appends, page/cursor semantics, exact retention boundary, resource budgets and execution revocation. C03/C04 remain separate gates.

## R1 closure review

See [C02-R1-REVIEW.md](C02-R1-REVIEW.md). The disabled public DO remains no-lookup, correcting the constructor regression; native initialization is exercised in the isolated DO harness until C03 qualified routing/admission. C02 is a bounded component qualification, not a production-ready public DO.
