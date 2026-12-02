# CIR-F02B — Secure pairing, protected formation transport and readiness

**Status:** Review-only exact wire/design candidate; not an effective protocol edition or product/security qualification.  
**Date:** 2026-12-02  
**Input:** [CIR-F02A](../cir-f02a/README.md), commit `a8649b9b5946bea263dd03925ed975ff608ee402`; [F01B-B](../CIR-F01B-B-coordinated-amendment.md); unchanged CDA draft.18 baseline `48fbd1985b72363482c49d00e0ec1860c587e50c`.  
**Profile candidate:** cda-formation-async-v1. No edition allocation, deployment, new CDA operation or SDK bootstrap.  
**Scope:** Closed pairing and OOB transfer shapes, authenticated recipient binding, proposed carrier and replay semantics, readiness construction and bounded design witnesses. Native ceremony, real MLS, production persistence and independent security review remain open.

## 1. Authority and files

- [Closed wire schema](CIR-F02B-wire-schema.json) (JSON Schema Draft 2020-12); select the required root from its $defs. Resolve urn:cir:review:f02a locally from the pinned [F02A schema](../cir-f02a/CIR-F02A-wire-schema.json); no network resolution.
- [Portable vectors](CIR-F02B-vectors.json): exact QR bytes, transcript and per-transfer/envelope digests, complete encrypted pair-confirm known-answer vector, public test-only input keys and negative IDs.
- [HPKE and pairing witness](CIR-F02B-check.py), [schema generator/check](CIR-F02B-schema-check.py).
- Preserve F02A exact signed records and commitment graph. The additional transfer wrapper is a recipient-specific formation-control record, not another application or CDA record. No change to the existing six signed payload types or effective OpenAPI.

All MUST language below belongs to this candidate only. Product requirements FORM-01–28 and CFW01–32 and all 236 CDA cases/five retired IDs remain conserved and unqualified. The normative source merge is F02C, not this folder.

## 2. Trust, credentials and direct pairing

Direct human recognition and mutual physical QR scanning remain the trust root. QR records are public bootstrap data, not bearer membership credentials or evidence of successful pairing. Never accept a forwarded QR screenshot or remotely asserted key as equivalent to direct recognition. Actual native capture, explicit consent, anti-relay assumptions and privacy UX require qualification. Cryptography cannot establish civil identity or prevent colluding humans from transferring secrets.

Use fresh temporary independent per-attempt Ed25519 formation signing and X25519 formation recipient keys, distinct from CDA and MLS credentials. QR-pinned key bytes and complete credential-bundle commitments are immutable during a pairing. Strict public-key and proof validation require admitted libraries. An initial signing-key signature alone is not proof of HPKE recipient-key possession. The proposed encrypted challenge exchange tests both roles without inventing a key-agreement primitive.

### 2.1 Exact QR roots

Each QR text is ASCII CIR1: followed by canonical unpadded base64url of the exact JCS UTF-8 QR object. No URI opening, implicit network action or normalization. Maximum candidate text length 2048 bytes. The two closed roots are:

- Q1 / qrInit: type=pair-qr-init; formationProfile, circleID, formationID, sessionID, slotID, intendedManifestCommitment (I), invitationCommitment, creatorMemberID, formationSigningKey, recipientKey, expiresAt.
- Q2 / qrResponse: type=pair-qr-response; same formationProfile, circleID, formationID, sessionID and slotID; q1Commitment, memberID, formationSigningKey, recipientKey, credentialCommitment.

The initiator creates Q1 for one unbound slot and a single fresh 16-byte sessionID. Before externalizing it, lock the selected signed invitation and its generation. Q1 keys MUST equal the immutable manifest's creator keys. Q2 MUST bind H("CIR/async/1/qr-init", Q1), the same scope and a distinct noncreator MemberID. The invitee generates its own bound credential bundle; credentialCommitment = H("CIR/async/1/pair-credentials", {memberID,authorizationKey,mlsSignatureKey,formationSigningKey,recipientKey}). Q2 signing and recipient public keys MUST equal the acceptance bundle keys. The creator authenticates Q2 through direct scanning of the intended participant's device.

Q1/Q2 reveal technical attempt-local identifiers and public keys to the direct observer, but no labels, full roster, secret challenges or domain content. Do not claim anonymity or unlinkability. Never export private keys in QR data.

### 2.2 Encrypted mutual challenge and membership admission

