# CDA-D07 — Native Push token protection and adapter isolation

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D07-push-token-protection.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review, not sealed.  
**Date:** 2026-12-01  
**Contract:** [CDA-PT-001](../profiles/CDA-PT-001-push-token-protection.md)

## Product constraints

Push is an optional, content-free hint. No global identity, token directory, cross-Circle correlation index, server-side application data, or dependency of durable delivery on Push. Keep the existing one-current-subscription-per-Member budget and terminal Circle closure.

## Candidate detail decisions

- Use standard HKDF-SHA-256/AES-256-GCM with dedicated independent versioned deployment roots, fresh per-envelope random salt and IV, authenticated exact scope and fixed 4159-byte protected record. Randomized equal-token storage and fixed padding hide token equality/length from a store-only observer without roots, not live Provider/native platform metadata correlation.
- Canonical random 128-bit subscription ID and internal generation; positive capability declares cda-push-token-v1. No token echo/read, no deterministic token fingerprint, no plaintext/token-bearing durable queue or raw logs. Pinned app/environment/project audience is trusted deployment configuration, never caller input.
- Current write version plus at most one decrypt-only predecessor; proposed maximum 90-day routine write-key rotation, CAS rewrap preserving generation. Disable compromised/lost versions and affected optional subscriptions, re-register if needed; no physical/cryptographic erasure claim. OI-12 governs offline backup/restore.
- Every PUT fresh generation, last committed update wins; stale invalidation cannot delete newer generation, stale rewrap cannot overwrite/recreate. Pre-closure admitted native events may arrive later. Adapter only gets destination token, mode, fixed event and its own static credentials; normalized outcomes only. Actual platform mode/error mapping and native delivery qualification remain OI-08.
- No new API routes, no live secrets or deployment. Core Pull/Append unaffected by optional Push failure.

These are proposed engineering defaults, not separately approved product choices or a production security guarantee. Review the cryptographic envelope, operational rotation cadence, native mapping and backup boundaries. Qualify actual provider/secret/adapter/logging infrastructure before advertising Push.
