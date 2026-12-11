# CDA-E04 — Provider-assigned CircleIDs; the formationID is the client scope

**Status:** IN FORCE. The owner chose the design (variant B) and a new edition on 2026-12-11 ("Variante B, neue Erratum und neue Edition und E3 dann darauf aufbauen") and approved this exact text the same day ("Super, mein lieber Freund. Lass uns das jetzt genauso beschließen und freigeben und damit umsetzen.") Applied in the commit that moves this file to `specification/errata/`.
**Classification:** **breaking**. New edition **0.1.0-draft.21** (CDA-F1 §2.3).
- Paths, the provisioning descriptor, the formation schemas, the QR roots, the MLS group_id binding and the capabilities document change.
- No draft.20 implementation interoperates with draft.21. Clients and providers require exact edition equality (CDA-0001 §3.3), so a mismatch fails at discovery, before any formation step.
- Errata E01–E03 carry over into draft.21. E03 is rebased onto this erratum.

**Affects:**
- CDA-0001 §§3.2, 4.1–4.3, 8 and the route and capability rules of Appendix G;
- CDA-FP-001 §§1, 2.2, 3.1, 3.4, 4.1.1, 4.2, 5.1, 5.4.1, 6, 6.1–6.4;
- CDA-MLS-001 §2;
- CDA-AP-001 §§2, 10, 15, 16;
- CDA-RL-001 §§1, 3, 6;
- CDA-RT-001;
- CDA-BR-001;
- CDA-PC-001 vectors;
- `security/THREAT-MODEL.md`;
- OpenAPI, wire contract, conformance catalogue, formation schemas, fixtures and vectors;
- publication edition;
- the Cloudflare and local providers.

**Reason:** CDA-D15 §3. Today the client chooses the CircleID. The provider must therefore keep a permanent non-reuse record for every CircleID it ever reserved (CDA-RL-001 §6, CDA-FP-001 §6.3). These records grow without bound and can never be deleted. Any caller can create them, and the `maxLifetimeCircleIDs` ceiling exists only to bound them.

If the provider generates the CircleID itself from a CSPRNG, no client can ever submit an old ID again. Non-reuse then follows from 128-bit randomness, and the permanent record list disappears. The provider is the authority over its own namespace.

## 1. Design

### 1.1 Separation of the two identifiers

| | formationID | CircleID |
|---|---|---|
| Chosen by | the initiating client (16 CSPRNG octets, as today) | **the provider** (16 CSPRNG octets) at the first admitted provision |
| Used for | the whole client-side formation: manifest, signed records, QR/code pairing, HPKE context, readiness, MLS group_id, provider descriptor and formation routes | provider routing after provisioning: all ordinary operations, MLS log AAD, Push context |
| Lifetime at the provider | as long as the formation's Circle records exist; deleted with them | as long as the Circle's records exist; deleted with them |
| Non-reuse | not needed beyond the record lifetime (§1.4) | follows from the provider's 128-bit randomness; no permanent record |

### 1.2 Provider operations

The three formation operations move from `/v1/circles/{circleID}` to the formation scope:

| draft.20 | draft.21 |
|---|---|
| `PUT /v1/circles/{circleID}` | `PUT /v1/formations/{formationID}` |
| `POST /v1/circles/{circleID}/activation` | `POST /v1/formations/{formationID}/activation` |
| `POST /v1/circles/{circleID}/formation-abort` | `POST /v1/formations/{formationID}/formation-abort` |

Bodies, status codes, idempotency, deadlines, receipt windows and the decision order are unchanged, except as stated here. All other operations (Head, Fetch, Append, Leave, rotation, Push) stay under `/v1/circles/{circleID}`. The old three paths become unassigned routes.

At the first admitted provision, the provider generates the CircleID inside the reservation transaction:
- 16 octets from a CSPRNG;
- not derived from any request field;
- different from every CircleID in its current records, so that a practically impossible collision is drawn again.

It stores the mapping from formationID to CircleID with the Circle's records. Every CircleStatus carries the assigned `circleID`, a field that already exists. Every response to the three formation operations carries it.

### 1.3 How members learn the CircleID

- The creator learns it from the 201/200 provision response.
- Every other member learns it from its own activation response (202 or 200). Each member must activate anyway, so no extra operation or mailbox is needed.
- A client pins the CircleID from the first validated CircleStatus for its formation. A later status that carries a different CircleID for the same formation is a sticky safety conflict, handled like `409 cda.circle_conflict`. The client uses no ordinary operation before it has pinned the CircleID and passed the unchanged activation gate (FP-001 §5.5).

### 1.4 Why formationID needs no permanent record

While a formation's records exist, the provider resolves the formationID to them. A different first provision for that formationID is then evaluated against the stored creator key, as today for an existing CircleID: generic 401 for another key, `409 cda.circle_conflict` for the same key with a different body.

