# CirclePost design rationale

This document is informative (non-normative). It explains why the current baseline of the CirclePost Protocol, edition 0.1.0-draft.23, is designed as it is. The normative texts are [CP-0001](CP-0001-circlepost-protocol.md) and its companion profiles in `profiles/`; where this document and a normative text differ, the normative text applies. The original decision records and errata texts are preserved under the Git tag `cda-history-draft21`. Each section keeps the identifier of the record it summarizes; the errata CDA-E01 to CDA-E04 are folded into the topics they belong to ([errata/README.md](errata/README.md) lists them).

## CDA-D01 — Circle-scoped Ed25519 HTTP authentication

**Decision.** Each Circle membership has its own Ed25519 HTTP authorization key pair. The endpoint keeps the private key; the Delivery Service stores only the raw 32-octet public key in that Circle's roster and resolves it by (CircleID, MemberID, keyID). Requests use RFC 9421 HTTP Message Signatures with tag `circlepost-v1`, with RFC 9530 Content-Digest covered when content is present. Ed25519 is fixed by the profile and key record: no `alg` parameter, no algorithm negotiation, no bearer or HMAC fallback. KeyIDs and nonces are 128 random bits; signatures are valid for at most 300 seconds with 60 seconds of future tolerance and no expiry grace; nonce consumption is atomic. Rotation is two-phase (old key registers, new key proves possession) and a pending rotation expires after 3,600 seconds. Details: [CP-AP-001](profiles/CP-AP-001-http-authentication.md), [CP-KL-001](profiles/CP-KL-001-authorization-key-lifecycle.md).

**Rationale.** CirclePost has no user accounts, global identity provider, global PKI or public key directory, yet the Delivery Service must verify that a Member may invoke an operation without ever holding that Member's signing key. A public verification key per membership gives exactly that: the Delivery Service can verify but cannot sign. Keeping the HTTP key separate from the MLS credential key keeps transport authorization and end-to-end authentication independent.

**Local profiles are not identities (CDA-E01).** A client may group memberships locally, for example into local profiles for different personas or users of one device account. Such a grouping is local application state: its identifiers and names are never sent to the Delivery Service or placed in formation records, QR texts or MLS messages, and it never shares keys between memberships. This keeps the identity boundary of CP-0001 §1.2 intact for implementations that offer profiles. A local grouping does not provide unlinkability, because memberships on one installation can still be correlated through network metadata and Push tokens.

**Consequences and limits.** Trust in the roster comes from local formation, not from the Delivery Service's stored roster. The Delivery Service still sees transport metadata and can deny, delay, suppress or equivocate; metadata anonymity and protection of a compromised endpoint are out of scope. Loss of the current private key has no account-based or administrative reset: apart from the narrow pending-rotation exception in CP-KL-001 §4, it requires a new Circle and MLS group.

## CDA-D02 — Intentional asynchronous Circle formation and service-assigned identifiers

**Decision.** A Shared Circle is formed intentionally for 2–8 fixed human memberships, initially one device per Member, under [CP-FP-001](profiles/CP-FP-001-circle-formation.md). The intended roster is frozen before any invitation; the initiator pairs directly with each invitee (n−1 pairings) and attests the other bindings. Formation uses a 7-day human window, individual 30-minute pairing sessions and a fixed 24-hour finalization window. Each participant verifies the actual MLS group and complete authenticated readiness before the Delivery Service is involved; activation requires every Member's own signed confirmation and is atomic, as are abort and expiry.

**Identifiers (CDA-E04).** The initiating client generates the 16-octet FormationID; it scopes all client-side formation records, QR or code pairing, protected transfers, readiness, the MLS `group_id` and the three formation routes under `/v1/formations/{formationID}`. The Delivery Service generates the 16-octet CircleID from a CSPRNG at the first admitted provision and returns it in every formation response; each Member pins it from its first validated status. All ordinary operations then use `/v1/circles/{circleID}`, and the MLS log AAD binds the pinned CircleID. No tombstone or permanent non-reuse record is kept after logical retirement.

**Rationale.** A Circle is a deliberate agreement among known people, so membership is fixed before trust is established rather than edited afterwards. Asynchronous, initiator-mediated pairing avoids requiring all members to be co-present. If clients chose CircleIDs, the Delivery Service would need a permanent, ever-growing record of every ID ever reserved to prevent reuse, and any caller could create such records; when the Delivery Service generates the ID, uniqueness follows from 128-bit randomness and the record list disappears.

