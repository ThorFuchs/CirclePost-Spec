# CirclePost Delivery Service Conformance Catalogue

**Evidence note:** case IDs and method labels are stable. Actual cases are NOT_RUN; no case is certified by this catalogue. CP-CF-001 §6.1 and the manifest fields `subject` and `push` define which cases apply to which review.

**Consolidated baseline 0.1.0-draft.23 — every actual case NOT_RUN for this edition.**

A Delivery Service claiming CirclePost Core conformance MUST pass every mandatory Core test. Push tests are additional and OPTIONAL. Tests are behavioral: a successful HTTP response alone is not sufficient.

## Core discovery and lifecycle

| ID | Test | Expected result |
|---|---|---|
| CP-G001 | Public capability discovery | Public no-auth discovery; exact successor edition and mandatory Core set, singleton formationProfiles, maxMembers=8 and scoped optional declarations; old edition/profile rejected |
| CP-G002 | Core feature declaration | Every mandatory feature is implemented; no false capability advertisement |
| CP-G003 | Provision Circle | Pending Circle and exact roster commitment persisted |
| CP-G004 | Identical provisioning retry | Same formation returns the same service-assigned CircleID; no duplicate |
| CP-G005 | Same FormationID, different provisioning body | 409 conflict |
| CP-G006 | Activation confirmations | Circle remains pending until every roster Member confirms identical commitment |
| CP-G007 | Mismatched roster commitment | Activation rejected |
| CP-G008 | Fixed roster | No post-activation add/remove operation is exposed |

## Authorization and isolation

| ID | Test | Expected result |
|---|---|---|
| CP-G009 | Missing authorization | 401 |
| CP-A001 | Circle-local authorization key | Each Member has a dedicated Ed25519 HTTP authorization key pair for each Circle membership |
| CP-A002 | Key lookup scope | Verification key resolves only by CircleID (formation routes: resolved from the current FormationID record), MemberID and keyID; no global key directory is queried |
| CP-A003 | Private-key custody | Private key is never transmitted to or stored by the Delivery Service |
| CP-A004 | Algorithm pinning | Only Ed25519 is accepted; the RFC 9421 alg parameter and algorithm substitution are rejected |
| CP-A005 | MLS key separation | CirclePost HTTP authorization key is distinct from the MLS credential signing key |
| CP-A006 | Signature entry parsing | Exactly one Signature-Input and one Signature dictionary member with matching labels; tag=circlepost-v1 |
| CP-A007 | Signature component order | Exact CP-AP-001 component order accepted; missing, extra or reordered components rejected |
| CP-A008 | Content digest validation | Delivery Service recomputes RFC 9530 SHA-256 Content-Digest over exact received content bytes |
| CP-A009 | Bodyless request profile | No Content-Digest or Content-Type is required or accepted for a bodyless CirclePost operation |
| CP-A010 | Signature time boundary | Created age <=300s, future tolerance <=60s, expiry strict, lifetime and remaining validity <=300s |
| CP-A011 | KeyID and nonce encoding | Both are canonical unpadded base64url encodings of exactly 16 random octets (22 characters) |
| CP-A012 | Nonce replay | Previously accepted nonce in the same Circle/Member/key scope is rejected |
| CP-A013 | Concurrent nonce race | Two concurrent requests using the same nonce yield at most one accepted request |
| CP-A014 | Idempotent signed retry | Same MessageID, exact bytes and immutable predecessor with a fresh nonce returns original receipt without duplicate append |
| CP-A015 | Bootstrap proof of possession | Initial provision request verifies against the creator public key included in its submitted roster |
| CP-A016 | Pending initial key scope | Initial pending key can authenticate only its CP-FP-001 permitted provisioning/retry, activation or abort |
| CP-A017 | Rotation registration | Current active key registers a new public key; old key remains active and new key is pending |
| CP-A018 | Rotation idempotency | After proof admission and current eligibility, valid canonical key material: exact still-pending same new keyID/public bytes returns original pending rotation; other reused ID or public bytes returns 409. Invalid public-key encoding or point with a reused ID returns 422 before conflict diagnostics |
| CP-A019 | Pending-key restriction | Pending replacement key can sign only its own rotation confirmation |
| CP-A020 | Rotation confirmation | New key proves possession; Delivery Service atomically activates new and retires old |
| CP-A021 | Rotation expiry | At 3600s pending key expires; old key remains active. Exact retained expired-key confirmation is a fresh admitted error-only 410; expired ID and material cannot be reused, eligible new rotation requires fresh never-used ID and independent qualified key pair |
| CP-A022 | Old-key retirement | Old key is rejected for all operations after successful confirmation |
| CP-A023 | Lost-key recovery | Delivery Service offers no account/admin reset, same-MemberID lost-phone reattachment or server-owned secret recovery; old private key missing requires a fresh formation (service-assigned CircleID) and MLS group and direct trust unless an already authorized, durably committed Phase 1 has a securely retained exact pending replacement credential eligible for existing Phase 2 before its original strict expiry while active under CP-KL-001; no new registration, credential transfer, deadline extension or privilege restoration, never automatic old Circle closure, roster/log copy or history decryption. CR-02 device-replacement product capability separately gated and CFW13 BLOCKED. |
| CP-A024 | KeyID non-reuse | Never reuse keyID in membership or canonical public key anywhere in Circle lifetime records |
| CP-A025 | Member leave | All authorization keys for the departed Member are revoked |
| CP-G010 | Invalid/replayed request proof | Rejected |
| CP-G011 | Unknown MemberID | No Circle access |
| CP-G012 | Member from Circle A accesses Circle B | Denied without leaking protected metadata |
| CP-G013 | CircleID without credential | No access |
| CP-G014 | Credential scope | Credential from one Circle cannot authorize another |

## Append and log

