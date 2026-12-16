// CIR-F02C review-only design projection; not switched in provider runtime.
/**
 * CDA-RL-001 pure resource policy. No HTTP, storage or auth is wired here.
 * Caller supplies current serialized state, trusted time and eligible proof.
 */
import { checkedSecond, deadline, RETENTION_SECONDS } from "./retention-policy.ts";
export const LIMITS = Object.freeze({
  "maxMembers": 8,
  "maxMessageBytes": 65536,
  "maxControlBodyBytes": 16384,
  "maxRequestTargetBytes": 4096,
  "maxRequestHeaderBytes": 16384,
  "maxPageSize": 100,
  "maxPagePayloadBytes": 524288,
  "maxRetainedMessages": 10000,
  "maxRetainedPayloadBytes": 16777216,
  "dataRequestsPerMemberPerMinute": 60,
  "controlRequestsPerMemberPerMinute": 12,
  "newAppendsPerMemberPerDay": 120,
  "maxLifetimeKeysPerMember": 64,
  "maxPushSubscriptionsPerMember": 1,
  "maxPushTokenBytes": 4096,
  "pendingFormationSeconds": 86400,
  "minimumRetentionSeconds": 7776000
});
export const MAX_LIVE_NONCES = LIMITS.maxMembers*(LIMITS.dataRequestsPerMemberPerMinute+LIMITS.controlRequestsPerMemberPerMinute)*6;
export type Lane = "data" | "control";
export type RateDecision = {kind:"admit";minute:number;data:number;control:number} | {kind:"deny";status:401|429;code:string;retryAfter?:number};
export interface MinuteUsage {minute:number;data:number;control:number}
export interface DayUsage {day:number;appends:number}
export interface RetainedUsageRow {bytes:number;storedAt:number}
function count(n:number,max:number):number {
  if(!Number.isSafeInteger(n)||n<0||n>max)throw new Error("invalid quota counter");
  return n;
}
export function bodyDecision(bytes:number,append:boolean) {
  count(bytes,Number.MAX_SAFE_INTEGER);
  if(append&&bytes===0)return {status:400,code:"cda.invalid_request"};
  if(bytes>(append?LIMITS.maxMessageBytes:LIMITS.maxControlBodyBytes))return {status:413,code:"cda.payload_too_large"};
  return {status:200};
}
export function ingressDecision(targetBytes:number,headerBytes:number){
  count(targetBytes,Number.MAX_SAFE_INTEGER);count(headerBytes,Number.MAX_SAFE_INTEGER);
  if(targetBytes>LIMITS.maxRequestTargetBytes)return 414;
  if(headerBytes>LIMITS.maxRequestHeaderBytes)return 431;
  return 200;
}
export function rosterDecision(size:number) {
  return Number.isSafeInteger(size)&&size>=2&&size<=LIMITS.maxMembers?200:422;
}
export function pageLimit(raw?:string):number {
  if(raw===undefined)return LIMITS.maxPageSize;
  if(!/^[1-9][0-9]*$/.test(raw)||raw.length>LIMITS.maxRequestTargetBytes||raw.trim()!==raw)throw new Error("invalid limit");
  return raw.length>3?LIMITS.maxPageSize:Math.min(Number(raw),LIMITS.maxPageSize);
}
export function pagePrefix(payloadLengths:readonly number[],rawLimit?:string) {
  if(payloadLengths.length>LIMITS.maxRetainedMessages)throw new Error("invalid suffix");
  const limit=pageLimit(rawLimit);
  let rows=0,bytes=0;
  for(const size of payloadLengths){
    if(count(size,LIMITS.maxMessageBytes)===0)throw new Error("empty retained message");
    if(rows>=limit||bytes+size>LIMITS.maxPagePayloadBytes)break;
    rows++;bytes+=size;
  }
  return {rows,bytes,hasMore:rows<payloadLengths.length};
}
export function proofAdmission(now:number,previous:MinuteUsage|undefined,lane:Lane,nonceAlreadyAccepted:boolean):RateDecision {
  const minute=Math.floor(checkedSecond(now)/60);
  if(previous){
    count(previous.minute,minute);count(previous.data,LIMITS.dataRequestsPerMemberPerMinute);count(previous.control,LIMITS.controlRequestsPerMemberPerMinute);
  }
  if(nonceAlreadyAccepted)return {kind:"deny",status:401,code:"cda.nonce_replayed"};
  const current=previous?.minute===minute?previous:{minute,data:0,control:0};
  const ceiling=lane==="data"?LIMITS.dataRequestsPerMemberPerMinute:LIMITS.controlRequestsPerMemberPerMinute;
  if(current[lane]>=ceiling)return {kind:"deny",status:429,code:"cda.rate_limited",retryAfter:60-now%60};
  return {kind:"admit",minute,data:current.data+(lane==="data"?1:0),control:current.control+(lane==="control"?1:0)};
}
/** Only call for genuinely new, valid IDs after trusted prefix expiry.
 * Full retained-suffix scan is a bounded design witness, not a production I/O strategy.
 */