After both QR observations are locally pinned, derive Q = H("CIR/async/1/pair-qr", {q1:Q1,q2:Q2}). H is the existing F02A domain-separated JCS/SHA-256 function. The following transfers are exact ordered pair-session messages, not new independent membership authorities.

| Step | Sender → recipient | Kind | Closed payload |
|---|---|---|---|
| 1 | Initiator → invitee | pair-challenge | qrCommitment=Q, fresh secret 32-byte challenge, manifest M, signed invitation |
| 2 | Invitee → initiator | pair-response | qrCommitment=Q, challengeCommitment=H("CIR/async/1/transfer", exact step-1 signed wrapper), echo=step-1 challenge, fresh independent secret 32-byte challenge |
| 3 | Initiator → invitee | pair-confirm | qrCommitment=Q, responseCommitment=H("CIR/async/1/transfer", exact step-2 signed wrapper), echo=step-2 challenge |
| 4 | Invitee → initiator | acceptance | Exact F02A signed accept wrapper |
| 5 | Initiator → invitee | attestation | Exact F02A signed attest wrapper |

Before sending step 2, the invitee verifies the initiator's pinned signature and actual decrypted challenge, canonical M/I, intended roster, signed invitation, QR scope and own slot. Human participation consent is required before step 4, not inferred from challenge response. Before step 3 the initiator verifies the invitee's pinned signature, exact response link and echo. Before step 4 the invitee verifies step 3 and its own challenge echo. All three messages are signed by the direct QR-pinned key and protected to the other pinned recipient key. Echo values MUST remain encrypted in transit, never publicly displayed or forwarded as proof to other members. Under honest noncollusion/direct-session assumptions this binds access to both recipient keys and formation signers; it does not prove a nontransferable private key or defeat a malicious cooperating relay.

Both sides independently derive pairingTranscriptDigest = H("CIR/async/1/pair-transcript", {qrCommitment:Q,challengeCommitment:H("CIR/async/1/transfer", step1),responseCommitment:H("CIR/async/1/transfer", step2),confirmCommitment:H("CIR/async/1/transfer", step3)}). Here step1/2/3 are complete exact signed transfer wrappers, including their envelope IDs and payloads, not ciphertext or a newly signed replacement. This avoids a cycle through acceptance. F02A acceptance binds that digest and exact invitation wrapper commitment; initiator verifies the Q2 credential bundle, consent evidence, durable invitation generation and all scope/uniqueness rules before atomically consuming the slot and signing attestation. Invitee remains provisional until validated attestation or the same authenticated binding is included in complete B. Creator own-slot handling remains F02A's explicit null-invitation rule.

Persist exact outbound messages and their consumed state before I/O, and accepted steps before responding. No competing in-flight pairing for the same slot. Same exact transfer retry is idempotent while admissible; a restart with uncertain in-progress state requires a fresh session and, if necessary, a fresh invitation generation. A different signed pairing transcript for an already admitted slot never overwrites it. Invitation reissue/supersession follows F02A/F01B-B. The initiator's slot binding is not global proof of real-world identity.

## 3. Exact protected envelope

Candidate format cir-oob-v1 is one canonical JSON object: {format,recipientKeyDigest,envelopeID,enc,ciphertext}. format is fixed, recipientKeyDigest=BASE64URL(SHA-256(raw 32-byte recipient public key)), envelopeID=fresh 16-byte CSPRNG identifier, enc=32-byte RFC 9180 encapsulated key, ciphertext=exact AEAD output with its 16-byte tag. All binary values use canonical unpadded base64url. No nonce field, suite negotiation, clear sender ID, Circle ID, roster or artifact kind. The recipient key digest is a routing hint and permits same-key correlation to an observer; it is not authentication or a global key directory. Select at most one matching locally known attempt/recipient key; ambiguous or unknown scope fails closed, no unbounded key search or network lookup.

Use RFC 9180 single-shot Base mode, KEM 0x0020 / KDF 0x0001 / AEAD 0x0001. Each new envelope uses fresh cryptographic randomness and one independent context at sequence 0; never reuse an ephemeral test seed or HPKE context in production. Exact info bytes:

    ASCII("CIR/async/1/hpke-info") || NUL || JCS_UTF8(hpkeInfo)

hpkeInfo is {format,formationProfile,circleID,formationID,recipientMemberID,recipientKeyDigest,envelopeID}. The receiver reconstructs private scope from local pinned state and visible routing fields, never trusts the decrypted body to select a different key. AAD is exactly empty (RFC 9180 §9.7 single-shot auxiliary-context guidance). All corresponding inner/outer fields MUST agree. No raw recipient key or HPKE/MLS secrets enter CDA.

