# CDA-E05: Consolidated baseline (edition 0.1.0-draft.22)

**Status:** IN FORCE, 2026-12-11.

**Classification:** editorial. No requirement, field, route, status code, error code, limit, case expectation or behaviour changes. A draft.21 implementation and a draft.22 implementation differ only in the edition string they advertise and require. Clients and providers still require exact edition equality (CDA-0001 §3.3).

**Owner direction (2026-12-11):**

> "Und ich würde jetzt echt gucken, dass wir da diesen Draft 21, dass wir irgendwie so einen Schnitt machen und sagen, jetzt gehen wir mal auf einen konsolidierten, nicht Release-Kandidaten, aber irgendwie einen Stand, wo wir die historischen Sachen alle rausnehmen und quasi nur das beschreiben, was jetzt aktuell gilt."

The owner chose:

- history preserved as a Git tag plus an index;
- the new edition number 0.1.0-draft.22.

The owner also confirmed that the Go ingress gateway is removed ("Das Go Ingress Gateway, das haben wir ja beschlossen, dass es rauskommt. Das sollte auch hier aus den Spezifikationen alles raus.").

## Changes

1. **History moves out of the tree.** The complete draft.21 state is preserved under the annotated Git tag `cda-history-draft21` (commit e9d329be599549809f141362e0b80c0e05ea4e10). The following are removed from the tree:
   - decision records;
   - review records and the architecture review document AC-01;
   - erratum texts E01–E04;
   - the formation crosswalk and traceability material;
   - research harnesses and the Cloudflare qualification records;
   - the draft.20 schema;
   - the Go ingress gateway and its CI workflows.

   [HISTORY.md](../../HISTORY.md) indexes all of it.
2. **Normative texts in present tense.** CDA-0001, the 14 profiles, the conformance catalogue, the error registry, the threat model and the supporting documents are rewritten editorially. They now describe only the current state: no change log, no review narrative, and no links to removed files. Headings, anchors, requirement and case IDs and table rows keyed by an ID stay unchanged.
3. **Rationale.** The rationale of the decision records and errata is consolidated in the informative [RATIONALE.md](../RATIONALE.md).
4. **Open findings.** The open architecture review findings AC-F001–AC-F014 move unchanged into [OPEN-ISSUES.md](../OPEN-ISSUES.md).
5. **Edition.** The edition becomes 0.1.0-draft.22 in:
   - the edition inventory;
   - OpenAPI;
   - the manifest;
   - the wire contract;
   - the fixtures;
   - the qualification status (now `CONSOLIDATED_BASELINE`, all 236 cases NOT_RUN).
6. **Publication and CI.**
   - The publication contains 21 documents.
   - `scripts/validate-baseline.py` replaces the predecessor and ledger comparison against draft.19.
   - The local provider harness moves to `providers/cloudflare/local-provider`.
   - The backup lab moves to `providers/cloudflare/backup-lab`.
   - The formation review models move to `protocol/formation/models`.

## Not changed

- 13 operations and 17 schemas.
- 236 catalogue cases and 5 retired IDs.
- 30 design suites.
- 14 profiles.
- The open independent gates. Certification remains NONE.
