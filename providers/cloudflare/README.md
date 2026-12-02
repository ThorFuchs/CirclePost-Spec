# CircleCloudflare — reference provider scaffold

This directory is the Cloudflare Workers + SQLite Durable Objects reference-provider starting point.

## Current status

**Fail-closed scaffold only. Not CDA-conformant. Not deployed.**

The Worker exposes a local health endpoint and returns a structured 501 cda.reference_provider_incomplete for CDA routes except the former Welcome path, which is deliberately unassigned and returns generic 404 before any Circle lookup (CDA-D03 candidate). It deliberately does not accept unauthenticated Circle operations or advertise Core/Push capabilities.

The Durable Object and SQL schema are design scaffolding only. The accepted authentication direction is a dedicated Ed25519 public verification key per Circle membership; the private key remains on the client. No migrations have been deployed and no secrets or Cloudflare resources have been created.

## Intended mapping

- Worker: HTTPS routing, capability discovery, request validation and provider dispatch.
- One Durable Object per Circle: roster metadata, ordered log and optional Push subscriptions; no Welcome sub-log or bootstrap storage.
- SQLite: atomic append, sequence assignment, idempotency and cursor reads.
- Push adapters: optional APNs/FCM dispatch after successful append; generic payload only.

## Implementation gates

The OI-01 HTTP authentication and key-lifecycle profile is finalized. CDA-FP-001 is the OI-02 formation review candidate; do not enable private routes until review and implementation security qualification pass. The schema sketch adds immutable formation metadata, distinct confirmations and terminal state; it is not a migration or deployed implementation. Do not advertise Core conformance until all mandatory Core, authorization, formation and bootstrap-exclusion tests pass. Do not enable Push until CDA-P tests and token-protection review pass.

## Local development

Use the package scripts after installing the pinned toolchain. wrangler dev is for local development only. No deployment command is part of the current scaffold.

## OI-04 closure design

CDA-CL-001 defines the operation policy and closure transaction. The schema sketch and independent SQLite witnesses cover closure metadata, cancelled rotations, departure receipts, rollback and transaction ordering. The pure closure policy is a reusable design component, not a wired authentication/persistence handler. All private routes remain fail-closed. No Cloudflare deployment or migration is performed.

## OI-05 retention design

CDA-RT-001 defines a fixed 90-day transport buffer, integer UTC-second acceptance time internally, exact decimal sequences and a durable time watermark. The retention policy component and SQLite witnesses cover logical cutoff, monotonic prefix expiry, replay after purge and closed-resource retirement. Alarm scheduling, actual Cloudflare storage cleanup, backup/restore and authenticated dispatch remain unimplemented; no physical-erasure promise. All private routes remain fail-closed.

## OI-06 resource design

CDA-RL-001 defines fixed logical limits and accountless namespace capacity reservations. The pure resource policy, SQLite counter/constraint design and contention witnesses are not a wired Worker, distributed reservation coordinator or physical capacity/price proof. Namespace ceilings in fixtures are illustrative, not deployed configuration. Capacity reservation, proof-lane/nonce admission, bounded streaming parser, page serialization, actual operational costs and abuse protection require end-to-end qualification. Never admit new data at the expense of the fixed retention guarantee.

## OI-07 token protection design

CDA-PT-001 defines an internal fixed-width encrypted envelope, versioned root-key custody, CAS rewrap and current-generation dispatch rules. The Web Crypto implementation and mock adapter boundary are executable but not wired into the Worker, Durable Object, secret store, native APNs/FCM transport or logging stack. No real secrets, credentials or resources were created. Do not advertise Push until actual platform, secret/rotation, logging, rollback and backup qualification pass. OI-08 defines native mode/payload mapping.

## OI-08 Push modes

CDA-PM-001 defines the exact APNs/FCM mode mappings, static localization keys, one-hour TTL and app-wide mode collapse IDs. The pure mapper and payload fixtures are design witnesses only; the Worker, credentials and native adapters remain unimplemented. Android V1 uses stable FCM HTTP v1 AndroidConfig NORMAL priority, not the pre-GA AndroidConfigV2. Do not advertise Push until actual devices, permissions, background execution, credentials, expiry and error mapping are qualified.

## OI-09 qualification

The common runner executes the existing design suite and produces a machine-readable report. The local Worker scaffold is deliberately expected to fail public capability discovery in the HTTP harness self-test. A negative scaffold result is not live conformance. The real authenticated Durable Object, operational evidence and optional native integrations remain unqualified. See protocol/conformance/README.md.

## OI-12/13 deployment boundary

Cloudflare's SQLite storage documentation (reviewed 2026-12-02) describes a 30-day PITR restore window for entire object SQL/KV state, unavailable in local development: https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/ . This is a rollback capability, not a physical-deletion warranty. Initial CDA deployment MUST NOT use production PITR or create app-managed historical exports/backups of Circle data. A separately qualified external fence/continuity authority is required for any future destructive recovery path. No recovery facility is wired; no cloud resources, privileges or configuration were changed. No receipt/acknowledgement storage or route in V1.

## AC-04 operational deployment gate

CDA-BR-001 section 7 defines the proposed external current-cut authority/ticket protocol for all private work, including alarms and proof admission, and rejects automatic lease takeover. A separate file or DO is not evidence of independence. Initial deployment forbids historical PITR and cannot enable private service until actual independent authority and execution gate, clock, alarms, commit/failure and cost are qualified. No external authority service selected or deployed. Optional Push uses CDA-PT-001/PM-001 targetProfile cda-native-target-v1 (direct APNs and registered FID-only Android); narrow mapper, conservative error policy and bounded local scheduling are design witnesses only.
