# OpenAPI draft.21

`cda-v1.json` describes edition 0.1.0-draft.22 of the CDA wire contract: 13 operations and 17 schemas. The three formation operations are addressed by the client-chosen FormationID under `/v1/formations/{formationID}`; all other operations use `/v1/circles/{circleID}`. CircleProvision carries no `circleID`: the provider assigns it and returns it in CircleStatus. `namespaceCapacity` advertises only `maxLiveCircles`. The optional client admission profile (CDA-CA-001) contributes the `issueAdmissionTokens` operation, two admission schemas, the `CDA-Admission-Token` header and the `clientAdmission` capabilities object.

Six limits are configured positive integer values rather than constants. JSON Schema alone does not establish cross-field offer equality, derived nonce bounds, scoped authorization, ordering or transaction semantics; CDA-RL-001 and CDA-RT-001 govern those checks. No deployed service is claimed.