| ID | Test | Expected result |
|---|---|---|
| CP-G015 | Append valid opaque bytes | Exact opaque bytes and expected predecessor conserved at durable acceptance; sequence is predecessor plus one |
| CP-G016 | Append receipt | Correct MessageID, sequence=atHead+1 and payload digest |
| CP-G017 | Identical append retry | Original receipt for exact ID/bytes/predecessor; no duplicate after head advances |
| CP-G018 | Same MessageID, different bytes | 409 conflict for retained ID reused with different bytes or predecessor |
| CP-G019 | Concurrent appends | Unique monotonically increasing bounded exact sequence, no wrap; same-predecessor contenders cannot both append |
| CP-G020 | Delivery Service byte preservation | Stored bytes equal submitted bytes |
| CP-G021 | Delivery Service opacity | No MLS decryption or semantic parsing |
| CP-G022 | Append to pending Circle | Rejected |
| CP-G023 | Append to closed Circle | Rejected |

## Fetch and retention

| ID | Test | Expected result |
|---|---|---|
| CP-G024 | Initial cursor 0 | Returns retained messages from sequence 1 |
| CP-G025 | Exclusive cursor | `after=N` returns only sequence greater than N |
| CP-G026 | Repeated fetch | Non-destructive; retained entries remain available |
| CP-G027 | Concurrent append during pagination | Stable page snapshot and correct headAtRead |
| CP-G028 | Empty log | head=0, retentionFloor=1 |
| CP-G029 | Cursor exactly before retention floor | First retained entry can be fetched |
| CP-G030 | Cursor with missing range | 410 and explicit floor/head |
| CP-G031 | Cursor ahead of head | 400 |
| CP-G032 | Sequence values above 2^53 | Exact decimal-string preservation |
| CP-G033 | Retention guarantee | Delivery Service honors stable advertised R with matching retention fields, 86460 < R <= 7776000, no normal early expiry or uptime guarantee |
| CP-G034 | Retention does not renumber | Sequence gaps remain explicit |

### CP-RT-001 retention-specific witnesses

| ID | Test | Expected result |
|---|---|---|
| CP-R001 | Discovery | Exact stable time-based R; minimum/maximum/limits/Head agree, 86460 < R <= 7776000; no capacity-based/longer archive claim; incompatible offers use distinct origin |
| CP-R002 | Per-message boundary | Visible through expiry-1 second, unavailable at expiry; no reset on read, retry, closure or later departure |
| CP-R003 | Prefix purge | Serialized delete/floor advancement; exact sequence ordering beyond 2^53; no holes or head reuse |
| CP-R004 | Cursor boundary | Floor-1 allowed; older cursor explicit 410; ahead explicit 400; empty historical log floor=head+1 |
| CP-R005 | Dedup after purge | Retained exact ID/bytes/predecessor retry returns original receipt; conflicting bytes/predecessor 409; absent expired MessageID 410, no new append |
| CP-R006 | Fresh ID admission | Canonical timestamp/random encoding; strict 24h past window, <=60s future skew; R > 86460 prevents purged ID readmission; retry fresh signature and identical ID/bytes/predecessor; no indefinite per-message tombstones |
| CP-R007 | Clock and races | Trustworthy nondecreasing observed time; fail closed on uncertainty/rollback or noncontiguous storage; atomic append/read/purge |
| CP-R008 | Last departure and closed retirement | No accelerated content deletion; closed ordinary access ends at closedAt+R; earned receipt/nonce grace honored; no tombstone after retirement; no resurrection; a retired CircleID is never reissued while any record holds it |
| CP-R009 | Local ownership | No message delete/recall/archive/restore/successor API; no server-side projection or cursor storage; local durable integration before cursor advance |
| CP-R010 | Quotas and maintenance | Reject before acceptance if guarantee cannot be met; no quota-driven early purge; overdue logical expiry unavailable before serving; no physical-erasure claim |
| CP-R011 | Restart and known incident | Qualified ordinary restart preserves expiry and authorization; known/suspected historical state cannot serve; no historical production restore; residual copies disclosed, silent whole-domain rollback explicitly excluded |

Policy and independent SQLite witnesses are not production clock, backup or authenticated Delivery Service qualification.

## Mandatory V1 bootstrap exclusion (CDA-D03 candidate)

CP-W001 through CP-W005 and CP-B011 are retired identifiers and are not reused; the following negative witnesses apply to this candidate.

| ID | Test | Expected result |
|---|---|---|
| CP-W006 | Negative capability marker | `welcomeDelivery` is exactly {"supported":false}; neither feature list advertises welcome-delivery; reject contradictory discovery in clients |
| CP-W007 | Unassigned Welcome route | GET, POST and other methods return identical generic 404 for absent, pending, active and closed Circle IDs, with absent, invalid or otherwise valid credentials; no Circle or key lookup |
| CP-W008 | No bootstrap side effects | Old route and aliases cannot allocate storage, consume nonces, mutate log/head, persist payload, disclose membership or dispatch Push; no Welcome table, mailbox or cursor |
| CP-W009 | No client fallback | Formation failure/expiry cannot fall back to CirclePost; no KeyPackage, Welcome or initial Commit sent by conforming clients through Append or Push; retain actual MLS/QR validation and fresh-attempt rules |
| CP-W010 | Delivery Service opacity | Delivery Service does not claim to detect the type of arbitrary opaque MLS bytes in ordinary active-circle Append; no parsing or decryption added |

Schema/fixture checks and scaffold route-negative witnesses are not a substitute for Delivery Service state/concurrency tests or actual client MLS interoperability. CP-W006–W010 are mandatory behavioral gates if CDA-D03 is accepted.

## CP-RL-001 resource-limit witnesses