HPKE Base provides confidentiality to the recipient, not sender authentication. Its plaintext is exact JCS_UTF8({body,signature}), where signature is raw Ed25519 under the independently authorized formation signing key over ASCII("CIR/async/1/sign/transfer") || NUL || JCS_UTF8(body). The closed body has exactly type=transfer, formationProfile, circleID, formationID, signerMemberID, recipientMemberID, recipientKeyDigest, envelopeID, intendedManifestCommitment, issuedAt, expiresAt, kind, payload. All keys use F02A exact encodings. Validate with the selected transfer schema root, strict JCS, exact role/phase and the authorized local key; never verify against an untrusted key merely supplied by the payload. Original F02A signed records keep their own independently verified signatures and exact preimages.

Before decrypt: enforce byte/structure ceilings, canonical base64url and exact decoded lengths, resolve one pinned recipient key. After authenticated decryption: enforce strict canonical inner bytes, closed schema, exact context/time, pinned signature, original inner evidence, phase and lifecycle before admission or mutation. Unknown format, scope, kind, recipient, invalid signature, malformed ciphertext or terminal state MUST NOT trigger plaintext fallback or a network request. A successfully opened outsider ciphertext is still rejected if its transfer signer is not authorized. No user-visible plaintext error/log leakage. Use reviewed constant-time cryptographic operations and qualified secret storage; no custom HPKE.

| Proposed local bound | Value |
|---|---:|
| QR text | 2048 bytes |
| Signed transfer plaintext | 262144 bytes |
| Decoded HPKE ciphertext | 16..262160 bytes |
| Outer canonical JSON | 360448 bytes |
| Exact HPKE info | 1024 bytes maximum |
| One TLS KeyPackage | 8192 bytes maximum |
| One common TLS Welcome | 65536 bytes maximum |
| Accepted distinct envelope IDs per local recipient/attempt | 1024 |

The record-depth and per-container limits of F02A remain. The envelope has its own outer byte ceiling. Decode/re-encode checks and byte limits are additional to JSON Schema string-length checks. The limits are candidate engineering choices; measure actual engine sizes, parser preallocation/work, ciphertext expansion, mobile carrier/QR viability and bounded retry under the full eight-member profile. Do not truncate to fit; fail safely if not supported. No change to CDA maxControlBodyBytes, payload limits or retention.

## 4. Transfer kind and authority matrix

The schema has ten closed discriminated transfer variants. The first five are pairing-specific and use the exact pair session and direct QR-pinned counterpart only. No relay or rewrapping of those five messages. After pairing, only authenticated complete bound-roster evidence permits a participant to resolve another member's temporary keys; a relayer never establishes a new identity association.

| Kind | Exact payload | Authorization and phase |
|---|---|---|
| pair-challenge / pair-response / pair-confirm | §2.2 | Direct ordered session only |
| acceptance / attestation | F02A wrapper | Direct session; historical signed evidence may appear later in B, not as fresh binding |
| finalization-start | {boundRoster,start} | Initiator → every bound member; verify B and signed start against pinned M, complete roster, F/E |
| keypackage-offer | {offer,keyPackage} | Noncreator → initiator; verify current signed offer and exact decoded TLS KeyPackage digest/engine validity under F0 |
| initial-group | {finalizationCommitment,selectedPackages,welcome,groupContextDigest,formationContextCommitment,rosterCommitment} | Initiator → each noncreator, after exact selection lock; selectedPackages contains exactly one {offer,keyPackage} per noncreator in ASCII MemberID order; no creator placeholder |
| readiness | Exact F02A signed ready wrapper | Original bound signer, or authorized bound relay to another bound recipient, only for the same verified formation; preserve original wrapper/signature |
| abort | {finalizationCommitment,rosterCommitment}, each nullable | Own signed advisory stop to an authenticated counterpart/bound member; no relay or authoritative global abort |

An initial-group recipient verifies its pinned B/start, each selected signed offer and exact package bytes/digests, own current selection, complete group scope and actual MLS Welcome/tree/context. Derive T locally, including actual epochAuthenticator; reconstruct C/R and compare the claims. Never transport raw T or MLS secrets. Creator performs the same actual-state verification. Selected offer/package list and Welcome are not alternate editable rosters. Both keypackage-offer and initial-group carry actual binary MLS objects encoded base64url, not JCS-reencoded TLS. Actual parsing/validation, maximum sizes and package supersession remain real engine gates.

