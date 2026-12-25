# CP-CF-001 — Delivery Service Conformance and Evidence

**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-09) open. Not a qualification.  
**Version:** 1.0-draft.4  
**Date:** 2026-12-02

## 1. Inventory and scope

The catalogue in conformance/CATALOGUE.md is preserved in conformance/manifest.json, with stable case IDs, exact titles and expected outcomes. The manifest contains 235 active cases: 166 Core, 40 optional Push, and 29 explicitly separate client/MLS gates (7 formation, 22 MLS/offline/native integration). CP-W001 through CP-W005 and CP-B011 are retired and cannot be reused. Each design or portable runner report MUST account for every active case ID exactly once. The separate independently reviewed evidence package under §6 MUST account for every required (caseID, scope) cell exactly once, including the applicable advertised platform × mode product and explicit NOT_RUN/NOT_SELECTED cells under the reviewed scope rules. NOT_SELECTED is never PASS. No case is silently dropped, no scope multiplicity is collapsed and no runner observation is promoted to an accepted case verdict. Scope and evidence requirements are conservative: where a Core or Push catalogue case includes client or operational behavior, that aspect needs independent evidence as well, in the cell of the subject that section 6.1 names; the twenty-nine explicitly native MLS cases are separately tracked. Evidence classifications in the manifest indicate the principal required evidence, not permission to omit other aspects of the expected result.

The manifest (harness 0.1.7) defines 30 design-suite identities, including the HTTP ingress, append-continuity, recovery and wire-representation suites. Harness commands or results of earlier editions are not admitted for this edition; all current results are explicit. Design-suite results are design evidence only. Related suite pointers are not case coverage assertions. Running a fixture, pure policy, local scaffold, or independent SQLite model MUST NOT turn a normative Delivery Service or client/MLS case into PASS.

## 2. Evidence layers

- Design: OpenAPI, wire fixtures, real cryptographic primitive vectors, policy models and independent SQLite witnesses. Useful regression evidence, not deployed behavior.
- Delivery Service HTTP: a bounded portable runner against an explicitly authorized isolated deployment of the pinned implementation, using fresh synthetic Circle/member/key identifiers and opaque bytes. Public discovery is a read-only probe; a write-enabled run is opt-in. The initial implementation only executes a subset of observable cases. No QR ceremony or MLS validity is implied. A partial observation may disprove a requirement but cannot establish it in full.
- Instrumented Delivery Service: actual transaction, durable restart, clock/expiry, fault-injection, bounded admission, concurrency, storage and ordinary restart/incident evidence against the same implementation. Test controls must be isolated from production, never exposed as public CirclePost endpoints.
- Independent review/native integration: actual custody, byte opacity, privacy/logging, native platform mapping and qualified app/device evidence; no model promotion or unaudited self-attestation. Native client/MLS gates remain separate from server protocol behavior.

Use the same normative cases, fixtures, and result format for every Delivery Service. A real Delivery Service build/configuration and environment must be identified, not assumed from the harness checkout. The first runner is not a complete executable cross-Delivery Service certification system: unimplemented case adapters MUST be reported NOT_RUN, never guessed or manually promoted by an unverified input file.

## 3. Report and gates

Each result has status PASS, FAIL, or NOT_RUN; NOT_RUN requires a reason. Design command results, HTTP probe observations and normative case results are separate arrays. Exact manifest hash, fixture inventory with SHA-256, source-file inventory with SHA-256, git commit/dirty flag, runtime versions, timestamps, mode, and declared target build/environment are included. A report is an evidence record, not a signature or certification. The checked-out source and observed endpoint identity are not the same thing. A dirty checkout or unverifiable target binding is not release evidence.

For each scope, FAIL takes precedence, then NOT_RUN, then PASS only when every required applicable case is proven. Design PASS is a separate gate; Core PASS requires every Core cell that section 6.1 selects: for a Delivery Service review the service cells of 162 cases, for a product review additionally the client cells of 21 cases, so that all 166 Core cases are covered. Push is optional: no positive claim is required for Core-only service. For a positive Push claim, all applicable Push cases and every advertised platform/mode combination must be independently qualified; the initial runner intentionally leaves Push cases NOT_RUN. Client/MLS gates are reported separately and must pass for the corresponding end-to-end product release. A missing, unsupported or failed test cannot be silently dropped. This draft uses NOT_RUN for even unadvertised optional scopes, not a false PASS. No automated certification is issued by the runner, even if an individual gate passes.

The automatedProbe mappings identify observed assertions only. Every normative case in the design or portable runner remains NOT_RUN; observedStatus records any mapped probe result separately. A failed discovery/transport or scenario is an observation requiring interpretation, not a complete normative FAIL or PASS. Dependency failures leave downstream probes NOT_RUN. A nonconforming scaffold returns 501 on discovery and must fail the observed discovery probe. Use the independent review package in section 6 for accepted case evidence.

## 4. Execution safety