| ID | Test | Expected result |
|---|---|---|
| CP-Q001 | Discovery and input bounds | Eleven fixed limits including maxMembers=8; six configured fields satisfy bounds and relationships; canonical rosters 2..8 and reject 1/9 after applicable proof checks; stable origin and finite namespace ceilings, no occupancy, bounded ingress before allocation |
| CP-Q002 | Message and Fetch bounds | Empty/malformed rejected; 65536 bytes accepted, one byte over rejected; longest contiguous page within both row and raw-byte caps; no skip or silent truncation |
| CP-Q003 | Request lanes | Configured independent UTC-minute per-Member D/C counters; rotation does not reset; replay rejects before charge; admitted nonce and counter commit together |
| CP-Q004 | Retry and failure accounting | Fresh admitted retry counts one request, never a new message or new daily allowance; mutation rollback preserves admitted proof but not new-message charge |
| CP-Q005 | Daily append budget | Configured A genuinely new commits per Member per UTC day; no sharing of budgets across Members/Circles; reset only at next UTC day |
| CP-Q006 | Storage admission | Configured raw payload and row caps; atomic exact admission after logical prefix expiry; logical denial 429 with Retry-After; no early deletion, no receipt for rejected append; known physical/continuity failure 503 takes precedence |
| CP-Q007 | Concurrent quota race | Last capacity/allowance slot cannot be oversubscribed; both serial orders coherent; read/expiry snapshots agree |
| CP-Q008 | Lifecycle isolation | Data flood does not consume another Member's or own control lane; leave/retry remains subject to independent proof rate and valid receipt window |
| CP-Q009 | Metadata bounds | 64 lifetime key records per Member (512 for eight); optional one Push subscription per Member; <=8*6*(D+C) required live nonces under specified proof/rate assumptions with checked finite qualified bound; terminal proof through E+300 inclusive and admitted nonce through expires<=E+600; no reuse/eviction; preserve idempotent update/delete |
| CP-Q010 | Namespace admission and service-generated CircleID | One live slot and one service-generated CSPRNG CircleID once after verified provisioning; client never supplies a CircleID; no unknown allocations; preserve uncertain custody; no full empty payload reservation mandate; qualified capacity/headroom and per-Append accounting; closed/terminal proof grace keeps custody; retire releases live slot and all ID records |
| CP-Q011 | Overload and non-disclosure | Delivery Service-wide capacity failure 503, no occupancy disclosure, no account/global identity or cross-Circle correlation quota, no claim of abuse immunity |
| CP-Q012 | Physical qualification | Measure actual configured eight-Member envelope, CPU, bandwidth, admission/accounting, alarms, ordinary restart, residual copies and infrastructure protection; model not Delivery Service proof |

Design policy/SQLite quota witnesses do not qualify a distributed reservation coordinator, physical storage budgets or actual request dispatch.

## Leave and closure

| ID | Test | Expected result |
|---|---|---|
| CP-G035 | Member leaves | Member authorization revoked; Circle closed under fixed-roster profile |
| CP-G036 | Remaining Member fetch | Retained history and frozen head remain readable with current active key, subject to retention |
| CP-G037 | Append after leave | Rejected |
| CP-G038 | Leaver cannot fetch after revocation | Denied |
| CP-G039 | Local copies | Delivery Service makes no claim to erase already received data |

### CP-CL-001 closure-specific witnesses

| ID | Test | Expected result |
|---|---|---|
| CP-L001 | Bodyless self-Leave | Only current active key can initiate; exact signed target and Member scope; pending formation uses abort |
| CP-L002 | Atomic first closure | Freeze original head/time, revoke all departing keys, cancel all pending rotations, revoke their replacement keys, delete all Circle Push subscriptions and persist one receipt in one transaction |
| CP-L003 | Append/Leave race | Append-before-Leave included in frozen head; Leave-before-Append denies even identical Append retry; no sequence after final head |
| CP-L004 | Two Leaves | First freezes head/time; second only departs itself; no overwrite of closure facts; last departure leaves no operational keys |
| CP-L005 | Read and retirement matrix | Remaining current key: Head/Fetch/own Leave only; retired/revoked/departed keys denied; no rejoin or rotation success |
| CP-L006 | Lost response | Client without a receipt repeats Leave without assuming a deadline or departure; fresh exact departing-key proof returns immutable own receipt strictly before departure+86400; no lookup/read/write privileges; wrong key, member, Circle, method, nonce replay and expiry denied |
| CP-L007 | Rotation/Leave race | Rotation first: new key required for Leave; closure first: pending replacement revoked/cancelled; no post-close rotation success |
| CP-L008 | Read/closure race | Read snapshot and authorization linearize together; in-flight pre-departure response may arrive later; no new departing read snapshot |
| CP-L009 | Retention and closure | Floor can advance but head/time cannot; gaps explicit; no reset of accepted retention promise |
| CP-L010 | Push suppression | All subscriptions removed, no new dispatch authorization after closure; previously authorized/in-flight native Push may arrive |
| CP-L011 | Crash/rollback | Fault injection at each closure mutation rolls back state, departure, keys, rotations, subscriptions and receipt; nonce remains consumed if accepted |
| CP-L012 | Terminal client state | Closed is sticky across stale active responses; leave receipt is persistence only; no automatic successor/history copy |

Design policy/SQL witnesses are not a live authenticated deployment qualification.

## CP-PUSH (optional)

