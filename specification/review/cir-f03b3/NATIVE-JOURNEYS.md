# CIR-F03B-3/UX — Native asynchronous formation journey

**Status:** Product-interaction design and qualification candidate for F03A-10. No app UI, device or platform transport has been executed.

## 1. Normative user-facing safety properties

There are exactly **n−1 direct initiator-to-invitee personal pairing relationships**, n in 2..8. Each pair requires two independently verified device-origin QR objects and an explicit invitee acceptance of the complete frozen intended roster. Scanning is not consent, share-sheet completion is not recipient delivery, a matching provider R is not proof of actual MLS validation, and a Member's signed readiness is not itself global Active.

UI labels MUST distinguish (i) intended but not paired, (ii) individually bound/accepted, (iii) fully qualified final roster, (iv) actual group verified locally, (v) collecting independent readiness, (vi) provider pending/awaiting activation, (vii) locally active and usable, (viii) stopped/unknown outcome, and (ix) verified closed/aborted/expired. Never show 'Ready to send', 'Everyone joined', 'Delivered' or 'Recovered' based solely on a scan, exported file, initiated OS share, generic 401/404, remote coordinator assertion or unverified group hash. A locally stopped client remains stopped after a matching remote active observation. Reveal the initiator-attested (not direct) relationship of other humans; duplicate display names are not cryptographic identity, so the UX must allow unambiguous human selection and explain the provenance.

Do not require users to type secret keys, copy hex, compare exporter values, handle individual MLS KeyPackages, understand the nonce/cursor, or manually align a 112-item list. No hidden online mailbox, server-owned acceptance, global account, automatic background sync or key directory. Users may choose a secure native share/import carrier, which must maintain the existing `cir-oob-v1` recipient-binding and all per-envelope validation.

## 2. Human journey and status trace

| Phase | Visible action / status | Cryptographic and lifecycle constraints |
|---|---|---|
| Create | Creator chooses full 2..8 intended roster, provider and policy; can edit only before first export | Freeze I/H before export, no hidden reduction on decline |
| Pair per invitee | Two direct QR observations under physically authenticated interaction; invited human reads full roster and accepts | 1800-second local session within H+7 days, canonical keys and challenge binding; no indirect trust claim for unseen people |
| Wait for peers | Progress counts intended/bound/declined, not online presence | No CDA reservation, no automatic new member, exact invite reissue only when unbound |
| Finalize | After all n qualified bindings, app guides protected artifact exchange | Fixed F/E 24 h, one revision-1 package per noncreator, full actual Welcome + single context, no retry with uncertain key state |
| Collect readiness | n distinct original signatures verified locally; show pending vs qualified | G01/G02 before own ready, G03 only after full set; no ordinary send or Fetch before provider Active |
| Activate | Creator provisions; each Member sends independently authenticated activation, may encounter bounded early unknown state | Exact status/own confirmation/stop check; no new endpoint or claimed remote liveness |
| Interrupted or stopped | Safe resume if exact protected current continuity; or explicit local stop and reconciliation | Distinguish abandoned vs provider-active; no automatic Leave and no unsafe restore |
| Unsupported recovery | Clear explanation and fresh Circle guidance, without old roster/history resurrection | Lost key/device reattachment CR-02 not admitted |

Native screens should expose accessible participant status, exact time cutoff without confusing 'today' vs device locale, retry/decline and actionable errors. Plan accessibility, dynamic type, offline/OS background restrictions, provider failure, same-name recognition, cancellation, and native iOS/Android file-URL handling. Do not claim 'open now' or availability for background transports.

## 3. Logical protocol cost (not human actions)

| Members | Direct pairs | QR observations | Pair OOB messages | Finalization OOB messages | Readiness deliveries | Total protected one-recipient transfers |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1 | 2 | 5 | 3 | 2 | 10 |
| 3 | 2 | 4 | 10 | 6 | 6 | 22 |
| 5 | 4 | 8 | 20 | 12 | 20 | 52 |
| 8 | 7 | 14 | 35 | 21 | 56 | 112 |

Formula: `5(n−1)+3(n−1)+n(n−1)=(n+8)(n−1)`; excludes retries, abort, QR, API operations and group-context verification. Envelopes are not taps, files or OS share-sheet dialogs. The interaction layer may orchestrate multiple transfers during an authenticated local session; native background transfer claims require actual evidence.

## 4. Minimality decision boundary

Prefer *no new protocol object, REST operation or additional client identity* for the first implementation. Existing individual `cir-oob-v1` envelopes preserve their signature/HPKE and exact retries. Grouping several such envelopes into an OS file, sharing one artifact per recipient, or coalescing UI steps is **a possible optimization, not admitted wire interoperability**. The first SDK must demonstrate an actually usable carrier over both platforms. If individual-envelope manual share/import at eight Members is intolerable, file a separate bounded carrier-batching contract with exact outer grammar, byte budget, independent inner verification, duplicate handling, crash/partial import, recipient isolation and native cross-platform vectors. No implicit unreviewed parser or identity service.

## 5. Acceptance protocol and measurements

Record full real walkthroughs for 2, 3, 5 and 8 humans, with Monday/Wednesday pairing, one invitee offline during finalization, duplicate share/import, late own acceptance, conflict, expiration, creator absence, cancelled OS share, device lock/restart, app force quit, OS file provider failure, unknown activation response and signed stopped/active reconciliation. Measure: user scans, explicit consents, OS sharing/import actions by person and phase, cryptographic envelope count, actual transfer bytes, task success, error recovery, accessibility and elapsed time. All tests are NOT_RUN until native builds and real participants/devices. No product UX PASS is inferred from logical arithmetic. `CFW02, CFW03, CFW14, CFW16, CFW31, CFW32` and `CDA-F107/M013/M019` are linked.

**Decision needed before product release:** a user must not have to perform one manual action per 112 logical encrypted transfers. If this fails, F03B-4 cannot claim end-to-end usable formation; design a minimal explicitly reviewed carrier solution rather than modifying CDA silently.
