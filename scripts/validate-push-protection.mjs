import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createHash, hkdfSync, createCipheriv, createDecipheriv } from "node:crypto";
import { TOKEN_PROTECTION_PROFILE, TOKEN_BYTES, ENVELOPE_BYTES, ROTATION_SECONDS, freshGeneration, importPushRoot, createTokenProtector, sameGeneration, canAdmitDispatch, canInvalidate, canRewrap, dispatchAdmitted } from "../providers/cloudflare/src/push-protection.ts";
import { pushBudget } from "../providers/cloudflare/src/resource-policy.ts";
import worker from "../providers/cloudflare/src/index.ts";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixture=n=>read("protocol/fixtures/"+n+".json");
const api=await read("specification/openapi/circlepost-v1.json"),v=await fixture("push-token-protection-vector");
const c=v.context, token=v.syntheticToken, raw=Buffer.from(v.testRootHex,"hex");
const req=await fixture("push-subscription-request"), event=await fixture("push-wakeup");
const positive=await fixture("capabilities-push"),negative=await fixture("capabilities-core");
assert.equal(TOKEN_PROTECTION_PROFILE,"circlepost-push-token-v1");
assert.equal(positive.push.tokenProtectionProfile,TOKEN_PROTECTION_PROFILE);
assert.deepEqual(negative.push,{supported:false});
assert.deepEqual(Object.keys(req).sort(),["mode","platform","token"]);
assert.deepEqual(event,{event:"circlepost.activity"});
assert.equal(TOKEN_BYTES,4096);assert.equal(ENVELOPE_BYTES,4159);assert.equal(ROTATION_SECONDS,90*86400);
const push=api.components.schemas.Capabilities.properties.push;
assert.equal(push.properties.tokenProtectionProfile.const,TOKEN_PROTECTION_PROFILE);
assert(push.allOf[0].then.required.includes("tokenProtectionProfile"));
const routes=api.paths["/v1/circles/{circleID}/push-subscriptions/{subscriptionID}"];
assert.deepEqual(Object.keys(routes).sort(),["delete","put"]);
for(const op of Object.values(routes)){
 const s=op.parameters.find(p=>p.name==="subscriptionID").schema;
 assert.equal(s.minLength,22);assert.equal(s.maxLength,22);assert(new RegExp(s.pattern).test(c.subscriptionID));
 for(const status of Object.keys(op.responses).filter(x=>x.startsWith("2"))){
   assert(!op.responses[status].content);assert.equal(op.responses[status].headers["Cache-Control"].schema.const,"no-store");
 }
}
assert(routes.put.responses["422"]);
const ctx=(over={})=>({...c,...over});
const id=n=>Buffer.alloc(16,n).toString("base64url");
const aad=(context,version)=>Buffer.from(JSON.stringify(["CirclePost/1/push-token",context.origin,context.circleID,context.memberID,context.subscriptionID,context.platform,context.mode,context.audienceID,context.generation,version]),"utf8");
// Independent Node OpenSSL path, not Web Crypto implementation under test.
// Pinned digest generated independently with Python cryptography HKDF/AESGCM.
function sealIndependent(context,version,root,salt,iv,plain){
 const info=aad(context,version);
 const key=Buffer.from(hkdfSync("sha256",root,salt,info,32));
 const cipher=createCipheriv("aes-256-gcm",key,iv,{authTagLength:16});cipher.setAAD(info);
 return Buffer.concat([Buffer.from([1]),salt,iv,cipher.update(plain),cipher.final(),cipher.getAuthTag()]);
}
function padded(token){
 const b=Buffer.from(token,"utf8"),p=Buffer.alloc(4098);p.writeUInt16BE(b.length);b.copy(p,2);return p;
}
function openIndependent(context,version,root,envelope){
 const e=Buffer.from(envelope),info=aad(context,version),key=Buffer.from(hkdfSync("sha256",root,e.subarray(1,33),info,32));
 const decipher=createDecipheriv("aes-256-gcm",key,e.subarray(33,45),{authTagLength:16});
 decipher.setAAD(info);decipher.setAuthTag(e.subarray(e.length-16));
 return Buffer.concat([decipher.update(e.subarray(45,e.length-16)),decipher.final()]);
}
const root=await importPushRoot(raw),old=createTokenProtector({version:v.keyVersion,key:root});
assert.equal(root.extractable,false);assert.deepEqual(root.usages,["deriveKey"]);
await assert.rejects(crypto.subtle.exportKey("raw",root));
const pinned=sealIndependent(c,v.keyVersion,raw,Buffer.from(v.saltHex,"hex"),Buffer.from(v.ivHex,"hex"),padded(token));
assert.equal(pinned.length,v.expectedEnvelopeBytes);
assert.equal(createHash("sha256").update(pinned).digest("hex"),v.expectedEnvelopeSHA256);
assert.equal(await old.open(c,{keyVersion:v.keyVersion,envelope:pinned}),token);
const record=await old.seal(c,token);
assert.equal(record.envelope.length,ENVELOPE_BYTES);
assert.equal(record.keyVersion,v.keyVersion);
assert.deepEqual(openIndependent(c,v.keyVersion,raw,record.envelope),padded(token));
assert.equal(await old.open(c,record),token);
let roundTrips=0;
for(const t of ["a","é".repeat(2048),"x".repeat(4096),"🔒".repeat(1024),"\ufeffopaque"," Case-Sensitive ","e\u0301","é"]){
 const sealed=await old.seal(c,t);
 assert.equal(sealed.envelope.length,ENVELOPE_BYTES);assert.equal(await old.open(c,sealed),t);
 assert.deepEqual(openIndependent(c,v.keyVersion,raw,sealed.envelope),padded(t));roundTrips++;
}
const hashes=new Set(),salts=new Set(),ivs=new Set(),generations=new Set();
for(let i=0;i<32;i++){
 const scope=i%2?ctx({circleID:id(11)}):c;
 const e=await old.seal(scope,token);assert.equal(e.envelope.length,ENVELOPE_BYTES);
 hashes.add(createHash("sha256").update(e.envelope).digest("hex"));
 salts.add(Buffer.from(e.envelope.subarray(1,33)).toString("hex"));
 ivs.add(Buffer.from(e.envelope.subarray(33,45)).toString("hex"));
 const g=freshGeneration();assert.match(g,/^[A-Za-z0-9_-]{21}[AQgw]$/);generations.add(g);
}
assert.equal(hashes.size,32);assert.equal(salts.size,32);assert.equal(ivs.size,32);assert.equal(generations.size,32);
let negatives=0;
for(const changed of [{origin:"https://other.example"},{circleID:id(11)},{memberID:id(12)},{subscriptionID:id(13)},{platform:"fcm"},{mode:"background-wakeup"},{audienceID:id(14)},{generation:id(15)},{origin:"https://delivery.example/"},{subscriptionID:c.subscriptionID+"\n"}]){
 await assert.rejects(old.open(ctx(changed),record),/Push protection unavailable/);negatives++;
}
for(const pos of [0,1,32,33,44,45,200,4158]){
 const e=record.envelope.slice();e[pos]^=1;await assert.rejects(old.open(c,{...record,envelope:e}));negatives++;
}
for(const e of [new Uint8Array(0),record.envelope.slice(0,-1),new Uint8Array(4160)]){
 await assert.rejects(old.open(c,{...record,envelope:e}));negatives++;
}
await assert.rejects(old.open(c,{...record,keyVersion:8}));negatives++;
for(const bad of ["","x".repeat(4097),"é".repeat(2049),"\u0000","token\n","\u007f","\ud800"]){
 await assert.rejects(old.seal(c,bad));assert.notEqual(pushBudget(undefined,c.subscriptionID,bad).status,200);negatives++;
}
for(const mutate of [p=>p.writeUInt16BE(0),p=>p.writeUInt16BE(4097),p=>{p[p.length-1]=1;},p=>{p.writeUInt16BE(1);p[2]=255;p.fill(0,3);},p=>{p.writeUInt16BE(1);p[2]=0;p.fill(0,3);}]){
 const plain=padded(token);mutate(plain);
 const e=sealIndependent(c,v.keyVersion,raw,crypto.getRandomValues(new Uint8Array(32)),crypto.getRandomValues(new Uint8Array(12)),plain);
 await assert.rejects(old.open(c,{keyVersion:v.keyVersion,envelope:e}));negatives++;
}
const raw2=Buffer.alloc(32,222),root2=await importPushRoot(raw2);
const rotated=createTokenProtector({version:8,key:root2},{version:7,key:root});
const retired=createTokenProtector({version:8,key:root2});
const wrong=createTokenProtector({version:7,key:root2});
await assert.rejects(wrong.open(c,record));await assert.rejects(retired.open(c,record));negatives+=2;
assert.throws(()=>createTokenProtector({version:7,key:root},{version:8,key:root2}));
assert.throws(()=>createTokenProtector({version:8,key:root},{version:7,key:root}));
await assert.rejects(importPushRoot(new Uint8Array(31)));
assert.equal(await rotated.open(c,record),token);
const rewrapped=await rotated.rewrap(c,record);
assert.equal(rewrapped.keyVersion,8);
assert.notDeepEqual(rewrapped.envelope,record.envelope);
assert.equal(await retired.open(c,rewrapped),token);
assert.deepEqual(openIndependent(c,8,raw2,rewrapped.envelope),padded(token));
assert.equal(await rotated.rewrap(c,rewrapped),undefined);
const snap={context:c,protectedToken:record},updated={context:ctx({generation:id(21)}),protectedToken:await rotated.seal(ctx({generation:id(21)}),"new-token")};
const replacement={context:c,protectedToken:rewrapped};
assert(canRewrap("active",snap,snap,rewrapped,8));
for(const [state,cur,ver] of [["closed",snap,8],["active",undefined,8],["active",updated,8],["active",replacement,8],["active",snap,9]])assert(!canRewrap(state,snap,cur,rewrapped,ver));
assert(sameGeneration(c,replacement.context));assert(!sameGeneration(c,updated.context));
assert(canAdmitDispatch("active","active",c,c));
assert(!canAdmitDispatch("closed","active",c,c));assert(!canAdmitDispatch("active","departed",c,c));assert(!canAdmitDispatch("active","active",c,updated.context));assert(!canAdmitDispatch("active","active",c,undefined));
const apnsInvalid={kind:"invalid",platform:"apns",invalidatedAtMs:2000};
assert(canInvalidate("active",c,c,apnsInvalid,1,true,0));
assert(!canInvalidate("active",c,c,apnsInvalid,1,false));
assert(!canInvalidate("active",c,c,apnsInvalid,2,true,0));
for(const outcome of ["accepted","transient","skipped"])assert(!canInvalidate("active",c,c,outcome));
assert(!canInvalidate("active",c,updated.context,apnsInvalid,1,true,0));assert(!canInvalidate("closed",c,c,apnsInvalid,1,true,0));assert(!canInvalidate("active",c,undefined,apnsInvalid,1,true,0));