**Consequences and limits.** After records are retired, a new provision with the same FormationID creates an unrelated Circle with a new CircleID; stale activations fail on the roster commitment or key check. An attacker who learns a live FormationID can block that one formation by provisioning it first; this is recorded in the [threat model](../spec/THREAT-MODEL.md), not mitigated. A malicious Delivery Service handing out different CircleIDs causes AAD mismatches, not undetected split communication.

## CDA-D03 — Welcome bootstrap boundary

**Decision.** CirclePost V1 provides no service-assisted KeyPackage, Welcome or invitation exchange. Formation artifacts travel out of band under CP-FP-001, and the Delivery Service first receives provisioning after complete local trust, verified MLS epoch 1 and full readiness. The capability document carries the fixed negative marker `welcomeDelivery={"supported":false}`. The unassigned path `/v1/circles/{circleID}/welcomes`, including a trailing-slash variant, always returns generic 404 `circlepost.resource_not_found` without lookup, parsing, nonce consumption, mutation or Push (CP-0001 §6.6).

**Rationale.** A Welcome API would need recipient-specific mailboxes, admission before local readiness, idempotency, expiry, cursors, retention, quotas, abuse protection and cleanup. Offering it after activation would be redundant; offering it before verification would require a different trust and activation protocol. A smaller service keeps local trust, MLS and delivery separate.

**Consequences and limits.** A conforming client never sends KeyPackages, Welcome bytes or the initial Commit to CirclePost, including through Append or Push. The Delivery Service remains payload-opaque and does not inspect MLS types, so it cannot detect a malicious Member embedding such bytes. A failed local bootstrap is a formation failure, never a reason to fall back to the server. Remote formation would require a separately reviewed protocol and version.

## CDA-D04 — Terminal fixed-roster Leave and closure

**Decision.** Any current Member can leave by a bodyless signed request. The first Leave atomically closes the Circle: it freezes `finalHead` and `closedAt`, revokes the departing Member's keys, cancels pending rotations and removes all Push subscriptions. Remaining Members keep read-only access with their current key plus their own Leave; there is no administrator, vote, in-place member removal or reopening. A lost Leave response is recoverable by a same-key signed receipt retry for 24 hours after departure, strictly non-sliding. Details: [CP-CL-001](profiles/CP-CL-001-circle-closure.md).

**Rationale.** A Circle is its fixed roster and its history, not a container whose membership can be silently edited. Ending communication for everyone on the first Leave keeps the API narrow and avoids roster changes the other Members did not agree to.

**Consequences and limits.** Availability can be ended by any Member, including a compromised one; this is an accepted trade-off. After closure no Append, retry or key rotation is possible; reconciliation uses retained Fetch, which may be incomplete. Leave is transport closure, not an MLS Remove Commit, proof of human consent or deletion of local copies. Continuing requires a new Circle with fresh trust, keys and MLS group.

## CDA-D05 — Retention and local ownership

**Decision.** Primary information belongs to the endpoints. The Delivery Service is an MLS Delivery Service, not an archive or recovery authority. Each origin advertises one stable logical retention R in seconds, 86460 < R <= 7776000, with no normal early eviction; accepted deadlines are immutable, and logical expiry and MessageID admission stay coupled. Details: [CP-RT-001](profiles/CP-RT-001-retention-and-local-ownership.md).

**Rationale.** Retention exists so that offline endpoints can catch up, not so the Delivery Service can hold history. A configured but stable R lets operators size storage while clients rely on one pinned value; the lower bound keeps retention longer than the one-day receipt and formation windows.

**Consequences and limits.** There is no server archive, restore, recall or shared cursor. An incompatible retention offer requires a fresh origin. Data that an endpoint did not fetch within R is lost to it.

## CDA-D06 — Resource limits

**Decision.** Fixed interoperability and security bounds apply everywhere; configured offer values (retained messages and bytes, per-Member request lanes, daily new messages, retention, namespace capacity) are advertised in `GET /v1/capabilities` and enforced. `namespaceCapacity` contains exactly `maxLiveCircles`. A live slot is admitted atomically before first durable provisioning, only after a verified creator proof and valid descriptor, and is released only after qualified retirement. Proof/control admission and daily accounting are kept separate. Details: [CP-RL-001](profiles/CP-RL-001-resource-limits.md).

