# MLS engine admission and native qualification plan

CDA-MLS-001 is implementation-independent. All items below are NOT_RUN until actual engine/SDK artifacts are produced. No engine version or language bridge is selected by this document.

## A. Admission / inspection (MLS-00)

Pin engine repository, exact commit/release, lockfiles, license, security maintenance, build flags, cryptographic backend and reproducible Swift/Kotlin integration artifact hashes. Require MLS RFC 9420 suite 1; independent test-vector baseline from mlswg/mls-implementations at a reviewed exact commit with SHA-256 vector inventory (messages, crypto, key schedule, TreeKEM, passive clients and relevant interop scenarios). Preserve actual test results including failures/skips. Do not use public vector keys in production. Review cryptographic implementation and advisory/dependency posture. Build native iOS, macOS and Android (physical devices for ceremony and protected storage) plus a separate test reference. No bespoke MLS implementation as an SDK convenience.

Adapter capabilities: exact TLS MLSMessage parse/serialize and rejection of trailing bytes; suite/version and BasicCredential raw identity; initial leaf/signature and KeyPackage public/private lifecycle; local Welcome with ratchet_tree; verified GroupContext serialization and epoch_authenticator; authenticated sender credential, pinned key and authenticated_data; application encrypt/decrypt; staged self-update with empty proposals and path; inspect validated Commit and resulting roster before merge; exact own echo and competing-Commit disposal; bounded ratchet advancement and secret deletion; transaction-safe state serialization and nonrollback recovery. No provider-side MLS parser. A library that cannot expose or preserve these invariants does not pass.

## B. Execution matrix

| Witness | Required execution |
|---|---|
| Formation | 2 and 4 endpoints, Swift-only, Kotlin-only and mixed Swift/Kotlin, all direct offers/readies, exact suite/group/epoch 1, real KeyPackages and common Welcome |
| Independent interoperability | At least one separate qualified MLS implementation or independent interop harness endpoint; both directions of application/Commit and genuine engine vectors, not only the same shared wrapper |
| Identity / binding | Actual signed PrivateMessage, modified origin/MemberID/MessageID/AAD, wrong group, substituted leaf key and mismatched log metadata, unsupported version/suite, trailing bytes |
| Epoch changes | Competing empty Commits from A/B in both log orders, own echo vs receipt, peer winner, late old application, stale Commit, future epoch and invalid current Commit; identical accepted epoch/GroupContext/authenticator across honest peers |
| Fixed roster | Reject actual Add/Remove/Update proposal, external join/PSK/ReInit/extension mutation and signing-key replacement; preserve fixed roster after permitted update |
| Ratchet limits | 0 and 4095 generation boundaries, distance 1024/1025, no previous epoch or skipped-key cache; reject attacker-selected huge generation, audit deletion and AEAD bounds |
| Durability | Kill/restart before and after preparation durability, HTTP send/receipt, own echo, other Commit, integration/cursor commit; exact retry, no burned generation reuse, no duplicate application effect |
| History & closure | Retention gap, missing page/entry, out-of-order snapshots, offline over epoch transition, closure before/after Commit/Append, last reader drain, local abandonment and stale restore; no auto-rejoin or new writes |
| Security & platform | iOS/macOS Keychain/protected files and Android Keystore/protected storage integration, app lifecycle, backup exclusion/nonrollback, native bridge memory/ownership and independent security review |

For each case bind engine/SDK/OS/build/configuration, exact suite, test input hashes, actual observed output and independent review. Use synthetic data only; never export private keys or epoch authenticators from production. Test-only comparison can hash verified GroupContext and authenticator inside isolated harness; capture equality result, no secret logs. No PASS from a pure model, a single self-roundtrip, a shared implementation alone, or CDA HTTP signature success. Publish evidence against CDA-F101–F107 and CDA-M001–M013 via CDA-CF-001; unresolved cases remain NOT_RUN. OI-12 governs Provider backup semantics; client rollback is a separate native gate.

AC-03 adds mandatory conditional Append and immutable predecessor in MLS AAD. Qualify offline local intent before allocation, catch-up over many verified epochs, two/four peer same-slot races, lost responses and exact own echo versus peer slot witness, invalid/missing or contradictory evidence, no stale record skip, no automatic retry after closure/gap, generation burns and sender-forward bound, stale backup and native persistent outbox fault recovery. Measure head contention/throughput/fairness and bounded scheduling. Actual MLS and provider integration remain NOT_RUN.

AC-04: qualify native protected state versus separately recoverable local history, OS backup/restore and reinstall with no membership cloning/automatic live restore, process death at every intent/engine/cursor transaction boundary, permission/lock/Doze/force-quit and bounded serialized scheduler. FID/APNs callback identity changes are optional routing only, never authentication or MLS recovery. Actual devices remain NOT_RUN.
