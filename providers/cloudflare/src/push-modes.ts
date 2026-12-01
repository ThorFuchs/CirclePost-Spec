/**
 * CDA-PM-001 pure APNs/FCM payload mapper.
 * It does not perform HTTP, hold credentials, or implement a native adapter.
 * Config is trusted, deployment-pinned CDA-PT-001 audience configuration.
 */
import type { PushContext, Mode } from "./push-protection.ts";

export const PUSH_HINT_TTL_SECONDS=3600;
export const PUSH_EVENT="circle.activity" as const;
export const ALERT_COLLAPSE_ID="cda-alert";
export const WAKEUP_COLLAPSE_ID="cda-wakeup";
export const ALERT_TITLE_KEY="CDA_ACTIVITY_TITLE";
export const ALERT_BODY_KEY="CDA_ACTIVITY_BODY";
export const ANDROID_CHANNEL_ID="cda_activity";
const ID=/^[A-Za-z0-9_-]{21}[AQgw]$/;
const TOPIC=/^[A-Za-z0-9.-]{1,255}$/;
const PROJECT=/^[a-z][a-z0-9-]{4,29}$/;
const PACKAGE=/^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$/;
function time(now:number):string{
  if(!Number.isSafeInteger(now)||now<0)throw new Error("invalid Push time");
  const expires=now+PUSH_HINT_TTL_SECONDS;
  if(!Number.isSafeInteger(expires))throw new Error("invalid Push expiry");
  return String(expires);
}
function base(c:PushContext,platform:"apns"|"fcm",token:string,now:number,audienceID:string){
  const expires=time(now);
  if(c.platform!==platform||c.audienceID!==audienceID||!ID.test(audienceID)||
     ![c.circleID,c.memberID,c.subscriptionID,c.generation].every(v=>typeof v==="string"&&ID.test(v))||
     !token||typeof token!=="string"||/[\u0000-\u001f\u007f]/.test(token))throw new Error("invalid Push mapping context");
  if(c.mode!=="generic-alert"&&c.mode!=="background-wakeup")throw new Error("unsupported Push mode");
  return {expires,mode:c.mode as Mode};
}
export interface APNsAudienceConfig {audienceID:string;topic:string;environment:"sandbox"|"production"}
export interface FcmAudienceConfig {audienceID:string;projectID:string;androidPackageName:string;androidChannelID:string}
export interface APNsRequest {
  environment:"sandbox"|"production";deviceToken:string;
  headers:Record<string,string>;
  payload:Record<string,unknown>;
}
export interface FcmRequest {
  projectID:string;
  message:Record<string,unknown>;
}
export function buildAPNsRequest(c:PushContext,deviceToken:string,now:number,config:APNsAudienceConfig):APNsRequest{
  const {expires,mode}=base(c,"apns",deviceToken,now,config.audienceID);
  if(!TOPIC.test(config.topic)||!(config.environment==="sandbox"||config.environment==="production"))throw new Error("invalid APNs audience config");
  const visible=mode==="generic-alert";
  const headers={
    "apns-topic":config.topic,
    "apns-push-type":visible?"alert":"background",
    "apns-priority":"5",
    "apns-expiration":expires,
    "apns-collapse-id":visible?ALERT_COLLAPSE_ID:WAKEUP_COLLAPSE_ID
  };
  const payload=visible
    ? {aps:{alert:{"title-loc-key":ALERT_TITLE_KEY,"loc-key":ALERT_BODY_KEY}},event:PUSH_EVENT}
    : {aps:{"content-available":1},event:PUSH_EVENT};
  return {environment:config.environment,deviceToken,headers,payload};
}
export function buildFcmRequest(c:PushContext,registrationToken:string,now:number,config:FcmAudienceConfig):FcmRequest{
  const {mode}=base(c,"fcm",registrationToken,now,config.audienceID);
  if(!PROJECT.test(config.projectID)||!PACKAGE.test(config.androidPackageName)||config.androidChannelID!==ANDROID_CHANNEL_ID)throw new Error("invalid FCM audience config");
  const android:Record<string,unknown>={
    priority:"normal",
    ttl:PUSH_HINT_TTL_SECONDS+"s",
    restricted_package_name:config.androidPackageName
  };
  if(mode==="generic-alert"){
    android.notification={
      title_loc_key:ALERT_TITLE_KEY,
      body_loc_key:ALERT_BODY_KEY,
      tag:ALERT_COLLAPSE_ID,
      channel_id:config.androidChannelID,
      notification_priority:"PRIORITY_LOW",
      visibility:"PRIVATE"
    };
  }else{
    android.collapse_key=WAKEUP_COLLAPSE_ID;
  }
  return {
    projectID:config.projectID,
    message:{token:registrationToken,data:{event:PUSH_EVENT},android}
  };
}
