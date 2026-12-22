# CirclePost Threat Model

**Edition 0.1.0-draft.23**

## 1. Assets

- MLS-protected application message bytes.
- Circle-scoped membership and authorization credentials.
- Circle-local Ed25519 public verification keys and client-held private HTTP authorization keys.
- Circle roster and formation commitment.
- Message ordering and retention metadata.
- Push tokens and subscriptions.
- Local MLS state and client cursors (owned by clients, outside Delivery Service control).
- Delivery Service availability and integrity of the persistent log.

## 2. Trust boundaries

1. Client ↔ Delivery Service HTTPS connection.
2. Delivery Service ↔ APNs/FCM.
3. Member ↔ Member physical/out-of-band formation.
4. Delivery Service storage and backups.
5. Application payload semantics inside MLS encryption.

The Delivery Service is not trusted with application plaintext or MLS group secrets. The Delivery Service is trusted to enforce its declared routing and persistence behavior, but clients MUST detect observable gaps and MUST validate MLS messages themselves.

## 3. Adversaries and failure sources

- Network attacker attempting interception, replay or modification.
- Unauthenticated caller attempting Circle enumeration or resource exhaustion.
- Authenticated but unauthorized Member attempting cross-Circle access.
- Malicious or compromised Delivery Service attempting message deletion, reordering, substitution or metadata correlation.
- Compromised client endpoint or stolen device.
- Malicious Circle participant sending oversized or malformed MLS messages.
- Push provider or notification observer collecting tokens, timing and generic events.
- Delivery Service outage, delayed delivery, duplicate requests, lost responses and retention gaps.
- Backup restoration or operational error causing rollback or inconsistent log state.

## 4. Security objectives

- Application message confidentiality from the Delivery Service.
- MLS sender authentication and message integrity as provided by MLS.
- Circle-scoped authorization for every private operation.
- No cross-Circle access by credentials or identifiers.
- Durable append before successful receipt.
- Stable, common append order.
- Explicit detection of observable gaps in retained history. Silent withholding of the newest entries and an equivocating Delivery Service are not detectable by this protocol (Section 5.3).
- Push payload minimization.
- No false claim of human delivery, reading or acceptance.
- Bounded resource consumption.

## 5. Required mitigations

### 5.1 Confidentiality

The Delivery Service MUST store opaque MLS message bytes without decryption. TLS protects transport to the Delivery Service; MLS protects application content end to end. These are separate protections.

### 5.2 Authorization

CircleID MUST NOT authorize access. Every private operation requires an RFC 9421 Ed25519 signature using a dedicated key pair for that Circle membership. The Delivery Service stores only the public key in the Circle-local roster. The private key remains on the endpoint and is separate from MLS signing keys. No global PKI or public-key directory exists. OI-01 is resolved. Private routes remain fail-closed until OI-02 formation/roster binding and implementation security qualification are complete.

### 5.3 Integrity and ordering

The Delivery Service MUST persist exact bytes and assign a unique sequence atomically. Clients SHOULD retain append receipts and compare fetched sequence/digest data. A malicious Delivery Service can still equivocate or withhold data; stronger transparency proofs or cross-member log consistency proofs are not part of this draft and remain a possible future profile.

### 5.4 Replay and idempotency

Requests require freshness and replay protection in the authentication profile. Append idempotency is scoped by CircleID, MemberID and CirclePost-Message-ID. Duplicate transport delivery MUST NOT create duplicate semantic integration.

### 5.5 Retention gaps

A Delivery Service MUST report retention floor and MUST return an explicit cursor-expired error when a requested range is missing. Clients MUST NOT silently continue an MLS state if a required Commit may have been lost.

### 5.6 Push privacy

Push payloads MUST be generic and MUST NOT include CircleID or application content. Push tokens are sensitive metadata. The Delivery Service and native Push services may correlate device activity and subscription timing; CirclePost does not promise metadata anonymity.

