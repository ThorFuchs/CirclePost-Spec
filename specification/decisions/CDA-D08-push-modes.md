# CDA-D08 — Two non-urgent Push modes

**Historical decision record:** preserved verbatim from [draft.19 custody](https://github.com/ThorFuchs/Circle-Delivery-API/blob/e25df68cc79bd21aba9b4ee95c71f3366aa18276/specification/decisions/CDA-D08-push-modes.md); current draft.20 profiles control explicitly migrated CR-W02 behavior. No new ratification.

**Status:** Proposed decision for review, not sealed.  
**Date:** 2026-12-01  
**Contract:** [CDA-PM-001](../profiles/CDA-PM-001-push-modes.md)

## Product constraints

Push is a disposable, content-free hint. It does not transport messages, identify changed Circles, establish delivery or replace authenticated Pull. The local application owns Circle identity, state reconciliation, localization and detailed presentation. OS permission and background execution policy always win. Push absence/failure cannot affect Core.

## Candidate V1 mode set

Exactly two modes, each fixed per subscription:
1. `generic-alert`: non-urgent visible OS notification with only app-bundled generic localized title/body keys. No sound, badge, Circle-specific title, sender, preview, count, action or deep link. Tap launches the application; it Pulls all relevant Circles.
2. `background-wakeup`: silent data-only event to schedule a best-effort Pull. No notification object or visible presentation. No immediate-execution promise.

Both use a 3600-second native hint lifetime and non-urgent priority. APNs alert/background priority 5; FCM Android stable HTTP v1 AndroidConfig normal priority. FCM AndroidConfigV2 is not adopted while preview/pre-GA. iOS background requires the app remote-notification capability and can be throttled; Android normal priority may be delayed in Doze.

Two fixed app-wide collapse groups: `cda-alert` and `cda-wakeup`. No per-Circle collapse IDs, notification threads, topics, routes or token index. Platforms may replace pending hints within one mode; the application always Pulls. Keep modes separate to avoid a silent wake-up replacing a visible alert. One low-importance Android channel, app-owned localized resources and user settings control visible presentation.

These are proposed defaults, not separately owner-approved choices or native delivery guarantees. Actual platform and device behavior, notification permissions, background modes, credentials, FCM/APNs error classification and real Pull reconciliation require qualification. No additional Push mode or urgency class in V1.

**AC-01 clarification (2026-12-02):** the two fixed mode identifiers remain distinct, but native offline storage and delivery may displace either mode. CDA-PM-001 draft.2 corrects the earlier separation wording using current vendor documentation; no mapping field or TTL changed. This is not a native qualification claim.

**AC-04 follow-up (2026-12-02):** CDA-AC04 and CDA-PM-001 draft.3 replace the historical FCM message.token mapping with registered FID and message.fid, require explicit targetProfile and narrow the mapper boundary. Distinct identifiers remain best-effort, not native offline-queue isolation. No actual platform qualification.