| ID | Test | Expected result |
|---|---|---|
| CP-P001 | Delivery Service without Push | Fully Core-conformant; Push capability false/absent |
| CP-P002 | Push registration | Requires Circle Member authorization |
| CP-P003 | Circle scoping | Subscription cannot be used to authorize another Circle |
| CP-P004 | Token rotation | Same subscription ID updates token |
| CP-P005 | Unregister | Idempotent removal |
| CP-P006 | Generic payload | No CircleID, MemberID, MessageID, sender, content or MLS bytes |
| CP-P007 | Push coalescing | Permitted; no correctness impact |
| CP-P008 | Push failure | Does not affect append or persistence |
| CP-P009 | Push accepted by APNs/FCM | Not represented as device receipt or human read |
| CP-P010 | Push permission denied | Pull remains fully functional |
| CP-P011 | Stale native token | Only qualified typed invalidation candidate, same current generation and APNs comparable registration time may delete; ambiguous error preserves row |
| CP-P012 | Metadata review | Token and subscription metadata protected and minimized |
| CP-P013 | Mode discovery | Exactly the advertised modes/platform combinations; mode is bound to the subscription generation and protected-token AAD |
| CP-P014 | Generic alert privacy | Only app-localized generic title/body keys and fixed event; no Circle, Member, Message, cursor, count, sender, image, sound, badge, action or deep link |
| CP-P015 | Background wake-up privacy | Silent/data-only payload; no alert, sound, badge or notification; only fixed circlepost.activity event |
| CP-P016 | APNs mapping | Alert/background push type matches mode; priority 5, fixed topic, one-hour expiration, fixed mode-specific collapse ID |
| CP-P017 | FCM mapping | Stable HTTP v1 message.fid, registered FID only; Android normal priority, TTL 3600s; localized alert/fixed tag or silent data-only collapse key; no legacy target |
| CP-P018 | Coalescing isolation | Fixed app-wide mode-specific identifiers across Circles; distinct mappings do not guarantee separate native offline storage or delivery; no cross-Circle token index |
| CP-P019 | Foreground and tap behavior | Foreground presentation is app-controlled; generic alert opens normal app launch, then authenticated Pull; no per-Circle deep link |
| CP-P020 | Permission and capability | Denied notification permission, disabled background mode or absent Push never affects Core; capability does not overstate mode support |
| CP-P021 | Delayed/duplicate/reordered hints | No ordering, delivery or count assumption; duplicate/stale hint causes harmless Pull; missing hints reconciled on launch/foreground |
| CP-P022 | Expiration | Delivery Service sends one-hour APNs expiration / FCM TTL; late platform delivery remains harmless and is not a receipt |
| CP-P023 | Android stable API | V1 does not rely on pre-GA AndroidConfigV2; no HIGH priority or time-critical lane |
| CP-P024 | User-visible settings | Static app localization keys and low-importance Android channel; no server-controlled sound, badge, category or per-Circle presentation |


### CP-PT-001 Push token protection witnesses (optional Push conformance)

| ID | Test | Expected result |
|---|---|---|
| CP-T001 | Discovery and registration | Positive Push advertises both circlepost-push-token-v1 and circlepost-native-target-v1; canonical subscription ID and exact token bounds; no token echo or read API |
| CP-T002 | Authenticated encryption | Independent HKDF-SHA-256/AES-256-GCM witness; fixed 4159-byte envelope, fresh random salt and IV, exact UTF-8 round trip |
| CP-T003 | Scope binding | Alter origin, Circle, Member, subscription, generation, platform, mode, audience or key version: reject; corrupt/truncated envelope fails closed |
| CP-T004 | Equality and length leakage | Equal tokens in same/different scopes and unequal token lengths yield distinct same-sized protected records; no deterministic token index |
| CP-T005 | Root key custody and rotation | Current-only writes, bounded decrypt-only predecessor, unknown key rejection, fresh-salt rewrap preserves generation, no key material in stored rows |
| CP-T006 | Generation and stale callbacks | Every PUT creates new generation; CAS rewrap cannot overwrite newer PUT/delete/closure; stale invalid response cannot delete new generation |
| CP-T007 | Dispatch boundary | Narrow native input token/mode/fixed event only; pinned audience, no Circle context/root or raw Delivery Service response; typed invalidation candidate only |
| CP-T008 | Lifecycle and isolation | Closure/unregister/replace prevents new dispatch admission for old generation; in-flight native event may arrive; no durable plaintext queue or append rollback |
| CP-T009 | Token failure and compromise | Only definitive current-generation and APNs timestamp-qualified invalidation deletes; transient/ambiguous error preserves; compromised root disabled/purged; Pull works |
| CP-T010 | Native qualification | Real secret isolation, log redaction, APNs/FCM credentials, static audience, platform error classification, rotation/restore and device behavior qualified before advertising Push |

Crypto, policy and SQLite witnesses alone do not qualify production secrets, adapters or native notification modes.

## Evidence record

Every run SHOULD record:
- Delivery Service name and build;
- CirclePost draft/version;
- test harness version;
- environment and configuration;
- exact fixture hashes;
- test result and logs;
- any skipped test with reason.

No test in this catalogue has been executed by the presence of this document. The canonical case inventory and evidence requirements are synchronized with [manifest.json](manifest.json). [CP-CF-001](../spec/profiles/CP-CF-001-provider-conformance.md) defines the executable runner, strict separation of design evidence from Delivery Service cases, and independent qualification procedure.

## OI-02 formation candidate witnesses

Delivery Service gates (not run against a live Delivery Service):

| ID | Test | Expected result |
|---|---|---|
| CP-F001 | Canonical descriptor and hash | Recompute outer commitment over exact sorted 2..8-member technical projection, origin and successor profile/formation scope; reject malformed/noncanonical JSON; no private formation transcript required; check descriptor exact F/E and horizon under FP §6.1 independently of HTTP signature time |
| CP-F002 | Duplicate or reordered entries | Reject roster duplicates, duplicate public keys, missing creator, wrong ordering or cardinality outside 2..8 |
| CP-F003 | Bootstrap scope | Creator signature, path, body and origin match; noncreator/self-substituted existing key rejected |
| CP-F004 | Immutable provisioning retry | Identical canonical body returns current status with fresh proof; lost creator provision reply is recovered only by exact retry, no time/count reset, no fresh provision after E |
| CP-F005 | Fresh proof | Replayed nonce rejected; fresh-signature retry safe; early unknown-proof noncreator activation stays generic and nondisclosing; no new proof class, no fallback to body key |
| CP-F006 | Distinct confirmations | Duplicate activation does not inflate distinct-member count; wrong formation or commitment rejected; exact valid pending/active observations satisfy pinned E, scope and count invariants |
| CP-F007 | Unanimous atomic activation | Final distinct confirmation, all initial keys and active state change atomically; crash/concurrency witnesses for final-confirm versus abort/expiry; no new activation at E; lost response does not imply nonacceptance |
| CP-F008 | Pending gate | No ordinary log, Push, rotation or leave; no Welcome access in any lifecycle state |
| CP-F009 | Abort/expiry | First valid terminal transition wins; pending expires at E; serialized abort versus final confirmation; no revival; a later provision of a retired FormationID creates an unrelated Circle with a new CircleID; matching active-only abort error is not a new closure |
| CP-F010 | Terminal retry | Only matching historical proof receives scoped receipt/error; never restores access; exact previously exposed active retry after E remains subject to current initial-key eligibility; generic denial is not terminal evidence |
| CP-F011 | Deadline | Strict serialized first/pending admission and expiry: E−F=86400, F<=Delivery Service now<E, representable E+601; reject future F or unequal window before allocation, valid elapsed interval terminal expiry; HTTP signature skew independent; exact active retry after E, inclusive E+300 historical terminal proof and nonce retention through its own expiry; no sliding deadline or reservation during human formation |
| CP-F012 | Malicious metadata | No Delivery Service response may override local pinned intended agreement, qualified bindings, actual MLS and readiness; exact correlated status/outcome, no older-response regression, generic 401/404 not nonexistence; Delivery Service never receives private MLS/human transcript |

