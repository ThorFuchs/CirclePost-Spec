# Formation requirements and qualification crosswalk

**Status:** Integrated planning mapping; all product witnesses NOT_RUN. Original requirements and detailed evidence intent are preserved from CIR-FORM-R1 and F01B-A. Section numbers below refer to [CDA-FP-001](../../specification/profiles/CDA-FP-001-circle-formation.md) in this edition, not the historical review documents.

| Requirement | Prior obligation mapping | Integrated sections |
|---|---|---|
| FORM-01 | §1 initiator scope | 1 |
| FORM-02 | §2 full intended roster before invitation | 3.1 |
| FORM-03 | §§2,4 distinct slots | 3.1, 3.5 |
| FORM-04 | §4 invitation scope | 3.4–3.5 |
| FORM-05 | §§3,4,6 asynchronous pairing | 3.2–3.5, 5.2 |
| FORM-06 | §4 bound acceptance | 2.2, 3.5 |
| FORM-07 | §§2,4 roster freeze | 3.1 |
| FORM-08 | §4 authenticated initiator coordination | 3.3–3.5 |
| FORM-09 | §5 final bindings and MLS context | 4 |
| FORM-10 | §§5–7 local activation gate | 4, 5.4–5.5, 6 |
| FORM-11 | §§1,7,8 temporary initiator | 1, 5.5 |
| FORM-12 | §§1,8 fixed human membership | 1, 5.5 |
| FORM-13 | §§2,8 separate device recovery; CR-02 | 1, 5.5 (CR-02 gated) |
| FORM-14 | §§1,8 immutable original policy | 1, 3.1, 5.5 |
| FORM-15 | §§1,8 history disclosure separate | 1, 5.5 |
| FORM-16 | §1 no global account | 1 |
| FORM-17 | §§2,4 labels not identity evidence | 1, 3.1 |
| FORM-18 | §4 invitation possession insufficient | 3.3–3.5 |
| FORM-19 | §4 replay/idempotence | 3.5, 5.3 |
| FORM-20 | §5 common final context | 4.2, 5.4 |
| FORM-21 | §§5,8 durable one-context lock and threat model | 5.4–5.5 |
| FORM-22 | §7 locally validated evidence plus CDA active | 4, 5.4–5.5, 6 |
| FORM-23 | §7 sticky abandonment/terminal semantics | 5.3, 5.5, 6.3 |
| FORM-24 | §8 qualified restart/persistence | 5.3, 5.5 |
| FORM-25 | §§3,4,6 no simultaneous presence/online requirement | 3.1–3.5, 5.2 |
| FORM-26 | §4 direct vs attested trust | 1, 3.3–3.5 |
| FORM-27 | §§1,2,8 reject unsupported policy | 1, 2.2, 3.1 |
| FORM-28 | §§5,8 app-level authorization independent of MLS validity | 4, 5.5 |

| Witness | Integrated sections | Required evidence | Status |
|---|---|---|---|
| CFW01 | 3–6 | S/M/N/D two participants | NOT_RUN |
| CFW02 | 3–6 | P/M/N/D multi-day, no all-peer simultaneous presence | NOT_RUN |
| CFW03 | 1, 3–6 | S/M/N/D five participants within the admitted 2–8-member candidate range; actual multi-peer evidence required | NOT_RUN |
| CFW04 | 4, 5.5 | S/D missing slot blocks | NOT_RUN |
| CFW05 | 3.1, 3.5 | S/P frozen roster | NOT_RUN |
| CFW06 | 3.3–3.5 | S/M/N unintended invitation presentation, not proof of natural-person identity | NOT_RUN |
| CFW07 | 3.5, 5.3 | S/P replay and exact retry | NOT_RUN |
| CFW08 | 3.1, 3.5 | S/P declined slot | NOT_RUN |
| CFW09 | 4 | S/M wrong actual MLS roster | NOT_RUN |
| CFW10 | 5.4–5.5 | P/M conflicting finalization and restart | NOT_RUN |
| CFW11 | 1, 5.5 | S/M/D postactivation Add denial | NOT_RUN |
| CFW12 | 4, 5.4–5.5, 6 | S/M/D preactivation payload denial | NOT_RUN |
| CFW13 | 1, 5.5 (CR-02) | M/P/N/D recovery; CR-02 BLOCKED | NOT_RUN |
| CFW14 | 5.2, 5.4–5.5 | N/D initiator absent after activation | NOT_RUN |
| CFW15 | 1, 3.1, 5.5 | S/M unsupported policy/upgrade | NOT_RUN |
| CFW16 | 5.4–5.5, 6 | P/M/N/D late evidence | NOT_RUN |
| CFW17 | 3.1, 4 | S/M manifest tamper | NOT_RUN |
| CFW18 | 3.5 | S/M cross-attempt acceptance | NOT_RUN |
| CFW19 | 1, 3.1 | S/N duplicate labels | NOT_RUN |
| CFW20 | 3.5, 4 | M/P bound key substitution | NOT_RUN |
| CFW21 | 3.2, 4.1 | M/P expired/consumed package | NOT_RUN |
| CFW22 | 5.3, 5.5 | P/N process interruption | NOT_RUN |
| CFW23 | 5.4–5.5 | P/M durable readiness lock | NOT_RUN |
| CFW24 | 5.5, 6.3 | P/M/D delayed Welcome after abort | NOT_RUN |
| CFW25 | 5.4–5.5, 6 | S/M/D incomplete proof | NOT_RUN |
| CFW26 | 5.2–5.5 | P/M/N/D duplicate/reordered proof | NOT_RUN |
| CFW27 | 4, 5.5 | M unauthorized external join | NOT_RUN |
| CFW28 | 4, 5.5 | M/D valid crypto but forbidden Add | NOT_RUN |
| CFW29 | 5.3, 5.5 | P/M/N stale backup | NOT_RUN |
| CFW30 | 5.4–5.5, 6 | P/M/D provider equivocation/nonactivation | NOT_RUN |
| CFW31 | 5.5, 6 | M/N/D independent local activation times | NOT_RUN |
| CFW32 | 3–6 | M/N/D Apple–Android end-to-end | NOT_RUN |

The original external witness IDs are additional client/formation planning identities; they do not replace or inflate the 236 existing CDA cases or revive the five retired IDs. CFW13 remains gated by CR-02.

## CIR-F03B-3 review-only scope annotation

F03A-08: CFW09/10/23/25/26/30/31 and CDA-F105/M013/M022 require actual group-state/signer/epoch/fork evidence, not the synthetic exporter model. F03A-10: CFW02/03/14/16/32 require actual native human interaction and OOB carrier measurements, not merely counts. F03A-12: CFW13 remains NOT_RUN and BLOCKED_BY_CR02 for active device replacement; a fresh Circle, same-device process restart or local content backup does not count as recovery. All FORM-01–28 and CFW01–32 IDs and the 236 CDA cases/five retired IDs are conserved. No synthetic review observation is promoted to product PASS.
