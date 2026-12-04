# CR-W02 — isolated Cloudflare feasibility smoke

**RESEARCH ONLY — DO NOT DEPLOY.** This is a deliberately small synthetic transport lab, not a provider, public REST route, MLS implementation, or authorization implementation. Its test inputs are trusted synthetic proof/time/incident inputs. The existing production scaffold and its fail-closed routing are unchanged. The lab has no wrangler deployment configuration and must never be connected to production credentials, real tokens or user data.

Run locally on Node 22 with built-in SQLite:

    node providers/cloudflare/research/cr-w02-smoke/local.mjs

The same suite can run with actual local workerd through Miniflare 4.20260730.0, installed in an isolated temporary npm directory with CDA_SMOKE_NPM_DIR pointing to it. See the dedicated CI workflow. Test-only worker.mjs has no authentication and is never the production entrypoint. Local emulator compatibility date is 2026-07-30 (pinned stable runtime), not the current scaffold's 2026-11-30; later production-runtime behavior must be qualified separately.

The 36 shared behavioral witnesses exercise current-state restart, explicit provision, exact retry, proof accounting, append atomicity, conflict/capacity, prefix expiry, cursor gap, policy/clock/incident guards, synthetic key/closure state, new scope, competing predecessor and actual storage above the former 16 MiB cap. The large offer is 30 days, 1 GB raw payload and 200,000 rows; the test actually writes 17 MiB (272 x 64 KiB) and checks persisted counts after restart, not a 1 GB load. The local-only historical database copy demonstrates that an unflagged whole-domain rollback revives an old synthetic authorization key, while explicitly flagged incident blocks; this is a failure-boundary witness, not an anti-rollback pass.

The lab omits real RFC HTTP auth, canonical MessageID grammar, full UInt64, formation/MLS, complete key lifecycle/Leave receipts, proof lanes, full namespace admission/non-reuse and retirement, physical pressure, alarm and clock qualification, and actual Cloudflare platform failure/permission/rollout behavior. Fetch returns row summaries, not production payload responses. Incident signal is injected, not automatically detected. Local SQLite uses temporary WAL/FULL databases, deletes them on exit, and does not model Cloudflare's distributed replication/output gate. Emulator restart is not production failover. Actual conformance and external probes remain NOT_RUN. The original source/log and explicit limits must be kept intact.
