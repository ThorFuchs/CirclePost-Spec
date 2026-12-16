# CDA-D13 — No Provider delivery receipts in V1

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D13-delivery-receipts-boundary.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review, not sealed  
**Date:** 2026-12-02  
**Contract:** [CDA-DR-001](../profiles/CDA-DR-001-delivery-receipts-boundary.md)

Endpoint-level receipt tracking contradicts the deliberately local, pull-first data model and creates additional correlation and retention state. Exclude it from V1, including positive capability advertisements, receipt routes, shared cursors and read markers. Preserve existing AppendReceipt, LeaveReceipt and local cursors with their narrow meanings. No new negative wire marker is needed. Application-level acknowledgements can be explicitly designed outside CDA and sent as ordinary MLS application data, never interpreted by the Provider. No automatic acknowledgement obligation. The exact negative path families and feature names are candidate details for review. No deployment or conformance claim.
