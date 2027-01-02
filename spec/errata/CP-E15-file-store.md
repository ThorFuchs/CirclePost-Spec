# CP-E15: File store for large encrypted files

**Status:** PROPOSED, 2026-12-30. Second draft. The owner chose the direction of §2 on 2026-12-30 and asked for the details to be worked out. That is no acceptance of a text. Nothing here is in force. §4.4 changes a security rule of the core: it needs the owner's explicit decision and an independent review, and neither has happened.

**Classification:** new optional feature with new routes, limits and a capability object. The capabilities object is closed and clients require exact edition equality, so this needs a new edition, **0.1.0-draft.24** if no other comes first.

**Origin:** planning of an application that shares photos, short videos and documents in a Circle. It builds on the content envelope of [CP-E14](CP-E14-content-envelope.md).

**How to read it.** §1 and §2 say what is wanted and why. §§3 to 7 are the design proposal. §8 answers the questions of the first draft as recommendations and names what only the owner can decide. §9 is the first experiment, §10 the work, §12 what changed since the first draft. Every number is marked as *existing*, *computed*, *measured* or *proposed*.

## 1. Finding

A Circle carries records of at most 65536 bytes (existing). That fits text and a small preview, but no ordinary photo.

- A photo of 3 MB, in Base64 and split over records, needs 62 of them (computed). At the example offer of CP-RL-001 (120 new Appends per Member and day) two photos exceed a day's allowance.
- Large content in the log uses up the limits that protect the messages. A full Circle then refuses text too.
- Raising the record limit does not help. Every reader must fetch the log in order, so one video would hold up all messages behind it.

## 2. Direction chosen by the owner

1. **Two ways.** A message carries text and a small preview at once. The original travels separately.
2. **Own store.** Originals lie encrypted in a separate file store of the Delivery Service, with its own quota and its own retention, shorter than that of messages. A full file store never blocks a message.
3. **Start values** (proposed): 30 days, 1 GB per Circle, 64 MB per file.
4. **Local ownership stays.** Every endpoint keeps its copy. After expiry, any Member that still has the file can provide it again. If nobody has it, the preview remains.
5. **No early deletion after download.** The Delivery Service would have to record who received what, and [CP-DR-001](../profiles/CP-DR-001-delivery-receipts-boundary.md) excludes that.

## 3. How a file travels

1. The sender appends its message: text, preview and a description of the original (media type, length, SHA-256 of the plaintext). It does not wait for the upload.
2. The sender encrypts the original with a fresh random key, reserves space and uploads the ciphertext in parts. After an interruption it continues with the missing parts.
3. When every part is stored, the sender appends a second small message with the *file reference* of §5. It holds the place, the key and the digest. The key never reaches the Delivery Service.
4. A receiver fetches the parts, decrypts them, checks the plaintext against step 1 and keeps the file.
5. The Delivery Service deletes the file at its expiry.

**Providing a file again.** A Member that finds the file expired asks for it with an ordinary message. A Member that has it repeats steps 2 and 3 with a new key and a new FileID. The plaintext digest of step 1 shows that it is the same file, whoever sends it. Endpoints wait a random time before they answer, and stay silent when another one has answered.

| The reader returns | It finds |
|---|---|
| before the file expires | message, preview and original |
| after that, while the message is retained | message and preview; it can ask for the original |
| after the message expired | a gap in the log, as today under CP-RT-001 |
| after the Circle closed | files until their expiry; nobody can ask any more, because Append has ended |

## 4. Delivery Service interface (proposal)

A new optional profile `spec/profiles/CP-FS-001-file-store.md` with the identifier `circlepost-file-store-v1` and the feature name `file-store`. A Delivery Service without it stays conforming; the routes below are then unassigned and return the generic 404.

### 4.1 Operations

| Operation | Who | Effect |
|---|---|---|
| `PUT /v1/circles/{circleID}/files/{fileID}` | any current Member | reserve; JSON body with exactly `storedLength` |
| `PUT /v1/circles/{circleID}/files/{fileID}/parts/{n}` | uploader | store one part, `application/octet-stream` |
| `GET /v1/circles/{circleID}/files/{fileID}` | uploader; other Members once ready | read the state |
| `GET /v1/circles/{circleID}/files/{fileID}/parts/{n}` | any current Member, once ready | the exact bytes of one part |
| `DELETE /v1/circles/{circleID}/files/{fileID}` | uploader, pending file only | give the reservation back |

