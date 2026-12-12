# CP-E02: Client admission – issuance error codes, activation atomicity, qualification text

**Status:** IN FORCE, 2026-12-12. Owner approval: "Perfekt, F2 freigegeben, CA-001 einfrieren, CP-E02 annehmen" (2026-12-12), all three points; §1 with 403.

**Classification:** clarification (§§1–2) and editorial (§3). No wire change: no new field, header, route, status code or problem code. Edition stays **0.1.0-draft.23**.

**Origin:** implementation findings from the client admission work in CirclePost-SDK (commit 4bfa7c3), CirclePost-Server (commit 5daaec4) and the CirclePost-Cloudflare local harness (commit 6381a5d). Both Delivery Service implementations had to choose behaviour that CP-CA-001 leaves open.

## 1. Error code for a stale `issuedAt` and a repeated `requestDigest` (clarification)

**Finding.** CP-CA-001 §4.1 requires that `issuedAt` lie within the signature time window and that a repeated `requestDigest` be rejected. §4.5 lists the error codes, but neither case appears there. A Delivery Service could answer 400, 401, 403 or 409. Both implementations answer `403 circlepost.admission_rejected`.

**Proposal.** Map both cases to `403 circlepost.admission_rejected`. Like an evidence failure, they then carry no detail, and the response is no oracle for whether a digest was seen before. Considered alternative: `400 circlepost.invalid_request` for a stale `issuedAt`. It is rejected because it would tell an attacker which check failed.

**CP-CA-001 §4.5, old text:**

> - Any evidence failure, an unknown `tokenKeyID`, an expired key or an unadvertised attester: `403 circlepost.admission_rejected`, without detail.

**New text:**

> - Any evidence failure, an unknown `tokenKeyID`, an expired key, an unadvertised attester, an `issuedAt` outside the window of §4.1 or a repeated `requestDigest`: `403 circlepost.admission_rejected`, without detail.

**spec/ERROR-CODES.md, row `circlepost.admission_rejected`, old meaning:**

> Optional CP-CA-001: issuance evidence (attestation, assertion or enrollment token) was rejected; no detail

**New meaning:**

> Optional CP-CA-001: issuance evidence (attestation, assertion or enrollment token), key, attester, issuedAt window or request freshness was rejected; no detail

The client action ("Do not retry unchanged; report to the user or operator") stays. A client that fixes its clock retries with a new `issuedAt`, which is a changed request.

## 2. Activation redemption needs one spent set (clarification)

**Finding.** §5.1 inserts the token into the spent set in the same transaction as the reservation, and §5.3 defines one spent set per key. §5.2 says only "the same check applies" to activation. It does not say that the spent set used for activation must be the same set, updated atomically with recording the activation. A deployment that keeps per-Circle state apart from namespace state, for example one Durable Object per Circle on Cloudflare, cannot meet that requirement without a cross-object transaction. If it redeemed activation tokens in a per-Circle set, one token could be spent once in each Circle. The CirclePost-Cloudflare harness therefore refuses to start with `required: ["provision","activation"]`. CirclePost-Server supports activation because it keeps all state in one store.

**Proposal.** State the atomicity requirement, and forbid advertising `activation` without it.

**CP-CA-001 §5.2, old text (first sentence):**

> If `required` contains `activation`, the same check applies to a Member's first accepted `POST /v1/formations/{formationID}/activation`, after its proof admission and before the activation is recorded.

**New text:**

> If `required` contains `activation`, the same check applies to a Member's first accepted `POST /v1/formations/{formationID}/activation`, after its proof admission and before the activation is recorded. The nonce is inserted into the same spent set as in §5.1, in the same transaction that records the activation. A Delivery Service that cannot perform this insertion atomically with recording the activation MUST NOT advertise `activation` in `required`.

**CP-CA-001 §5.3, old text (first sentence):**

> The spent set holds `(token_key_id, nonce)` until the key's `notAfter` plus 300 seconds.

**New text:**

> The spent set is one set per Delivery Service namespace, shared by provisioning and activation. It holds `(token_key_id, nonce)` until the key's `notAfter` plus 300 seconds.

## 3. Qualification text (editorial)

**Finding.** §9 still describes the plan from before the implementation ("No vectors, implementation … yet"; "Circle-SDK S14b"; "Swift development Delivery Service and the Node harness"). Implementations now exist. No catalogue case has been run, so the status stays NOT_RUN.

**CP-CA-001 §9, old text:**

> No vectors, implementation or device evidence yet: all NOT_RUN. Planned in Circle-SDK S14b:
> - token vectors against RFC 9578 test vectors;
> - issuance and redemption in the Swift development Delivery Service and the Node harness;
> - App Attest on a physical iPhone;
> - Key Attestation on an Android device;
> - the enrollment-token path on Linux.

**New text:**

> All catalogue evidence is NOT_RUN. Implementations exist in CirclePost-SDK (Swift and Kotlin clients), CirclePost-Server (provision and activation) and the CirclePost-Cloudflare local harness (provision only). Their development interop runs are implementation evidence, not conformance. Open:
> - token vectors against RFC 9578 test vectors as catalogue evidence;
> - App Attest on a physical iPhone;
> - Key Attestation on an Android device;
> - a qualified run of the enrollment-token path;
> - activation redemption on the Cloudflare deployment, which needs §5.2 atomicity.

## 4. Affected artifacts

`spec/profiles/CP-CA-001-client-admission.md` (§§4.5, 5.2, 5.3, 9) and `spec/ERROR-CODES.md`, then the derived `schemas/error-codes.json` with `python3 tools/build-registers.py`. OpenAPI: the description of the 403 issuance response already names `circlepost.admission_rejected`; no change. Fixtures, wire contract and schemas: no change.

## 5. Compatibility

Both existing Delivery Service implementations already behave as §§1–2 require. A client sees no new code. No edition change.

## 6. Owner decision

Accepted on 2026-12-12: §1 with `403 circlepost.admission_rejected`, §2 and §3 as proposed.
