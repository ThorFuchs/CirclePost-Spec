# CDA-CF-001 — Provider Conformance and Evidence

**Status:** Normative candidate, OI-09 review pending  
**Version:** 1.0-draft.4  
**Date:** 2026-12-02

## 1. Inventory and scope

The catalogue in protocol/PROVIDER-CONFORMANCE.md is preserved in protocol/conformance/manifest.json, with stable case IDs, exact titles and expected outcomes. The manifest contains 236 active cases: 167 Core, 40 optional Push, and 29 explicitly separate client/MLS gates (7 formation, 22 MLS/offline/native integration). CDA-W001 through W005 are retired and cannot be reused. Every run MUST account for every active case exactly once. Scope and evidence requirements are conservative: where a Core or Push catalogue case includes client or operational behavior, that aspect needs independent evidence as well; the twenty-nine explicitly native MLS cases are separately tracked. Evidence classifications in the manifest indicate the principal required evidence, not permission to omit other aspects of the expected result.

The historical 16 pre-OI-09 design commands, one harness self-test, one MLS policy design witness and three OI-12/13 design witnesses were the initial executable inventory. The integrated draft.19 manifest/harness 0.1.7 preserves 30 design-suite identities, including the later AC-02–05 suites. Their results are design evidence only. Related suite pointers are not case coverage assertions. Running a fixture, pure policy, local scaffold, or independent SQLite model MUST NOT turn a normative Provider or client/MLS case into PASS.

## 2. Evidence layers

- Design: OpenAPI, wire fixtures, real cryptographic primitive vectors, policy models and independent SQLite witnesses. Useful regression evidence, not deployed behavior.
- Provider HTTP: a bounded portable runner against an explicitly authorized isolated deployment of the pinned implementation, using fresh synthetic Circle/member/key identifiers and opaque bytes. Public discovery is a read-only probe; a write-enabled run is opt-in. The initial implementation only executes a subset of observable cases. No QR ceremony or MLS validity is implied. A partial observation may disprove a requirement but cannot establish it in full.
- Instrumented provider: actual transaction, durable restart, clock/expiry, fault-injection, reservation, concurrency, storage and restore evidence against the same implementation. Test controls must be isolated from production, never exposed as public CDA endpoints.
- Independent review/native integration: actual custody, byte opacity, privacy/logging, native platform mapping and qualified app/device evidence; no model promotion or unaudited self-attestation. Native client/MLS gates remain separate from server protocol behavior.

Use the same normative cases, fixtures, and result format for every Provider. A real provider build/configuration and environment must be identified, not assumed from the harness checkout. The first runner is not a complete executable cross-provider certification system: unimplemented case adapters MUST be reported NOT_RUN, never guessed or manually promoted by an unverified input file.

## 3. Report and gates

Each result has status PASS, FAIL, or NOT_RUN; NOT_RUN requires a reason. Design command results, HTTP probe observations and normative case results are separate arrays. Exact manifest hash, fixture inventory with SHA-256, source-file inventory with SHA-256, git commit/dirty flag, runtime versions, timestamps, mode, and declared target build/environment are included. A report is an evidence record, not a signature or certification. The checked-out source and observed endpoint identity are not the same thing. A dirty checkout or unverifiable target binding is not release evidence.

For each scope, FAIL takes precedence, then NOT_RUN, then PASS only when every required applicable case is proven. Design PASS is a separate gate; Core PASS requires all 167 Core cases in this conservative draft evidence matrix, including joint evidence where specified. Push is optional: no positive claim is required for Core-only service. For a positive Push claim, all applicable Push cases and every advertised platform/mode combination must be independently qualified; the initial runner intentionally leaves Push cases NOT_RUN. Client/MLS gates are reported separately and must pass for the corresponding end-to-end product release. A missing, unsupported or failed test cannot be silently dropped. This draft uses NOT_RUN for even unadvertised optional scopes, not a false PASS. No automated certification is issued by the runner, even if an individual gate passes.

