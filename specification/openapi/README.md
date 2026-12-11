# OpenAPI

`circlepost-v1.json` describes edition 0.1.0-draft.23 of the CirclePost wire contract: 13 operations and 17 schemas. The three formation operations are addressed by the client-chosen FormationID under `/v1/formations/{formationID}`; all other operations use `/v1/circles/{circleID}`. CircleProvision carries no `circleID`: the Delivery Service assigns it and returns it in CircleStatus. `namespaceCapacity` advertises only `maxLiveCircles`. The optional client admission profile (CP-CA-001) contributes the `issueAdmissionTokens` operation, two admission schemas, the `CirclePost-Admission-Token` header and the `clientAdmission` capabilities object.

Six limits are configured positive integer values rather than constants. JSON Schema alone does not establish cross-field offer equality, derived nonce bounds, scoped authorization, ordering or transaction semantics; CP-RL-001 and CP-RT-001 govern those checks. No deployed service is claimed.
