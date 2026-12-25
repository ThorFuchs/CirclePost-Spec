# CirclePost conformance runner

This is the OI-09 conformance runner, not an official certification program. Use a clean checkout of the exact harness revision with Node 22, Python 3 (SQLite) and Git. No credentials or dependencies are installed by the runner. For the formation design suite install Python jsonschema==4.26.0 and cryptography==46.0.4 in a separate environment; use Node 22 and Git. CI records resolved dependency versions.

## Local design evidence (no network)

```sh
npm run conformance:design -- --out /tmp/circlepost-design.json
```

Executes the 30 design-suite identities using the manifest and harness 0.1.7; the formation suite checks asynchronous F02A graphs and all 15 named REST/ten transfer shape variants via Draft 2020-12, fresh HTTP primitive witnesses and the recorded formation state and readiness models in `conformance/models/formation`. These do not replace the real MLS/HPKE/native/persistent-state gates. Exit 0 means the design commands passed; it never means a Delivery Service is conformant. The report inventories 235 normative cases, all NOT_RUN in design mode. The local real Worker must fail the public discovery self-test; a synthetic test double exercises runner branches only. The output path must not already exist. The design report captures bounded synthetic command output and hashes, including warnings; no live request body is logged.

## Portable Delivery Service probes

Read-only discovery and unassigned-route probes:

```sh
npm run conformance:provider -- --origin https://test-delivery.example --build candidate-commit --environment isolated-sandbox --out /tmp/circlepost-provider-readonly.json
```

Only after explicit operator authorization for a disposable, isolated namespace, add `--allow-sandbox-writes` to execute the synthetic two-member lifecycle. It creates fresh random IDs and Ed25519 key pairs, synthetic Delivery Service-observable roster commitments (not an MLS group), two opaque byte messages, and performs authenticated activation, fetch, retry, conflict, replay, cursor and closure probes. No real user Circle, production credential, Push send or MLS trust claim. Cleanup is best effort; a provision may occupy a live-Circle slot until logical retirement. Do not use this on a production namespace. A server on your own machine needs a certificate that Node trusts: name its CA file in `NODE_EXTRA_CA_CERTS`. HTTPS only, fixed origin, no redirects, 40 requests maximum, 10s per request, 2 MiB response cap. The target build/environment string is an operator declaration, not independently verified. The runner records only probe IDs/outcomes/safe reasons, not raw network bodies, credentials, IDs or token data.

Delivery Service mode exit 1 = an observed probe failed; exit 2 = no observed failure, but full qualification incomplete. No automatic certificate is emitted. A passing discovery is an observation of declaration shape, not proof of implementation. The 13 explicit mapped observable cases plus discovery retain probe outcomes as observations only. All normative cases remain NOT_RUN pending separate reviewed case evidence (see [review-evidence.md](review-evidence.md)). The report separately aggregates Core, Push and client/MLS. The runner does not run instrumented Delivery Service, full authentication matrix, operational, native Push, backup/restore or independent review adapters. See CP-CF-001 for the required next evidence and scope review; do not edit a report to manufacture a PASS.

## Case adapters

`tools/observe-cases.mjs` goes further than the 19 probes. Its adapters (`conformance/case-adapters.mjs`) cover what HTTP and a test clock can show of the Core cases: proofs, order, retention and expiry, rotation, closure, limits, races and an ordinary restart. The report lists each of the 166 Core cases once, with what was observed (`observed`) or with the reason why nothing was (`reason`). The normative `status` of every case stays NOT_RUN: an observation covers a part of the expected result, and only an independent review can accept evidence.

```sh
npm run conformance:cases -- --origin https://localhost:8443 --build candidate-commit --environment isolated-sandbox --allow-sandbox-writes --control http://127.0.0.1:8444 --out /tmp/circlepost-cases.json
```

`--control` is the test control of a local server, a separate listener on 127.0.0.1 that no deployment has: `POST /clock` with `{"advanceSeconds":n}` moves its clock forward and answers with `now`, `POST /restart` restarts it. The run moves the clock by months and creates dozens of Circles, so start a server only for it. Without `--control` the adapters that need it are NOT_RUN. Failures name statuses and error codes, never content or keys. Exit 0 = no adapter failed, 1 = one failed or the run could not finish. CirclePost-Server and CirclePost-Cloudflare run it in their CI against a local server.

An adapter that fails is a finding, either in the Delivery Service, in the adapter or in the text. A finding in the text becomes a proposed erratum.

## Evidence custody

Preserve the report with its exact harness Git commit/tree, dirty status, manifest hash, fixture/source inventories, tool versions, timestamps, build/configuration binding and independent reviewer evidence. No unverified external PASS ingestion. A dirty checkout or unverifiable target binding is not release evidence. CI uploads the design report as a workflow artifact. All 235 catalogue IDs are checked against the manifest; the retired IDs CP-W001–CP-W005 and CP-B011 are never reused. Full actual Delivery Service certification remains open until all applicable gates pass and are independently reviewed.

The 13 OI-10 CP-M001–M013 cases are separate client/MLS integration gates, never promoted by the model. The report inventories 29 client/MLS cases in all (7 formation, 22 MLS/offline/native integration). See CP-MLS-001 and the native engine qualification plan; no engine is selected or executed here.

The raw ingress and admission policy design witness is not actual HTTP parser, cache, proxy or transaction evidence. The 12 HTTP and authorization formalization gates remain NOT_RUN in design mode.

Append is signed and conditional, with offline intent and lifetime Circle-local key uniqueness; unconditional append is not interoperable. Two design witnesses (pure continuity policy and actual local SQLite transactions) do not qualify production behavior.

The operational-policy, operational-sql and native-response design suites cover operational and native response policy. The two-store witness does not establish independent rollback domains, and synthetic reply facts do not establish native transport/parser trust.

Portable HTTP observations do not set normative case PASS or FAIL; independent reviewed case evidence is a separate offline package. See [review-evidence.md](review-evidence.md), wire-contract.json, wire-policy and review-policy. Actual case qualification remains NOT_RUN. The inventory holds 235 cases (166 Core, 40 Push, 29 Client/MLS) in 14 families. Restricted schema subset checks are not general JSON Schema validation.

All 30 executable suite paths are present. The F02B actual HPKE known-answer and the native-library primitive reruns require their separately compatible OpenSSL/libsodium environments; they are not silently promoted by the formation design suite. The first release is scoped to the one-device profile; CFW13 remains separately blocked. All product cases remain NOT_RUN unless independently qualified. Earlier review records are preserved under the Git tag `cda-history-draft21`.
