# CirclePost Error Code Catalogue

**Draft 0.1.0-draft.23 · Stable machine-readable Problem Details codes**

All errors use RFC 9457 Problem Details with media type application/problem+json. The HTTP status is authoritative for generic HTTP handling; the CirclePost code identifies the protocol-specific condition.

| HTTP | CirclePost code | Meaning | Client behavior |
|---|---|---|---|
| 400 | circlepost.invalid_request | Malformed request or invalid parameter (including malformed or too-far-future MessageID) | Correct request; do not retry unchanged |
| 400 | circlepost.cursor_ahead | Cursor is greater than the current log head | Reconcile local cursor; do not silently clamp |
| 401 | circlepost.authentication_required | Required proof is absent | Obtain/restore Circle-scoped credential |
| 401 | circlepost.authentication_failed | Proof is malformed, partial, unknown-scope or does not verify with the exact Circle-local Ed25519 key; uniform body for all | Stop retry loop; investigate credential/state |
| 401 | circlepost.signature_expired | HTTP signature is outside the accepted time window | Create a fresh signature; check clock and profile limits |
| 401 | circlepost.nonce_replayed | The HTTP signature nonce was already accepted | Do not replay the same signed request; create a fresh nonce |
| 401 | circlepost.authorization_key_unknown | Reserved legacy diagnostic; MUST NOT be emitted | Handle as generic invalid proof if encountered in an older draft |
| 403 | circlepost.authorization_key_inactive | The resolved authorization key is not active | Use only an eligible current-key rotation or fresh Circle under CP-KL-001; CR-02 lost-key reattachment is excluded |
| 403 | circlepost.member_not_authorized | Authenticated Member is not allowed to perform this operation | Do not retry without a valid authorization change |
| 403 | circlepost.admission_required | Optional CP-CA-001: the admission token for a first provision or gated activation is missing, malformed, invalid or spent; uniform for all | Discard that token; retry once with a fresh token only if the operation certainly did not take effect; otherwise report admission rejected |
| 403 | circlepost.admission_rejected | Optional CP-CA-001: issuance evidence (attestation, assertion or enrollment token), key, attester, issuedAt window or request freshness was rejected; no detail | Do not retry unchanged; report to the user or operator |
| 404 | circlepost.resource_not_found | Circle or resource is unknown, intentionally undiscoverable, the former Welcome or reserved receipt/cursor path is unassigned in V1, or closed-resource ordinary access has expired | Treat as unavailable; never fall back to service-assisted bootstrap; a lost Leave response alone does not establish departure |
| 409 | circlepost.circle_conflict | The FormationID already has a current record with different provisioning content | Do not overwrite; enter sticky safety halt and start a fresh formation (new FormationID) |
| 409 | circlepost.roster_commitment_conflict | Member confirmed a different roster commitment | Enter sticky safety halt; do not adopt replacement context; reconcile or explicitly restart with a fresh formation under CP-FP-001 |
| 409 | circlepost.message_id_conflict | Same retained sender-scoped MessageID was reused with different bytes or predecessor | Stop and reconcile; never retarget a prepared record |
| 409 | circlepost.head_changed | Absent fresh MessageID names a predecessor below the current head; no append | Pull and durably verify exact successor-slot evidence before preparing another attempt; no blind retry with a changed predecessor |
| 409 | circlepost.authorization_key_rotation_pending | This Circle membership already has a pending key rotation | Complete or allow the existing rotation to expire |
| 409 | circlepost.key_budget_exhausted | Lifetime key-record budget reached; a new registration would exceed it | Keep current key; form new Circle if rotation needed; do not retry indefinitely |
| 409 | circlepost.push_subscription_limit | A different active Push subscription already exists for this Member | Update the existing ID or unregister it before creating another |
| 422 | circlepost.push_configuration_unsupported | Requested platform or mode is not advertised for this Push deployment | Use an advertised platform/mode or Pull only |
| 409 | circlepost.authorization_key_rotation_conflict | Used membership keyID or previously recorded Circle-local authorization public key | Only after the bounded JSON and public-key validation in CP-KL-001 §3.1, for 409 circlepost.authorization_key_rotation_conflict the catalogue MUST distinguish a genuinely new registration using an already used keyID within the membership or an already recorded authorization public key within the Circle (any Member or lifetime key state) from the exact still-pending same-member/keyID/public-key retry permitted by CP-KL-001. A client MUST NOT resolve a conflict by merely relabeling reused key material, overwrite a record, or infer the identity or state of the conflicting key. Reconcile under current authorization and existing pending-rotation and lifetime-budget rules; if an eligible new rotation is chosen, use a fresh never-used keyID and fresh independent qualified Ed25519 key pair. No new recovery path or status code. |
| 410 | circlepost.authorization_key_rotation_expired | Pending replacement key expired before confirmation | An eligible new rotation requires the current authorized key, a fresh never-used keyID and a fresh independent qualified Ed25519 key pair, subject to pending-rotation and lifetime-budget rules. Do not reuse expired key material; if current authority is unavailable or the budget is exhausted, use the existing fresh-Circle rule in CP-KL-001. |
| 409 | circlepost.formation_already_active | Formation abort is no longer permitted for the exact matched active commitment | ActiveReported only; retain local stop/custody; validate authorized ordinary access before an explicit Leave if requested (CP-FP-001 §§5.5, 6.3) |
| 410 | circlepost.formation_aborted | Matching formation terminated by abort | Reconcile the eligible exact terminal proof and apply CP-FP-001 §5.5 custody/non-reuse rules; restart only as a fresh Circle |
| 410 | circlepost.formation_expired | Signed formation deadline reached | Distinguish first-provision expiry (no remote-history proof) from an eligible matching terminal result; retain unresolved custody under CP-FP-001 §§5.5, 6.2.1, 6.3; no reuse |
| 410 | circlepost.message_id_expired | No retained matching Append exists and its MessageID first-admission window has ended | Stop automatic retries; reconcile retained Pull/local state. Alone this is no proof of nonacceptance; together with an unchanged head it can release the attempt under CP-MLS-001 §9. Never silently replace the ID |
| 410 | circlepost.cursor_expired | Requested log range is no longer retained | Treat history as incomplete; do not silently continue MLS state |
| 410 | circlepost.circle_closed | Authenticated remaining reader requested an operation disallowed after ordinary closure, including Append/rotation retry | Stop write/rotation/Push retries; reconcile retained history via Pull or form a new Circle |
| 413 | circlepost.payload_too_large | Message exceeds advertised maximum | Check the advertised limit before preparing a record and reduce the payload then. For an already prepared Append a 413 does not change or release the attempt: keep its bytes, MessageID and predecessor and resolve it only under CP-MLS-001 §9 |
| 414 | circlepost.invalid_request | Original request target exceeds bounded ingress | Correct request |
| 431 | circlepost.invalid_request | Original header occurrences exceed bounded ingress | Correct request |
| 415 | circlepost.unsupported_media_type | Content-Type is unsupported | Use the media type defined by CirclePost |
| 422 | circlepost.semantic_error | Request shape is valid but violates a protocol invariant | Correct semantic content; do not retry unchanged. For key registration after applicable proof admission and current eligibility recheck, invalid public-key encoding or point takes precedence over key reuse, pending rotation and lifetime budget diagnostics (CP-KL-001 §3.1). |
| 429 | circlepost.rate_limited | Per-Member proof-admission lane or daily new-append allowance exhausted | Respect Retry-After; use fresh signature/nonce and original MessageID on eligible retry |
| 429 | circlepost.circle_capacity | New Append would exceed retained row or raw-payload byte budget | Respect Retry-After; never replace the MessageID automatically or assume delivery. If Retry-After exceeds the first-admission window, the attempt is resolved only under CP-MLS-001 §9 |
| 501 | circlepost.feature_unavailable | Optional capability is not implemented | Use the Core Pull path or another Delivery Service |
| 503 | circlepost.delivery_service_unavailable | Delivery Service unavailable, recovery scope quarantined, unable to reserve capacity, or optional Push protection unavailable for this operation (Core remains independent) | Respect Retry-After if supplied; bounded backoff; persistent exhaustion of the live-Circle ceiling may require Delivery Service operator action |

