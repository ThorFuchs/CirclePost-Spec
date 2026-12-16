# I01-C03.3C — Formation and activation

Status: AUTHORIZED / STARTED under final C03.3B admission. Exact isolated Draft.20 W04-R1 source 5f152fe7ee83fd8ea792842f41aec07d5f9963ad; historical draft.19/SCR14 and pre-W04 draft.20 remain immutable by commit identity. No new normative change inferred.

Use one native DeliveryStore, one immutable roster/descriptor, existing two-cut exact request/nonce/lane pipeline, and existing tables. The Provider never attests human trust, G03, MLS secrets, local QR/HPKE or readiness; it only authenticates scoped initial keys and exact formation commitments.

## Increment C03.3C.1 — Existing admitted pending formation
- Initially test a synthetic already-reserved immutable pending roster. Never treat a seeded fixture, local absent row or tombstone as namespace authority.
- Exact signed JCS activation and abort bodies, initial/current-key classes, one durable confirmation per Member, 202 pending and 200 active. Last unique confirmation + all initial member/key transitions + active outcome in one native transaction. No normal access while pending. Reconcile pending E expiry before class selection at qualified cuts; E strict. Abort/expiry close irreversibly, revoke initial keys, retain only exact scoped historical terminal proof through E+300 inclusive and outstanding nonce custody. No ordinary closure receipt or log entry.
- Recheck authorization class at both cuts; no silent conversion to active retry or historical error/receipt. Matching active abort error is 409, mismatch commitment error. Exact active initial-key retries after E do not re-open or renew formation.
- No first provisioning, submitted-body-key fallback, namespace allocation or server Welcome. Tests use actual signed requests in local workerd against synthetic initial admitted roster and qualified time. Actual formation/interop NOT_RUN.

## Increment C03.3C.2 — Existing provision retry and local descriptor validation
- Strict full flattened JCS D/C/R representation, strict Ed25519 points and unique ASCII roster, recompute outer R; exact existing initial creator key and byte-identical descriptor retry. No body-key fallback for existing IDs. Separate semantic deadline/role/error precedence, no new state from retry. First-provision local preparation must not create namespace authority.
- Confirm explicit terminal provision retry and canonical descriptor/key matching; qualification and source reconciliation.

## Increment C03.4 — Authoritative namespace and initial provision
- Qualified raw trusted ingress, no unauthenticated allocation, proven never-reserved CircleID, current compatible origin and bounded namespace custody, initial provision proof + reservation and local state in one qualified transaction or fail-closed protocol. Not implied by C03.3C.1 or C03.3C.2.
- Preserve permanent non-reuse and unresolved reservation custody; no recovery, no external per-operation authority. If provider ingress cannot meet exact raw facts, remain fail closed.

Existing C04/I01-D, W01/W03/W05–08 and independent review gates remain separate. CR-02/CFW13 blocked; no freeze, deployment or actual case promotion.
