# CP-AP-001 — HTTP Authentication Profile

**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-01, AC-02) open. Not a qualification.  
**Version:** 1.1-draft.3  
**Applies to:** Every protected CirclePost V1 HTTP request

## 1. Scope

This profile defines the HTTP request authentication and replay-protection rules for CirclePost V1. It uses RFC 9421 HTTP Message Signatures and RFC 9530 Digest Fields with Ed25519.

The profile does not establish human identity, professional authority or application-domain permissions. It proves that a request is authorized by a Circle-scoped Member endpoint.

## 2. Key and trust model

Each Circle membership has one active Ed25519 HTTP authorization key pair. The private key remains on the Member endpoint. The Delivery Service stores only the corresponding raw 32-octet public verification key in that Circle's roster.

Key lookup is exclusively scoped to (CircleID, MemberID, keyID). For the three formation routes under /v1/formations/{formationID}, the Circle is resolved from the path FormationID through the Delivery Service's current record; the replay and quota scope remain the internal CircleID. There is no global PKI, public-key directory, user account or cross-Circle key identity. The HTTP authorization key MUST be separate from the MLS credential signing key.

The public key is bound to the Member's roster entry by the QR/out-of-band formation process. The candidate transcript and canonical roster commitment are specified in CP-FP-001 (OI-02 review pending).

## 3. KeyID and public-key encoding

A keyID MUST be generated from 16 cryptographically random octets using a cryptographically secure random number generator. It MUST be encoded as canonical unpadded base64url, exactly 22 characters. It is unique within one (CircleID, MemberID) membership and MUST never be reused.

An Ed25519 public key MUST be the raw 32-octet RFC 8032 public-key value. CirclePost JSON represents it as canonical unpadded base64url, exactly 43 characters. The Delivery Service MUST reject any other length, encoding, algorithm or private-key material.

## 4. Required HTTP fields

Every protected request MUST include exactly one occurrence of each of these HTTP header fields:
- CirclePost-Member-ID: the Circle-scoped MemberID;
- Signature-Input: exactly one RFC 9421 signature dictionary member;
- Signature: exactly one RFC 9421 signature dictionary member with the same label.

Signature-Input and Signature MUST be sent as header fields, not trailers. Duplicate field occurrences or multiple dictionary members MUST be rejected.

The signature entry label is not fixed by CirclePost. A verifier MUST require exactly one entry in each field and matching labels. It MUST NOT assign protocol identity or trust to the label. The application-specific tag parameter is the stable CirclePost discriminator and MUST equal circlepost-v1.

The RFC 9421 alg parameter MUST be absent. Ed25519 is selected by the CirclePost profile and the Circle-local key record. The Delivery Service MUST reject any non-Ed25519 key or attempt at algorithm downgrade/substitution. Signing and verification MUST follow RFC 9421 Section 3.3.6 and RFC 8032 Ed25519 over the signature base with no prehash. The resulting signature MUST be exactly 64 octets and is carried as an RFC 9421 Structured Fields Byte Sequence in Signature.

The keyid parameter MUST contain the exact 22-character keyID registered for the addressed Circle and Member.

## 5. Signature parameters

The signature parameters MUST be serialized in this order:
1. created;
2. expires;
3. keyid;
4. nonce;
5. tag.

All five parameters are REQUIRED. created and expires are integer UNIX timestamps in whole seconds. nonce is a fresh 128-bit CSPRNG value encoded as canonical unpadded base64url, exactly 22 characters. tag is exactly circlepost-v1.

The signature parameters are part of the RFC 9421 signature base. The covered-component order and parameter order MUST NOT be changed within CirclePost V1.

## 6. Covered components and order

For every protected request, the covered components MUST begin in exactly this order:
1. @method;
2. @target-uri;
3. circlepost-member-id.

For a request carrying HTTP content, append exactly:
4. content-digest with the RFC 9421 sf component parameter;
5. content-type.

For the Append operation only, append:
6. circlepost-message-id.

No other component is required by this profile. A verifier MUST reject a request with a missing, duplicated, reordered or additional covered component.

@target-uri covers the complete target URI, including authority, path and query. The signer and verifier MUST use RFC 9421 derivation and canonicalization; CirclePost does not define a custom signature-base format.

