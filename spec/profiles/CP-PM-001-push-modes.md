# CP-PM-001 — Push modes and native platform mapping

**Status:** Normative profile of the optional module CP-PUSH, frozen with this edition; it changes only through numbered errata. Independent review (OI-08) open. Not a qualification.  
**Version:** 1.0-draft.3  
**Date:** 2026-12-01

CP-PUSH is a disposable hint over a native platform service. Core Pull is authoritative. This profile defines exactly two modes and their native mappings; it does not promise device delivery, display, execution, ordering or a read receipt. A Delivery Service MAY omit Push entirely. Positive capability advertises the exact platform/mode combinations it has implemented and qualified; the `platforms` × `modes` lists denote the supported Cartesian product. A client MUST NOT register an unadvertised combination.

## 1. Shared contract

A subscription selects exactly one mode, fixed until an authorized PUT of the same subscriptionID creates a fresh protected generation. A mode change invalidates pending work for the prior generation. The logical event is exactly `circlepost.activity`. No mode may include CircleID, MemberID, subscriptionID, MessageID, sender, cursor, sequence, count, MLS state, ciphertext, application data, urgency, location, user identity or per-Circle route.

Both modes use a platform hint lifetime of 3600 seconds, measured from the actual admitted dispatch, not retained as queued work. APNs receives `apns-expiration = now + 3600` UTC Unix seconds; FCM receives TTL `3600s`. APNs expiry is best-effort, not a hard delivery cutoff. A late hint is harmless: the client performs current authenticated Pull. A hint never extends CirclePost's configured logical retention.

Two fixed, deployment-wide collapse groups exist:
- `circlepost-alert` for generic-alert;
- `circlepost-wakeup` for background-wakeup.

They are identical across every Circle and subscription for the same native app audience. They MUST NOT contain Circle/member identity or be configurable by a Member. A platform may replace an undelivered prior hint in the same mode group; this is intended. The two identifiers remain distinct, but native offline storage is not guaranteed to be separated by mode. APNs documents one stored notification per app bundle ID/device when immediate delivery is unavailable. FCM notification tags replace displayed notifications and do not establish an independent pending-message queue. Either mode may be displaced, delayed or dropped. Both are hints only. The Delivery Service does not compare/de-duplicate tokens across Circles. Native platform coalescing operates on each target token. FCM uses one collapse key for background data and one Android notification tag for displayed alerts; it stays below the four-collapse-key limit.

The application MUST also Pull on launch, foreground activation and explicit refresh. It MUST NOT depend on receiving every Push. Duplicate, reordered, delayed, coalesced or absent hints are normal. On receipt the client schedules a bounded Pull/reconciliation; it MUST NOT infer which Circle changed. For generic-alert a tap opens the normal application launch, without a deep link or Circle selection. The app decides what Circle-specific information to show only after local state and Pull are reconciled.

## 2. generic-alert — non-urgent visible alert

This mode is a generic, user-visible OS notification. The only text comes from two localization resources bundled by the client application:
- `CIRCLEPOST_ACTIVITY_TITLE`, English fallback: "New activity";
- `CIRCLEPOST_ACTIVITY_BODY`, English fallback: "Open the app to check.".

The Delivery Service sends only localization keys. It MUST NOT send literal user-generated text, a Circle name, participant name, preview, message count, badge, action, URL, image, category, thread ID or sound. Apple APNs uses `aps.alert.title-loc-key` and `aps.alert.loc-key`; FCM Android uses `title_loc_key` and `body_loc_key`. The event `circlepost.activity` may be included as the sole fixed custom data field for foreground handling. No other custom data.

APNs direct mapping:
- `apns-push-type: alert`;
- `apns-priority: 5` (non-immediate);
- `apns-expiration: now + 3600`;
- `apns-collapse-id: circlepost-alert`;
- `apns-topic` is the fixed app bundle ID from the trusted deployment audience, never request input;
- payload `aps.alert` contains only the two localization keys, plus the fixed outer `event` field.

