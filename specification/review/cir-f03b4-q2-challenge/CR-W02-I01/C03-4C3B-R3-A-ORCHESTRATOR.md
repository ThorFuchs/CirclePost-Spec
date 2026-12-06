# C03.4C.3B-R3-A — Offline qualification orchestrator

Owner approved building the proposed small orchestrator. This is implementation of the **offline** stage only; no external execution authority. Reuse the existing collector, prepareProbe, admitted C.3A bundle, exact matrix and runtime workflow. No dependency, new matrix, production or normative source change.

## Operator commands

From the exact repository checkout, with Node 22.16.0 (same as CI):

    node providers/cloudflare/qualification/c034c3/orchestrator.mjs plan
    node providers/cloudflare/qualification/c034c3/orchestrator.mjs --self-test
    node providers/cloudflare/qualification/c034c3/orchestrator.mjs simulate
    node providers/cloudflare/qualification/c034c3/orchestrator.mjs inspect <redacted-R1-report.json> <extracted-original-artifact-directory>
    node providers/cloudflare/qualification/c034c3/orchestrator.mjs package <extracted-original-artifact-directory> <new-empty-output-directory>

`inspect` consumes the owner-operated existing GET-only collector report. It checks the fixed environment, collector digest, account/zone digests, exact 11-check inventory, expected no-match facts and observed Paid subscription, not report authenticity or freshness. It never makes a Cloudflare call. Recheck actual metadata before any future mutation; effective rules, actual costs, TLS and authority remain open. No new read endpoint or token scope is introduced. Use the existing collector for an explicitly authorized fresh inventory.

Artifact verification pins nine individual files from admitted C.3A (including both bundle copies, metafile, CI checkout identity, version/import logs and offline package). It verifies content, not all 40 member identities or the local ZIP envelope. It regenerates the CI-only package through the existing prepareProbe and requires exact bytes of config, fixture, index and both bundles. `package` writes only that already-qualified .invalid package to a new directory. It does NOT generate an active real host, current execution window or live certificate pin, and never invokes Wrangler. The plan pins the real proposed resource names but is NOT a deployable config or grant.

## Synthetic model, not an execution adapter

The controller has an inspect → package → provision → verify → activate → bounded attempts → stop → teardown model with explicitly synthetic authorizations bound to scope and plan digest. No external event file or approval document can activate it. The model enforces ordering, <=2h window, <=50 reserved attempts, <=32 positive receipts, no duplicate attempt ID, one in-flight attempt, counter consistency, unknown outcomes retained and stop, separate C3B-15/16/17 approvals and separate teardown approval (also after expiry). Negative responses alone are not proof of no dispatch; bookends are needed in actual witnesses. A synthetic cost-bound flag is only a simulation input, not a financial guarantee. No external case changes from NOT_RUN. All real mutation/test commands fail closed. No durable live journal, receipt parser, TLS client or cleanup reconciliation implemented in R3-A.

## Remaining R3-B

1. Targeted GET-only effective phase entrypoint and alternate-path/binding inspection using existing authorized token or preserve BLOCKED. No blind ruleset interpretation.
2. Concrete staged provisioning/activation/teardown adapter contract, separate minimal write credential and owner-bound manifest, independently supported exposure/stop bound (USD 10 is not a hard account cap), real resource IDs and before/after checks. Preserve all unrelated resources and full-list replacement semantics, deny before route exposure.
3. Exact server identity procedure and independently approved leaf, local key custody; actual external client using TLS1.3, HTTP/1.1, normal CA/hostname and exact leaf, no retry/redirect/resumption.
4. Qualified live journal, per-case evidence, stop/uncertainty and teardown, separate scope for C3B-15/17. Only after offline adapter and failure qualification seek concrete setup and execution admissions. Do not mark any of the 18 cases PASS from simulation.

All 18 external witnesses NOT_RUN. R2 effective rules, cost exposure, exact setup/activation authority and actual TLS readback still open. No Cloudflare mutation, spend, external invocation, merge or deployment.
