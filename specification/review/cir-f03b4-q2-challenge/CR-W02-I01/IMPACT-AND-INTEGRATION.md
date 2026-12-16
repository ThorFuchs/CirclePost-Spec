# CR-W02-I01 — Minimal Provider Contract: impact baseline and migration plan

**Date:** 2026-12-04
**Status:** implementation direction/impact baseline established after owner approval of CR-W02-P01/P02; coordinated normative successor integration OPEN. This review package is not the effective root specification, a provider-conformance claim or a freeze.
**Reference:** [Owner decision](../CR-W02-OWNER-DECISION.md), exact commit 7145d8e9bb1d056d956bf5dd93d45c118844153e, tree 32ae9a999bed5007a2ab61688c8b969df2b8a768. Compare with immutable draft.19/SCR14 commit 7347b56936b9cdb1ce659cc2d55d05d6521e6974, tree c8c7c932e44fd69a3bba1607d93bce9beaab9ce6. The root source/ledger/runtime remain unchanged. Preserve Track B blind input and all historical evidence.

## 1. Scope and non-goals

CDA is a secure best-effort asynchronous peer-to-peer information exchange (end-to-end trust and ownership, server-mediated transport). The initial reference implementation uses one Worker, one SQLite Durable Object per Circle, native durability/transactions and bounded maintenance. No custom per-operation independent Authority, historical production restore, automatic provider failover, server resync, global user identity or application database. A bounded namespace admission mechanism may remain for provision/retire, not every ordinary Append/Fetch. Retain the full 2–8-member target; initial lab is two endpoints and Pull-only. These are implementation directions, not an already admitted provider.

## 2. Exact comparative metrics

| Measure | draft.19 | CR-W02-I01 target |
|---|---|---|
| Application-owned independently durable per-operation authority dependency | 1 required, in addition to the Circle store | 0 required for normal service |
| Authority acquire/finalize durable transitions for successful ordinary authenticated Append | 4 (two per cut, proof and operation) | 0 |
| Application-level local proof/operation transactions for same Append | 2 | 2; no refund of admitted proof |
| Total application-controlled durable transition lower bound for that path | 6 | 2 |
| Public HTTP operations | 12 | 12 target |
| Component schemas | 15 | 15 target |
| Fixed limits fields in discovery | 17 | 11 fixed + 6 configured in proposed initial I01 parameter split |
| Logical retention | exactly 7776000 seconds | exact configured stable R, 86460 < R <= 7776000 seconds |
| Retained raw bytes/rows | 16777216 bytes / 10000 rows | finite provider-configured values; 1 GB is an example, not mandated |
| Provisioning | reserve full Circle envelope + live and permanent ID slots | bounded admission/non-reuse + actual append accounting/headroom; no universal full empty-Circle reserve |
| BR profile text | 2137 whitespace-delimited tokens | 900 in [BR successor candidate](BR-SUCCESSOR-CANDIDATE.md), 57.8849% fewer |
| BR profile nonblank lines | 36 | 20 in candidate |
| Historical case identities | 236 active + 5 retired | preserve all; explicitly revise affected expectations |

Counting method: old BR §§7.1/7.2 requires acquire at independent authority, local exact cut commit and independent finalize for each protected operation; AP/RL require separate admitted-proof and normal Append cuts. Count two acquire/finalize pairs and two local durable cuts on a normal successful new Append, not proof denial, first provision, retry-only, Push or maintenance. Old requires at least six application-controlled durable transitions; new removes the four external transitions and retains two local cuts (4/6 = 66.7% fewer counted transitions). This does not measure storage I/O, network round trips, Cloudflare replication, actual cost or latency. Actual operation paths and performance require qualification. Cloudflare-managed durability remains in both designs. Count BR text via trim().split(/\\s+/) on exact old Git blob 57427a6a8041fbad0139c7825722c49c800f101c and proposed candidate blob 4f98bf07b9b01eec65382c6143295aac38e9414f; counts include heading/metadata and are not counts of obligations. Do not equate shorter text with verified semantic completeness. Other profiles/schema/harness may require coordinated changes or additional parameter tests; no percentage claimed for the entire specification, codebase or schedule.

