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

The workerd test worker uses synthetic preverified proof and trusted-clock adapters against local SQLite Durable Objects. It is not an HTTP verifier, deployment, actual qualified clock, rollback/fencing proof, MLS or live conformance. The production Worker and Circle Durable Object continue returning 501 for private routes; the C02 test Worker supplies the SQL Text module explicitly to avoid coupling the Node design harness to a runtime-specific .sql loader. Production DO wiring remains separately gated. The C02 implementation must not change normative Draft.20 or enable routes.

C02 is complete only after the actual workerd-backed store tests pass for replay, grant single-use/restart, Append exact retry/conflict/predecessor, atomic rollback, competing appends, page/cursor semantics, exact retention boundary, resource budgets and execution revocation. C03/C04 remain separate gates.
