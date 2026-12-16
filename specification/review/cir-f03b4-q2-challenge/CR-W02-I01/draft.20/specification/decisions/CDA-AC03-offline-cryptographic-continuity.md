# CDA-AC03 — Offline and cryptographic continuity

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-AC03-offline-cryptographic-continuity.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Candidate decision for owner and independent review; not sealed.  
**Date:** 2026-12-02  
**Scope:** AC-F005 and AC-F006.

## Decision

Choose mandatory conditional Append (signed atHead and MLS authenticated_data predecessor) over retaining multiple old epochs or automatic retransformation of uncertain ciphertext. Change required draft behavior before first V1 release; no compatibility with older unconditional drafts. Preserve 12 operations, 15 schemas, RFC 9421 signed-component set, provider opacity, retention (the original fixed 90-day choice is superseded by CR-W02-P02 configured R), local ownership and fixed roster. A conforming Provider serializes exact predecessor comparison with commit, after retained retry and freshness classification and before new-message quota. A conforming client syncs first, durably stages exact ciphertext and burned generation, and only releases a losing attempt after verified different peer record at its unique successor slot. A conflict response is not enough; gap/invalid/contradictory evidence blocks. Local offline authoring remains possible for as long as local data exists; sending and reconciliation remain conditional. Strict no stale/future skip; no previous-epoch cache, rollback or retargeting. MLS RFC 9420 §§9.2,14,15.3 permit bounded unconsumed key retention but require consumed-secret deletion and prompt fork disposal; RFC 9750 §5.2 describes common-order coordination. We choose stricter deterministic position policy rather than prolonging old secret retention. This does not make an equivocating Provider honest, guarantee delivery, or eliminate current-local-state exposure while offline.

Require strictly validated, fresh, canonical Ed25519 authorization public keys, unique across all Members and lifetime key records of one Circle; exact pending retry excepted. Immutable key identity/material, no early deletion, no global key directory. Provider cannot compare MLS keys or enforce cross-Circle uniqueness. Client custody and actual cryptographic point validation are separate gates.

## Alternatives and costs

Bounded previous-epoch receive-only cache could recover some late ciphertext but extends unconsumed secret exposure and has finite duration/engine limits; rejected as default. Unconditional log with automatic re-encryption risks duplicates after lost replies; rejected. Per-epoch Provider knowledge conflicts with opacity; rejected. Conditional append introduces contention for every record, additional synchronization and a signed mandatory query; fairness and throughput not guaranteed. Local durable intent and bounded scheduling preserve information, not guaranteed network service. Sender must bound generation gaps including burned attempts. Review these substantive choices before freeze. No physical erasure, absolute security, native implementation, live qualification, merge or deployment claim.

References: https://www.rfc-editor.org/rfc/rfc9420.html ; https://www.rfc-editor.org/rfc/inline-errata/rfc9420.html ; https://www.rfc-editor.org/rfc/rfc9750.html ; https://www.rfc-editor.org/rfc/rfc8032.html .
