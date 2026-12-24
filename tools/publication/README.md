# Independent CirclePost specification publication

The CirclePost specification is published as a W3C-style, standards-oriented HTML edition with IETF BCP 14 requirement vocabulary. The output is an independent internal edition, not a W3C Editor's Draft/Recommendation, IETF Internet-Draft or RFC. No W3C/IETF endorsement, patent commitment, license grant or public publication is implied. ReSpec and the RFC Editor's style guide inform the presentation; this offline builder does not use a remote ReSpec runtime or claim W3C pubrules compliance.

## Source and edition

The Markdown documents are the authoritative source text. `edition.json` identifies edition 0.1.0-draft.23 and its 21 documents: the main body, 14 profiles, the normative error, conformance and threat-model documents, and three informative documents (open issues, MLS engine qualification plan, review gates), with a provisional external reference classification. The builder renders full documents (no summaries or parallel normative rewrite), retains the exact source files and machine-readable contracts in the bundle, assigns stable document/numbered section anchors and case IDs, and provides a table of contents, status, scope and categorized references. `requirement-families.json` maps each of the 235 catalogue cases exactly once into 14 stable requirement families. This is a coverage index, not complete one-to-one traceability of every normative obligation; AC-F014 remains open. Any conflicting requirement is a review blocker, not silently overridden by the HTML renderer.

## Output

`tools/build-specification.py` writes one edition bundle, flat and with relative links only:

| File | Content |
|---|---|
| `index.html` | overview: edition, freeze, status, documents grouped by scope, conformance scope |
| `<document-id>.html` | one page per edition document (21), with document navigation and section list |
| `<note-id>.html` | rationale, design notes, errata and freeze records, history and repository notes |
| `api.html` | HTTP API reference rendered from the OpenAPI document (informative view of a normative artifact) |
| `all.html` | all 21 documents, requirement-family crosswalk and references on one page |
| `families.html`, `references.html`, `downloads.html` | crosswalk, bibliography, artifact table |
| `index.json` | machine-readable index (schema version 1): documents, notes and artifacts with path, role, media type, status (`frozen`, `derived`, `informative`) and SHA-256 |
| `publication-evidence.json` | source commit and tree, renderer versions, hashes of every page and source snapshot |
| `source/` | exact source snapshots, including the complete `test-vectors/` tree so that `SHA256SUMS` verifies inside the bundle |

Rendering only adds navigation and links: every page keeps the rendered text of its Markdown source (text conservation is checked), and every internal link and anchor is checked by `validate-baseline.py`. The one exception is the banner and badge block at the top of the repository README: an edition carries no images, so the page shows the banner's alternative text as its heading. Markdown links between sources become links between pages.

`tools/build-site.py` assembles the versioned site from the editions in `site.json`: `editions/<edition>/`, `latest/`, `editions.json`, `404.html`, `build-info.json` and an entry page that leads app developers, operators and reviewers to their first documents. The current edition is built from the checkout; older editions from their release tag with their own builder. The entry page names the tag, the commit and the last erratum in force, because the site includes errata that came after the release bundle.

## Shared design

`tools/frame/` is a copy of the frame that all CirclePost sites share: colours, header and checks. `SOURCE` names the commit of the repository `CirclePost` it was taken from, and CI compares the files with `SHA256SUMS`. Do not edit the copy. An edition embeds the colours and a strip of links as plain HTML, so it still loads nothing and `validate-baseline.py` still refuses scripts, images and stylesheets in it.

## Reproduce

On a clean checkout, with Git and Python 3.10+:

```sh
python3 -m venv /tmp/circlepost-spec-venv
/tmp/circlepost-spec-venv/bin/python -m pip install --require-hashes --only-binary=:all: -r tools/publication/requirements.txt
/tmp/circlepost-spec-venv/bin/python -m pip install jsonschema==4.26.0
/tmp/circlepost-spec-venv/bin/python tools/build-specification.py --out /tmp/circlepost-spec
/tmp/circlepost-spec-venv/bin/python tools/build-specification.py --out /tmp/circlepost-spec-repeat
diff -qr /tmp/circlepost-spec /tmp/circlepost-spec-repeat
/tmp/circlepost-spec-venv/bin/python tools/validate-baseline.py --publication /tmp/circlepost-spec --out /tmp/circlepost-baseline
```

To see the whole site at `localhost:8000/CirclePost-Spec/`:

```sh
/tmp/circlepost-spec-venv/bin/python tools/build-site.py --out /tmp/circlepost-site/CirclePost-Spec
python3 tools/frame/check.py /tmp/circlepost-site/CirclePost-Spec /CirclePost-Spec/
python3 -m http.server 8000 --directory /tmp/circlepost-site
```

The two builds must be identical. `validate-baseline.py` checks the sources, schemas, fixtures, catalogue and the built publication, and writes `validation-report.json` to its new `--out` directory. Open `index.html` (or `all.html`) in the output directory. Keep the bundled source directory alongside it for links and exact-version review. Every output directory must be new. No external runtime scripts, remote CSS or network calls are required to read the HTML. The dependency installation is build-only; no runtime Delivery Service dependency. GitHub Actions runs the same steps in a separate publication job and also assembles the site. A release tag `cp-*` attaches the bundle to a GitHub release (`.github/workflows/release.yml`). GitHub Pages deployment (`.github/workflows/pages.yml`) stays off until the owner sets the repository variable `CIRCLEPOST_PAGES` to `enabled`. The repository is public, so its releases are public too.

## Review discipline

Read the open architecture review findings in [OPEN-ISSUES.md](../../spec/OPEN-ISSUES.md) before any release. A rendered document or successful design CI does not close an architecture issue, qualify a Delivery Service or grant a conformance claim. No automatic release transition. Real obligation-level traceability, independent security/privacy review, and actual implementation evidence remain release gates. The license is the Apache License 2.0; enabling GitHub Pages and publishing an edition still need the owner’s explicit authorization. Keep source and generated edition together. Earlier publication records are preserved under the Git tag `cda-history-draft21`.