Client/MLS gates (NOT_RUN until real native and MLS qualification):

| ID | Test | Expected result |
|---|---|---|
| CP-F101 | Direct QR verification | Direct initiator-to-each-invitee mutual physical QR and authenticated challenge-response, pinned canonical raw keys, strict formation Ed25519 verification, cross-role and roster key uniqueness, explicit intended-roster acceptance and initiator-attested remote identity binding; reject X25519 high-bit/nonminimal/low-order inputs and all-zero DH, forwarded trust, role substitution and short-code-only acceptance; no mandatory all-peer scans |
| CP-F102 | Invitation scope | Reject stale or superseded invitation/session, substituted origin/ID/profile/version/suite, altered intended agreement or conflicting binding; exact H/HE/F/E, monotonic pair and nested time predicates, no future tolerance; durable unbound-only reissue, no reassignment after binding, lost attestation via exact retry or historical B; prebinding decline local only; fresh restart credentials |
| CP-F103 | Actual KeyPackage validation | Validate exact complete TLS MLSMessage mls_key_package (MLS 1.0), signature/lifetime/credential/leaf, exact full-message digest and single use; one signed revision-1 offer, no same-attempt renewal; reject bare/wrapped substitution, wrong type/version, truncation/trailing bytes, expired/reused package or changed selection |
| CP-F104 | Actual MLS Welcome and tree | All peers join actual epoch 1, same raw group_id, suite, roster and common exact complete TLS MLSMessage mls_welcome; reject wrong framing/type/version, trailing bytes, substituted Welcome/ratchet tree/GroupInfo/credential |
| CP-F105 | Epoch authenticator | On actual verified RFC 9420 epoch-1 state, locally derive MLS-Exporter with exact purpose label, per-claimed-MemberID F02A JCS Context and 32-byte result; verify the independent pinned Ed25519 original ready signature and exact I/R/slot/group context, one distinct signer for every bound MemberID and nonrollback one-context lock. No early application use before own confirmation and matching active CirclePost; reject wrong/missing/duplicate/context-fork/stop, and expressly do NOT claim signer-exclusive exporter possession, civil identity or unconditional global consensus. Independent crypto review mandatory. |
| CP-F106 | Crash and local abort | No resurrected attempt, reused KeyPackage or emitted application message before verified active; durable exposure flags, mutually exclusive safe-discard/retain conditions, sticky stop/terminal, uncertain active custody past E+300, explicit discard/Leave only; bound-only advisory authority and late-context safety halt; exact phase-advanced response retry and budget behavior |
| CP-F107 | Native interop | Actual Swift/Kotlin physical initiator-to-peer QR pairing, multi-day asynchronous formation and genuine MLS/state agreement in circles of 2/3/5/8 members; measure human QR scans and explicit consent separately from up to 112 logical encrypted transfers at n=8, native share/import automation, incomplete/out-of-order/declined/expired workflows, accessibility, stop/active provenance and no manual key synchronization. Preserve protected recipient/canonical/nonce semantics; no unreviewed carrier format, automatic Leave or new REST endpoint. |

The formation fixture validates canonical hashing and genuine HTTP signatures with synthetic MLS inputs, not these native/MLS or deployed-Delivery Service gates.

## OI-10 client MLS integration gates (CP-MLS-001)

These are client/MLS integration requirements, not additional Delivery Service HTTP behavior. All remain NOT_RUN until actual engine/native evidence exists.

| ID | Test | Expected result |
|---|---|---|
| CP-M001 | Version, suite and encoding | MLS 1.0 / suite 0x0001 only; exact one TLS-serialized MLSMessage; reject unsupported version/suite and trailing bytes |
| CP-M002 | Credential and signing-key continuity | Verified direct/initiator-attested BasicCredential raw stable MemberID and pinned canonical MLS signing key, canonical distinct CirclePost/MLS/formation signing public keys across all initial roles and Members, separate X25519 recipient admission/uniqueness; unchanged member identity and signature key across accepted epochs |
| CP-M003 | KeyPackage lifecycle | One fresh authenticated revision-1 KeyPackage offer per noncreator after F, exact complete MLSMessage, actual RFC validation, strict not_before<=now<not_after<=E and lifetime<=86400; no same-attempt renewal; complete selection lock and durable consume-intent, no reuse or second engine execution after abort/crash; common exact complete Welcome with embedded tree |
| CP-M004 | Authenticated transport binding | Verify MLS sender and exact authenticated_data binding to pinned origin, CircleID, MemberID, MessageID and predecessor=sequence-1; reject relabel, substitution or unverified sender metadata |
| CP-M005 | Private log message framing | One PrivateMessage, application or allowed Commit only, exact bytes and 65536-byte ceiling; full engine validation, no public handshake or bootstrap artifacts |
| CP-M006 | Self-update only | Post-formation empty-proposal Commit with populated UpdatePath and unchanged roster/signature keys/context extensions; no Add/Remove/PSK/reinit/external join or standalone proposals |
| CP-M007 | Competing epoch changes | One conditional successor-slot winner in common order; first fully verified admissible Commit applies; own staged Commit merges only on exact echo, loser discarded after verified peer slot evidence, no branch merge or rollback reuse |
| CP-M008 | Stale, future and missing log entries | No old-epoch secret cache; stale/future/invalid or missing entry blocks cursor and sends; preserve diagnostic and incomplete history without skipping |
| CP-M009 | Outbox and generation durability | Allocate MessageID and predecessor before protection; persist exact bytes, staged state and burned send ratchet before I/O; retry identical ID/bytes/predecessor with fresh HTTP proof; no silent replacement or generation reuse |
| CP-M010 | Atomic local integration | Crash/restart witnesses for engine state, cursor, local application effects, dispositions and outbox; local rollback uncertainty fails closed, no duplicate integration |
| CP-M011 | Ratchet limits and epoch erasure | Per-lane generation and sender/receiver forward-distance bounds including burned attempts, no skipped-key cache; old/forked secrets erased as soon as safe, no unqualified PCS or backup rollback claim |
| CP-M012 | Closure and loss recovery | Sticky terminal no-send state, ordered retained drain through finalHead, no MLS Remove/rejoin; erase operational secrets on drain/abandonment; successor requires fresh formation |
| CP-M013 | Independent engine and native interoperability | Independently reviewed RFC 9420 vectors and genuine Swift/Kotlin mixed-engine or independently driven interoperability at n=2/3/5/8, including exact GroupContext, epoch authenticator and actual MLS-Exporter label/context/length. Compare original complete signer credentials/readiness, shared-group derivability versus individual Ed25519 signature, group fork/collusion limitations, crash and persistence evidence. No synthetic exporter/HMAC model promotion. |