- **FileID:** 16 random octets chosen by the client, canonical unpadded base64url, scoped to the Circle. The choice by the client makes the reservation repeatable after a lost answer. A client MUST NOT use a FileID again, also not after a DELETE or an expiry.
- **Parts:** `n` is a canonical decimal from 0, without gaps. Each part has exactly 4194304 bytes, the last one the rest. They may arrive in any order and at the same time.
- **States:** *pending* until the last part is durably stored, then *ready*. The change happens once, in the transaction that records the last missing part, and sets `expiresAt`. A ready file never changes.
- **State object:** `fileID`, `state`, `storedLength`, `storedParts` (ascending part numbers) and exactly one of `pendingUntil` and `expiresAt`. Every successful PUT and the state GET return it, so the answer to the last part already holds `expiresAt`.
- **No list of files, no query, no redirect and no foreign address.** A reader learns a FileID only from a message, and files stay on the origin of the Circle.

Answers in addition to the generic ones of CP-AP-001 and CP-RL-001:

| Case | Answer |
|---|---|
| new reservation; identical repetition by the uploader, pending or ready | 201; 200 with the current state |
| FileID in use with another length or by another Member | 409 `circlepost.file_conflict` (new) |
| `storedLength` below 40, above `maxFileBytes` or no padded length (§5) | 422 `circlepost.semantic_error` |
| no room in the store of this Circle, or too much pending from this Member (§4.2) | 429 `circlepost.file_capacity` (new) with Retry-After |
| part stored; same bytes again, also after the file is ready | 200 with the current state |
| other bytes for a stored part | 409 `circlepost.file_conflict` |
| part number outside the file, or wrong length for this part | 422 `circlepost.semantic_error` |
| unknown, deleted or expired file; pending file of another Member | 404 `circlepost.resource_not_found`, always the same |
| DELETE of an own pending file; of an own ready file | 204; 409 `circlepost.file_conflict` |
| reserve, store a part or DELETE after closure, by a remaining Member | 410 `circlepost.circle_closed` |

To answer a repeated part, the Delivery Service keeps the SHA-256 of each part until the file expires.

**Order of checks for a part upload.** Today a body is at most 65536 bytes, so it may be read before the proof is decided. A part is 64 times larger. For a part PUT the Delivery Service MUST therefore verify the signature, which covers only header fields, then key, Membership, Circle state, reservation, part number and `Content-Length`, before it reads more of the content than its transport has already buffered. `Content-Length` is REQUIRED there; a request without it gets 400. The digest is checked when the content is complete, and nothing is stored if it differs. Key, Membership, Circle state and reservation are checked again in the transaction that records the part.

### 4.2 Capability object and limits

`GET /v1/capabilities` gets the optional member `fileStore`, present exactly when `file-store` is advertised. The object `limits` stays as it is.

| Member | Value | Kind |
|---|---|---|
| `profile` | `circlepost-file-store-v1` | fixed |
| `partBytes` | 4194304 | fixed |
| `maxFileBytes` | 67108864, exactly 16 parts | fixed |
| `pendingSeconds` | 259200 (3 days) | fixed |
| `retentionSeconds` | F; start value 2592000 (30 days); 86400 <= F <= R | offer |
| `maxBytesPerCircle` | Q; start value 1000000000; Q >= `maxFileBytes` | offer |
| `requestsPerMemberPerMinute` | G; start value 120 | offer |
| `bytesPerMemberPerDay` | V; start value 2000000000; V >= `maxFileBytes` | offer |

All values are proposed. 1 GB holds 331 photos of 3 MB, or 15 files of 64 MB (computed).

**Storage**

- A reservation charges the full `storedLength`, but at least 65536 bytes, before the first part. The minimum bounds the number of file records without a further limit: 1 GB holds at most 15258 files (computed).
- Expiry, DELETE and the end of `pendingSeconds` give the charge back. `pendingUntil` is the time of the reservation plus `pendingSeconds` and never moves.
- Pending files of one Member may charge at most max(`maxFileBytes`, floor(Q/4)). Without this rule one Member could block the store with reservations that it never fills.
- Retry-After of `file_capacity` is the time until enough charge can end, from 1 to F seconds. As in CP-RL-001 it is an estimate and no promise.
- File bytes never count against `maxRetainedPayloadBytes`.
- The capacity of the whole service is separate too. A Delivery Service MUST keep the room it needs for messages free of file bytes. If its file storage is full, reservations get 503 and Append goes on.

