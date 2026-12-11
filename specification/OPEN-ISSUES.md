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
