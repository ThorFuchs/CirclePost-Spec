# CP-E08: Decisions behind the 14 architecture findings

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E08 and approve the design decisions, keep draft.23).

**Classification:** clarification with one new client requirement (§2), status records (§3) and publication text (§4). No route, schema, status code, problem code, fixture or case changes, and no Delivery Service behaviour changes. Edition unchanged: **0.1.0-draft.23** (§6).

**Origin:** gate Q2 requires an explicit reconciliation of the findings AC-F001 to AC-F014 of the architecture review (tag `cda-history-draft21`, `specification/review/AC-01-architecture-review.md`).

Each old text below occurred exactly once in its file.

## 1. Finding

Each of the 14 findings asks for two things: a design decision and evidence from a real implementation. The list in OPEN-ISSUES does not separate them, so it still reads as if the design were undecided.

- **Decisions.** For 12 findings the current text contains the decision that the finding asks for. AC-F005 lacks one part: the client must distinguish the outcomes of a send attempt (§2). AC-F014 lacks a consistent statement on rights (§4).
- **Approval.** The decision records behind AC-F001 to AC-F007 and AC-F011 to AC-F013 (CDA-AC02, CDA-AC03 and CDA-AC05) were kept as candidates "for owner and independent review". The freeze F2 fixed their text but says that it is not an acceptance. The owner's explicit approval was therefore still missing before this erratum.
- **Evidence.** None of the findings has evidence from a real deployment, device or independent reviewer. All 14 stay open for that reason.

## 2. States a client must keep apart (AC-F005)

The finding asks for a distinction between stale and lost attempts and for explicit incomplete history. CP-MLS-001 defines the outcomes but does not say that a client must keep them apart for its user. After CP-E06, "not accepted" is a frequent and harmless outcome, so confusing it with "accepted" or "unresolved" would mislead people.

**`spec/profiles/CP-MLS-001-circle-mls-profile.md`, §9, new paragraph before "A user cancellation cannot recall …"**

Old:

> A user cancellation cannot recall an accepted or in-flight record.

New:

> **What a client may show.** A client MUST keep these local states distinct and MUST NOT present one as another:
>
> - *not sent*: the intent exists only locally and no attempt was prepared;
> - *unresolved*: an attempt was prepared and neither its acceptance nor its nonacceptance is proven;
> - *accepted*: the exact own echo is integrated, which says nothing about receipt or reading by others (CP-DR-001);
> - *not accepted*: nonacceptance is proven under this section, and the original content is still available locally;
> - *history incomplete*: a gap or a blocked record prevents complete processing.
>
> A lost self-update Commit carries no user content and needs no notice. The wording and design are up to the application.
>
> A user cancellation cannot recall an accepted or in-flight record.

## 3. Status of the findings

**`spec/OPEN-ISSUES.md`, introduction of the findings**

Old:

> These findings from the independent architecture review remain open. Each needs the stated resolution or witness before it can be closed.

New:

> The design question behind each finding of the architecture review is decided in the text named below, and the owner approved these decisions with CP-E08. All 14 findings remain open, because the listed evidence is missing. The owner approval is not an independent acceptance, and no design witness counts as evidence.

**`spec/REVIEW-GATES.md`, row Q2**

Old:

> Complete source/obligation review, explicit reconciliation of the open architecture review findings and of the challenge findings that CP-E06 §6 leaves open; no model-as-human acceptance

New:

> Complete independent source/obligation review. The dispositions of the challenge and architecture findings are recorded in CP-E06, CP-E07 and CP-E08; the evidence they name stays open; no model-as-human acceptance

**`spec/THREAT-MODEL.md`, §18**

Old:

> identify remaining cross-profile and deployment risks, including custom-signature HTTP caching, authentication challenge semantics, proof/denial ordering, rotation-key continuity, native Push limitations and MLS availability trade-offs.

New:

> cover custom-signature HTTP caching, authentication challenge semantics, proof/denial ordering, rotation-key continuity, native Push limitations and MLS availability trade-offs. Their design questions are decided; the evidence listed there is missing.

**`spec/OPEN-ISSUES.md`, table of the findings**

Old:

> | ID | Severity / scope | Required resolution / witness |
> |---|---|---|
> | AC-F001 | H / Core HTTP | Decide explicit no-store for all protected responses, intermediary/edge cache bypass and client fresh request policy, including errors and signed GET; prove with a caching proxy and closure/expiry/nonce race. No-store is not physical erasure. |
> | AC-F002 | H / Core HTTP | Define and review applicable challenge semantics, registry/IANA implications and SDK behavior; never suggest Basic/Bearer fallback; test missing/invalid/replayed proof responses. No invented registered scheme. |
> | AC-F003 | H / auth and lifecycle | Formal state × key state × operation × time × proof matrix including non-authorizing historical verification and exact error precedence; explicitly revalidate time within nonce admission, test wait across signature expiry, concurrent prune, deadline and quota edges. |
> | AC-F004 | H / privacy | Specify threat-conscious nondisclosure/error matrix for unknown Circle/member/key, malformed/invalid proof, eligible historical proof and unsupported operation; compare responses including timing/caching. Do not silently choose new status precedence in editorial pass. |
> | AC-F005 | H / client MLS | Owner ratification of availability trade-off versus bounded past-epoch alternatives; genuine mixed-engine traces, stale/losing-Commit UI distinction, explicit incomplete-history and safe resend policy. No automatic recovery or cryptographic guarantee from policy oracle. |
> | AC-F006 | H / key lifecycle | Decide exact within-Circle public-key uniqueness and replacement freshness across current/historical records, proof behavior and conflicts; avoid global directory. Verify rotation after key loss, historical retry and cancellation. |
> | AC-F007 | H / parsing and routing | Define exact accepted target bytes, authority and percent-encoding policy, duplicate field/query rejection, gateway/body limits and fail-closed route precedence; test direct/proxied HTTP/1.1 and HTTP/2. Keep unassigned routes side-effect-free. |
> | AC-F008 | H / recovery | Qualify actual current-state durability, transaction/output boundary, clock, stale execution, restore/admin controls, quarantine and namespace loss under ratified CR-W02 P01/P02. Historical same-Circle restore and universal independent per-operation tickets no longer required. Explicit residual silent whole-domain rollback limit; no model promotion. |
> | AC-F009 | H / optional Push | Verify actual iOS/macOS/Android device behavior and treat both modes as lossy independently of collapse identifiers. Do not advertise a guarantee that modes cannot displace each other. |
> | AC-F010 | H / optional Push | Pin client registration identifier, native target API, audience configuration and error classification together; narrow adapter transport inputs; actual platform credential/secret/log/isolation and device witnesses before advertising. |
> | AC-F011 | M / wire bounds | Decide representable timestamp domain and exact bounded parsing/serialization or prove bounds from accepted operations/time/resource ceiling. Test extreme sequence/cursor/time and header/digest bytes across Swift/Kotlin/TS. |
> | AC-F012 | M / wire semantics | Specify canonical release version syntax, client compatibility/unknown-feature handling, exact response/status/body matrix and executable JSON Schema plus cross-field assertions. Do not equate schema validity with signature/transaction validity. |
> | AC-F013 | M / evidence | Establish independently reviewed full case adapters, scope/applicability and proof-level acceptance, signed custody or equivalent, and exact target binding. Preserve missing cases and avoid automatic certification. |
> | AC-F014 | M / publication | Approve publication rights and attribution separately; complete obligation-level mapping and normative/informative classification; review exact edition with no unresolved mandatory semantic conflict. No external publication in AC-01. |

New:

> | ID | Severity / scope | Decided in | Evidence still needed | Gate |
> |---|---|---|---|---|
> | AC-F001 | H / Core HTTP | CP-AP-001 §14; CP-H001, CP-H002 | A caching proxy in front of a real Delivery Service, with races against closure, expiry and nonce reuse | Q4 |
> | AC-F002 | H / Core HTTP | CP-AP-001 §14; CP-H003, CP-H004 | Client behaviour against missing, invalid and replayed proofs; IANA registration before any standardization | Q4 |
> | AC-F003 | H / auth and lifecycle | CP-AP-001 §§15, 16; CP-H008 to CP-H012 | Real transaction races: waiting across signature expiry, concurrent pruning, deadline and quota edges | Q3, Q4 |
> | AC-F004 | H / privacy | CP-AP-001 §§15, 16; CP-H004, CP-G012 | Comparison of real responses for unknown, invalid and historical proofs, including timing and caching | Q3 |
> | AC-F005 | H / client MLS | CP-MLS-001 §§5, 6, 9; CP-M008, CP-M016 to CP-M018 | Traces with independent MLS engines, long offline periods and lost Commits | Q3, Q4 |
> | AC-F006 | H / key lifecycle | CP-KL-001 §§3.1, 8; CP-A018, CP-A024, CP-C005, CP-C006 | Point validation by the actual library, competing registrations, rotation after key loss | Q3, Q4 |
> | AC-F007 | H / parsing and routing | CP-AP-001 §13; CP-H005 to CP-H007 | Direct and proxied HTTP/1.1 and HTTP/2 against a real Delivery Service | Q4 |
> | AC-F008 | H / recovery | CP-BR-001; CP-B001 to CP-B010, CP-B012 to CP-B017 | Durability, output boundary, clock, stale execution and restore controls of the actual platform; undetected rollback of the whole domain stays an excluded, disclosed limit | Q3, Q4 |
> | AC-F009 | H / optional Push | CP-PM-001 §§1, 4; CP-P018, CP-P030 | Behaviour of actual iOS, macOS and Android devices | Q4 |
> | AC-F010 | H / optional Push | CP-PM-001 §6, CP-PT-001 §6; CP-P025 to CP-P028, CP-T010 | Actual platform credentials, isolation, logs and devices before Push is advertised | Q3, Q4 |
> | AC-F011 | M / wire bounds | CP-0001 Appendix G.1; CP-V002, CP-V003 | Boundary values for sequence, cursor, time, header and digest in every client and Delivery Service parser | Q4 |
> | AC-F012 | M / wire semantics | CP-0001 Appendix G.3, G.4, wire contract; CP-V006 to CP-V008 | The status and field matrix against independently implemented clients and Delivery Services | Q4 |
> | AC-F013 | M / evidence | CP-CF-001 §§6, 6.1; CP-V009, CP-V010 | Adapters for all cases, an independent reviewer and a signed evidence package for an exact target | Q2, Q4 |
> | AC-F014 | M / publication | LICENSE (Apache License 2.0), CP-E08 §4 | Obligation-level mapping and an independent review of the exact edition | Q2 |

The main decisions that the owner approves with this erratum are:

- **Offline use (AC-F005).** Clients keep no keys of earlier epochs. A record that lost its slot is prepared again and is never decrypted late. This protects old content better, and in exchange a busy Circle can make a sender wait.
- **Uniform refusal (AC-F004).** Unknown Circles, Members and keys and invalid proofs all get the same 401. Outsiders learn nothing, and in exchange legitimate clients get little diagnostic help.
- **Private challenge (AC-F002).** `CirclePost-Signature` is an unregistered scheme. Registration is needed only before standardization.
- **Trusted platform (AC-F008).** An undetected rollback of the whole storage domain is a disclosed limit, already approved with the change to CP-BR-001.

## 4. Rights and publication (AC-F014)

The repository is public and its LICENSE is the Apache License 2.0. The published edition nevertheless says that no license grant is implied, and two passages still describe a private repository.

**`tools/build-specification.py`, status section of the published edition**

Old:

> No public release or license grant is implied.

New:

> The specification is licensed under the Apache License 2.0; the license grants no certification and no right to claim conformance.

**`README.md`, "Publication"**

Old:

> To switch on GitHub Pages once the repository is public:

New:

> To switch on GitHub Pages:

**`tools/publication/README.md`, paragraph on building**

Old:

> ; while the repository is private, artifacts and releases stay private.

New:

> . The repository is public, so its releases are public too.

**`tools/publication/README.md`, "Review discipline"**

Old:

> actual implementation evidence and publication/license authorization remain release gates.

New:

> and actual implementation evidence remain release gates. The license is the Apache License 2.0; enabling GitHub Pages and publishing an edition still need the owner’s explicit authorization.

The LICENSE file does not change. This erratum enables no publication: GitHub Pages stays off, and no release tag is created.

## 5. Alternatives considered

- **Close the findings whose decision is made.** Shorter list, but each finding also demands evidence, and closing it would present a design as proven.
- **Leave the list as it is.** Gate Q2 stays blocked on decisions that the text already contains.
- **Make the states of §2 a recommendation.** Leaves applications more freedom, but a client could then show a lost message as sent.

## 6. Decision of the owner (accepted 2026-12-22)

1. Approve the design decisions named in the new table of §3.
2. Accept the client requirement of §2.
3. Confirm the Apache License 2.0 for the specification (§4).
4. Keep edition 0.1.0-draft.23 (recommended), because nothing on the wire changes.

## 7. Commit plan

1. This proposal, without any normative change.
2. After acceptance, one commit with all edits, the regenerated registers, and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-sdk checks that its public states match §2.
