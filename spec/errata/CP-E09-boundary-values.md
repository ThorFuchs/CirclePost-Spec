# CP-E09: Shared boundary values for sequence, cursor and time

**Status:** IN FORCE, 2026-12-22. Owner approval: option "Annehmen" on the project decision card (2026-12-22: accept CP-E09, keep draft.23).

**Classification:** test data for existing rules. No normative text, route, schema, status code, problem code or case changes, and no behaviour changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** finding AC-F011 asks for boundary values in every client and Delivery Service parser (cases CP-V002 and CP-V003).

## 1. Finding

CP-0001 Appendix G.1 fixes the limits exactly, but no shared file lists values just inside and just outside them. Each implementation would have to choose its own values, and two implementations could then disagree without any test noticing. Typical mistakes are sequences above 2^53 or 2^63 that lose precision or change sign, non-ASCII digits, impossible dates and an off-by-one second at an expiry.

## 2. New fixture

New file `test-vectors/fixtures/wire-boundaries.json`, SHA-256 `326787d11f385e66b39c11a78cf66f5f418f9a42456a914dd95b3a253afe3504`. It was approved with exactly this content.

It has 182 cases in ten groups:

| Group | Cases | Rule |
|---|---|---|
| `decimalStrings` | 34 | CP-0001 Appendix G.1: sequence, head and `atHead`, floor, cursor |
| `jsonIntegers` | 17 | CP-0001 Appendix G.1: JSON numbers and UTC seconds |
| `utcStrings` | 34 | CP-0001 Appendix G.1: RFC 3339 strings |
| `fetchLimits` | 14 | CP-0001 Appendix G.1: clamp to 100 rows |
| `fetchCursors` | 18 | CP-RT-001 §4: `cursor_ahead`, `cursor_expired`, first returned sequence |
| `appendPositions` | 13 | CP-RT-001 §3, CP-0001 Appendix G.1: predecessor, last sequence, representable retention |
| `messageIDs` | 19 | CP-RT-001 §3: syntax, 60 seconds of tolerance, 24 hours of admission |
| `signatureTimes` | 15 | CP-AP-001 §8 |
| `deadlines` | 10 | CP-0001 Appendix G.1, CP-FP-001 §3.2.1: retention, formation, rotation, Leave receipt |
| `retentionExpiry` | 8 | CP-RT-001 §2 |

The expected values were computed from the text by a separate script, not by the reference model. The reference model agrees with all 182 cases.

**`test-vectors/fixtures/README.md`, new text at the end**

> `wire-boundaries.json` lists accepted and refused boundary values for sequences, cursors and times (CP-E09). It restates CP-0001 Appendix G.1, CP-RT-001 §§2 to 4 and CP-AP-001 §8; if they differ, the text applies. Values beyond the exact range of a JSON number and refused spellings are strings. `null` means that no value exists.
>
> - `decimalStrings`: whether the text is valid as a sequence, as `head` or `atHead`, as a retention floor and as a cursor (`after`).
> - `jsonIntegers`: whether the raw JSON token is a valid integer, and whether it is a valid UTC second.
> - `utcStrings`: the UTC second of an RFC 3339 string, or `null` if the string must be refused.
> - `fetchLimits`: the applied row limit, or `null` for 400.
> - `fetchCursors`: the answer to a Fetch for a given cursor, floor and head, and the first returned sequence.
> - `appendPositions`: the answer to an otherwise valid new Append whose MessageID was issued at `now`.
> - `messageIDs`: the answer to an otherwise valid new Append with this MessageID.
> - `signatureTimes`: whether the time conditions of CP-AP-001 §8 hold.
> - `deadlines`: the deadline, or `null` if it is not representable and the operation must be refused before any change. Formation also needs 601 representable seconds after its deadline.
> - `retentionExpiry`: whether a message is still logically retained at `now`.

**`spec/OPEN-ISSUES.md`, row AC-F011, "Evidence still needed"**

Old:

> Boundary values for sequence, cursor, time, header and digest in every client and Delivery Service parser

New:

> Boundary values for sequence, cursor, time, header and digest in every client and Delivery Service parser; shared values for sequence, cursor and time: `test-vectors/fixtures/wire-boundaries.json`

AC-F011 stays open. The file is no evidence until a real client or Delivery Service has run it.

## 3. Checks in this repository

- `tools/validate-wire-policy.mjs` runs all cases against the reference model.
- `tools/validate-wire-sql.py` compares the stored value ranges with the SQLite reference schema. One case is skipped there: SQLite's text functions stop at a NUL character, so the schema cannot refuse `1` followed by NUL. The parser has to refuse it before storage.
- `test-vectors/SHA256SUMS` is regenerated.

## 4. Not included

- **Header and digest values** of AC-F011. They need raw HTTP requests, not single values.
- **A MessageID issued in the last 24 hours before the end of the year 9999.** The text allows both 400 (invalid identifier) and 503 (no representable deadline), and no real service will meet the case.

## 5. Alternatives considered

- **Each implementation keeps its own values.** No change here, but gaps and disagreements stay invisible.
- **Put the values into the conformance manifest.** The cases would then change with every added value, and existing evidence is bound to the exact manifest.

## 6. Decision of the owner (accepted 2026-12-22)

1. Accept the fixture as shared test data for all implementations.
2. Keep edition 0.1.0-draft.23 (recommended), because no rule changes.

## 7. Commit plan

1. This proposal, without any other change.
2. After acceptance, one commit with the fixture, both checks, the two text additions, the regenerated checksums and this record set to IN FORCE.
3. Afterwards, outside this repository: circlepost-sdk, circlepost-server and circlepost-cloudflare run the file in their own tests.
