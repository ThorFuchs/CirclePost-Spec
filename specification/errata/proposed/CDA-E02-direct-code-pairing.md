# CDA-E02 — Direct code pairing as an alternative to mutual QR scanning (PROPOSED)

**Status:** PROPOSED. Not in force. The owner approved the direction on 2026-12-11 ("Code Pairing, ganz genau so, wie du es vorschlägst"). The exact text, the classification and the edition handling below still need owner approval before anything is applied.
**Classification:** proposed **breaking (additive)**. Code pairing adds new client-to-client messages and a new qrCommitment derivation. QR pairing, the provider, OpenAPI and every existing fixture stay unchanged. A client that implements only F1 stays interoperable by QR.
**Affects:** `specification/profiles/CDA-FP-001-circle-formation.md` §3.3, §3.4, §3.5 and §5.6. A new companion profile, CDA-PC-001 (draft: [CDA-PC-001-direct-code-pairing.md](CDA-PC-001-direct-code-pairing.md)). Formation fixtures gain code-mode vectors. No change to the CDA-0001 provider contract, OpenAPI, the provider catalogue or the manifest.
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

## Edition handling — owner decision needed

F1 §2.3 requires a new edition identifier and a compatibility note for a breaking erratum. Two options:

- **Option A (recommended):** keep the CDA edition `0.1.0-draft.20`, because the provider contract does not change. Identify the client capability separately as `cda-pair-code-v1`, carried only on the device-to-device carrier (CDA-PC-001 §8). The compatibility note states that providers and F1 clients need no change.
- **Option B:** new edition `0.1.0-draft.21` for the whole specification, with an unchanged provider contract and a compatibility note.

## Evidence status

Design candidate only. No code-mode vector, implementation or qualification exists yet. CPace library admission, test vectors and usability measurements are open (CDA-PC-001 §7). Nothing here changes a catalogue case status.

## Application

When approved: apply the text above to CDA-FP-001, add CDA-PC-001 to `specification/profiles/`, add code-mode formation vectors and their checker, and record the edition decision, all in one commit. Then move this file to `specification/errata/` as IN FORCE and list it in the errata README. AGENTS.md's count of profiles ("all 12 profiles") must change together with it.