let calls=0;
const adapter={audienceID:c.audienceID,modes:["generic-alert"],async send(input){
 calls++;assert.deepEqual(Object.keys(input).sort(),["event","mode","token"]);
 assert.equal(input.token,token);assert.equal(input.mode,c.mode);assert.deepEqual(input.event,event);assert(Object.isFrozen(input.event));
 return "accepted";
}};
assert.equal(await dispatchAdmitted(snap,rotated,{apns:adapter}),"accepted");assert.equal(calls,1);
assert.equal(await dispatchAdmitted(snap,rotated,{fcm:adapter}),"skipped");
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,audienceID:id(31)}}),"skipped");
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,modes:["background-wakeup"]}}),"skipped");
assert.equal(await dispatchAdmitted(snap,retired,{apns:adapter}),"transient");assert.equal(calls,1);
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,async send(){throw Error("synthetic native secret "+token);}}}),"transient");
assert.deepEqual(await dispatchAdmitted(snap,rotated,{apns:{...adapter,async send(){return apnsInvalid;}}}),apnsInvalid);
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,async send(){return "invalid";}}}),"transient");
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,async send(){return {...apnsInvalid,raw:"secret"};}}}),"transient");
assert.equal(await dispatchAdmitted(snap,rotated,{apns:{...adapter,async send(){return "raw-provider-error";}}}),"transient");
const fcm=ctx({platform:"fcm",audienceID:id(33)});
const fcmSnap={context:fcm,protectedToken:await rotated.seal(fcm,token)};
assert.equal(await dispatchAdmitted(fcmSnap,rotated,{apns:adapter,fcm:{...adapter,audienceID:fcm.audienceID}}),"accepted");assert.equal(calls,2);
const env=new Proxy({},{get(){throw Error("unexpected storage lookup");}});
const response=await worker.fetch(new Request(c.origin+"/v1/circles/"+c.circleID+"/push-subscriptions/"+c.subscriptionID,{method:"PUT",body:JSON.stringify(req),headers:{"Content-Type":"application/json"}}),env);
assert.equal(response.status,501);assert.equal((await response.json()).code,"circlepost.reference_provider_incomplete");
console.log("PASS CP-PT-001: pinned Python/Node/Web Crypto envelope, "+roundTrips+" UTF-8/padding round trips, 32 randomized seals and generations, "+negatives+" context/ciphertext/token/key negatives, current-only rotation/rewrap, generation and mock APNs/FCM dispatch isolation; Worker fail-closed.");
console.log("NOT_RUN actual secret custody, production rotation/RNG/restore, native adapters/error mapping, logging isolation, device/MLS and deployment qualification.");
