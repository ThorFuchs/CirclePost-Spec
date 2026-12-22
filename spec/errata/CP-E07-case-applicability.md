# CP-E07: Which conformance cases apply to which subject

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E07, keep draft.23).

**Classification:** evidence contract (CP-CF-001). No route, schema, status code, problem code, wire fixture, case ID, title or expected outcome changes, and no behaviour of a Delivery Service or client changes. What a review must show changes. Edition unchanged: **0.1.0-draft.23** (§6).

**Origin:** challenge findings IR07-MACR-001 and IR07-MACR-002 of gate Q2, left open by [CP-E06](CP-E06-client-outcome-clarifications.md) §6 (OI-09).

## 1. Finding

**Push cases that cannot apply (IR07-MACR-001).** A review must judge every Push case for every advertised combination of platform and mode. Some cases describe something else: CP-P001 expects a service without Push, CP-P014 a visible alert, CP-P017 a mapping for FCM. For a target that offers only silent APNs hints, these rows have no true answer. Reviewers would either invent a PASS or never reach one.

**Client duties in a service review (IR07-MACR-002).** Core PASS requires all 166 Core cases. Four of them describe only the client, such as CP-W009 and CP-E006, and others describe both sides. A review of a Delivery Service alone must leave its client binding empty, so it has no subject for these duties. Such a review can never pass honestly.

## 2. Rule

Two optional fields in `conformance/manifest.json` say what a case applies to. The manifest is pinned by its hash, so neither the executor nor the reviewer can change the result. Every row stays visible. The existing outcome NOT_SELECTED, which needs discovery evidence and an accepted reviewer decision, marks the rows that do not apply.

**`spec/profiles/CP-CF-001-provider-conformance.md`, §3**

Old:

> Core PASS requires all 166 Core cases in this conservative draft evidence matrix, including joint evidence where specified.

New:

> Core PASS requires every Core cell that section 6.1 selects: for a Delivery Service review the service cells of 162 cases, for a product review additionally the client cells of 21 cases, so that all 166 Core cases are covered.

**`spec/profiles/CP-CF-001-provider-conformance.md`, §1**

Old:

> where a Core or Push catalogue case includes client or operational behavior, that aspect needs independent evidence as well;

New:

> where a Core or Push catalogue case includes client or operational behavior, that aspect needs independent evidence as well, in the cell of the subject that section 6.1 names;

**`spec/profiles/CP-CF-001-provider-conformance.md`, §6, new subsection 6.1 after the end of the section**

Old:

> The independent evidence gate is separate, scope-specific and not a certification.

New:

> The independent evidence gate is separate, scope-specific and not a certification.
>
> **6.1 Which cases apply to which subject**
>
> A review has scope `provider` (the Delivery Service alone) or `product` (the Delivery Service and one bound client). The applicable cells follow only from the pinned manifest and the review binding. Neither the executor nor the reviewer chooses them.
>
> **Subject.** The manifest field `subject` says whose behaviour a Core or Push case judges. Without the field, it is the Delivery Service. `client` means the client alone, `both` means each side separately. A cell of the Delivery Service keeps its plain scope (`core` or `push:platform:mode`). A cell of the client adds the suffix `:client`. A `both` case has the service cell first, then the client cell. Every client cell uses the method client-integration.
>
> - In a `provider` review every client cell is NOT_SELECTED. The review then claims nothing about any client, and a client used only to drive the test is a tool, not a subject. For a `both` case the verdict covers only what the Delivery Service does.
> - In a `product` review every client cell within the Push limits below is selected and judged against the client build and configuration in the binding. Evidence from another client does not count.
>
> **Push.** The manifest field `push` limits a Push case to the listed `platforms` or `modes`. Without the field, the case applies to every advertised combination. Each advertised combination still has a row for every Push case. A row outside the case's limit is NOT_SELECTED. Within a selected cell, expected text that names only another platform or mode does not apply. One artifact MAY support several cells if it shows the behaviour in each.
>
> **No Push.** CP-P001 has `push.when` = `absent`. It is selected, in scope `push:absent` and with method provider-http, exactly when the binding advertises no Push. For a target with Push it is NOT_SELECTED in every combination. All other Push cases of a target without Push use the scope `push:not-selected` and are NOT_SELECTED.
>
> A NOT_SELECTED row always needs signed actual discovery evidence and an accepted reviewer decision. It never counts as PASS. A case whose cells are all NOT_SELECTED stays unproven for that target, and the review claims nothing about it.

