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
| Qualified clock | This host's wall clock, trusted as is. With `--control-port`, the clock is the wall clock plus a test offset that only moves forward. |
| Object restart after a fault | After a 503, the next request gets a fresh store or namespace execution. With `--control-port`, `POST /restart` drops every execution and storage handle and reopens from the files. |

## Test control (S05)

`--control-port N` starts a second listener on `127.0.0.1`. It is never part of the CDA surface: it serves no CDA route, and the CDA listener serves no control route.

- `POST /clock` with `{"advanceSeconds": n}` (n ≥ 0) moves the harness clock forward. It answers with `{offset, now}`. Retention expiry, closure deadlines and rotation expiry are evaluated by the unchanged components against this clock.
- `POST /restart` drops every provider execution and reopens storage from disk, like a process restart.
- `GET /clock` reads the clock.

Callers quiesce their CDA requests before a control request. Clients must follow the same offset, because proofs and MessageIDs carry times. Each control request is logged as one `{"kind":"control"}` line.

## Run

Use Node 22.5 or later (built-in SQLite) and npm. `stage.sh` copies exactly this checkout's `src/*.mjs` and the harness into a new temporary directory, installs `@noble/curves@2.4.0` there, and prints the directory:

    stage="$(providers/cloudflare/research/s04-local-provider/stage.sh)"
    node "$stage/providers/cloudflare/research/s04-local-provider/selftest.mjs"
    node "$stage/providers/cloudflare/research/s04-local-provider/server.mjs" --origin https://provider.example:8443 --port 0 --control-port 0

The server prints one JSON line with the loopback address (and the control address, if enabled), then one line per answered request: method, target, status and the problem code. There are no payloads, keys or signatures in the log.

`selftest.mjs` covers only the unsigned edges: discovery, unknown Circle, an unsigned provision that reserves nothing, malformed targets, unassigned receipt and Welcome paths, and Push. It also checks that custody state survives `restart()` and exercises the control listener (clock forward only, restart, no CDA route there). The signed paths are exercised by an independent client: Circle-SDK `scripts/circle-s04-interop.sh <path to this checkout>`.

## Run record S04 (2026-12-10, Linux x86_64)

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

## Run record S05 (2026-12-10, Linux x86_64)

The harness ran at CDA `c49b16c` plus the test control above. Toolchain: Node v22.23.5; Circle-SDK at `800d7e5` plus its S05 changes; Swift 6.4.3; circle-mls with OpenMLS 0.9.2. The client script starts a fresh harness for each test class, because the clock only moves forward.

`selftest.mjs` made 11 routing checks plus the control checks, all passing. In Circle-SDK `CircleInteropTests`, 4 of 4 tests passed (the 2 from S04, plus `LifecycleInteropTests` and `ClockInteropTests`). The new flows:
- **Formation and activation.** Three members paired, bound and finalized offline, then activated over HTTP: 201, 202, 202, 200.
- **Key rotation.** Phase 1 201, confirm 200. The retired key gets `403 cda.authorization_key_inactive`. A resume with the same new key gets 403 on Phase 1 and the confirm replays 200. An exact pending retry gets 200; a second pending rotation gets `409 cda.authorization_key_rotation_pending`.
- **Restart.** `POST /restart` between a stored Append and its reply; the exact retry replays 200 from disk.
- **Leave and closure.**
  - A Leave whose reply was discarded; the retry gets the identical receipt.
  - A late Append gets `410 cda.circle_closed`. A rotation after closure gets `410 cda.circle_closed`.
  - The head reads closed at the final head. A remaining Member's own Leave after closure gets the same final head.
  - The departed Member's Fetch gets `404 cda.resource_not_found`, as the components specify.
- **Retention gap.** After advancing the clock by R + 1, a lagging Member's Fetch gets `410 cda.cursor_expired` (floor 4, head 3), while the reconciled Member keeps appending.
- **Closure expiry.** After closure plus another R + 1, head gets `404 cda.resource_not_found` for both Members.

The three harnesses answered these 104 requests:

| Count | Status | Request |
|---|---|---|
| 1 | 200 | GET /v1/capabilities |
| 4 | 201 | PUT /v1/circles/{id} |
| 5 | 202 | POST /v1/circles/{id}/activation |
| 7 | 200 | POST /v1/circles/{id}/activation |
| 15 | 201 | POST /v1/circles/{id}/messages?atHead=N |
| 3 | 200 | POST /v1/circles/{id}/messages?atHead=N |
| 1 | 409 | POST /v1/circles/{id}/messages?atHead=N cda.head_changed |
| 1 | 410 | POST /v1/circles/{id}/messages?atHead=N cda.circle_closed |
| 43 | 200 | GET /v1/circles/{id}/messages?after=N |
| 1 | 410 | GET /v1/circles/{id}/messages?after=N cda.cursor_expired |
| 1 | 404 | GET /v1/circles/{id}/messages?after=N cda.resource_not_found |
| 5 | 200 | GET /v1/circles/{id}/head |
| 2 | 401 | GET /v1/circles/{id}/head cda.authentication_failed |
| 1 | 403 | GET /v1/circles/{id}/head cda.authorization_key_inactive |
| 2 | 404 | GET /v1/circles/{id}/head cda.resource_not_found |
| 4 | 200 | POST /v1/circles/{id}/leave |
| 2 | 201 | PUT .../authorization-key-rotations/{id} |
| 1 | 200 | PUT .../authorization-key-rotations/{id} |
| 1 | 403 | PUT .../authorization-key-rotations/{id} cda.authorization_key_inactive |
| 1 | 409 | PUT .../authorization-key-rotations/{id} cda.authorization_key_rotation_pending |
| 1 | 410 | PUT .../authorization-key-rotations/{id} cda.circle_closed |
| 2 | 200 | POST .../authorization-key-rotations/{id}/confirm |

No divergence between the SDK and the candidate components was observed, so no erratum is proposed.

## Run record S06 (2026-12-10, Linux x86_64)

The harness ran at CDA `028554f`. Toolchain: Node v22.23.5; Circle-SDK at `9f5ed51` plus its S06 changes; Swift 6.4.3. The client script now starts a fresh harness for every test. In Circle-SDK `CircleInteropTests`, 8 of 8 tests passed, with 273 requests in total.

The new flows:
- **Formation abort.** Provision 201, then the creator's confirmation 202. `formation-abort` gets 200. The invitee's confirmation gets `410 cda.formation_aborted`. Core head gets `404 cda.resource_not_found` for both.
- **Rotation expiry.** Phase 1 201. After 3600 s on the test clock, Phase 1 for the same key gets `409 cda.authorization_key_rotation_conflict`. The confirmation gets `410 cda.authorization_key_rotation_expired`. The old key still reads 200; the expired key gets `403 cda.authorization_key_inactive`.
- **Rate limits.**
  - Exactly 60 data requests per Member per minute; the next head, Fetch and Append get `429 cda.rate_limited` with `Retry-After`.
  - Exactly 12 control requests (exact pending rotation retries); the next gets 429. The lanes are independent.
  - After `Retry-After`, the same Append is stored.
- **Eight members.** Seven confirmations get 202, the last 200. Then Core traffic, a self-update, a Leave and a drain on all eight.

No divergence between the SDK and the candidate components was observed, so no erratum is proposed.

NOT_RUN:
- Circle capacity and the daily Append budget, key budget exhaustion;
- workerd/Miniflare hosting of the same flow;
- any real TLS edge or Cloudflare deployment;
- the provider conformance catalogue.
