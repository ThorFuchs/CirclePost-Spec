import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { buildAPNsRequest, buildFcmRequest, PUSH_EVENT, PUSH_HINT_TTL_SECONDS, ALERT_COLLAPSE_ID, WAKEUP_COLLAPSE_ID, ALERT_TITLE_KEY, ALERT_BODY_KEY, ANDROID_CHANNEL_ID } from "../conformance/model/push-modes.ts";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixtures={apnsAlert:await read("test-vectors/fixtures/push-apns-generic-alert.json"),apnsWake:await read("test-vectors/fixtures/push-apns-background-wakeup.json"),fcmAlert:await read("test-vectors/fixtures/push-fcm-generic-alert.json"),fcmWake:await read("test-vectors/fixtures/push-fcm-background-wakeup.json"),localization:await read("test-vectors/fixtures/push-mode-localization.json"),cap:await read("test-vectors/fixtures/capabilities-push.json"),core:await read("test-vectors/fixtures/capabilities-core.json")};
const api=await read("schemas/openapi/circlepost-v1.json"),pm=await readFile(new URL("../spec/profiles/CP-PM-001-push-modes.md",import.meta.url),"utf8");
const now=1796142000,tokenA=fixtures.apnsAlert.deviceToken,tokenF=fixtures.fcmAlert.message.fid,topic="com.example.circlepost";
const audience="BAQEBAQEBAQEBAQEBAQEBA",id="AQEBAQEBAQEBAQEBAQEBAQ";
const apnsConfig={audienceID:audience,topic,environment:"production"};
const fcmConfig={audienceID:audience,projectID:"circlepost-synthetic-project",androidPackageName:"com.example.circlepost",androidChannelID:ANDROID_CHANNEL_ID};
const input=(token,mode)=>({token,mode,event:{event:PUSH_EVENT}});
assert.equal(PUSH_EVENT,"circlepost.activity");assert.equal(PUSH_HINT_TTL_SECONDS,3600);
assert.deepEqual(fixtures.cap.push.modes,["generic-alert","background-wakeup"]);
assert.deepEqual(fixtures.core.push,{supported:false});
assert.deepEqual(fixtures.localization.keys,{[ALERT_TITLE_KEY]:"New activity",[ALERT_BODY_KEY]:"Open the app to check."});
const {mode:apnsAlertMode,...apnsAlertRequest}=fixtures.apnsAlert;assert.equal(apnsAlertMode,"generic-alert");assert.deepEqual(apnsAlertRequest,buildAPNsRequest(input(tokenA,"generic-alert"),now,apnsConfig));
const {mode:apnsWakeMode,...apnsWakeRequest}=fixtures.apnsWake;assert.equal(apnsWakeMode,"background-wakeup");assert.deepEqual(apnsWakeRequest,buildAPNsRequest(input(tokenA,"background-wakeup"),now,apnsConfig));
const {mode:fcmAlertMode,...fcmAlertRequest}=fixtures.fcmAlert;assert.equal(fcmAlertMode,"generic-alert");assert.deepEqual(fcmAlertRequest,buildFcmRequest(input(tokenF,"generic-alert"),now,fcmConfig));
const {mode:fcmWakeMode,...fcmWakeRequest}=fixtures.fcmWake;assert.equal(fcmWakeMode,"background-wakeup");assert.deepEqual(fcmWakeRequest,buildFcmRequest(input(tokenF,"background-wakeup"),now,fcmConfig));
const pushSchema=api.components.schemas.Capabilities.properties.push;
assert(pushSchema.properties.modes.items.enum.includes("generic-alert")&&pushSchema.properties.modes.items.enum.includes("background-wakeup"));
assert(api.components.schemas.PushSubscription.properties.mode.enum.includes("generic-alert")&&api.components.schemas.PushSubscription.properties.mode.enum.includes("background-wakeup"));
assert.equal(api.info.version,"0.1.0-draft.23");
assert(pm.includes("apns-push-type: background")&&pm.includes("priority: normal")&&pm.includes("circlepost-wakeup"));
assert(!pm.includes("priority: NORMAL"));
assert(pm.includes("message.fid")&&pm.includes("message.token")&&pm.includes("deprecated")&&pm.includes("Firebase Installation ID"));
assert.equal(fixtures.apnsAlert.headers["apns-push-type"],"alert");
assert.equal(fixtures.apnsWake.headers["apns-push-type"],"background");
assert.equal(fixtures.apnsAlert.headers["apns-priority"],"5");
assert.equal(fixtures.apnsWake.headers["apns-priority"],"5");
assert.equal(fixtures.apnsAlert.headers["apns-expiration"],String(now+3600));
assert.equal(fixtures.apnsWake.headers["apns-expiration"],String(now+3600));
assert.equal(fixtures.apnsAlert.headers["apns-collapse-id"],ALERT_COLLAPSE_ID);
assert.equal(fixtures.apnsWake.headers["apns-collapse-id"],WAKEUP_COLLAPSE_ID);
assert.deepEqual(fixtures.apnsAlert.payload.aps.alert,{"title-loc-key":ALERT_TITLE_KEY,"loc-key":ALERT_BODY_KEY});
assert.deepEqual(fixtures.apnsWake.payload.aps,{"content-available":1});
assert.deepEqual(fixtures.fcmAlert.message.data,{event:PUSH_EVENT});
assert.deepEqual(fixtures.fcmWake.message.data,{event:PUSH_EVENT});
for(const x of [fixtures.fcmAlert,fixtures.fcmWake]){
 assert.equal(x.message.android.priority,"normal");
 assert.equal(x.message.android.ttl,"3600s");
 assert.equal(x.message.android.restricted_package_name,"com.example.circlepost");
}
assert.deepEqual(fixtures.fcmAlert.message.android.notification,{title_loc_key:ALERT_TITLE_KEY,body_loc_key:ALERT_BODY_KEY,tag:ALERT_COLLAPSE_ID,channel_id:ANDROID_CHANNEL_ID,notification_priority:"PRIORITY_LOW",visibility:"PRIVATE"});
assert.equal(fixtures.fcmAlert.message.android.collapse_key,undefined);
assert.equal(fixtures.fcmWake.message.android.collapse_key,WAKEUP_COLLAPSE_ID);
assert.equal(fixtures.fcmWake.message.android.notification,undefined);
assert.equal(fixtures.fcmAlert.message.notification,undefined);
assert.equal(fixtures.fcmWake.message.notification,undefined);
const forbidden=new Set(["circleID","memberID","subscriptionID","messageID","sender","cursor","sequence","count","content","preview","sound","badge","thread-id","category","click_action","image","event_time","notification_count","url","deepLink"]);
function scan(v,path="payload"){
 if(v&&typeof v==="object")for(const [k,x] of Object.entries(v)){assert(!forbidden.has(k),path+" leaks "+k);scan(x,path+"."+k);}
}
for(const v of [fixtures.apnsAlert.payload,fixtures.apnsWake.payload,fixtures.fcmAlert.message.data,fixtures.fcmAlert.message.android.notification,fixtures.fcmWake.message.data])scan(v);
for(const x of [fixtures.fcmAlert,fixtures.fcmWake]){
 assert.equal(x.message.fid,tokenF);
 assert(!Object.hasOwn(x.message,"token")&&!Object.hasOwn(x.message,"topic")&&!Object.hasOwn(x.message,"condition"));
}
assert.throws(()=>buildAPNsRequest({...input(tokenA,"generic-alert"),circleID:id},now,apnsConfig));
assert.throws(()=>buildFcmRequest({...input(tokenF,"generic-alert"),audienceID:audience},now,fcmConfig));
assert.throws(()=>buildFcmRequest({...input(tokenF,"generic-alert"),event:{event:PUSH_EVENT,circleID:id}},now,fcmConfig));
assert.throws(()=>buildAPNsRequest(input(tokenA,"generic-alert"),now,{...apnsConfig,audienceID:"bad"}));
for(const bad of ["","a","AABB","aa/bb","aa?bb","aa\n","aa%bb"])assert.throws(()=>buildAPNsRequest(input(bad,"generic-alert"),now,apnsConfig));
assert.throws(()=>buildAPNsRequest(input(tokenA,"generic-alert"),now,{...apnsConfig,topic:"bad\nheader"}));
assert.throws(()=>buildAPNsRequest(input(tokenA,"generic-alert"),Number.MAX_SAFE_INTEGER,apnsConfig));
assert.throws(()=>buildFcmRequest(input(tokenF,"background-wakeup"),now,{...fcmConfig,projectID:"../bad"}));
assert.throws(()=>buildFcmRequest(input(tokenF,"background-wakeup"),now,{...fcmConfig,androidPackageName:"com.example\n"}));
assert.throws(()=>buildFcmRequest(input(tokenF,"background-wakeup"),now,{...fcmConfig,androidChannelID:"member-selected"}));
assert.throws(()=>buildFcmRequest(input("","background-wakeup"),now,fcmConfig));
console.log("PASS CP-PM-001: 2 modes x APNs/FCM exact payload fixtures, FID-only direct Android target, narrow native input, one-hour TTL, distinct static collapse identifiers (not queue isolation), localized alert keys, silent wake-up, target/config/privacy negatives.");
console.log("NOT_RUN actual APNs/FCM network, credentials, FID registration, real platform error mapping, device behavior or production qualification.");