**Rationale.** Once a Circle exists, everything its Members can do is bounded per Member and per Circle, so worst-case storage is the live-Circle ceiling times the per-Circle byte budget. Qualifying actual per-Append capacity is preferred over reserving the full budget for every empty Circle.

**Consequences and limits.** Circle creation is the remaining multiplier; it is bounded by `maxLiveCircles`, by pre-authentication network protections and optionally by client admission (CDA-D15). The protocol is not denial-of-service-proof, and a malicious Member can exhaust its own lanes.

## CDA-D07 — Push token protection and adapter isolation

**Decision.** Native Push tokens are stored only in a fixed 4159-octet envelope sealed with HKDF-SHA-256 and AES-256-GCM under dedicated versioned deployment roots, with fresh random salt and IV per envelope and the exact scope authenticated. Subscriptions use random 128-bit IDs with an internal generation; positive capability declares `circlepost-push-token-v1`. There is no token echo, read-back, deterministic fingerprint or token-bearing log. The keyring has one write version and at most one decrypt-only predecessor; routine write-key rotation of at most 90 days is a proposed default. Adapters receive only the destination token, mode, fixed event and their own credentials. Details: [CP-PT-001](profiles/CP-PT-001-push-token-protection.md).

**Rationale.** Push is an optional, content-free hint and must not create a global token directory or cross-Circle correlation index. Randomized, fixed-size envelopes hide token equality and length from a store-only observer without the roots.

**Consequences and limits.** This does not hide tokens from the live Delivery Service or the native platform, nor prevent metadata correlation. Compromised roots require disabling affected subscriptions and re-registration; no erasure of historical copies is claimed. Core Pull and Append never depend on Push.

## CDA-D08 — Two non-urgent Push modes

**Decision.** Exactly two modes exist, fixed per subscription: `generic-alert`, a non-urgent visible notification with only app-bundled generic localized strings, and `background-wakeup`, a silent data-only event that schedules a best-effort Pull. Both use a 3600-second hint lifetime, non-urgent priority and the fixed app-wide collapse groups `circlepost-alert` and `circlepost-wakeup`. FCM targets are registered FIDs addressed by `message.fid`, and the Delivery Service requires the explicit target profile. Details: [CP-PM-001](profiles/CP-PM-001-push-modes.md).

**Rationale.** A hint never transports content, identifies a Circle or establishes delivery; the application always Pulls all relevant Circles. No sound, badge, sender, preview, count or per-Circle collapse ID means the notification reveals nothing beyond "activity".

**Consequences and limits.** Operating-system permissions and background policy always win; iOS may throttle background delivery and Android may delay normal priority in Doze. Distinct mode identifiers do not guarantee isolation in native offline queues. No further mode or urgency class exists in V1.

## CDA-D09 — Unified conformance evidence

**Decision.** Conformance uses one reproducible case inventory across implementations with PASS/FAIL/NOT_RUN results, separate Core and optional Push, and explicit client and MLS gates. The runner executes the design suite and harness self-tests, records exact input hashes and offers opt-in bounded HTTP discovery and sandbox probes. Details: [CP-CF-001](profiles/CP-CF-001-provider-conformance.md) and [PROVIDER-CONFORMANCE](../conformance/CATALOGUE.md).

**Rationale.** Evidence must never be inferred from model execution or promoted from manually supplied data. Only explicitly implemented observable case assertions may yield a Delivery Service PASS.

**Consequences and limits.** Unimplemented, instrumented, native and independent-review cases remain NOT_RUN. There is no automatic certification, production endpoint or test-control route.

## CDA-D10 — Circle MLS interoperability profile

**Decision.** Circles use RFC 9420 MLS 1.0 with exactly the mandatory-to-implement suite 0x0001, a BasicCredential carrying the raw MemberID and independently generated MLS signing keys. The `group_id` is the raw 16-octet FormationID. Formation uses one initial Add Commit with path and embedded tree; afterwards only empty-proposal self-update Commits with a fresh path are allowed. Every log Append is conditional on the signed predecessor head (CDA-AC03). Clients keep zero previous epochs and no skipped-key cache, with 1024 forward-step and 4096 per-lane generation limits, and should contribute a self-update after seven days. Details: [CP-MLS-001](profiles/CP-MLS-001-circle-mls-profile.md).