After the records are retired under RT-001, the mapping is gone. A new provision with the same formationID creates a **new Circle with a new provider-generated CircleID**. It cannot inherit anything:
- Its R binds a new descriptor (new keys, new F/E). A stale activation or abort of a former member carries the old R and is rejected with `409 cda.roster_commitment_conflict`, or with 401 for keys that are not in the new roster.
- Former members have pinned the old CircleID. Their ordinary requests go to routes of a CircleID that no longer exists, which is generic 401/404 as today.
- Their MLS state is bound to the old group. The MLS log AAD binds the old CircleID (MLS-001), so nothing from the new Circle verifies for them.

The formationID was already a fresh 128-bit random scope. An attacker who learns a live formationID can still block that one formation by provisioning it first: the creator then gets a conflict and starts a fresh formation. The same attack exists in draft.20 with the CircleID in Q1. It is recorded in the threat model, not mitigated.

### 1.5 Split view

A malicious provider could hand different members different CircleIDs. It cannot make them communicate unnoticed:
- The CircleID is in the MLS authenticated_data of every log message (MLS-001, unchanged).
- A member whose pinned CircleID differs rejects the first message of another member with an AAD mismatch, and quarantines it as today.

The provider was already able to deny service. It gains no new ability to read or forge.

## 2. Normative changes

The applying commit carries the complete diff of all sources. The core texts follow; all other occurrences change in the same direction.

### CDA-0001 §4.1, sentence "CircleID, formationID, MemberID and keyID retain canonical fresh 128-bit encodings."

New:

> CircleID, formationID, MemberID and keyID retain canonical 128-bit encodings. The initiating client generates formationID and the Members generate their MemberIDs and keyIDs from a CSPRNG. The Provider generates the CircleID from a CSPRNG at the first admitted provision (CDA-FP-001 §6.1); a client never proposes a CircleID.

### CDA-0001 §4.2, replaced first paragraph opening and the "No ID reuse." sentence

> PUT /v1/formations/{formationID} provisions a pending Circle after local formation readiness. The request body is the canonical RFC 8785 JCS serialization of the flattened routing descriptor plus formationContextCommitment and rosterCommitment defined in CDA-FP-001. It includes the immutable technical roster, creatorMemberID, formationID, providerOrigin, formationProfile, issuedAt (finalization start F) and expiresAt (F+86400), and no CircleID.

> … On first success the Provider generates the CircleID and returns 201 with the CircleStatus, including circleID. CircleIDs are never accepted from a client and never reissued while any record of them exists; their uniqueness rests on 128-bit randomness, not on a permanent reservation list.

### CDA-0001 §4.3

Replace `POST /v1/circles/{circleID}/activation` with `POST /v1/formations/{formationID}/activation` and `POST /v1/circles/{circleID}/formation-abort` with `POST /v1/formations/{formationID}/formation-abort`. New sentence:

> Every activation response carries the CircleStatus with the Provider-assigned circleID; each Member pins it from its first validated status and treats a later different circleID for the same formation as a conflict.

### CDA-FP-001 §1, third paragraph, sentence "CircleID, FormationID, SlotID, MemberID, InvitationID and keyID use canonical unpadded base64url of 16 CSPRNG octets, … CircleID and FormationID MUST differ."

New:

> FormationID, SlotID, MemberID, InvitationID and keyID use canonical unpadded base64url of 16 CSPRNG octets, with role-specific typed validation and appropriate scope/uniqueness. The CircleID is generated by the Provider (§6.1) and does not occur in any formation record, QR root, protected transfer or readiness input.

### CDA-FP-001 §2.2, "Every body also contains formationProfile, circleID, formationID and signerMemberID."

New: `Every body also contains formationProfile, formationID and signerMemberID.`

### CDA-FP-001 §3.1, manifest row

`| circleID, formationID | Fresh non-reusable scope |` becomes `| formationID | Fresh scope of this formation attempt |`.

### CDA-FP-001 §3.4, Q1 and Q2

Remove `circleID` from both closed roots. "same formationProfile, circleID, formationID, sessionID and slotID" becomes "same formationProfile, formationID, sessionID and slotID".

### CDA-FP-001 §4.1.1, row mlsGroupID

New: `Canonical unpadded base64url of the actual raw 16 group_id octets from verified GroupContext; must equal the FormationID text after encoding once. …` The rest of the row is unchanged.

### CDA-FP-001 §4.2

D becomes the **seven-field** routing descriptor, without circleID. R0, C and R keep their labels and preimage shape, applied to the new D.

### CDA-FP-001 §5.1 hpkeInfo and §5.4.1 exporterContext

Remove `circleID` from both closed objects.

### CDA-FP-001 §6 introduction, "exact path CircleID" and "a live and permanent non-reuse slot"

New:

> Check origin, exact path FormationID, formationProfile, schema, canonical encodings, creation/expiry and advertised capacity before allocating storage. CDA-RL-001 requires 2–8 Members, pre-authentication bounds and qualified bounded namespace admission including a live slot before first durable provisioning; no reservation for an invalid proof, and no new reservation for an authorized retry.

