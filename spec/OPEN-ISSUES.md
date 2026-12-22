# CP-0001 — Current open issues

**Status:** Edition 0.1.0-draft.23. Each issue below is specified in the normative sources and stays open until separately qualified. OI-01 (HTTP authorization) is resolved: scoped Ed25519 HTTP authorization separate from MLS, using RFC 9421 and RFC 9530 ([CP-AP-001](profiles/CP-AP-001-http-authentication.md), [CP-KL-001](profiles/CP-KL-001-authorization-key-lifecycle.md)). Design rationale is in [RATIONALE.md](RATIONALE.md); review gates are in [REVIEW-GATES.md](REVIEW-GATES.md).

| ID | Topic | Specification / remaining work | Blocking area |
|---|---|---|---|
| OI-02 | Formation and roster binding | CP-FP-001 (with CP-PC-001) defines formation; actual native ceremony/MLS and security qualification OPEN | Provisioning and activation |
| OI-03 | Welcome delivery | Service-assisted bootstrap is excluded from V1 (CP-0001 §6.6); contract, negative route and schema design witnesses exist; independent actual qualification OPEN | V1 scope review |
| OI-04 | Leave/closure | CP-CL-001 defines terminal first Leave, read-only survivors, further self-departure, receipt recovery and transaction gates; review/qualification OPEN | Circle lifecycle |
| OI-05 | Retention and deletion | CP-RT-001 defines configured stable R and local ownership; exact expiry, non-reuse and actual clock/storage qualification OPEN | Log and privacy |
| OI-06 | Resource limits | CP-RL-001 defines fixed security bounds plus a configured offer; namespace admission uses a live ceiling only, with no per-ID records; optional client admission CP-CA-001; physical headroom and abuse qualification OPEN | Capabilities and abuse controls |
| OI-07 | Push token protection | CP-PT-001 defines scope-bound randomized token encryption, key lifecycle, generation-safe dispatch and adapter isolation; review/qualification OPEN | CP-PUSH |
| OI-08 | Push modes | CP-PM-001 defines generic-alert and background-wakeup, APNs/FCM mapping, one-hour hint expiry, app-wide mode coalescing and Pull behavior; review/qualification OPEN | CP-PUSH |
| OI-09 | Delivery Service conformance | All 235 cases and six retired IDs retained; applicability defined in CP-CF-001 §6.1; actual independent qualification OPEN | Conformance |
| OI-10 | MLS profile compatibility | CP-MLS-001 defines initial binding, actual epoch/readiness and same suite, framing/AAD and postactivation log; real MLS/HPKE/native/storage and independent review OPEN | Client interoperability |
| OI-11 | Welcome bootstrap location | Out-of-band formation is exclusive for V1; reviewed together with OI-03. Real MLS and local transfer qualification remain OI-02/OI-10 gates | Formation scope review |
| OI-12 | Delivery Service backup semantics | CP-BR-001 defines trusted-platform fail-stop incident handling; no historical restore or independent ticket service in V1; actual operational and residual-copy qualification OPEN | Privacy |
| OI-13 | Optional delivery receipts | CP-DR-001 excludes endpoint delivery/read/processing receipt APIs, shared cursors and receipt storage from V1; ordinary opaque application acknowledgement remains possible | V1 scope review |

Scope changes require a numbered erratum that updates all affected sources and evidence together. The 21 challenge findings of the semantic review are reconciled in CP-E06 §6: 15 are settled in the text and four remain open as qualification evidence; the last two (case applicability) are resolved by CP-E07. CR-02 (stable-membership recovery onto a new device) remains blocked. Earlier issue records are preserved under the Git tag `cda-history-draft21`.

## Open architecture review findings

The design question behind each finding of the architecture review is decided in the text named below, and the owner approved these decisions with CP-E08. All 14 findings remain open, because the listed evidence is missing. The owner approval is not an independent acceptance, and no design witness counts as evidence.

| ID | Severity / scope | Decided in | Evidence still needed | Gate |
|---|---|---|---|---|
| AC-F001 | H / Core HTTP | CP-AP-001 §14; CP-H001, CP-H002 | A caching proxy in front of a real Delivery Service, with races against closure, expiry and nonce reuse | Q4 |
| AC-F002 | H / Core HTTP | CP-AP-001 §14; CP-H003, CP-H004 | Client behaviour against missing, invalid and replayed proofs; IANA registration before any standardization | Q4 |
| AC-F003 | H / auth and lifecycle | CP-AP-001 §§15, 16; CP-H008 to CP-H012 | Real transaction races: waiting across signature expiry, concurrent pruning, deadline and quota edges | Q3, Q4 |
| AC-F004 | H / privacy | CP-AP-001 §§15, 16; CP-H004, CP-G012 | Comparison of real responses for unknown, invalid and historical proofs, including timing and caching | Q3 |
| AC-F005 | H / client MLS | CP-MLS-001 §§5, 6, 9; CP-M008, CP-M016 to CP-M018 | Traces with independent MLS engines, long offline periods and lost Commits | Q3, Q4 |
| AC-F006 | H / key lifecycle | CP-KL-001 §§3.1, 8; CP-A018, CP-A024, CP-C005, CP-C006 | Point validation by the actual library, competing registrations, rotation after key loss | Q3, Q4 |
| AC-F007 | H / parsing and routing | CP-AP-001 §13; CP-H005 to CP-H007 | Direct and proxied HTTP/1.1 and HTTP/2 against a real Delivery Service | Q4 |
| AC-F008 | H / recovery | CP-BR-001; CP-B001 to CP-B010, CP-B012 to CP-B017 | Durability, output boundary, clock, stale execution and restore controls of the actual platform; undetected rollback of the whole domain stays an excluded, disclosed limit | Q3, Q4 |
| AC-F009 | H / optional Push | CP-PM-001 §§1, 4; CP-P018, CP-P030 | Behaviour of actual iOS, macOS and Android devices | Q4 |
| AC-F010 | H / optional Push | CP-PM-001 §6, CP-PT-001 §6; CP-P025 to CP-P028, CP-T010 | Actual platform credentials, isolation, logs and devices before Push is advertised | Q3, Q4 |
| AC-F011 | M / wire bounds | CP-0001 Appendix G.1; CP-V002, CP-V003 | Boundary values for sequence, cursor, time, header and digest in every client and Delivery Service parser; shared data: `test-vectors/fixtures/wire-boundaries.json` and `test-vectors/fixtures/http-request-cases.json` | Q4 |
| AC-F012 | M / wire semantics | CP-0001 Appendix G.3, G.4, wire contract; CP-V006 to CP-V008 | The status and field matrix against independently implemented clients and Delivery Services | Q4 |
| AC-F013 | M / evidence | CP-CF-001 §§6, 6.1; CP-V009, CP-V010 | Adapters for all cases, an independent reviewer and a signed evidence package for an exact target | Q2, Q4 |
| AC-F014 | M / publication | LICENSE (Apache License 2.0), CP-E08 §4 | Obligation-level mapping and an independent review of the exact edition | Q2 |
