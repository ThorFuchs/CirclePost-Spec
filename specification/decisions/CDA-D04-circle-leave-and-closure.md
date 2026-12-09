# CDA-D04 — Terminal fixed-roster Circle Leave and Closure

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D04-circle-leave-and-closure.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Product principle approved by owner 2026-11-30; detailed CDA-CL-001 candidate for review, not sealed.  
**Contract:** [CDA-CL-001](../profiles/CDA-CL-001-circle-closure.md)

## Product decision

A Circle is the fixed roster and its communication history, not a container whose membership can be silently edited. Any current Member can leave itself; the first Leave ends active communication for all. No administrator, majority vote, in-place MLS member removal or reopen. Remaining Members can read retained history and relinquish their own access. A successor requires fresh local trust, IDs and MLS state. Availability loss due to an intentional or compromised Member is an explicit trade-off; no protocol can guarantee local erasure or prevent a malicious Member from copying information.

## Candidate detail decisions

- Bodyless signed self-Leave. One atomic first-closure transaction freezes finalHead/closedAt, revokes all departing keys, cancels every pending rotation, revokes pending replacement keys, removes all Circle Push subscriptions and stores an immutable per-Member receipt. Subsequent self-Leaves do not change closure facts.
- Remaining current active keys are frozen read-only plus own Leave, without further key rotation. This deliberately sacrifices repair/rotation of historical access for a narrow terminal API; no key recovery. All Append retries after closure fail; reconcile lost Append responses via retained Pull, which may be incomplete.
- Exact departure key may prove receipt eligibility with a fresh nonce for 24 hours after its own departure, strictly non-sliding. No historical-key operational authorization; no live data in receipt. 24 hours is a proposed CDA default, not an RFC requirement or log retention promise. After that, lost outcome may remain unconfirmed.
- Head and Fetch expose closure state/time consistently, including empty logs; final head never changes, retention floor may. Pull rather than Push is authoritative. Previously admitted in-flight operations may finish delivery; they do not authorize any post-closure mutation/read snapshot. No new Push admission, no guaranteed closure alert.
- This is transport closure, not an MLS Remove Commit or proof of human consent. Retention/deletion, quota/cost, backup rollback and actual client/Provider qualification remain separate (OI-05/06/09/10/12).

## Review and evidence

Review exact operation and error precedence, receipt window, no closed rotation, no Append retry and Push admission boundary. Validate OpenAPI and fixtures, reusable policy, bodyless Ed25519 primitive, rollback and competing SQLite transaction orderings. Actual authenticated provider and real-device/MLS qualification remain NOT_RUN until separately demonstrated. No deployment, merge or production conformance claim.