Design mode uses no remote endpoint and executes fixed allowlisted commands without shell interpolation. The Delivery Service runner accepts only an explicit canonical HTTPS origin, a declared build/environment, and no redirects. Public probes are bounded by time, body size and request count; no secrets or untrusted raw bodies are emitted. Writes require explicit --allow-sandbox-writes, an isolated disposable namespace and operator permission: synthetic provisioning occupies a live-Circle slot until logical retirement (CP-RL-001 §6); cleanup is best effort. The harness must never target real user Circles, read user data, send actual Push or use public fixture private keys in an external deployment. A fresh key is generated for every synthetic membership. The runner does not deploy or enable any Delivery Service. CI tests only local synthetic data and the fail-closed scaffold.

## 5. Independent qualification procedure

Pin reviewed spec/harness commit, exact candidate Delivery Service build/configuration, environment and supported scopes. Execute design, portable HTTP, instrumented Delivery Service, review and any claimed native suites; preserve exact report, safe logs, source and fixture hashes and reproducible scenario evidence. Cross-check result scope, failure/NOT_RUN counts and provenance; independently review unsupported scope and joint evidence. Re-run changed evidence after any semantic build/configuration change. No certification until all applicable gates, independent security review and release decisions have been satisfied. OI-10 and OI-12 remain explicit release blockers for their own scopes. A Delivery Service may not use a model PASS, capability declaration or self-reported build string as a certificate.

The HTTP ingress rules have 12 Core HTTP gates (CP-H001–H012) and one separate design witness. No live case promotion.

The signed-predecessor Append rules have six Core and six client/MLS cases and two continuity design suites. The portable probe tests signed predecessor and retained retry precedence; these normative cases remain unmapped/NOT_RUN until appropriate actual evidence. The independent retention/closure/resource witnesses exercise their underlying invariants assuming a matching predecessor for genuinely new Appends; they are not complete signed-predecessor Append transactions.

The Delivery Service continuity, execution-fence and Push adapter rules have five Core, six optional Push and one client/MLS case, and three separate design suites. These cases remain NOT_RUN until the actual Delivery Service/native evidence is established. No automatic qualification from authority models or mapper tests.
 
## 6. Independently reviewed case evidence (AC-05 candidate)

The existing runner report is an observation/design record. Passing a mapped HTTP probe remains an observation, not an accepted normative case PASS. A failed/incomplete probe is also not a complete semantic verdict (e.g. unavailable transport); retain its raw outcome separately. No self-reported build string, digest or coverage count qualifies a Delivery Service. The separate review package contract in conformance/review-evidence.md requires out-of-band pinned distinct executor/reviewer Ed25519 keys, exact manifest/source/build/config/environment scope, signed exact bytes, artifact hash/length custody and all case/scope cells. Review-evidence verification never executes supplied code, contacts targets or issues certification. Signature validity authenticates the stated evidence and reviewer assertion, not truth of a semantic observation or actual independence of key custodians. Independent authorized humans establish those facts. The gate cannot convert design/model/fixture evidence into actual PASS. Preserve explicit NOT_RUN and FAIL; optional unselected scope must have an independently reviewed discovery witness, never a false PASS. All mandatory Core, selected native Push Cartesian product and product client/MLS scopes remain release gates. No automatic specification freeze or product certification.

The current edition inventories 235 cases and 30 design commands; all runner normative rows remain NOT_RUN. The independent evidence gate is separate, scope-specific and not a certification.

### 6.1 Which cases apply to which subject

A review has scope `provider` (the Delivery Service alone) or `product` (the Delivery Service and one bound client). The applicable cells follow only from the pinned manifest and the review binding. Neither the executor nor the reviewer chooses them.

**Subject.** The manifest field `subject` says whose behaviour a Core or Push case judges. Without the field, it is the Delivery Service. `client` means the client alone, `both` means each side separately. A cell of the Delivery Service keeps its plain scope (`core` or `push:platform:mode`). A cell of the client adds the suffix `:client`. A `both` case has the service cell first, then the client cell. Every client cell uses the method client-integration.

- In a `provider` review every client cell is NOT_SELECTED. The review then claims nothing about any client, and a client used only to drive the test is a tool, not a subject. For a `both` case the verdict covers only what the Delivery Service does.
- In a `product` review every client cell within the Push limits below is selected and judged against the client build and configuration in the binding. Evidence from another client does not count.

**Push.** The manifest field `push` limits a Push case to the listed `platforms` or `modes`. Without the field, the case applies to every advertised combination. Each advertised combination still has a row for every Push case. A row outside the case's limit is NOT_SELECTED. Within a selected cell, expected text that names only another platform or mode does not apply. One artifact MAY support several cells if it shows the behaviour in each.

**No Push.** CP-P001 has `push.when` = `absent`. It is selected, in scope `push:absent` and with method provider-http, exactly when the binding advertises no Push. For a target with Push it is NOT_SELECTED in every combination. All other Push cases of a target without Push use the scope `push:not-selected` and are NOT_SELECTED.

A NOT_SELECTED row always needs signed actual discovery evidence and an accepted reviewer decision. It never counts as PASS. A case whose cells are all NOT_SELECTED stays unproven for that target, and the review claims nothing about it.
