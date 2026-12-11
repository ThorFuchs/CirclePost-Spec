import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {classifyAPNs,classifyFCM,NATIVE_MAX_REPLY_BYTES,NATIVE_TIMEOUT_MS,NATIVE_TARGET_PROFILE} from "../providers/cloudflare/src/native-response-policy.ts";
import {canInvalidate} from "../providers/cloudflare/src/push-protection.ts";
import {checkDiscovery} from "../protocol/conformance/http-probes.mjs";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const cap=await read("protocol/fixtures/capabilities-push.json"),core=await read("protocol/fixtures/capabilities-core.json"),api=await read("specification/openapi/circlepost-v1.json");
assert.equal(NATIVE_TARGET_PROFILE,"circlepost-native-target-v1");assert.equal(cap.push.targetProfile,NATIVE_TARGET_PROFILE);
assert.equal(api.components.schemas.Capabilities.properties.push.properties.targetProfile.const,NATIVE_TARGET_PROFILE);
checkDiscovery(cap,core,api.info.version);
for(const value of [undefined,"legacy-token","wrong"]){const x=structuredClone(cap);if(value===undefined)delete x.push.targetProfile;else x.push.targetProfile=value;assert.throws(()=>checkDiscovery(x,core,api.info.version));}
assert.equal(NATIVE_MAX_REPLY_BYTES,16384);assert.equal(NATIVE_TIMEOUT_MS,10000);
const r=(status,body,patch={})=>({status,body,byteCount:body===null?0:Buffer.byteLength(JSON.stringify(body)),authenticated:true,strictlyParsed:true,...patch});
const t=1796200000,project="circlepost-synthetic-project";
assert.equal(classifyAPNs(r(200,null)),"accepted");
const apns=classifyAPNs(r(410,{reason:"Unregistered",timestamp:(t+1)*1000}));
assert.deepEqual(apns,{kind:"invalid",platform:"apns",invalidatedAtMs:(t+1)*1000});
assert.equal(classifyAPNs(r(410,{reason:"ExpiredToken",timestamp:1000})).kind,"invalid");
let negatives=0;
for(const x of [r(200,{}),r(410,{reason:"Unregistered"}),r(410,{reason:"Unregistered",timestamp:-1}),r(410,{reason:"Unregistered",timestamp:1.5}),r(410,{reason:"Unregistered",timestamp:"1000"}),r(400,{reason:"BadDeviceToken"}),r(400,{reason:"DeviceTokenNotForTopic"}),r(403,{reason:"ExpiredProviderToken"}),r(429,{reason:"TooManyRequests"}),r(503,{}),r(410,{reason:"Unknown",timestamp:1000}),r(410,{reason:"Unregistered",timestamp:1000},{authenticated:false}),r(410,{reason:"Unregistered",timestamp:1000},{strictlyParsed:false}),r(410,{reason:"Unregistered",timestamp:1000},{byteCount:16385})]){
 assert.equal(classifyAPNs(x),"transient");negatives++;
}
const body={error:{code:404,status:"NOT_FOUND",details:[{"@type":"type.googleapis.com/google.firebase.fcm.v1.FcmError",errorCode:"UNREGISTERED"}]}};
const fcm=classifyFCM(r(404,body),project);assert.deepEqual(fcm,{kind:"invalid",platform:"fcm"});
assert.equal(classifyFCM(r(200,{name:"projects/"+project+"/messages/0:123%abc"}),project),"accepted");
for(const x of [r(404,{}),r(404,{error:{code:404,status:"NOT_FOUND"}}),r(400,{error:{code:400,status:"INVALID_ARGUMENT",details:[{"@type":"type.googleapis.com/google.firebase.fcm.v1.FcmError",errorCode:"INVALID_ARGUMENT"}]}}),r(403,body),r(429,body),r(500,body),r(200,{name:"projects/other-project/messages/1"}),r(404,{error:{...body.error,details:[...body.error.details,{errorCode:"OTHER"}]}}),r(404,body,{authenticated:false}),r(404,body,{strictlyParsed:false}),r(404,body,{byteCount:16385})]){
 assert.equal(classifyFCM(x,project),"transient");negatives++;
}
const id=n=>Buffer.alloc(16,n).toString("base64url");
const a={origin:"https://delivery.example",circleID:id(1),memberID:id(2),subscriptionID:id(3),platform:"apns",mode:"generic-alert",audienceID:id(4),generation:id(5)};
assert(canInvalidate("active",a,a,apns,t,true,0));
assert(!canInvalidate("active",a,a,apns,t,true));assert(!canInvalidate("active",a,a,apns,t,true,1));assert(!canInvalidate("active",a,a,apns,t,true,-1));
assert(!canInvalidate("active",a,a,apns,t,false));assert(!canInvalidate("active",a,a,apns,t+1,true,0));
assert(!canInvalidate("active",a,{...a,generation:id(6)},apns,t,true,0));assert(!canInvalidate("closed",a,a,apns,t,true,0));
assert(!canInvalidate("active",a,a,fcm,t,true));
const f={...a,platform:"fcm"};assert(canInvalidate("active",f,f,fcm));
assert(!canInvalidate("active",f,{...f,audienceID:id(7)},fcm));
assert(!canInvalidate("active",f,f,"transient"));assert(!canInvalidate("active",f,f,"invalid"));
console.log("PASS AC-04 native policy: "+negatives+" ambiguous/malformed/error reply negatives, APNs timestamp and generation guard, typed FCM UNREGISTERED only, discovery target profile, no legacy fallback. NOT_RUN real TLS/strict parser, platform replies, clock comparison, device registration and credential isolation.");
