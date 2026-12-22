# CP-E06: Client outcomes after lost or refused requests

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Beide annehmen" on the project decision card (2026-12-22: accept CP-E05 and CP-E06, keep draft.23).

**Classification:** clarification, with one new client permission (§1). No route, schema, status code, problem code, fixture or case ID changes, and no Delivery Service behaviour changes. Edition unchanged: **0.1.0-draft.23** (§7).

**Origin:** gate Q2 requires an explicit reconciliation of the 21 challenge findings of the semantic review (tag `cda-history-draft21`, `specification/review/cir-f03b4-q2-challenge/`). This erratum resolves the findings that still need text and records a disposition for all 21 (§6).

Each old text below occurred exactly once in its file before this erratum. Edits to `conformance/CATALOGUE.md` marked "and manifest" apply identically to the `expected` text in `conformance/manifest.json`.

## 1. A record that was never accepted blocks sending without end (MCR-IR01-001, IR02-MC-001, IR05-F001)

### Finding

A client may hold one unresolved prepared record per Circle. Today only two things resolve it: its own echo in the log, or another Member's verified record at the exact next slot. Suppose the record was never accepted because the device was offline for more than 24 hours, the app stopped before sending, the Circle was at capacity (429), or the user cancelled. If no other Member writes, neither event occurs, and the client can never send in that Circle again. In a Circle of two this is an ordinary situation.

### Rule

The existing rules already contain enough evidence. For one MessageID the Delivery Service first looks up a retained record, then checks the 24-hour admission window, then compares the predecessor (CP-RT-001 §3), all in one serialized operation with nonregressing time (CP-RT-001 §2). Hence:

- A 410 `message_id_expired` for the exact retry shows that no matching record is retained and that none can be admitted from then on, including a request still in flight.
- If the record had been accepted earlier and already removed by retention, the head would be greater than the attempt's predecessor.
- An active head that still equals the predecessor therefore shows that the record was never accepted.

A cancelled record must not be sent again, so it could never obtain the 410. The edit to the cancellation paragraph allows one kind of retry that cannot admit it. With `created` at least issuedAt + 86460, a proof is valid only if Delivery Service time is at least issuedAt + 86400, whatever the client clock says.

**`spec/profiles/CP-MLS-001-circle-mls-profile.md`, §9, new paragraph before "A user cancellation cannot recall …"**

Old:

> A user cancellation cannot recall an accepted or in-flight record.

New:

> **Closed admission window.** Nonacceptance of the prepared attempt is also proven when all of the following hold:
>
> 1. the pinned origin answered an exact retry of the attempt (same MessageID, bytes and atHead, fresh proof) with 410 circlepost.message_id_expired;
> 2. a Head or Fetch snapshot requested after that response shows state active and a head equal to the attempt's atHead;
> 3. no AppendReceipt for the attempt and no other conflicting evidence is known.
>
> After the first-admission window of CP-RT-001 §3 has ended, no request carrying this MessageID can be admitted any more, including one still in flight; an acceptance would have advanced the head. This conclusion rests on the conforming nonregressing common log, as successor-slot evidence does, and additionally on the trusted Delivery Service time of CP-RT-001 §2. No single one of these facts and no other error status is sufficient. If the head exceeds atHead, only the successor-slot rule applies. The client MUST persist the disposition durably before it releases the outbox, discard only the staged branch, never reuse burned generations and preserve the original intent. The attempt then no longer counts as unresolved, and the client MAY prepare a new attempt for a still-valid, uncancelled intent under the same rules as after a lost slot; a cancelled intent is not replaced. A later contradictory receipt or record triggers the sticky safety conflict of section 4.
>
> A user cancellation cannot recall an accepted or in-flight record.

**`spec/profiles/CP-MLS-001-circle-mls-profile.md`, §9, cancellation paragraph**

Old:

> After cancellation do not transmit or retry it again; retain the exact attempt for Pull reconciliation.

New:

> After cancellation do not transmit or retry it again, except for an exact retry whose signature parameter created is at least issuedAt + 86460; retain the exact attempt for Pull reconciliation. Because CP-AP-001 §8 accepts created only up to 60 seconds ahead of Delivery Service time, such a retry cannot admit the record: it returns the original receipt if the record was accepted earlier, or 410 circlepost.message_id_expired.

**`spec/profiles/CP-MLS-001-circle-mls-profile.md`, §4**

Old:

> If nonacceptance is established, discard only the losing staged branch

New:

> The closed-admission-window evidence of section 9 is the only other way to establish nonacceptance. If nonacceptance is established, discard only the losing staged branch

**`spec/profiles/CP-RT-001-retention-and-local-ownership.md`, §3**

Old:

> proves nonacceptance under a conforming log, as CP-MLS-001 section 9 defines.

New:

> or the closed-admission-window evidence, proves nonacceptance under a conforming log, as CP-MLS-001 section 9 defines.

**`spec/ERROR-CODES.md`, row message_id_expired**

Old:

> Stop automatic retries; reconcile retained Pull/local state; never silently replace the ID

New:

> Stop automatic retries; reconcile retained Pull/local state. Alone this is no proof of nonacceptance; together with an unchanged head it can release the attempt under CP-MLS-001 §9. Never silently replace the ID

**`spec/ERROR-CODES.md`, row circle_capacity**

Old:

> Respect Retry-After; never replace the MessageID automatically or assume delivery

New:

> Respect Retry-After; never replace the MessageID automatically or assume delivery. If Retry-After exceeds the first-admission window, the attempt is resolved only under CP-MLS-001 §9

**`spec/ERROR-CODES.md`, row payload_too_large**

Old:

> Reduce payload or use another qualified transfer mechanism

New:

> Check the advertised limit before preparing a record and reduce the payload then. For an already prepared Append a 413 does not change or release the attempt: keep its bytes, MessageID and predecessor and resolve it only under CP-MLS-001 §9

**`conformance/CATALOGUE.md`, CP-M016 (and manifest)**

Old:

> different fully verified peer record at exact successor slot proves nonacceptance under consistent log; no reprepare

New:

> different fully verified peer record at exact successor slot, or closed-admission-window evidence (410 message_id_expired for the exact retry, then unchanged active head), proves nonacceptance under consistent log; no reprepare

**`conformance/CATALOGUE.md`, CP-M017 (and manifest)**

Old:

> Fresh protection only after durable losing-slot evidence

New:

> Fresh protection only after durable losing-slot or closed-admission-window evidence

### Limits

- The rule trusts the Delivery Service as far as the existing successor-slot rule does, and also its clock. A malicious or faulty service could answer 410 and hide an accepted record. The consequence is a duplicate or a sticky safety conflict, so availability is at risk, not confidentiality. A Delivery Service can already deny service.
- Release takes at least 24 hours from the MessageID's issue time. Until then the attempt stays blocked and may be retried exactly.
- `maxMessageBytes` is fixed at 65536 (CP-RL-001), so a correctly prepared record never receives a 413 from a conforming origin. If a faulty origin answers 413 instead of 410, the attempt stays blocked until another Member's record resolves it.

### Alternatives considered

- **Keep the block and say so.** Safest reading of the current text and no client change, but a two-person Circle can become unusable for one side after a single day offline.
- **Release only what provably never left the device.** Works without waiting 24 hours, but needs a durable, fenced hand-off to the network layer and does not help after a 429 or a lost response.
- **A new route that asks for the state of a MessageID.** Clearer on the wire, but it is a breaking addition for every Delivery Service and needs no information that the existing routes lack.

## 2. Leave without a received answer (CDA-IR04-M01)

A client that never received the LeaveReceipt cannot know `receiptExpiresAt`, although the text makes the retry depend on it. The edit assigns the deadline check to the Delivery Service and says what the client may conclude.

**`spec/profiles/CP-CL-001-circle-closure.md`, §5**

Old:

> Retry only with a fresh valid RFC 9421 signature and nonce, same origin/Circle, same signed MemberID, exact authorizing keyID, bodyless POST Leave, while now < receiptExpiresAt. Return exactly the original receipt

New:

> While its Leave intent is unresolved, the client MAY repeat the request with bounded backoff, using a fresh valid RFC 9421 signature and nonce, same origin/Circle, same signed MemberID, exact authorizing keyID and bodyless POST Leave. A client without a receipt does not know receiptExpiresAt and MUST NOT guess it; the Delivery Service decides from current state whether the request is the first accepted Leave, an eligible receipt retry or denied. No denial proves departure. For a receipt retry, only while now < receiptExpiresAt, the Delivery Service returns exactly the original receipt

**`conformance/CATALOGUE.md`, CP-L006 (and manifest)**

Old:

> Fresh exact departing-key proof returns immutable own receipt

New:

> Client without a receipt repeats Leave without assuming a deadline or departure; fresh exact departing-key proof returns immutable own receipt

## 3. Turning Push off while offline (IR06-M01)

The text requires an unregister request but does not say what happens when it fails.