export function newAppendAdmission(now:number,previous:DayUsage|undefined,rows:readonly RetainedUsageRow[],payloadBytes:number) {
  checkedSecond(now);
  if(bodyDecision(payloadBytes,true).status!==200)throw new Error("invalid new payload");
  const day=Math.floor(now/86400);
  if(previous){count(previous.day,day);count(previous.appends,LIMITS.newAppendsPerMemberPerDay);}
  const used=previous?.day===day?previous.appends:0;
  const dailyDelay=used===LIMITS.newAppendsPerMemberPerDay?86400-now%86400:0;
  count(rows.length,LIMITS.maxRetainedMessages);
  let retainedBytes=0,last=-1;
  for(const row of rows){
    if(count(row.bytes,LIMITS.maxMessageBytes)===0)throw new Error("empty retained message");
    checkedSecond(row.storedAt);
    if(row.storedAt<last||row.storedAt>now||deadline(row.storedAt,RETENTION_SECONDS)<=now)throw new Error("invalid or unpurged suffix");
    retainedBytes+=row.bytes;last=row.storedAt;
  }
  count(retainedBytes,LIMITS.maxRetainedPayloadBytes);
  let freedBytes=0,freedRows=0,storageDelay=0;
  while(rows.length-freedRows+1>LIMITS.maxRetainedMessages||retainedBytes-freedBytes+payloadBytes>LIMITS.maxRetainedPayloadBytes){
    const row=rows[freedRows++];
    freedBytes+=row.bytes;storageDelay=deadline(row.storedAt,RETENTION_SECONDS)-now;
  }
  if(storageDelay||dailyDelay)return {kind:"deny",status:429,code:storageDelay?"cda.circle_capacity":"cda.rate_limited",retryAfter:Math.max(storageDelay,dailyDelay)};
  return {kind:"admit",day,appends:used+1,retainedMessages:rows.length+1,retainedPayloadBytes:retainedBytes+payloadBytes};
}
export function keyBudget(existingRecords:number,genuinelyNew:boolean){
  count(existingRecords,LIMITS.maxLifetimeKeysPerMember);
  return genuinelyNew&&existingRecords===LIMITS.maxLifetimeKeysPerMember?{status:409,code:"cda.key_budget_exhausted"}:{status:200};
}
export function pushBudget(existingID:string|undefined,newID:string,token:string){
  const bytes=new TextEncoder().encode(token).length;
  if(bytes===0||/[\u0000-\u001f\u007f]/.test(token)||new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(new TextEncoder().encode(token))!==token)return {status:400,code:"cda.invalid_request"};
  if(bytes>LIMITS.maxPushTokenBytes)return {status:413,code:"cda.payload_too_large"};
  if(existingID!==undefined&&existingID!==newID)return {status:409,code:"cda.push_subscription_limit"};
  return {status:200};
}
export interface NamespaceCeilings {maxLiveCircles:number;maxLifetimeCircleIDs:number}
export function namespaceAdmission(ceilings:NamespaceCeilings,live:number,lifetime:number,identity:"new"|"existing"|"tombstoned",envelopeAvailable:boolean){
  const l=count(ceilings.maxLiveCircles,Number.MAX_SAFE_INTEGER),t=count(ceilings.maxLifetimeCircleIDs,Number.MAX_SAFE_INTEGER);
  if(l<1||l>t)throw new Error("invalid namespace ceilings");
  count(live,l);count(lifetime,t);
  if(live>lifetime)throw new Error("incoherent namespace ledger");
  if(identity==="existing")return {kind:"existing"}; // caller checks authorized exact retry and reservation
  if(identity==="tombstoned")return {kind:"deny",status:404,code:"cda.resource_not_found"};
  if(live===l||lifetime===t||!envelopeAvailable)return {kind:"deny",status:503,code:"cda.provider_unavailable"};
  return {kind:"reserve",live:live+1,lifetime:lifetime+1};
}
