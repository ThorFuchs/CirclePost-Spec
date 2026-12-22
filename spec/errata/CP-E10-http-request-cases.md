# CP-E10: Shared request cases for header fields, signature and digest

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E10, keep draft.23).

**Classification:** test data for existing rules. No normative text, route, schema, status code, problem code or case changes, and no behaviour changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** the part of finding AC-F011 that CP-E09 left open: boundary values for header and digest (conformance cases CP-H003 to CP-H007).

## 1. Finding

The repository has one signed request as a test vector. It shows how to sign, but not what a Delivery Service must refuse and with which answer. A development run on 2026-12-22 showed the effect: a repeated `Content-Digest` got 400 from the reference model and from an implementation, although CP-AP-001 §13 requires 401.

## 2. New fixture

New file `test-vectors/fixtures/http-request-cases.json`, SHA-256 `6fc682d8b756eddfe258aa0b499442e17155816f15678d67a0c6d3c3d5dfa8a2`.

It holds three valid signed requests (Append, Head, key rotation) and 124 cases, most of which change one thing in one of them:

| Topic | Examples | Rule |
|---|---|---|
| Accepted forms | other signature label, lowercase field names, unknown field | CP-AP-001 §4 |
| Repeated or comma-combined fields | each of the six fields, as two lines and as one | CP-AP-001 §13 |
| Missing fields | no proof at all, one proof field missing | CP-AP-001 §§13, 15 |
| Signature profile | `alg` present, wrong order, wrong tag, missing component | CP-AP-001 §§4 to 6 |
| Signature binding | other method, authority, predecessor, Member or key | CP-AP-001 §§6, 15 |
| Time | first and last valid second; an unverified proof never learns that it expired | CP-AP-001 §§8, 15 |
| Digest | other content, other algorithm, wrong encoding, wrong length | CP-AP-001 §7 |
| Media type, MessageID, forbidden fields | parameters on the media type, `Cookie`, `If-None-Match` | CP-AP-001 §13, CP-RT-001 §3 |
| Size | 65536 and 65537 octets of content, 16384 and 16385 octets of header | CP-RL-001 §§1, 2 |

Where a case changes a signed value, the request is signed again over the changed value. It therefore fails only because of the rule under test, not because the signature no longer fits. The signatures come from a separate script and a different cryptographic library than the checks in this repository.

**`test-vectors/fixtures/README.md`, new text at the end**

> `http-request-cases.json` lists signed requests and the required answer to each (CP-E10). It restates CP-AP-001 §§4 to 8, 13 and 15, CP-RT-001 §3 and CP-RL-001 §§1 and 2; if they differ, the text applies.
>
> - `verifier`: the origin, the current time and the only known Circle, Member and active key. Each case starts from an active Circle and an empty replay store.
> - `requests`: three valid requests. `headers` lists every field line in order, without lines that the transport adds itself, such as `Content-Length`.
> - `cases`: changes to one of these requests. First remove every line whose name is in `remove`, ignoring case, then append the lines in `add`. `contentHex` replaces the content, and `contentSize` replaces it with that many `x` characters. `padHeadersTo` appends a field `X-Padding` with as many `a` characters as needed for that total of name and value octets.
> - `status` and `code`: the required answer, or `null` if the request passes the HTTP, proof and time checks. The final answer then depends on the operation.
>
> A transport that combines field lines or adds its own must supply the field lines to the check directly.

**`spec/OPEN-ISSUES.md`, row AC-F011, "Evidence still needed"**

Old:

> shared values for sequence, cursor and time: `test-vectors/fixtures/wire-boundaries.json`

New:

> shared data: `test-vectors/fixtures/wire-boundaries.json` and `test-vectors/fixtures/http-request-cases.json`

AC-F011 stays open. The file is no evidence until a real Delivery Service has run it.

## 3. Check in this repository

`tools/validate-http-policy.mjs` runs all cases through the reference checks, a strict parser of the signature fields and a real Ed25519 verification. `test-vectors/SHA256SUMS` is regenerated.

## 4. Not included

The text does not give one clear answer to these requests, so the file leaves them out:

- **Lenient spellings.** RFC 8941 parsers may accept extra spaces in `Signature-Input`, `sf=?1` instead of `sf`, or a digest without its trailing `=`. The OpenAPI pattern for `Content-Digest` accepts only the canonical form.
- **Missing `CirclePost-Message-ID`, `Content-Encoding` and trailers.** The text requires a refusal but does not name the status code.
- **Raw HTTP framing** such as contradicting lengths. It needs a real connection.

A later erratum can settle the first two points.

## 5. Alternatives considered

- **Describe the cases in words only.** Shorter, but every implementation would have to build and sign the requests itself and could repeat the same mistake.
- **Settle the open points of §4 at the same time.** That would change rules, and the shared data would have to wait for it.

## 6. Decision of the owner (accepted 2026-12-22)

1. Accept the fixture as shared test data for all implementations.
2. Keep edition 0.1.0-draft.23 (recommended), because no rule changes.

## 7. Commit plan

1. This proposal, without any other change.
2. After acceptance, one commit with the fixture, the check, the two text additions, the regenerated checksums and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-server and circlepost-cloudflare run the file in their own tests. circlepost-sdk can use the three valid requests to check its signing.