## 3. Manifest fields

Cases without a field keep the earlier meaning: the Delivery Service is the subject, and every advertised Push combination applies. The 29 client/MLS cases do not change.

**`subject`: `client`** (8 cases)

| Case | Title |
|---|---|
| CP-A005 | MLS key separation |
| CP-W009 | No client fallback |
| CP-L012 | Terminal client state |
| CP-E006 | Client presentation and uncertainty |
| CP-P010 | Push permission denied |
| CP-P019 | Foreground and tap behavior |
| CP-P021 | Delayed/duplicate/reordered hints |
| CP-P029 | Bounded optional reconciliation |

**`subject`: `both`** (21 cases). A case is listed when its expected outcome puts a duty on the client that the Delivery Service cannot enforce.

| Case | Title | Client side |
|---|---|---|
| CP-A001 | Circle-local authorization key | the client creates a separate key per Circle |
| CP-A003 | Private-key custody | the client never sends the private key |
| CP-A011 | KeyID and nonce encoding | the client creates the identifiers from random octets |
| CP-A023 | Lost-key recovery | the client starts a fresh formation after losing the key |
| CP-G001 | Public capability discovery | the client rejects an old edition or profile |
| CP-R009 | Local ownership | the client stores durably before it advances the cursor |
| CP-W006 | Negative capability marker | the client rejects contradictory discovery |
| CP-L006 | Lost response | the client assumes neither a deadline nor a departure |
| CP-F007 | Unanimous atomic activation | the client does not treat a lost response as nonacceptance |
| CP-F010 | Terminal retry | the client does not treat a generic denial as terminal |
| CP-F012 | Malicious metadata | the client keeps its pinned local agreement |
| CP-B015 | Uncertain operation outcome | the client infers no nonacceptance from an uncertain outcome |
| CP-V001 | Strict wire JSON | the client parses JSON strictly |
| CP-V002 | Exact sequence domain | the client handles sequences exactly |
| CP-V003 | UTC and deadline domain | the client handles time values exactly |
| CP-V006 | Exact edition compatibility | the client accepts only allowed editions |
| CP-V007 | Discovery feature contract | the client validates the whole offer |
| CP-P020 | Permission and capability | the client works without permission or background mode |
| CP-P024 | User-visible settings | the client supplies the texts and the Android channel |
| CP-P025 | Native target profile | the client registers again after a target change |
| CP-P030 | Actual platform registration and loss | the client handles registration, loss and opt-out on the device |

**`push`** (8 cases)

| Case | Title | Applies to |
|---|---|---|
| CP-P001 | Delivery Service without Push | no Push advertised (`when`: `absent`) |
| CP-P014 | Generic alert privacy | generic-alert (`modes`) |
| CP-P015 | Background wake-up privacy | background-wakeup (`modes`) |
| CP-P016 | APNs mapping | apns (`platforms`) |
| CP-P017 | FCM mapping | fcm (`platforms`) |
| CP-P019 | Foreground and tap behavior | generic-alert (`modes`) |
| CP-P023 | Android stable API | fcm (`platforms`) |
| CP-P024 | User-visible settings | generic-alert (`modes`) |

Resulting selected cells:

| Review | Selected cells |
|---|---|
| Delivery Service without Push | 163: 162 Core service cells and CP-P001 |
| Delivery Service and client, all four Push combinations | 368: 162 Core service, 21 Core client, 29 client/MLS and 156 Push cells |

