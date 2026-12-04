# I01-C01 — Owner admission

Date: 2026-12-04.
Owner authorization: "Lass uns das genau so machen" following the explicit proposal to admit C01 at the bounded storage-component level and start C02.

**Decision:** I01-C01 ADMITTED at storage-component scope. Stable offer validation, schema constraints, immutable persisted offer, configured accounting, rollback/reopen, timestamp and decimal sequence boundary tests, 8 offer configurations, 72 immutable-field checks, 21 invalid offer patches, and 17 MiB actual SQLite persistence were qualified by workflow 47429423184 at candidate 15638dd6eb16fc663786cc63d009d4f22795b749. The first failing C01 test run is retained as historical evidence; its assertion was corrected and the full successor run passed.

This admission does not claim Cloudflare production storage qualification, a 1 GB load test, qualified clock, HTTP authentication, formation, namespace admission, native output fencing, physical retention, actual Core cases or MLS. All public routes remain fail-closed. No root schema promotion, migration, credentials, deployment or freeze.

The C02 successor adds a local schema-version registry and native DO transactional implementation; this is a new bounded implementation increment, not a retroactive change to the C01 evidence.
