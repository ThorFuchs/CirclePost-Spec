# CIR-F02A — Exact canonical formation records and portable wire witnesses

**Status:** Review-only, executable design witness; not an effective protocol edition or product-conformance claim.  
**Date:** 2026-12-02  
**Input:** [CIR-F01B-B](../CIR-F01B-B-coordinated-amendment.md), preceding review commit `a1c454dd45b634dd8a7ab0427fc25267b0617d4b`; CDA draft.18 baseline `48fbd1985b72363482c49d00e0ec1860c587e50c`.  
**Profile candidate:** cda-formation-async-v1. Neither this token nor draft.19 is admitted, advertised or allocated by this work.  
**Scope:** Exact candidate JSON objects, signed records and commitment graph, deterministic technical CDA projection, cross-language review witnesses. Pairing transcript, OOB envelope, real MLS-derived readiness, persistent lifecycle and effective coordinated CDA amendment remain gates.

## 1. Artifacts and source authority

- [Machine-readable local record definitions](CIR-F02A-wire-schema.json) (JSON Schema Draft 2020-12); select the required root from its $defs. The library root itself is not a validating schema for an arbitrary received record.
- [Complete two-member input graph](CIR-F02A-two-member-graph.json) and [portable expected checkpoints and negative raw bytes](CIR-F02A-vectors.json). Graph containers are fixture data, not a transfer envelope.
- [Python generator/check](CIR-F02A-check.py), [independent Node commitment/signature verifier](CIR-F02A-verify.mjs), and [Node relationship oracle](CIR-F02A-graph-policy.mjs).
- [CDA case planning crosswalk](CIR-F02A-cda-crosswalk.json): all 236 active IDs and five retired IDs retained from the pinned manifest; classifications are review assignments, not revised accepted case definitions or actual test results.

Preserve the FORM-01–28 and CFW01–32 crosswalk in [F01B-A](../CIR-F01B-formation-profile-candidate.md), the existing draft.18 sources, its 12 operations/15 schemas and all prior evidence. The review files in this directory add no advertised feature, route, database or production SDK dependency. A review witness MUST NOT be promoted to actual provider, MLS, client or native conformance.

## 2. Canonical encoding and admission

Candidate objects MUST use RFC 8785 JCS restricted to nonnegative canonical integer tokens 0..9007199254740991, JSON strings of valid Unicode scalars, arrays, objects and explicit null (only where the schema permits). Boolean values may appear in general JCS witnesses but not where a formation field requires another type. UTF-8 only; no BOM, invalid UTF-8, surrogate escape that does not denote a scalar, duplicate decoded names, extra fields, trailing data, negative zero, exponent, fraction, NaN or Infinity. Compare original input bytes to canonical bytes, not a lossy normalization. Parse/validate limits before unbounded work or protected semantic processing: candidate local JSON record ceiling 262144 bytes, 16 value levels, 128 members or items per container. Production streaming/preparse enforcement, exact file envelope size and resource measurements are open. The Python witness bounds after JSON decoding and is not an untrusted production parser. No general-number JCS conformance is claimed.

JCS property-name comparison uses unsigned UTF-16 code units, not Swift Unicode scalar order, locale collation or host string equality that normalizes equivalent forms. Semantic array order is separately defined; JCS does not sort arrays. Strings are not normalized. Labels may coincide; require 1..128 UTF-8 bytes, no C0/C1 controls; UI spoofing/bidi checks remain required. Schema maxLength is a character bound, not a byte bound; the semantic byte rule is additional. CDA origin syntax and canonical equivalence are governed by the existing CDA-FP/AP profiles, not merely the schema's broad HTTPS pattern.

IDs are 16 raw octets, digests and raw Ed25519/X25519 public keys 32, signatures 64, encoded unpadded canonical base64url with decode/re-encode checks (22, 43 and 86 characters respectively). Strict actual key/point validation and proof of possession are separate. Random production identifiers and distinct per-attempt independent credentials are required; the deterministic witness intentionally reuses public test seeds across isolated graph recipes and is never a production multi-Circle/key-isolation witness. Timestamps use exact integers 0..253402300799 with checked downstream arithmetic; CDA sequence/cursor values retain canonical UInt64 decimal strings and reserved floor, not JSON numbers.

## 3. Exact signed-record candidate

The JSON schema defines the closed field sets and required root types, including both body and signed wrapper definitions. Six signed record classes use exactly {body, signature}. The raw 64-byte Ed25519 signature is computed over:

    ASCII("CIR/async/1/sign/" + body.type) || 0x00 || JCS_UTF8(body)

Only the six exact case-sensitive type values below are allowed. The signature key is the pinned temporary formation key for the authorized signer, not a CDA HTTP key, MLS credential key or arbitrary key asserted by the received body. Verify proof, canonical bytes, scope, field invariants and phase; no signature alone authorizes admission. The signer IDs are stable MembershipID / technical MemberID in the one-device profile.

