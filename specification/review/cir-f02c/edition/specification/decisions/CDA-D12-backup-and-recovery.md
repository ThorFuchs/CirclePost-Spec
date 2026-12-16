# CDA-D12 — Disaster recovery without security rollback

**Status:** Proposed decision for review, not sealed  
**Date:** 2026-12-02  
**Contract:** [CDA-BR-001](../profiles/CDA-BR-001-backup-and-recovery.md)

Prefer loss of availability to revival of an older authorization, closure, log or retention state. No application-managed historical backups or production PITR in the initial reference deployment; platform-managed residual copies are disclosed, not asserted physically erased. Cloudflare's documented 30-day PITR window does not prove a deletion deadline.

A future destructive recovery path requires an independent current continuity authority, exact latest committed cut, exclusive fencing and complete cleanup/validation before access. Unknown or missing authority is quarantine, not closure or nonexistence; preserve lifetime reservations and fail provisioning on uncertain namespace ledger. Discard optional Push subscriptions after destructive recovery and require fresh registration. These are engineering choices for review, not actual operational qualification. No current recovery mechanism or cloud configuration is changed. No RPO/RTO or physical-erasure warranty.