### 5.7 Resource exhaustion

Delivery Services MUST enforce body-size, roster-size, page-size, rate and retained-storage limits. Capability discovery MUST publish relevant limits. Limits MUST NOT cause silent payload truncation. Pre-authentication admission and abuse protection run before protected processing, without a separate ingress gateway; anonymous Circle creation can additionally be bounded by the optional CP-CA-001 client admission profile.

### 5.8 Endpoint compromise

MLS cannot protect information after it is decrypted on a compromised endpoint. A former Member may retain previously received plaintext, screenshots, files or ciphertext. Circle closure does not remotely erase local copies.

### 5.9 Delivery Service rollback and equivocation

A SQLite transaction can provide local atomicity but does not by itself provide cryptographic proof against a malicious Delivery Service or restore rollback. Clients should persist local cursors and MLS state safely. A transparency or consistency-proof extension is a future consideration, not a V1 claim.

## 6. Out of scope

- End-user identity verification beyond the Circle formation process.
- Medical or professional authority.
- Application-domain authorization.
- Message content moderation or semantic inspection.
- Guaranteed real-time delivery.
- Guaranteed Push display.
- Remote deletion of previously received data.
- Global anonymity against the Delivery Service or platform Push services.
- Multi-device synchronization within one Member identity.

## 7. Security review gates

Before production:
1. Resolve OI-02 QR formation and roster binding.
2. Qualify cross-platform Ed25519 libraries and private-key storage on supported iOS, macOS and Android versions.
3. Review MLS library and supported version/ciphersuite.
4. Review local key persistence, rotation and crash recovery.
5. Review deployment storage, replay-cache atomicity, backups, logs, retention and secrets.
6. Review APNs/FCM token handling.
7. Run negative and cross-platform conformance tests.
8. Obtain independent cryptographic/security review.

## 8. OI-02 formation-specific security review

The CP-FP-001 candidate pins the intended agreement and Delivery Service origin, authenticates each invitee directly to the initiator through mutual QR and encrypted challenge-response, and distributes independently signed acceptance and attested bindings. Remote peers rely on the initiator's human identity association; a malicious initiator can misrepresent an intended person. Every honest endpoint must independently validate actual MLS credentials, KeyPackages, Welcome and resulting epoch-1 state plus complete bound readiness before activation. HPKE Base alone does not authenticate a sender; require the separately pinned signature and exact recipient/scope binding. The proposed shared MLS-Exporter witness is not exclusive or nontransferable proof; collusion, malicious roster substitution, stale backup and Delivery Service equivocation remain limitations. The Delivery Service verifies only the immutable technical descriptor and independent HTTP confirmations, not human consent or MLS validity. No private manifest, transcript, raw authenticator or group secrets go to CirclePost. Serialize activation/abort/expiry and retain qualified local one-context locks, non-reuse and terminal facts. Replay/clock/native storage, independent crypto review, full protected carrier and actual engine qualification remain open. Temporary recipient-key compromise may expose stored formation artifacts; no preactivation forward-secrecy or physical-erasure claim. Preserve fixed membership and no lost-key recovery until CR-02.

## 9. OI-03 / OI-11 bootstrap boundary (CDA-D03 candidate)

No network bootstrap mailbox, targeted Welcome authorization, invitation lookup, recipient cursor or server-held Welcome/KeyPackage bytes are needed after local readiness. Removing these paths reduces state, metadata, invitation spam, stale artifact and authorization exposure. An unassigned former Welcome route returns a generic 404 before Circle or key lookup, with no side effects. This does not claim protection from malicious clients sending arbitrary bytes as ordinary opaque messages, nor from a malicious Delivery Service collecting transport metadata. Local artifact transfer still requires integrity binding, authentic direct QR verification, real MLS validation, secure temporary state and abort/restart handling. The exclusion does not qualify those mechanisms, native devices or the Delivery Service as a whole.

