# CDA-D02 — Circle Formation and Roster Binding

**Status:** Proposed profile for review; product principles previously accepted.
**Date:** 2026-11-30
**Contract:** [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md)

## Accepted constraints

Accountless, fixed roster, equal peers, independently generated Circle-local Ed25519 authorization keys, separate MLS signing keys, QR/out-of-band trust, no global key directory. The Provider is not a trusted identity authority and never gets MLS secrets.

## Candidate decisions

Use RFC 8785 canonical JSON and domain-separated SHA-256 commitments. All peers personally scan every peer's offer and final ready commitment. Bind provider origin, Circle and formation IDs, exact sorted routing roster and exact MLS epoch-1 state. Creator is a temporary coordinator. Use out-of-band KeyPackages and one common Welcome with embedded ratchet tree; require explicit local full-commitment comparison. Provider recomputes the routing/outer commitment, but not the private MLS transcript. Require each Member's separate RFC 9421 activation; final confirmation and activation are atomic. Abort/expiry close the pending Circle; retry is restricted, no reset or ID reuse.

The 30-minute local ceremony, 24-hour activation deadline, one-Commit initial epoch, BasicCredential binding and explicit abort operation are proposed profile choices introduced by this sprint. They are not IETF requirements. The physical ceremony is deliberately O(n²); larger or remote groups are not the target. Mandatory baseline does not rely on provider-assisted Welcome, Push, or a global identity service. The subsequent [CDA-D03 candidate](CDA-D03-welcome-bootstrap-boundary.md) explicitly excludes provider-assisted bootstrap from V1 without changing the formation transcript.

## Remaining qualification

Review the draft before merge. MLS engine, cipher suite and actual Welcome processing require MLS-00 / OI-10 qualification; OI-03/OI-11 scope review is handled by CDA-D03; OI-04 active leave remains separate. Provider persistence, HTTP/QR parsing, secure storage, limits, and independent security review remain open. No deployment or production conformance claim.
