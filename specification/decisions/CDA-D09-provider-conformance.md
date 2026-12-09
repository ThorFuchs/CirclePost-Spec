# CDA-D09 — Unified conformance evidence

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D09-provider-conformance.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review, not sealed.  
**Date:** 2026-12-02  
**Contract:** [CDA-CF-001](../profiles/CDA-CF-001-provider-conformance.md)

The owner-approved direction is a unified, reproducible cross-provider test inventory and PASS/FAIL/NOT_RUN result format. Preserve every catalogue ID, separate Core and optional Push and the explicit client/MLS gates, reuse existing fixtures and design witnesses, and never infer real provider behavior from model execution.

The candidate runner executes the existing design suite and harness self-tests, captures exact input hashes and a report, and offers opt-in bounded portable HTTP discovery and synthetic sandbox lifecycle probes. Only explicitly implemented observable case assertions may produce Provider case PASS; incomplete, instrumented, native and independent-review cases remain NOT_RUN. No automatic certification or evidence promotion from manually supplied report data. No production endpoint, test-control route, credential or deployment is created. Full live case adapters and independent qualification remain future gates.

The new report format, principal evidence classifications, sandbox execution limit and fail-closed gate aggregation are implementation choices for review. The previous Core capability fixture version drift is corrected; wire operations and security/retention contracts are unchanged.