The CirclePost-Member-ID header MUST equal the MemberID addressed by the operation. For key-rotation routes that also contain a memberID path parameter, the header and path value MUST match exactly.

## 7. Content integrity

A CirclePost request carrying HTTP content MUST include exactly one Content-Digest field and exactly one Content-Type field. Requests without HTTP content MUST NOT include either field. CirclePost-Member-ID MUST occur exactly once; CirclePost-Message-ID MUST occur exactly once on Append and MUST NOT be duplicated.

CirclePost V1 supports only the sha-256 member in Content-Digest. The field MUST contain exactly one Structured Fields Dictionary member and MUST use RFC 9530 byte-sequence syntax, for example sha-256=:BASE64:. The Delivery Service MUST recompute SHA-256 over the exact received HTTP message content and compare the result before executing the operation.

The signature MUST cover content-digest with the RFC 9421 sf parameter and content-type. The sf parameter requires RFC 9421 strict Structured Fields serialization of the Content-Digest value.

**Accepted spellings.** A client MUST send Signature-Input, Signature and Content-Digest in their canonical serialization. A Delivery Service MUST also accept these other spellings of the same value, which RFC 9651 (the successor of RFC 8941) allows, and no others:

- in Signature-Input, additional space characters after the opening parenthesis, between components, before the closing parenthesis and after a semicolon;
- `sf=?1` instead of `sf`;
- leading zeros in created and expires, up to 15 digits in total;
- in Signature and Content-Digest, a byte sequence whose `=` padding is omitted completely.

It MUST verify the signature over the canonical serialization of the parsed values, not over the received spelling. Every other deviation is an invalid proof, in particular incomplete padding, unused base64 bits that are not zero, and parameters on the digest member. The OpenAPI pattern for Content-Digest describes the canonical form that a client sends.

Content-Encoding MUST NOT be sent. A Delivery Service MUST reject a request containing it. Content-Digest and Content-Type MUST be header fields, not trailers. CirclePost V1 therefore avoids ambiguity between the bytes hashed by the client and the bytes delivered to the Delivery Service.

CirclePost JSON digest values use unpadded base64url for the digest bytes. This is distinct from the standard Base64 byte sequence inside the HTTP Content-Digest field.

## 8. Signature time validation

Let now be the Delivery Service's trusted UTC time expressed as integer UNIX seconds. A request is time-valid only when every condition below holds:

- created <= now + 60;
- created >= now - 300;
- expires > now;
- expires > created;
- expires - created <= 300;
- expires - now <= 300.

created and expires MUST be integers with no sub-second precision. A Delivery Service MUST reject a signature that fails any condition. There is no expiry grace period. The 60-second tolerance applies only to a future created timestamp; it does not extend expires.

A timestamp syntax or type error is an authentication failure. A well-formed signature outside the accepted time window MUST return 401 circlepost.signature_expired.

## 9. Replay protection

After parsing, key resolution, time validation, content-digest validation and successful Ed25519 verification, the Delivery Service MUST perform CP-RL-001 proof admission: recheck current proof eligibility, reject any previously accepted nonce, and atomically consume the fresh nonce and charge the appropriate per-Member request lane before executing the protected operation. A rate rejection before this atomic admission consumes neither nonce nor budget; a failure after admission consumes both. Never allocate per-claimed-Member quota state for an unauthenticated proof.

The replay uniqueness scope is (CircleID, MemberID, keyid, nonce). A unique constraint or equivalent atomic compare-and-insert MUST ensure that concurrent requests using the same nonce result in at most one accepted request. A duplicate nonce MUST return 401 circlepost.nonce_replayed.

The Delivery Service MUST retain each accepted nonce until the corresponding expires timestamp. It MAY delete the record only after expiry. A request that fails after nonce consumption still consumes the nonce.

A retry after a lost response MUST be signed with a fresh nonce and fresh Signature-Input/Signature values. Append retries MUST reuse the same CirclePost-Message-ID, exact body bytes and immutable atHead predecessor; append idempotency applies only while active and retained. The timestamp-bound MessageID and absent-entry first-admission window in CP-RT-001 are application transport rules, distinct from signature expiry and nonce replay. The closure gate takes precedence. Leave retries are bodyless and use the exact departing key under CP-CL-001's narrowly scoped receipt exception.

