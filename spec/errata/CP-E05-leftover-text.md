# CP-E05: Leftover text of earlier editions

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Beide annehmen" on the project decision card (2026-12-22: accept CP-E05 and CP-E06, keep draft.23).

**Classification:** editorial. No route, schema, status code, problem code, fixture, case ID or requirement level changes. Every edit makes a passage agree with a rule that is already in force elsewhere in the edition. Edition unchanged: **0.1.0-draft.23** (§8).

**Origin:** reading of edition draft.23 on `main` (5dca761) while reconciling the challenge findings of gate Q2 ([CP-E06](CP-E06-client-outcome-clarifications.md)). It also settles challenge findings IR08-C02 and IR08-C03.

Each old text below occurred exactly once in its file before this erratum.

## 1. Contradictions in CP-AP-001

The remaining-reader row still names the former fixed 90 days, while CP-RT-001 and CP-CL-001 use the configured retention R. The problem-code note still names the former prefix, while the codes in the table carry `circlepost.`.

**`spec/profiles/CP-AP-001-http-authentication.md`, §16, row "current remaining reader"**

Old:

> before closedAt+90d

New:

> before closedAt+R (configured retention, CP-RT-001)

**`spec/profiles/CP-AP-001-http-authentication.md`, §16**

Old:

> All codes in table have cda. prefix.

New:

> All codes in the table carry the circlepost. prefix.

## 2. Case counts and retired IDs

The manifest holds 235 cases (166 Core, 40 Push, 29 Client/MLS) and retires six IDs: CP-W001 to CP-W005 and CP-B011. Some passages still give the counts from before CP-B011 was retired.

**`spec/profiles/CP-CF-001-provider-conformance.md`, §1**

Old:

> The manifest contains 236 active cases: 167 Core, 40 optional Push

New:

> The manifest contains 235 active cases: 166 Core, 40 optional Push

**`spec/profiles/CP-CF-001-provider-conformance.md`, §1**

Old:

> CP-W001 through W005 are retired and cannot be reused.

New:

> CP-W001 through CP-W005 and CP-B011 are retired and cannot be reused.

**`spec/profiles/CP-CF-001-provider-conformance.md`, §3**

Old:

> Core PASS requires all 167 Core cases

New:

> Core PASS requires all 166 Core cases

**`conformance/CATALOGUE.md`, closing note**

Old:

> any of the 236 actual case results

New:

> any of the 235 actual case results

**`conformance/README.md`, design evidence**

Old:

> The report inventories 236 normative cases

New:

> The report inventories 235 normative cases

**`conformance/README.md`, evidence custody**

Old:

> All 236 catalogue IDs are checked against the manifest; retired W001–W005 are never reused.

New:

> All 235 catalogue IDs are checked against the manifest; the retired IDs CP-W001–CP-W005 and CP-B011 are never reused.

**`conformance/README.md`, evidence custody**

Old:

> The inventory holds 236 cases (167 Core, 40 Push, 29 Client/MLS)

New:

> The inventory holds 235 cases (166 Core, 40 Push, 29 Client/MLS)

## 3. Permanent CircleID reservation

Since the Delivery Service assigns the CircleID, no permanent reservation or tombstone exists. CP-RL-001 §6 counts live Circles, and a slot is free again after logical retirement. These passages still describe the older model.

**`spec/profiles/CP-CF-001-provider-conformance.md`, §4**

Old:

> synthetic provisioning consumes a permanent CircleID reservation even after closure; cleanup is best effort, no rollback of permanent non-use facts.

New:

> synthetic provisioning occupies a live-Circle slot until logical retirement (CP-RL-001 §6); cleanup is best effort.

**`spec/profiles/CP-RL-001-resource-limits.md`, §5**

Old:

> Retire counters and routing metadata under CP-RT-001 only after all applicable proof and nonce windows; never delete the permanent non-reuse slot.

New:

> Retire counters and routing metadata under CP-RT-001 only after all applicable proof and nonce windows.

**`spec/profiles/CP-RT-001-retention-and-local-ownership.md`, §5**

Old:

> Atomic retirement MUST NOT permit reprovisioning a tombstoned ID. If storage/backup design cannot support non-reuse, reject new provisioning, not recycle IDs.

New:

> Retirement MUST be atomic: a CircleID is never reissued while any record still holds it. If the storage or backup design cannot guarantee this, reject new provisioning.

**`spec/CP-0001-circlepost-protocol.md`, §5.8**

Old:

> A retired/tombstoned scope with no verification key

New:

> A retired scope with no verification key

**`spec/ERROR-CODES.md`, Problem response requirements**

Old:

> After metadata retirement do not distinguish tombstone from unknown scope.

New:

> After metadata retirement do not distinguish a retired scope from an unknown scope.

**`spec/ERROR-CODES.md`, row 503**

Old:

> namespace lifetime exhaustion may require Delivery Service operator action

New:

> persistent exhaustion of the live-Circle ceiling may require Delivery Service operator action

**`conformance/README.md`, portable probes**

Old:

> a provision may irreversibly consume a lifetime CircleID reservation.

New:

> a provision may occupy a live-Circle slot until logical retirement.

## 4. Provider-specific wording

CP-E01 made the specification provider-neutral. These passages still speak of one platform or of "the Worker".

**`spec/CP-0001-circlepost-protocol.md`, §6.5**

Old:

> , no application-managed historical backups in the initial Cloudflare profile, and

New:

> , no application-managed historical backups, and

**`spec/THREAT-MODEL.md`, §5.7**

Old:

> Pre-authentication admission and abuse protection run at the Cloudflare edge without a separate ingress gateway;

New:

> Pre-authentication admission and abuse protection run before protected processing, without a separate ingress gateway;

**`spec/THREAT-MODEL.md`, §12**

Old:

> do not measure Cloudflare physical overhead, free-tier eligibility, costs,

New:

> do not measure physical platform overhead, costs,

**`spec/profiles/CP-CF-001-provider-conformance.md`, §4**

Old:

> The runner does not deploy or enable the reference Worker.

New:

> The runner does not deploy or enable any Delivery Service.

**`spec/profiles/CP-CL-001-circle-closure.md`, §7**

Old:

> authenticated Durable Object dispatch

New:

> authenticated dispatch

**`spec/profiles/CP-RL-001-resource-limits.md`, §7**

Old:

> The Worker remains fail-closed.

New:

> A Delivery Service remains fail-closed until qualified.

**`spec/profiles/CP-RT-001-retention-and-local-ownership.md`, §6**

Old:

> Worker remains fail-closed until qualified.

New:

> A Delivery Service remains fail-closed until qualified.

**`spec/profiles/CP-PT-001-push-token-protection.md`, §5**

Old:

> The Worker remains fail-closed and MUST NOT advertise Push.

New:

> A Delivery Service that has not qualified Push remains fail-closed and MUST NOT advertise it.

## 5. Stale references

**`spec/ERROR-CODES.md`, row authorization_key_unknown**

Old:

> MUST NOT be emitted by draft.20 or draft.21

New:

> MUST NOT be emitted

**`spec/MLS-ENGINE-QUALIFICATION.md`, Formation transport**

Old:

> Swift-JSON 1.10.0 and exact JCS/Unicode/strict parser qualification

New:

> Qualification of the JSON library pinned by each implementation, including exact JCS, Unicode and strict parsing

**`conformance/README.md`, design evidence**

Old:

> `test-vectors/formation/models`

New:

> `conformance/models/formation`

**`tools/DESIGN-SUITES.md`, formation**

Old:

> `test-vectors/formation/models`

New:

> `conformance/models/formation`

## 6. Threat model claims (IR08-C02, IR08-C03)

The threat model summary leaves out that a stale record blocks the cursor and further sends (CP-MLS-001 §5). It also claims that missing history is detected, although a Delivery Service that withholds the newest entries is not detectable.

**`spec/THREAT-MODEL.md`, §4**

Old:

> - Explicit detection of missing retained history.

New:

> - Explicit detection of observable gaps in retained history. Silent withholding of the newest entries and an equivocating Delivery Service are not detectable by this protocol (Section 5.3).

**`spec/THREAT-MODEL.md`, §16**

Old:

> Strict current-epoch processing explicitly records stale items as unverified, not delivered; a gap

New:

> Strict current-epoch processing explicitly records stale items as unverified, not delivered, blocks at the prior durable cursor and stops new sends (CP-MLS-001 §5); a gap

## 7. Alternatives considered

- **Leave the text for a later edition.** The 90-day value and the "never delete the permanent non-reuse slot" sentence can lead an implementer to the wrong retention or limit behaviour, so waiting has a cost and no benefit.
- **Fix only the two contradictions in §1.** Smaller, but the same files would need another erratum for the rest.

## 8. Decision of the owner (accepted 2026-12-22)

Accept the edits of §§1 to 6 and keep edition 0.1.0-draft.23, because no conforming implementation changes.

## 9. Commit plan

1. This proposal, without any normative change.
2. After acceptance, one commit with all edits, the regenerated registers (`python3 tools/build-registers.py`), and this record set to IN FORCE. The edits were tried on a copy together with those of CP-E06; the pull request records the results.