FCM HTTP v1 mapping:
- Android uses explicit `android.priority: normal`, `android.ttl: 3600s`, and the audience-pinned `restricted_package_name`;
- Android notification uses `title_loc_key: CIRCLEPOST_ACTIVITY_TITLE`, `body_loc_key: CIRCLEPOST_ACTIVITY_BODY`, `tag: circlepost-alert`, audience-pinned `channel_id: circlepost_activity`, `notification_priority: PRIORITY_LOW`, and `visibility: PRIVATE`. It sets no sound, default sound, vibration, badge count, click action, image or event time;
- `data`, if present for foreground event handling, contains exactly `event: circlepost.activity`. No top-level common notification, extra data or user-specific text is required.

The Android application MUST create `circlepost_activity` before registration/receipt, with low channel importance and no configured sound/vibration. The user may change OS channel/notification settings. For Apple platforms no sound or badge is requested. User authorization is required for visible notification presentation; denial or disabling notifications MUST NOT affect Pull/Core. Foreground presentation remains application-controlled. Background presentation is OS-controlled and may be suppressed by settings.

## 3. background-wakeup — silent best-effort hint

This mode MUST NOT cause a user-visible notification or interaction. It carries only the fixed event and asks the app to schedule a best-effort Pull when the OS permits. It does not imply immediate background execution.

APNs direct mapping:
- `apns-push-type: background`;
- `apns-priority: 5`;
- `apns-expiration: now + 3600`;
- `apns-collapse-id: circlepost-wakeup`;
- `aps` contains exactly `content-available: 1`; the sole custom top-level field is `event: circlepost.activity`. No alert, sound, badge, category or thread ID.
- The app must have the remote-notification background capability enabled. OS policy, Low Power Mode, user force-quit and system throttling can delay or suppress delivery/execution.

FCM HTTP v1 mapping:
- Android uses explicit `android.priority: normal`, `android.ttl: 3600s`, the pinned `restricted_package_name` and `android.collapse_key: circlepost-wakeup`;
- Android is data-only: `data` contains exactly `event: circlepost.activity`; there MUST NOT be an `android.notification` or common `notification` object;
- Android background callbacks MUST perform only bounded immediate work and schedule durable background work as allowed by the platform; do not hold the FCM callback open for an unbounded Pull.

Normal priority may be delayed during Android Doze. Apple background pushes may be throttled, coalesced or dropped. A client MUST reconcile on next launch/foreground even if it never receives a background callback. No high-priority, time-critical or emergency wake-up mode exists in V1.

## 4. Native isolation, configuration and platform boundaries

All native endpoints, APNs topic/environment, FCM project, Android package, channel ID, localization resource keys and credentials are trusted deployment configuration pinned to the CP-PT-001 audience. They are never supplied or overridden by a Member. APNs endpoints are fixed to the configured sandbox or production service; FCM sends only to the configured project HTTP v1 endpoint. No user-supplied URL, topic, project, package, collapse identifier or native credential.

The adapter receives only the decrypted destination token, selected mode and fixed event, plus its own static credentials/audience. It maps the event according to this profile. Native request and error details are never returned to the Member. Only the CP-PT-001 section 6 normalized outcomes reach generation handling; a native invalidation candidate is not automatic deletion. APNs/FCM acceptance does not prove receipt/display. An invalid-token outcome is definitive only under the service-specific response classification; transient, authentication, rate-limit and server errors never delete a subscription.

FCM V1 uses the stable HTTP v1 `android` configuration with explicit normal priority. The AndroidConfigV2 API is not used while it remains a Preview/pre-GA offering; a future adoption requires GA status, a reviewed mapping and new qualification. No FCM HIGH priority or AndroidConfigV2 RemoteNotification urgency bypass. The low Android notification-channel importance is a client-side user-presentation choice, not a transport delivery guarantee.

Push is optional per platform/mode. iOS/macOS, Android versions, notification permission, background capability, channel setup and power policy vary. The Delivery Service MUST advertise only platform/mode combinations that it has tested on actual supported devices. Unsupported platform/mode returns 422 `circlepost.push_configuration_unsupported` on registration. Unsupported Push implementation remains 501 `circlepost.feature_unavailable`; neither changes Core behavior.

## 5. Qualification

CP-P013–P024 and CP-PT-001 witnesses apply. Payload mapper/fixture tests are contract tests, not APNs/FCM network or device qualification. Actual APNs sandbox/production, FCM project credentials, iOS/macOS alert and background callbacks, Android notification permission/channel/Doze behavior, app localization, stale/late/collapsed hints, OS versions, platform error classification and real device Pull reconciliation remain required. No delivery guarantee or production conformance claim follows from a mapper test.