## 10. Provisioning and activation bootstrap

For the initial PUT /v1/formations/{formationID} request, the Delivery Service verifies the creator's signature against the public key for the creator's MemberID included in the submitted roster. This proves possession of the corresponding private key; it does not establish trust in the other roster entries.

All initial roster keys remain pending while the Circle is pending. The initial formation authorization paths are exactly those in CP-FP-001: creator provisioning/retry, each Member's own activation and formation abort. Existing Circle retries MUST use the stored initial creator key. Terminal receipt/error verification against retained historical keys is restricted to CP-FP-001 and grants no operational access. When every roster Member has confirmed the exact roster commitment, the Delivery Service MUST atomically activate the Circle and all initial Member keys.

The OI-02 candidate CP-FP-001 defines these bindings. Its pending/terminal rules and CP-CL-001's ordinary Leave/closure rules supplement this profile without changing Ed25519 signatures, digests, nonce or time parameters. At durable mutation or read-snapshot selection, recheck current authorization, state and applicable deadline. The only proof against a revoked departure key is exact same-key, same-Member, same-Circle, bodyless POST Leave receipt recovery within its strict window; ordinary authorization is never restored.

## 11. Error handling

Implementations MUST use the CirclePost error codes in spec/ERROR-CODES.md. Invalid signatures, missing required fields, unknown keyIDs and invalid key states MUST fail closed. Delivery Services MUST NOT reveal private keys, signature bases containing secrets, or raw authentication diagnostics.

## 12. References

- RFC 9421 — HTTP Message Signatures.
- RFC 9530 — Digest Fields.
- RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA).


## 13. Canonical HTTP ingress and routing (AC-02, amended by CDA-D14)

At the Delivery Service's verification point, authenticate the external canonical HTTPS origin pinned in CP-FP-001 and use one single observed request representation (the *verifier view*) for target syntax checks, routing, RFC 9421 @target-uri derivation and all subsequent processing. Scheme and authority MUST come from the Delivery Service's trusted ingress configuration, never from caller-provided Forwarded or X-Forwarded fields. No absolute-form, authority-form, asterisk-form, userinfo, fragments or redirects. Intermediaries before the verification point MAY only merge adjacent slashes, percent-decode or re-encode, and combine repeated field lines per RFC 9110 §5.3; any other target or header rewriting on CirclePost hosts MUST be disabled. The verifier view MUST satisfy the canonical grammar below; a non-conforming view is rejected, never repaired. The values of CirclePost-Member-ID, Signature-Input, Signature, Content-Digest, Content-Type and CirclePost-Message-ID MUST NOT contain a comma; a comma in any of them is treated as a duplicate occurrence (invalid proof, or generic 400 for Content-Type). Clients MUST send exactly the canonical form and MUST NOT rely on intermediary normalization. A deployment with a raw-observing ingress MAY additionally reject non-canonical raw requests before normalization. The design rationale is recorded in [RATIONALE.md](../RATIONALE.md).

Enforce CP-RL-001 target/header/stream limits and strict HTTP framing before lookup; reject ambiguous length/framing, duplicate security fields (case-insensitive name), field/trailer confusion. Path alphabet is ASCII letters, digits, hyphen, underscore and slash; reject percent signs/escapes even for unreserved characters, dots, backslashes, internal empty segments, non-ASCII, whitespace and control characters. No decoding, case folding, slash collapsing or repair. A target has at most one '?' separator. A present query is nonempty and contains only ASCII letters, digits, hyphen, underscore, equals and ampersand. After bounded raw syntax checks, literal former Welcome path (optional trailing slash) and reserved receipt descendant segments under CP-DR-001 are unassigned, independent of method, credential, CircleID validity or lifecycle. Ignore a syntactically bounded query on these reserved paths. Return identical generic 404 before body parsing, proof, lookup or allocation. Other unassigned paths or unsupported method/template combinations return the same generic 404; no resource-specific Allow list. Assigned operations match exactly the 13 method/templates in CP-0001 Appendix A (12 Core/Push templates and the optional client admission issuance template, which is unassigned unless client-admission is advertised). No trailing slash for assigned routes. A malformed identifier in an exact assigned template returns generic 400 circlepost.invalid_request. For Fetch query MUST be exactly after=<canonical unsigned decimal> followed optionally by &limit=<canonical positive decimal>. For Append query MUST be exactly atHead=<canonical unsigned decimal>. Reject unknown, duplicate, reordered or empty query parameters. No query for any other assigned operation. Decimal arithmetic remains exact; existing row clamp applies.

