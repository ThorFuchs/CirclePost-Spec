# CP-E15: File store for large encrypted files

**Status:** PROPOSED, 2026-12-30. First draft. The owner chose the direction of §2 on 2026-12-30 and asked for this draft, so that the details can be worked out here. That is no acceptance of a text. Nothing here is in force.

**Classification:** new optional feature with new routes, limits and capability members. The capabilities object is closed and clients require exact edition equality, so this needs a new edition, **0.1.0-draft.24** if no other comes first.

**Origin:** planning of an application that shares photos, short videos and documents in a Circle. It builds on the content envelope of [CP-E14](CP-E14-content-envelope.md).

**How to read it.** §1 and §2 say what is wanted and why. §§3 to 7 are a design proposal, written so that it can be checked and corrected. §8 lists what is open, §9 the first experiment, §10 the work. Every number is marked as *existing*, *computed*, *measured* or *proposed*.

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
3. When every part is stored, the sender appends a second small message with the *file reference* of §5. It holds the place, the key and the digests. The key never reaches the Delivery Service.
4. A receiver fetches the parts, checks the ciphertext, decrypts it, checks the plaintext against step 1 and keeps the file.
5. The Delivery Service deletes the file at its expiry.

**Providing a file again.** A Member that finds the file expired asks for it with an ordinary message. A Member that has it repeats steps 2 and 3 with a new key and a new FileID. The plaintext digest of step 1 shows that it is the same file, whoever sends it. Endpoints wait a random time before they answer, and stay silent when another one has answered.

| The reader returns | It finds |
|---|---|
| before the file expires | message, preview and original |
| after that, while the message is retained | message and preview; it can ask for the original |
| after the message expired | a gap in the log, as today under CP-RT-001 |
| after the Circle closed | files until their expiry; nobody can ask any more, because Append has ended |

## 4. Delivery Service interface (proposal)

A new optional profile `spec/profiles/CP-FS-001-file-store.md` with the feature name `file-store`. A Delivery Service without it stays conforming.

### 4.1 Operations

| Operation | Effect |
|---|---|
| `PUT /v1/circles/{circleID}/files/{fileID}` | reserve: JSON body with the exact `storedLength`; an identical retry returns the same state |
| `PUT /v1/circles/{circleID}/files/{fileID}/parts/{n}` | store one part, `application/octet-stream` with Content-Digest |
| `GET /v1/circles/{circleID}/files/{fileID}` | state, `storedLength`, parts already stored (uploader only) and `expiresAt` |
| `GET /v1/circles/{circleID}/files/{fileID}/parts/{n}` | the exact bytes of one part of a ready file |
| `DELETE /v1/circles/{circleID}/files/{fileID}` | uploader only, pending file only: give the reservation back |

- **FileID:** 16 random octets chosen by the client, canonical unpadded base64url, scoped to the Circle. The choice by the client makes the reservation repeatable after a lost answer. The same FileID with another length or uploader is a conflict.
- **Parts:** numbered from 0 without gaps. Each has exactly 4194304 bytes, the last one the rest. The same bytes again succeed without effect, other bytes are a conflict.
- **States:** *pending* until the last part is durably stored, then *ready*. The change happens once, in the transaction of the last part, and sets `expiresAt`. A ready file never changes.
- **Other Members** see a pending file as 404 `circlepost.resource_not_found`. An expired or unknown one looks the same, so no tombstone is needed.
- **No list of files.** A reader learns a FileID only from a message.
- **No redirect and no foreign address.** Files stay on the origin of the Circle.

### 4.2 Limits and capabilities

| Field | Value | Kind |
|---|---|---|
| `filePartBytes` | 4194304 | fixed |
| `maxFileBytes` | 67108864, exactly 16 parts | fixed |
| `maxFileBytesPerCircle` | configured; start value 1000000000 | offer |
| `fileRetentionSeconds` | configured F; start value 2592000 (30 days); 86400 <= F <= R | offer |
| `pendingFileSeconds` | 259200 (3 days) | fixed |
| `fileRequestsPerMemberPerMinute` | configured; own lane beside data and control | offer |
| `fileBytesServedPerMemberPerDay` | configured; bounds repeated downloads | offer |