## 3. Removed mechanisms, preserved guarantees

| Area | Previous contract | Ratified target |
|---|---|---|
| Normal continuity | Independent authority outside common rollback domains; complete canonical cut commitment, monotone fence/revision, execution identity, outstanding single-use ticket, pre/post binding, finalize permission, cross-store uncertainty rules | Qualified authoritative native state/transaction and actual storage/output boundaries, compatible rollout and restore/privilege controls; no separate per-cut commitment protocol |
| Known incident | Quarantine; independent exact-current cut/fence/finalization for resume/cleanup | Fail closed; current qualified native state only; no resume from older image; safe cleanup only when qualified, otherwise isolate/report |
| Catastrophic loss | Initial historical restore already prohibited; detailed future recovery contract and external authority on normal operations | No initial same-Circle restore/reconstruction. Explicit new Circle; new distinct origin if namespace lost; no old namespace reset or fabricated closure |
| Security scope | Stronger independent continuity requirement | Trust qualified platform-current state; undetected entire trusted-domain rollback excluded, not independently detected. Actual controls mandatory |
| Application resync | Local history ownership; no server resync | Explicit new formation and selected application data exchange; preserve original provenance/consent, dedup locally, no automatic old state transfer |
| Retention | One fixed normal window and full upfront reservation | Stable offer-specific R and caps; preserve original accepted expiry and no early quota eviction |
| Runtime | Complex external authority path for every private read/operation/maintenance | Native transactions, local state checks, bounded cleanup; no universal external ticket dependency |

The 90-day limit is a maximum configured logical message window, not a physical-erasure deadline or an expiry of all security metadata. No changes to MLS/HPKE/Ed25519, scoped proof, immutable predecessor, distinct trust, replay defense, exact idempotent retry, local durable MLS state, irreversible closure and namespace non-reuse semantics. These guarantees are evaluated within the now explicit fault model; they are not absolute protection against a malicious provider or undetected full-domain restore.

## 4. Initial I01 service-envelope split (proposed exact integration choice)

Preserve existing wire field names and closed shapes where possible; use one stable configured offer per canonical origin. Different incompatible offers require distinct origin/namespace; no billing/plan/account fields or new tier endpoint. Six variable limits plus the already-variable namespace ceilings. Other eleven constants are initially retained to avoid unnecessary negotiation. This split is an engineering proposal consistent with P02, not a separately ratified commercial configuration.

| Existing field | Previous constant | I01 treatment | Rationale |
|---|---:|---|---|
| maxMembers | 8 | FIXED_INITIAL_PROFILE | Small fixed groups, not changed by P01/P02 |
| maxMessageBytes | 65536 | FIXED_INITIAL_PROFILE | Keep bounded record/interop; larger aggregate capacity does not require bigger records |
| maxControlBodyBytes | 16384 | FIXED_INITIAL_PROFILE | Bounded control parser |
| maxRequestTargetBytes | 4096 | FIXED_INITIAL_PROFILE | Bounded exact raw request target |
| maxRequestHeaderBytes | 16384 | FIXED_INITIAL_PROFILE | Bounded original header occurrences |
| maxPageSize | 100 | FIXED_INITIAL_PROFILE | Bounded response |
| maxPagePayloadBytes | 524288 | FIXED_INITIAL_PROFILE | Raw bytes and serialized response safety |
| maxRetainedMessages | 10000 | CONFIGURED_OFFER | Finite row cap, actual capacity |
| maxRetainedPayloadBytes | 16777216 | CONFIGURED_OFFER | Finite raw payload cap, actual physical headroom |
| dataRequestsPerMemberPerMinute | 60 | CONFIGURED_OFFER | Finite bounded lane; rederive nonce maxima |
| controlRequestsPerMemberPerMinute | 12 | CONFIGURED_OFFER | Separate bounded control lane; rederive nonce maxima |
| newAppendsPerMemberPerDay | 120 | CONFIGURED_OFFER | New distinct commits; no cross-Circle identity |
| maxLifetimeKeysPerMember | 64 | FIXED_INITIAL_PROFILE | Lifetime non-reuse bound |
| maxPushSubscriptionsPerMember | 1 | FIXED_INITIAL_PROFILE | Optional Push only |
| maxPushTokenBytes | 4096 | FIXED_INITIAL_PROFILE | Bounded token/crypto envelope |
| pendingFormationSeconds | 86400 | FIXED_INITIAL_PROFILE | Fixed signed formation deadline |
| minimumRetentionSeconds | 7776000 | CONFIGURED_OFFER | Exact R; 86460 < R <= 7776000 |

