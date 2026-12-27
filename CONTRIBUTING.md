# Contributing

Thank you for your interest. CirclePost-Spec is a pre-release that one person maintains in spare time, so an answer can take a while. Everyone here follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Where to say what

- **A weakness in security:** never in a public issue. [SECURITY.md](SECURITY.md) says how to report it privately.
- **A bug or an idea:** open an issue. Search for an existing one first.
- **A bug in an implementation:** it belongs to [CirclePost-SDK](https://github.com/ThorFuchs/CirclePost-SDK/issues), [CirclePost-Server](https://github.com/ThorFuchs/CirclePost-Server/issues) or [CirclePost-Cloudflare](https://github.com/ThorFuchs/CirclePost-Cloudflare/issues).
- **A larger change:** open an issue before you write it, so that nobody works for nothing. A small fix can be a pull request right away.

## Check your change

You need Node 22 and Python 3.13 with `jsonschema` 4.26.0 and `cryptography` 46.0.4.

```bash
npm run validate
npm run conformance:design -- --out /tmp/circlepost-design.json
```

[The README](README.md#validate) has the commands that build the edition and the site.

## Change the protocol

The current edition is a frozen baseline. Its normative text, the OpenAPI document, the catalogue, the manifest, the test vectors and the fixtures change only through a numbered [erratum](spec/errata/README.md) that the owner has approved.

1. Open an issue. Name the document and section, and say what is wrong or unclear and what happens because of it.
2. If the answer is an erratum, it gets a file in `spec/errata/` with the old and new wording, the reason and its class. Its status is PROPOSED.
3. After the approval, one commit changes text, OpenAPI, test data and registers together.

Files that a tool writes, such as `schemas/error-codes.json`, are not edited by hand. `python3 tools/build-registers.py` renews them.

## Pull requests

- One change for each pull request, against `main`. Say why, and link the issue.
- Say which checks you did not run. CI runs them all.
- Add a line under "Unreleased" in the [changelog](CHANGELOG.md) if somebody who uses this would notice the change.
- Write English in short sentences. Do not claim conformance, security or readiness for production.

Your contribution is under the [Apache License 2.0](LICENSE), like the rest (section 5 of the licence). There is no other agreement to sign.
