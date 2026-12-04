# Q2-SCR-09 — Push Token Protection & Native Push Modes

**Status:** bounded author semantic review and structural projection candidate; independent acceptance, actual execution and Q2 closure open.
**Input:** bcc00e276a09f12148e550b5b813a736b47a0a78 / 41080ae6fd4e1a8fd3f75b1b44d9be527301d84b (qualified SCR08).

## 1. Owner ratification

[Owner decision](../../../specification/review/cir-f03b4-q2-scr08/OWNER-RATIFICATION.json) preserves exact SCR-F015 wording and witness plans. The approved text is appended verbatim to BR section 5; narrow cross-references in sections 3 and 7.2 distinguish administrative reconciliation from ordinary service and preserve the independent authority/finalization gate. The prior source bytes and report views are reconstructed; all 949 original obligation records and 236 case identities/expectations remain unchanged. No wire or runtime change.

## 2. Bounded PT/PM review

[Policy](scr09-dispositions.json) covers all 29 PT and 57 PM nonblank lines, 186 existing source-specific candidate records and all 40 REQ-PUSH/REQ-PUSH-MODES case adequacy reviews. Shared line rationale is not independent atomic semantic acceptance. The profiles cover scoped subscription admission, envelope and AAD, root policy, generation/CAS, optional versus shared authority failure, dispatch and typed invalidation, fixed native mappings, registered targets, opt-in and bounded local Pull reconciliation. Native platform, credentials, actual isolation and device execution remain unqualified.

223 additional selected structural projection leaves bind the two Push operations and PushSubscription schema to exact wire/OpenAPI bytes. Synthetic APNs/FCM payload fixtures and envelope shape are separately checked; no new fixture leaves counted. JSON lexical bounds do not prove exact UTF-8 byte handling, cryptography, native provenance, current-cut authority, or platform delivery.

## 3. SCR-F016 — native target validation cut

PT section 1 defines opaque bounded token admission, PT section 6 requires canonical APNs hex before path construction, PM section 6 defines client-native target provenance. Clarify APNs malformed syntax denial before replacing a stored subscription while retaining dispatch validation, and distinguish syntactic validation from actual FCM-registered FID provenance. No native test send or fallback. Proposal only, not a normative edit or executed witness. Preserve existing proof, capability and error order.

## 4. Closure boundary

No new case ID, canonical semantic count, or independent acceptance. All 236 actual cases and 19 external probes NOT_RUN; certification NONE. Independent semantic acceptance and AC-F014 OPEN, CR-02/CFW13 blocked. No freeze, merge, SDK implementation, provider enablement, release or deployment. Next after F016 owner disposition: select the next uncovered formation/MLS tranche.