**Rationale.** One fixed suite and a fixed roster remove negotiation and membership-change complexity. Bounded strict policies keep secret retention short and behaviour deterministic.

**Consequences and limits.** Late messages from an old epoch may be lost. A malicious Delivery Service or peer can deny service or fork; there is no absolute post-compromise security or erasure claim, and no automatic rejoin or cryptographic eviction on Leave. The Delivery Service never parses MLS. The actual engine is selected only after native qualification.

## CDA-D12 — Backup and recovery

**Decision.** The Delivery Service qualifies one current authoritative transactional Circle state with trustworthy time, and fails closed on known or suspected rollback, corruption, uncertain continuity or unqualified time. The reference deployment uses no historical production restore or PITR, no application-owned historical backups, no automatic same-Circle recovery and no transparent failover. Details: [CP-BR-001](profiles/CP-BR-001-backup-and-recovery.md).

**Rationale.** History and MLS state belong to the endpoints, so the Delivery Service need not reconstruct them; restoring an old image could replay nonces, resurrect keys or roll back closure.

**Consequences and limits.** No RPO, RTO or uptime is promised. Undetected rollback of the entire trusted platform domain is outside the fault model and disclosed as such. After irrecoverable loss, Members form a new Circle (a new origin if the namespace is lost) and may resync selected data at application level.

## CDA-D13 — No Delivery Service delivery receipts

**Decision.** V1 has no Delivery Service delivery or read receipts: no capability, route, shared cursor or read marker. AppendReceipt, LeaveReceipt and local cursors keep their narrow meanings. Details: [CP-DR-001](profiles/CP-DR-001-delivery-receipts-boundary.md).

**Rationale.** Per-endpoint receipt tracking contradicts the local, pull-first model and creates correlation and retention state at the Delivery Service.

**Consequences and limits.** Applications that want acknowledgements design them outside CirclePost and send them as ordinary MLS application data, which the Delivery Service never interprets. There is no automatic acknowledgement obligation.

## CDA-D14 — Edge ingress without a separate gateway

**Decision.** The Delivery Service authorizes and executes on one *verifier view*: the single request representation observed at its verification point. Intermediaries before that point may only merge adjacent slashes, percent-decode or re-encode, and combine repeated field lines; all other target or header rewriting on CirclePost hosts is disabled. The verifier view must satisfy the canonical grammar and is rejected, never repaired, if it does not. CirclePost security field values must not contain a comma, so a combined repeated field is treated as a duplicate. Ingress runs at the edge without a separate gateway. Normative text: [CP-AP-001](profiles/CP-AP-001-http-authentication.md) §13.

**Rationale.** The security goal is that the request the Delivery Service authorizes is exactly the one it executes and the one the Member signed. Permitted edge transformations either leave a canonical request unchanged or break its signature or digest; routing, signature-base derivation and execution share one representation, so there is no parser differential. Requiring raw-byte observation would have needed a separately hosted gateway outside the edge platform for no identified threat.

**Consequences and limits.** The Delivery Service can no longer prove that raw wire bytes were canonical, which matters only for conformance observability. Operators must disable URL rewrite and transform rules and zone URL normalization on the CirclePost host. A deployment with raw-observing ingress may additionally reject non-canonical raw requests. Clients must send the canonical form.

## CDA-D15 — Client admission against Circle-creation abuse

**Decision (CDA-E03).** A Delivery Service may advertise the optional profile [CP-CA-001](profiles/CP-CA-001-client-admission.md) (`client-admission`, client capability `circlepost-client-admission-v1`). A client proves once to an attester (`apple-app-attest`, `android-key-attestation` or `enrollment-token`) and receives Privacy Pass tokens (RFC 9578 type 0x0002, blind RSA) from `POST /v1/admission/tokens`. One single-use token is required for a first provision, and optionally for each Member's first activation; never per request. A namespace-wide `newCirclesPerHour` bound is part of the advertised offer. A Delivery Service without the profile admits every client.

**Rationale.** Creating a Circle needs no prior relationship with the Delivery Service, and Circle creation is the only multiplier in the protocol: a bot can fill `maxLiveCircles` for the 24-hour pending window. Checking at creation closes that gap at the cost of one token verification per Circle; a per-request check would add cost on every request, require a cross-Circle hot counter that breaks per-Circle sharding, and add nothing once per-Circle limits apply. Blind tokens keep a stable attestation key from becoming a cross-Circle identifier. Choosing a linkable ticket first would have meant a later breaking change.