A readiness relay creates a new recipient-specific signed transfer and fresh HPKE envelope but MUST preserve the nested original ready wrapper and its signer. Verify both signatures separately. A relayer cannot count for the original signer, create readiness for another member or replace the locally computed group evidence. The candidate uses one original ready statement per transfer, allowing creator distribution or later bound peer relay without a permanent administrator. No relay for other kinds. Before all participants have obtained and validated B, direct counterpart trust alone is insufficient to authorize a third-party relay.

Abort is advisory to the recipient; it never replaces existing CDA formation-abort/Leave operations. Null F0 and R are allowed only before the corresponding local contexts exist, nonnull R requires nonnull F0. Compare nonnull commitments against known local state; a conflicting context is a safety conflict, not a trusted global terminal outcome. A signed valid abort signal blocks the unfinished local attempt as specified by the reviewed lifecycle; unknown signers cannot stop it. Notify user and reconcile possible CDA provisioning/activation under the existing authoritative transaction contract. No automatic Leave, no resurrection, no assertion of remote cancellation.

## 5. Time, idempotency, privacy and persistence

H/F/E retain F01B-B meanings. For direct pairing, Q1.expiresAt is at most the minimum of creator pairing start+1800 seconds, invitation expiry and human-formation cutoff. Each peer also enforces its own monotonic 1800-second session bound. Candidate OOB fresh-transfer admission has no future-issued tolerance: trusted issuedAt <= now < expiresAt, with issuedAt/expiresAt within the relevant committed window; expiry equality rejects. Direct transfer expiry equals Q1 expiry; finalization transfers expire at E. Before finalization, an advisory abort may use the currently authorized pair/human deadline; after F it uses E. No fresh admission past a local stop or relevant cutoff. A late observation of an already valid CDA active outcome is not fresh OOB admission or new activation.

Distinguish a newly admitted message from historical signed evidence inside B/start/other authenticated artifacts; a previously bound invitation expiring does not undo its accepted historical binding. Historic evidence cannot authorize a new slot, refresh a deadline or bypass actual monotonic/durable admission. Clock uncertainty or uncertain restart state fails closed. Time semantics remain subject to native clock/persistence qualification.

Persist accepted envelope identity scoped to recipient and attempt with exact canonical envelope digest, signer, phase and semantic effect. Only authenticated/authorized/admitted messages consume the finite accepted-ID budget. Exact same ID and bytes while eligible has no second effect. A valid same-ID different envelope conflicts and MUST NOT overwrite existing state. A new envelope carrying an already accepted original statement is semantically idempotent, not a second signature or new membership. Superseded generations, reordered challenge stages, late records and terminal contexts cannot reopen. Untrusted failures do not allocate unbounded durable replay state. The proposed 1024 bound is a design ceiling, not a proved capacity/availability guarantee; exhaustion fails safely. Retain only minimal necessary evidence and non-reuse facts for the qualified attempt/terminal lifetime. Do not store all sensitive transcripts indefinitely or export operational secrets to backups.

Native share/import of opaque artifacts is the preferred feasibility carrier; the actual experience, artifact opening, transfer order, recovery prompts and platform routing require UX/native evidence. No hidden file-sharing service, automatic plaintext downgrade, CDA mailbox or preactivation Append/Fetch/Push. Visible key hint/size/timing and transport metadata may correlate, and compromise of a temporary recipient key may expose previously encrypted artifacts. HPKE does not supply MLS forward secrecy for stored formation artifacts or replay protection by itself. Erasure and backup boundaries require qualified native storage; delete temporary private material once no longer required, without compromising authorized reconciliation.

## 6. Readiness decision candidate and security limits

Keep the F02A exporterContext and ready body: MLS-Exporter (RFC 9420 §8.5), Label="CIR/async/1/readiness", Context=JCS_UTF8(exporterContext), Length=32. Derive only from verified actual epoch-1 state and compare the purpose-specific witness in each individually signed ready record. Preserve independent formation signing key, complete member set, I/R/groupContext/slot checks, durable single-context lock before externalization and no application messages before matching active CDA state. Do not derive from a supplied digest or export raw exporter_secret/epochAuthenticator.

Comparison: genuine MLS-authenticated control messages carried OOB would also require individual authenticated signatures and correct group context, ordering, replay/crash semantics and engine support; they may consume MLS sending generations before CDA activation. The exporter + separately signed record is preferred for keeping regular message ratchets untouched. This is a review recommendation, not an admitted construction. Shared group exporter values do not prove exclusive individual possession; another member can derive another signer's expected witness and collude. Neither option establishes human identity, nontransferability or global fork detection. Honest common signer + durable nonrollback single-context lock provides the stated conditional conflicting-finalization protection; malicious substituted identities, collusion, stale backups and provider equivocation remain limitations. Independent review, actual RFC 9420 engine/vector and native interoperability evidence, label registry review (§17.8) and adversarial persistent traces are mandatory.

