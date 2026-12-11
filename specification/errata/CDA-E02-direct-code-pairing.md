# CDA-E02 — Direct code pairing as an alternative to mutual QR scanning

**Status:** IN FORCE. Owner approval of the exact text and of edition Option A: 2026-12-11 ("Texte von E01 und E02 sind freigegeben hiermit. Und lass uns Option A machen."). Applied in the commit that adds this file to `specification/errata/`.
**Classification:** proposed **breaking (additive)**. Code pairing adds new client-to-client messages and a new qrCommitment derivation. QR pairing, the provider, OpenAPI and every existing fixture stay unchanged. A client that implements only F1 stays interoperable by QR.
**Affects:** `specification/profiles/CDA-FP-001-circle-formation.md` §3.3, §3.4, §3.5 and §5.6. A new companion profile, [CDA-PC-001](../profiles/CDA-PC-001-direct-code-pairing.md). New code-mode derivation vectors in [protocol/formation/pair-code](../../protocol/formation/pair-code/). No change to the CDA-0001 provider contract, OpenAPI, the provider catalogue or the manifest.
**Reason:** implementation evidence (Circle-SDK S13/S14 planning). Devices without a usable camera (Linux terminal client, many desktops, accessibility) cannot pair under F1. Copying the ~700-character QR text through another channel is a relayed channel, which §3.3 forbids. A short code entered by hand, bound to Q1/Q2 by a PAKE, keeps the direct human trust root.

## Changes to CDA-FP-001

### §3.3, first paragraph

Old:

> Direct human recognition and mutual physical QR scanning remain the trust root.

New:

> Direct human recognition and a direct device observation remain the trust root. A direct device observation is either mutual physical QR scanning (§3.4) or direct code pairing under CDA-PC-001, in which one person reads a short single-use code from the initiator's screen and enters it on the invitee's device.

The rest of the paragraph is unchanged. In particular, a forwarded QR screenshot, a forwarded code or a remotely asserted key is still never equivalent to direct recognition.

### §3.4, paragraph "The initiator creates Q1 …", last sentence

Old:

> The creator authenticates Q2 through direct scanning of the intended participant's device.

New:

> The creator authenticates Q2 through direct scanning of the intended participant's device, or through a verified CDA-PC-001 code session.

### §3.5, first paragraph

Old:

> After both QR observations are locally pinned, derive Q = H("CIR/async/1/pair-qr", {q1:Q1,q2:Q2}).

New:

> After both QR observations are locally pinned, derive Q = H("CIR/async/1/pair-qr", {q1:Q1,q2:Q2}). After a verified CDA-PC-001 code session, derive Q = H("CIR/code/1/pair-code", {q1:Q1,q2:Q2,codeTranscript:T}) as CDA-PC-001 §5 defines. One pairing session uses exactly one of the two modes.

### §5.6, add after the first paragraph

> A pairing made by CDA-PC-001 code is personally paired, not initiator-attested. A user interface MAY label it "paired by code".

## Edition handling — decided: Option A

F1 §2.3 requires a new edition identifier and a compatibility note for a breaking erratum. Two options:

- **Option A (chosen):** keep the CDA edition `0.1.0-draft.20`, because the provider contract does not change. Identify the client capability separately as `cda-pair-code-v1`, carried only on the device-to-device carrier (CDA-PC-001 §8). The compatibility note states that providers and F1 clients need no change.
- Option B (not chosen): new edition `0.1.0-draft.21` for the whole specification, with an unchanged provider contract and a compatibility note.

## Evidence status

Design candidate only. No code-mode vector, implementation or qualification exists yet. CPace library admission, test vectors and usability measurements are open (CDA-PC-001 §7). Nothing here changes a catalogue case status.

## Compatibility note (Option A)

- The CDA edition stays `0.1.0-draft.20`. Providers need no change: no route, schema, fixture, catalogue case or provider behavior differs.
- F1 clients without CDA-PC-001 remain interoperable with every client by QR. Code pairing is offered only to a peer that announced `cda-pair-code-v1` on the device-to-device carrier (CDA-PC-001 §8).
- The catalogue is unchanged. CDA-F101 continues to describe QR pairing. Code-mode client cases are not catalogued yet; adding them is a later erratum once an implementation exists.
- The publication now contains 22 documents and 13 companion profiles. The F1 freeze record (CDA-F1) describes the twelve profiles at the freeze moment and is not rewritten.

## Precision added while applying

CDA-PC-001 as applied states the exact preimage function P, the base64url encoding of tagI/tagV, the nameplate text in messages, lower-case share field names (`ya`, `yb`) and the HKDF parameters, so that the design vectors are byte-exact. No rule of the approved draft changed in substance.

## Application

Applied together: CDA-FP-001 §3.3, §3.4, §3.5 and §5.6 as above; CDA-PC-001 added to `specification/profiles/` and to the publication edition; design derivation vectors and their checker in `protocol/formation/pair-code/`, run in CI; publication builder and successor validation updated from 21/12 to 22/13 documents/profiles; AGENTS.md updated.
