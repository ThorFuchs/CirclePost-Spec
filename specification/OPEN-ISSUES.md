# CDA-0001 — Current open issues

**Status:** draft.20 successor review; open until separately qualified. OI-01 architecture remains resolved (scoped Ed25519 HTTP authorization separate from MLS; RFC 9421/9530). All other issue topics retain their own gates. See [historical decisions and rationale](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/OPEN-ISSUES.md) and [current review gates](REVIEW-GATES.md).

| ID | Topic | Decision / remaining work | Blocking area |
|---|---|---|---|
| OI-02 | Formation and roster binding | F03B-4 formation design owner-ratified; actual native ceremony/MLS and security qualification OPEN | Provisioning and activation |
| OI-03 | Welcome delivery | CDA-D03 candidate excludes provider-assisted bootstrap from V1; contract, negative route and schema design witnesses executed at Q1; independent actual qualification remains open | V1 scope review |
| OI-04 | Leave/closure | CDA-CL-001 / CDA-D04 candidate defines terminal first Leave, read-only survivors, further self-departure, receipt recovery and transaction gates; review/qualification pending | Circle lifecycle |
| OI-05 | Retention and deletion | P02 ratifies configured stable R and local ownership; exact expiry, non-reuse and actual clock/storage qualification OPEN | Log and privacy |
| OI-06 | Resource limits | Fixed security bounds plus configured offer; namespace admission specified by CDA-E04 (live ceiling only, no per-ID records) and optional client admission CDA-CA-001 (CDA-E03, draft.21); physical headroom and abuse qualification OPEN | Capabilities and abuse controls |
| OI-07 | Push token protection | CDA-PT-001 / CDA-D07 candidate defines scope-bound randomized token encryption, key lifecycle, generation-safe dispatch and adapter isolation; review/qualification pending | CDA-PUSH |
| OI-08 | Push modes | CDA-PM-001 / CDA-D08 defines generic-alert and background-wakeup, APNs/FCM mapping, one-hour hint expiry, app-wide mode coalescing and Pull behavior; review/qualification pending | CDA-PUSH |
| OI-09 | Provider conformance | All 236 cases and five retired IDs retained; current harness/evidence migration and actual independent qualification OPEN; W03 unresolved | Conformance |
| OI-10 | MLS profile compatibility | CDA-MLS-001 successor initial binding, actual epoch/readiness and same suite, framing/AAD and postactivation log; real MLS/HPKE/native/storage and independent review OPEN | Client interoperability |
| OI-11 | Welcome bootstrap location | CDA-D03 candidate makes out-of-band formation exclusive for V1; review together with OI-03. Real MLS and local transfer qualification remain OI-02/OI-10 gates | Formation scope review |
| OI-12 | Provider backup semantics | P01 ratifies trusted-platform fail-stop incident handling; no historical restore or independent ticket service in V1; actual operational and residual-copy qualification OPEN | Privacy |
| OI-13 | Optional delivery receipts | CDA-DR-001 / CDA-D13 candidate excludes endpoint delivery/read/processing receipt APIs, shared cursors and receipt storage from V1; ordinary opaque application acknowledgement remains possible | V1 scope review |

CR-W02-P01/P02 are owner-ratified. Scope changes require the coordinated successor source and evidence migration. The 21 Codex challenge findings remain traceable and pending explicit reconciliation, not accepted merely by this draft. No other material proposal is ratified here. CR-02/CFW13 remains blocked.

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