**Consequences and limits.** Attestation raises the cost of abuse but cannot stop an attacker driving genuine apps on real devices, and nothing makes an open-source client unforgeable; quotas and `newCirclesPerHour` bound the rate. Invalid or spent tokens return one code, `403 circlepost.admission_required`, so the response is no oracle. A client without the profile stops at discovery against a Delivery Service that requires it. Envelope deployments (access gateways, OIDC proxies) remain possible outside CirclePost: [CP-02B](design-notes/CP-02B-deployment-envelope.md).

## CDA-AC02 — HTTP and authorization formalization

**Decision.** All CirclePost responses and clients bypass caches with `no-store`. Failed authentication uses the fixed private challenge `CirclePost-Signature realm="circlepost-v1"`. Ingress follows the canonical origin-form and exact query grammar on the verifier view (CDA-D14). There are no cookies, bearer fallback, redirects, conditional or range requests. Unknown or unverifiable proofs receive a uniform 401 `authentication_failed`; a request lacking all proof fields receives `authentication_required`; only verified scoped proofs may receive time- or lifecycle-specific denials. Proof eligibility and in-transaction time revalidation precede replay and quota admission. Details: [CP-AP-001](profiles/CP-AP-001-http-authentication.md) §§13–16.

**Rationale.** A narrow, exact HTTP surface leaves no room for caches, proxies or alternative credentials to change what is authorized, and uniform failures disclose nothing about Circle existence or membership.

**Consequences and limits.** The challenge scheme is not registered with IANA; registration is a publication gate. Real edge behaviour, challenge interoperability and timing remain to be qualified.

## CDA-AC03 — Offline and cryptographic continuity

**Decision.** Append is conditional: the client signs `atHead`, and the MLS authenticated data binds the predecessor; the Delivery Service compares the predecessor and commits serially, after retry and freshness classification and before new-message quota. A client syncs first, durably stages the exact ciphertext and burned generation, and releases a losing attempt only after verifying a different peer record at its successor slot. Authorization public keys must be strictly validated, fresh, canonical and unique across all Members and lifetime key records of a Circle.

**Rationale.** A bounded previous-epoch cache would extend exposure of unconsumed secrets, and an unconditional log with automatic re-encryption risks duplicates after lost replies; deterministic position policy avoids both and fits RFC 9420's deletion rules.

**Consequences and limits.** Every record contends for the head; fairness and throughput are not guaranteed. Offline authoring is possible while local data exists, but sending is conditional. An equivocating Delivery Service is not made honest, delivery is not guaranteed, and current local state stays exposed while an endpoint is offline. The Delivery Service cannot compare MLS keys or enforce cross-Circle key uniqueness.

## CDA-AC04 — Operational and native boundaries

**Decision.** Within the trusted-platform fault model of CP-BR-001, the Delivery Service relies on native transactions, current execution, qualified time and fail-closed behaviour, with no unsafe restore and no independent per-operation authority. The optional native Push boundary (direct APNs, registered FIDs, conservative invalidation, bounded local scheduling) is as [CP-PT-001](profiles/CP-PT-001-push-token-protection.md) and [CP-PM-001](profiles/CP-PM-001-push-modes.md) specify.

**Rationale.** A separate authority ticket for every operation adds infrastructure without protecting against rollback of the whole trusted domain, which the fault model already discloses as excluded.

**Consequences and limits.** No production service or actual case qualification is implied.

## CDA-AC05 — Wire contract and conformance completeness

**Decision.** Sequences are exact UInt64 values with a reserved final floor; times are canonical UTC seconds through 9999-12-31; JSON is strict UTF-8 with duplicate-name rejection before numeric conversion; request and response framing and page sizes are bounded. Discovery requires exact edition equality, known Core features, bounded optional names and a closed capability shape, with no downgrade. Allowed status, code and body are inventoried per operation in the wire contract. Accepted external evidence requires exact manifest bytes, source, build, configuration and environment binding, byte custody and detached signatures from distinct executor and reviewer keys.

**Rationale.** Exact representations remove parser ambiguity between platforms without lowering resource or retention budgets. Separating portable observations from accepted case evidence prevents self-certification.