Discovery retention.policy remains time-based; minimumSeconds=maximumSeconds=R; matching limits.minimumRetentionSeconds and existing Head value. First admission=86400 seconds, future skew=60 seconds unchanged. Integer R minimum 86461 seconds (whole-day example min 2 days); retain conservative strict inequality for tombstone-free message ID non-reuse. Closed ordinary access uses closedAt+R, not a hardcoded 90 days. Earned receipt/nonce windows, rotation and signed formation deadlines remain separate. Parameterized rates need bounded maximum proof-state size; old 8*(60+12)*6=3456 applies only at those rates, new bound is maxMembers*(data+control)*6 under current proof-window assumptions. Choose finite safe integer maxima and storage/row/serialization bounds in actual integrated successor, not arbitrary provider inputs. Preserve at least one valid record per page and exact bounded ingress.

### Illustrative capacity impact, not measured production economics

- 1,000,000,000 / 16,777,216 = 59.6046x former raw byte ceiling; one provider offer example only. 100 empty Circles with a hypothetical full 1 GB logical reservation would reserve 100 GB under the former reservation method; the new contract requires bounded admission/non-reuse and actual headroom/accounting, not 100 GB of mandatory empty-circle payload reservations. This is not a measured physical saving.
- For constant accepted payload throughput below all caps, steady retained volume is proportional to R: 30 vs 90 days = one third (66.7% lower), 14 vs 90 = 15.56% (84.44% lower). No forecast of usage, actual bill or storage overhead.
- Previous 10,000 row limit cannot independently fill a 1 GB offer even at 64 KiB/record (655,360,000 bytes). Configure byte/row/rate limits jointly; all apply conjunctively. Physical DB and runtime headroom are mandatory.

## 5. Conformance migration scope — not case deletion

There are 17 B cases, 11 R cases and 12 Q cases in the current manifest, 40 direct initial review candidates (16.95% of 236). Cross-profile dependent cases may also need updates; 40 is not a full diff or a count of cases removed. All 236 active IDs and five retired IDs remain traceable; do not convert excluded or unexecuted requirements into PASS. The table is a proposed migration map, not an updated current manifest.

| Case | Proposed disposition | Successor witness focus |
|---|---|---|
| CDA-B001 | PARAMETERIZE | R-based logical expiry; physical residuals disclosure unchanged |
| CDA-B002 | REPLACE_MECHANISM | Qualified current platform state and execution/effect boundaries, not independent ticket service |
| CDA-B003 | NARROW_FAULT_SCOPE | Current authoritative state required for ordinary resume; no historical recovery or independent whole-domain rollback detection |
| CDA-B004 | PRESERVE | No terminal/key revival within admitted fault model; original deadlines and final head |
| CDA-B005 | PRESERVE_WITH_SCOPE | Atomic proof and operation accounting, no lost required current metadata or unsafe release; no historical restore |
| CDA-B006 | PRESERVE_WITH_SCOPE | Exact current normal log, no silent gap/sequence reuse; incident loss reported, no same-Circle reconstruction |
| CDA-B007 | PARAMETERIZE | Qualified time, monotone watermark, R expiry and original security deadlines |
| CDA-B008 | REPLACE_MECHANISM | Bounded non-reuse and admission; lost namespace stops, new distinct origin; no full empty payload reservation mandate |
| CDA-B009 | NARROW_FAULT_SCOPE | No stale Push dispatch, no historical recovery; fresh formation/registration after irrecoverable loss, optional Push separate |
| CDA-B010 | PRESERVE_WITH_SCOPE | Known/suspected uncertainty fails closed; no fabricated state or receipt |
| CDA-B011 | REPLACE_MECHANISM | Qualify ordinary restart, privilege/restore restrictions and actual platform controls; no production PITR, no historical recovery feature |
| CDA-B012 | PRESERVE_WITH_SCOPE | Exact build/config, actual evidence, fault model and operational limits; no model promotion |
| CDA-B013 | REPLACE_MECHANISM | Qualify trusted-platform fault domain and current-state/obsolete-execution controls; explicit excluded silent rollback |
| CDA-B014 | REPLACE_MECHANISM | Native durable proof and operation cuts plus output boundary; no mandatory external ticket or complete cross-store commitment |
| CDA-B015 | REPLACE_MECHANISM | Unknown commit/lost reply/stale execution handled without invented outcome or replay; no authority-ticket takeover machinery |
| CDA-B016 | PRESERVE_WITH_SCOPE | Idempotent qualified expiry/alarm/restart, no expired access; no independent ticket |
| CDA-B017 | REPLACE_MECHANISM | Actual platform durability, deployment privileges, compatible rollout, headroom and incident controls; no separate authority infrastructure requirement |

