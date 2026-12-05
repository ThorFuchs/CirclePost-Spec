# CR-W04 — Key rotation consistency: author decision packet

Date: 2026-12-05. Input SCR14 common review baseline 7347b56936b9cdb1ce659cc2d55d05d6521e6974; current draft.20 source subtree d9a0e10e742a61c95f75fd032419871bef768380. Findings MCR-IR01-002 and IR02-MC-002 preserved at track-a-codex/IR-01.md and IR-02.md. C03.3A admitted separately. No independent review closure.

## W04-P01 — Correct expired-rotation advice

MCR-IR01-002 substantiated. KL §§1, 3.3, 8 prohibit reuse of lifetime key IDs/material; the 410 error catalogue currently says only "Start a new rotation with a new keyID". SCR-F020 repairs the separate 409 conflict advice, not this row. This is incomplete advice, not missing uniqueness semantics.

Proposed exact replacement advice in ERROR-CODES.md for cda.authorization_key_rotation_expired:
"An eligible new rotation requires the current authorized key, a fresh never-used keyID and a fresh independent qualified Ed25519 key pair, subject to pending-rotation and lifetime-budget rules. Do not reuse expired key material; if current authority is unavailable or the budget is exhausted, use the existing fresh-Circle rule in CDA-KL-001."

Proposed KL §3.3 final bullet: "the Member MAY begin another rotation using the current active key with a fresh never-before-used keyID and fresh independent qualified key pair, subject to the lifetime budget and §3.1." No new recovery path, deadline, key budget or wire field.

## W04-P02 — Deterministic overlapping-invalidity ordering

IR02-MC-002 substantiated: KL §3.1 conflict check and §8 semantic key validation leave reused ID + invalid public point ambiguous. Proposed exact order, preserving AP §§15–16:
1. bounded canonical ingress, exact proof and body digest; current scope, time and lifecycle, replay and lane admission, then recheck in operation cut. No key-state/rotation diagnostics before authorization.
2. Strict control JSON representation (UTF-8, no BOM, decoded duplicate names, scalar, depth/count/numeric limits); malformed JSON -> generic 400. Closed object shape/types and algorithm as specified; invalid public key encoding or invalid public point -> 422 cda.semantic_error. Strict point validation MUST precede inspection of same-ID/reuse/pending/budget diagnostics. No state-specific detail in 422.
3. For valid canonical key material, exact still-pending same Member/newKeyID/public-key retry returns original pending result/expiry, no new record. Otherwise reused ID within membership OR previously recorded public material anywhere in this Circle -> 409 cda.authorization_key_rotation_conflict.
4. Different fresh ID/material while a pending rotation exists -> 409 cda.authorization_key_rotation_pending.
5. Lifetime 64-record budget -> 409 cda.key_budget_exhausted for genuinely new registration; then representable deadline and atomic insert. Known state/time/physical uncertainty follows existing generic 503 precedence. No new status or lookup authority.

Compare alternative reuse-first (simple lookup before validation but returns a state-dependent diagnostic on invalid key material and conflicts with a uniform semantic-error rule). Recommend validity-first: minimal deterministic composition, bounded actual point validation after proof admission, no new wire contract. Even if both invalidity and reuse apply, 422; never classify malformed/invalid material as an exact retry. Closure and key inactivity still precede these diagnostics. Exact expired confirmation is separate historical error proof with fresh nonce and control lane; no resurrection or deadline renewal. An admitted pending-confirm class that expires before operation cannot silently convert to historical error class; 403 member_not_authorized, fresh eligible proof can receive 410. This follows AP §15 already; not a new W04 choice.

### Required coordinated successor edits after explicit owner ratification

KL §§3.1/3.3/8, error catalogue 410/422/409 advice and overlap clarification, A018/A021/C006 and relevant case manifest/traceability expectations plus independent source review. No new response pair or schema needed. Preserve original case IDs, previous source tree and evidence migrations. All 236 actual cases NOT_RUN. Draft.20 and root historical normative authority unchanged by this packet. Preserve W04 findings until exact successor integration and independent dispositions. C03.3B may exercise this proposed order locally as a candidate, but cannot be admitted as a final normative rotation contract before W04 owner decision and coordinated source/fixture/case binding.