CirclePost clients MUST NOT use Authorization or cookies for authentication, conditional or Range requests, Content-Encoding or proof trailers. Reject Authorization, Cookie, Range and If-* conditional fields on assigned CirclePost requests with generic 400 before lookup. Proxy authentication at its own hop is not a CirclePost credential. The CirclePost-Admission-Token field of CP-CA-001 is not a CirclePost authorization credential and not a covered component. It is permitted only on the requests CP-CA-001 §5 names, at most once; on other assigned requests it is ignored. POST /v1/admission/tokens carries no CirclePost proof. Require exactly one CirclePost-Member-ID, Signature-Input and Signature on protected requests: absent all three is missing proof, partial/duplicate/malformed proof is invalid proof. Rotation member path equals signed MemberID, confirmation newKeyID equals signed keyid; mismatch is generic invalid proof. Body-bearing Content-Type is exactly application/json or application/octet-stream as appropriate, no parameters; absent/unsupported media type is 415. Bodyless content/framing violations are 400. Content-Digest syntax/signature components unchanged; non-Append CirclePost-Message-ID forbidden. Ingress-wide generic failures are independent of stored state. Unsupported optional Push resolved only after proof and lifecycle gates.

An Append without CirclePost-Message-ID and a request with a Content-Encoding or Trailer field get generic 400. Trailer fields are never read as header fields: a proof field that arrives only as a trailer is missing.

**Message framing.** The Delivery Service answers generic 400 to a repeated Content-Length or Transfer-Encoding, to both fields together, to a Content-Length that is not a canonical decimal number or differs from the received content length, and to Transfer-Encoding on a bodyless operation. Content-Length: 0 is allowed on a bodyless operation. A Content-Length above the applicable limit gets 413 for an operation with content. An HTTP component before this check MAY refuse a malformed message itself, with a 400 without a Problem body or by closing the connection. A client treats that as a failed request without evidence about its effect.

## 14. Cache and challenge contract (AC-02)

Every origin-generated CirclePost /v1 response, including discovery, negative routes, errors and 204, MUST include a single Cache-Control: no-store field. All controlled CDN, gateway and client cache layers MUST bypass lookup, storage, revalidation, request collapsing and stale serving for /v1; invalidate previously cached CirclePost representations before enablement. Do not send ETag, Last-Modified, cache validators or stale directives; no 304/206 on assigned CirclePost operations. Every client request MUST send Cache-Control: no-store, no-cache and use a transport cache-bypass policy; do not follow redirects, forward proof to another origin, reuse cached errors or replay signed requests. This header is not a new covered component or credential; missing it cannot permit cache use. No-store is not physical erasure or defense against compromised intermediaries. Previously authorized in-flight responses may arrive after closure; no fresh snapshot from cache.

Every CirclePost-generated 401 MUST include exactly one WWW-Authenticate field with fixed challenge CirclePost-Signature realm="circlepost-v1". Scheme token is case-insensitive under HTTP; sender uses exact spelling above. It is an application-defined private scheme, not IANA-registered. It signals the applicable RFC 9421 CirclePost proof headers, not a token68 credential or Authorization header. No challenge-generated nonce or extra round trip; client generates fresh nonce. Realm is fixed and is not a Circle identifier or evidence of existence. No Basic, Bearer, algorithm negotiation or credential prompt/fallback. No challenge on other CirclePost statuses. Clients recognize this scheme only for their pinned origin and use the Problem code, never blindly retry. Public standardization/registration requires the RFC 9110 section 16.4 process; no registration claim. RFC 9421 defines message signatures, not this challenge.

## 15. Ordered request decision algorithm (AC-02)

The following order is normative for the candidate. A denial before proof admission never consumes nonce or Member lane. Maintenance expiry of already committed state is independent of request authorization. Infrastructure-wide limits and generic service-wide failure can precede this sequence.

