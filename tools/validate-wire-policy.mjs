import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {rawRoute,timeValid} from "../conformance/http-policy.mjs";
import {conditionalAppend} from "../conformance/model/continuity-policy.ts";
import {planRetention,cursorDecision,deadline,MAX_UTC_SECOND,RETENTION_SECONDS} from "../conformance/model/retention-policy.ts";
import {createLeaveReceipt} from "../conformance/model/closure-policy.ts";
import {strictJSON,sequence,second,utc,b64url,messageID,validateNamed,validatePage,compatibility,assertStableOffer,responseContract,auditSchemas,MAX_SEQ,MAX_U64,MAX_SECOND,PAGE_BYTES,OTHER_BYTES} from "../conformance/wire-policy.mjs";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const api=await read("schemas/openapi/circlepost-v1.json"),contract=await read("conformance/wire-contract.json"),core=await read("test-vectors/fixtures/capabilities-core.json"),push=await read("test-vectors/fixtures/capabilities-push.json");
const bytes=s=>Buffer.from(s,"utf8"),json=v=>bytes(JSON.stringify(v));
assert.equal(contract.edition,api.info.version);assert.equal(contract.sequenceMax,String(MAX_SEQ));assert.equal(contract.floorCursorMax,String(MAX_U64));assert.equal(contract.maxUTCSecond,MAX_SECOND);assert.equal(contract.maxPageResponseBytes,PAGE_BYTES);assert.equal(contract.maxOtherResponseBytes,OTHER_BYTES);
assert.equal(Object.keys(api.components.schemas).length,17);auditSchemas(api);
const badSchema=structuredClone(api);badSchema.components.schemas.LogMessage.properties.payload.minContains=2;assert.throws(()=>auditSchemas(badSchema));
assert.deepEqual(strictJSON(bytes('{"x":0,"nested":[true,null,"\\uD83D\\uDE00"]}')),{x:0,nested:[true,null,"😀"]});
let parseNeg=0;
for(const s of ['{"a":1,"a":2}','{"a":1,"\\u0061":2}','{"outer":{"x":1,"x":2}}','{"n":1.0}','{"n":1e0}','{"n":-0}','{"n":-1}','{"n":01}','{"n":9007199254740992}','{"n":1e400}','{"n":NaN}','{"n":Infinity}','{"s":"\\ud800"}','{"s":"\\udc00"}','{"s":"\\ud800x"}','{"n":1}x','{"n":1,}','[1,]','"a\nb"','\ufeff{}','['.repeat(17)+'0'+']'.repeat(17),JSON.stringify(Array(129).fill(0)),JSON.stringify(Object.fromEntries(Array.from({length:129},(_,i)=>["x"+i,0]))),' '.repeat(16384)+'{}']){
 assert.throws(()=>strictJSON(bytes(s)),s.slice(0,40));parseNeg++;
}
assert.throws(()=>strictJSON(Uint8Array.from([0x22,0xc0,0xaf,0x22])));parseNeg++;
assert.equal(Object.getPrototypeOf(strictJSON(bytes('{"__proto__":{"bad":true}}'))),Object.prototype);
assert.equal(strictJSON(bytes("9007199254740991")),9007199254740991);
assert.equal(sequence("9007199254740993"),9007199254740993n);
assert.equal(sequence(String(MAX_SEQ),{head:true}),MAX_SEQ);assert.equal(sequence(String(MAX_U64)),MAX_U64);
for(const v of ["", "01", "-1","1e3","1\n","9".repeat(4096),"18446744073709551616"])assert.throws(()=>sequence(v));
assert.throws(()=>sequence(String(MAX_U64),{head:true}));
assert.equal(utc("1970-01-01T00:00:00Z"),0);assert.equal(utc("9999-12-31T23:59:59Z"),MAX_SECOND);
assert.equal(utc("2000-02-29T00:00:00Z"),951782400);
for(const v of ["1969-12-31T23:59:59Z","10000-01-01T00:00:00Z","2026-02-29T00:00:00Z","1900-02-29T00:00:00Z","2026-02-30T00:00:00Z","2026-01-01T24:00:00Z","2026-01-01T23:59:60Z","2026-01-01t00:00:00z","2026-01-01T00:00:00.000Z","2026-01-01T00:00:00+00:00"])assert.throws(()=>utc(v),v);
assert.throws(()=>second(MAX_SECOND+1));assert.equal(b64url("AQ",1,1)[0],1);
for(const v of ["AR","A","AQ=","AQ\n","AQ+"])assert.throws(()=>b64url(v,1,4));
assert.throws(()=>messageID("m1."+MAX_SECOND+".AAAAAAAAAAAAAAAAAAAAAA"));
const fixtures=[["Capabilities","capabilities-core.json"],["Capabilities","capabilities-push.json"],["CircleProvision","circle-provision.json"],["AppendReceipt","append-receipt.json"],["MessagePage","message-page.json"],["CursorExpiredProblem","cursor-expired.json"],["PushSubscription","push-subscription-request.json"]];
for(const [schema,path] of fixtures){const v=await read("test-vectors/fixtures/"+path);validateNamed(api,schema,v);}
const provision=await read("test-vectors/fixtures/circle-provision.json");
const rotationModel=await read("test-vectors/fixtures/authorization-key-rotation-pending.json");
const rotation=Object.fromEntries(["memberID","oldKeyID","newKeyID","state","createdAt","expiresAt"].map(k=>[k,rotationModel[k]]));
const positive={EndpointAuthorizationKey:provision.roster[0].authorizationKey,ActivationConfirmation:{formationID:provision.formationID,rosterCommitment:provision.rosterCommitment},CircleStatus:{circleID:"AAECAwQFBgcICQoLDA0ODw",formationID:provision.formationID,state:"active",formationOutcome:"activated",rosterCommitment:provision.rosterCommitment,rosterSize:provision.roster.length,confirmationsReceived:provision.roster.length,expiresAt:provision.expiresAt},LogHead:{state:"active",head:String(MAX_SEQ),retentionFloor:String(MAX_U64),minimumRetentionSeconds:7776000},AuthorizationKeyRotationRequest:{algorithm:"ed25519",publicKey:provision.roster[0].authorizationKey.publicKey},AuthorizationKeyRotationStatus:rotation,LeaveReceipt:{circleID:"AAECAwQFBgcICQoLDA0ODw",memberID:provision.roster[0].memberID,state:"closed",closedAt:1796200000,departedAt:1796200000,receiptExpiresAt:1796286400,finalHead:String(MAX_SEQ)},Problem:{type:"about:blank",title:"Synthetic",status:400,code:"circlepost.invalid_request"}};
for(const [schema,value] of Object.entries(positive))validateNamed(api,schema,value);
const page=await read("test-vectors/fixtures/message-page.json");validateNamed(api,"LogMessage",page.messages[0]);assert.deepEqual(validatePage(page,"40"),{rows:2,decodedBytes:8});
const receipt=await read("test-vectors/fixtures/append-receipt.json");
for(const mutate of [x=>x.sequence=42,x=>x.sequence=String(MAX_U64),x=>x.storedAt="2026-02-30T12:00:00Z",x=>x.payloadDigest.value="A".repeat(42)+"B",x=>x.unknown="extra"]) {const x=structuredClone(receipt);mutate(x);assert.throws(()=>validateNamed(api,"AppendReceipt",x));}
for(const mutate of [x=>x.messages[0].payload="AR",x=>x.messages[1].sequence="43",x=>x.nextCursor="43",x=>x.hasMore=false,x=>x.messages[1].storedAt="2026-11-29T12:00:00Z",x=>x.messages=[],x=>x.retentionFloorAtRead="42",x=>x.headAtRead=String(MAX_U64)]){const x=structuredClone(page);mutate(x);assert.throws(()=>{validateNamed(api,"MessagePage",x);validatePage(x,"40");});}
const configured=await read("test-vectors/fixtures/capabilities-core-configured-example.json");
for(const c of [core,push,configured])assert(compatibility(c,core,api.info.version,api));
assert(assertStableOffer(configured,structuredClone(configured)));
assert.throws(()=>assertStableOffer(core,configured));
for(const r of [86461,172800,604800,2592000,7776000]){
 const c=structuredClone(configured);c.retention.minimumSeconds=c.retention.maximumSeconds=c.limits.minimumRetentionSeconds=r;
 assert(compatibility(c,core,api.info.version,api));
 validateNamed(api,"LogHead",{...positive.LogHead,minimumRetentionSeconds:r});
}
for(const mutate of [
 x=>{x.retention.minimumSeconds=x.retention.maximumSeconds=x.limits.minimumRetentionSeconds=86460;},
 x=>x.retention.maximumSeconds=86461,x=>x.limits.minimumRetentionSeconds=86461,
 x=>x.limits.maxRetainedPayloadBytes=65535,x=>x.limits.maxRetainedMessages=0,
 x=>{x.limits.dataRequestsPerMemberPerMinute=187649984473769;x.limits.controlRequestsPerMemberPerMinute=2;},
 x=>x.limits.newAppendsPerMemberPerDay=1125899906842624,x=>x.limits.maxMessageBytes=65537,
 x=>x.retention.firstAdmissionSeconds=1,x=>x.limits.dataRequestsPerMemberPerMinute=0
]){const c=structuredClone(configured);mutate(c);assert.throws(()=>compatibility(c,core,api.info.version,api));}
const ordered=structuredClone(core);ordered.supportedCoreFeatures.reverse();ordered.limits=Object.fromEntries(Object.entries(ordered.limits).reverse());ordered.supportedOptionalFeatures=["future-optional"];assert(compatibility(ordered,core,api.info.version,api));
for(const mutate of [x=>x.version="0.1.0-draft.17",x=>x.version="1.0.0",x=>x.supportedCoreFeatures.push("unknown-required"),x=>x.supportedCoreFeatures.pop(),x=>x.supportedCoreFeatures[1]=x.supportedCoreFeatures[0],x=>x.supportedOptionalFeatures=["ordered-log"],x=>x.supportedOptionalFeatures=["welcome-delivery"],x=>x.extra=true,x=>x.namespaceCapacity.maxLiveCircles=x.namespaceCapacity.maxLifetimeCircleIDs+1,x=>x.formationProfiles=[],x=>x.push={supported:false,targetProfile:"circlepost-native-target-v1"},x=>x.supportedOptionalFeatures=["push"]]){
 const x=structuredClone(core);mutate(x);assert.throws(()=>compatibility(x,core,api.info.version,api));
}
const p=structuredClone(push);delete p.push.targetProfile;assert.throws(()=>compatibility(p,core,api.info.version,api));
const req=await read("test-vectors/fixtures/push-subscription-request.json");assert.throws(()=>validateNamed(api,"PushSubscription",{...req,token:"aa/bb"}));
const derive=content=>{const a=Object.entries(content??{});if(!a.length)return {media:null,schema:null};assert.equal(a.length,1);const [media,shape]=a[0];return {media,schema:shape.schema?.$ref?.split("/").at(-1)??(media==="application/octet-stream"?"opaque-bytes":null)};};
const catalogue=await readFile(new URL("../spec/ERROR-CODES.md",import.meta.url),"utf8"),codeStatus=new Set(catalogue.split("\n").filter(x=>/^\| \d{3} \| circlepost\./.test(x)).map(x=>{const a=x.split("|").map(x=>x.trim());return a[1]+":"+a[2];}));
let statuses=0;const coveredCodes=new Set();
for(const [path,methods] of Object.entries(api.paths))for(const [method,op] of Object.entries(methods)){
 const row=contract.operations.find(x=>x.id===op.operationId);assert(row);assert.equal(row.path,path);assert.equal(row.method,method.toUpperCase());assert.deepEqual(row.request,derive(op.requestBody?.content));assert.deepEqual(Object.keys(row.responses).sort(),Object.keys(op.responses).sort());
 for(const [status,response] of Object.entries(op.responses)){
  const a=response.$ref?api.components.responses[response.$ref.split("/").at(-1)]:response;
  const {codes,...shape}=row.responses[status];assert.deepEqual(shape,derive(a.content));assert.equal(a.headers["Cache-Control"].schema.const,"no-store");
  if(Number(status)>=400){assert(codes.length);for(const code of codes){assert(codeStatus.has(status+":"+code));assert.notEqual(code,"circlepost.authorization_key_unknown");coveredCodes.add(code);}}
  else assert.deepEqual(codes,[]);
  statuses++;
 }
}
assert.equal(contract.operations.length,13);assert.equal(new Set(contract.operations.map(x=>x.id)).size,13);
assert(coveredCodes.has("circlepost.head_changed")&&coveredCodes.has("circlepost.semantic_error")&&coveredCodes.has("circlepost.circle_capacity"));
const opt={bytes:json(receipt).length,cacheControl:"no-store",challenge:null};
assert(responseContract(api,contract,"appendMessage",201,"application/json",receipt,opt));
assert.throws(()=>responseContract(api,contract,"appendMessage",202,"application/json",receipt,opt));
const err={type:"about:blank",title:"Error",status:409,code:"circlepost.head_changed"};
assert(responseContract(api,contract,"appendMessage",409,"application/problem+json",err,{...opt,bytes:json(err).length}));
assert.throws(()=>responseContract(api,contract,"appendMessage",409,"application/problem+json",{...err,code:"circlepost.circle_conflict"},opt));
assert.throws(()=>responseContract(api,contract,"appendMessage",409,"application/problem+json",{...err,status:400},opt));
assert.throws(()=>responseContract(api,contract,"appendMessage",409,"application/problem+json",{...err,head:"0"},opt));
assert(responseContract(api,contract,"unregisterPushSubscription",204,null,null,{...opt,bytes:0}));
assert.throws(()=>responseContract(api,contract,"unregisterPushSubscription",204,null,null,opt));
const rate={type:"about:blank",title:"Rate",status:429,code:"circlepost.rate_limited"};
assert(responseContract(api,contract,"appendMessage",429,"application/problem+json",rate,{...opt,retryAfter:"1"}));
assert.throws(()=>responseContract(api,contract,"appendMessage",429,"application/problem+json",rate,opt));
// Complete 100-row maximum raw page (8*65536 would fit but 100 rows
// exercise per-record metadata). Exact high decimal sequences.
const first=MAX_SEQ-99n;let remaining=524288;const rows=[];
for(let i=0;i<100;i++){
 const size=Math.floor(remaining/(100-i));remaining-=size;rows.push({messageID:"m1.1796200000."+Buffer.alloc(16,i).toString("base64url"),senderMemberID:"AAECAwQFBgcICQoLDA0ODw",sequence:String(first+BigInt(i)),storedAt:"2026-12-02T10:00:00Z",payload:Buffer.alloc(size,255).toString("base64url")});
}
const maxPage={messages:rows,nextCursor:String(MAX_SEQ),headAtRead:String(MAX_SEQ),retentionFloorAtRead:String(first),hasMore:false,stateAtRead:"active"};
const raw=json(maxPage);assert(raw.length<=725262&&raw.length<PAGE_BYTES);
const decoded=strictJSON(raw,{maxBytes:PAGE_BYTES});validateNamed(api,"MessagePage",decoded);assert.equal(validatePage(decoded,String(first-1n)).decodedBytes,524288);
const extra=structuredClone(maxPage);extra.messages[0].payload=Buffer.alloc(65536).toString("base64url");assert.throws(()=>validatePage(extra,String(first-1n)));

