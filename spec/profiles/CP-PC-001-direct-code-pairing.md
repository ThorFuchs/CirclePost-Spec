# CP-PC-001 — Direct code pairing

**Status:** Normative optional client profile, frozen with this edition; it changes only through numbered errata (errata in force: [errata/README.md](../errata/README.md); CP-E03 changes PC-6, CP-E04 fixes the CPace setting in PC-7). Client capability `circlepost-pair-code-v1`. Nothing here is evidence of qualification. All cryptographic choices are candidates until library qualification and independent review.
**Design vectors:** [CP-PC-001-vectors.json](../../test-vectors/formation/pair-code/CP-PC-001-vectors.json), checked by `test-vectors/formation/pair-code/CP-PC-001-check.py` (derivations only; synthetic CPace inputs).
**Scope:** an alternative to the two direct QR observations of CP-FP-001 §3.3–§3.4 for one initiator–invitee pairing. Everything from CP-FP-001 §3.5 onwards (challenge, response, confirm, acceptance, attestation, finalization, Delivery Service contract) is unchanged, except the derivation of Q in §5.
**Delivery Service impact:** none. Code pairing is client-to-client. No CirclePost route, schema or Delivery Service behavior changes.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be interpreted as in RFC 2119 and RFC 8174.

## 1. Motivation

Q1 and Q2 are about 700 characters each (741 and 688 in the formation design vectors). They can only be transferred by a camera. Devices without a usable camera (terminals, many desktops, accessibility needs) cannot pair directly today. Copying the QR text through a messenger or e-mail is a relayed channel, which CP-FP-001 §3.3 rightly forbids.

Code pairing keeps the trust root of CP-FP-001: two people in direct contact. It replaces the two camera observations with one short secret code that one person reads from the initiator's screen and types on the invitee's device. A password-authenticated key exchange (PAKE) binds Q1 and Q2 to that code. The device-to-device carrier only transports public data.

## 2. Code

- **PC-1:** The initiator generates one code per pairing session (one slot, one Q1, one sessionID).
- **PC-2:** A code has two parts, written `NNN-PPPP-PPPP` in Crockford base32 (alphabet `0123456789ABCDEFGHJKMNPQRSTVWXYZ`; on input, `O`→`0`, `I`/`L`→`1`, case-insensitive, hyphens and spaces ignored):
  - the **nameplate** `NNN`: 15 random bits. It is public and only finds the session on the carrier;
  - the **password** `PPPPPPPP`: 40 random bits from a CSPRNG. It is secret.
- **PC-3:** The password is the PAKE password. It MUST NOT be sent over any carrier, logged, stored after the session ends, or put into a QR code.
- **PC-4:** A code is single-use. The first completed PAKE run consumes it, whether it succeeds or fails. After a failure the initiator MUST show a new code with a new nameplate, password and sessionID before trying again.
- **PC-5:** A code expires with its Q1 (CP-FP-001 §3.2.1: at most 1800 seconds). After three failed runs for the same slot the initiator MUST stop offering codes for that slot until the user explicitly continues, and MUST tell the user that someone may have tried to pair with a wrong or overheard code.

The 40-bit password gives an attacker at most one online guess per code with success probability 2^-40. Offline guessing is impossible when the PAKE is secure. A hash or MAC over the code without a PAKE would allow offline guessing and is not permitted.

## 3. PAKE

- **PC-6:** The PAKE is CPace (CFRG, draft-irtf-cfrg-cpace) with the ristretto255 group and SHA-512 (`CPace-Ristretto255-SHA512`), as a candidate. An implementation MUST use an admitted library that passes the published ristretto255 test vectors of the draft. A different group or a different balanced PAKE (for example SPAKE2, RFC 9382) MAY replace it only through a revision of this profile, never by negotiation.
- **PC-7:** CPace runs in the initiator-responder setting of the draft (`transcript_ir`). CPace party A is the **invitee**, which speaks first (its share is `yb` in C1); party B is the **initiator** (its share is `ya` in C2). The wire names `ya`/`yb` are CirclePost's and do not follow the CPace letters. CPace inputs:
  - PRS (password) = the 5 password octets decoded from `PPPPPPPP`;
  - CI (channel identifier) = the ASCII octets `CirclePost/code/1/channel` ‖ nameplate value (2 octets, big-endian, upper bit zero);
  - sid = the 16-octet `codeSessionID` announced with the nameplate (§4);
  - ADa (invitee) = `"CirclePost/code/1/invitee"`, ADb (initiator) = `"CirclePost/code/1/initiator"`.

  Hence `ISK = SHA-512(lv_cat("CPaceRistretto255_ISK", sid, K) ‖ lv_cat(yb, ADa) ‖ lv_cat(ya, ADb))`.
- **PC-8:** From the CPace intermediate session key ISK derive with HKDF-SHA-256 (RFC 5869; IKM = ISK, salt = sid, info = the ASCII label):
  - `kI = HKDF(ISK, "CirclePost/code/1/confirm-initiator", 32)`;
  - `kV = HKDF(ISK, "CirclePost/code/1/confirm-invitee", 32)`;
  - `sas`: the 4 octets `HKDF(ISK, "CirclePost/code/1/sas", 4)` read as an unsigned big-endian integer, mod 10000, shown as 4 decimal digits with leading zeros.
