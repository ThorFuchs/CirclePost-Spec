# CP-E11: Accepted spellings, missing status codes and message framing

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E11, keep draft.23).

**Classification:** clarification. Requirements that the text left open become explicit. No route, schema, OpenAPI, status code list or conformance case changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** the open points in CP-E10 §4.

## 1. Finding

CP-AP-001 leaves three questions about a request open:

- **Spelling.** A client sends one canonical form, but RFC 9651 parsers also read other spellings of the same value. The text does not say whether a Delivery Service accepts them.
- **Status codes.** The text forbids `Content-Encoding`, proof trailers and an Append without `CirclePost-Message-ID`, but names no answer.
- **Framing.** Ambiguous lengths must be rejected. The text does not list which ones, or say what happens when the HTTP library refuses first.

circlepost-server and circlepost-cloudflare were compared on 2026-12-22. Their request checks already agree on every point below, so this erratum writes down what they do. For circlepost-cloudflare, all 154 cases of §3 were run against its request check without a difference. For circlepost-server, the source code was read, not run.

## 2. Text

**`spec/profiles/CP-AP-001-http-authentication.md`, §7, new text after "The sf parameter requires RFC 9421 strict Structured Fields serialization of the Content-Digest value."**

> **Accepted spellings.** A client MUST send Signature-Input, Signature and Content-Digest in their canonical serialization. A Delivery Service MUST also accept these other spellings of the same value, which RFC 9651 (the successor of RFC 8941) allows, and no others:
>
> - in Signature-Input, additional space characters after the opening parenthesis, between components, before the closing parenthesis and after a semicolon;
> - `sf=?1` instead of `sf`;
> - leading zeros in created and expires, up to 15 digits in total;
> - in Signature and Content-Digest, a byte sequence whose `=` padding is omitted completely.
>
> It MUST verify the signature over the canonical serialization of the parsed values, not over the received spelling. Every other deviation is an invalid proof, in particular incomplete padding, unused base64 bits that are not zero, and parameters on the digest member. The OpenAPI pattern for Content-Digest describes the canonical form that a client sends.

**`spec/profiles/CP-AP-001-http-authentication.md`, §13, new paragraphs after "Unsupported optional Push resolved only after proof and lifecycle gates."**

> An Append without CirclePost-Message-ID and a request with a Content-Encoding or Trailer field get generic 400. Trailer fields are never read as header fields: a proof field that arrives only as a trailer is missing.
>
> **Message framing.** The Delivery Service answers generic 400 to a repeated Content-Length or Transfer-Encoding, to both fields together, to a Content-Length that is not a canonical decimal number or differs from the received content length, and to Transfer-Encoding on a bodyless operation. Content-Length: 0 is allowed on a bodyless operation. A Content-Length above the applicable limit gets 413 for an operation with content. An HTTP component before this check MAY refuse a malformed message itself, with a 400 without a Problem body or by closing the connection. A client treats that as a failed request without evidence about its effect.

## 3. Test data

`test-vectors/fixtures/http-request-cases.json` gets 30 more cases, 154 in total. The 124 cases of CP-E10 do not change. New SHA-256 `2304f02326819ed6c5bb08ba6f7eddd58b7942fce3086b2964c6372e2cb4f7d9`.

| Topic | New cases |
|---|---|
| Accepted and refused spellings | 14 |
| Missing `CirclePost-Message-ID`, `Content-Encoding`, `Trailer` | 4 |
| Content-Length and Transfer-Encoding | 12 |

**`test-vectors/fixtures/README.md`**

Old:

> without lines that the transport adds itself, such as `Content-Length`.

New:

> without lines that the transport adds itself, such as `Content-Length`. Some cases add such a line to test the message framing (CP-E11).

The introduction of the file there names CP-E11 next to CP-E10. `conformance/http-policy.mjs` now also refuses Transfer-Encoding on a bodyless operation, and `tools/validate-http-policy.mjs` reads the accepted spellings.

## 4. Consequences

- **Clients:** none. They already have to send the canonical form.
- **Delivery Services:** none expected in circlepost-server and circlepost-cloudflare. Another implementation must accept the listed spellings.
- **Security:** the signature still covers the canonical values, and each nonce still works once. Another spelling therefore gives an attacker no second valid request.
- **Difference from RFC 9651:** that RFC recommends accepting unused base64 bits that are not zero. CirclePost refuses them, as the OpenAPI pattern and both implementations already do.

## 5. Alternatives considered

- **Accept only the canonical form.** One spelling is simpler to test, but both Delivery Services would have to change, and standard RFC 9651 parsers could not be used without an additional check.
- **Leave the spelling to each Delivery Service.** No change, but the same request could then pass at one service and fail at another.
- **Require a Problem body for every framing error.** HTTP libraries refuse some malformed messages before the CirclePost code runs, so no implementation could promise it.

## 6. Decision of the owner (accepted 2026-12-22)

1. Accept the two text additions of §2 and the cases of §3.
2. Keep edition 0.1.0-draft.23 (recommended), because clients send the same requests as before.

## 7. Commit plan

1. This proposal, without any other change.
2. After acceptance, one commit with the text, the fixture, the reference model, the check, the regenerated checksums and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-server and circlepost-cloudflare update their copy of the file.
