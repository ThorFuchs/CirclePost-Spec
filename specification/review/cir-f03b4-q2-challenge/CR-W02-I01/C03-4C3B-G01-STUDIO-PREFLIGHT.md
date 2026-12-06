# C03.4C.3B-G01 — Equivetica.app owner environment selection and read-only preflight

Date: 2026-12-06. Owner message:
"Für C03.4C.3B schlage ich folgende konkrete Testumgebung vor: Cloudflare-Zone: Equivetica.app. Account-Plan: paid. Maximales zusätzliches Budget in USD: 10. Operator-Host: studio. Ich autorisiere die gezielte Read-only-Preflight-Prüfung dieser Umgebung, aber noch kein Deployment und keine DNS- oder Zertifikatsänderungen."

**ENVIRONMENT_SELECTED / READ_ONLY_PREFLIGHT_AUTHORIZED / LIVE_ACCOUNT_EVIDENCE_BLOCKED.** Normalize DNS zone case to equivetica.app. User-declared Workers Paid plan is not independent account evidence. USD 10 maximum incremental spend for later separately admitted test; NO spend or account-wide budget change authorized now. Mac Studio chosen as local operator; not remotely accessed in this session. No new credentials, DNS, mTLS, certificates, WAF, route, Worker, DO, or deployment action. No actual request to a candidate service. C.3A admitted exact candidate 10fff765d2816227fbcbdef9e19de15930cb8517 / tree e2380bb5300938a2deede537ea70370e54393afc; runtime 47648060638, artifact 15987212211 (CI digest d8d0429f575e0c40f4e8b4ef37645b6918c25f8a4611abc71327c2be1a3bbf28). No independent archive-byte verification yet. Normative W04-R1 source 5f152fe7ee83fd8ea792842f41aec07d5f9963ad unchanged.

## Candidate names (availability unknown)
- Proposed 24-hex run ID a4e2c91f8b703c3b20261206 (author-selected, not cryptographic authority).
- Backend https://cda-relay-lab-a4e2c91f8b70.equivetica.app ; Worker cda-c034c3-probe-a4e2c91f8b703c3b20261206 ; one new SQLite QualificationProbeObject / PROBE binding.
- External synthetic origin https://provider.example.invalid, no public gateway host or DNS required.
- Existing local Mac Studio, outbound client only. <=2h UTC, <=50 planned external attempts, <=32 positives. Actual window and scoped mutation/teardown approvals still open. No automatic retry or plan change.

## Direct read-only attempt and limitation
No connected Cloudflare account API/action available in this chat. Read of current browser tabs failed because the originating browser context is unavailable. Public DoH URL retrieval for exact zone and proposed host unavailable via web tool; no DNS delegation/availability claim. No account IDs, real token, usage, actual host records, actual cert count or external resources inspected. Do not treat inability to access as proof of absence. Do not ask for API key, password or certificate private key in chat.

## Targeted local Studio collection
The new providers/cloudflare/qualification/c034c3/preflight.mjs is explicit GET-only, fixed API host and fixed zone/names. It accepts only an existing locally available scoped read-only CLOUDFLARE_API_TOKEN, not credentials on command line, and never creates a token. If no such credential is available, use read-only dashboard inspection/exports of only the same data, or request separate credential-setup authorization. Do not use global API key or broad write token. Read permissions appropriate to exact selected zone/account: Zone Read, DNS Read, Workers metadata read-only, Workers routes read, SSL and Certificates Read, relevant zone/account rulesets read and Billing Read. Account-level metadata endpoints are needed to check collision with the proposed worker/namespace and verify Workers subscription, not to inspect unrelated code or contents. Raw responses remain in local process memory; return only minimal counts, matching flags, plan metadata and hashed zone/account IDs. Never archive token, raw API results, cert PEMs or unrelated resource names. No other zone lookup, no GET of live DO objects, no source retrieval. Errors, incomplete inventories and collisions remain open. No-result metadata is not proof of no bypass. No live call occurs in --self-test.
 
Operator command (run on Studio from exact checked-out repository; use existing scoped token from local credential store without showing it):
    node providers/cloudflare/qualification/c034c3/preflight.mjs --self-test
    umask 077
    node providers/cloudflare/qualification/c034c3/preflight.mjs --collect > "$HOME/cda-c3b-preflight.json"
Return only the sanitized JSON (and optionally SHA-256 via shasum -a 256). On BLOCKED, keep report; do not broaden permission automatically. Separately review actual dashboard current-month usage and remaining included allowances, proposed host DNS/delegation (including wildcard and custom domain previews), effective zone/account rule expressions and routes/cache/logs, actual cert quota, TLS certificate coverage and actual pin procedure. Local collector cannot prove all alternate bindings or absent races; freeze exact preflight and recheck before mutation. The Managed CA hostname association write API replaces the list: any later change must preserve all existing associations, read back exact list and never apply a global replacement on this authorization. Equivetica.app may serve existing unrelated app resources; do not affect them.
 
## Cost gate and external authority
Existing Paid (user-declared) means incremental estimate may be very low for 50 attempts but actual usage and overage unknown. Published pricing supports Paid Workers and SQLite DO with separate request/CPU/compute/storage billing; no guarantee USD10 hard cap from counter or plan. No paid extras, upgrades, new hosting, new domains or account-wide spend limit change. Operator must review actual usage, cost/stop envelope and scoped protection before authorizing a real run. If hard budget compliance cannot be supported, STOP. Explicit external deployment approval still required; none inferred. All 18 C.3B cases NOT_RUN; 236 actual cases and 19 external probes NOT_RUN; Q2/Q3/Q4/C04/I01-D open.

## Official sources read 2026-12-06
- Zone GET: https://developers.cloudflare.com/api/resources/zones/methods/list/
- DNS records: https://developers.cloudflare.com/api/resources/dns/subresources/records/methods/list/
- Worker scripts/domains/routes metadata: https://developers.cloudflare.com/api/resources/workers/subresources/scripts/methods/list/ ; https://developers.cloudflare.com/api/resources/workers/subresources/domains/methods/list/ ; https://developers.cloudflare.com/api/resources/workers/subresources/routes/methods/list/
- DO namespace list: https://developers.cloudflare.com/api/resources/durable_objects/subresources/namespaces/methods/list/
- Client certificates and associations: https://developers.cloudflare.com/api/resources/client_certificates/methods/list/ ; https://developers.cloudflare.com/api/resources/certificate_authorities/subresources/hostname_associations/methods/get/ ; https://developers.cloudflare.com/ssl/client-certificates/create-a-client-certificate/ (default 100 active on non-Enterprise zones, actual entitlement unknown).
- Rulesets and subscriptions: https://developers.cloudflare.com/api/resources/rulesets/methods/list/ ; https://developers.cloudflare.com/api/resources/accounts/subresources/subscriptions/methods/get/
- Pricing: https://developers.cloudflare.com/workers/platform/pricing/ ; https://developers.cloudflare.com/durable-objects/platform/pricing/
