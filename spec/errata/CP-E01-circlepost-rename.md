# CP-E01: CirclePost – name, provider-neutral specification (edition 0.1.0-draft.23)

**Status:** IN FORCE, 2026-12-11. Owner approval: "Ah, perfekt. Ich gebe das alles so frei" (2026-12-11), including the retirement of B011.

**Classification:** breaking. Wire identifiers, error codes, header names, profile identifiers and hash/KDF domain-separation labels change. A draft.22 implementation and a draft.23 implementation do not interoperate. This erratum therefore opens the new edition **0.1.0-draft.23**. Exact edition equality (§3.3 of the core document) stays.

**Owner direction (2026-12-11):**

> "Also ich würde Circle Post jetzt festlegen und gucken, wie dann alles genau heißt."

> "Cloudflare … Ich würde ihn aus der Spezifikation auf jeden Fall komplett rauslassen … providerunabhängig."

> "Und ja, Server als eigenes CirclePost-Server, das macht super Sinn."

The owner also accepted the document prefix `CP-` and the switch of the domain-separation labels.

## 1. Name

| Element | draft.23 | draft.22 |
|---|---|---|
| Protocol family | **CirclePost** | Circle / Circle Delivery API (CDA) |
| Protocol | **CirclePost Protocol** | Circle Delivery API |
| Core document | **CP-0001 CirclePost Protocol** | CDA-0001 Circle Delivery API |
| Profiles | **CP-AP-001, CP-BR-001, CP-CA-001, CP-CF-001, CP-CL-001, CP-DR-001, CP-FP-001, CP-KL-001, CP-MLS-001, CP-PC-001, CP-PM-001, CP-PT-001, CP-RL-001, CP-RT-001** | CDA-… with the same suffixes |
| Design notes | CP-01A, CP-02B | CDA-01A, CDA-02B |
| Errata | CP-E01 onward (this erratum is the first) | CDA-E01 … CDA-E06 |
| Requirement and case IDs | `CP-A001` … (letter and number unchanged) | `CDA-A001` … |
| Retired IDs | the five retired IDs keep their number with prefix `CP-` | `CDA-…` |

The core terms stay: **Circle** (always singular), **Member**, **Client**, **Formation**, **FormationID**, **CircleID**, **MemberID**.

## 2. Role "Delivery Service"

The server role **Provider** becomes **Delivery Service** throughout the normative text. It is defined as follows: the party that accepts, orders, stores and delivers ciphertext for Circles. It cannot read content and holds no MLS group state. Changes that follow:

- the error code `cda.provider_unavailable` becomes `circlepost.delivery_service_unavailable`;
- in signature components and JSON fields, `providerOrigin` becomes `deliveryOrigin`;
- profile CP-CF-001 is titled "Delivery Service conformance".

The capability document, routes and status codes are unchanged apart from these names.

## 3. Wire identifiers

| Element | draft.23 | draft.22 |
|---|---|---|
| RFC 9421 signature tag | `circlepost-v1` | `cda-v1` |
| Error code namespace | `circlepost.*` (all codes, suffix unchanged except §2) | `cda.*` |
| HTTP headers | `CirclePost-Member-ID`, `CirclePost-Message-ID`, `CirclePost-Admission-Token` | `CDA-…` |
| 401 challenge (WWW-Authenticate) | `CirclePost-Signature realm="circlepost-v1"` | `CDA-Signature realm="cda-v1"` |
| Formation profile | `circlepost-formation-async-v1` | `cda-formation-async-v1` |
| MLS profile | `circlepost-mls-v1` | `circle-mls-v1` |
| Client admission profile | `circlepost-client-admission-v1` | `cda-client-admission-v1` |
| Pairing capability | `circlepost-pair-code-v1` | `cda-pair-code-v1` |
| Push token protection | `circlepost-push-token-v1` | `cda-push-token-v1` |
| Native push target | `circlepost-native-target-v1` | `cda-native-target-v1` |
| Push event | `circlepost.activity` | `circle.activity` |
| OOB envelope format | `circlepost-oob-v1` | `cir-oob-v1` |
| QR text prefix | `CP1:` | `CIR1:` |
| Native push collapse IDs | `circlepost-wakeup`, `circlepost-alert` | `cda-wakeup`, `cda-alert` |
| OpenAPI extension | `x-circlepost-optional-capability` | `x-cda-optional-capability` |
| API path | `/v1` (unchanged) | `/v1` |

## 4. Domain-separation labels

All hash, KDF, HPKE and MLS-Exporter labels move to one prefix:

| draft.23 | draft.22 |
|---|---|
| `CirclePost/1/routing-roster`, `CirclePost/1/roster-commitment`, `CirclePost/1/MLS-log`, `CirclePost/1/push-token` | `CDA/1/…` |
| `CirclePost/formation/1/<purpose>` (invitation, acceptance, transfer, intended-manifest, formation-context, finalization-start, bound-roster, qr-init, readiness …) | `CIR/async/1/<purpose>` |
| `urn:circlepost:…` | `urn:cir:…` |

Every test vector and fixture that depends on these labels is regenerated from its recipe. No algorithm or encoding changes; JSON objects whose keys change (`deliveryOrigin`) re-sort under JCS.

## 5. Provider-neutral specification

The normative and informative specification names no hosting platform.

1. Core document §11 "Cloudflare reference provider" and the reference row in the front matter are removed. They are replaced by a neutral §11 "Deployment": a Delivery Service MAY be run as a managed service or self-hosted. The requirements, not the platform, define conformance.
2. Design note CP-02B "Deployment envelope" is rewritten without platform names. The Cloudflare-specific material (Worker, Durable Objects, Access) moves to the CirclePost-Cloudflare repository as deployment documentation.
3. CP-BR-001 replaces "the initial Cloudflare profile" with neutral operator obligations. Platform qualification (former case B011) becomes a deployment-specific check outside the catalogue: B011 is retired.
4. CP-01A, the threat model and the references drop platform mentions. Statements about stored secrets apply to "the Delivery Service operator".

## 6. Repository layout of the specification

The specification repository becomes **CirclePost-Spec** and holds only the specification and what is needed to verify it:

```
spec/          CP-0001, profiles/, design-notes/, errata/, RATIONALE, OPEN-ISSUES, REVIEW-GATES
schemas/       OpenAPI, JSON Schemas ($id https://circlepost.org/schemas/0.1/…), error-codes.json, requirements.json
test-vectors/  vectors and fixtures with SHA256SUMS
conformance/   catalogue, design suites, qualification status
tools/         build, validation and publication scripts
```

Implementations leave the repository:

- the Node local harness and the backup lab go to **CirclePost-Cloudflare**;
- the Swift Delivery Service and the monitor go to **CirclePost-Server**;
- the SDKs stay in **CirclePost-SDK**.

Each edition tag publishes a release bundle with the rendered documents, schemas, vectors and checksums.

## 6a. Completion notes (applied with this erratum)

- The OOB envelope format, the QR text prefix, the native Push collapse IDs and the OpenAPI extension name in the §3 table follow the same rule ("every CirclePost wire identifier") and were renamed with it.
- The RFC 9421 signature label in the request vector and probes is `sig` (the label is not a CirclePost identity, CP-0001 §5).
- Example hosts use `delivery.example`.
- Historical identifiers stay as they are: the errata CDA-E01–CDA-E06, decision records (CDA-D…, CDA-AC…, CIR-D…), the freeze record CDA-F1, the review model names CIR-F02A/F02B/F03B and the Git tag `cda-history-draft21`.
- The repository restructuring of §6 was carried out after the owner renamed the repositories (2026-12-12):
  - The 30 design suites stay in the specification repository. They run against platform-neutral reference models in `conformance/model/`: the policy models, the SQL storage model, a fail-closed route model (`route-model.ts`) and a copy of the backup lab. These are executable parts of the specification, not a Delivery Service. The Worker and Durable Object checks moved to the CirclePost-Cloudflare tests.
  - The route model answers unimplemented `/v1` routes with `501 circlepost.reference_model_incomplete`, an implementation diagnostic outside the client error contract.
  - `schemas/error-codes.json`, `schemas/requirements.json` and `test-vectors/SHA256SUMS` are derived by `tools/build-registers.py` and checked by `npm run validate` and the baseline validator.
  - The formation wire schemas stay next to their vectors in `test-vectors/formation/`. The `$id` scheme `https://circlepost.org/schemas/0.1/…` is introduced once the domain is secured; until then schema identity is the path in this repository at an edition tag.

## 7. Not changed

- 13 operations, 17 schemas, routes, status codes, limits, field sets and encodings.
- The catalogue cases, except that B011 is retired (§5.3): 235 active cases and 6 retired IDs instead of 236 and 5.
- 30 design suites and 14 profiles.
- Qualification stays NOT_RUN. Certification stays NONE. No conformance is claimed.

## 8. Implementation order after approval

1. Spec repository: apply §§1–6, regenerate vectors, run validate-baseline (counts updated) and a twice-identical publication build.
2. Rename the repositories: Circle-Delivery-API → CirclePost-Spec, Circle-SDK → CirclePost-SDK, CircleCloudflare → CirclePost-Cloudflare; create CirclePost-Server. The owner performs the renames on GitHub.
3. SDK and servers follow draft.23: Rust, Swift, Kotlin, Swift Delivery Service, Node harness. Interop runs are repeated.
4. Then client admission (S14b step 4).