**`spec/profiles/CP-PM-001-push-modes.md`, §6**

Old:

> requests unregister from active Circles when authorized and prevents new registration.

New:

> requests unregister from active Circles when authorized and prevents new registration. The unregister request is a durable local intent per Circle: it survives restart and is retried with bounded backoff at later reconciliation opportunities while Push stays disabled, until 204, verified closure, loss of authorization or local abandonment. Until 204 or verified closure the client MUST NOT present the remote subscription as removed. An app that was removed or can no longer authenticate cannot guarantee removal; Pull is unaffected.

**`conformance/CATALOGUE.md`, CP-P030 (and manifest)**

Old:

> opt-in and unregister,

New:

> opt-in and unregister (offline disable, restart, lost DELETE response, local versus confirmed remote state),

## 4. Links between Circles (IR08-C01)

"MUST NOT infer" cannot be observed or tested. The edit prohibits the actions instead and states the limit that §7.7 already implies.

**`spec/CP-0001-circlepost-protocol.md`, §1.2**

Old:

> The Delivery Service MUST NOT infer that memberships in different Circles belong to the same person.

New:

> The Delivery Service MUST NOT create, store, query, use or disclose an association between memberships in different Circles, including through indexes, logs, telemetry or Push tokens. Transient pre-authentication abuse controls under CP-RL-001 §3 are permitted if they keep no permanent per-source record. A running Delivery Service necessarily observes metadata from which its operator could draw such conclusions; CirclePost does not claim to prevent that (Section 7.7).

## 5. Status records

**`spec/OPEN-ISSUES.md`, after the issue table**

Old:

> The 21 challenge findings of the semantic review remain pending explicit reconciliation; they are not accepted merely by this edition.

New:

> The 21 challenge findings of the semantic review are reconciled in CP-E06 §6: 15 are settled in the text, four remain open as qualification evidence and two (CP-W03 applicability) need a further proposal.

**`spec/REVIEW-GATES.md`, row Q2**

Old:

> explicit reconciliation of the 21 open challenge findings and of the open architecture review findings

New:

> explicit reconciliation of the open architecture review findings and of the challenge findings that CP-E06 §6 leaves open

## 6. Disposition of the 21 challenge findings

| Finding | Disposition |
|---|---|
| MCR-IR01-001, IR02-MC-001, IR05-F001 | Resolved by §1 |
| CDA-IR04-M01 | Resolved by §2 |
| IR06-M01 | Resolved by §3 |
| IR08-C01 | Resolved by §4 |
| IR08-C02, IR08-C03 | Resolved by [CP-E05](CP-E05-leftover-text.md) §6 |
| MCR-IR01-002 | Already resolved: the 410 row of ERROR-CODES requires a fresh ID and fresh key material |
| IR02-MC-002 | Already resolved: CP-KL-001 §3.1 fixes the order of the checks |
| MCR-IR01-003 | Already resolved: CP-0001 Appendix G.3 and CP-BR-001 §2 require one compatible offer across the fleet |
| CDA-IR04-R01 | Already resolved: CP-BR-001 §2 no longer requires an external authority |
| IR03-01 | Obsolete: the obligation ledger it concerns was removed |
| IR06-M02 | Retained by decision: CP-PM-001 states the full combination of platforms and modes on purpose |
| IR03-03 | Retained by decision: exact cached retries cost nothing, a rewrapped relay counts, and the bound of 1024 stays (CP-FP-001 §5.3.1) |
| IR03-02, CDA-IR04-M02, IR05-F002, IR05-F003 | Open: need qualification evidence (formation journey, clock assurance, receive transaction, sender bounds) |
| IR07-MACR-001, IR07-MACR-002 | Open: need a separate proposal on which conformance cases apply to which subject (OI-09) |

The 14 architecture review findings in `spec/OPEN-ISSUES.md` are not closed by this erratum. No design evidence becomes a PASS.

## 7. Decision of the owner (accepted 2026-12-22: §1 as recommended, §§2 to 6, edition kept)

1. Accept §1 (recommended), or keep the block and state it explicitly.
2. Accept §§2 to 6, including the two findings retained by decision (IR06-M02, IR03-03).
3. Keep edition 0.1.0-draft.23 (recommended). Nothing on the wire changes, and a client that does not use the new permission stays conforming.

## 8. Commit plan

1. This proposal, without any normative change.
2. After acceptance, one commit with all edits, the regenerated registers, and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-sdk implements the release rule. No change is needed in the Delivery Services.