## 10. OI-04 ordinary closure (CP-CL-001 candidate)

Any current Member can terminate active communication for the fixed roster; deliberate availability loss by a malicious/compromised Member is an accepted product trade-off, not an administrative privilege. Closure is a transport state, not an MLS remove Commit or remote erasure. A departing endpoint may retain plaintext, ciphertext or previously obtained keys, and an in-flight authorized response may arrive after revocation. No fresh read snapshot or ordinary operation is authorized after that Member's departure. The exact departure key has only a strict 24-hour immutable-receipt proof exception; no old keys, alternate routes, replay, deadline extension or restored access. Retained active reader keys are not rotatable after closure; key loss/compromise cannot be repaired through the Delivery Service. Serialize state/authorization checks with append, read snapshots, rotation, Push dispatch eligibility and Leave. No native notification can be recalled, and the Delivery Service cannot promise that a malicious restore respects closure (OI-12). Clients persist a sticky closed state. No production security claim follows from design witnesses.

## 11. OI-05 retention and local ownership (CP-RT-001 candidate)

The configured time-based per-message retention R (up to 90 days) limits online Delivery Service exposure, not local possession or physical backups. Prefix-only expiry avoids selective gaps; no read/retry/closure refresh, quota-driven early deletion or user recall. A canonical timestamp-bound MessageID with a short first-admission window prevents an old purged retry from reappearing without retaining message-level tombstones. It is not a trusted client event timestamp, and a malicious endpoint can deliberately submit another ID. Reliable Delivery Service time and a durable nondecreasing observation watermark are required; do not serve on uncertainty or silently re-expose stale content after restore. Closed ordinary metadata access ends at closedAt+R; exact earlier Leave receipt and nonce windows are preserved. No tombstone survives retirement; CircleIDs are service-generated 128-bit random values and never reissued while a record holds them. Local devices/backups remain user/application controlled; the Delivery Service cannot erase remote copies. If a legal obligation forces early removal, do not call it normal conformant retention; no general-purpose emergency delete endpoint. OI-12 must separately qualify current-state platform durability, restore restrictions, incident handling and residual-copy retention before production.

## 12. OI-06 resource exhaustion (CP-RL-001 candidate)

Bound framing, roster, page payload, retained rows and bytes, proof admissions, accepted new appends, lifetime keys and Push subscriptions. Count per Circle-local Member rather than key so rotation cannot reset the budget; distinct control lane prevents a data flood from using another Member's lifecycle allowance. No rate rule can guarantee availability against a compromised endpoint or anonymous formation spam. A verified self-generated provisioning proof establishes possession, not trustworthy human identity. Establish bounded live admission and a service-generated CircleID before first provisioning (optionally gated by CP-CA-001 client admission), with qualified per-Append capacity and headroom; namespace/global infrastructure caps remain necessary, including pre-authentication abuse protection, and must not allocate per unauthenticated claimed ID. Reject new data rather than evict retained messages or shorten the promised R. No public occupancy or cross-Circle identity directory. Quota design witnesses do not measure physical platform overhead, costs, bounded namespace admission correctness, or adversarial network traffic. Qualification remains mandatory.

## 13. OI-07 Push token protection (CP-PT-001 candidate)

