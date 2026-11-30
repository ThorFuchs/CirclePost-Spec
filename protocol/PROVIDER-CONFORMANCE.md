# CDA Provider Conformance Catalogue

**Draft 0.1.0-draft.2**

A Provider claiming CDA Core conformance MUST pass every mandatory Core test. Push tests are additional and OPTIONAL. Tests are behavioral: a successful HTTP response alone is not sufficient.

## Core discovery and lifecycle

| ID | Test | Expected result |
|---|---|---|
| CDA-G001 | Public capability discovery | No authentication required; accurate feature and limit declaration |
| CDA-G002 | Core feature declaration | Every mandatory feature is implemented; no false capability advertisement |
| CDA-G003 | Provision Circle | Pending Circle and exact roster commitment persisted |
| CDA-G004 | Identical provisioning retry | Same Circle returned; no duplicate |
| CDA-G005 | Same CircleID, different provisioning body | 409 conflict |
| CDA-G006 | Activation confirmations | Circle remains pending until every roster Member confirms identical commitment |
| CDA-G007 | Mismatched roster commitment | Activation rejected |
| CDA-G008 | Fixed roster | No post-activation add/remove operation is exposed |

## Authorization and isolation

| ID | Test | Expected result |
|---|---|---|
| CDA-G009 | Missing authorization | 401 |
| CDA-G010 | Invalid/replayed request proof | Rejected |
| CDA-G010a | Member authorization key scope | Key resolves only within CircleID + MemberID + keyID |
| CDA-G010b | Ed25519 verification | Valid RFC 9421 Ed25519 signature accepted; invalid signature rejected |
| CDA-G010c | Request component tampering | Method, target URI, MemberID or signed digest mutation causes verification failure |
| CDA-G010d | Content-Digest mismatch | Recomputed RFC 9530 digest mismatch causes verification failure |
| CDA-G010e | Algorithm downgrade | Runtime alg parameter or non-Ed25519 key profile rejected |
| CDA-G010f | Nonce replay | Previously accepted nonce rejected within its validity/replay window |
| CDA-G010g | MLS key separation | HTTP authorization key is not the MLS credential signing key |
| CDA-G011 | Unknown MemberID | No Circle access |
| CDA-G012 | Member from Circle A accesses Circle B | Denied without leaking protected metadata |
| CDA-G013 | CircleID without credential | No access |
| CDA-G014 | Credential scope | Credential from one Circle cannot authorize another |

## Append and log

| ID | Test | Expected result |
|---|---|---|
| CDA-G015 | Append valid opaque bytes | Exact bytes persisted before receipt |
| CDA-G016 | Append receipt | Correct MessageID, sequence and payload digest |
| CDA-G017 | Identical append retry | Original receipt; no duplicate |
| CDA-G018 | Same MessageID, different bytes | 409 conflict |
| CDA-G019 | Concurrent appends | Unique, monotonically increasing sequence |
| CDA-G020 | Provider byte preservation | Stored bytes equal submitted bytes |
| CDA-G021 | Provider opacity | No MLS decryption or semantic parsing |
| CDA-G022 | Append to pending Circle | Rejected |
| CDA-G023 | Append to closed Circle | Rejected |

## Fetch and retention

| ID | Test | Expected result |
|---|---|---|
| CDA-G024 | Initial cursor 0 | Returns retained messages from sequence 1 |
| CDA-G025 | Exclusive cursor | `after=N` returns only sequence greater than N |
| CDA-G026 | Repeated fetch | Non-destructive; retained entries remain available |
| CDA-G027 | Concurrent append during pagination | Stable page snapshot and correct headAtRead |
| CDA-G028 | Empty log | head=0, retentionFloor=1 |
| CDA-G029 | Cursor exactly before retention floor | First retained entry can be fetched |
| CDA-G030 | Cursor with missing range | 410 and explicit floor/head |
| CDA-G031 | Cursor ahead of head | 400 |
| CDA-G032 | Sequence values above 2^53 | Exact decimal-string preservation |
| CDA-G033 | Retention guarantee | Provider honors and advertises minimum retention |
| CDA-G034 | Retention does not renumber | Sequence gaps remain explicit |

## Welcome delivery (optional capability)

| ID | Test | Expected result |
|---|---|---|
| CDA-W001 | Welcome to roster Member | Stored as opaque targeted payload |
| CDA-W002 | Non-recipient fetch | Welcome not disclosed |
| CDA-W003 | Recipient repeated fetch | Non-destructive until retention |
| CDA-W004 | Welcome cursor gap | Explicit gap, never silent continuation |
| CDA-W005 | Welcome unsupported | Capability absent and operation returns feature unavailable |

## Leave and closure

| ID | Test | Expected result |
|---|---|---|
| CDA-G035 | Member leaves | Member authorization revoked; Circle closed under fixed-roster profile |
| CDA-G036 | Remaining Member fetch | Retained history remains readable subject to policy |
| CDA-G037 | Append after leave | Rejected |
| CDA-G038 | Leaver cannot fetch after revocation | Denied |
| CDA-G039 | Local copies | Provider makes no claim to erase already received data |

## CDA-PUSH (optional)

| ID | Test | Expected result |
|---|---|---|
| CDA-P001 | Provider without Push | Fully Core-conformant; Push capability false/absent |
| CDA-P002 | Push registration | Requires Circle Member authorization |
| CDA-P003 | Circle scoping | Subscription cannot be used to authorize another Circle |
| CDA-P004 | Token rotation | Same subscription ID updates token |
| CDA-P005 | Unregister | Idempotent removal |
| CDA-P006 | Generic payload | No CircleID, MemberID, MessageID, sender, content or MLS bytes |
| CDA-P007 | Push coalescing | Permitted; no correctness impact |
| CDA-P008 | Push failure | Does not affect append or persistence |
| CDA-P009 | Push accepted by APNs/FCM | Not represented as device receipt or human read |
| CDA-P010 | Push permission denied | Pull remains fully functional |
| CDA-P011 | Stale native token | Disabled/removed according to provider response |
| CDA-P012 | Metadata review | Token and subscription metadata protected and minimized |

## Evidence record

Every run SHOULD record:
- provider name and build;
- CDA draft/version;
- test harness version;
- environment and configuration;
- exact fixture hashes;
- test result and logs;
- any skipped test with reason.

No test in this catalogue has been executed by the presence of this document.
