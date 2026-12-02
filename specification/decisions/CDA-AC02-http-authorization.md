# CDA-AC02 — HTTP and authorization formalization

**Status:** Candidate decision for owner and independent review; not sealed.  
**Date:** 2026-12-02  
**Scope:** AC-F001–F004 and AC-F007; CDA-AP-001 sections 13–16.

Keep RFC 9421 proof components and Ed25519, fixed roster, 90-day retention, local ownership and 12 operations. Add explicit cache bypass and no-store for all CDA responses and clients, fixed private CDA-Signature realm="cda-v1" challenge (not registered, RFC 9110 registration remains a publication gate), canonical raw origin-form ingress and exact query grammar. No normalized-path authorization, cookies, bearer fallback, redirect, conditional or range requests. Unknown or unverifiable proofs use uniform 401 authentication_failed, including pruned historical scope; missing all required proof fields uses authentication_required. Verified scoped proofs alone may obtain time/lifecycle-specific denials. Eligible proof and in-transaction time revalidation precede replay and quota admission; operation rechecks independently, spent nonce/lane retained. Exact expired rotation proof may only return historical 410 while active. Existing Leave and formation receipt windows remain. These proposed details are narrower HTTP behavior, not additional owner approvals. Real edge preservation, challenge interoperability, cache proxy, timing, actual authenticated state and distributed admission/recovery remain NOT_RUN. No deployment, merge or registry claim.

References: https://www.rfc-editor.org/rfc/rfc9110.html ; https://www.rfc-editor.org/rfc/rfc9111.html ; https://www.rfc-editor.org/rfc/rfc9421.html ; https://www.iana.org/assignments/http-authschemes/ . Reviewed 2026-12-02.