The ordered-state policy witness and synthetic fixture are not an MLS implementation or cryptographic/interop qualification.

## OI-12 backup/recovery and OI-13 receipt-boundary gates

These are mandatory Core candidate requirements, including conditional Push recovery and joint client evidence where applicable. All require actual implementation evidence; model and scaffold witnesses alone do not qualify a Delivery Service.

| ID | Test | Expected result |
|---|---|---|
| CP-B001 | Logical versus physical deletion | Exact configured R logical expiry; documented residual storage, PITR restrictions, backups, logs, keys and verified limitations; no physical-erasure claim without evidence |
| CP-B002 | Current execution boundary | Qualified current platform state and enforceable storage/output execution boundary before private service; no new stale writer, read or dispatch effect after revocation; no historical image authority |
| CP-B003 | Qualified current state | Ordinary restart retains current committed state including lost acknowledgments; known or suspected older/unknown/partial image cannot serve; no historical recovery and explicit undetected whole-domain rollback limit |
| CP-B004 | Terminal state and keys | Within qualified current-state fault model no reopen or key resurrection after Leave/abort/expiry/rotation; original finalHead, closedAt and receipt deadlines preserved |
| CP-B005 | Replay and admission | Within qualified current-state fault model no lost required nonce, window counter, key budget, pending rotation or admission custody; no reset or early release; no historical production restore |
| CP-B006 | Log continuity | Qualified current state has no head/floor regression, duplicate sequence, payload substitution or missing accepted retained entry; original storedAt and exact suffix conserved; irrecoverable loss reported, no same-Circle reconstruction |
| CP-B007 | Trusted time and expiry | Re-establish trustworthy nondecreasing clock, apply configured R expiry and original terminal deadlines before any authorized snapshot; no stale receipt or content exposure |
| CP-B008 | Namespace continuity and CircleID generation | Live slots and current CircleID/FormationID records survive normal restart; CircleID generation never repeats a held ID; uncertain ledger blocks provisioning; unknown custody not free capacity; irrecoverable namespace loss stops old origin and requires distinct fresh origin |
| CP-B009 | Push incident handling | No new stale dispatch/queue or disabled root revival; no old subscription import after irrecoverable incident, fresh authorized registration in fresh Circle; Core independent of optional-only failures |
| CP-B010 | Fail-closed incident handling | Known or suspected current-state/clock uncertainty, corruption or unqualified stale execution denies affected scope; unknown scope stops namespace; no fabricated closure, loss or receipt, no timeout override |
| CP-B012 | Independent evidence | Exact build/configuration, qualified fault model, current state, execution, clock, fault and race evidence, documented residual retention and incident procedure; no model promotion |
| CP-E001 | No receipt capability | No endpoint delivery/read/processing receipt feature or resource in V1; no new receipt capability marker; existing append and leave receipts unchanged |
| CP-E002 | Unassigned receipt paths | Reserved negative receipt/acknowledgement/cursor path families return generic 404 regardless of method, credential and Circle state; no lookup or mutation |
| CP-E003 | Local cursor only | Fetch is non-destructive; no persisted per-recipient cursor, acknowledgement, read marker or receipt-triggered purge |
| CP-E004 | Receipt evidence boundary | AppendReceipt attests committed Delivery Service persistence; LeaveReceipt attests departure; native Push acceptance and Fetch do not attest endpoint durable processing or human action |
| CP-E005 | Opaque application acknowledgement | Explicit application acknowledgement may travel as ordinary MLS application data; no Delivery Service parsing, special routing, receipts or retention change |
| CP-E006 | Client presentation and uncertainty | Only locally proven own processing or validated application-level assertions may be shown with precise provenance; no inference of peer delivery/read/acceptance from transport |

CP-B011 is retired by CP-E01. Platform qualification is a deployment-specific check outside this catalogue; the deployment obligations of CP-BR-001 and CP-B012 still apply.

## AC-02 HTTP and authorization formalization gates

These candidate Core requirements need real HTTP, intermediary and Delivery Service transaction evidence. Design policy tests and the local fail-closed scaffold do not establish conformance.

