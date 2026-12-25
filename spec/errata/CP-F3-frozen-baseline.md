# CP-F3: Frozen baseline F3 (edition 0.1.0-draft.23)

**Status:** IN FORCE, 2026-12-25. Owner approval: "Ja, beide." (2026-12-25), in answer to the question whether CP-F3 and CP-E13 are approved. CP-E13 is part of F3.

**Decision.** Edition **0.1.0-draft.23** with the errata up to [CP-E13](CP-E13-status-lines.md) is frozen baseline **F3**. It replaces F2. The edition identifier stays, so clients and Delivery Services need no change.

## 1. Why now

The tag `cp-f2` and its release bundle hold the text of 2026-12-12. Ten errata (CP-E03 to CP-E12) have been applied since. The website shows the text with them, the download shows it without them, and both name the same edition. One of them, CP-E03, replaced the cryptographic method of the direct code pairing: who implements CP-PC-001 from the download cannot pair with the SDK.

## 2. What is frozen

The same documents and files as in [CP-F2 §2](CP-F2-frozen-baseline.md), at the freeze commit. CP-CA-001 stays frozen as an optional profile.

## 3. Changes since F2

| Erratum | Classification | Content |
|---|---|---|
| CP-E03 | profile revision | CP-PC-001 uses CPace-Ristretto255-SHA512 |
| CP-E04 | clarification | CPace setting: initiator-responder, invitee is party A |
| CP-E05 | editorial | Leftover text of earlier editions |
| CP-E06 | clarification, one new client permission | Client outcomes after lost or refused requests |
| CP-E07 | evidence contract | Which cases apply to which subject |
| CP-E08 | clarification, one new client requirement | Architecture findings, states a client keeps apart |
| CP-E09 | test data | Boundary values for sequence, cursor and time |
| CP-E10 | test data | Request cases for header fields, signature and digest |
| CP-E11 | clarification | Spellings of signature fields, message framing |
| CP-E12 | clarification with test data | Admission token issuance |
| CP-E13 | editorial | Status lines and document header |

## 4. What the freeze means

Unchanged from [CP-F2 §6 and §7](CP-F2-frozen-baseline.md). The freeze is not an acceptance, a security approval or a certification. All 235 catalogue cases and 19 external probes remain NOT_RUN, and the review gates Q1 to Q4 remain OPEN.

## 5. Decision of the owner

1. Freeze F3 as described (recommended), or wait for more errata. Waiting keeps the difference between website and download.
2. Allow the tag `cp-f3`. It creates a pre-release with the new bundle.
3. Add one sentence to the `cp-f2` release that names `cp-f3` as its successor. Its files stay as they are.

## 6. Applied with approval

In the approval commit:

- this record: status IN FORCE with the owner's words and date;
- CP-E13 applied, if approved;
- `tools/publication/edition.json`: `freeze` and `status` name F3;
- `tools/publication/site.json`: freeze F3, tag `cp-f3`;
- `spec/RATIONALE.md`, `spec/REVIEW-GATES.md` Q5, `HISTORY.md`, `README.md` and `spec/errata/README.md` name F3.

Then the owner sets the tag `cp-f3` on this commit, and the website is published again.