## 7. Executed local design evidence and reproduction

Python 3.13.5, OpenSSL 3.5.5 libcrypto HPKE API, cryptography 46.0.4, jsonschema 4.26.0. Deterministic public test seeds only. The witness calls library primitives, not an in-house HPKE implementation. Run in a disposable copy with adjacent F02A directory; generate scratch fixtures before schema witness. Do not run --generate in a source checkout whose checked artifacts must remain pristine.

    python CIR-F02B-check.py
    python CIR-F02B-check.py --generate
    python CIR-F02B-schema-check.py
    python CIR-F02B-schema-check.py --generate

The local generation and checked-fixture comparisons were actually executed. Commit/readback verifies the tested file bytes via Git blob hashes. Full scratch graph is reproducible and is deliberately not checked in; the compact fixture has the complete pair-confirm HPKE vector, QR texts and exact checkpoints.

| Witness | Local result |
|---|---|
| RFC 9180 Appendix A.1.1 sequence-0, Base suite 32/1/1 | Expected enc and ciphertext, successful decrypt: PASS |
| CIR pairing signed/encrypted transfers | 5/5 round trips, linked transcript and signed acceptance/attestation |
| Relay of an unchanged original ready wrapper | 1/1, original signature verified; synthetic MLS |
| Envelope/crypto/scope negatives | 14/14 rejected, including wrong actual HPKE private key, context/recipient/ID, bitflips, wrong signing key and outsider valid HPKE |
| Pairing graph mutations | 7/7 rejected; relationship checks, not isolated re-signed adversarial cases |
| Same-ID model | Exact retry no second effect; authenticated changed bytes same ID rejected |
| Closed schema library | 10 transfer variants defined; 19 positive fixture objects and 9 structural negatives executed |
| Native QR/consent, bounded parser/resource work, clock/crash/rollback, independent HPKE implementation, actual MLS/KeyPackage/Welcome/exporter, full carrier/lifecycle, provider, CI | NOT_RUN |

QR fixture text lengths 741 and 688 bytes; actual scan viability untested. Transcript commitment tmH9w0bl2tctt0Z_FtFtCHErMkvr5lKwuUcVaHXWUJs. Python witness uses pinned test expectations and a reduced relationship oracle; the outer-envelope dict is not a production raw-byte parser. It does not compose all schema/crypto/state guards into a qualified receiver, model every stage/retry or prove device possession/identity. The four remaining transfer variants finalization-start, keypackage-offer, initial-group and abort have closed candidate shapes but were not exercised as positive encrypted payloads. The ready relay uses synthetic MLS values, not an actual exporter computation. Only one published RFC vector and one HPKE implementation were exercised. No product PASS or security certification follows.

## 8. Conservation and next gate

Keep the effective CDA draft.18 and current 12 operations/15 schemas unchanged. Retain fixed human membership, 2–8 target, separate 7-day/30-minute/24-hour windows, no provider-assisted formation and CR-02 recovery gate. F02B proposes the exact additional field names, QR prefix, transfer domain, HPKE info, fresh-transfer time interpretation, temporary-key and resource limits, relay/abort/selection semantics; these require review and were not prior owner-ratified wire details.

- F02C: coherent successor integration of the normative sources, exact OpenAPI projection, fixtures, SQL/resource design, complete catalogue and publication inventory; inspect all 236 case assignments, retain historic IDs and no old-profile fallback. Add remaining transfer/negative and independent exact-wire witnesses. Do not promote incomplete designs to effective advertised capability.
- F03: independent cryptographic and architecture review and explicit specification admission/freeze, with unresolved engine, native UX/storage, Swift-JSON/JCS and provider qualification separately gated. SDK bootstrap remains gated.
- If OOB UX, proof binding or resource measurements fail, revise the design before admission, not silently add CDA endpoints.

References: RFC 9180 §§5–6, 9.7, Appendix A.1.1 (https://www.rfc-editor.org/rfc/rfc9180.html); RFC 9420 §§8.5,17.8 (https://www.rfc-editor.org/rfc/rfc9420.html); RFC 8032; RFC 8785. The published HPKE test vector is public test material, never production key material.