const cid="AAECAwQFBgcICQoLDA0ODw",base="/v1/circles/"+cid;
assert.equal(rawRoute("GET",base+"/messages?after="+MAX_U64).after,String(MAX_U64));
assert.equal(rawRoute("GET",base+"/messages?after="+(MAX_U64+1n)).status,400);
assert.equal(rawRoute("POST",base+"/messages?atHead="+MAX_U64).status,400);
assert.equal(rawRoute("POST",base+"/messages?atHead="+MAX_SEQ).atHead,String(MAX_SEQ));
assert.equal(rawRoute("GET",base+"/messages?after=0&limit="+"9".repeat(3000)).limit,100);
const t=1796200000,body=Uint8Array.of(1),mid="m1."+t+".AAAAAAAAAAAAAAAAAAAAAA";
const append={state:"active",head:String(MAX_SEQ-1n),atHead:String(MAX_SEQ-1n),id:mid,body,now:t,last:t,clockTrusted:true};
assert.deepEqual(conditionalAppend(append),{kind:"admit",sequence:String(MAX_SEQ)});
assert.equal(conditionalAppend({...append,head:String(MAX_SEQ),atHead:String(MAX_SEQ)}).status,503);
assert.deepEqual(conditionalAppend({...append,head:String(MAX_SEQ),retained:{sequence:String(MAX_SEQ),payload:body}}),{kind:"retry",sequence:String(MAX_SEQ)});
assert.equal(conditionalAppend({...append,atHead:String(MAX_U64)}).status,400);
assert.equal(MAX_UTC_SECOND,MAX_SECOND);assert.equal(deadline(MAX_SECOND-RETENTION_SECONDS,RETENTION_SECONDS),MAX_SECOND);
assert.throws(()=>deadline(MAX_SECOND-RETENTION_SECONDS+1,RETENTION_SECONDS));
const late=MAX_SECOND-RETENTION_SECONDS+1;
assert.equal(conditionalAppend({...append,now:late,last:late,id:"m1."+late+".AAAAAAAAAAAAAAAAAAAAAA"}).status,503);
assert.equal(planRetention(String(MAX_SEQ),String(MAX_SEQ),[{sequence:String(MAX_SEQ),storedAt:MAX_SECOND-RETENTION_SECONDS}],MAX_SECOND,MAX_SECOND-1,true).retentionFloor,String(MAX_U64));
assert.throws(()=>createLeaveReceipt(cid,cid,MAX_SECOND,String(MAX_SEQ),MAX_SECOND));
assert.throws(()=>createLeaveReceipt(cid,cid,t,String(MAX_U64),t));
assert.equal(timeValid({created:MAX_SECOND-1,expires:MAX_SECOND+1},MAX_SECOND-1),false);
console.log("PASS AC-05 wire: "+parseNeg+" strict parser negatives; 17 schema keyword inventories, representative shape and semantic positives/negatives, "+statuses+" operation/status rows, exact UTC/UInt64 boundaries, "+raw.length+" byte 100-row/524288-byte max-payload page (bound 725262). NOT_RUN independent general JSON Schema engine, actual raw HTTP/native parsing and deployed longest-prefix proof.");

