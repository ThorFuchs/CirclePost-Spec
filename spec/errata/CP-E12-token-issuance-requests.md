# CP-E12: Request rules of the admission token issuance

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E12, keep draft.23).

**Classification:** clarification with test data. Two points that the text left open become explicit. No route, schema, OpenAPI, status code list or conformance case changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** a gap in the shared request cases of CP-E10 and CP-E11, found while circlepost-cloudflare ran them.

## 1. Finding

CP-CA-001 §4.1 applies the ingress rules of CP-AP-001 §13 to `POST /v1/admission/tokens`. The message framing and the refusal of `CirclePost-Message-ID` therefore hold there too. No shared case uses this operation, and both Delivery Services check it in separate code. The cases of §3 give:

| Implementation | Result |
|---|---|
| circlepost-cloudflare, commit 931a917 | 27 cases run, 6 differences: accepts `CirclePost-Message-ID` and a wrong, repeated or noncanonical `Content-Length`; refuses `Transfer-Encoding: chunked` |
| circlepost-server, commit 050bc25 | source code read, not run: its issuance check does not refuse `CirclePost-Message-ID` or compare `Content-Length` with the content, and refuses `Transfer-Encoding` |

Two points are open in the text:

- **Fields of a proof.** §4.1 says that the request carries no `CirclePost-Member-ID`, `Signature-Input` or `Signature`, but names no answer to a request that has one.
- **`Content-Digest`.** CP-AP-001 §7 requires it on every request with content, while CP-CA-001 §4.1 and the OpenAPI document do not list it for this operation. Both Delivery Services refuse it with 400, and circlepost-sdk does not send it.

## 2. Text

**`spec/profiles/CP-CA-001-client-admission.md`, §4.1**

Old:

> The CP-AP-001 §13 ingress rules apply, except that the request carries no `CirclePost-Member-ID`, `Signature-Input` or `Signature`.

New:

> The CP-AP-001 §13 ingress rules apply, including the message framing and the refusal of `CirclePost-Message-ID`. The request carries no `CirclePost-Member-ID`, `Signature-Input`, `Signature` or `Content-Digest`: CP-AP-001 §7 does not apply, and a request with one of these fields gets generic 400. `Transfer-Encoding` without `Content-Length` is allowed, as on every operation with content.

## 3. Test data

`test-vectors/fixtures/http-request-cases.json` gets a fourth request, `admission`, and 27 cases for it, 181 in total. The 154 earlier cases do not change. New SHA-256 `17ac9b8c8b28ed087ccf0e2cda5ef3f21a0d8b995b018b0a0ad8dc0c9044f27e`.

| Topic | New cases |
|---|---|
| Valid request, unknown field, ignored admission token | 4 |
| Proof fields, `Content-Digest`, `CirclePost-Message-ID` | 5 |
| Forbidden fields | 3 |
| Media type | 4 |
| Content and header size | 3 |
| Content-Length and Transfer-Encoding | 8 |

**`test-vectors/fixtures/README.md`**, three replacements:

Old:

> (CP-E10, CP-E11).

New:

> (CP-E10 to CP-E12).

Old:

> - `requests`: three valid requests.

New:

> - `requests`: four valid requests. `admission` is the token issuance of CP-CA-001 §4.1, which has no proof; its cases apply only to a Delivery Service that offers `client-admission`.

Old:

> or `null` if the request passes the HTTP, proof and time checks. The final answer then depends on the operation.

New:

> or `null` if the request passes the HTTP, proof and time checks. The final answer then depends on the operation. The content of `admission` is well-formed, but its token key and evidence are invented, so a Delivery Service then answers 403 `circlepost.admission_rejected`.

`conformance/http-policy.mjs` then also refuses `Content-Digest` on issuance, and `tools/validate-http-policy.mjs` runs the new cases.

## 4. Consequences

- **Clients:** none for circlepost-sdk, which already sends the required form.
- **Delivery Services:** circlepost-server and circlepost-cloudflare change their issuance check. This affects only a deployment that offers `client-admission`.
- **Security:** no attack is known. The request binds its evidence to the content by `requestDigest`, so a missing `Content-Digest` weakens nothing.

## 5. Alternatives considered

- **Ignore `Content-Digest` on issuance.** More tolerant, but a digest that nobody checks suggests a protection that does not exist, and both Delivery Services would have to change.
- **Require `Content-Digest`.** Consistent with CP-AP-001 §7, but every client and both Delivery Services would have to change, for a value that `requestDigest` already covers.
- **Add only the cases that the text already decides.** The answers to proof fields and `Content-Digest` would stay open.

## 6. Decision of the owner (accepted 2026-12-22)

1. Accept the text of §2 and the cases of §3.
2. Keep edition 0.1.0-draft.23 (recommended), because clients send the same requests as before.

## 7. Commit plan

1. This proposal, without any other change.
2. After acceptance, one commit with the text, the fixture, the reference model, the check, the regenerated checksums and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-server and circlepost-cloudflare correct their issuance check and update their copy of the file.