### CDA-FP-001 §6.1, the first-provision rule

New:

> PUT /v1/formations/{formationID} body: D's fields flattened, plus formationContextCommitment:C and rosterCommitment:R. No extra fields. Header MemberID MUST equal creatorMemberID. For a first provisioning request, use the submitted creator public key and keyID only when the Provider's qualified current state holds no record for this FormationID, under CDA-AP-001 §§15–16; uncertain state is not that evidence. On eligible first provisioning, atomically consume its nonce, generate the CircleID (16 CSPRNG octets, distinct from every CircleID in current records), and persist the FormationID mapping, immutable descriptor, C, R, initial pending keys and empty confirmation set.

"Circle IDs cannot be recycled. Never recreate expired or aborted Circles." becomes:

> A retired formation is never revived: a later provision with the same FormationID after record retirement creates an unrelated new Circle with a new CircleID.

### CDA-FP-001 §6.3

Delete "Retain a minimal CircleID non-reuse tombstone while the provider namespace remains operational. CDA-RT-001 and CDA-RL-001 define logical retirement and reserved namespace non-reuse capacity; OI-12 still gates restore. If unable to honor these rules, reject new provisioning, not silently recycle IDs." Replace it with:

> No tombstone is retained after logical retirement under CDA-RT-001; CircleID uniqueness rests on Provider generation (§6.1).

"A restart is a fresh CircleID, FormationID, MemberIDs, keys and MLS group" becomes "A restart is a fresh FormationID, MemberIDs, keys and MLS group; the Provider assigns a fresh CircleID".

### CDA-FP-001 §6.4

New sentence:

> circleID is the Provider-assigned value. A client MUST compare it with its pinned CircleID once pinned (§6.2), and pin it from the first validated status otherwise.

### CDA-MLS-001 §2

"The MLS group_id is the decoded raw 16-byte CircleID" becomes "The MLS group_id is the decoded raw 16-byte FormationID". The log AAD `["CDA/1/MLS-log",providerOrigin,circleID,memberID,messageID,atHead]` is unchanged and uses the pinned Provider-assigned CircleID.

### CDA-AP-001 §2 (key scope), §10, §§15–16

- Key lookup stays scoped to one Circle. For the three formation routes, the Circle is resolved from the path FormationID through the Provider's current mapping. The replay scope remains (CircleID, MemberID, keyid, nonce) with the internal CircleID.
- §10: "For the initial PUT /v1/formations/{formationID} request …".
- §15 step 2: "for first provisioning use submitted creator key only if qualified current state holds no record for the FormationID".

### CDA-RL-001

- §1 and CDA-0001 §3.2: `namespaceCapacity` contains exactly `maxLiveCircles`. `maxLifetimeCircleIDs` is removed.
- §6 is retitled "Namespace admission". Its first paragraph becomes:

> Each provider advertises configured namespaceCapacity.maxLiveCircles, a positive safe integer; it is a namespace ceiling, not occupancy or a per-user quota. Count reserved/in-flight first provisioning, pending, active, closed and terminal formations as live until logical retirement and required receipt/proof/nonce windows end. Before first durable provision, only after verified creator proof and valid descriptor, atomically establish one live slot, generate the CircleID and store initial state/proof under CDA-AP-001/FP-001. Identical authorized retry uses the same slot. Reject new admission before allocation if a live slot cannot be established within the ceiling. The qualified admission protocol MUST NOT oversubscribe the live count or orphan an accepted Circle on failure/restart. Release live capacity only after qualified retirement and safe cleanup; no permanent per-ID record is required.

  All other "permanent non-reuse" and "lifetime slot" wording in RL-001, RT-001 and BR-001 is removed or narrowed to "no CircleID is reissued while any record of it exists".

### Capabilities, fixtures, OpenAPI, wire contract, conformance

- `version` becomes `0.1.0-draft.21` everywhere it is bound.
- `namespaceCapacity` loses `maxLifetimeCircleIDs`.
- OpenAPI: the three formation paths move.
- Wire-contract operation IDs keep their names with the new paths.
- Conformance cases about CircleID non-reuse are retargeted to "provider-generated CircleID; client never supplies one; no reissue while records exist" and "formation route resolution". No case ID is deleted: retired IDs stay listed as retired.
- The F02A/F02B schemas, the formation witness graph, the PC-001 vectors and every fixture that contains a formation-side circleID are regenerated.

## 3. Compatibility and migration

- No interoperability with draft.20. Every repository moves to draft.21 together:
  - CDA (specification, Node harness, Cloudflare provider);
  - Circle-SDK (Rust core, Swift, Kotlin, the Swift provider, the demo app);
  - the CircleCloudflare projection.
- There are no deployed providers and no external implementations, so no live Circle is migrated. Local development data on draft.20 is discarded.
- The frozen record CDA-F1 stays as written. F1 plus E01–E04 defines draft.21, and a new freeze record F2 can name it once applied.
