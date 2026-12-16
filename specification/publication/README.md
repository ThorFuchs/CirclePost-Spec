# Independent CDA specification publication

AC-01 adopts a W3C-style, standards-oriented HTML publication with IETF BCP 14 requirement vocabulary. The output is an independent internal review draft, not a W3C Editor's Draft/Recommendation, IETF Internet-Draft or RFC. No W3C/IETF endorsement, patent commitment, license grant or public publication is implied. ReSpec and the RFC Editor's style guide inform the presentation; this offline builder does not use a remote ReSpec runtime or claim W3C pubrules compliance.

## Source and edition

The existing Markdown documents remain authoritative candidate source text. `edition.json` identifies the complete main body and 12 profiles, the supporting normative error/conformance/security documents and informative review materials, with a provisional external reference classification. The builder renders full documents (no summaries or parallel normative rewrite), retains the exact source files and machine-readable contracts in the bundle, assigns stable document/numbered section anchors and case IDs, and provides a table of contents, status, scope and categorized references. `requirement-families.json` maps each of the 236 catalogue cases exactly once into stable families. This is a coverage index, not complete one-to-one traceability of every normative obligation; AC-F014 remains open. Any conflicting requirement is a review blocker, not silently overridden by the HTML renderer.

## Reproduce

On a clean checkout, with Git and Python 3.10+:

```sh
python3 -m venv /tmp/cda-spec-venv
/tmp/cda-spec-venv/bin/python -m pip install --require-hashes --only-binary=:all: -r specification/publication/requirements.txt
/tmp/cda-spec-venv/bin/python scripts/build-specification.py --out /tmp/cda-spec
/tmp/cda-spec-venv/bin/python scripts/validate-specification-publication.py /tmp/cda-spec
```

Open `index.html` in the output directory. Keep the bundled source directory and evidence file alongside it for links and exact-version review. The output directory must be new. No external runtime scripts, remote CSS or network calls are required to read the HTML. The dependency installation is build-only; no runtime provider dependency. GitHub Actions runs a separate publication job, rebuilds twice and checks source, links, IDs, version and deterministic output. Artifacts remain in the private repository; nothing is deployed or published publicly.

## Review discipline

Read AC-01 findings before any freeze. A rendered document or successful design CI does not close an architecture issue, qualify a Provider or grant a conformance claim. No automatic RC transition. Real obligation-level traceability, independent security/privacy review, actual implementation evidence and publication/license authorization remain release gates. Keep source and generated edition together.

AC-02 adds four numbered HTTP clauses to the authentication profile and 12 Core cases; the same publication structure and exact source preservation remain in force.

AC-03 adds signed conditional append, offline intent and lifetime Circle-local key uniqueness. The 212-case edition retains 13 requirement families; old unconditional drafts are not interoperable. Two additional design witnesses (pure continuity policy and actual local SQLite transactions) do not qualify production behavior.

AC-04 adds the independent continuity gate, native isolation and FID target contract with 12 new cases. Historical sprint descriptions remain historical. No actual provider or native qualification.

AC-05 adds wire-contract inventory and a separate REQ-EVIDENCE family (14 total); all 236 case IDs conserved/extended. Obligation-level normative coverage remains AC-F014. Independent review evidence is not a publication or design certificate.

CIR-F03B-4: publication consumes the authoritative root candidate draft.19 with 21 documents (including formation crosswalk and review gates), 12 profiles, 14 requirement families, and 236 cases. The earlier cir-f02c/edition snapshot is excluded from the generated source bundle as a competing copy; exact history remains in Git. The deterministic two-build validation and independently inspected complete publication archive passed and were owner-ratified for the exact Q1 baseline. Every source successor must be rebuilt and checked independently; the Q1 evidence is historical for that successor. No W3C/IETF endorsement or freeze.