| Type | Authorized signer | Bound purpose and fields |
|---|---|---|
| invite | Initiator | I, slotID, unique invitationID, generation, issuedAt, expiresAt. The directly authenticated initial manifest pins the initiator's formation signing and recipient public keys; actual QR/pairing bootstrap still requires its reviewed transcript. |
| accept | Member owning that slot | I, slotID, exact signed invitation commitment, actual pairing transcript digest, acceptedAt, authorizationKey, MLS signing key, formation signing key, recipient key. |
| attest | Initiator | I, slotID, bound memberID, exact signed acceptance commitment, boundAt. |
| start | Initiator | I, B, F issuedAt, E expiresAt. |
| offer | Each noncreator | F0, own slot, revision, offeredAt, exact KeyPackage byte digest. Actual MLS bytes and lifetime checked by engine. |
| ready | Each qualified member | I, R, own slot, verified groupContextDigest, pinned formation signing key, issuedAt, purpose-specific exporterWitness. |

Every body also contains formationProfile, circleID, formationID and signerMemberID. The own-slot acceptance and attestation remain explicit; only the initiator own-slot binding has null invitation, invitationCommitment and pairingTranscriptDigest. All other bindings have a nonnull signed invitation and actual pairing digest. Own-slot keys MUST equal manifest-pinned creator keys. A signed invitation's generation and identity are bound by its exact wrapper hash in acceptance; they are not duplicated as separate mutable fields. Candidate generation/revision bound 1..32 per slot/member is a new bounded-work recommendation, not an earlier owner decision. Durable high-water, supersession, same-context retry and exhaustion handling remain lifecycle gates. Human labels, formation keys and signed pairing records never enter CDA.

M is the intended manifest (including creator formation signing/recipient public keys as a concrete freeze-time refinement). B object contains exactly I and the signed invitation/acceptance/attestation binding records. Require complete unique slot set, strictly increasing ASCII SlotID in M and B, exactly one creator, distinct MemberIDs and independent key material, exact scope and commitment equality. Actual key independence across roles, live possession, freshness, authorization and local antirollback cannot be inferred from these static records.

## 4. Canonical commitment graph

Define H(label, object) = BASE64URL(SHA-256(ASCII(label) || NUL || JCS_UTF8(object))). Binary artifact digests use SHA-256 over exact raw bytes, not a textual reencoding. All labels are exact private review domains. No registration claim.

| Value | Label | Exact preimage object |
|---|---|---|
| I | CIR/async/1/intended-manifest | M (manifest) |
| Invitation commitment | CIR/async/1/invitation | signed invite wrapper |
| Acceptance commitment | CIR/async/1/acceptance | signed accept wrapper |
| B | CIR/async/1/bound-roster | boundRoster object |
| F0 | CIR/async/1/finalization-start | start body, not wrapper; verify its signature separately |
| Offer commitment | CIR/async/1/offer | signed offer wrapper |
| R0 | CDA/1/routing-roster | descriptor D |
| C | CIR/async/1/formation-context | transcript T |
| R | CDA/1/roster-commitment | {descriptor:D,formationContextCommitment:C} |

D is the eight-field existing routing descriptor; project each accepted member's initial authorizationKey, strictly sort by ASCII MemberID, include creator exactly once, issuedAt=F and expiresAt=E. No human-only fields are projected. T contains the four preceding commitments, selectedOffers (exactly one signed-offer commitment per noncreator, no creator or null placeholder, strictly sorted by ASCII MemberID), actual mlsGroupID, mlsEpoch="1", groupContextDigest, welcomeDigest and epochAuthenticator. Compute from verified actual group state, not from an asserted digest. R is computed before readiness, never over readiness records. A complete readiness set contains one verified distinct member statement for every slot and the same R; order is immaterial for the set and does not feed back into R. The fixture graph's ready/offer list order is recipe order, not an additional wire collection rule.

The existing ten-field CDA provision body is D flattened plus C and R, and existing activation/abort body {formationID,rosterCommitment}. Provider independently validates and recomputes outer R; it does not receive T, its secret inputs, actual MLS artifacts, slot labels or formation transcripts. Existing HTTP proof and atomic activation/abort/expiry stay authoritative. H=freeze, F after full bindings, H<=F<H+604800; E=F+86400. Each binding's admitted time precedes relevant invite/H expiries; acceptedAt<=boundAt<=F. Offers/readiness emitted within F<=time<E. Remote signed timestamps are assertions, not proof of actual timely admission; qualified durable state and clock checks are necessary.

## 5. Crypto and carrier boundary

