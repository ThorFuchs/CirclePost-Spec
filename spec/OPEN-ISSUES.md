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

These findings from the independent architecture review remain open. Each needs the stated resolution or witness before it can be closed.

| ID | Severity / scope | Required resolution / witness |
|---|---|---|
| AC-F001 | H / Core HTTP | Decide explicit no-store for all protected responses, intermediary/edge cache bypass and client fresh request policy, including errors and signed GET; prove with a caching proxy and closure/expiry/nonce race. No-store is not physical erasure. |
| AC-F002 | H / Core HTTP | Define and review applicable challenge semantics, registry/IANA implications and SDK behavior; never suggest Basic/Bearer fallback; test missing/invalid/replayed proof responses. No invented registered scheme. |
| AC-F003 | H / auth and lifecycle | Formal state × key state × operation × time × proof matrix including non-authorizing historical verification and exact error precedence; explicitly revalidate time within nonce admission, test wait across signature expiry, concurrent prune, deadline and quota edges. |
| AC-F004 | H / privacy | Specify threat-conscious nondisclosure/error matrix for unknown Circle/member/key, malformed/invalid proof, eligible historical proof and unsupported operation; compare responses including timing/caching. Do not silently choose new status precedence in editorial pass. |
| AC-F005 | H / client MLS | Owner ratification of availability trade-off versus bounded past-epoch alternatives; genuine mixed-engine traces, stale/losing-Commit UI distinction, explicit incomplete-history and safe resend policy. No automatic recovery or cryptographic guarantee from policy oracle. |
| AC-F006 | H / key lifecycle | Decide exact within-Circle public-key uniqueness and replacement freshness across current/historical records, proof behavior and conflicts; avoid global directory. Verify rotation after key loss, historical retry and cancellation. |
| AC-F007 | H / parsing and routing | Define exact accepted target bytes, authority and percent-encoding policy, duplicate field/query rejection, gateway/body limits and fail-closed route precedence; test direct/proxied HTTP/1.1 and HTTP/2. Keep unassigned routes side-effect-free. |
| AC-F008 | H / recovery | Qualify actual current-state durability, transaction/output boundary, clock, stale execution, restore/admin controls, quarantine and namespace loss under ratified CR-W02 P01/P02. Historical same-Circle restore and universal independent per-operation tickets no longer required. Explicit residual silent whole-domain rollback limit; no model promotion. |
| AC-F009 | H / optional Push | Verify actual iOS/macOS/Android device behavior and treat both modes as lossy independently of collapse identifiers. Do not advertise a guarantee that modes cannot displace each other. |
| AC-F010 | H / optional Push | Pin client registration identifier, native target API, audience configuration and error classification together; narrow adapter transport inputs; actual platform credential/secret/log/isolation and device witnesses before advertising. |
| AC-F011 | M / wire bounds | Decide representable timestamp domain and exact bounded parsing/serialization or prove bounds from accepted operations/time/resource ceiling. Test extreme sequence/cursor/time and header/digest bytes across Swift/Kotlin/TS. |
| AC-F012 | M / wire semantics | Specify canonical release version syntax, client compatibility/unknown-feature handling, exact response/status/body matrix and executable JSON Schema plus cross-field assertions. Do not equate schema validity with signature/transaction validity. |
| AC-F013 | M / evidence | Establish independently reviewed full case adapters, scope/applicability and proof-level acceptance, signed custody or equivalent, and exact target binding. Preserve missing cases and avoid automatic certification. |
| AC-F014 | M / publication | Approve publication rights and attribution separately; complete obligation-level mapping and normative/informative classification; review exact edition with no unresolved mandatory semantic conflict. No external publication in AC-01. |
