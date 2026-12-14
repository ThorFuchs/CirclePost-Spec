# CP-E03: CP-PC-001 uses CPace-Ristretto255-SHA512

**Status:** PROPOSED, 2026-12-14. Owner approval of the direction: SDK-D18 question 2, option (a), "Approve all recommendations" (2026-12-14). The erratum itself is not yet in force; it needs the owner's acceptance of this record.

**Classification:** revision of a candidate companion profile (CP-PC-001 PC-6, as PC-6 itself requires for a different PAKE choice). No Delivery Service impact: no route, schema, status code, problem code, fixture or catalogue case changes. Client-to-client only. Proposed edition: unchanged, **0.1.0-draft.23** (owner decision, see §4).

**Origin:** implementation finding in CirclePost-SDK, [SDK-D18](https://github.com/ThorFuchs/circlepost-sdk/blob/main/docs/decisions/SDK-D18-s15b-session-formation-pairing.md) (S15b, code pairing in the Rust core).

## 1. Finding

PC-6 fixes the PAKE to `CPace-X25519-SHA512` and requires "an admitted library that passes the published test vectors". On 2026-12-14 no Rust library offers that suite:

| Library | Suites | Test vectors |
|---|---|---|
| `pake-cpace` 0.1.8 (crates.io) | Ristretto255-SHA512 | compatible with its C reference implementation |
| `pakery-cpace` 0.6.2 (crates.io) | Ristretto255-SHA512 (and a P-256 variant that is not the draft's suite) | draft-irtf-cfrg-cpace-21, Appendix B.3 (Ristretto255) |
| X25519-SHA512 | none found | — |

An in-house X25519 suite would need the Elligator2 map to Montgomery points. `curve25519-dalek` (4.1.3, used by OpenMLS and the SDK, and 5.1.0) does not expose it, so the SDK would have to write its own field arithmetic: new constant-time cryptographic code without review. That contradicts the purpose of PC-6 ("an admitted library").

No implementation of CP-PC-001 exists yet, so no deployed client depends on the X25519 suite.

## 2. Change

**CP-PC-001 PC-6, old text:**

> - **PC-6:** The PAKE is CPace (CFRG, draft-irtf-cfrg-cpace) with the X25519 group and SHA-512 (`CPace-X25519-SHA512`), as a candidate. An implementation MUST use an admitted library that passes the published test vectors. A different balanced PAKE (for example SPAKE2, RFC 9382) MAY replace it only through a revision of this profile, never by negotiation.

**New text:**

> - **PC-6:** The PAKE is CPace (CFRG, draft-irtf-cfrg-cpace) with the ristretto255 group and SHA-512 (`CPace-Ristretto255-SHA512`), as a candidate. An implementation MUST use an admitted library that passes the published ristretto255 test vectors of the draft. A different group or a different balanced PAKE (for example SPAKE2, RFC 9382) MAY replace it only through a revision of this profile, never by negotiation.

**CP-PC-001 §4, table rows C1 and C2:** unchanged. `ya` and `yb` stay canonical base64url of the 32-octet CPace share; for ristretto255 that is the canonical 32-octet ristretto255 encoding. Add after the table:

> - `ya` and `yb` are canonical unpadded base64url of exactly 32 octets. A receiver MUST reject a share that is not a canonical ristretto255 encoding or that decodes to the identity element.

**CP-PC-001 §7, last bullet, old text:**

> - Open qualification items: CPace library admission and test vectors, constant-time comparison, carrier robustness, usability of 13-character entry, measured failure rates. Until then this profile is a design candidate only.

**New text:**

> - Open qualification items: CPace library admission against the draft's ristretto255 test vectors, constant-time comparison, carrier robustness, usability of 13-character entry, measured failure rates. Until then this profile is a design candidate only.

**Unchanged:** PC-7 (PRS, CI, sid, ADa/ADb), PC-8 (HKDF from ISK), the messages, transcript T, tags, the binding into CP-FP-001 and the UI rules. PC-8 derives everything from ISK, so the group choice does not reach any CirclePost-defined value.

## 3. Vectors

`test-vectors/formation/pair-code/CP-PC-001-vectors.json` is design-only with synthetic CPace inputs (`DESIGN_ONLY_SYNTHETIC_CPACE_INPUTS`: `ya`, `yb` and `isk` are public test seeds, not CPace output). Its derivations start at ISK, so its bytes and its `SHA256SUMS` entry do not change. The CPace computation itself is checked against the draft's ristretto255 vectors inside the implementation that admits a library (CirclePost-SDK, S15b-2), as the check script already says for the CPace step.

## 4. Decision for the owner

- **Edition.** Recommended: unchanged (draft.23, F2 stays). The change touches only a client-only candidate profile without implementations or Delivery Service effect. Alternative: treat it as breaking and open draft.24.
- **Library.** Not decided here. CirclePost-SDK evaluates `pakery-cpace` and `pake-cpace` against the draft-21 ristretto255 vectors in S15b-2 and records the admission in an SDK decision, as SDK-D15 did for the RSA blind signature library.

## 5. Commit plan once accepted

One commit changes together: `spec/profiles/CP-PC-001-direct-code-pairing.md` (§2 texts), this record's status, the row in `spec/errata/README.md`, and the regenerated registers (`python3 tools/build-registers.py`), if the requirement register picks up the new share rule.
