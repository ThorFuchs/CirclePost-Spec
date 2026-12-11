# Independent CirclePost specification publication

The CirclePost specification is published as a W3C-style, standards-oriented HTML edition with IETF BCP 14 requirement vocabulary. The output is an independent internal edition, not a W3C Editor's Draft/Recommendation, IETF Internet-Draft or RFC. No W3C/IETF endorsement, patent commitment, license grant or public publication is implied. ReSpec and the RFC Editor's style guide inform the presentation; this offline builder does not use a remote ReSpec runtime or claim W3C pubrules compliance.

## Source and edition

The Markdown documents are the authoritative source text. `edition.json` identifies edition 0.1.0-draft.23 and its 21 documents: the main body, 14 profiles, the normative error, conformance and threat-model documents, and three informative documents (open issues, MLS engine qualification plan, review gates), with a provisional external reference classification. The builder renders full documents (no summaries or parallel normative rewrite), retains the exact source files and machine-readable contracts in the bundle, assigns stable document/numbered section anchors and case IDs, and provides a table of contents, status, scope and categorized references. `requirement-families.json` maps each of the 236 catalogue cases exactly once into 14 stable requirement families. This is a coverage index, not complete one-to-one traceability of every normative obligation; AC-F014 remains open. Any conflicting requirement is a review blocker, not silently overridden by the HTML renderer.

## Reproduce

On a clean checkout, with Git and Python 3.10+:

```sh
python3 -m venv /tmp/circlepost-spec-venv
/tmp/circlepost-spec-venv/bin/python -m pip install --require-hashes --only-binary=:all: -r specification/publication/requirements.txt
/tmp/circlepost-spec-venv/bin/python -m pip install jsonschema==4.26.0
/tmp/circlepost-spec-venv/bin/python scripts/build-specification.py --out /tmp/circlepost-spec
/tmp/circlepost-spec-venv/bin/python scripts/build-specification.py --out /tmp/circlepost-spec-repeat
diff -qr /tmp/circlepost-spec /tmp/circlepost-spec-repeat
/tmp/circlepost-spec-venv/bin/python scripts/validate-baseline.py --publication /tmp/circlepost-spec --out /tmp/circlepost-baseline
```

The two builds must be identical. `validate-baseline.py` checks the sources, schemas, fixtures, catalogue and the built publication, and writes `validation-report.json` to its new `--out` directory. Open `index.html` in the output directory. Keep the bundled source directory alongside it for links and exact-version review. Every output directory must be new. No external runtime scripts, remote CSS or network calls are required to read the HTML. The dependency installation is build-only; no runtime Delivery Service dependency. GitHub Actions runs the same steps in a separate publication job. Artifacts remain in the private repository; nothing is deployed or published publicly.

## Review discipline

Read the open architecture review findings in [OPEN-ISSUES.md](../OPEN-ISSUES.md) before any release. A rendered document or successful design CI does not close an architecture issue, qualify a Delivery Service or grant a conformance claim. No automatic release transition. Real obligation-level traceability, independent security/privacy review, actual implementation evidence and publication/license authorization remain release gates. Keep source and generated edition together. Earlier publication records are preserved under the Git tag `cda-history-draft21`.
