# History index

The tree describes only the current edition, 0.1.0-draft.23, frozen baseline F3 ([CP-F3](spec/errata/CP-F3-frozen-baseline.md)); the consolidation into a baseline that describes only the rules in force was [CDA-E05](spec/errata/CDA-E05-consolidated-baseline.md) (draft.22). Everything before it is preserved, unchanged, in Git:

| Reference | Value |
|---|---|
| Tag | `cda-history-draft21` (annotated, immutable) |
| Commit | `e9d329be599549809f141362e0b80c0e05ea4e10` (edition 0.1.0-draft.21, errata E01–E04 in force) |
| Read a file | `git show cda-history-draft21:<path>` |
| Full checkout | `git worktree add ../cda-draft21 cda-history-draft21` |

## Where the historical material lived

| Path at the tag | Content |
|---|---|
| `specification/decisions/` | Decision records CDA-D01–D15, CDA-AC02–AC05, CIR-D22–D26, freeze record CDA-F1 (now summarized in `specification/RATIONALE.md`) |
| `specification/errata/CDA-E01…E04-*.md` | Erratum texts with exact old/new wording and owner approvals (incorporated in draft.22) |
| `specification/review/` | Architecture review AC-01, CIR-F02/F03 formation reviews, CR-W02 challenge and owner decisions, the draft.19/draft.20 editions and review packages |
| `protocol/conformance/traceability/`, `protocol/conformance/formation-crosswalk.md` | Requirement candidate ledger (949 candidates) and the formation crosswalk |
| `providers/ingress-gateway/` | The Go ingress gateway, removed by owner decision |
| `providers/cloudflare/research/`, `providers/cloudflare/qualification/` | Research harnesses (I01, CR-W02 smoke, S04 local provider) and qualification records |
| `providers/cloudflare/schema.draft20.sql` | The draft.20 store schema |
| `scripts/build-obligation-ledger.py`, `scripts/validate-specification-publication.py`, `scripts/validate-successor.py` | Predecessor comparison and ledger tooling |
| `.github/workflows/cr-w02-*.yml` | Gateway and CR-W02 review workflows |

## Editions

| Edition | Note |
|---|---|
| 0.1.0-draft.19 | Predecessor baseline of the async formation successor (commit `e25df68cc79bd21aba9b4ee95c71f3366aa18276`) |
| 0.1.0-draft.20 | Frozen Baseline F1, owner freeze 2026-12-09 |
| 0.1.0-draft.21 | Breaking erratum E04 (provider-assigned CircleIDs) plus E03 (client admission), 2026-12-11 |
| 0.1.0-draft.22 | Consolidated baseline, editorial erratum E05, 2026-12-11 |
| 0.1.0-draft.23 | Frozen Baseline F3, owner freeze 2026-12-25, with the errata CP-E03 to CP-E13. Before it Frozen Baseline F2, owner freeze 2026-12-12, with clarification erratum CP-E02. CirclePost: breaking erratum CP-E01 (name, Delivery Service role, wire identifiers and labels, provider-neutral specification, B011 retired), 2026-12-11. Up to draft.22 the project was named Circle Delivery API (CDA). Repository restructured into spec/, schemas/, test-vectors/, conformance/, tools/ on 2026-12-12; implementations moved to CirclePost-Server and CirclePost-Cloudflare. |
