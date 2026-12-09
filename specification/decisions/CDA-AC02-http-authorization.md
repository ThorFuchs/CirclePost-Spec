# CDA-AC02 — HTTP and authorization formalization

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-AC02-http-authorization.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Candidate decision for owner and independent review; not sealed.  
**Date:** 2026-12-02  
**Scope:** AC-F001–F004 and AC-F007; CDA-AP-001 sections 13–16.

Keep RFC 9421 proof components and Ed25519, fixed roster, retention (the original fixed 90-day choice is superseded by CR-W02-P02 configured R), local ownership and 12 operations. Add explicit cache bypass and no-store for all CDA responses and clients, fixed private CDA-Signature realm="cda-v1" challenge (not registered, RFC 9110 registration remains a publication gate), canonical raw origin-form ingress and exact query grammar. No normalized-path authorization, cookies, bearer fallback, redirect, conditional or range requests. Unknown or unverifiable proofs use uniform 401 authentication_failed, including pruned historical scope; missing all required proof fields uses authentication_required. Verified scoped proofs alone may obtain time/lifecycle-specific denials. Eligible proof and in-transaction time revalidation precede replay and quota admission; operation rechecks independently, spent nonce/lane retained. Exact expired rotation proof may only return historical 410 while active. Existing Leave and formation receipt windows remain. These proposed details are narrower HTTP behavior, not additional owner approvals. Real edge preservation, challenge interoperability, cache proxy, timing, actual authenticated state and distributed admission/recovery remain NOT_RUN. No deployment, merge or registry claim.

References: https://www.rfc-editor.org/rfc/rfc9110.html ; https://www.rfc-editor.org/rfc/rfc9111.html ; https://www.rfc-editor.org/rfc/rfc9421.html ; https://www.iana.org/assignments/http-authschemes/ . Reviewed 2026-12-02.

Amended by [CDA-D14](CDA-D14-edge-ingress-without-gateway.md) (accepted 2026-12-09): the raw-before-normalization ingress requirement is replaced by verifier-view ingress; no mandatory raw-aware gateway.
