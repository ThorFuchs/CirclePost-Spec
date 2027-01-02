<!-- circlepost-banner:start -->
<h1 align="center" id="circlepost-protocol">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/identity/dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/identity/light.svg">
    <img alt="CirclePost Protocol" src="docs/identity/light.png" width="100%">
  </picture>
</h1>

[![Validation](https://github.com/ThorFuchs/CirclePost-Spec/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/ThorFuchs/CirclePost-Spec/actions/workflows/validate.yml)
[![Protocol edition 0.1.0-draft.23](https://img.shields.io/badge/protocol-0.1.0--draft.23-9E1B5B.svg)](https://github.com/ThorFuchs/CirclePost-Spec/releases/tag/cp-f3)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

<!-- circlepost-banner:end -->

**A REST protocol for private, end-to-end encrypted Communication Circles, delivered through an untrusted Delivery Service.**

## What CirclePost is

CirclePost lets a small group of two to eight people exchange messages privately. Such a group is called a Circle. There are no accounts, phone numbers or directories: members meet by scanning a QR code or typing a short code. Messages are end-to-end encrypted with MLS ([RFC 9420](https://www.rfc-editor.org/rfc/rfc9420)). The server in between, the Delivery Service, stores the encrypted messages for a limited time and keeps them in order. It cannot read them.

## How the repositories fit together

```text
app + CirclePost-SDK  --- HTTPS /v1 --->  Delivery Service
encrypts and signs                        stores and orders encrypted messages
                                          (CirclePost-Server or CirclePost-Cloudflare)

CirclePost-Spec defines what both sides must do.
```

| Repository | Role |
|---|---|
| **CirclePost-Spec** (this repository) | The protocol: normative text, OpenAPI, test vectors and conformance catalogue |
| [CirclePost-SDK](https://github.com/ThorFuchs/CirclePost-SDK) | The client side: a Rust core with SDKs for Swift, Kotlin and Rust, a command line tool and demo chats |
| [CirclePost-Server](https://github.com/ThorFuchs/CirclePost-Server) | A self-hosted Delivery Service in Swift, and the Circle Monitor app for macOS |
| [CirclePost-Cloudflare](https://github.com/ThorFuchs/CirclePost-Cloudflare) | A Delivery Service on Cloudflare Workers and Durable Objects, with a setup page |
| [CirclePost](https://github.com/ThorFuchs/CirclePost) | The start page, and the [Playground](https://thorfuchs.github.io/CirclePost/playground/): a Mac app that runs the server and several people in one window |

The specification decides. A change to the protocol starts there as a numbered [erratum](spec/errata/README.md), and the implementations follow.

## At a glance

| Item | Value |
|---|---|
| Edition | 0.1.0-draft.23, **frozen baseline F3** (normative freeze 2026-12-25; not a release candidate) |
| API namespace | `/v1` |
| Profiles | formation `circlepost-formation-async-v1`, MLS `circlepost-mls-v1` (RFC 9420, suite 0x0001); optional client admission `circlepost-client-admission-v1` ([CP-CA-001](spec/profiles/CP-CA-001-client-admission.md)) |
| Change process | numbered, owner-approved [errata](spec/errata/README.md); breaking errata need a new edition |
| Qualification | 30 design suites pass; all 235 catalogue cases NOT_RUN; independent security and interop review open; no certification |

## Where to read

The Markdown files below are the normative source. The same text is published as a rendered edition: one page per document with navigation, an HTTP API reference generated from the OpenAPI document, all documents on one page, and a machine-readable `index.json`. Each release tag attaches the rendered edition as a bundle (see [Publication](#publication)).

- [CP-0001](spec/CP-0001-circlepost-protocol.md): the normative protocol.
- The 14 [profiles](spec/profiles/).
- [OpenAPI](schemas/openapi/circlepost-v1.json).
- The [conformance catalogue](conformance/CATALOGUE.md) and the [manifest](conformance/manifest.json).
- The [threat model](spec/THREAT-MODEL.md).
- The [current gates](spec/REVIEW-GATES.md).
- The [open issues](spec/OPEN-ISSUES.md).
- The informative [rationale](spec/RATIONALE.md).

## What applies now

- **Identifiers.** The Delivery Service assigns the CircleID at the first admitted provision. Formation uses `/v1/formations/{formationID}`. There are no per-ID tombstones and no lifetime CircleID ceiling.
- **Client admission.** Optional. Privacy Pass tokens are issued against App Attest, Android Key Attestation or an enrollment token.
- **Durability.** Qualified current-state native durability, with fail-stop incident handling and configurable retention and resource offers.
- **Not provided:** silent whole-domain rollback detection, historical production restore, automatic server resync and deployment.
- **Deployment.** A non-normative deployment envelope is described in [CP-02B](spec/design-notes/CP-02B-deployment-envelope.md).

## Repository layout

| Directory | Content |
|---|---|
| `spec/` | CP-0001, the 15 profiles, design notes, errata, rationale, open issues, review gates, threat model, error codes, MLS engine qualification |
| `schemas/` | OpenAPI and the derived registers `error-codes.json` and `requirements.json` ([README](schemas/README.md)) |
| `test-vectors/` | fixtures and formation vectors, with `SHA256SUMS` |
| `conformance/` | catalogue, manifest, design suites, qualification status and the platform-neutral reference models in `conformance/model/` |
| `tools/` | validators, register, edition and site builders, conformance runner ([design suites](tools/DESIGN-SUITES.md)) |

## Publication

| Output | Content | Built by |
|---|---|---|
| Edition bundle | `index.html` (overview), one page per document, `api.html`, `all.html`, `downloads.html`, `index.json` (every artifact with role, media type, status and SHA-256), `publication-evidence.json`, exact sources under `source/` | `tools/build-specification.py` |
| Documentation site | `editions/<edition>/` (fixed address per edition), `latest/`, `editions.json`; editions listed in `tools/publication/site.json` | `tools/build-site.py` |
| Release | tag `cp-*` (for example `cp-f3`): GitHub release with the bundle as `.tar.gz`, `index.json`, the OpenAPI document, the validation report and `SHA256SUMS` | `.github/workflows/release.yml` |
| GitHub Pages | [the documentation site](https://thorfuchs.github.io/CirclePost-Spec/) | `.github/workflows/pages.yml` |

Machine consumers start at `index.json` of an edition (or `editions.json` of the site), pin the edition and verify every file against its SHA-256; test vectors also against `test-vectors/SHA256SUMS`.

The workflow publishes the site after each release or when it is started by hand, while the repository variable `CIRCLEPOST_PAGES` is `enabled`. Without the variable it only builds the site as an artifact.

Build locally (clean checkout, publication renderer from `tools/publication/requirements.txt`):

    python3 tools/build-specification.py --out /tmp/circlepost-edition   # open /tmp/circlepost-edition/index.html
    python3 tools/build-site.py --out /tmp/circlepost-site

## History

The project was called Circle Delivery API (CDA) up to edition 0.1.0-draft.22; [CP-E01](spec/errata/CP-E01-circlepost-rename.md) maps the old identifiers to the new ones. Earlier editions, decision records, reviews and the removed Go ingress gateway are preserved under the Git tag `cda-history-draft21`; see [HISTORY.md](HISTORY.md). No earlier design PASS is a PASS of this baseline.

## Validate

    npm run validate                 # includes tools/build-registers.py --check
    npm run conformance:design -- --out /tmp/circlepost-design.json
    python3 tools/build-specification.py --out /tmp/circlepost-spec
    python3 tools/validate-baseline.py --publication /tmp/circlepost-spec --out /tmp/circlepost-baseline
    python3 tools/build-site.py --out /tmp/circlepost-site

## Contribute

[CONTRIBUTING.md](https://github.com/ThorFuchs/CirclePost-Spec/blob/main/CONTRIBUTING.md) says how to report something and which checks a change needs, the [changelog](https://github.com/ThorFuchs/CirclePost-Spec/blob/main/CHANGELOG.md) what has changed. Weaknesses in security are [reported privately](https://github.com/ThorFuchs/CirclePost-Spec/blob/main/SECURITY.md).
