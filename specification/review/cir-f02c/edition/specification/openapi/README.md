# OpenAPI document

cda-v1.json is the machine-readable OpenAPI 3.1 representation of CDA Draft 0.1.0-draft.19.

Protected operations use the accepted Ed25519-per-Circle-membership direction with RFC 9421 HTTP Message Signatures. OpenAPI models the `CDA-Member-ID`, `Signature-Input` and `Signature` headers as header security schemes. Requests carrying content also require the RFC 9530 `Content-Digest` header.

The V1 keyID, nonce, time window, replay retention and two-phase rotation rules are finalized in CDA-AP-001 and CDA-KL-001. The formation schema and activation/abort routes implement the CDA-FP-001 review candidate; OpenAPI alone cannot express JCS canonicalization, cross-field digest equality, physical trust or atomic state transitions. The OpenAPI document is a draft and MUST be updated together with CDA-0001.

CDA-D03 (OI-03/OI-11 candidate) removes the former Welcome path and schemas. The required negative marker `welcomeDelivery: {"supported":false}` cannot be advertised positively; the two feature arrays exclude the retired feature name. The unassigned route's generic denial is normative in CDA-0001, not a discoverable OpenAPI operation.

CDA-CL-001 changes the bodyless Leave success to LeaveReceipt and adds stateAtRead/closedAt to MessagePage and conditional closedAt to LogHead. The final head is immutable after closure; conditional timestamp and key/receipt authorization invariants require behavioral validation beyond OpenAPI.

CDA-RT-001 pins retention policy/limits to 7776000 seconds and adds the first-admission MessageID constraints and expired-ID error semantics. No new routes; exact canonical encoding, time bounds, prefix purge, retirement, and local integration require behavioral checks beyond JSON Schema.

CDA-RL-001 fixes the limits object and adds required static namespaceCapacity ceilings; it constrains roster and page rows and documents raw-byte, rate and lifecycle budgets. 429 responses require a canonical positive integer Retry-After delay; no occupancy. Cross-field quota accounting, actual UTF-8/opaque-byte lengths and transaction admission are behavioral contracts, not established by JSON Schema alone.

CDA-PT-001 pins the subscriptionID to a canonical 128-bit Circle-local identifier, requires tokenProtectionProfile=cda-push-token-v1 for positive Push discovery and documents bounded exact UTF-8 tokens, no echo/read route and unsupported platform/mode. The protected envelope, key versions, generations, native adapter and CAS rules are internal; never expose them as wire API fields.

CDA-PM-001 fixes the semantics of the existing `generic-alert` and `background-wakeup` mode enum. Capability `platforms` × `modes` denotes supported combinations. The provider supplies no user-authored alert text or per-Circle route; clients bundle the two localization keys. Native payload fields remain adapter-internal and are not wire API fields.

CDA-CF-001 adds no wire route or schema. The separate conformance manifest is not part of provider capability discovery; it inventories the behavioral requirements and records which evidence remains outstanding.

CDA-MLS-001 adds no Provider schema or endpoint. The cda-formation-async-v1 client profile pins MLS version/suite inside the immutable intended manifest and final local commitment; the Provider receives only the existing opaque formationContextCommitment. MLSMessage content remains opaque application/octet-stream.

OI-12 adds no wire recovery route or protocol state. Quarantine uses existing generic 503. OI-13 prohibits positive receipt/cursor feature names, no deliveryReceipts marker, no recipient tracking; existing AppendReceipt and LeaveReceipt schemas and 12 operations are unchanged.

AC-01 draft.14 aligns canonical unused-bit constraints on fixed-size identifiers, public keys and digest values, and includes the already specified 415 response on content-bearing operations. These are schema conservation corrections, not new wire fields or cryptographic behavior. The remaining HTTP caching, challenge, denial-order and capability questions are recorded in AC-01, not silently decided by OpenAPI.

AC-02: each operation declares request Cache-Control: no-store, no-cache and every response requires Cache-Control: no-store; every 401 requires the fixed private CDA-Signature realm="cda-v1" challenge. These header declarations do not add a signed component or a bearer/Authorization credential. Raw ingress and transaction eligibility require behavioral tests, not merely OpenAPI validation.

AC-03 changes required Append query to atHead, signed by @target-uri; response 409 distinguishes cda.head_changed and cda.message_id_conflict. Existing response schemas unchanged. Core advertises mandatory conditional-append; earlier draft clients are incompatible. Strict key validation and lifetime uniqueness are behavioral requirements, not proved by schema shape.

AC-04 adds required positive Push targetProfile=cda-native-target-v1, with no change to the 12 operations/15 schemas or negative Push shape. The existing token field denotes canonical APNs device token or FCM-registered FID; no silent legacy conversion. Internal continuity gate and native result classification have no public wire resources.

AC-05 exact candidate edition, closed capabilities/Problem and bounded fields; all operation/status/body pairs are inventoried in protocol/conformance/wire-contract.json and checked against OpenAPI. Schema validity cannot prove exact raw syntax, payload decode, calendar semantics, cross-field invariants or actual implementation; design subset checks fail unknown keywords. No added operation or named schema.

CIR-F02C materializes the twelve checked projection paths: exact successor edition and singleton formation profile, 2–8 technical Members/confirmation bounds, F/E meaning; all ten path objects, twelve operations, fifteen schemas and required provisioning/activation/status fields conserved. No effective edition advertisement or provider claim. Candidate fixtures are synthetic and not signed live provider evidence; exact semantic/schema and runner qualification remain open.

CIR-F03B-1 clarifies the formation descriptor time semantics in CircleProvision and the pinned immutable deadline in CircleStatus (description-only change; REST shapes, operations and status matrix unchanged). Schema validation alone does not establish F/E, trusted time, exact lifecycle or checked terminal proof horizon; CDA-FP-001 §3.2.1 and CDA-AP-001 own those predicates. The existing 422/410/503 response meanings apply after applicable proof checks. No new proof or route.
