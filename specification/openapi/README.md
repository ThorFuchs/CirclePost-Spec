# OpenAPI draft.21

draft.21 (CDA-E04/E03): the three formation operations move to `/v1/formations/{formationID}`, CircleProvision drops `circleID` (the provider assigns it and returns it in CircleStatus), `namespaceCapacity` keeps only `maxLiveCircles`, and the optional `issueAdmissionTokens` operation, two admission schemas, the `CDA-Admission-Token` header and the `clientAdmission` capabilities object are added: 13 operations, 17 schemas.

The draft.20 12 routes/15 schemas preserved the draft.19 wire shape. Exact edition changes; six formerly constant limits are configured positive integer values. JSON Schema alone does not establish cross-field offer equality, derived nonce bounds, scoped authorization, ordering or transaction semantics. CDA-RL-001 and CDA-RT-001 govern those checks. No deployed service claim.