1. Bounded ingress, canonical routing and unassigned-route handling (section 13). Public discovery has no Member proof. Check content framing, media, sizes and proof syntax without stored-state disclosure.
2. Resolve a candidate verification key only in exact addressed Circle/Member/key scope; for first provisioning use submitted creator key only if qualified current state holds no record for the path FormationID. For existing Circle use stored key only, never fall back to body key. Missing all proof fields returns 401 circlepost.authentication_required. All other unverifiable proofs (unknown Circle/Member/key, wrong scope, malformed/partial proof, failed digest/signature, path mismatch) return the same 401 circlepost.authentication_failed Problem body and challenge. No key-unknown/tombstone diagnostic. Avoid lookup-dependent timing distinctions where practical; qualify timing separately, no absolute constant-time network claim.
3. For cryptographically verified proof require trustworthy time, qualified current Circle/namespace state and current execution for scope under CP-BR-001; uncertainty is generic 503 circlepost.delivery_service_unavailable without protected details. Check all section 8 time predicates. Only a correctly verified proof may receive 401 circlepost.signature_expired. Resolve due formation/rotation/retention deadlines using current trustworthy state (independent maintenance). For a first provision or a gated activation at a Delivery Service advertising client admission, evaluate CP-CA-001 §5 after these checks and before any namespace reservation or recorded activation.
4. Inside serialized proof admission resample trusted time, re-resolve exact current key/role, scope, qualified current execution and lifecycle eligibility (section 16). Revalidate all section 8 time predicates BEFORE nonce lookup/prune/insert. Ineligible proof returns applicable denial without nonce/budget charge. For eligible proofs only, reject existing accepted nonce (401 circlepost.nonce_replayed), then check lane (429 circlepost.rate_limited with Retry-After); atomically consume nonce and lane charge. Retain nonce through expires inclusive; prune only after expiry. For first provision reserve/commit nonce, initial lane, the live namespace slot and the generated CircleID with initial state in one qualified transaction or fail-closed protocol; no reservation for invalid proof or prior ID. For new provision, after applicable scoped proof, recheck CP-FP-001 §3.2.1 descriptor F/E and horizon before first allocation/proof admission, and atomically at commit. HTTP created future tolerance never authorizes a future F. Existing exact active retry is governed by §16, not first-admission freshness.
5. At protected mutation or read snapshot resample reliable time and revalidate current scope/execution, key/role, signature time, lifecycle and operation deadlines. Bind admission to exact verified request and re-resolve mutable key state; never reuse cached eligibility. Each admitted proof authorizes at most one protected operation or read snapshot in its qualified execution, including the combined initial provision cut where applicable. A replacement execution after abandonment or restart MUST NOT reuse a prior proof admission; a permitted retry uses fresh proof admission. Expiry between admission and operation denies with 401 signature_expired; admission remains spent. If state changed apply new applicable denial; no earlier eligibility authorizes a fresh mutation or snapshot. If still eligible but the authorization class changed (for example operational Leave to historical receipt), deny 403 circlepost.member_not_authorized and require fresh proof; no silent upgrade/downgrade. Spent nonce/lane never refunded even on denial, conflict, unavailable response or rollback.
6. Apply operation-specific semantics (matching formation commitment, append expiry/idempotency and quotas, key registration conflict, Push capability and subscription ownership). Closure takes precedence over append retry and unsupported Push. Historical receipt/error proofs are not operational authorizations and do not change resource state. All CirclePost errors use Problem shape and section 14 headers.

circlepost.authorization_key_unknown is a reserved code and MUST NOT be emitted. After live metadata is pruned, a former Member may receive generic 401 indistinguishable from unknown scope, not necessarily 404; neither proves closure, departure or deletion. A verified still-known reader past ordinary access deadline gets 404. Treat generic failures as uncertainty.

## 16. Lifecycle and historical proof decision matrix (AC-02)

Apply only after verified exact scoped proof, canonical request, trusted time and qualified current state/execution. Each eligible row is subject to admission and operation rechecks. Current means still-current active key of a non-departed Member; initial means exact stored initial key. When no row matches return 403 circlepost.member_not_authorized for a current key's wrong operation/role, 403 circlepost.authorization_key_inactive for verified known noncurrent key, except terminal/departed privacy cases. Invalid scope never reaches table.

