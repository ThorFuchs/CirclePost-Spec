# CIR-F03B-3/REC — Recovery scope and release honesty

**Status:** Product-scope review candidate for F03A-12; not a new account-based recovery authority and not a ratified full lost-device recovery implementation.  
**Authority:** CIR-D25 (stable human MembershipID; replaceable-device product direction), CDA-KL-001 §4, CDA-FP-001 §5.5 and current CR-02 separate design gate.

## 1. Scope matrix

| Scenario | Current profile | Required user-facing statement |
|---|---|---|
| Same-device process restart, live keys intact, durable nonrollback state verified | CONDITIONAL on qualified persistence and exact ratchet/one-use recovery | Resume only from authenticated current state; otherwise fail closed |
| App reinstall / OS backup restore | NOT an automatic current-Circle membership recovery | Ordinary app files, SwiftData or cloud history are not authority to restore live MLS keys, group state or CDA Member authorization |
| Lost or replaced phone, private signing and MLS keys unavailable | BLOCKED_CR02 | Cannot silently reattach the same MemberID or decrypt missing history; form a separate fresh Circle through authentic new pairing |
| Extra device for one person | NOT_ADMITTED in initial one-device profile | No second Member endpoint, mirror credentials, secret cloning or automatic concurrent access |
| Normal HTTP authorization-key rotation with existing valid key | CDA-KL-001, not a lost-key recovery | Maintains technical MemberID under qualified current-key proof; does not replace MLS state, device or human membership |
| Active key/device compromise | No unconditional recovery or revocation guarantee | Warn, cease unsafe use, consider fresh Circle/peer trust. Not a server reset nor historical restoration |
| Local user-owned notes/history synchronized independently | LOCAL_HISTORY_ONLY | May remain available under app's own qualified storage, but cannot confer membership or read server-side historical ciphertext without authentic live MLS keys |
| Fresh replacement Circle | Separate CircleID, FormationID, keys and complete intended roster | No automatic old Circle closure, roster copy, history transfer or successor authorization; old remote outcome may remain unknown |
| Personal/singleton Circle | Outside shared MLS/CDA formation | Govern local-only app policy, not peer recovery |

Device replacement is a **future capability profile**, not an authorized transition in the fixed membership first version. Stable MemberID and separate DeviceInstance semantics are conserved as the desired *architecture*; no rejoin/replace algorithm, QR rebind, proxy authorization, MLS Add/Remove, app backup bypass or provider-assisted bootstrap is silently admitted by this sprint.

## 2. Release and conformance boundary

- `CFW13` remains `NOT_RUN` and **BLOCKED_BY_CR02**. It MUST NOT be called PASS because a new Circle is possible or CloudKit restored user content.
- A narrowly described *formation/delivery protocol specification freeze* can be considered after closure and independent security review with an explicit exclusion of lost-device replacement; no claim of 'complete stable membership recovery' or 'device portability' follows.
- A full end-user release promising 'replaceable device', 'lost phone recovery' or preservation of the same Circle membership REQUIRES a separate ratified CR-02 contract and actual native and provider conformance, including old-device revocation, fork/rollback safety, history handling, mutually authenticated replacement and multi-platform equivalence.
- The owner must explicitly ratify the first release's scope. F03B-3 does not presume which product-release scope the owner chooses. The current review recommends keeping the security boundary and proceeding with narrowly scoped specification qualification rather than inventing a weaker accountless reattachment shortcut.
- No server-owned global identity, public PKI, administrator reset, hidden Cloudflare identity lookup, automatic history disclosure or 'same MemberID on new phone' from a backed-up record.

## 3. Remaining CR-02 questions

Recoverability of the human/member identity when original device is lost; authorization trust root per platform without global user account; old-device revocation and concurrent old/new instance; MLS membership key/leaf constraints versus current immutable roster; initial stored history and key continuity; duration and storage of recovery proofs; offline quorum and compromised device; provider HTTP authorization/key-rotation consequences; privacy and no automatic restoration/backup of live key state. These are separate normative designs, adversarial witnesses and owner choices.

**Required evidence:** `CDA-A023, CDA-BR-001, CDA-KL-001, CDA-M022, FORM-13, CFW13` remain scoped to actually executed cases. Model examples cannot close their conformance gates.
