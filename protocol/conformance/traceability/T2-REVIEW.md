# CIR-F03B-4-Q2-T2 — Identity, authentication and formation mapping

**Status:** curated traceability extension, semantic review pending; no specification or product admission.  
**Input:** 59331d710739f81d7029e157637b3009b213440c / 5a71188f7c260ca22b86589e62b14f1e4bc110e4.  
**Authorization:** owner requested Q2-T2 as planned. T1-R1 evidence is retained, no full Q2 closure inferred.

## Scope and method

Keep the original 44 T1 obligation candidates byte-identical. Two new tracked shards add 210 source-bound mapping candidates: AP 66, KL 33, FP 98 (IDs continue after FP-016), MLS 13. Each carries actor, trigger, explicit behavior, exact unique source excerpt, source digest, candidate case references, mapping class and remaining qualification witness. All sources are pinned to the predecessor. Each mapped excerpt is resolved to the exact byte range by the existing ledger generator. The normative text and all case specifications remain unchanged.

| Area | Work completed | Important remaining review |
|---|---|---|
| AP | Circle-local key identity, proof header and signature syntax, content integrity, all six time predicates, nonce admission, ingress/cache/challenge, revalidation and selected historical authorization branches | Exhaustive raw ingress and error precedence; complete lifecycle matrix, per-operation bindings, authorization-class transitions and independent provider transaction evidence |
| KL | Active/pending/retired/expired/revoked key lifecycle, rotation registration, key uniqueness and budget, idempotency, confirmation and expiry, leave, compromise/loss restrictions | Exact response/precedence matrices, all race cuts, history retirement, operational/native key custody |
| FP | Typed identities, direct trust and consent, canonical JCS, key admission, roster freeze, invitation/pair windows, pairing links, KeyPackage and Welcome, exact commitment representations, OOB protection, abort/replay, readiness, provision and activation | Complete decomposition of ten transfer kinds and their exact fields/roles, all temporal predicates, every compound state-table branch, private carrier and exporter review, native journey and provider feasibility |
| MLS | Initial profile/suite, group and credential bytes, fresh keys, single initial Commit, actual epoch-1 verification, exporter and ratchet boundary, OOB-only formation | Remaining postactivation sender binding, updates, outbox, generation, closure and recovery (T3); independent engine and cryptographic review |

The seed is not exhaustive even within the T2 scope. Repeated normative statements in different profiles may describe the same semantic obligation. The candidate ID is a stable source-specific review identity, not proof that all entries are distinct atomic behaviors. Before Q2 closure, reconcile aliases, compound conditions and equivalent rules into a reviewed canonical obligation relation, with historical IDs preserved. Family membership and case links are candidate mappings, not adjudicated semantic facts.

## Specific uncovered witness

`CDA-OBL-FP-027`: the F02B URN must resolve the exact adjacent F02A schema without network lookup. No explicit existing case was identified during this targeted mapping. Record NO_CASE_IDENTIFIED; later review a bounded offline resolver witness (correct pinned schema, wrong/missing schema, no external retrieval or fallback). Do not allocate a new CDA case ID without reviewed case changes.

Important partial mappings include signature-parameter ordering, arbitrary signature labels, qualified entropy generation, nonce expiry pruning, 64-key budget persistence, exact UTF-16 JCS ordering, label and origin byte limits, strict formation Ed25519 R/S admission, local checked deadline arithmetic, HPKE recipient resolution and context, replay budget exhaustion, and actual MLS exporter independence. Case links do not establish that all these boundary/negative/race witnesses are already specified or executed.

## Technical gates

The ledger generator validates each shard separately against its own source hashes and preserves the original T1 seed hash. It rejects missing/reordered/duplicate shards, inconsistent source pins, duplicate obligation IDs across shards, wrong wave tags and unresolved source binding candidates. The existing negative mutation checks, exact source spans, reverse-index conservation and output determinism remain in place. The existing publication workflow builds/compares the two full bundles, regenerates and verifies ledger outputs and preserves the private archives.

All 236 actual cases remain NOT_RUN; no case is added, retired or relabeled. Certification NONE. AC-F014 remains OPEN, including complete semantic mapping, independent review and publication rights. Q3/Q4/Q5, SDK implementation, freeze, merge, release, provider deployment and CR-02/CFW13 remain gated. Next planned wave T3 concerns Delivery, Persistence & Lifecycle, while residual T2 semantic dispositions stay explicitly open.