**Consequences and limits.** Signatures do not prove independence or semantic truth; a reviewer must inspect the evidence. Cross-platform JSON Schema and parser qualification remain required.

## CIR-D22–D26 — Integrated formation

**Decision.**
- D22: an intentional, frozen human roster of 2–8 members with initially single-device membership, individual slot invitations, n−1 direct initiator pairings and attested peer trust; all members have equal rights after activation.
- D23: one asynchronous V1 formation profile (`circlepost-formation-async-v1`) with 7-day human, 30-minute pairing and 24-hour finalization windows and protected out-of-band transfer; no CirclePost bootstrap.
- D24: CirclePost defines the wire format; formation commitments use RFC 8785 JCS; MLS binary encodings are unchanged.
- D25: the stable human membership is represented by the initial CirclePost MemberID, distinct from a replaceable device concept.
- D26: Circle-Delivery-API holds the authoritative specification and reference Delivery Service; Circle-SDK holds the client implementation, with no independent normative fork.

**Direct code pairing (CDA-E02).** The trust root is direct human recognition plus a direct device observation: either mutual QR scanning or [CP-PC-001](profiles/CP-PC-001-direct-code-pairing.md), where a person reads a short single-use code from the initiator's screen and enters it on the invitee's device, bound by the CPace PAKE. It exists because devices without a usable camera could not pair, and forwarding the long QR text would be a relayed channel. A code pairing counts as personally paired; a forwarded code or screenshot never does. It is a client-to-client capability (`circlepost-pair-code-v1`) and does not change the Delivery Service.

**Rationale.** These choices keep trust local and human, avoid a global identity authority or permanent coordinator, and keep the Delivery Service out of formation.

**Consequences and limits.** The MLS-Exporter readiness assurance covers honest-client agreement on group epoch and context, not individual exclusive proof or global consensus. Native UX must show formation states truthfully. Same-membership lost-device recovery (CR-02) is excluded; see [REVIEW-GATES.md](REVIEW-GATES.md) and [OPEN-ISSUES.md](OPEN-ISSUES.md).

## CP-F2 — Frozen baseline F2

**Decision.** Edition 0.1.0-draft.23, including erratum CP-E02, is frozen baseline F2 ([errata/CP-F2-frozen-baseline.md](errata/CP-F2-frozen-baseline.md), owner approval 2026-12-12). It replaces F1 (edition 0.1.0-draft.20, 2026-12-09) as the target for SDKs and Delivery Services. The optional profile CP-CA-001 is frozen with it. The normative content is frozen ([publication/edition.json](../tools/publication/edition.json): `normativeFreeze: true`, `certification: NONE`). It changes only through numbered errata recorded in [errata/README.md](errata/README.md), each with exact old and new text, reason and classification (editorial, clarification or breaking). A breaking erratum requires a new edition identifier and a compatibility note; clients and Delivery Services require exact edition equality at discovery.

**Rationale.** Implementers of SDKs and Delivery Services need a stable target that does not move with each review round, while findings still have a controlled path into the text. Since F1, two breaking errata (CDA-E04, CP-E01) had moved every implementation to draft.23.

**Consequences and limits.** The freeze is not an acceptance, security approval or certification. The independent gates (semantic review, security review, interoperability and Delivery Service qualification) remain OPEN, and catalogue cases remain NOT_RUN until actual evidence exists ([qualification status](../conformance/qualification-status.json)); development interop runs of the implementations are not catalogue evidence. Implementation choices, Delivery Service code and SDK APIs are not frozen. The `CirclePost/formation/1/readiness` exporter label and the `CirclePost-Signature` challenge scheme are unregistered; both are publication gates, not implementation blockers.

## CP-F3 — Frozen baseline F3

**Decision.** Edition 0.1.0-draft.23 with the errata up to CP-E13 is frozen baseline F3 ([errata/CP-F3-frozen-baseline.md](errata/CP-F3-frozen-baseline.md), owner approval 2026-12-25). It replaces F2. The edition identifier is unchanged, so clients and Delivery Services need no change at discovery.

**Rationale.** The release of F2 held the text without the later errata, among them the new cryptographic method of the direct code pairing (CP-E03). Download and website showed different texts under one edition.

**Consequences and limits.** Those of F2 apply unchanged.