**Platform limitation clarification:** https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns and https://firebase.google.com/docs/cloud-messaging/customize-messages/collapsible-message-types (reviewed 2026-12-02). No native coalescing isolation or delivery guarantee is made.

## 6. Registered installation targets and client scheduling (AC-04 candidate)

For positive Push, targetProfile=circlepost-native-target-v1 is required. APNs direct target is the current device token for the pinned application topic and environment, supplied by the platform and encoded by the client as lowercase hexadecimal bytes. Android FCM target is the Firebase Installation ID (FID) of an app instance successfully registered with FCM, not a legacy FCM registration token or an arbitrary FIS ID. Require a reviewed pinned Firebase Android Messaging SDK supporting registration via FID: enable firebase_messaging_installation_id_enabled, use FirebaseMessaging.register() and the FirebaseMessagingService.onRegistered callback, and update the Circle-local subscription when registration changes. A FID retrieved without FCM registration is not sufficient evidence. Direct send uses HTTP v1 message.fid exclusively, never message.token (deprecated), topic or condition. AndroidConfig remains the stable android mapping above, not preview android_v2. Apple uses direct APNs only, not FCM-to-Apple. No silent target conversion or fallback, no Firebase account or shared user database. Disable FCM auto-init before explicit optional Push enablement and qualify actual SDK metadata collection, unregister and opt-out behavior; Pull-only operation MUST NOT depend on Firebase registration. FID and APNs routing tokens are sensitive installation metadata, not human identity or MLS credentials.

Client registration changes use the same subscription ID and fresh generation under serialized local control. On launch/foreground, reconcile pending registration intent and platform state when enabled; permission loss/disablement stops local dependence on Push, requests unregister from active Circles when authorized and prevents new registration. The unregister request is a durable local intent per Circle: it survives restart and is retried with bounded backoff at later reconciliation opportunities while Push stays disabled, until 204, verified closure, loss of authorization or local abandonment. Until 204 or verified closure the client MUST NOT present the remote subscription as removed. An app that was removed or can no longer authenticate cannot guarantee removal; Pull is unaffected. A previously admitted native request may still arrive; no immediate recall guarantee. No hidden per-Circle routing in the event.

A single app-wide bounded reconciliation scheduler receives launch, foreground, explicit refresh, locally scheduled opportunity and generic Push hints. It sets an app-local dirty flag and enumerates locally known eligible Circles in fair bounded batches, without querying a global installation index or deriving any Circle from the hint. A hint during an active pass marks another pass needed, not another parallel per-Circle writer. Clear dirty at start of a pass; if interrupted persist a pending opportunity where platform permits, never clear pending work just because a callback ended. Each pass uses per-Circle serialized MLS state, fresh proof, bounded pages and execution deadline; respect Retry-After and backoff/jitter. Persist each verified processing disposition/cursor atomically; cancellation before commit leaves prior durable state. Head movement or backlog schedules another opportunity; no unbounded callback loop. Proposed witness limits: at most 4 Circle visits and 4 Fetch pages per pass, no more than 20 seconds of work or remaining OS allowance, whichever is smaller, measured using nonregressing monotonic elapsed time (not wall clock); incomplete work remains pending, no guaranteed scheduling or fairness under OS denial. A background callback never displays a notification itself for background-wakeup. A generic alert tap opens normal UI. No reliance on Push, no implied receipt, no separate offline queue guarantee. Device tests MUST cover no permissions, disabled/force-quit app, Doze/low-power, token/FID replacement, both modes coalesced/lost, stale arrival after closure, interrupted catch-up and explicit refresh.

References (reviewed 2026-12-02): https://firebase.google.com/docs/reference/fcm/rest/v1/projects.messages ; https://firebase.google.com/docs/reference/android/com/google/firebase/messaging/FirebaseMessaging ; https://firebase.google.com/docs/reference/android/com/google/firebase/messaging/FirebaseMessagingService ; https://firebase.google.com/docs/cloud-messaging/error-codes ; https://developer.apple.com/documentation/usernotifications/handling-notification-responses-from-apns ; https://developer.apple.com/documentation/usernotifications/pushing-background-updates-to-your-app . No vendor or SDK execution is claimed.