Treat native tokens as sensitive routing secrets, not user credentials or identity. A store-only observer without root secrets cannot decrypt or compare token values from randomized same-size authenticated envelopes; routing/timing metadata and same installation registration may still correlate. Protect against row substitution by binding origin, Circle, Member, subscription, generation, platform, mode, pinned audience and key version to derivation and AEAD AAD. Separate versioned root secrets from storage/backups, CirclePost authorization, MLS and platform credentials; no raw token, ciphertext or token-derived fingerprints in logs, metrics, queues or API responses. The running Delivery Service's token-crypto boundary and selected native adapter can necessarily see a token; compromised live Delivery Service or APNs/FCM is outside this at-rest protection, and token possession is not proof of device control. Generation-safe compare-and-swap/delete prevents stale dispatch feedback or rewrapping from reverting newer registrations or resurrecting deleted ones; no dispatch authorization after closure. A compromised/lost root version disables affected Push and may require re-registration; do not claim cryptographic erasure of prior copies. Core remains independent of optional-only Push protection, native adapter, credential or delivery failure when required Core state, trusted time and shared current state and execution remain qualified. Any uncertainty affecting shared current state, execution, trustworthy time or committed state, including uncertainty discovered during a Push operation, MUST follow CP-BR-001 fail-closed quarantine for the affected scope. Preserve safe administrative cleanup and non-reuse boundaries under CP-BR-001 and never roll back an already committed Append because of optional Push failure; no automatic recovery, re-dispatch or unqualified service continuation. No new wire operation or production security claim. No native mode/credential/restore qualification or production claim follows from design witnesses.

## 14. OI-08 Push modes and native delivery (CP-PM-001 candidate)

Visible generic-alert reveals only that some Circle activity may exist and uses app-bundled localization keys. Silent background-wakeup reveals the same generic event and may be throttled or dropped. Both have a one-hour platform hint lifetime, but APNs may deliver late; neither is an event receipt or ordered signal. Fixed app-wide per-mode collapse groups deliberately reveal only that the same application audience has activity; no Circle-specific collapse identifiers, thread, topic, count, deep link or data payload. A collapsed, lost or duplicated hint cannot corrupt Core because the client always reconciles via Pull. Notification permissions, Android channels, iOS background modes, power management and native services are outside Delivery Service control. Never elevate to high priority to compensate for best-effort semantics. Native adapters use only pinned app audience configuration and static localized text; compromised app bundle/platform or live Delivery Service may observe activity. No metadata anonymity or immediate-delivery claim.

## 15. OI-09 qualification evidence

A green design CI does not establish a deployed Delivery Service's security. A forged, stale or partial report, a permissive mock, unchecked advertised feature, omitted mandatory case or reused fixture credential can produce misleading evidence. Keep model/synthetic/Delivery Service/client evidence distinct. The runner binds the catalogue, harness source and fixtures, retains explicit missing cases, refuses automatic certification, and performs only bounded explicit sandbox probes with fresh synthetic identities and no redirects. Live diagnostics contain no request/response body, private key, signature or token. An independently reviewed build/configuration binding, underlying evidence and actual Delivery Service/device/restore execution are required. No test hooks in public production endpoints.

## 16. OI-10 Circle MLS client profile

The Delivery Service is not a trusted source of MLS sender identity or local group state. Verify authenticated MLS sender, pinned roster and exact transport binding in MLS authenticated_data. This field and MLS framing headers are visible; no content or global identity is added. A conforming common order resolves competing Commits; a malicious equivocating Delivery Service can fork or withhold and cannot be made consistent by a local policy. Strict current-epoch processing explicitly records stale items as unverified, not delivered, blocks at the prior durable cursor and stops new sends (CP-MLS-001 §5); a gap or unresolved current-epoch validation failure blocks progress. A malicious participant can deny service. Do not retain previous/forked secrets beyond safe transition, reuse burned generations, restore old live state or claim compromise recovery after signing-key exposure. Local plaintext history remains separate from operational secrets. No automatic rejoin or MLS removal on transport closure. Real engine, device, persistence and independent security evidence are mandatory.

## 17. Recovery and receipt boundaries

Historical images can resurrect authorization, nonces, quota, terminal state or expired payload. Historical production restore and same-Circle reconstruction are not admitted. Qualify platform-current state, storage/output boundaries, restore/admin access, compatible rollout and time. Known or suspected rollback or uncertainty isolates affected scope under CP-BR-001; do not synthesize closure, reissue a held CircleID or serve an older image. A silent rollback of the entire trusted platform/administration domain may revive old Delivery Service authorization and is not independently detectable in this V1 fault model. Native durability is not protection against a malicious Delivery Service. If irrecoverable, use fresh explicit formation (distinct origin on namespace loss), no automatic old state transfer or remote deletion claim. Physical deletion is distinct from logical expiry and must be truthfully disclosed. An HTTP receipt, Fetch, local cursor or native acceptance is not evidence that a remote endpoint integrated content, or a human read/agreed. Do not persist shared acknowledgement state or inspect opaque application acknowledgements.

