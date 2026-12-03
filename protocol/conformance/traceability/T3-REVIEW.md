# CIR-F03B-4-Q2-T3 — Delivery, Persistence & Lifecycle

**Status:** source-bound curated mapping extension, independent semantic review pending; not specification or product admission.  
**Input:** 8046b8de9f774860c3656b25f52bf4f5dcc42571 / 6e36b16436f271937b80d63d1009f6438171d777 (Q2-T2 qualified mapping extension).  
**Authorization:** owner requested Q2-T3 as planned. No full Q2 closure or independent acceptance inferred.

## Scope and conservation

Preserve the 254 T1/T2 source-specific obligation candidates in their original three byte-identical shards. Two separately pinned T3 shards cover the core delivery contract, retention, closure, postactivation MLS/offline behavior and provider recovery. All new entries carry explicit actor, trigger, requirement, exact unique source excerpt, source digest, candidate case references, mapping disposition and residual evidence condition. RT IDs continue after RT-012 and MLS IDs after MLS-013. CORE, CL and BR are new source-specific ID prefixes. IDs are not canonical semantic equivalence classes: repeated or compound rules remain subject to alias/split/merge review.

| Area | Targeted decomposition | Residual semantic/evidence review |
|---|---|---|
| Core §6 | Exact opaque Append, signed predecessor, retained retry/freshness/predecessor precedence, serialized commit, receipts, Fetch row/byte bounds, snapshot metadata, sequence and cursor invariants | Full per-operation wire/response and error-precedence matrix, exact representability, proof/authority ordering, negative and concurrent transaction coverage |
| RT | Fixed retention and original time, exact MessageID admission, prefix expiry, cursor boundaries, retirement, permanent nonreuse and terminal proof windows | Complete field/time predicates, physical residual copies, exceptional service deviations, actual clock/maintenance/restore evidence |
| CL | Sticky closure, immutable finalHead/closedAt, self-Leave, current reader and exact historical proof classes, atomic first and subsequent Leave, closure races, bounded receipts | Full authorization-class matrix, exact operation and proof/nonce deadline composition, native departure/abandonment and actual transaction/dispatch evidence |
| MLS §§3–10 | Exact MLS PrivateMessage and AAD, sender binding, fixed-roster epoch transition, ordered integration, stage/own echo, burn and retry, generation bounds, offline intent, cancellation and device-bound storage | Actual qualified independent MLS engines; complete local phase/exception decomposition; platform storage, single-writer and nonrollback witness; CR-02 remains gated |
| BR | Independent current-cut authority, quarantine, complete recovery cut, exclusive tickets, local durable post-cut binding, independent finalization, one-time publication, uncertainty, namespace nonreuse and maintenance | Exact authority encoding, deployment isolation and fencing, independent crash/race and privilege evidence, actual recovery, storage/cost and residual-copy review |

## Three especially important interaction contracts

1. **Append ordering:** scope and active/current authority, body/retention gates, retained-id classification, absent-ID freshness, exact predecessor and serialized resource/sequence/byte commit. An exact retained retry conserves its receipt and expiry; an already admitted proof remains spent. Neither closure nor expiry can be bypassed by a retained idempotency entry. No assertion of atomic end-to-end network delivery.
2. **Offline/outbox:** editing is not sending. Durably prepare one exact attempt only from reconciled verified active state; never retarget or restore burned generations. An exact own echo or a durably verified different-Member record at the exact successor slot (without contradictory receipt) is required to resolve the attempt. Generic HTTP conflict, timeout, moved Head or missing evidence alone does not permit fresh protection. Cancellation stops new transmission, not already accepted or in-flight delivery.
3. **Provider continuity:** acquire an independently authorized exclusive current ticket; enforce at actual storage and publication boundaries; bind local durable completion to exact post-cut; finalize independent authority before any new acknowledged result. A committed local transaction is not yet a published success. Uncertain outstanding work quarantines; no automatic lease takeover or reconstruction of publication authority. All deadlines remain original. Do not select or claim a concrete production authority implementation in this wave.

DIRECT means a candidate relationship to the existing case specification, not passed coverage; PARTIAL keeps concrete missing/review witnesses visible. Important partial mappings include Fetch response/limit exactness, sequence ceiling with retained retry, quota/Push effects, non-disclosure, deadline overflow, multi-batch expiry, exceptional retention deviation, exact historical authorization branches, late own receipt vs newer outbox, generation timing/engine-specific limits, local custody and real platform isolation. The existing FP-027 offline schema-resolution gap stays open. Do not infer absence of other gaps from a present case reference.

## Technical gate

Extend the deterministic ledger generator to load five shards in explicit order. The three prior shard bytes are hash-pinned to the qualified T2 baseline; mutation and omission tests cover each. Existing source-pin, byte-span, cross-shard uniqueness, negative mapping, forward/reverse multiset and output reproduction checks remain. No normative text, wire contract, case inventory, design suite identity, fixture or provider runtime changes are intended. Successor CI and downloaded evidence must be verified before technical qualification.

## Remaining Q2 work

This is a targeted mapping extension, not exhaustive decomposition of these documents. Every residual semantic condition, duplicate/alias relation, unmapped text or structured interaction, case design gap, independent review and publication-rights issue remains open before AC-F014/Q2 closure. T4 is the next planned area (Resources, Push & Conformance); T5 remains global semantic traceability closure. All 236 actual cases remain NOT_RUN, certification NONE, CR-02/CFW13 blocked. No freeze, merge, SDK bootstrap, release, deployment or provider enablement.
