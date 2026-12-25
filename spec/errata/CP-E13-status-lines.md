# CP-E13: Status lines and document header

**Status:** IN FORCE, 2026-12-25. Owner approval: "Ja, beide." (2026-12-25), in answer to the question whether CP-F3 and CP-E13 are approved. The header names no editor (§4).

**Classification:** editorial. No requirement, route, schema, OpenAPI, status code, test vector or conformance case changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** the project audit of 2026-12-25.

## 1. Finding

- [CP-F2](CP-F2-frozen-baseline.md) froze CP-0001 and all 14 profiles. The status lines of 12 profiles still call their text a "candidate". A reader cannot tell what binds an implementation.
- The header of CP-0001 names the errata up to CP-E01. Those up to CP-E12 are applied.
- The header names no place for the latest text, for earlier editions or for feedback.

What stays open is the independent review of the open issues (OI). The new lines say that separately from the freeze.

## 2. Text

**`spec/profiles/CP-AP-001-http-authentication.md`**

Old:

```text
**Status:** OI-01 accepted signature primitives; AC-02 HTTP consolidation candidate, review pending
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-01, AC-02) open. Not a qualification.
```

**`spec/profiles/CP-BR-001-backup-and-recovery.md`**

Old:

```text
**Status:** Normative candidate for CirclePost V1; OI-12 review pending. Not a qualification.
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-12) open. Not a qualification.
```

**`spec/profiles/CP-CF-001-provider-conformance.md`**

Old:

```text
**Status:** Normative candidate, OI-09 review pending
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-09) open. Not a qualification.
```

**`spec/profiles/CP-CL-001-circle-closure.md`**

Old:

```text
**Status:** Normative candidate for CirclePost V1; OI-04 review pending.
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-04) open. Not a qualification.
```

**`spec/profiles/CP-DR-001-delivery-receipts-boundary.md`**

Old:

```text
**Status:** Normative candidate, OI-13 review pending
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-13) open. Not a qualification.
```

**`spec/profiles/CP-MLS-001-circle-mls-profile.md`**

Old:

```text
**Status:** Normative client-profile candidate, OI-10 review pending
```

New:

```text
**Status:** Normative client profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-10) open. Not a qualification.
```

**`spec/profiles/CP-PM-001-push-modes.md`**

Old:

```text
**Status:** Normative candidate for optional CP-PUSH V1; OI-08 review pending.
```

New:

```text
**Status:** Normative profile of the optional module CP-PUSH, frozen with this edition; it changes only through numbered errata. Independent review (OI-08) open. Not a qualification.
```

**`spec/profiles/CP-PT-001-push-token-protection.md`**

Old:

```text
**Status:** Normative candidate for optional CP-PUSH V1; OI-07 review pending.
```

New:

```text
**Status:** Normative profile of the optional module CP-PUSH, frozen with this edition; it changes only through numbered errata. Independent review (OI-07) open. Not a qualification.
```

**`spec/profiles/CP-RL-001-resource-limits.md`**

Old:

```text
**Status:** Normative candidate for CirclePost V1; OI-06 review pending.
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-06) open. Not a qualification.
```

**`spec/profiles/CP-RT-001-retention-and-local-ownership.md`**

Old:

```text
**Status:** Normative candidate for CirclePost V1; OI-05 review pending.
```

New:

```text
**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-05) open. Not a qualification.
```

**`spec/profiles/CP-CA-001-client-admission.md`**

Old:

```text
**Status:** candidate optional profile of edition 0.1.0-draft.23. Nothing here is evidence of qualification.
```

New:

```text
**Status:** Normative optional profile, frozen with this edition; it changes only through numbered errata. Not a qualification.
```

**`spec/profiles/CP-PC-001-direct-code-pairing.md`**

Old:

```text
**Status:** candidate companion profile of edition 0.1.0-draft.23 (
```

New:

```text
**Status:** Normative optional client profile, frozen with this edition; it changes only through numbered errata (
```

**`spec/CP-0001-circlepost-protocol.md`**

Old:

```text
with errata CDA-E01–CDA-E06 and CP-E01 incorporated; frozen; changes only via numbered errata |
```

New:

```text
with errata CDA-E01–CDA-E06 and CP-E01–CP-E13 incorporated; frozen; changes only via numbered errata |
```

**`spec/CP-0001-circlepost-protocol.md`**

Old:

```text
| Intended audience | SDK authors, Delivery Service implementers, security reviewers |
```

New:

```text
| Intended audience | SDK authors, Delivery Service implementers, security reviewers |
| Latest text | <https://thorfuchs.github.io/CirclePost-Spec/latest/> |
| Earlier editions | [HISTORY.md](../HISTORY.md) |
| Feedback | [GitHub issues](https://github.com/ThorFuchs/CirclePost-Spec/issues); a vulnerability privately, see [SECURITY.md](https://github.com/ThorFuchs/CirclePost-Spec/blob/main/SECURITY.md) |
```

## 3. What does not change

- Section headings and tables that name a review round, such as "(AC-02 candidate)", stay. Links point to these headings.
- `spec/profiles/CP-FP-001-circle-formation.md` and `spec/profiles/CP-KL-001-authorization-key-lifecycle.md` already say "Normative".
- The cryptographic choices of CP-PC-001 stay candidates until a library is qualified and reviewed. The rest of its status line says so.

## 4. Decision of the owner

1. Accept the text of §2.
2. Name an editor in the header of CP-0001, or leave it out. This proposal leaves it out.

## 5. Commit plan

1. This proposal, without any other change.
2. After acceptance, one commit with the text, the entry in [README.md](README.md) and this record set to IN FORCE. It can be the freeze commit of [CP-F3](CP-F3-frozen-baseline.md).