## 18. Consolidation review (informative)

The open architecture review findings (AC-F001–AC-F014, section "Open architecture review findings" of [OPEN-ISSUES.md](../spec/OPEN-ISSUES.md)) cover custom-signature HTTP caching, authentication challenge semantics, proof/denial ordering, rotation-key continuity, native Push limitations and MLS availability trade-offs. Their design questions are decided; the evidence listed there is missing. These observations are not an independent security approval or new normative policy.

## 19. AC-02 HTTP security candidate

Explicit no-store plus controlled cache bypass, private fixed CirclePost-Signature challenge, uniform unknown/unverifiable proof, bounded canonical raw routing and two serialized eligibility/time rechecks. Cache control is not erasure; timing indistinguishability requires real qualification. Generic errors do not establish terminal state. Authorize and execute on one verifier view, the request representation observed at the Delivery Service's verification point, with no separate ingress gateway; never trust untrusted forwarding headers or historical proof as authority. Operator-configured rewriting on CirclePost hosts is a deployment fault, not a protocol path.

## 20. AC-03 conditional append and key continuity

Immutable signed predecessor plus authenticated MLS position prevents conforming stale sends under the common nonregressing log; no epoch parsing by Delivery Service. No automatic retransformation on uncertainty, no previous epoch cache, consumed generation never restored. Local pending application data is protected and separate from attempts; loss/gap/closure and malicious equivocation remain limitations. Head contention trades throughput/availability for deterministic position. Circle-local canonical public-key uniqueness across all authorization records, strict crypto-library validation and immutable key identity; no global key correlation. Actual MLS engines, durable state, runtime transactions, point-validation and independent review remain NOT_RUN.

## 21. AC-04 operational and native candidate

CirclePost relies on a qualified native current-state transaction and execution/output boundary under the explicit CP-BR-001 trusted-platform fault model; there is no independent per-operation Authority contract. Known uncertainty fails closed; no production historical PITR or automatic historical recovery. Push is isolated, volatile, direct APNs or registered FID only, conservative same-generation/time invalidation, no vendor response leak or automatic retry. Platform callbacks can be missing, coalesced or late; bounded local Pull scheduler and no live-state backup migration. Core independence from optional-only Push; not independence from required current state/time/execution. Actual runtime, privileges, obsolete execution, vendor/device and local backup evidence remain open.

## 22. AC-05 wire and evidence candidate

Bounded exact UInt64 sequence domain with reserved floor, canonical representable UTC seconds, duplicate-rejecting strict UTF-8 JSON, stream and response limits prevent ambiguous conversion/parse amplification. Strict discovery edition and feature contract; no automatic fallback. Separate signed executor/reviewer evidence, out-of-band trust roots and hash-bound artifacts, all scoped cells, no design promotion or automatic certification. Actual parser, semantic evidence, independence and deployment remain gates.

## 23. CIR-F03B-1 exact admission boundaries

Canonical transport encoding alone is insufficient to identify a cryptographic public key. Reject nonminimal/high-bit X25519 public encodings before identity pin/hash/hint and reject low-order or all-zero DH via qualified libraries. Require canonical valid prime-order nonidentity Ed25519 public points, separate initial roles and strict formation R/S verification under CP-FP-001 §2.3. These application-layer constraints do not alter RFC primitives or authorize Delivery Service MLS parsing. Exact whole-message KeyPackage/Welcome, verified TLS GroupContext and raw authenticator bind actual verified state, never a partial parser or synthetic digest. Formation timestamps have no future tolerance independent of HTTP proof created tolerance; strict first F/E and terminal proof/nonce representability prevent ambiguous deadline admission or shortening. The E+601 guard is not an active membership timeout. Input-key equivalence/independent custody, actual native and HPKE/MLS engine, lifecycle races, collusion and independent security review remain open; no security certification from primitive witnesses.

