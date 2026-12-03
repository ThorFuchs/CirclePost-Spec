# CIR-F03B-3/SEC — Readiness assurance and explicit adversary limits

**Status:** Engineering/security review candidate for F03A-08, NOT an independent cryptographic signoff.  
**Input:** ratified F03B-1 and F03B-2, materialized CDA-FP-001 §5.4 and CDA-MLS-001 §2, existing F02A ready and exporterContext field sets.  
**Compatibility:** no new REST operation, MLS cipher suite, local signed-record field, preactivation log message, or authentication service.

## 1. Conditional assurance objective

The first shared Circle profile targets **local authenticated agreement**, not global Byzantine consensus. Under an honest participating client, qualified native key custody/nonrollback persistence, actual RFC 9420 MLS epoch-1 membership validation, pinned exact intended-and-bound roster, a conforming non-equivocating CDA Provider, at least one honest bound signer common to conflicting claimed complete sets, and a human initiator faithfully associating remote humans with their slot attestations:

1. Each honest client locally computes a single immutable I, B, F0, T, C and R from accepted evidence and actual MLS state, not from externally asserted hashes.
2. Before readiness issuance, the client durably locks one finalization context. All n distinct signer roles must be represented exactly once in the complete authenticated ready set, each with matching pinned MemberID/SlotID, exact I/R/initial GroupContext and exact original signature bytes.
3. Before local G03, each ready body carries the expected purpose-bound 32-byte value from the actual locally verified epoch-1 group. Before application use, the local client also requires its exact own authorization confirmation and authenticated matching active CDA state, with no local stop/conflict/closed observation.
4. An honest signer with nonrollback storage will not issue two incompatible readiness records for one attempt. Conditional common-honest-signer intersection and one pinned immutable CDA descriptor prevent two *fully conforming honest* local activations under incompatible contexts; provider compromise, collusion and malicious identity substitution are outside that safety claim.

This is conditional safety, not a delivery/termination guarantee. The remote observer cannot independently know a person is honest. Human recognition is direct only with the coordinator, and third-party people are initiator-attested.

## 2. Concrete preferred construction (review candidate)

Exactly reuse F02A `exporterContext` fields: formationProfile, circleID, formationID, rosterCommitment and **claimed original MemberID**. Apply JCS_UTF8 to this closed object (without adding a hidden field). In each honest endpoint, call the admitted *actual RFC 9420 §8.5* MLS-Exporter with the exact label `CIR/async/1/readiness`, Context=the canonical UTF-8 bytes and Length=32. The exact result is canonical base64url in the existing F02A `readyBody.exporterWitness`; the signed body already binds I, R, slot, actual initial groupContextDigest, signerMemberID, formationSigningKey and issuedAt. Verify the complete signature against the pinned authorized formation key after canonical admission and cross-scope comparisons. No relayer may impersonate or replace the inner original signature; an allowed recipient-specific OOB relay may carry unchanged original bytes.

The MLS exporter produces key material bound to the group's current epoch; **every holder of the same epoch's group state can derive the expected exporter for any MemberID context**. It is not a signer-exclusive credential, proof of key possession by that *particular* participant, proof of noncollusion, proof of an intended natural person's identity, a nontransferable secret or server attestation. The independent Ed25519 signature proves use of the bound formation signing key under its compromise assumptions, not human liveness. A malicious member who possesses the shared epoch secret can compute anybody's exporter witness but cannot forge their uncompromised signature. A compromised signer collaborating with such a member can supply a convincing ready statement without maintaining its own MLS state. No stronger claim is made.

A ready's exporter witness is purpose-scoped, but is still a value derived from protected group key material. Do not send it to CDA, a regular MLS log, application content, diagnostics or analytics, expose it in plaintext formation artifacts, use it as an encryption/authentication key, or retain it longer than bounded verification evidence. Deliver within the authenticated recipient-specific protected F02B carrier. The raw `epochAuthenticator` and exporter_secret remain private local MLS-derived state; never export either to CDA or user interfaces. GroupContext digests and roster hashes are not alternate secret proofs.

## 3. Adversarial acceptance and failures

| Scenario | Required behavior |
|---|---|
| Missing signer or same signer counted twice | G03 false; never activate |
| Valid group witness but invalid/unknown individual signature | Reject; no signer credit |
| Valid signature on another I/R/group/slot or epoch-derived witness | Reject; sticky conflict when authenticated incompatible context |
| One signed ready relayed twice in different valid outer envelopes | Count the original signer only once; no replacement of its signed bytes |
| Two different valid signed ready contexts from same signer/attempt | Sticky fork conflict, never pick by arrival time |
| Ready arrived before verified local G01/G02/one-context durable lock | Hold or reject according to phase; never expose or count as G03 |
| Provider reports active without own G03 and exposed own activation proof | Conflict; no normal payload |
| Local stopped or verified closed, even if later active status observed | Preserve stop/terminal; no silent activation or automatic Leave |
| Malicious coordinator substitutes a remote human with a cryptographically valid other person | Cannot be prevented by group exporter; product must show the authenticated initiator-attested trust boundary |
| Malicious member colludes, leaks exporter, or shares signing key | Outside signer-exclusive proof; review compromise/visibility and no unconditional fork claim |
| Native backup rolls back a durable context lock | Abort/reconcile; no local acceptance or re-sign on uncertain state |

Maintain single-context nonrollback facts and no early regular MLS send generation. Retain the current MLS-Exporter + separately signed body as the **preferred candidate**, not as a security theorem or fully admitted engine profile. MLS-authenticated control carried outside the normal CDA log is an alternative only after separate sender-ratchet, ordering, one-use and API capability review. The preferred construction does not consume normal application/handshake ratchet generations in the intended API.

## 4. Independent-security and engine admission gates

Before freeze, an independent cryptographic reviewer must accept or amend (a) the exact conditional assurance goal, (b) per-member context binding and exporter label/registerability under RFC 9420 §17.8, (c) the role-separation and collusion limits, (d) actual epoch-authenticator/initial context validation, (e) rollback/one-use and conflicting-finalization safety assumptions, (f) artifact confidentiality, erasure and provider-equivocation exposure. No claim is made that the label is IANA-registered.

Before **implementation conformance**, actual qualified MLS engine output for genuine two/three/five/eight-member epoch-1 groups must match portable engine/client vectors across independently driven Swift/Kotlin participants, including wrong epoch/roster/slot, missing/duplicate signer, compromised signer, another group member computing a different participant's exporter, duplicate exact relay, delayed OOB transfer, fake context hashes, activation-vs-stop and fork/rollback cuts. A passed mock signature/HMAC witness is not genuine MLS-Exporter evidence.

**Review scope:** F03A-08 correction candidate ready for owner/security review, not owner-ratified by this sprint and not independently closed. References: RFC 9420 §§8.5, 8.7, 17.8; RFC 9180 §9.7; existing F02A and F02B contracts.
