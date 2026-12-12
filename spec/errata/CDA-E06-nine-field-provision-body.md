# CDA-E06: Nine-field provision body in CDA-FP-001 §4.2

**Status:** IN FORCE, 2026-12-11.

**Classification:** editorial. The edition stays 0.1.0-draft.22. No requirement, schema, fixture or behaviour changes.

**Owner approval (2026-12-11):** "Das ist perfekt. Spezifikation ist freigegeben hiermit."

**Reason:**
- Since E04 the descriptor D has seven fields and no circleID, so the provision body (D flattened plus C and R) has nine fields.
- The OpenAPI schema `CircleProvision`, the fixture `protocol/fixtures/circle-provision.jcs.json` and all implementations already use nine fields.
- Only the prose in CDA-FP-001 §4.2 still said "ten-field". The Circle-SDK draft.22 update found the mismatch.

**Old text (CDA-FP-001 §4.2):**

> The existing ten-field CDA provision body is D flattened plus C and R,

**New text:**

> The nine-field CDA provision body is D (seven fields) flattened plus C and R,