R001–R011: parameterize R, preserve expiry/retained exact retry/non-reuse and clock semantics; R008 closure/receipt grace; R011 qualified ordinary restart and known rollback incident (not restoration of old state). Q001–Q012: bounded advertised values, exact row/byte/page conjunctions, separate proof/new-message accounting, concurrency and no early eviction; Q009 derived nonce bounds, Q010 replace full reservation mandate with bounded admission/non-reuse and headroom, Q012 actual storage/work/cost. Review F004/F005/F015/F021/F017 and AP/FP/CL/MLS/PT/PM/DR/CF dependencies. Maintain historical source bindings; successor requirement/expectation changes explicit and reversible in ledger. W03 applicability policy still open. No replacement case marked PASS.

## 6. Implementation and qualification work packages

| Stage | Required work | Exit criterion |
|---|---|---|
| I01-A | BR compact candidate and impact baseline; RT/RL parameter ownership, boundary and case-migration proposal | owner-direction consistent review material; this package |
| I01-B | Coordinated normative successor: Core, BR/D12, RT/RL, CL/AP/FP/MLS and affected security/AC references; OpenAPI, wire contract, fixtures and manifest; regenerate publication and source/case migration ledger | no stale universal ticket/full-reservation/fixed-retention assertion in effective contract; all historical evidence conserved; source/structure/design CI plus exact readback |
| I01-C | Align real reference-provider config/schema and runtime, still fail closed until qualified; reuse smallest local transactional implementation, bounded namespace admission, native output and deployment controls | real authenticated build, exact request and state semantics, provider scope/clock/physical headroom/permissions evidence; no public capability until admitted |
| I01-D | Isolated real two-app vertical slice and failure witnesses; then full supported scope and optional Push separately | actual MLS/formation and provider evidence, current deployment binding, residual fault limits and acceptance decisions; no model promotion |

I01-B should be a coordinated new edition, not partial root edits or mutation of the reviewed SCR14 input. Separate actual security/feasibility/independent acceptance and Q5 decisions remain. No production deployment or credential creation authorized.

## 7. Evidence status

CR-W02 owner decision and lab commit 7145d8e9bb1d056d956bf5dd93d45c118844153e qualified in protocol/publication CI 47360710267 and isolated runtime CI 47360710512. 36/36 shared checks on local SQLite and local workerd; 272 x 64 KiB = 17 MiB actually persisted. 1 GB was configured, not load-tested. Unflagged whole-domain rollback revives synthetic old authorization; explicitly signalled incident blocks. This is an observed excluded fault, not a safety pass. Emulator uses 2026-07-30 compatibility date, not actual production; real authentication, MLS, actual Cloudflare platform/clock/alarms/privileges, namespace coordinator and physical capacity remain open. No complete implementation, freeze, actual case execution or independent human acceptance. Preserve all 21 review findings, all 949 historical candidates, historical SCR artifacts and CR-02/CFW13 exclusion. Track B remains on original SCR14.