| ID | Test | Expected result |
|---|---|---|
| CP-H001 | Universal response cache policy | Every CirclePost response including negative/error/204 has exact Cache-Control no-store; no validators or cached representations |
| CP-H002 | Cache bypass across intermediaries | Fresh authorization and snapshot on every request; no cached success/error after revocation, expiry or replay; no redirects/conditional/range reuse |
| CP-H003 | Fixed private HTTP challenge | All CirclePost 401 responses carry exactly CirclePost-Signature realm=circlepost-v1; fixed realm, no other challenges or fallback; no registry claim |
| CP-H004 | Uniform invalid-proof denial | Malformed, partial, unknown-scope, wrong-key or invalid proof yields same generic 401; no distinct unknown-key/tombstone diagnostic; missing proof separate |
| CP-H005 | Verifier-view ingress | Verifier-view ingress (CDA-D14): one representation for routing and signature base, configured authority, no untrusted forwarded identity; reject non-canonical verifier-view targets and any comma in a security field value |
| CP-H006 | Canonical route and query grammar | Exact assigned paths/IDs, bounded UInt64 Fetch after and Append atHead; positive limit clamps before conversion; reject percent, dot, duplicate/unknown/reordered query, wrong method and slash aliases without lookup |
| CP-H007 | Bounded header and body framing | Reject ambiguous duplicate/framing, forbidden credential/conditional/range fields, noncanonical content media and trailer misuse without protected disclosure |
| CP-H008 | Admission-time proof freshness | Resample trustworthy time before nonce lookup and atomically admit only eligible proof; replay before quota; expiry/denial spends neither |
| CP-H009 | Operation-time freshness and state | Revalidate trusted time/fence/current eligibility before mutation/snapshot; spent nonce/lane conserved on expiry, conflict, closure, role change and rollback |
| CP-H010 | Historical formation and Leave proofs | Exact bounded historical scope and immutable response only; no operational authority or silent class change; generic unknown proof after retirement |
| CP-H011 | Historical rotation expiry | Only exact matching retained expired replacement proof while active may return 410 after admission; no reactivation and closure denial precedence |
| CP-H012 | State/role/proof decision coverage | Complete lifecycle matrix with verified scope, pending/active/closed, role and deadline; real edge/proxy/cache/timing and transaction witnesses required |

## AC-03 conditional append and offline continuity gates

These are candidate obligations. Local policy, storage witnesses and portable probes do not establish actual MLS, native storage, strict public-key validation or deployed Delivery Service qualification.

| ID | Test | Expected result |
|---|---|---|
| CP-C001 | Signed conditional Append | Mandatory canonical atHead signed in target; reject missing/aliased/malformed value; discovery requires conditional-append |
| CP-C002 | Atomic predecessor comparison | Current authorized active exact predecessor admits sequence=atHead+1; competing same-slot requests at most one new commit; >2^53 exact arithmetic |
| CP-C003 | Conditional Append retry and conflict precedence | Original retained ID/bytes/predecessor returns same receipt after head advances; altered predecessor/bytes conflict; absent stale head 409, ahead 400, expired ID 410 first |
| CP-C004 | Conditional transaction conservation | Concurrent conflict/rollback does not consume new-message budget, sequence or Push; admitted proof remains spent; retention/closure/recovery gates prevail |
| CP-C005 | Lifetime Circle-local public-key uniqueness | Initial and replacement strictly validated canonical nonidentity prime-order Ed25519 public keys; no duplicate across Members/all states; no MLS/global key index |
| CP-C006 | Rotation material continuity | After proof and current eligibility, strict JSON representation then public-key encoding and point validation precede reuse/pending/budget diagnostics; invalid point plus reused ID, pending rotation or exhausted budget returns 422. For valid material exact pending retry first, then reuse conflict, then different pending rotation, then budget; concurrent claims atomic; immutable material and no early deletion/restore reuse |
| CP-M014 | Offline local intent | Local durable intent without MessageID or MLS generation; catch up ordered retained log across epochs before preparing; immutable intent revision |
| CP-M015 | Immutable prepared predecessor | Durably bind atHead in HTTP and MLS authenticated_data; exact sequence minus one on receive, exact ID/bytes/predecessor on retry; reject retarget and prior draft AAD |
| CP-M016 | Successor-slot reconciliation | Own echo settles attempt; different fully verified peer record at exact successor slot, or closed-admission-window evidence (410 message_id_expired for the exact retry, then unchanged active head), proves nonacceptance under consistent log; no reprepare on generic conflict/timeout, invalid or missing evidence |
| CP-M017 | Offline retry and generation safety | Fresh protection only after durable losing-slot or closed-admission-window evidence, catch-up and still-valid intent; burned generations never reused; enforce sender forward bound and bounded contention scheduling |
| CP-M018 | Closure, gaps and contradictory evidence | Stale/future/gap blocks cursor; conflicting receipt blocks even after losing slot; cancellation cannot recall accepted/in-flight record; no auto successor/resend |
| CP-M019 | Actual offline native interoperability | Real mixed-engine offline native catch-up, platform share/import workflows and human journey at n=2/3/5/8; actual interrupted/duplicate/late OOB, app lifecycle, ciphertext and sender-generation burns, protected state and rollback cuts, slot races and measured availability. No promised background delivery or manual one-item-per-envelope UX. |

## AC-04 operational and native gates

These candidate requirements need actual qualified current-state platform, execution/output, permission, clock and device evidence under CP-BR-001. Historical authority-model witnesses, pure mappers or synthetic schedulers are not such evidence.