Candidate readiness uses MLS-Exporter (RFC 9420 §8.5) with exact private label CIR/async/1/readiness, Context=JCS_UTF8(exporterContext) (profile, circleID, formationID, R, memberID), Length=32. The derived value is bound in the independently signed ready body. This witness cannot prove exclusive individual possession; another member can derive the same value and collude, and the proposed construction requires independent crypto review and real engine evidence. No MLS group secret, raw exporter_secret or epochAuthenticator is exported to CDA. No real exporter calculation is performed by these scripts. Reconcile label registry concerns under RFC 9420 §17.8 before publication.

For F02B compare RFC 9180 single-shot Base HPKE plus separately signed artifact with alternative qualified transport. RFC 9180 §9.7 recommends info for auxiliary authenticated context for single-shot APIs; prefer one unambiguous canonical info binding, empty AAD, not two competing context channels. The exact recipient/authorized audience binding, envelope, QR/challenge transcript, transfer/replay limits, abort-control record and historical evidence vs fresh-message semantics remain OPEN. No invitation alone authenticates a device; a signed acceptance or fake pairing digest is not a proof of possession. No plaintext fallback, preactivation normal log, new provider mailbox or hidden route. Admission remains fail closed.

## 6. Reproduction and executed evidence

Local isolated review execution on Python 3.13.5, jsonschema 4.26.0, cryptography 46.0.4 and Node.js v22.16.0. Use the checked fixture files first; run in a disposable copy because --generate regenerates schema and checkpoint files.

    python CIR-F02A-check.py
    python CIR-F02A-check.py --generate
    node CIR-F02A-verify.mjs
    node CIR-F02A-graph-policy.mjs

The generator emits graphs-local.json in the scratch directory; compare regenerated schema/checkpoints to checked originals. The committed two-member graph is the complete data-only fixture extracted from the generated 2-member graph. Other graph inputs are reproducible by the public seed recipe. All signed bytes use standard library cryptography, not a homemade Ed25519 implementation.

| Executed review witness | Result |
|---|---|
| Python Draft202012Validator schema self-check, generated objects, exact recomputation against fixture | PASS |
| 2/3/5/8-member graph recipes, six main commitment values per graph | 4/4; 24 checkpoints |
| Independent Node canonicalization/hash and Ed25519 verification of generated wrappers | 24/24 main commitments, 86/86 signatures, 4/4 full graph digests |
| Python raw JSON negative examples and schema cardinality 1/9 | 12/12 rejected; 2/2 rejected |
| Python signed ready body tamper | 4/4 rejected |
| Python exact canonical roundtrips and both-runtime Unicode ordering/normalization witness | 8/8 roundtrips; UTF-16 ordering witness PASS |
| Node graph relationship oracle, 13 changed-field/structure inputs | 4/4 positive graphs; 13/13 mutation rejections |
| Native Swift-JSON, Kotlin, HPKE, MLS exporter/engine, real QR, persistent rollback/abort, provider runtime | NOT_RUN |

The relationship oracle is deliberately small; mutations are not a full isolated adversarial suite and may fail an earlier commitment/link assertion rather than the named downstream check. It does not validate live proof, every semantic rule, parser preallocation limits, supersession, every canonical number or actual device behavior. The Python and Node canonicalizers cover the restricted profile only. Node verification uses generated decoded values, not an independent strict parser admission test. Exact local Git blob hashes for the tested artifacts are recorded by the commit/readback check; no claim that repository CI was executed.

## 7. Next gates

- F02B — Exact OOB envelope, recipient/audience binding, QR and key proof, actual HPKE and MLS-exporter design review, replay/clock/abort and native feasibility. Define remaining signed/control schemas and full binary binding vectors. Reject or revise preferred construction if review fails.
- F02C — Coordinated effective source amendment: CDA-FP/MLS/RL/core, OpenAPI projection, fixtures, SQL/resource design, validator and publication inventory; inspect all 236 crosswalk assignments and preserve five retired IDs; add independent positive/negative fixture coverage and Swift-JSON/Kotlin exact-byte verification. No unapproved production runtime changes.
- F03 — Independent architecture/security review and explicit specification admission/freeze. S00/S01 remain gated.

No active source amendment, new edition or test-catalogue PASS follows from F02A. The newly specified field spellings, private labels, manifest key fields, 32-revision and local-record size bounds, selected-offer representation and preferred exporter/HPKE details are proposed engineering choices subject to review. The underlying owner-directed O1–O3, fixed membership and CDA boundary remain conserved.

References: RFC 8785 §§3.2.2–3.2.4 (https://www.rfc-editor.org/rfc/rfc8785.html), RFC 9420 §§8.5,17.8 (https://www.rfc-editor.org/rfc/rfc9420.html), RFC 9180 §§6,9.7 (https://www.rfc-editor.org/rfc/rfc9180.html), RFC 8032 (https://www.rfc-editor.org/rfc/rfc8032.html).
