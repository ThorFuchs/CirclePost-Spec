# CDA-BR-001 — Controlled best-effort incident handling

**Status:** draft.20 successor review candidate implementing ratified CR-W02-P01/P02. Not a qualification or freeze.
**Input:** draft.19 and CR-W02-OWNER-DECISION.md, commit 7145d8e9bb1d056d956bf5dd93d45c118844153e.

## 1. Scope and trust boundary

The Provider is a bounded opaque delivery service. Application history and MLS state belong to endpoints. No guaranteed RPO, RTO, uptime, endpoint delivery, physical erasure or recovery of lost transport history is asserted. The initial reference deployment MUST NOT invoke historical production restore/PITR, maintain application-owned historical Circle backups or implement automatic same-Circle recovery or transparent provider failover. Platform-managed current-state durability, ordinary restart and residual copies are distinct.

The deployment MUST qualify one current authoritative transactional Circle state, trustworthy time, isolation, atomicity and ordinary recovery, including controls on privileged restore, deployment and stale execution. Within this trusted-platform fault model, known or suspected rollback, corrupted storage, uncertain continuity or unqualified time MUST fail closed. Arbitrary malicious or undetected rollback of the entire trusted storage/administration domain is not independently detectable by this profile. Native transactions and same-domain markers do not establish protection against that fault. MLS content authentication does not restore lost Provider authorization or establish universal log consistency.

## 2. Normal operations

All protected operations MUST use qualified current state and the existing authentication, lifecycle, replay, time and resource gates. Preserve separate durable proof admission where required by CDA-AP-001/RL-001; later operation failure does not refund an admitted proof. Serialize authorization/lifecycle/time rechecks, retention, conditional Append, counters, immutable receipts and protected read snapshots with the applicable transaction boundary. Only acknowledge accepted writes after durable commit. Preserve exact retry semantics after a lost response. The absence of a response is not evidence that no commit occurred.

The deployment MUST prevent unqualified stale executions from making new state changes or authorizing new protected outputs or native dispatch effects. A previously authorized in-flight snapshot or hint may arrive later under existing rules; a stale cached check is not a new authorization. Use a qualified compatible-origin rollout, drain or revoke obsolete executions as necessary, and verify actual storage and publication boundaries. No custom independently durable per-operation external current-cut ticket, complete cross-store commitment or finalization protocol is required in this initial fault model.

## 3. Retention and capacity

Apply the stable advertised time-based retention R from CDA-RT-001, exact logical expiry, original deadlines and prefix-only floor advancement. No early quota eviction or deadline reset. Admit new work only if the qualified configured envelope and actual resource policy can honor accepted data. Use bounded namespace admission and non-reuse; full payload-capacity reservation for each empty Circle is not inherently required. A logical or physical storage failure MUST NOT fabricate an acceptance or permit unsafe state reuse.

Perform idempotent deadline reconciliation before protected access and schedule the earliest relevant deadline and a cleanup checkpoint no later than 24 hours while operational. Alarm retries/duplicates are idempotent; recheck current execution and trustworthy time. Alarms are triggers, not authorization or proof of time. Expired bytes MUST NOT be returned while awaiting cleanup. Document physical storage classes, residual copies, provider-managed replicas/PITR, deletion limits, privilege and secret custody; no assumed physical deletion deadline. Never persist plaintext native tokens, MLS secrets or raw payload diagnostics.

## 4. Incident handling

Known or suspected loss, uncertain committed state, clock regression, corrupted storage or incompatible execution MUST deny affected protected service with generic 503 under CDA-AP-001 nondisclosure ordering. No new protected snapshot, nonce admission, mutation, dispatch or success receipt from uncertain state. If the affected scope cannot be safely determined, stop the namespace. No timeout or operator override permits serving uncertain data.

Resume ordinary service only when qualified current authoritative state, trustworthy time and compatible execution are established; do not reconstruct an older cut. A client timeout alone does not establish a storage incident. If safe cleanup is possible while service is stopped, require qualified current state, execution, time and lifecycle/non-reuse checks; otherwise isolate and report the deviation without false retention or erasure claims. Never reopen as a consequence of cleanup.

On irrecoverable Circle loss, abandon the old transport operationally, preserve non-reuse and required custody facts where authoritative, and report unavailability/loss without fabricating a Leave or remote receipt. If namespace continuity is lost, stop the old namespace and use a distinct fresh canonical HTTPS origin/namespace for fresh formations. Do not reset the old namespace or reuse its identities. Disable/drain obsolete operator-controlled deployments. An inaccessible or malicious remote provider cannot be assumed stopped. No ordinary early eviction is justified by this incident policy.

## 5. Endpoint recovery

A user MAY explicitly form a fresh independent Circle with fresh identifiers, keys and MLS group. Applications may exchange selected available local information again under their existing domain semantics, provenance and consent. No automatic history re-disclosure, guaranteed completeness, imported old MLS state, ciphertext, MessageID, sequence or receipt, provider-visible successor relation, or server resync API. A lost transport is not proof of remote departure. CR-02/CFW13 remains separately excluded.

## 6. Qualification

Before private service, demonstrate actual authorized build/configuration, current-state durability, transaction and output boundaries, clock assurance, restore/admin privilege controls, compatible rollout, obsolete execution handling, bounded storage/namespace admission, logical expiry and alarms. Use isolated synthetic fault witnesses for ordinary restart, lost acknowledgments, rollback of uncommitted operations, stale instances, known historical-state incidents, namespace loss, non-reuse and safe new formation. Qualify optional native Push effects separately; Core-only may omit Push. No destructive tests against production or real user data. Report residual fault limits and actual evidence explicitly. A design smoke or emulator result is not actual Provider conformance. Future historical same-Circle recovery is outside this initial profile and requires a separately approved architecture and evidence contract.