| ID | Test | Expected result |
|---|---|---|
| CP-B013 | Trusted-platform fault model | Before private service qualify actual current-state platform durability/isolation and execution controls; explicitly exclude undetected complete trusted-domain rollback; no same-domain marker claimed as independent continuity proof |
| CP-B014 | Native durable operation boundaries | Separate durable proof admission where required, serialized current-state authorization/time/operation/read/maintenance/Push checks, atomic commit and qualified output boundary; no mandatory external ticket or complete cross-store commitment |
| CP-B015 | Uncertain operation outcome | Lost acknowledgement, interruption, stale instance and known/suspected rollback fail closed when current state uncertain; no timeout override or inferred nonacceptance; preserve spent proof and uncertain admission custody; exact retry only under current rules |
| CP-B016 | Maintenance scheduling | Earliest required deadline and at most 24h operational cleanup checkpoint; alarm duplicates/retries revalidate qualified current state, execution and trustworthy time; overdue/uncertain state blocks rather than serves expired bytes |
| CP-B017 | Production operational isolation | Actual trusted-platform durability, restricted restore/admin/deployment access, compatible rollout and enforceable storage/publication boundaries, no production PITR/historical backup, bounded work/latency/cost and incident procedure verified |
| CP-M020 | Native operational-state backup boundary | No unqualified live MLS/state restore, cloning or automatic lost-device same-MemberID reattachment; separate user-owned local/cloud history and device-bound protected state; same-device restart only from qualified current nonrollback storage, enforce reinstall/lock/rollback failure boundaries. CR-02 device replacement gated, CFW13 NOT_RUN. |
| CP-P025 | Native target profile | Positive Push requires circlepost-native-target-v1 and circlepost-push-token-v1; direct APNs and FCM-registered FID via message.fid only; fresh audience and registration after target change, no legacy fallback |
| CP-P026 | Narrow native capability | Mapper/transport receive only token, mode and fixed event; static audience/endpoint/credentials, no Circle context, root, callback, redirects, raw vendor details or identifying logs; actual isolation and egress qualified |
| CP-P027 | Conservative native error classification | Qualified bounded strict native response parser; only APNs typed 410 with timestamp or explicit FCM UNREGISTERED typed 404 candidates; ambiguous/credential/transport failures preserve subscription |
| CP-P028 | Current-generation native invalidation | Exact current generation/active Circle and APNs comparable clock plus registration interval and qualified clock-uncertainty bound; no stale delete, reactivation or cross-Circle effect |
| CP-P029 | Bounded optional reconciliation | App-wide dirty and fair bounded local Circle sweep, single writer, 4 visits/4 pages/20s monotonic-time candidate limits, interruption and hint during pass retained; foreground/manual Pull independent of Push |
| CP-P030 | Actual platform registration and loss | Pinned native SDK, registered FID and APNs token lifecycle, opt-in and unregister (offline disable, restart, lost DELETE response, local versus confirmed remote state), device permissions/background/force-quit/Doze/late/coalesced/missing hints, actual credentials and no Core dependency |

## AC-05 wire and independent evidence gates

These candidate requirements need actual parser/serialization, Delivery Service and independently reviewed native execution evidence; restricted schema/design/signature witnesses are not live case PASS.

| ID | Test | Expected result |
|---|---|---|
| CP-V001 | Strict wire JSON | Bounded UTF-8 before parse; no BOM, malformed surrogate, decoded duplicate name, negative/fraction/exponent/unsafe integer, excessive depth/member/array counts |
| CP-V002 | Exact sequence domain | Canonical decimal UInt64 strings, maximum assignable sequence UINT64_MAX-1 and reserved empty floor; no overflow, truncation or sequence reuse; retained retry remains eligible |
| CP-V003 | UTC and deadline domain | Strict 1970–9999 Gregorian UTC and representable checked integer deadlines; reject impossible dates, leap-second/offset/fraction forms and out-of-domain admissions without shortening retention |
| CP-V004 | Canonical payload encoding and byte limits | Exact unpadded base64url decode/re-encode, raw payload limits, bounded response headers/JSON and no content encoding or bodyless success body |
| CP-V005 | Bounded page and snapshot | Maximal contiguous prefix within row and decoded byte limits; exact floor/head/next/hasMore and timestamps; compact upper bound; large limits clamp before conversion |
| CP-V006 | Exact edition compatibility | Exact successor candidate edition and explicit client allowlist; no version-prefix or major-path inference, old edition/profile fallback or incompatible discovery |
| CP-V007 | Discovery feature contract | Exact edition and Core set, closed shape, unique bounded lists, singleton formation profile, eleven fixed limits and six qualified stable configured fields with required relations, namespace inequality, forbidden aliases, positive/negative Push; unknown optional names ignored only under existing rules; incompatible offers rejected |
| CP-V008 | Operation status and schema contract | All assigned operations exact allowed status/code/media/schema/header rules; no unknown fields, mismatched Problem or bodyless success bytes; raw syntax and cross-field semantics qualified |
| CP-V009 | Evidence provenance and custody | Distinct out-of-band trusted executor/reviewer keys, exact manifest/source/build/config/environment scope binding, signature and artifact hash/byte verification, no model/probe promotion |
| CP-V010 | Evidence coverage and independent review | All required scoped cells exactly once, explicit applicability and reviewed discovery, actual evidence per method and accepted independent decisions; failure/incomplete blocks; no certification |
| CP-M021 | Native exact wire compatibility | Real Swift/Kotlin bounded parser/serialization, exact UInt64 and UTC roundtrip, payload and malformed JSON negatives, incompatible discovery stops private traffic and preserves unresolved local intent |
| CP-M022 | Native scoped evidence | Actual native and MLS binary, epoch exporter/readiness, UI/QR/share/import and device/runtime scopes with verifiable independent security review and complete applicable cases; accurate disclosure of unsupported phone-loss recovery and blocked CFW13. No synthetic model, copied file, reopened history or local signing witness promoted to product/network conformance. |

## CIR-F02C review status (historical)

The catalogue holds 235 active CirclePost case IDs and six retired IDs with the expectations stated in the tables above; every actual case is NOT_RUN for this edition (see [qualification status](qualification-status.json)).

## CIR-F03B-1 correction candidate

The case expectations above include the exact key, binary and temporal contracts. A separate local witness exercises a subset of primitive and model predicates only; no actual product case is promoted.

## CIR-F03B-2 correction candidate

The case expectations above include the state, progress, abort, offer and replay contracts. All 235 active IDs and six retired IDs are stable and actual cases remain NOT_RUN. The state model is design evidence only, not a Delivery Service or native qualification.

## CIR-F03B-3 readiness/UX/recovery correction candidate

The case expectations above include the limited epoch-bound exporter/signer assurance, actual 2/3/5/8-member native usability and explicit unsupported lost-device recovery. All actual cases remain NOT_RUN; the readiness design witness records 99 test-only observations that include real Ed25519 primitives and a deliberately synthetic shared epoch HMAC, never a genuine MLS-Exporter or native UX witness. CFW13 is blocked by CR-02. These expectations add no server operation, local F02A/B shape or recovery authorization.

**Current design evidence:** the 30 design suites and the deterministic publication build are executed by the design runner (`npm run conformance:design`). They are not any of the 235 actual case results, which remain NOT_RUN. The expectations in the tables above, including CP-A023, are the effective expectations. Do not infer actual execution or independent acceptance from design evidence. Earlier design records are preserved under the Git tag `cda-history-draft21`.
