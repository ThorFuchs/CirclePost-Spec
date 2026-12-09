# CDA-D10 — Circle MLS interoperability profile

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D10-circle-mls-profile.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review, not sealed  
**Date:** 2026-12-02  
**Contract:** [CDA-MLS-001](../profiles/CDA-MLS-001-circle-mls-profile.md)

Preserve owner-directed intentional asynchronous fixed-human-roster formation and direct initiator trust, local data ownership, terminal closure and opaque provider. Choose the mandatory-to-implement RFC 9420 MLS 1.0 suite 0x0001, BasicCredential raw MemberID and independently generated MLS signing keys. No change to CDA routes or server payload inspection.

Review candidate details: exact private-message framing and authenticated_data binding to already known transport scope/MessageID; 24-hour maximum single-use KeyPackage lifetime; initial Add Commit with path and embedded tree, post-formation only empty-proposal self-update Commit with fresh path and unchanged roster/signature keys. Resolve concurrent updates by first verified admissible Commit in common log order; stage own Commit until exact ordered echo, never merge on receipt. Durable sender state/outbox before network, exact byte retries, atomic verified integration/cursor. Strict current epoch, explicit unverified stale rejection/incomplete history, future/gap/invalid current blocks. Zero prior epoch/skipped-key cache, 1024 forward-step and 4096 per-lane generation limits, opportunistic seven-day contribution recommendation. These bounded defaults and the possible loss of late old-epoch applications are engineering trade-offs for review, not extra owner approvals. A malicious provider/peer can deny service/fork; no absolute PCS or erasure claim. No automatic rejoin or cryptographic eviction on Leave.

Extend the shared catalogue with 13 client/MLS integration gates; no model promotion. Select actual engine/bindings only after native qualification. No Swift/Kotlin package changes, live provider, production MLS engine, deployment or security certification in this sprint.

**AC-03 follow-up (2026-12-02):** CDA-AC03 and CDA-MLS-001 draft.2 supersede this historical candidate's unconditional Append and stale-record discard choice. Mandatory predecessor binding and verified slot reconciliation are now proposed; no stale cursor advancement. This is a pre-release semantic change, not backwards-compatible with draft.15.

CIR-F02C successor: retain the existing suite, initial epoch, exact framing and postactivation conditional log, but qualify attested roster binding, fresh selected KeyPackages after F, protected OOB and independently authenticated actual MLS readiness. No new CDA operations or provider MLS parsing. Recovery and real engine admission remain separate.
