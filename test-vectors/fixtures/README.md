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
