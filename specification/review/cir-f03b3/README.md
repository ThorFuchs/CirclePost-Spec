# CIR-F03B-3 — Crypto & Product Design Review

**Date:** 2026-12-03  
**Status:** F03A-08, 10 and 12 corrected **as review candidates**; not independently closed, owner-ratified in this wave, or qualified as product.  
**Input:** ratified F03B-2 exact [OWNER-RATIFICATION](../cir-f03b2/OWNER-RATIFICATION.json), ratified candidate `1cd366489bbffaab5be5b3033941b514b9f27d6d`; ratification record `fea56dc421d6e320ea0eea3bbbc924aaa6a73342`. The current normative review edition is draft.19 / cda-formation-async-v1; the root CDA draft.18 and both unmerged PRs remain separately preserved.  
**Scope:** conditional MLS readiness assurance, native human journey/transport minimality and explicit Recovery/first-product-release boundary. No new CDA or local formation wire shape, no security approval, SDK bootstrapping or freeze.

## 1. Owner ratification received for F03B-2

Five findings were **owner-ratified as design**: F03A-04,05,06,07,09. Their exact ratified commit and previous eight-case continuity stay immutable. It is not independent closure of actual cryptographic/client/provider conformity. This F03B-3 wave does **not** pre-ratify its own three proposed decisions.

## 2. Concrete review documents

- [ASSURANCE.md](ASSURANCE.md): conditional honest-client epoch/context agreement and separate signer signature; exact MLS-Exporter context, local complete set and no signer-exclusive or global-consensus claim.
- [NATIVE-JOURNEYS.md](NATIVE-JOURNEYS.md): 2/3/5/8 human walkthrough, honest status UI, n−1 pairings and OOB transport cardinality, acceptance gates, actual platform and optional separately approved batching question.
- [RECOVERY-SCOPE.md](RECOVERY-SCOPE.md): device loss vs live same-device continuation vs independently retained user content; CR-02, blocked CFW13 and product-release truth.
- [dispositions.json](dispositions.json): case-by-case findings overlay, eight owner-ratified designs, three corrected review candidates, one untouched open F03A-11, zero independently closed.
- [check.mjs](check.mjs) and [result.json](result.json): 99 local reproducible model/signature checks.

The authoritative candidate profile is [integrated CDA-FP-001](../cir-f02c/edition/specification/profiles/CDA-FP-001-circle-formation.md), now with §§5.4.1, 5.6 and 7.1. The [MLS companion profile](../cir-f02c/edition/specification/profiles/CDA-MLS-001-circle-mls-profile.md), [key lifecycle](../cir-f02c/edition/specification/profiles/CDA-KL-001-authorization-key-lifecycle.md), [threat model](../cir-f02c/edition/security/THREAT-MODEL.md), [wire admission semantic index](../cir-f02c/edition/protocol/formation/wire-admission-contract.json), [review gates](../cir-f02c/edition/specification/REVIEW-GATES.md) and [CDA catalogue](../cir-f02c/edition/protocol/conformance/manifest.json) are reconciled. The earlier F03A immutable ledger and F03B-1/F03B-2 ratification documents remain available without overwrites.

## 3. Security findings — decision criteria

F03A-08: preferred RFC 9420 §8.5 MLS-Exporter on actual epoch 1 plus separately signed ready body verifies *conditional local group context* under honest client and pinned key assumptions. Any member of the shared epoch can derive the expected exporter for any claimed MemberID context: it is not individual secret possession. A stolen formation signing key with an authorized colluding member may fabricate a combined-looking witness. No account, global directory, automatic human authentication, unconditional fork safety or nontransferable credential is introduced. RFC 9420 §17.8 label uniqueness/registry and independent cryptographic review are open. Real MLS-Exporter/native witnesses are NOT_RUN.

F03A-10: the current OOB contract requires exactly `(n+8)(n−1)` one-recipient encrypted transfers, including 112 at n=8; the direct physical requirement is still only n−1 pairings and 2(n−1) QR scans. Cryptographic messages are not human manual actions. Do not silently add an unreviewed carrier, batch grammar, provider mailbox, background delivery guarantee or application-level key directory. Native iOS/Android UX testing is required; if individual import/share actions are intolerable, explicitly review a minimal exact carrier-batching contract before shipping.

