# S04 — local reference provider harness

**RESEARCH ONLY — DO NOT DEPLOY.** This is a loopback-only harness for client interop, not a provider deployment, public route, or a qualification of the candidate components. No conformance claim follows from any run. Every catalogue case stays NOT_RUN.

## What it serves

`server.mjs` takes the existing candidate components unchanged from `providers/cloudflare/src` and serves them over real HTTP/1.1 on `127.0.0.1`:

- `NamespaceAdmission` (`namespace-admission.mjs`): first provision and CircleID custody (reserved → committed).
- `DeliveryStore` (`delivery-store.mjs`): proof verification and admission (`http-auth.mjs`), activation and abort, head, append, fetch, leave and key rotation, one store per Circle.
- Discovery: the frozen F1 fixture `protocol/fixtures/capabilities-core.json`. The service offer is derived from it and never defaulted.
- Push routes answer 404, because the fixture advertises no Push.

Routing uses `classifyRawTarget`; nothing reaches a store before the target is classified. A Circle that was never committed answers `401 cda.authentication_failed`.

## Deliberate substitutions

These keep the harness local. Each one is a stand-in, not evidence of the real thing.

| Real target | Harness |
|---|---|
| TLS edge with a verifier view of the configured origin (AC-02 / CDA-D14) | Plain HTTP on the loopback interface. The external origin is configured (default `https://provider.example:8443`). A `Host` that names the loopback listener is replaced by that origin's authority, as the edge would present it. The adapter flags of `RawIngress` are asserted by this harness, not qualified. |
| SQLite-backed Durable Objects (workerd) | Node's built-in SQLite through a minimal storage shim (`node-storage.mjs`: `sql.exec().toArray()`, `transactionSync`, `sync`). It does not model replication, output gates, failover or the observed silent-rollback limitation. |
| Qualified clock | This host's wall clock, trusted as is. |
| Object restart after a fault | After a 503, the next request gets a fresh store or namespace execution. |

## Run

Use Node 22.5 or later (built-in SQLite) and npm. `stage.sh` copies exactly this checkout's `src/*.mjs` and the harness into a new temporary directory, installs `@noble/curves@2.4.0` there, and prints the directory:

    stage="$(providers/cloudflare/research/s04-local-provider/stage.sh)"
    node "$stage/providers/cloudflare/research/s04-local-provider/selftest.mjs"
    node "$stage/providers/cloudflare/research/s04-local-provider/server.mjs" --origin https://provider.example:8443 --port 0

The server prints one JSON line with the loopback address, then one line per answered request: method, target, status and the problem code. There are no payloads, keys or signatures in the log.

`selftest.mjs` covers only the unsigned edges: discovery, unknown Circle, an unsigned provision that reserves nothing, malformed targets, unassigned receipt and Welcome paths, and Push. The signed paths are exercised by an independent client: Circle-SDK `scripts/circle-s04-interop.sh <path to this checkout>`.

## Run record (2026-12-10, Linux x86_64)

The harness ran at CDA `79618c9` plus this directory. Toolchain: Node v22.23.5; Circle-SDK at `cf06520` plus its S04 changes; Swift 6.4.3; circle-mls with OpenMLS 0.9.2.

`selftest.mjs` made 10 checks, all passing. In Circle-SDK `CircleInteropTests`, 2 of 2 tests passed. Two SDK endpoints ran the whole flow against the harness:
- pairing and finalization done locally between the two endpoints, offline;
- provision (201), then activation 202 pending followed by 200 active on both endpoints;
- Append and Fetch in both directions;
- a self-update Commit to epoch 2;
- a `409 cda.head_changed` conflict that resolved as not accepted;
- an exact Append retry after a discarded reply, answered 200 replay with the identical receipt;
- `401` for an unknown Circle and for a member that is not on the roster.

The harness answered these 37 requests:

| Count | Status | Request |
|---|---|---|
| 1 | 200 | GET /v1/capabilities |
| 2 | 201 | PUT /v1/circles/{id} |
| 2 | 202 | POST /v1/circles/{id}/activation |
| 2 | 200 | POST /v1/circles/{id}/activation |
| 6 | 201 | POST /v1/circles/{id}/messages?atHead=N |
| 2 | 200 | POST /v1/circles/{id}/messages?atHead=N |
| 1 | 409 | POST /v1/circles/{id}/messages?atHead=N cda.head_changed |
| 17 | 200 | GET /v1/circles/{id}/messages?after=N |
| 2 | 200 | GET /v1/circles/{id}/head |
| 2 | 401 | GET /v1/circles/{id}/head cda.authentication_failed |

No divergence between the SDK and the candidate components was observed in this run, so no erratum is proposed.

NOT_RUN:
- leave/closure, key rotation, formation abort over HTTP, retention expiry and cursor gaps, rate limits;
- 3–8 members, restart of the harness mid-run;
- workerd/Miniflare hosting of the same flow;
- any real TLS edge or Cloudflare deployment;
- the provider conformance catalogue.
