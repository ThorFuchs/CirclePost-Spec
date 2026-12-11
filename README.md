# CirclePost Protocol

**A REST protocol for private, end-to-end encrypted Communication Circles, delivered through an untrusted Delivery Service.**

| Item | Value |
|---|---|
| Edition | 0.1.0-draft.23, **consolidated baseline** (normative freeze; not a release candidate) |
| API namespace | `/v1` |
| Profiles | formation `circlepost-formation-async-v1`, MLS `circlepost-mls-v1` (RFC 9420, suite 0x0001); optional client admission `circlepost-client-admission-v1` ([CP-CA-001](specification/profiles/CP-CA-001-client-admission.md)) |
| Change process | numbered, owner-approved [errata](specification/errata/README.md); breaking errata need a new edition |
| Implementations | Delivery Service: [CirclePost-Server](https://github.com/ThorFuchs/CirclePost-Server) (self-hosted) and [CirclePost-Cloudflare](https://github.com/ThorFuchs/CirclePost-Cloudflare) (deployment example); both are implementations, not part of this specification |
| Client SDK | [CirclePost-SDK](https://github.com/ThorFuchs/CirclePost-SDK) (Rust, Swift, Kotlin) |
| Qualification | 30 design suites pass; all 235 catalogue cases NOT_RUN; independent security and interop review open; no certification |

## Where to read

- [CP-0001](specification/CP-0001-circlepost-protocol.md): the normative protocol.
- The 14 [profiles](specification/profiles/).
- [OpenAPI](specification/openapi/circlepost-v1.json).
- The [conformance catalogue](protocol/PROVIDER-CONFORMANCE.md) and the [manifest](protocol/conformance/manifest.json).
- The [threat model](security/THREAT-MODEL.md).
- The [current gates](specification/REVIEW-GATES.md).
- The [open issues](specification/OPEN-ISSUES.md).
- The informative [rationale](specification/RATIONALE.md).

## What applies now

- **Identifiers.** The Delivery Service assigns the CircleID at the first admitted provision. Formation uses `/v1/formations/{formationID}`. There are no per-ID tombstones and no lifetime CircleID ceiling.
- **Client admission.** Optional. Privacy Pass tokens are issued against App Attest, Android Key Attestation or an enrollment token.
- **Durability.** Qualified current-state native durability, with fail-stop incident handling and configurable retention and resource offers.
- **Not provided:** silent whole-domain rollback detection, historical production restore, automatic server resync and deployment.
- **Deployment.** A non-normative deployment envelope is described in [CP-02B](specification/design-notes/CP-02B-deployment-envelope.md).

## History

The project was called Circle Delivery API (CDA) up to edition 0.1.0-draft.22; [CP-E01](specification/errata/CP-E01-circlepost-rename.md) maps the old identifiers to the new ones. Earlier editions, decision records, reviews and the removed Go ingress gateway are preserved under the Git tag `cda-history-draft21`; see [HISTORY.md](HISTORY.md). No earlier design PASS is a PASS of this baseline.

## Validate

    npm run validate
    npm run conformance:design -- --out /tmp/circlepost-design.json
    python3 scripts/build-specification.py --out /tmp/circlepost-spec
    python3 scripts/validate-baseline.py --publication /tmp/circlepost-spec --out /tmp/circlepost-baseline