| Circle / credential | Operation and deadline | Decision |
|---|---|---|
| No current formation record / valid submitted creator proof | Provision only; exact valid descriptor E−F=86400 and F<=trusted now<E, representable E+601 under CP-FP-001 §3.2.1 | Eligible new provision; atomically reserve/persist; 422 semantic_error for unequal window/future F, 410 formation_expired for a verified elapsed valid interval, generic 503 if required horizon/authority uncertain; no denied initial reservation or proof admission |
| Pending / exact initial pending key | Creator provision retry, own activation or abort before deadline | Eligible; evaluate commitment/conflict after admission |
| Pending / initial pending key | Other operation or noncreator provision | 403 authorization_key_inactive; wrong creator role for provision 403 member_not_authorized |
| Active / current key | Head, Fetch, Append, own Leave, rotation register, Push register/unregister | Eligible ordinary operation |
| Active / initial key still current | Creator provision retry or own activation retry | Eligible original formation retry; no deadline reset |
| Active / current key | Formation abort | Eligible error only: after exact stored formationID/rosterCommitment comparison, 409 formation_already_active for matching scope, otherwise 409 roster_commitment_conflict; no state mutation |
| Active / pending replacement key | Exact matching confirmation before rotation expiry | Eligible rotation confirmation |
| Active / current confirmed replacement key | Exact own matching previously confirmed rotation | Eligible idempotent confirmation |
| Active / expired replacement key | Exact matching confirmation of retained expired rotation | Eligible error only: 410 authorization_key_rotation_expired; never activate |
| Active / other known inactive key | Any nonmatching operation | 403 authorization_key_inactive |
| Closed/activated / current remaining reader before closedAt+R (configured retention, CP-RT-001) | Head, Fetch, own Leave | Eligible retained read/self-departure |
| Closed/activated / current remaining reader before cutoff | Every other assigned operation | 410 circle_closed; no admission or Push/rotation/Append retry |
| Closed/activated / known inactive nondeparted key before cutoff | Any operation | 403 authorization_key_inactive |
| Closed/activated / departed key | Exact revoked key, own bodyless Leave, matching immutable receipt, now < receiptExpiresAt and departure before closed cutoff | Eligible receipt only, 200 original; may survive cutoff |
| Closed/activated / departed nonmatching or expired receipt; known remaining key at/after cutoff | Other operations | Generic 404 resource_not_found |
| Closed/aborted or expired / exact retained initial historical key | Matching original formation request (creator only for provision), now <= expiresAt+300 | Eligible terminal proof only: original aborter's matching abort 200; otherwise 410 formation_aborted or formation_expired |
| Closed/aborted or expired / other verified known proof or after terminal window | Any | Generic 404 resource_not_found |

All codes in the table carry the circlepost. prefix. At now >= expiresAt resolve pending formation expiry before evaluating historical row. For expired rotation, retained exact expired key record and matching confirmation allow only narrow error proof within active Circle lifetime/key budget; never activate. Closed denial overrides expired-rotation diagnostics. Current-key confirmation for another rotation is not eligible. No automatic replay of HTTP proof. Client-side exact-body activation rendezvous and late reconciliation are specified by CP-FP-001 §6.2.1, always with a fresh current proof and the same authorization matrix. Early unknown state remains generic authentication_failed; no new pending lookup or proof class. A late retry cannot create pending state or activation after E. Actual parser, proxy, cache, real transaction races and privacy qualification remain mandatory.

References: RFC 9110 sections 7, 9.1, 11.3, 11.6.1, 15.5.2, 16.4; RFC 9111 sections 3, 3.5, 5.2; RFC 9421 sections 2.2.1–2.2.2, 3.2; IANA HTTP Authentication Scheme Registry (https://www.iana.org/assignments/http-authschemes/).

Apply the exact wire domains, strict UTF-8 JSON, decoded duplicate-name rejection, canonical numeric token and bounded representations from CP-0001 Appendix G. All signature timestamps must be representable; invalid syntax/domain is generic invalid proof. Do not construct an unbounded BigInt from Fetch limit, use digit-length clamping. Actual raw parser and stream qualification remain open.
