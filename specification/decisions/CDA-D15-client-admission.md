# CDA-D15 — Client admission against Circle-creation abuse

**Status:** ACCEPTED 2026-12-11 ("Super, mein lieber Freund. Lass uns das jetzt genauso beschließen und freigeben und damit umsetzen.") The §8 recommendations are adopted: Privacy Pass tokens from the start; check at first provisioning and optionally at activation, never per request; attesters `apple-app-attest`, `android-key-attestation`, `enrollment-token`; `newCirclesPerHour`. Normative texts: [CDA-E03](../errata/CDA-E03-client-admission.md), [CDA-E04](../errata/CDA-E04-provider-assigned-circle-ids.md), [CDA-CA-001](../profiles/CDA-CA-001-client-admission.md).
**Date:** 2026-12-11
**Related:** CDA-RL-001 §§1, 3, 6 (OI-06 "bounded namespace admission … OPEN"), CDA-AP-001 §§13, 15, CDA-0001 §§3.2, 4.2, 4.3, 9, CDA-E01.

## 1. Question

An operator who runs a provider for their own app wants to stop bots that have learned the provider's address from creating Circles at will, filling storage and exhausting the namespace. The goal is **denial-of-service protection**, not user accounts and not confidentiality: MLS already protects the content end to end.

Two questions follow:

1. Which limits can an operator already configure, and are they part of the protocol?
2. How can a provider restrict Circle creation to the operator's own signed client applications (every installation of the client, not one specific installation), and where should the check sit?

## 2. What the protocol already bounds

CDA-RL-001 already makes the per-Circle limits part of the protocol. The configured values are advertised in `GET /v1/capabilities` and enforced by the provider:

| Bound | Field | F1 fixture value |
|---|---|---:|
| Message size | `maxMessageBytes` (fixed) | 65 536 |
| Retained messages per Circle | `maxRetainedMessages` (configured) | 10 000 |
| Retained bytes per Circle | `maxRetainedPayloadBytes` (configured) | 16 777 216 |
| Data requests per Member per minute | `dataRequestsPerMemberPerMinute` (configured) | 60 |
| Control requests per Member per minute | `controlRequestsPerMemberPerMinute` (configured) | 12 |
| New messages per Member per day | `newAppendsPerMemberPerDay` (configured) | 120 |
| Retention | `minimumRetentionSeconds` (configured) | 7 776 000 |
| Live Circles in the namespace | `namespaceCapacity.maxLiveCircles` (configured) | 100 |
| CircleIDs ever reserved | `namespaceCapacity.maxLifetimeCircleIDs` (configured; removed by E04) | 10 000 |

The Swift development provider (`Circle-SDK/provider`, `ServiceOffer.swift`) and the Node harness both read these values from the capabilities document the operator supplies. So question 1 is answered: **the per-Circle and per-Member limits are configurable and are part of the protocol.** Once a Circle exists, everything a Member can do is bounded by them. The worst-case retained storage is `maxLiveCircles × maxRetainedPayloadBytes` (1.6 GiB with the fixture values).

## 3. The gap: creating Circles is unbounded per caller

Creating a Circle needs no prior relationship with the provider. The creator generates all keys locally, and a valid descriptor plus a creator proof is enough (CDA-0001 §4.2). RL-001 §3 requires "pre-authentication global/network protections" against "anonymous formation attempts", but specifies none. The consequences for a bot that knows the address:

1. **Live slots.** A provisioned but never-activated Circle occupies a live slot for the full `pendingFormationSeconds` (86 400 s). A bot that holds all slot keys can also activate it and keep it live. With the fixture values, 100 requests fill the namespace for every legitimate user.
2. **Lifetime records are permanent.** The ID space itself cannot be exhausted: CircleIDs are fresh random 128-bit values (CDA-0001 §4.1), and an honest collision is negligible. What does run out is the operator's bookkeeping. RL-001 §6 forbids reuse of a CircleID, so every reserved ID leaves a permanent record that is never deleted. `maxLifetimeCircleIDs` is the configured ceiling on that record count, up to 2^53−1, not an address-space limit.
   - With the fixture value of 10 000, a bot can reach the ceiling within minutes. The operator must then move to a new origin, which strands every existing client pin.
   - A realistic configuration sets the ceiling very high. Each request then costs only permanent storage. Measured on 2026-12-11 with SQLite 3 (`WITHOUT ROWID`, 16-byte key, after `VACUUM`): about 21 bytes per bare CircleID, so 10^9 IDs need at least about 21 GB. A real record with state and times is larger.
   - Abuse therefore causes **unbounded, irreversible storage growth**, not exhaustion of the address space.
   - **Resolved by [CDA-E04](../errata/CDA-E04-provider-assigned-circle-ids.md)** (owner direction 2026-12-11): the provider generates the CircleID itself, so no client can resubmit an old ID and no permanent record is needed. `maxLifetimeCircleIDs` is removed. Items 1 and 3 remain and are the subject of this decision.
3. **Storage.** Each activated bot Circle can grow to `maxRetainedPayloadBytes`, at up to `8 × newAppendsPerMemberPerDay × 64 KiB` per day.

Per-Member rate limits do not help here, because the bot gets fresh Members with every Circle. **Circle creation is the only multiplier in the protocol**, and it is the place where admission has to sit. The acute risk is item 1 (live slots blocked within seconds). Item 2 is slow, but its damage cannot be undone.

## 4. Options for restricting creation to a client application

| Mechanism | What it proves | Can be forged? | Platforms |
|---|---|---|---|
| A. Static key or API key in the app binary | "Has the key" | Yes: extracted once, valid for good. Rotation breaks every installed version | all |
| B. Operator-issued enrollment tokens | "Received a token from the operator" | Can be revoked and quota-limited individually, but can be passed on | all, especially Linux and open source |
| C. Apple App Attest | Unmodified binary with this Team ID and bundle ID, key in the Secure Enclave | Not in practice. Checked offline against Apple's App Attestation root | iOS, iPadOS; macOS only where `isSupported` |
| D. Android Key Attestation | Package name and signing certificate of the app, key in TEE or StrongBox | Not in practice with hardware attestation. Checked offline against Google's attestation roots plus the published revocation list | Android, also outside Google Play |
| D′. Play Integrity | Also: installed from Play, device integrity | No, but needs a Google Cloud project, Play distribution and an online call | Android with Play |
| E. mTLS client certificate | Like A | Like A, with more operating effort | all |

No mechanism makes an open-source Linux client unforgeable. Attestation (C, D) proves the genuine app on genuine hardware. It does not bound how many keys one real device can create: an attacker can still drive real devices with the genuine app. Attestation raises the cost of an attack. The issuance quotas and the global issuance rate (CA-001 §4.5) bound how fast an attack can go. A hard per-device bound would need online vendor services (Apple DeviceCheck bits, Play Integrity device signals). CA-001 leaves those to the operator as an attester policy and does not require them.

## 5. Privacy: an attestation key must not become a cross-Circle identifier

An App Attest or Keystore key is a stable per-installation identifier. If the provider saw it on every new Circle, it could link all Circles of one installation. That contradicts CDA-0001 §1.2 and E01 (no global identity, Push subscriptions only per Circle).

CA-001 therefore separates proof from use, with **Privacy Pass** (RFC 9576 architecture, RFC 9577 token format, RFC 9578 publicly verifiable issuance with blind RSA, RFC 9474):

1. The client proves once that it is an admitted client and receives blind-signed tokens.
2. When it creates a Circle, it presents one token.

The provider can check that the token is genuine and unused, but cannot link it to the attestation that obtained it.

## 6. Where the check sits: performance and architecture

### 6.1 Measured cryptographic cost

OpenSSL 3.0.13 `speed`, container with 4 vCPU Intel Xeon 2.30 GHz, single thread, 2-second runs, 2026-12-11. These are operation costs only, not a provider benchmark.

