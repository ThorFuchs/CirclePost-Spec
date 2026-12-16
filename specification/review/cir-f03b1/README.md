# CIR-F03B-1 — Exact encoding and temporal contracts

**Status:** Integrated correction candidate; 3 findings correction-ready, not independently closed. Specification freeze and SDK/runtime admission GATED.  
**Date:** 2026-12-03  
**Input:** `b2b68992efc952092d8d4fcc70760a979e2ad34f` / `7c2162513e2429ace2e7af34b72a4f139da2f9fe`; [F03A review](../cir-f03a/README.md), pinned root draft.18 `48fbd1985b72363482c49d00e0ec1860c587e50c`.  
**Scope:** F03A-01, -02 and -03 only. The materialized draft.19 review edition is corrected in place; prior commits and root draft.18 remain intact. No merge, deployed feature, new endpoint, release or third-party security certification.

## 1. Disposition and normative entry points

| Finding | Integrated candidate correction | Remaining gate |
|---|---|---|
| F03A-01 | CDA-FP-001 §4.1.1 and CDA-MLS-001 §2: exact full TLS MLSMessage (KeyPackage type 5 and Welcome type 3), full byte consumption, exact verified GroupContext TLS, raw group_id/epoch/authenticator, signed byte-digest binding | Independent review and actual MLS codec/engine positives and negatives |
| F03A-02 | CDA-FP-001 §2.3: strict application-layer X25519 canonical u, no normalization, low-order and all-zero rejection by qualified library; strict canonical nonidentity prime-order Ed25519 point/R and S<L; initial three-role signing-key distinctness | Strict-key policy and actual native/independent HPKE/security qualification; no proof of independent secret custody |
| F03A-03 | CDA-FP-001 §3.2.1, §6, CDA-AP-001 §§15–16, CDA-0001 §4 and CDA-RT-001 §5: exact separate clocks, fresh and historical evidence, strict first F<=now<E, 24-hour fixed F/E, terminal receipt+nonce representability and active retry conservation | Review exact zero-tolerance and horizon choice; actual native/serialized-provider time/clock/retirement evidence |

[Corrected formation profile](../cir-f02c/edition/specification/profiles/CDA-FP-001-circle-formation.md) and [machine-readable wire admission semantic index](../cir-f02c/edition/protocol/formation/wire-admission-contract.json) are the entry points. JSON shape libraries and original F02A/B recipes are byte-identical; their synthetic MLS values are not real protocol objects or key-admission evidence. The index maps exact existing fields to conjunctive semantic rules, not an executable cryptographic schema. OpenAPI changes descriptions only; all 12 operations/15 schemas and response status sets conserved.

## 2. Temporal choices made in this wave

Formation wall-clock future tolerance is zero, including first CDA provisioning; HTTP proof created tolerance remains 60 seconds under the unchanged AP-001 §8 predicates, including expires-now<=300. A mismatch fails safely; users may have to synchronize trusted device time or retry when admissible, rather than silently extend a deadline. Fixed HEnd=H+604800, pair monotonic <1800, H<=F<HEnd, E=F+86400, strict fresh expiry equality. Every nested issuance/event time must be no later than its containing fresh transfer issuance; historical admitted records keep their own intervals and never recreate fresh membership. FStart after human expiry may be observed while E is valid. Late observation of already committed active state is not new activation.

For terminal pending formation only, historical receipt/error proof admission ends at E+300 inclusive. An admitted proof may expire at E+600, and its nonce remains through expiry. Require E+601 representable at first admission so the next cleanup-eligible second can be represented. This is a conservative new candidate guard; it does not extend receipt admission or create an active expiry or fixed deletion promise. The materialized SQL design projection conserves the arithmetic (F<=253402213798, E<=253402300198). It is not applied or executed SQL.

The strict first-provision descriptor mismatch/future F is 422 after applicable proof checks and before first allocation; valid elapsed interval 410; unrepresentable required horizon or uncertain authority/time 503. Existing exact active retry remains separate and qualified current proof is required. No changes to AP proof modes, retention, conditional Append, closure or provider opacity.

## 3. Executed local review witness

Run `python check.py > actual.json` in an isolated environment with Python 3.13.5, cryptography 46.0.4 and libsodium 1.0.18 available as lib sodium; compare with [result.json](result.json). Fixed public test seeds only. The committed script and exact output blob IDs match the locally executed bytes:

| Evidence | Blob | SHA-256 |
|---|---|---|
| check.py | e17a8c2f0ea86f8dfd98a22364e095d6a247f10d | e81c82908083d1bf6c498c4d1a8b3a4584ea7ce7fd374bb6b30e15ff3c9f3977 |
| result.json | fa989f2e4f21fe5f9b4548375baf99850f6eae7b | f9941cb5ae860dd74c3599886f8aebff9d5514ea3340fe330b9731b7f8933c64 |

| Witness group | Result | Scope |
|---|---:|---|
| Key/crypto primitives | 26/26 | X25519 real library DH alias and rejection, low-order examples, field bounds, Ed25519 real signatures and point/scalar negatives, public-key role equality; not independent native library/HPKE qualification |
| Binary boundary | 11/11 | Exact SHA-256 preimage discrimination and synthetic verified-adapter metadata model; intentionally invalid synthetic MLS payloads; NOT a real parser or engine test |
| Time predicates | 40/40 | Model boundaries, strict future/expiry, historical inner times, calendar guard, monotonic pair and HTTP proof predicates, modeled retry eligibility |
| Total | 77/77 | Expected review observations, including expected rejections |

The model is a deliberately bounded subset of the spec; fresh transfer helper does not implement every phase-specific equality, nested graph, clock or persistent-state rule. A test of declared adapter output is not proof of actual complete MLS parsing. No crypto certification or product PASS follows. The actual engine, HPKE, native, provider, SQL, full schema validation, CI and publication build remain NOT_RUN in this wave.

## 4. Conservation and next gate

Ten existing case expectations are refined; 21 unique existing cases are revised relative to original draft.18 across F02C/F03B-1. 236 actual case IDs, 5 retired IDs, 30 historical suite identities, 28 FORM and 32 CFW remain conserved and actual cases NOT_RUN. The original F03A findings ledger is untouched; [dispositions.json](dispositions.json) records the current correction candidate overlay (3 correction-ready, 9 untouched OPEN, zero independently closed). The [integration receipt](../cir-f02c/edition/INTEGRATION-RECEIPT.json) updates candidate inventory while preserving prior lineage.

The decisions to use zero future-issued tolerance for formation/first provision, the strict formation R/point/key policy and E+601 representability guard are engineering review choices, not previously explicit owner-ratified details. They require independent security/contract review. No claims of secure complete implementation, universal key-identity equivalence elimination or actual operational availability.

Next: CIR-F03B-2, findings 04–07 and 09 (abandonment, activation rendezvous, advisory abort, offer selection/supersession, retries). In particular this wave does not resolve the overlapping abandonment table, custody of possibly active credentials, phase-authorized abort or high-water race. F03B-3/4 and CR-02 remain separately gated. No freeze.

References reviewed: [RFC 9420 §6, §8.7](https://www.rfc-editor.org/rfc/rfc9420.html), [RFC 7748 §§5,7](https://www.rfc-editor.org/rfc/rfc7748.html), [RFC 9180 §7.1.4](https://www.rfc-editor.org/rfc/rfc9180.html), [RFC 8032 §5.1.7](https://www.rfc-editor.org/rfc/rfc8032.html). Circle admission is intentionally stricter than raw primitive input handling; no modification to the RFC algorithms.