**Requests and transfer**

- All five operations use a third lane, the file lane, with G requests per Member and minute. They never charge the data or control lane.
- The three operations without part bytes consume a nonce as today. The bound for live nonces in CP-RL-001 becomes 8 x 6 x (D+C+G). With D=60, C=12 and G=120 that is 9216 instead of 3456 (computed).
- V counts the part bytes of admitted part requests in both directions, each time and without refund. Without uploads in the count, a loop of reserve, upload and DELETE could move data without end. More than V gives 429 `circlepost.rate_limited` with Retry-After to the next UTC day.
- With V = 2Q, a Member that returns after weeks can fetch a full store in one day.

**Stability.** The members of `fileStore` belong to the pinned offer of the origin (CP-0001 Appendix G.3). A Delivery Service MAY add the feature later. From then on its values are fixed, and removing it is an incompatible change that needs another origin.

### 4.3 Retention and lifecycle

- `expiresAt` is the time of readiness plus F. A file is available while now < `expiresAt`. Reading, asking or a retry never extends it. There is no early deletion of a ready file.
- F <= R matters twice. A file never outlives the message window that began with it, and after closure every file has expired by closedAt+R, the cutoff that CP-CL-001 and CP-RT-001 already have.
- **Closure:** the transaction of the first Leave also ends all pending files. Remaining Members read ready files until expiry, also those of the Member that left. A departed Member has no access. A part that was recorded before the Leave stays valid; one that loses the race gets 410.
- **Formation:** no file operation before the Circle is active.
- **Key rotation:** the uploader is a MemberID, not a key. An upload continues after a rotation, with new signatures.
- **Admission:** CirclePost has no accounts, so an open file store invites use as free storage. `file-store` MUST NOT be advertised without `client-admission` (CP-CA-001). A small private service can meet this with the attester `enrollment-token`.
- **Push:** no file operation triggers a hint. The message of step 3 in §3 does, like every message.
- **Privacy:** the Delivery Service MUST NOT tell a Member who fetched a file, and keeps no record of it beyond the counters of §4.2. `storedParts` describes storage. It is no receipt of a reader.

### 4.4 Proof for transfers that start late

This is the hardest point. CP-AP-001 §8 allows a signature at most 300 seconds, and §15 checks the time again when the operation takes effect. Two separate problems follow.

**Slow connections.** A part of 4 MiB arrives within 300 seconds only at 112 kbit/s or more (computed). Below that, today's rule refuses a correct upload even while the application is open.

