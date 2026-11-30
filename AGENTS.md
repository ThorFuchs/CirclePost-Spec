# Repository instructions

## Mission

Maintain the Circle Delivery API (CDA): a small, interoperable REST Delivery Service contract for private, end-to-end encrypted Communication Circles, plus a Cloudflare reference provider.

## Source of truth

- Normative protocol: `specification/CDA-0001-circle-delivery-api.md`.
- Machine-readable API: `specification/openapi/cda-v1.json`.
- Accepted architecture decisions: `specification/decisions/`.
- Unresolved decisions: `specification/OPEN-ISSUES.md`.
- Provider behavior: `protocol/PROVIDER-CONFORMANCE.md`.
- Threat model: `security/THREAT-MODEL.md`.

When documents disagree, do not silently infer precedence. Record the inconsistency and update the normative specification, OpenAPI and fixtures together.

## Non-negotiable boundaries

1. The provider is an MLS Delivery Service, not an MLS endpoint.
2. The provider MUST NOT decrypt MLS payloads or hold MLS group secrets.
3. No global user accounts, global user directory, social graph or shared application-domain database.
4. Circle-scoped MemberIDs and authorization only; no cross-Circle identity correlation by design.
5. The Circle log is persistent, ordered and non-destructive within its declared retention.
6. Pull is mandatory and authoritative. Push is optional, content-free and best effort.
7. Push is part of CDA /v1, not a separate protocol or version.
8. No domain semantics such as JournalItem, task, agreement, horse, matter or responsibility in this repository.
9. Never advertise conformance for unimplemented behavior.
10. Never deploy resources, create provider credentials or claim production/security qualification without explicit authorization and evidence.

## Engineering discipline

- Keep normative requirements separate from Cloudflare implementation details.
- Use MUST / MUST NOT / SHOULD / SHOULD NOT / MAY consistently.
- Update the OpenAPI document and wire fixtures whenever an externally observable contract changes.
- Preserve exact byte semantics for opaque message payloads.
- Treat sequence numbers as unsigned decimal strings at the JSON boundary.
- Make append idempotent and cursor gaps explicit.
- Fail closed when authentication or cryptographic profile details are unresolved.
- Add negative tests for authorization, replay, cross-Circle access, payload limits, retention gaps and Push leakage.
- Record exact toolchain versions and test results. Do not claim tests that were not run.

## Scope discipline

The current draft intentionally leaves authentication proof format, Circle formation/roster binding, Welcome lifecycle, retention defaults, resource limits and exact provider credential storage open. Do not fill these gaps by guesswork. Resolve them through explicit decision records.