## 4. Matching text and tools

**`conformance/review-evidence.md`, status line**

Old:

> W03 applicability and joint-client binding remain unresolved; the verifier

New:

> Applicability and client binding follow CP-CF-001 §6.1; the verifier

**`conformance/review-evidence.md`, Trust and scope**

Old:

> For selected Push, conservatively require every Push case for every advertised platform × mode combination; all required client/MLS cases are included for a product scope. More precise applicability predicates require separately reviewed revisions, not undocumented omissions.

New:

> For selected Push, list every Push case for every advertised platform × mode combination and select it as CP-CF-001 §6.1 defines; all client/MLS cases are selected for a product scope. A change to these predicates requires a numbered erratum, not an undocumented omission.

**`conformance/review-evidence.md`, Package and signatures**

Old:

> scope (core, client-mls, push:platform:mode, or push:not-selected)

New:

> scope (core, core:client, client-mls, push:platform:mode, push:platform:mode:client, push:absent, or push:not-selected)

**`conformance/review-evidence.md`, Package and signatures**

Old:

> with each selected Push case expanded by ASCII-sorted platform and then ASCII-sorted mode. With no selected Push use one push:not-selected cell per Push case;

New:

> with each selected Push case expanded by ASCII-sorted platform and then ASCII-sorted mode, and the service cell before the client cell. With no selected Push use one push:absent cell for CP-P001 and one push:not-selected cell per other Push case;

**`conformance/review-evidence.md`, Package and signatures**

Old:

> Methods must equal the manifest's primary evidenceRequired field for PASS/FAIL;

New:

> Methods must equal the manifest's primary evidenceRequired field for PASS/FAIL, except that a client cell uses client-integration;

**`conformance/CATALOGUE.md`, evidence note**

Old:

> W03 applicability remains open.

New:

> CP-CF-001 §6.1 and the manifest fields `subject` and `push` define which cases apply to which review.

**`spec/OPEN-ISSUES.md`, row OI-09**

Old:

> actual independent qualification OPEN; W03 applicability unresolved

New:

> applicability defined in CP-CF-001 §6.1; actual independent qualification OPEN

**`spec/OPEN-ISSUES.md`, after the issue table**

Old:

> 15 are settled in the text, four remain open as qualification evidence and two (CP-W03 applicability) need a further proposal.

New:

> 15 are settled in the text and four remain open as qualification evidence; the last two (case applicability) are resolved by CP-E07.

`conformance/review-policy.mjs` derives the cells from the two fields. `conformance/evidence.mjs` rejects unknown field values. `tools/validate-review-evidence.mjs` gains fixed expected cells for the examples of §1 and rejection tests: a client PASS in a service review, a missing client row, an applicable case marked NOT_SELECTED, a PASS outside the platform, and evidence bound to another client build.

## 5. Alternatives considered

- **Name a reference client for service reviews.** The service review could then cover all 166 cases, but its result would depend on a client that the operator does not provide, and it would suggest a claim about clients in general.
- **Move the four client cases to the client/MLS group.** Simpler for those four, but the group sizes and families change, and the 21 mixed cases stay unresolved.
- **A new outcome NOT_APPLICABLE chosen by the reviewer.** More flexible, but two reviewers could decide differently, and the signed format would change.

## 6. Decision of the owner (accepted 2026-12-22)

1. Accept the rule of §2 and the assignment of §3.
2. Keep edition 0.1.0-draft.23 (recommended), because nothing on the wire and no required behaviour changes.

The consequence to accept: a passed review of a Delivery Service says nothing about any client. Only a product review covers the client duties.

All actual cases remain NOT_RUN. This erratum qualifies neither the verifier nor any implementation.

## 7. Commit plan

1. This proposal, without any normative change.
2. After acceptance, one commit with the text, the manifest fields, the tools and the regenerated registers, and this record set to IN FORCE.
