# Circle Delivery API (CDA) — Frozen Baseline F1

**A REST protocol and reference provider for private, end-to-end encrypted Communication Circles.**

| Item | Value |
|---|---|
| Edition | 0.1.0-draft.21 — **Frozen Baseline F1** (owner freeze 2026-12-09) with errata E01–E04 (draft.21 by E04, owner approval 2026-12-11) |
| API namespace | `/v1` |
| Profiles | formation `cda-formation-async-v1`, MLS `circle-mls-v1` (RFC 9420, suite 0x0001); optional client admission `cda-client-admission-v1` ([CDA-CA-001](specification/profiles/CDA-CA-001-client-admission.md)) |
| Change process | numbered errata only — [freeze record](specification/decisions/CDA-F1-baseline-freeze.md), [errata](specification/errata/README.md) |
| Reference provider | CircleCloudflare: Worker + Durable Objects, verifier-view ingress ([CDA-D14](specification/decisions/CDA-D14-edge-ingress-without-gateway.md)) |
| Client SDK | [Circle-SDK](https://github.com/ThorFuchs/Circle-SDK) (Swift first) |
| Qualification | 30 design suites pass; all 236 catalogue cases NOT_RUN; independent security/interop review open; no certification |

Read [CDA-0001](specification/CDA-0001-circle-delivery-api.md), the [edition inventory](specification/publication/edition.json), [OpenAPI](specification/openapi/cda-v1.json), the [conformance catalogue](protocol/PROVIDER-CONFORMANCE.md), [manifest](protocol/conformance/manifest.json) and [current gates](specification/REVIEW-GATES.md).

Owner-ratified CR-W02-P01/P02 replace the external per-operation Authority and full empty-Circle reserve with qualified current-state native durability, fail-stop incident handling, stable configurable retention and resource offers. The [historical decision](https://github.com/ThorFuchs/Circle-Delivery-API/blob/7145d8e9bb1d056d956bf5dd93d45c118844153e/specification/review/cir-f03b4-q2-challenge/CR-W02-OWNER-DECISION.md) and [prior-art dossier](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/review/cir-f03b4-q2-challenge/PRIOR-ART-AND-LOCAL-FIRST.md) provide rationale. Immutable SCR14 review input remains 7347b56936b9cdb1ce659cc2d55d05d6521e6974. No silent whole-domain rollback detection, historical production restore, automatic server resync or deployment.

draft.21 ([CDA-E04](specification/errata/CDA-E04-provider-assigned-circle-ids.md)): the provider assigns CircleIDs; formation provisioning, activation and abort use `/v1/formations/{formationID}`; no per-ID tombstones and no lifetime CircleID ceiling. [CDA-E03](specification/errata/CDA-E03-client-admission.md) adds optional client admission (Privacy Pass tokens issued against App Attest, Android Key Attestation or an enrollment token). A non-normative deployment envelope blueprint is [CDA-02B](specification/design-notes/CDA-02B-deployment-envelope.md).

The original draft.20 review subtree under specification/review/cir-f03b4-q2-challenge/CR-W02-I01/draft.20 is historical provenance; the root is authoritative. The 236 active cases, 5 retired IDs, 30 historical suite IDs, 14 AC findings and 949 original requirement candidates remain traceable. Semantic re-adjudication, actual execution and independent review continue after the freeze and enter only through errata. No old design PASS is a successor PASS.
