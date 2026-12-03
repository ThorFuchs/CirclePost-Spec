# CDA conformance runner

This is the OI-09 review candidate, not an official certification program. Use a clean checkout of the exact reviewed harness revision with Node 22, Python 3 (SQLite) and Git. No credentials or dependencies are installed by the runner. For the successor formation design suite install Python jsonschema==4.26.0 and cryptography==46.0.4 in a separate environment; use Node 22 and Git. CI records resolved dependency versions.

## Local design evidence (no network)

```sh
npm run conformance:design -- --out /tmp/cda-design.json
```

Executes the 30 preserved design-suite identities using the successor manifest and harness 0.1.7; the formation suite now checks asynchronous F02A graphs and all 15 named REST/ten transfer shape variants via Draft 2020-12, fresh HTTP primitive witnesses and recorded F03B-2/3 models. These do not replace the real MLS/HPKE/native/persistent-state gates. Exit 0 means the design commands passed; it never means a Provider is conformant. The report inventories 236 normative cases, all NOT_RUN in design mode. The local real Worker must fail the public discovery self-test; a synthetic test double exercises runner branches only. The output path must not already exist. The design report captures bounded synthetic command output and hashes, including warnings; no live request body is logged.

## Portable provider probes

Read-only discovery and unassigned-route probes:

```sh
npm run conformance:provider -- --origin https://test-provider.example --build candidate-commit --environment isolated-sandbox --out /tmp/cda-provider-readonly.json
```

Only after explicit operator authorization for a disposable, isolated namespace, add `--allow-sandbox-writes` to execute the synthetic two-member lifecycle. It creates fresh random IDs and Ed25519 key pairs, synthetic provider-observable roster commitments (not an MLS group), two opaque byte messages, and performs authenticated activation, fetch, retry, conflict, replay, cursor and closure probes. No real user Circle, production credential, Push send or MLS trust claim. Cleanup is best effort; a provision may irreversibly consume a lifetime CircleID reservation. Do not use this on a production namespace. HTTPS only, fixed origin, no redirects, 40 requests maximum, 10s per request, 2 MiB response cap. The target build/environment string is an operator declaration, not independently verified. The runner records only probe IDs/outcomes/safe reasons, not raw network bodies, credentials, IDs or token data.

Provider mode exit 1 = an observed probe failed; exit 2 = no observed failure, but full qualification incomplete. No automatic certificate is emitted. A passing discovery is an observation of declaration shape, not proof of implementation. The 13 explicit mapped observable cases plus discovery retain probe outcomes as observations only. All normative cases remain NOT_RUN pending separate reviewed case evidence (AC-05). The report separately aggregates Core, Push and client/MLS. The initial runner does not run instrumented provider, full authentication matrix, operational, native Push, backup/restore or independent review adapters. See CDA-CF-001 for the required next evidence and scope review; do not edit a report to manufacture a PASS.

## Evidence custody

Preserve the report with its exact harness Git commit/tree, dirty status, manifest hash, fixture/source inventories, tool versions, timestamps, build/configuration binding and independent reviewer evidence. No unverified external PASS ingestion. A dirty checkout or unverifiable target binding is not release evidence. CI uploads the design report as a workflow artifact. All 236 catalogue IDs are checked against the manifest; retired W001–W005 are never reused. Full actual provider certification remains open until all applicable gates pass and are independently reviewed.

The 13 OI-10 CDA-M001–M013 cases are separate client/MLS integration gates, never promoted by the model. The integrated draft.19 report inventories 29 client/MLS cases in all (7 formation, 22 MLS/offline/native integration). See CDA-MLS-001 and the native engine qualification plan; no engine is selected or executed here.

Historical AC-02: raw ingress and admission policy design witness is not actual HTTP parser, cache, proxy or transaction evidence. The 12 new gates remain NOT_RUN in design mode.

Historical AC-03 added signed conditional append, offline intent and lifetime Circle-local key uniqueness. The 212-case edition retains 13 requirement families; old unconditional drafts are not interoperable. Two additional design witnesses (pure continuity policy and actual local SQLite transactions) do not qualify production behavior.

Historical AC-04 added operational-policy, operational-sql and native-response design suites. The 224-case inventory separates actual Core (157), optional Push (40) and native client/MLS (27). The two-store witness does not establish independent rollback domains, and synthetic reply facts do not establish native transport/parser trust.

AC-05: portable HTTP observations no longer set normative case PASS or FAIL; independent reviewed case evidence is a separate offline package. See [review-evidence.md](review-evidence.md), wire-contract.json, wire-policy and review-policy. Actual case qualification remains NOT_RUN. Three new design suites; 236 cases (167 Core, 40 Push, 29 Client/MLS), 14 families. Restricted schema subset checks are not general JSON Schema validation.

F03B-4: all 30 executable suite paths remain present; historical .18 results are not imported. The complete Q1 runner result and publication build were inspected at the exact Q1 commit and owner-ratified; see [Q1 record](../../specification/review/cir-f03b4-q1/OWNER-RATIFICATION.json). Requalify each successor; do not reuse Q1 evidence as current execution. The F02B actual HPKE known-answer and F03B-1 native-library primitive reruns require their separately compatible OpenSSL/libsodium environments; they are not silently promoted by the successor formation design suite. The first release is scoped to the one-device profile; CFW13 remains separately blocked. All product cases remain NOT_RUN unless independently qualified.