- **PC-9:** ISK, kI, kV and sas MUST be erased when the pairing session ends. They are not used for any later key.

## 4. Messages on the carrier

All code-pairing messages are JCS objects carried by the device-to-device carrier, which is untrusted. They are not CP-FP-001 envelopes. Each has `type`, `profile = "circlepost-pair-code-v1"` and exactly the fields below. Unknown fields MUST be rejected.

| Step | Sender → recipient | type | fields |
|---|---|---|---|
| A | Initiator → (broadcast) | `pair-code-announce` | nameplate, codeSessionID (16 random octets, base64url) |
| C1 | Invitee → initiator | `pair-code-1` | nameplate, codeSessionID, yb (CPace share, base64url) |
| C2 | Initiator → invitee | `pair-code-2` | codeSessionID, ya (CPace share, base64url), q1 (exact Q1 text), tagI |
| C3 | Invitee → initiator | `pair-code-3` | codeSessionID, q2 (exact Q2 text), tagV |

- `ya` and `yb` are canonical unpadded base64url of exactly 32 octets. A receiver MUST reject a share that is not a canonical ristretto255 encoding or that decodes to the identity element.
- In messages, `nameplate` is the 3-character nameplate text (`NNN`, canonical alphabet).
- `T = H("CirclePost/code/1/transcript", {nameplate, codeSessionID, ya, yb})`, all four as they appear in the messages.
- `tagI = base64url(HMAC-SHA-256(kI, P("CirclePost/code/1/tag-initiator", {t:T, q1:Q1})))`.
- `tagV = base64url(HMAC-SHA-256(kV, P("CirclePost/code/1/tag-invitee", {t:T, q1:Q1, q2:Q2})))`.
- H is CP-FP-001's domain-separated JCS/SHA-256 function, `H(label, v) = base64url(SHA-256(P(label, v)))`, with the preimage `P(label, v) = ASCII(label) ‖ 0x00 ‖ JCS(v)`. Q1/Q2 inside H and P are the decoded JCS objects, exactly as in CP-FP-001 §3.5. All base64url is canonical and unpadded.

Rules:

- **PC-10:** The initiator accepts exactly one C1 per codeSessionID. Any later C1 is ignored. The invitee sends C1 only after the user typed the complete code.
- **PC-11:** The invitee verifies tagI in constant time before using Q1. On failure it MUST stop, erase its secrets and report "wrong code". It MUST NOT send C3. The invitee then validates Q1 exactly as CP-FP-001 requires of a scanned Q1 and builds Q2 from it.
- **PC-12:** The initiator verifies tagV in constant time before using Q2. On failure it MUST consume the code (PC-4) and report it. On success it validates Q2 exactly as CP-FP-001 requires of a scanned Q2.
- **PC-13:** A verified Q1 (invitee) or Q2 (initiator) is pinned with the same effect as a direct QR observation in CP-FP-001 §3.4. A Q1/Q2 obtained in code mode MUST NOT be combined with a QR observation in the same pairing session.

## 5. Binding into the CP-FP-001 transcript

- **PC-14:** In code mode, the qrCommitment of CP-FP-001 §3.5 is
  `Q = H("CirclePost/code/1/pair-code", {q1:Q1, q2:Q2, codeTranscript:T})`
  instead of `H("CirclePost/formation/1/pair-qr", {q1:Q1, q2:Q2})`. All later steps use this Q unchanged. Both sides know the mode from the session they ran; it is not negotiated in a message.
- **PC-15:** Before the invitee gives human participation consent (CP-FP-001 §3.5, before step 4) and before the initiator attests (step 5), both devices MUST show the 4-digit sas, and the initiator's user MUST confirm that both screens show the same digits. This detects a person who overheard the code and raced the intended invitee.

## 6. User interface

- **PC-16:** The UI MUST tell the user that the code is read directly from the other person's screen or spoken in person, and never sent through a messenger, e-mail or screenshot.
- **PC-17:** The roster display of CP-FP-001 §5.6 MUST show a pairing made by code as personally paired, and MAY say "paired by code" instead of "paired by QR". It is not initiator-attested.
- **PC-18:** Copying the code between two windows on the same device (for example two local profiles, CSDK-LP-001) is allowed. It is the same direct channel.

## 7. Security considerations

- Against a passive carrier observer: the observer learns nameplate, codeSessionID, CPace shares, Q1 and Q2. Q1/Q2 are public bootstrap data already (CP-FP-001 §3.4). The PAKE prevents learning or guessing the password offline.
- Against an active carrier attacker: at most one online guess per code (PC-4), probability 2^-40. Detected failures are reported (PC-5).
- Against someone who sees the code before it is used: they can race the intended invitee. The sas check (PC-15) and the intended invitee's failed attempt reveal it. With QR the same person would need to place their device in front of the initiator's camera.
- Code pairing does not change anything about colluding humans, civil identity or forwarded secrets (CP-FP-001 §3.3).
- Open qualification items: CPace library admission against the draft's ristretto255 test vectors, constant-time comparison, carrier robustness, usability of 13-character entry, measured failure rates. Until then this profile is a design candidate only.

## 8. Capability

A client supports code pairing if it implements this profile. Clients that support only CP-FP-001 QR pairing remain fully interoperable by QR. A client MUST NOT offer code pairing to a peer unless the peer announced `circlepost-pair-code-v1` on the carrier.