| Operation | Per operation | Where it occurs |
|---|---:|---|
| Ed25519 verify | ≈ 90 µs (11 085/s) | **today, every CDA request** |
| ECDSA P-256 verify | ≈ 66 µs (15 199/s) | App Attest assertion |
| ECDSA P-384 verify | ≈ 485 µs (2 063/s) | App Attest certificate chain (2 signatures ≈ 1 ms), new Android roots |
| RSA-2048 verify | ≈ 15 µs (64 860/s) | Privacy Pass token redemption |
| RSA-2048 sign | ≈ 286 µs (3 500/s) | Privacy Pass issuance, per token |

Not measured: device-side cost (Secure Enclave or Keystore signature per assertion, battery) and the provider's end-to-end latency. Both are part of the S14b qualification on real devices.

### 6.2 Comparison

| | Check at creation (and optionally at activation) | Check on every request |
|---|---|---|
| Server CPU | One token verify (≈ 15 µs) per new Circle; issuance ≈ 1 ms per attestation plus 0.3 ms per token | One more signature check per request (+≈ 66 µs next to 90 µs Ed25519), on every Head/Fetch/Append |
| Server state | Spent-token set, bounded by tokens issued per key period | A counter per installation, updated on every request: a **namespace-wide hot row**. It needs cross-Circle coordination, which breaks per-Circle sharding (one Durable Object per Circle in CircleCloudflare) |
| Privacy | Unlinkable (blind tokens) | The installation key appears in every Circle; the provider can link them all |
| Device | One attestation or assertion per token refill | A Secure Enclave or Keystore operation per request; Play Integrity is impossible per request (quotas, hundreds of ms) |
| Linux / enrollment token | Works | Meaningless (a bearer secret on every request) |
| **Extra DoS protection** | Closes §3 | **None beyond creation checks**: after creation, all work per Circle is already bounded by RL-001 per Member and per Circle |

### 6.3 Conclusion

Check at creation. Make the check at each Member's activation an operator option: it ensures that every client in the Circle is admitted, at the cost of one token per Member. Never check per request.

## 7. Envelope deployments (outside CDA)

An operator who wants user management or an access gateway in front of the provider (Cloudflare Access, a reverse proxy with OIDC, mTLS) can do so without this profile. CDA-AP-001 §13 already says: "Proxy authentication at its own hop is not a CDA credential." The non-normative blueprint [CDA-02B](../design-notes/CDA-02B-deployment-envelope.md) describes the rules that keep CDA working behind such an envelope:

- no `Authorization` or `Cookie` header;
- no rewriting (D14);
- envelope fields must not collide with CDA fields;
- the operator, not CDA, is responsible for the linkability the envelope creates.

## 8. Decisions requested from the owner

1. **Profile.** Adopt CA-001 as an optional profile via erratum E03, applied together with E04 in edition 0.1.0-draft.21 (owner direction 2026-12-11). *Recommendation: yes.*
2. **Scope.** Creation required whenever the profile is advertised; activation as an operator option (`required: ["provision","activation"]`); never per request. *Recommendation: yes.*
3. **Tokens.** Privacy Pass blind RSA (RFC 9578 token type 0x0002) from the start, not a simpler linkable ticket. *Recommendation: yes.* Changing later would break the protocol, and linkability is a real leak.
4. **Attesters in V1 of the profile.** `apple-app-attest`, `android-key-attestation`, `enrollment-token`. Play Integrity and DeviceCheck stay operator extensions outside the profile. *Recommendation: yes.*
5. **Creation rate in the protocol.** Advertise a namespace-wide `newCirclesPerHour` under the profile (CA-001 §2) so that even an admitted attacker cannot exhaust the lifetime IDs quickly. *Recommendation: yes.*

## 9. Not claimed

No conformance, qualification or deployment claim. Device-side attestation and the provider implementation are NOT_RUN. Only the operation costs in §6.1 were measured.
