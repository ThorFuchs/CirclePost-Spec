# Circle Delivery API (CDA)

**A REST protocol and reference provider for private, end-to-end encrypted Communication Circles.**

| Item | Current value |
|---|---|
| Specification | CDA |
| Draft | 0.1.0-draft.19 |
| API namespace | `/v1` |
| Status | Integrated F03B-4 working candidate; Q1 baseline owner-ratified, Q2 review; not frozen or product-qualified |
| Reference provider | CircleCloudflare |
| Security protocol | MLS, RFC 9420; architecture, RFC 9750 |
| Optional module | CDA-PUSH, same API and version namespace |

CDA defines a minimal server-side delivery contract for small, explicitly formed Circles. A Circle is the routing and authorization boundary. Its members maintain independent local application state. The provider stores and orders opaque MLS messages; it does not own application meaning or MLS secrets.

## Current source authority — CIR-F03B-4

The root specification and protocol artifacts on this guarded review branch are the integrated successor working sources for draft.19 / cda-formation-async-v1. The previous materialized edition at [the ratification commit](https://github.com/ThorFuchs/Circle-Delivery-API/tree/58e9931f345e6fd1d037373b328895838bdd69c8/specification/review/cir-f02c/edition) is an immutable historical review snapshot, not an alternative normative source. The draft.18 base remains pinned at 48fbd1985b72363482c49d00e0ec1860c587e50c. Eleven owner-ratified design findings, independent crypto/native/provider evidence still open; CR-02 lost-device replacement excluded. Read [review gates](specification/REVIEW-GATES.md). The reference Worker remains fail closed. No merge, effective release, deployment or SDK bootstrap authorized.

## Start here

- [Normative specification — CDA-0001](specification/CDA-0001-circle-delivery-api.md)
- [Accepted decision CDA-D01](specification/decisions/CDA-D01-http-endpoint-authentication.md)
- [CDA-AP-001 HTTP Authentication Profile](specification/profiles/CDA-AP-001-http-authentication.md)
- [CDA-KL-001 Authorization Key Lifecycle](specification/profiles/CDA-KL-001-authorization-key-lifecycle.md)
- [CDA-FP-001 Formation and Roster Binding candidate](specification/profiles/CDA-FP-001-circle-formation.md)
- [CDA-D02 formation decision proposal](specification/decisions/CDA-D02-circle-formation.md)
- [CDA-D03 Welcome/bootstrap boundary proposal](specification/decisions/CDA-D03-welcome-bootstrap-boundary.md)
- [CDA-CL-001 Circle Leave & Closure candidate](specification/profiles/CDA-CL-001-circle-closure.md)
- [CDA-D04 Leave/closure decision](specification/decisions/CDA-D04-circle-leave-and-closure.md)
- [CDA-RT-001 Retention & Local Ownership candidate](specification/profiles/CDA-RT-001-retention-and-local-ownership.md)
- [CDA-D05 Retention/local ownership decision](specification/decisions/CDA-D05-retention-and-local-ownership.md)
- [CDA-RL-001 Resource Limits candidate](specification/profiles/CDA-RL-001-resource-limits.md)
- [CDA-D06 Resource limits decision](specification/decisions/CDA-D06-resource-limits.md)
- [CDA-PT-001 Push Token Protection candidate](specification/profiles/CDA-PT-001-push-token-protection.md)
- [CDA-D07 Push token protection decision](specification/decisions/CDA-D07-push-token-protection.md)
- [CDA-PM-001 Push Modes & Native Mapping](specification/profiles/CDA-PM-001-push-modes.md)
- [CDA-D08 Push modes decision](specification/decisions/CDA-D08-push-modes.md)
- [CDA-CF-001 Provider Conformance](specification/profiles/CDA-CF-001-provider-conformance.md)
- [CDA-D09 Conformance decision](specification/decisions/CDA-D09-provider-conformance.md)
- [CDA-MLS-001 Circle MLS Profile](specification/profiles/CDA-MLS-001-circle-mls-profile.md)
- [CDA-D10 MLS profile decision](specification/decisions/CDA-D10-circle-mls-profile.md)
- [CDA-BR-001 Backup & Recovery](specification/profiles/CDA-BR-001-backup-and-recovery.md)
- [CDA-D12 Backup decision](specification/decisions/CDA-D12-backup-and-recovery.md)
- [CDA-DR-001 Delivery Receipts Boundary](specification/profiles/CDA-DR-001-delivery-receipts-boundary.md)
- [CDA-D13 Delivery receipts decision](specification/decisions/CDA-D13-delivery-receipts-boundary.md)
- [Client MLS engine admission and qualification](protocol/MLS-ENGINE-QUALIFICATION.md)
- [Conformance runner and manifest](protocol/conformance/README.md)
- [CDA-01A authentication design study](specification/design-notes/CDA-01A-http-authentication.md)
- [OpenAPI 3.1 document](specification/openapi/cda-v1.json)
- [Provider conformance catalogue](protocol/PROVIDER-CONFORMANCE.md)
- [Stable error codes](protocol/ERROR-CODES.md)
- [Wire fixtures](protocol/fixtures/)
- [Threat model](security/THREAT-MODEL.md)
- [Cloudflare reference-provider scaffold](providers/cloudflare/README.md)
- [Open issues and decision register](specification/OPEN-ISSUES.md)

## Architecture in one sentence

**One endpoint, one versioned delivery protocol, one bounded 90-day ordered Circle transport log, local long-term ownership, optional content-free Push, no global user identity, and no server-side domain state.**

## What CDA is — and is not

CDA is a Delivery Service contract aligned with MLS RFC 9420 / RFC 9750. It is not an MLS implementation, an account system, a chat application, a social graph, a shared database, or an application-domain protocol.

Core Pull delivery is mandatory. CDA-PUSH is an optional extension in the same `/v1` namespace. A provider without Push can be fully Core-conformant.

## Repository status

This repository is the normative home for the CDA specification and its provider reference implementation. The current branch records the accepted Ed25519-per-Circle-membership HTTP authentication architecture and remains a working specification draft with a fail-closed Cloudflare scaffold. It is not yet a conforming or production-ready provider. The CDA V1 HTTP authentication profile and key lifecycle are finalized. OI-02 is specified as a review candidate in CDA-FP-001; no real MLS or native QR conformance is claimed. CDA-D03 proposes exclusive out-of-band bootstrap (OI-03/OI-11 review pending); V1 has no server Welcome mailbox or capability. CDA-D04 records the owner-approved terminal fixed-roster closure principle and CDA-CL-001 proposes its exact contract (OI-04 review pending). CDA-D05 records the owner-approved 90-day transport window and local long-term information ownership; CDA-RT-001 proposes precise lifecycle/expiry semantics (OI-05 review pending). CDA-D06 / CDA-RL-001 proposes fixed V1 resource limits and accountless namespace reservations (OI-06 review pending). Physical backup semantics, deployment capacity and implementation qualification remain open.

The existing Apache-2.0 LICENSE is retained. Third-party dependencies and cryptographic libraries require separate license and security review.

CDA-D07 / CDA-PT-001 proposes protected native tokens, isolated adapters and generation-safe Push operations (OI-07 review pending). CDA-D08 / CDA-PM-001 proposes two optional modes and exact APNs/FCM mappings (OI-08 review pending). Push is not implemented or advertised by the scaffold.

OI-09 adds a unified evidence runner; `npm run conformance:design -- --out /tmp/cda-design.json` executes the design suites. No design report is a provider conformance certificate. The optional portable HTTP sandbox probes require explicit authorization; see the runner documentation.

OI-10 proposes the client-only circle-mls-v1 profile. The Provider remains opaque and fail-closed. No MLS engine, Swift/Kotlin bridge or native device test is qualified by this draft.

OI-12/13 complete the candidate decisions for all 13 issue topics: fail-closed recovery with no automatic historical restore and no Provider delivery/read acknowledgement extension. Independent review, actual provider and native integration qualification remain open.

## Independent specification publication

AC-01 introduces a versioned W3C-style **Independent Specification Draft**, generated from the existing normative Markdown sources, with stable section/requirement-family/test anchors, explicit status, categorized references and a source inventory. It is not a W3C document, IETF Internet-Draft or RFC. See [publication workflow](specification/publication/README.md) and [AC-01 review findings](specification/review/AC-01-architecture-review.md). No public publishing, license change, freeze, merge or deployment is authorized by the build.

AC-02 draft.15 specifies HTTP cache isolation, private CDA-Signature challenge, canonical raw ingress and an ordered authorization/lifecycle matrix in CDA-AP-001. Model tests and scaffold headers are not real authenticated provider, raw proxy or cache qualification.

AC-03 draft.16 proposes a mandatory immutable Append predecessor to prevent honest offline epoch races while keeping the Provider opaque. Local application intent precedes cryptographic submission; no previous-epoch secret cache or automatic uncertain resubmission. Lifetime authorization public keys are unique within each Circle. See CDA-AC03; no deployment or actual engine qualification.

AC-04 draft.17 proposes independent continuity tickets, no production historical restore, FID-only FCM with explicit target profile, native credential/adapter isolation and bounded client reconciliation/no live-state backup migration. No actual provider/device qualification.

AC-05 draft.18 proposes bounded exact wire representations and edition compatibility, explicit status/body inventory, and independent signed evidence custody. All design results remain distinct from live/native qualification; see CDA-AC05 and Appendix G.

CIR-F03B-4: root working-source migration, asynchronous formation vectors and executable design harness candidate (30 stable suite IDs). Run the design and publication jobs on a clean exact checkout; inspect actual evidence before any freeze. The older AC-05 paragraphs are historical. See [F03B-4 integration](specification/review/cir-f03b4/README.md).
