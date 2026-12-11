# CDA-E01 — Local profiles are not identities (PROPOSED)

**Status:** PROPOSED. Not in force. The owner approved the direction on 2026-12-11; the exact text below still needs owner approval before it is applied.
**Classification:** clarification. No wire, provider or client behavior that conforms to F1 changes.
**Affects:** `specification/CDA-0001-circle-delivery-api.md` §1.2 only. No OpenAPI, catalogue, manifest or fixture change.
**Reason:** implementation evidence. The Circle SDK defines local profiles (Circle-SDK `docs/spec/CSDK-LP-001-local-profiles.md`): several local containers of memberships under one operating-system account, which may run in parallel. CDA-0001 §1.2 already forbids global identities. It does not say how such a local grouping relates to the identity boundaries, so implementers could read a profile as an identity that may be sent to a provider.

## Change

In CDA-0001 §1.2, after the paragraph

> A MemberID MUST be unique only within its Circle. The same human may use unrelated MemberIDs and display names in different Circles. The Provider MUST NOT infer that memberships in different Circles belong to the same person.

insert the new paragraph

> A client MAY group memberships locally, for example into local profiles that separate personas or users of one device account. Such a grouping is local application state. Its identifiers and names MUST NOT be sent to the Provider, placed in formation records, QR texts or MLS messages, or used to share keys between memberships. A local grouping is not a protocol identity and does not provide unlinkability: memberships of different local groups on one installation can still be correlated through network metadata and Push tokens (Section 7.7).

## Compatibility

Every F1 implementation already conforms: F1 has no field that could carry a local grouping. The edition identifier stays `0.1.0-draft.20`.

## Application

When approved: apply the paragraph to CDA-0001 §1.2 in one commit, move this file to `specification/errata/CDA-E01-local-profiles-are-not-identities.md` with status IN FORCE and the commit, and list it in `specification/errata/README.md`.