AC-05: the automatedProbe mappings identify observed assertions only. Every normative case in the design or portable runner remains NOT_RUN; observedStatus records any mapped probe result separately. A failed discovery/transport or scenario is an observation requiring interpretation, not a complete normative FAIL or PASS. Dependency failures leave downstream probes NOT_RUN. A nonconforming scaffold returns 501 on discovery and must fail the observed discovery probe. Use the independent review package in section 6 for accepted case evidence.

## 4. Execution safety

Design mode uses no remote endpoint and executes fixed allowlisted commands without shell interpolation. The provider runner accepts only an explicit canonical HTTPS origin, a declared build/environment, and no redirects. Public probes are bounded by time, body size and request count; no secrets or untrusted raw bodies are emitted. Writes require explicit --allow-sandbox-writes, an isolated disposable namespace and operator permission: synthetic provisioning consumes a permanent CircleID reservation even after closure; cleanup is best effort, no rollback of permanent non-use facts. The harness must never target real user Circles, read user data, send actual Push or use public fixture private keys in an external deployment. A fresh key is generated for every synthetic membership. The runner does not deploy or enable the reference Worker. CI tests only local synthetic data and the fail-closed scaffold.

## 5. Independent qualification procedure

Pin reviewed specification/harness commit, exact candidate provider build/configuration, environment and supported scopes. Execute design, portable HTTP, instrumented provider, review and any claimed native suites; preserve exact report, safe logs, source and fixture hashes and reproducible scenario evidence. Cross-check result scope, failure/NOT_RUN counts and provenance; independently review unsupported scope and joint evidence. Re-run changed evidence after any semantic build/configuration change. No certification until all applicable gates, independent security review and release decisions have been satisfied. OI-10 and OI-12 remain explicit release blockers for their own scopes. A provider may not use a model PASS, capability declaration or self-reported build string as a certificate.

AC-02 adds 12 Core HTTP gates (CDA-H001–H012) and one separate design witness. No live case promotion.

AC-03 adds six Core and six client/MLS cases and two continuity design suites (24 total). The existing portable probe now tests signed predecessor and retained retry precedence; new normative cases remain unmapped/NOT_RUN until appropriate actual evidence. Older independent retention/closure/resource witnesses exercise their underlying invariants assuming a matching predecessor for genuinely new Appends; they are not complete AC-03 transactions.

AC-04 adds five Core, six optional Push and one client/MLS case, and three separate design suites (27 total). All new cases remain NOT_RUN until the actual provider/native evidence is established. No automatic qualification from local authority models or mapper tests.
 
## 6. Independently reviewed case evidence (AC-05 candidate)

The existing runner report is an observation/design record. Passing a mapped HTTP probe remains an observation, not an accepted normative case PASS. A failed/incomplete probe is also not a complete semantic verdict (e.g. unavailable transport); retain its raw outcome separately. No self-reported build string, digest or coverage count qualifies a provider. The separate review package contract in protocol/conformance/review-evidence.md requires out-of-band pinned distinct executor/reviewer Ed25519 keys, exact manifest/source/build/config/environment scope, signed exact bytes, artifact hash/length custody and all case/scope cells. Review-evidence verification never executes supplied code, contacts targets or issues certification. Signature validity authenticates the stated evidence and reviewer assertion, not truth of a semantic observation or actual independence of key custodians. Independent authorized humans establish those facts. The gate cannot convert design/model/fixture evidence into actual PASS. Preserve explicit NOT_RUN and FAIL; optional unselected scope must have an independently reviewed discovery witness, never a false PASS. All mandatory Core, selected native Push Cartesian product and product client/MLS scopes remain release gates. No automatic specification freeze or product certification.

The AC-05 edition inventories 236 cases and 30 design commands; all runner normative rows remain NOT_RUN. The independent evidence gate is separate, scope-specific and not a certification.