## Delivery Service implementation diagnostic

The reference route model of the design suites, and fail-closed implementation scaffolds, MAY use a non-registry code such as circlepost.reference_model_incomplete while they intentionally reject all CirclePost operations. Such a code is not a CirclePost conformance code and MUST NOT be returned by a Delivery Service claiming CirclePost Core conformance.

## Problem response requirements

A Problem response MUST include type, title, status and code. It SHOULD include requestID and safe diagnostic detail. It MUST NOT expose private keys, MLS secrets, raw authorization proofs or sensitive membership details.


Every /v1 response MUST carry Cache-Control: no-store. Every CirclePost 401 MUST carry fixed WWW-Authenticate: CirclePost-Signature realm="circlepost-v1" (private scheme; no registration claim). Missing all required proof fields is authentication_required; partial/invalid/unknown-scope proof is authentication_failed. Verified expiry and eligible nonce replay have their own codes. After metadata retirement do not distinguish a retired scope from an unknown scope. See CP-AP-001 sections 13–16 for precedence.

Uncertainty in required current state, current execution or trusted time yields generic 503 under the applicable proof/non-disclosure ordering. No exposed internal operational details. Unsupported native target contract is not permission to fall back; optional-only Push errors do not modify Core outcomes.

The exact status/code allowlist per assigned operation and the bounded generic ingress are defined in conformance/wire-contract.json. Problem fields and byte limits follow CP-0001 Appendix G; unknown code or response shape is not proof of mutation/nonmutation. The reserved diagnostic code remains forbidden. The wire contract defines no additional public resource.
