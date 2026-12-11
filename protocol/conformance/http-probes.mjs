import {createHash,generateKeyPairSync,randomBytes,sign} from "node:crypto";
import {isDeepStrictEqual} from "node:util";
import {PROBES,notRun} from "./evidence.mjs";
import {readFileSync} from "node:fs";
import {strictJSON,compatibility,responseContract,validateNamed,PAGE_BYTES,OTHER_BYTES} from "./wire-policy.mjs";
import {rawRoute} from "./http-policy.mjs";
const api=JSON.parse(readFileSync(new URL("../../specification/openapi/circlepost-v1.json",import.meta.url),"utf8"));
const contract=JSON.parse(readFileSync(new URL("wire-contract.json",import.meta.url),"utf8"));
const MAX_REQUESTS=40;
const now=()=>Math.floor(Date.now()/1000);
const randomID=()=>randomBytes(16).toString("base64url");
const hash=b=>createHash("sha256").update(b).digest("base64url");
const same=(a,b)=>isDeepStrictEqual(a,b);
function check(ok){if(!ok)throw new Error("assertion failed");}
export function canonicalOrigin(value){
 if(typeof value!=="string"||!/^https:\/\/[\x21-\x7e]+$/.test(value))throw new Error("canonical HTTPS origin required");
 const u=new URL(value);if(u.origin!==value||u.protocol!=="https:")throw new Error("canonical HTTPS origin required");return value;
}
export function canonical(x){
 if(x===null||typeof x==="string")return JSON.stringify(x);
 if(typeof x==="number"&&Number.isSafeInteger(x)&&x>=0)return String(x);
 if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
 if(x&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
 throw new Error("unsupported JCS test input");
}
function member(){
 const {publicKey,privateKey}=generateKeyPairSync("ed25519");
 return {memberID:randomID(),authorizationKey:{keyID:randomID(),algorithm:"ed25519",publicKey:publicKey.export({type:"spki",format:"der"}).subarray(-32).toString("base64url")},privateKey};
}
export function syntheticCircle(origin,t=now()){
 canonicalOrigin(origin);
 const a=member(),b=member(),D={formationProfile:"circlepost-formation-async-v1",formationID:randomID(),deliveryOrigin:origin,creatorMemberID:a.memberID,issuedAt:t,expiresAt:t+86400,roster:[a,b].sort((x,y)=>x.memberID<y.memberID?-1:1).map(({memberID,authorizationKey})=>({memberID,authorizationKey}))};
 // Synthetic, provider-observable commitment only. No local MLS ceremony.
 const C=randomBytes(32).toString("base64url"),R=hash(Buffer.from("CirclePost/1/roster-commitment\0"+canonical({descriptor:D,formationContextCommitment:C})));
 return {a,b,D,provision:{...D,formationContextCommitment:C,rosterCommitment:R},confirmation:{formationID:D.formationID,rosterCommitment:R},path:"/v1/formations/"+D.formationID,circleID:null};
 // The provider assigns circleID at provision; the client pins it from CircleStatus.
}
export function signedRequest(origin,path,method,who,body=null,messageID=null,t=now()){
 const url=canonicalOrigin(origin)+path;
 const headers={"CirclePost-Member-ID":who.memberID,"Cache-Control":"no-store, no-cache"};
 const components=['"@method"','"@target-uri"','"circlepost-member-id"'];
 const lines=['"@method": '+method,'"@target-uri": '+url,'"circlepost-member-id": '+who.memberID];
 if(body!==null){
   const isAppend=messageID!==null;
   const contentType=isAppend?"application/octet-stream":"application/json";
   const digest="sha-256=:"+createHash("sha256").update(body).digest("base64")+":";
   headers["Content-Type"]=contentType;headers["Content-Digest"]=digest;
   components.push('"content-digest";sf','"content-type"');lines.push('"content-digest";sf: '+digest,'"content-type": '+contentType);
 }
 if(messageID!==null){check(body!==null);headers["CirclePost-Message-ID"]=messageID;components.push('"circlepost-message-id"');lines.push('"circlepost-message-id": '+messageID);}
 const params="("+components.join(" ")+');created='+t+';expires='+(t+120)+';keyid="'+who.authorizationKey.keyID+'";nonce="'+randomID()+'";tag="circlepost-v1"';
 lines.push('"@signature-params": '+params);
 headers["Signature-Input"]="sig="+params;
 headers.Signature="sig=:"+sign(null,Buffer.from(lines.join("\n"),"utf8"),who.privateKey).toString("base64")+":";
 return {url,method,headers,body};
}
const operationNames={discovery:"getCapabilities",provision:"provisionCircle",activate:"confirmCircleActivation",abort:"abortCircleFormation",head:"getCircleHead",append:"appendMessage",fetch:"fetchMessages",leave:"leaveCircle","rotation-register":"registerAuthorizationKeyRotation","rotation-confirm":"confirmAuthorizationKeyRotation","push-register":"registerPushSubscription","push-unregister":"unregisterPushSubscription"};
export function makeHttpTransport(origin){
 canonicalOrigin(origin);
 return async req=>{
   if(new URL(req.url).origin!==origin||!req.url.startsWith(origin+"/v1/"))throw new Error("request scope rejected");
   const route=rawRoute(req.method,req.url.slice(origin.length)),operation=operationNames[route.operation];
   const res=await fetch(req.url,{method:req.method,headers:req.headers,body:req.body??undefined,redirect:"error",signal:AbortSignal.timeout(10000),cache:"no-store"});
   const type=res.headers.get("content-type");
   const declared=contract.operations.find(o=>o.id===operation)?.responses[String(res.status)];
   const cap=declared?.schema==="MessagePage"?PAGE_BYTES:OTHER_BYTES;
   // Fetch presents normalized headers; this is a portable response bound,
   // not a raw occurrence/HTTP parser conformance claim.
   const headerBytes=[...res.headers].reduce((n,[k,v])=>n+Buffer.byteLength(k)+Buffer.byteLength(v),0);
   if(headerBytes>16384||res.headers.has("content-encoding")){await res.body?.cancel();throw new Error("response framing bound");}
   const reader=res.body?.getReader(),chunks=[];let total=0;
   if(reader)try{
      while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>cap){await reader.cancel();throw new Error("response bound exceeded");}chunks.push(Buffer.from(value));}
   }finally{reader.releaseLock();}
   let json=null;if(total>0&&["application/json","application/problem+json"].includes(type))json=strictJSON(Buffer.concat(chunks),{maxBytes:cap});
   const info={bytes:total,cacheControl:res.headers.get("cache-control"),challenge:res.headers.get("www-authenticate"),retryAfter:res.headers.get("retry-after"),after:route.after,limit:route.limit};
   if(operation)responseContract(api,contract,operation,res.status,type,json,info);
   else {
     check(res.status===404&&type==="application/problem+json"&&json?.status===404&&json?.code==="circlepost.resource_not_found"&&info.cacheControl==="no-store"&&!info.challenge);
     validateNamed(api,"Problem",json);
   }
   return {status:res.status,type,json,cacheControl:info.cacheControl,challenge:info.challenge,etag:res.headers.get("etag"),lastModified:res.headers.get("last-modified")};
 };
}
export function checkDiscovery(data,fixture,version){return compatibility(data,fixture,version,api);}
function ok(r,status){check(r.status===status&&r.type==="application/json"&&r.json&&typeof r.json==="object");return r.json;}
function problem(r,status,code){check(r.status===status&&r.type==="application/problem+json"&&r.json?.status===status&&r.json?.code===code&&typeof r.json.type==="string"&&typeof r.json.title==="string");}
function status(s,b,state,n){
 check(typeof s.circleID==="string"&&/^[A-Za-z0-9_-]{21}[AQgw]$/.test(s.circleID));
 if(b.circleID===null)b.circleID=s.circleID; // pin once
 check(s.circleID===b.circleID&&s.formationID===b.D.formationID&&s.rosterCommitment===b.confirmation.rosterCommitment&&s.rosterSize===2&&s.confirmationsReceived===n&&s.expiresAt===b.D.expiresAt&&s.state===state&&s.formationOutcome===(state==="active"?"activated":"pending"));
}
function receipt(r,id,seq,body){
 check(r.messageID===id&&r.sequence===seq&&same(r.payloadDigest,{algorithm:"sha-256",value:hash(body)})&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(r.storedAt)&&Number.isFinite(Date.parse(r.storedAt)));
}
function page(p,items,after){
 check(p.stateAtRead==="active"&&!Object.hasOwn(p,"closedAt")&&p.headAtRead==="2"&&p.retentionFloorAtRead==="1"&&p.hasMore===false&&p.nextCursor==="2"&&Array.isArray(p.messages)&&p.messages.length===items.length);
 for(let i=0;i<items.length;i++){
   const x=p.messages[i],y=items[i];check(x.sequence===y.sequence&&x.messageID===y.id&&x.senderMemberID===y.who.memberID&&x.payload===y.body.toString("base64url")&&x.storedAt===y.receipt.storedAt&&BigInt(x.sequence)>BigInt(after));
 }
}
export async function runProviderProbes({origin,transport,fixture,version,allowWrites=false}){
 canonicalOrigin(origin);
 const results=new Map(PROBES.map(id=>[id,notRun(id,"prerequisite not executed")]));
 let requests=0;const send=async req=>{if(++requests>MAX_REQUESTS)throw new Error("request budget exceeded");const res=await transport(req);check(res.cacheControl==="no-store"&&!res.etag&&!res.lastModified);check(res.status===401?res.challenge==='CirclePost-Signature realm="circlepost-v1"':!res.challenge);return res;};
 const step=async(id,fn)=>{
   try{const value=await fn();results.set(id,{id,status:"PASS",reason:"observed assertions passed"});return {ok:true,value};}
   catch{results.set(id,{id,status:"FAIL",reason:"HTTP, transport or assertion failure; raw details suppressed"});return {ok:false};}
 };
 const publicGet=path=>send({url:origin+path,method:"GET",headers:{"Cache-Control":"no-store, no-cache"},body:null});
 const discovery=await step("discovery",async()=>{const cap=ok(await publicGet("/v1/capabilities"),200);checkDiscovery(cap,fixture,version);return cap;});
 await step("welcome-negative",async()=>problem(await publicGet("/v1/circles/"+randomID()+"/welcomes"),404,"circlepost.resource_not_found"));
 if(!allowWrites||!discovery.ok){
   for(const id of PROBES.slice(2))results.set(id,notRun(id,allowWrites?"discovery failed; no synthetic writes":"isolated write scenario not explicitly enabled"));
   return PROBES.map(id=>results.get(id));
 }
 const c=syntheticCircle(origin),j=x=>Buffer.from(canonical(x)),base=suffix=>["","/activation","/formation-abort"].includes(suffix)?c.path:"/v1/circles/"+c.circleID,s=(who,method,suffix,body=null,id=null)=>signedRequest(origin,base(suffix.split("?")[0])+suffix,method,who,body,id),call=(...args)=>send(s(...args));
 const first={id:"m1."+now()+"."+randomID(),body:Buffer.from([0,1,255,42]),who:c.a,sequence:"1"};
 const second={id:"m1."+now()+"."+randomID(),body:Buffer.from([4,3,2,1]),who:c.b,sequence:"2"};
 let activated=false,leaveConfirmed=false;
 async function scenario(){
   const p=await step("provision",async()=>status(ok(await call(c.a,"PUT","",j(c.provision)),201),c,"pending",0));
   if(!p.ok)return;
   const a=await step("activate",async()=>{
      status(ok(await call(c.a,"POST","/activation",j(c.confirmation)),202),c,"pending",1);
      status(ok(await call(c.b,"POST","/activation",j(c.confirmation)),200),c,"active",2);
      activated=true;
   });
   if(!a.ok)return;
   await step("missing-auth",async()=>problem(await publicGet("/v1/circles/"+c.circleID+"/head"),401,"circlepost.authentication_required"));
   await step("empty-log",async()=>check(same(ok(await call(c.a,"GET","/head"),200),{state:"active",head:"0",retentionFloor:"1",minimumRetentionSeconds:discovery.value.retention.minimumSeconds})));
   const req=s(c.a,"POST","/messages?atHead=0",first.body,first.id);
   const one=await step("append-receipt",async()=>{const r=ok(await send(req),201);receipt(r,first.id,"1",first.body);first.receipt=r;});
   if(!one.ok)return;
   await step("replay-nonce",async()=>problem(await send(req),401,"circlepost.nonce_replayed"));
   await step("append-conflict",async()=>{problem(await call(c.a,"POST","/messages?atHead=0",Buffer.from([9]),first.id),409,"circlepost.message_id_conflict");problem(await call(c.a,"POST","/messages?atHead=1",first.body,first.id),409,"circlepost.message_id_conflict");});
   const two=await step("second-append",async()=>{const contender="m1."+now()+"."+randomID();problem(await call(c.b,"POST","/messages?atHead=0",second.body,contender),409,"circlepost.head_changed");problem(await call(c.b,"POST","/messages?atHead=2",second.body,contender),400,"circlepost.invalid_request");const r=ok(await call(c.b,"POST","/messages?atHead=1",second.body,second.id),201);receipt(r,second.id,"2",second.body);second.receipt=r;});
   if(!two.ok)return;
   let initial;
   await step("initial-fetch",async()=>{const p=ok(await call(c.b,"GET","/messages?after=0&limit=100"),200);page(p,[first,second],"0");initial=p;});
   await step("exclusive-fetch",async()=>page(ok(await call(c.a,"GET","/messages?after=1&limit=100"),200),[second],"1"));
   if(initial)await step("repeat-fetch",async()=>check(same(ok(await call(c.b,"GET","/messages?after=0&limit=100"),200),initial)));
   await step("append-retry",async()=>{
      check(same(ok(await call(c.a,"POST","/messages?atHead=0",first.body,first.id),200),first.receipt));
      page(ok(await call(c.b,"GET","/messages?after=0&limit=100"),200),[first,second],"0");
   });
   await step("cursor-ahead",async()=>problem(await call(c.b,"GET","/messages?after=3&limit=100"),400,"circlepost.cursor_ahead"));
   const l=await step("leave",async()=>{
      const v=ok(await call(c.a,"POST","/leave"),200);
      check(v.circleID===c.circleID&&v.memberID===c.a.memberID&&v.state==="closed"&&v.finalHead==="2"&&Number.isSafeInteger(v.closedAt)&&v.departedAt===v.closedAt&&v.receiptExpiresAt===v.departedAt+86400);
      leaveConfirmed=true;
   });
   if(l.ok){
      await step("append-after-leave",async()=>problem(await call(c.b,"POST","/messages?atHead=2",Buffer.from([8]),"m1."+now()+"."+randomID()),410,"circlepost.circle_closed"));
      await step("departed-fetch",async()=>problem(await call(c.a,"GET","/messages?after=0&limit=100"),404,"circlepost.resource_not_found"));
   }
 }
 try{await scenario();}finally{
   // Best effort, even after an uncertain provisioning/activation response.
   // Always try both cleanup operations on only our synthetic Circle.
   await step("cleanup",async()=>{
      if(leaveConfirmed){ok(await call(c.b,"POST","/leave"),200);return;}
      if(activated){
        const x=await call(c.a,"POST","/leave");check(x.status===200);ok(await call(c.b,"POST","/leave"),200);return;
      }
      const x=await call(c.a,"POST","/formation-abort",j(c.confirmation));
      if(x.status===200)return;
      // Activation may have won despite an uncertain response.
      if(x.status===409){ok(await call(c.a,"POST","/leave"),200);ok(await call(c.b,"POST","/leave"),200);return;}
      check(false);
   });
 }
 return PROBES.map(id=>results.get(id));
}