All values are proposed. 1 GB holds about 330 photos of 3 MB, or 15 files of the largest size (computed).

- The reservation charges the full `storedLength` before the first part. Expiry, abort and the end of a pending reservation give it back.
- File bytes never count against `maxRetainedPayloadBytes`, and file requests never use the data or control lane.
- A full file store answers 429 with a new code `circlepost.file_capacity` and Retry-After. The original waits on the sender's device; its message has long arrived.
- F <= R matters twice. A file never outlives the message window, and after closure every file has expired by closedAt+R, the cutoff that CP-CL-001 and CP-RT-001 already have.

### 4.3 Retention and lifecycle

- `expiresAt` is the time of readiness plus F. Reading, asking or a retry never extends it. There is no early deletion of a ready file.
- **Closure:** the first Leave ends pending files and all uploads. Remaining Members read ready files until expiry. A departed Member has no access.
- **Formation:** no file operation before the Circle is active.
- **Admission:** CirclePost has no accounts, so an open file store invites use as free storage. The proposal is that `file-store` MUST NOT be advertised without `client-admission` (CP-CA-001).
- **Privacy:** the Delivery Service MUST NOT tell a Member who fetched a file, and keeps no record of it beyond what the limits need.

### 4.4 Proof for transfers that start late

This is the hardest point. CP-AP-001 §8 allows a signature at most 300 seconds. On iOS a background transfer is handed to the system, which [runs it in a separate process](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/background(withidentifier:)) and [may delay large files until the device is charging and on Wi-Fi](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/isdiscretionary). The application cannot sign again at that moment. On Android a [user-initiated transfer job](https://developer.android.com/develop/background-work/background-tasks/uidt) runs code of the application, so it can sign each part when it starts.

**Proposal: a longer signature for the two part operations only.** The key, algorithm, covered components and tag of CP-AP-001 stay. Two rules differ for `…/parts/{n}`:

- `expires - created` may be up to 86400 seconds;
- the same signed request may arrive more than once until it expires. No nonce is stored for it.

Why a repeated request does no harm: a PUT covers the digest of the exact bytes and has no second effect. A repeated GET returns ciphertext that is useless without the key from the message; its volume is bounded by the daily limit. Key state, membership, Circle state and expiry are checked at arrival, as for every request. After a key rotation the old signature fails, and the application signs again.

| Alternative | Why not first |
|---|---|
| upload permits: a short-lived secret per part, issued by the Delivery Service | a bearer secret, which the accepted authentication architecture avoids; stays the fallback |
| keep 300 seconds, upload only while the application is open | works without any change, but a video over a weak connection then needs an open application |
| signed addresses of a storage provider | names a platform, moves access control out of the Delivery Service |

This changes a security rule of the core. It needs an explicit decision and an independent review.

## 5. Encryption and file reference (proposal)

**Encryption.** The byte format is `aes128gcm` of [RFC 8188](https://www.rfc-editor.org/rfc/rfc8188.html), used as a file format and not as an HTTP Content-Encoding, which CirclePost forbids. Record size 65536, empty `keyid`, a random salt of 16 octets and a random input key of 32 octets, both fresh for every upload. The format detects a cut-off file, allows decryption piece by piece and uses only AES-128-GCM and SHA-256, which MLS suite 0x0001 already needs. No MLS secret is used or exported.

**Size.** The stored length stays visible, so the sender pads. The proposal is Padmé from [PURBs](https://arxiv.org/abs/1806.03160), with the padding inside the RFC 8188 records.

| Original | Encrypted | Padded | Parts |
|---:|---:|---:|---:|
| 170000 | 170072 | 172032 | 1 |
| 3000000 | 3000803 | 3014656 | 1 |
| 64000000 | 64016630 | 65011712 | 16 |

The table is computed. Between 100 KB and 70 MB the padding adds at most about 3.1 percent.

**File reference.** A JSON object that an application puts into the `body` of its own envelope type:

```json
{
  "format": "circlepost-file/1",
  "fileID": "<b64url 16 bytes>",
  "key": "<b64url 32 bytes>",
  "length": 64000000,
  "digest": "<b64url SHA-256 of the plaintext>",
  "storedLength": 65011712,
  "storedDigest": "<b64url SHA-256 of the ciphertext>",
  "expiresAt": 1796200000
}
```

It takes about 300 bytes (computed).

- It holds no address. The file lies at the Delivery Service of the same Circle. A client never follows a URL from a message.
- The receiver checks `storedDigest` before decryption, then `length` and `digest`. It shows or keeps nothing from a file that fails.
- `expiresAt` is a hint of the sender. The answer of the Delivery Service decides.
- The plaintext is untrusted input, also after every check.

## 6. What stays with the application

- the size and number of previews, and the message types for "description", "original ready" and "please provide again";
- which files load by themselves, on which network, and how long they stay on the device;
- the meaning of a file and its relation to other content;
- whether metadata inside a file, such as a location in a photo, is removed before sharing. The digest then refers to the cleaned file.

A preview shares the record with the text. Measured with 24 sample pictures (JPEG, quality 60): with a budget of 36 KB for all previews of a message, one picture with 320 pixels on the longer side fits in the worst case, three with 240 or six with 160.

## 7. What the Delivery Service learns

It learns which Member uploads or fetches a file, when, and its padded size. Together with the time of the messages it can guess that a message has an attachment. It does not learn content, name, type or key. A holder of the message history can decrypt a stored ciphertext until it expires, so the short retention also limits this risk. The threat model needs these points.

## 8. Open questions

| # | Question | Present leaning |
|---|---|---|
| 1 | Longer signature for parts, or upload permits (§4.4)? | longer signature, after the experiment of §9 |
| 2 | Must `file-store` require `client-admission`? | yes |
| 3 | Is one Member allowed to fill the whole quota? | start without a share per Member, but look at abuse again |
| 4 | Should the uploader be able to delete a ready file? | no, as for messages |
| 5 | Is the padding a MUST or a SHOULD? | MUST, so that all clients look alike |
| 6 | Start values for the request lane and the daily download volume | open; seven readers of a full store fetch 7 GB |
| 7 | Should the messages for "ready" and "please provide again" become `circlepost.` types? | not at first; decide when a second application needs them |
| 8 | Conformance cases for the Delivery Service, and vectors for encryption and padding | needed before acceptance |
| 9 | How do large stored objects and the transactional Circle state stay consistent after a crash (CP-BR-001)? | part first, then its record; delete orphans after a delay |
| 10 | Is the file reference to be used only in the Circle that holds the file? | yes; another Circle needs its own upload |

## 9. First experiment

Before the text is worked out, try the late start, because §4.4 decides the interface:

1. A test server that accepts signed parts with the longer lifetime.
2. A real iPhone: hand 16 parts of 4 MiB to a background session, lock the device, change between Wi-Fi and mobile data, and let the system end the application.
3. A real Android device: the same with a user-initiated transfer job, and with the older way below Android 14.
4. Record how late each part starts, whether a request is sent twice, whether signed fields arrive unchanged, and what happens after 300 seconds and after 24 hours.

Nothing of this has run.

## 10. Work after a decision

1. Work out §§4 and 5 as the exact text of CP-FS-001, with an independent security review of §4.4 and §5.
2. Change together, in one edition: CP-0001 (capabilities, scope), CP-AP-001 §§8, 9, 15 and 16, CP-RL-001, CP-RT-001, CP-CL-001, CP-BR-001, the error registry, the threat model, OpenAPI (five operations on two new paths), wire contract, catalogue, manifest, fixtures, inventory and rationale. The profile count becomes 16 and the document count 23, if CP-E14 is in force.
3. Afterwards in their own repositories: the Delivery Service implementations, then CirclePost-SDK (encryption, parts, resumption), then applications.

## 11. Alternatives considered

- **Split files over records.** See §1.
- **Links to a private cloud storage.** Depends on foreign accounts, shows a third party who shares with whom, and lets a message point a client to any address.
- **Direct transfer between devices.** Both must be online at the same time.
- **The same retention as messages.** Simple, but it keeps the largest data longest. With F as an offer, a Delivery Service can still choose F = R.
- **A very short retention of a few days.** The quota already protects the Delivery Service. A holiday would then regularly mean asking again. For comparison, [Signal deletes attachments after 45 days](https://signal.org/blog/a-synchronized-start-for-linked-devices/).