**Late starts on iOS.** A background transfer is handed to the system, which [runs it in a separate process](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/background(withidentifier:)) and [may delay large files until the device is charging and on Wi-Fi](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/isdiscretionary). On Android a [user-initiated transfer job](https://developer.android.com/develop/background-work/background-tasks/uidt) runs code of the application, so it can sign each part when it starts. That exists from Android 14; for older versions the same page names a foreground service with WorkManager, which also runs the application's code.

**Correction to the first draft.** It said that an iOS application cannot sign again at the late start. Apple documents a callback for exactly this: [`willBeginDelayedRequest`](https://developer.apple.com/documentation/foundation/urlsessiontaskdelegate/urlsession(_:task:willbegindelayedrequest:completionhandler:)) lets the application replace a request that "might become stale while waiting for the network load". It is called for background tasks with an `earliestBeginDate`. The documentation does not say how soon after the callback the transfer starts, whether the system wakes a terminated application for it, or whether a repetition by the system asks again. So there are two candidates, and §9 has to choose between them.

**Candidate A: a longer signature for the two part operations.** Key, algorithm, covered components, parameters and tag of CP-AP-001 stay. For `…/parts/{n}`, with P = 86400, §8 reads:

| Existing condition | For part operations |
|---|---|
| created <= now + 60 | unchanged |
| created >= now - 300 | created >= now - P |
| expires > now | unchanged |
| expires > created | unchanged |
| expires - created <= 300 | expires - created <= P |
| expires - now <= 300 | expires - now <= P |

The same signed request may arrive more than once until it expires. The `nonce` parameter stays in the signature, but no nonce is looked up or stored. Single use would break the purpose: if the system repeats a transfer after a lost connection, it sends the same signed fields again.

**Candidate B: sign at the start.** The lifetime stays 300 seconds and the application signs in the callback. Two smaller changes remain necessary for the part operations: the signature time is decided when the header fields arrive and not again after the content, and a repeated request is accepted within the 300 seconds.

**What an attacker gains from a captured part request.** TLS protects the request in transit, so the attacker needs access to the device, to the Delivery Service or to a TLS end point before it.

| Attempt | Candidate A | Candidate B |
|---|---|---|
| repeat a PUT | no effect: the signature covers the digest of the exact bytes and the address | the same |
| use it for another file, part, Circle or operation | impossible: method and full address are signed | the same |
| repeat a GET | ciphertext, useless without the key from the message, for up to 24 hours | the same, for 5 minutes |
| use up G and V of this Member | possible for up to 24 hours; messages have their own lanes | possible for 5 minutes |
| use it after Leave, closure or key rotation | refused: all are checked at arrival | the same |
| use it after the file ended | 404 | the same |

What gets weaker in A is the statement that a CirclePost request is fresh and single-use. For the part operations it would only say that this Member wanted exactly this transfer at some time in the last 24 hours. All other operations, also reservation, state and DELETE, keep 300 seconds and single use. The verifier MUST choose the rule from the matched route, never from the signature. A Delivery Service without `file-store` never accepts the longer lifetime.

**Recommendation.** Prefer B if the experiment shows that it works, because it changes less. Otherwise A, with the shortest P that covers what was measured. Until then A is the working assumption, because it does not depend on undocumented behaviour of a system. In both cases an expired part request gets 401 `circlepost.signature_expired`, and the application signs the missing parts again when it next runs.

| Alternative | Why not first |
|---|---|
| upload permits: a short-lived secret per part, issued by the Delivery Service | a bearer secret, which the accepted authentication architecture avoids; stays the fallback |
| no change at all, upload only while the application is open | fails on slow connections, and a video then needs an open application |
| signed addresses of a storage provider | names a platform, moves access control out of the Delivery Service |

### 4.5 Storage and crash safety

Large objects may lie outside the transactional Circle state. Then the order decides (CP-BR-001):

1. **Store:** write the part under a fresh random internal name and make it durable. Then record name, length and digest in the Circle transaction. Answer only after that. An unrecorded object is an orphan and never served.
2. **Read:** select the record in an authorized snapshot, then send the object. A response that has started may finish after expiry or closure.
3. **Delete:** the transaction removes the record, returns the charge and notes the object for deletion. The object goes afterwards, repeatably.
4. **Clean up:** delete orphans after 24 hours at the earliest, so that a running upload never loses its object. This belongs to the daily cleanup of CP-RT-001.
5. **Damage:** a recorded object that is missing or has another length is an incident of this file: 503, never other bytes and never a changed state. Messages of the Circle are not affected as long as the Circle state itself is sound.

Expired bytes MUST NOT be returned, whether deleted or not. Statements about physical deletion stay as limited as in CP-BR-001.

## 5. Encryption and file reference (proposal)

**Encryption.** The byte format is `aes128gcm` of [RFC 8188](https://www.rfc-editor.org/rfc/rfc8188.html), used as a file format and not as an HTTP Content-Encoding, which CirclePost forbids. Record size 65536, empty `keyid`, a random salt of 16 octets and a random input key of 32 octets, both fresh for every upload. A reader MUST refuse other parameters. The format detects a cut-off file, allows decryption piece by piece and uses only AES-128-GCM and SHA-256, which MLS suite 0x0001 already needs. No MLS secret is used or exported.

**Size.** The stored length stays visible, so the sender MUST pad with Padmé from [PURBs](https://arxiv.org/abs/1806.03160). With n as plaintext length, n >= 1, all in integers:

```
r = ceil(n / 65519)                      records needed for the data
L = 21 + n + 17 * r                      encrypted length without padding
E = floor(log2(L))
S = floor(log2(E)) + 1
m = 2^(E - S) - 1
storedLength = (L + m) with the lowest E - S bits set to 0
```

The sender fills the records in order with data, then with the padding of RFC 8188, until the ciphertext has exactly `storedLength` bytes. The last records may hold only padding. The result is always a valid sequence of records: all 471 padded lengths up to `maxFileBytes` were checked (computed). The longest plaintext is 67091435 bytes (computed).

| Original | Encrypted | Padded | Parts |
|---:|---:|---:|---:|
| 1 | 39 | 40 | 1 |
| 170000 | 170072 | 172032 | 1 |
| 3000000 | 3000803 | 3014656 | 1 |
| 64000000 | 64016630 | 65011712 | 16 |

Above 100 KB the padding adds at most about 3.1 percent (computed).

**File reference.** A JSON object that an application puts into the `body` of its own envelope type:

```json
{
  "format": "circlepost-file/1",
  "fileID": "<b64url 16 bytes>",
  "key": "<b64url 32 bytes>",
  "length": 64000000,
  "digest": "<b64url SHA-256 of the plaintext>",
  "expiresAt": 1796200000
}
```

It takes about 210 bytes (computed) and has exactly these members.

- It holds no address. The file lies at the Delivery Service of the same Circle. A client never follows a URL from a message, and never uses a reference in another Circle.
- There is no `storedLength`, because it follows from `length`. The receiver computes it, and with it the number of parts, before it loads anything.
- There is no digest of the ciphertext. Every record is authenticated, and a damaged record names the part to load again. `digest` binds the whole plaintext, also against a sender or Delivery Service that hands different ciphertexts to different Members.
- The receiver shows, keeps or passes on nothing before the last record, `length` and `digest` are checked. `length` and `digest` MUST equal the description in the first message.
- `expiresAt` is a hint of the sender. The answer of the Delivery Service decides.
- The plaintext is untrusted input, also after every check.

## 6. What stays with the application

- the size and number of previews, and the message types for "description", "original ready" and "please provide again";
- which files load by themselves, on which network, and how long they stay on the device;
- the meaning of a file and its relation to other content;
- whether metadata inside a file, such as a location in a photo, is removed before sharing. The digest then refers to the cleaned file.

A preview shares the record with the text. Measured with 24 sample pictures (JPEG, quality 60): with a budget of 36 KB for all previews of a message, one picture with 320 pixels on the longer side fits in the worst case, three with 240 or six with 160.

**Advice for background transfers on iOS.** Apple [advises](https://developer.apple.com/documentation/foundation/downloading-files-in-the-background) starting many tasks at once, because tasks that an application starts in the background wait longer each time. So hand over all parts of a file together while the application is open. A background upload needs a file, so write each encrypted part to disk; no plaintext has to be there. If the user ends the application in the application switcher, iOS [cancels its background transfers](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/background(withidentifier:)), in both candidates of §4.4. The upload then continues when the application is opened again.

## 7. What the Delivery Service learns

It learns which Member uploads or fetches a file, when, and its padded size. Together with the time of the messages it can guess that a message has an attachment, and who has fetched it. It does not learn content, name, type or key. A holder of the message history can decrypt a stored ciphertext until it expires, so the short retention also limits this risk. The threat model needs these points, and the weaker freshness of §4.4.

## 8. Questions of the first draft

| # | Question | Recommendation | Who decides |
|---|---|---|---|
| 1 | Longer signature for parts, or something else? | B if it works on real devices, otherwise A with the shortest sufficient time (§4.4) | owner, after §9 and an independent review |
| 2 | Must `file-store` require `client-admission`? | yes (§4.3) | with the text |
| 3 | May one Member fill the whole quota? | yes for ready files, as for messages today; no for pending ones, at most a quarter (§4.2) | with the text |
| 4 | May the uploader delete a ready file? | no, as for messages | with the text |
| 5 | Is the padding a MUST? | yes; then clients look alike and `storedLength` needs no field (§5) | with the text |
| 6 | Start values for requests and daily volume | 120 per minute and 2 GB per day (§4.2); an operator can choose others | with the text |
| 7 | `circlepost.` types for "ready" and "please provide again"? | not at first; decide when a second application needs them | later |
| 8 | Conformance cases and vectors | list in §10; needed before acceptance | work |
| 9 | Consistency after a crash | order of §4.5 | with the text |
| 10 | File reference only in its own Circle? | yes; another Circle needs its own upload | with the text |

## 9. First experiment

It decides §4.4 and comes before the exact text.

**Setup.** A test server that accepts both candidates and logs for each request: arrival of the header fields, end of the content, `created`, digest, and whether the same signature came before. It holds only synthetic data. 16 parts of 4 MiB per run.

| Run | Device | What happens |
|---|---|---|
| 1 | iPhone, A | hand over 16 parts, lock the device, leave it on mobile data, later Wi-Fi and power |
| 2 | iPhone, B | the same with `earliestBeginDate` and a new signature in the callback |
| 3 | iPhone, A and B | the system ends the application while parts wait |
| 4 | iPhone, A and B | the connection breaks in the middle of a part |
| 5 | iPhone, A and B | less than 112 kbit/s |
| 6 | Android 14 or later | user-initiated transfer job, signing at the start of each part; break and restart |
| 7 | Android before 14 | the same with the foreground service |

**What to record:** the delay from signature to header fields and to the end of the content; whether the callback comes, also for a terminated application, and how often; repeated requests; signed fields that arrive changed; further fields that the system adds, above all `Range` and `If-*`, which CP-AP-001 refuses.

**How to decide**

- **B**, if in every iPhone run each part arrives with a signature of at most 300 seconds, also after a break and for a terminated application.
- **A**, if B fails in any of them. P is then the smallest of 3600, 21600 and 86400 seconds that covers every measured delay.
- If parts start later than 86400 seconds, P does not grow. The application signs again, within the 3 days of `pendingSeconds`.

A few runs on one or two devices show that something fails. They do not prove that it always works.

Nothing of this has run.

## 10. Work after a decision

1. Work out §§4 and 5 as the exact text of CP-FS-001, with an independent security review of §4.4 and §5.
2. Change together, in one edition:

| Document | Change |
|---|---|
| CP-0001 | §§1.1, 3.2, 5.4, 5.5, 8.1, 8.3, 9; Appendix A (18 operations); Appendix G.2 (part content) and G.3 (`fileStore` in the offer) |
| CP-AP-001 | §§8 and 9 (time and repetition for parts); §13 (18 method/templates, Content-Length for parts); §14 (exception from "never replay a signed request"); §15 steps 1, 3, 4 and 5; §16 (rows for active and closed) |
| CP-RL-001 | §1 (offer), §3 (file lane, nonce bound), §6 (separate capacity of the service) |
| CP-RT-001, CP-CL-001 | expiry, cleanup and retirement of files; first Leave ends pending files, reading after closure |
| CP-BR-001 | order of §4.5 |
| CP-CA-001 | §7: condition for `file-store` |
| CP-DR-001 | §1: `storedParts` is no receipt |
| Others | error registry (two codes), threat model, OpenAPI, wire contract, catalogue, manifest, fixtures, inventory, rationale |

   The profile count becomes 16 and the document count 23, if CP-E14 is in force.

3. Test data before acceptance: vectors for encryption and padding, with files that are cut off, reordered, damaged or wrongly padded; request cases for the five operations; boundary values for the time rule of §4.4 on part and other routes.
4. New conformance cases, at least for: repeated reservation and part; other bytes for a stored part; parts in any order and at the same time; exactly one change to ready; pending file hidden from others; every row of the table in §4.1; quota, pending share, minimum charge and daily volume; full file store with a working Append; expiry at the exact second; Leave against the last part; reading after closure; access of a departed Member; old key after rotation; long signature refused on every other route; content not read for an invalid proof; crash between object and record.
5. Afterwards in their own repositories: the Delivery Service implementations, then CirclePost-SDK (encryption, parts, resumption), then applications.

## 11. Alternatives considered

- **Split files over records.** See §1.
- **Links to a private cloud storage.** Depends on foreign accounts, shows a third party who shares with whom, and lets a message point a client to any address.
- **Direct transfer between devices.** Both must be online at the same time.
- **The same retention as messages.** Simple, but it keeps the largest data longest. With F as an offer, a Delivery Service can still choose F = R.
- **A very short retention of a few days.** The quota already protects the Delivery Service. A holiday would then regularly mean asking again. For comparison, [Signal deletes attachments after 45 days](https://signal.org/blog/a-synchronized-start-for-linked-devices/).
- **One message instead of two, with the reference before the upload.** It saves a record. But readers would have to ask again and again whether the file is there, no hint tells them when it is, and the reference is wrong if the reservation fails.

## 12. Changes since the first draft

1. **§4.4:** the statement that iOS gives no chance to sign again was wrong. There are now two candidates and a rule for choosing. The whole time rule is written out; the first draft named one of three conditions that change. The problem with slow connections is new.
2. **§4.1:** an answer for every case, and the order of checks for large contents.
3. **§4.2:** a capability object of its own; a limit for pending files, a minimum charge and a daily volume in both directions against abuse; the nonce bound; separate capacity for messages.
4. **§4.5:** order of writing and deleting.
5. **§5:** exact padding rule. `storedLength` and `storedDigest` are gone from the file reference, because the first follows from `length` and the second adds nothing to authenticated records and the plaintext digest.
6. **§§8 to 10:** recommendations, a decision rule for the experiment, and an exact list of the affected sections.