## 24. CIR-F03B-2 formation state and progress boundaries

A provisional pairing key has no protocol abort authority. A valid bound-signer advisory can stop only the unfinished local attempt and cannot establish Delivery Service closure or trigger automatic Leave. Immutable scope, strict timestamps and phase-specific context rules govern delayed stops. Preserve monotone exposure and stop facts, original request bytes and protected minimal reconciliation credentials when remote outcome is uncertain; a terminal pending receipt deadline cannot expire active membership. Bounded exact activation retries use fresh HTTP proofs and unchanged privacy denials; no status endpoint or account recovery. One KeyPackage offer and selection lock per attempt conserves one-use state at the cost of restart on expiry or uncertainty. Exact cached retries do not repeat engine/state mutation or renew deadlines. No guarantee of liveness under partition, coordinator loss, exhausted retry/replay budgets or clock failure; actual crash/rollback/native/security evidence remains required.

## 25. CIR-F03B-3 readiness assurance, native UX and recovery exclusions

The preferred MLS-Exporter (RFC 9420 §8.5) gives epoch-bound group-derived evidence: every actual member of that epoch can derive the expected per-MemberID context value. This MUST NOT be claimed as exclusive signer possession or human identity, and collusion with a stolen formation signing key can defeat the apparent combined proof. Conforming honest endpoints require actual verified epoch-1 membership/context, independent pinned Ed25519 signer, same exact I/R/slot, full unique n-member ready set, nonrollback single context, and later matching active CirclePost state and their own exposed confirmation before any ordinary payload. Malicious initiator identity substitution, shared exporter leakage, signer compromise, alternate group forks, Delivery Service equivocation, offline partitions, current-state rollback and unqualified recovery remain review threats. The purpose-limited derived witness stays in recipient-bound OOB transport/local protected evidence, never CirclePost/logs/UI/analytics; raw MLS secret and epochAuthenticator are private. MLS exporter label uniqueness/registration under RFC 9420 §17.8 and genuine independent engine/native tests are gates, not achieved signoff.

No new CirclePost mailbox, background delivery guarantee or wire batch contract follows from the native UX goal. At n=8 there are 7 human direct pairings and 112 logical encrypted one-recipient transfers under the existing contract; a user must not be required to manually forward each separately. Product measurements and possible separately reviewed batching are open. Lost or replaced device and multi-device expansion do not authorize restoration of old MemberID/MLS state; CFW13 remains blocked by CR-02. Local owner-controlled document history is not proof of cryptographic membership. This review is not an independent security audit or native UX qualification.

## CDA-E03/E04 additions (draft.21)

- **service-assigned CircleIDs.** The Delivery Service generates every CircleID; clients never propose one. Non-reuse rests on 128-bit randomness, so no permanent ID records exist. A malicious Delivery Service that assigns different CircleIDs to different Members of one formation is detected at the first MLS log message through the authenticated_data binding (CP-MLS-001); it gains no ability to read or forge.
- **Formation hijack by a known FormationID.** Anyone who learns a live FormationID (QR/code observer, Member) can provision it first; the honest creator then sees a conflict and must start a fresh formation. This availability attack is not mitigated.
- **Circle-creation abuse.** Without CP-CA-001, an anonymous caller can fill maxLiveCircles for the 24-hour pending window. CP-CA-001 bounds this with unlinkable single-use admission tokens issued against platform attestation or operator enrollment tokens and a newCirclesPerHour window. Attestation proves a genuine app on genuine hardware, not a per-device bound; enrollment tokens can be passed on.
