# CP-E04: CP-PC-001 fixes the CPace setting and roles

**Status:** IN FORCE, 2026-12-14. Owner approval: "Ja, absolut. Ich folge deiner Empfehlung." (2026-12-14: accept, keep draft.23), after choosing the direction "pakery + Initiator-Responder" on the SDK decision card.

**Classification:** clarification of a candidate companion profile (CP-PC-001 PC-7). No Delivery Service impact: no route, schema, status code, problem code, fixture or catalogue case changes. Client-to-client only. Edition unchanged: **0.1.0-draft.23** (owner decision, §4).

**Origin:** implementation finding in CirclePost-SDK, [SDK-D19](https://github.com/ThorFuchs/circlepost-sdk/blob/main/docs/decisions/SDK-D19-cpace-admission-code-pairing.md) (S15b-2, CPace library admission).

## 1. Finding

PC-7 gives the CPace inputs PRS, CI, sid and "ADa / ADb = initiator / invitee", but not the CPace setting. draft-irtf-cfrg-cpace-21 leaves that to the application (§4.3: "The application needs to settle whether CPace is used in the initiator-responder or the symmetric setting"), and the two settings give different ISKs (`transcript_ir` versus `transcript_oc`, Appendix B.3.5 and B.3.6). Two implementations of CP-PC-001 could therefore both be correct and still never agree on ISK.

The draft also defines party A as the party that speaks first in the initiator-responder setting (§4: "initiator-responder" for CPace "where A always speaks first") and requires `transcript_ir` whenever the protocol flow enforces the message order (§6.3). In CP-PC-001 the order is fixed and the **invitee** speaks first: its share `yb` travels in C1, the initiator's share `ya` in C2. PC-7's "ADa = initiator" contradicts that reading.

## 2. Change

**CP-PC-001 PC-7, old text:**

> - **PC-7:** CPace inputs:
>   - PRS (password) = the 5 password octets decoded from `PPPPPPPP`;
>   - CI (channel identifier) = the ASCII octets `CirclePost/code/1/channel` ‖ nameplate value (2 octets, big-endian, upper bit zero);
>   - sid = the 16-octet `codeSessionID` announced with the nameplate (§4);
>   - ADa / ADb = `"CirclePost/code/1/initiator"` / `"CirclePost/code/1/invitee"`.

**New text:**

> - **PC-7:** CPace runs in the initiator-responder setting of the draft (`transcript_ir`). CPace party A is the **invitee**, which speaks first (its share is `yb` in C1); party B is the **initiator** (its share is `ya` in C2). The wire names `ya`/`yb` are CirclePost's and do not follow the CPace letters. CPace inputs:
>   - PRS (password) = the 5 password octets decoded from `PPPPPPPP`;
>   - CI (channel identifier) = the ASCII octets `CirclePost/code/1/channel` ‖ nameplate value (2 octets, big-endian, upper bit zero);
>   - sid = the 16-octet `codeSessionID` announced with the nameplate (§4);
>   - ADa (invitee) = `"CirclePost/code/1/invitee"`, ADb (initiator) = `"CirclePost/code/1/initiator"`.
>
>   Hence `ISK = SHA-512(lv_cat("CPaceRistretto255_ISK", sid, K) ‖ lv_cat(yb, ADa) ‖ lv_cat(ya, ADb))`.

**Unchanged:** PC-6, PC-8 to PC-18, the messages, the transcript T, the tags, the binding into CP-FP-001 and the UI rules. The labels stay with their CirclePost roles; only the CPace letter and the transcript order are fixed. The design vectors start at ISK and do not change.

## 3. Alternatives considered

- **Symmetric setting** (`transcript_oc`), keeping "ADa = initiator" literally. Works for any order and needs only one added sentence, but the draft reserves it for flows without enforced order; CP-PC-001 has a fixed order.
- **Initiator as party A** with `transcript_ir`. Contradicts the draft's definition of A as the first speaker, and no admitted library offers it: the invitee would have to compute its share before it may put it second in the transcript.

## 4. Decision for the owner

- **Accept the text of §2.** Owner direction already given (initiator-responder, invitee = A).
- **Edition.** Recommended: unchanged (draft.23, F2 stays). Client-only candidate profile; the only implementation (CirclePost-SDK S15b-2, not released) already follows §2. Alternative: draft.24.

## 5. Commit plan once accepted

One commit changes together: `spec/profiles/CP-PC-001-direct-code-pairing.md` (PC-7 and the status line), this record's status, the row in `spec/errata/README.md`, and the regenerated registers (`python3 tools/build-registers.py`) if the requirement register picks up the changed PC-7.