F03A-12: one initial device per stable MemberID, no lost-private-key restore or same-MemberID device replacement in the current profile. Qualified same-device current-state restart does not imply phone-loss recovery. Cloud/document history never grants MLS or CDA membership. A fresh Circle is not automatic closure or data migration. CR-02 is separate, CFW13 remains NOT_RUN/BLOCKED_BY_CR02. The owner must explicitly decide whether the first *product* release excludes lost-phone replacement; spec freeze alone is not a full app recovery guarantee.

## 4. Executed local review witness

The exact [Node.js ESM source](check.mjs) was executed in an isolated local runtime and its saved output matches [result.json](result.json). It tests real deterministic **Ed25519** sign/verify primitives on public-test-only keys and a deliberately synthetic shared epoch **HMAC** as a stand-in for group-wide derivability. It does NOT run RFC 9420 MLS-Exporter or actual MLS state.

| Group | Reproduced cases | Meaning |
|---|---:|---|
| Readiness (2,3,5,8 Members) | 84/84 | Actual Ed25519 signatures; simulated epoch value; missing/duplicate/unbound signer, wrong R/I/context, stop, expired proof, signature tamper, context agreement, attempted forged signer; no real MLS |
| Human journey arithmetic | 8/8 | Number of human pairings and logical transfers; not native UI metrics |
| Recovery boundary | 7/7 | Current supported/gated scope decisions; not a device-restoration test |
| **Total** | **99/99** | Review/model observations, not normative CDA cases |

Git source blob `034bbdabc6dc926b0959cfe3dd268cbc8f936474` (SHA-256 `b0703393b1286c6f77c16d968ef532df08926ed1e5a9c0e1b3fd7c1593e0fc77`); result blob `87d36686ce502091d5783c92cba4f55a8e0ff29d` (SHA-256 `f6d36d1d6f0992c90affc65c0827c8e87c04c97aaf3a5a5be26fc39a062b8af2`). All public test keys/synthetic model values are nonproduction. The code's JCS helper is restricted to this witness; it does not qualify Swift-JSON or general-purpose JCS. No product PASS or independent security certification follows.

## 5. Contract conservation and F03B-4 gate

Conserve exact 12 CDA operations, 15 REST schemas, all 12 companion profiles, exact ten F02B transfer kinds, no new local F02A/B wire fields, 236 existing CDA case IDs and five retired IDs, 30 historical suite identities, 28 FORM and 32 CFW. Seven existing case expectations are refined in F03B-3; the union of revised IDs against draft.18 grows from 28 to 31. Every actual case status remains NOT_RUN. The current review edition is not the effective root edition and its historical harness has not been qualified against the successor.

### Remaining decisions before spec freeze or product release

1. **F03B3-SEC-01** — owner and independent cryptography reviewer accept/amend the conditional assurance and RFC 9420 exporter/Ed25519 construction; no false signer-exclusive assertion.
2. **F03B3-UX-01** — measured native 2/3/5/8-member user journey; if current carrier fails, review a *separate* minimal batching contract with new byte vectors, not hidden server infrastructure.
3. **F03B3-REC-01** — explicit first-product-release recovery scope. Narrow first-spec freeze with CR-02 exclusion can be evaluated; product claims of lost-device replacement cannot be made before CR-02.

**Next work:** CIR-F03B-4, F03A-11 — integrate the effective successor source tree, full real executable spec/schema/test harness, publication/CI and independent readback; actual crypto/native/provider and explicit owner freeze remain separate gates. The remaining F03A ledger source was preserved; there is no merge, effective edition promotion or release.

RFCs inspected: [RFC 9420 §§8.5, 8.7 and 17.8](https://www.rfc-editor.org/rfc/rfc9420.html), [RFC 9180 §§5–6 and 9](https://www.rfc-editor.org/rfc/rfc9180.html). The interpretations are candidate design recommendations subject to independent review.