const lastRateCap=structuredClone(configured);lastRateCap.limits.dataRequestsPerMemberPerMinute=187649984473769;lastRateCap.limits.controlRequestsPerMemberPerMinute=1;
assert(compatibility(lastRateCap,core,api.info.version,api));
lastRateCap.limits.controlRequestsPerMemberPerMinute=2;assert.throws(()=>compatibility(lastRateCap,core,api.info.version,api));
console.log("PASS configured discovery combined nonce-capacity boundary.");

// CP-E09: shared boundary vectors, run against every reference function that takes such a value.
const shared=await read("test-vectors/fixtures/wire-boundaries.json");
const accepts=f=>{try{f();return true;}catch{return false;}};
const code=d=>d.code??null;
for(const c of shared.decimalStrings){
 assert.equal(accepts(()=>sequence(c.text,{positive:true,head:true})),c.sequence,"sequence "+c.id);
 assert.equal(accepts(()=>sequence(c.text,{head:true})),c.head,"head "+c.id);
 assert.equal(accepts(()=>sequence(c.text,{positive:true})),c.floor,"floor "+c.id);
 assert.equal(accepts(()=>sequence(c.text)),c.cursor,"cursor "+c.id);
 const fetched=rawRoute("GET",base+"/messages?after="+c.text),appended=rawRoute("POST",base+"/messages?atHead="+c.text);
 assert.equal(fetched.kind==="route"?fetched.after:fetched.status,c.cursor?c.text:400,"after "+c.id);
 assert.equal(appended.kind==="route"?appended.atHead:appended.status,c.head?c.text:400,"atHead "+c.id);
}
for(const c of shared.jsonIntegers){
 assert.equal(accepts(()=>strictJSON(bytes('{"n":'+c.token+"}"))),c.integer,"integer "+c.id);
 assert.equal(accepts(()=>second(strictJSON(bytes('{"n":'+c.token+"}")).n)),c.utcSecond,"UTC second "+c.id);
}
for(const c of shared.utcStrings){
 if(c.second===null)assert.throws(()=>utc(c.text),"UTC string "+c.id);
 else assert.equal(utc(c.text),c.second,"UTC string "+c.id);
}
for(const c of shared.fetchLimits){
 const d=rawRoute("GET",base+"/messages?after=0&limit="+c.text);
 assert.equal(d.kind==="route"?d.limit:d.status,c.rows??400,"limit "+c.id);
}
for(const c of shared.fetchCursors){
 const d=cursorDecision(c.after,c.head,c.retentionFloor);
 assert.deepEqual([d.status,code(d)],[c.status,c.code],"fetch "+c.id);
 const next=c.status===200&&BigInt(c.after)<BigInt(c.head)?String(BigInt(c.after)+1n):null;
 assert.equal(next,c.firstSequence,"first row "+c.id);
}
for(const c of shared.appendPositions){
 const d=conditionalAppend({...append,head:c.head,atHead:c.atHead,now:c.now,last:c.now,id:"m1."+c.now+".AAAAAAAAAAAAAAAAAAAAAA",retentionSeconds:c.retentionSeconds});
 assert.deepEqual([d.kind==="admit"?201:d.status,code(d),d.sequence??null],[c.status,c.code,c.sequence],"append "+c.id);
}
for(const c of shared.messageIDs){
 const d=conditionalAppend({...append,id:c.messageID,now:c.now,last:c.now});
 assert.deepEqual([d.kind==="admit"?201:d.status,code(d)],[c.status,c.code],"MessageID "+c.id);
}
for(const c of shared.signatureTimes)assert.equal(timeValid(c,c.now),c.valid,"signature time "+c.id);
for(const c of shared.deadlines){
 const end=c.kind==="formation"?()=>{deadline(c.start,c.seconds+601);return deadline(c.start,c.seconds);}:()=>deadline(c.start,c.seconds);
 if(c.deadline===null)assert.throws(end,"deadline "+c.id);else assert.equal(end(),c.deadline,"deadline "+c.id);
}
for(const c of shared.retentionExpiry){
 const plan=planRetention("1","1",[{sequence:"1",storedAt:c.storedAt}],c.now,c.storedAt,true,c.retentionSeconds);
 assert.equal(plan.retentionFloor,c.retained?"1":"2","expiry "+c.id);
}
const sharedCases=Object.values(shared).filter(Array.isArray).flat().filter(c=>typeof c==="object");
console.log("PASS CP-E09 shared boundary vectors: "+sharedCases.length+" cases against the reference model. NOT_RUN every client and Delivery Service.");
