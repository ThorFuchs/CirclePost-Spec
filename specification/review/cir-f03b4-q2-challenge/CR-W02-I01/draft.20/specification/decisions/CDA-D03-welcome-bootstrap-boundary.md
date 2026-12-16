# CDA-D03 — V1 Welcome and bootstrap boundary

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D03-welcome-bootstrap-boundary.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review (OI-03 and OI-11); not sealed.  
**Date:** 2026-11-30  
**Contracts:** [CDA-0001](../CDA-0001-circle-delivery-api.md), [CDA-FP-001](../profiles/CDA-FP-001-circle-formation.md).

## Decision candidate

Exclude provider-assisted initial MLS KeyPackage/Welcome exchange from CDA V1. Direct trust is established through personal initiator-to-peer pairing; protected asynchronous artifacts remain out of band under CDA-FP-001. The provider first receives provisioning after complete local trust, actual MLS epoch-1 verification and full authenticated readiness. Provider activation still requires the separate signed confirmation of every roster member. The successor profile refines private local commitments, but preserves technical provider body shape, outer commitment, HTTP signatures, key lifecycle and Circle Log semantics.

## Why

The earlier optional Welcome API would require a recipient-specific mailbox, invitation/credential admission before local readiness, idempotency, expiry, cursor/retention, resource limits, abuse protection and cleanup. The proposed protected OOB carrier keeps actual Welcome consumption and verification before provisioning. Its asynchronous usability and security require real qualification; if insufficient, review a separately bounded transport proposal, not an implicit provider fallback. Adding it after activation would be redundant; adding it before verification would require a different trust and activation protocol. The smaller service better preserves separation of local trust, MLS and delivery. A provider-assisted remote flow could improve reach in a future profile but is not part of this release.

## Exact boundary

- Retain the required negative capability marker welcomeDelivery={"supported":false}; never advertise welcome-delivery in either feature list. This is a deliberate draft-level compatibility marker, not a feature negotiation mechanism.
- Remove both former Welcome operations and their four wire schemas from OpenAPI; remove the design-table sketch. No migration or resource is deployed.
- The retired path, including a trailing slash, always returns the same generic 404 cda.resource_not_found independent of authentication, ID existence or lifecycle state. No Circle lookup, body parsing, nonce consumption, mutation or Push. Infrastructure limits still apply. No alias, replacement mailbox or invitation service.
- A conforming client never sends initial KeyPackages, Welcome or initial formation Commit to CDA, even using Append or Push. The server remains payload-opaque; an authorized malicious client can submit arbitrary bytes, and the Provider is not required or authorized to inspect their MLS type. Never infer actual MLS validation from the provider's HTTP status.
- Failure to transfer or validate artifacts locally is a formation failure, not a reason to provision early or fall back to a server. Follow CDA-FP-001 timing, abort, discard and fresh-attempt rules. No global accounts, identity directory, shared keys or administrator role.

## Qualification and review

Retire the original CDA-W001–W005 catalogue identifiers; use CDA-W006–W010 for negative capability, denial, side effects, client fallback and opacity. Check OpenAPI, capability fixtures, exact SQLite design-table inventory, actual fail-closed Worker route and ordinary scaffold denial. Native QR/local transport, actual MLS KeyPackage/Welcome processing, end-to-end client witnesses, persistent provider concurrency/security and independent review remain required. The scaffold does not advertise any feature and is not conformant. No deployment, merge or production claim.

OI-03 and OI-11 may be closed for V1 scope after review and the contract qualification gates; OI-02 and OI-10 remain independent implementation/MLS gates. A future remote profile requires an explicit reviewed protocol and version decision with a separate threat model, authorization, expiry, retries, quotas and interoperability tests; no implicit change within V1.
