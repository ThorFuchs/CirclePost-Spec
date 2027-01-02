# Synthetic examples

The 90-day Core/Push fixtures are one allowed configured offer, not mandated values. The configured-example fixture illustrates a 30-day, 1 GB raw payload, 200000-row offer with different bounded rates; it is not a measured production offer. The closed LogHead fixture belongs to the 90-day example. The payload and primitive vectors keep their exact bytes. No actual Delivery Service, native or MLS conformance is claimed.

`wire-boundaries.json` lists accepted and refused boundary values for sequences, cursors and times (CP-E09). It restates CP-0001 Appendix G.1, CP-RT-001 §§2 to 4 and CP-AP-001 §8; if they differ, the text applies. Values beyond the exact range of a JSON number and refused spellings are strings. `null` means that no value exists.

- `decimalStrings`: whether the text is valid as a sequence, as `head` or `atHead`, as a retention floor and as a cursor (`after`).
- `jsonIntegers`: whether the raw JSON token is a valid integer, and whether it is a valid UTC second.
- `utcStrings`: the UTC second of an RFC 3339 string, or `null` if the string must be refused.
- `fetchLimits`: the applied row limit, or `null` for 400.
- `fetchCursors`: the answer to a Fetch for a given cursor, floor and head, and the first returned sequence.
- `appendPositions`: the answer to an otherwise valid new Append whose MessageID was issued at `now`.
- `messageIDs`: the answer to an otherwise valid new Append with this MessageID.
- `signatureTimes`: whether the time conditions of CP-AP-001 §8 hold.
- `deadlines`: the deadline, or `null` if it is not representable and the operation must be refused before any change. Formation also needs 601 representable seconds after its deadline.
- `retentionExpiry`: whether a message is still logically retained at `now`.

`http-request-cases.json` lists signed requests and the required answer to each (CP-E10 to CP-E12). It restates CP-AP-001 §§4 to 8, 13 and 15, CP-RT-001 §3 and CP-RL-001 §§1 and 2; if they differ, the text applies.

- `verifier`: the origin, the current time and the only known Circle, Member and active key. Each case starts from an active Circle and an empty replay store.
- `requests`: four valid requests. `admission` is the token issuance of CP-CA-001 §4.1, which has no proof; its cases apply only to a Delivery Service that offers `client-admission`. `headers` lists every field line in order, without lines that the transport adds itself, such as `Content-Length`. Some cases add such a line to test the message framing (CP-E11).
- `cases`: changes to one of these requests. First remove every line whose name is in `remove`, ignoring case, then append the lines in `add`. `contentHex` replaces the content, and `contentSize` replaces it with that many `x` characters. `padHeadersTo` appends a field `X-Padding` with as many `a` characters as needed for that total of name and value octets.
- `status` and `code`: the required answer, or `null` if the request passes the HTTP, proof and time checks. The final answer then depends on the operation. The content of `admission` is well-formed, but its token key and evidence are invented, so a Delivery Service then answers 403 `circlepost.admission_rejected`.

A transport that combines field lines or adds its own must supply the field lines to the check directly.

`content-envelope-cases.json` lists contents of application messages and the result a client reaches for each (CP-E14, CP-E16). It restates CP-CE-001 §§2 to 6; if they differ, the text applies.
