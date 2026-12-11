import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createPrivateKey, createPublicKey, sign, verify } from "node:crypto";
import { decideClosure, createLeaveReceipt, validBodylessLeaveShape, LEAVE_RECEIPT_SECONDS } from "../providers/cloudflare/src/closure-policy.ts";
import worker from "../providers/cloudflare/src/index.ts";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixture=async n=>read("protocol/fixtures/"+n+".json");
const api=await read("specification/openapi/circlepost-v1.json"), p=await fixture("circle-provision-provider-regression");
// CDA-E04: the provision body carries no CircleID; the Provider assigns it.
// Synthetic provider-assigned value, the one the leave-receipt fixtures carry.
const CIRCLE_ID="AAECAwQFBgcICQoLDA0ODw";
assert(!Object.hasOwn(p,"circleID"));assert.notEqual(CIRCLE_ID,p.formationID);
const first=await fixture("leave-receipt-first"), later=await fixture("leave-receipt-later");
const head=await fixture("log-head-closed"), page=await fixture("message-page-closed"), active=await fixture("message-page");
const route=api.paths["/v1/circles/{circleID}/leave"].post, schemas=api.components.schemas;
assert.equal(route.requestBody,undefined);
assert.equal(route.responses["200"].content["application/json"].schema.$ref,"#/components/schemas/LeaveReceipt");
assert(!route.parameters.some(x=>x.in==="query"||x.$ref==="#/components/parameters/ContentDigest"));
assert.deepEqual(Object.keys(first).sort(),[...schemas.LeaveReceipt.required].sort());
assert.equal(schemas.LeaveReceipt.additionalProperties,false);
assert.equal(schemas.LeaveReceipt.properties.state.const,"closed");
assert.deepEqual(first,createLeaveReceipt(CIRCLE_ID,p.roster[0].memberID,first.closedAt,first.finalHead,first.closedAt));
assert.deepEqual(later,createLeaveReceipt(CIRCLE_ID,p.roster[1].memberID,first.closedAt,first.finalHead,later.departedAt));
assert.equal(LEAVE_RECEIPT_SECONDS,86400);
assert.equal(head.state,"closed"); assert.equal(head.head,first.finalHead); assert.equal(head.closedAt,first.closedAt);
assert.equal(page.stateAtRead,"closed"); assert.equal(page.headAtRead,first.finalHead); assert.equal(page.closedAt,first.closedAt);
assert.equal(BigInt(head.retentionFloor),BigInt(head.head)+1n);
assert.equal(page.nextCursor,first.finalHead); assert.equal(page.hasMore,false);
assert(BigInt(first.finalHead)>BigInt(Number.MAX_SAFE_INTEGER));
assert.equal(active.stateAtRead,"active"); assert(!Object.hasOwn(active,"closedAt"));
for(const [schemaName,stateKey] of [["LogHead","state"],["MessagePage","stateAtRead"]]){
  const s=schemas[schemaName], c=s.allOf.find(v=>v.if?.properties?.[stateKey]?.const==="closed");
  assert(s.required.includes(stateKey)); assert.deepEqual(s.properties[stateKey].enum,["active","closed"]);
  assert.deepEqual(c.then.required,["closedAt"]); assert.deepEqual(c.else.not.required,["closedAt"]);
}
for(const [path,methods] of Object.entries(api.paths)){
 // CP-CA-001 admission tokens are not a Circle-scoped operation (no 410 lifecycle).
 if(path==="/v1/capabilities"||path==="/v1/admission/tokens"||path.endsWith("/head")||path.endsWith("/leave"))continue;
 for(const op of Object.values(methods))if(op.operationId&&op.operationId!=="fetchMessages")assert(op.responses["410"],op.operationId);
}
for(const bad of ["","-1","00","1.0","1e4","abc"]) assert.throws(()=>createLeaveReceipt(CIRCLE_ID,first.memberID,first.closedAt,bad,first.departedAt));
assert.throws(()=>createLeaveReceipt(CIRCLE_ID,first.memberID,first.closedAt,"0",first.closedAt-1));
assert.throws(()=>createLeaveReceipt(CIRCLE_ID,first.memberID,Number.MAX_SAFE_INTEGER,"0",Number.MAX_SAFE_INTEGER));
assert.equal(createLeaveReceipt(CIRCLE_ID,first.memberID,first.closedAt,"0",first.closedAt).finalHead,"0");

const key=p.roster[0].authorizationKey, member=p.roster[0].memberID;
const current={circleID:CIRCLE_ID,memberID:member,keyID:key.keyID,keyState:"active"};
const scope={circleID:CIRCLE_ID,state:"active",formationOutcome:"activated",memberID:member,memberState:"active",currentKeyID:key.keyID};
const closed={...scope,state:"closed",closedAt:first.closedAt};
const departed={...closed,memberState:"departed",currentKeyID:null,receipt:{authorizingKeyID:key.keyID,value:first}};
const old={...current,keyState:"revoked"};
const now=first.departedAt;
let cases=0;
function check(s,k,op,time,kind,status){
 const v=decideClosure(s,k,op,time); assert.equal(v.kind,kind,JSON.stringify({s,k,op,time})); if(status!==undefined)assert.equal(v.status,status);
 cases++; return v;
}
for(const op of ["head","fetch","leave","other"]){
 check(scope,current,op,now,op==="leave"?"depart":"defer");
 check(closed,current,op,now,op==="leave"?"depart":op==="other"?"deny":"read",op==="other"?410:undefined);
 for(const keyState of ["pending","retired","revoked","expired"]){
  check(closed,{...current,keyState},op,now,"deny",403);
 }
 check(closed,{...current,keyID:"wrong-key"},op,now,"deny",403);
 check(closed,{...current,circleID:"wrong-circle"},op,now,"deny",404);
 check(closed,{...current,memberID:"wrong-member"},op,now,"deny",404);
 check(departed,old,op,now,op==="leave"?"receipt":"deny",op==="leave"?undefined:404);
 check(departed,{...old,keyID:"wrong-key"},op,now,"deny",404);
 check(departed,{...current,keyState:"retired"},op,now,"deny",404);
}
for(const [state,formationOutcome] of [["pending","pending"],["closed","aborted"],["closed","expired"]]){
 check({...scope,state,formationOutcome,memberState:"pending"}, {...current,keyState:"pending"},"leave",now,"deny",403);
}
for(const keyState of ["pending","retired","expired","revoked"])check(scope,{...current,keyState},"leave",now,"deny",403);
assert.deepEqual(check(departed,old,"leave",first.receiptExpiresAt-1,"receipt").value,first);
check(departed,old,"leave",first.receiptExpiresAt,"deny",404);
check(departed,old,"leave",first.departedAt-1,"deny",503);
check(departed,old,"leave",Number.NaN,"deny",503);
check({...departed,receipt:undefined},old,"leave",now,"deny",404);
check({...departed,receipt:{authorizingKeyID:key.keyID,value:{...first,memberID:"wrong"}}},old,"leave",now,"deny",404);
const uri=p.deliveryOrigin+"/v1/circles/"+CIRCLE_ID+"/leave";
assert(validBodylessLeaveShape(new Request(uri,{method:"POST"}),CIRCLE_ID));
let shapeCases=0;
for(const [target,options] of [[uri+"?x=1",{method:"POST"}],[uri+"?",{method:"POST"}],[uri+"/",{method:"POST"}],[uri,{method:"GET"}],[uri,{method:"POST",body:"x"}],[uri,{method:"POST",body:""}],...["Content-Type","Content-Digest","Content-Encoding"].map(h=>[uri,{method:"POST",headers:{[h]:"x"}}])]){
 assert(!validBodylessLeaveShape(new Request(target,options),CIRCLE_ID)); shapeCases++;
}
// Real Ed25519 bodyless signature primitive, using the public deterministic test
// seed of the first formation fixture key. Not a general HTTP signature parser.
const privateKey=createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),Buffer.alloc(32,1)]),format:"der",type:"pkcs8"});
const publicKey=createPublicKey(privateKey);
assert.equal(publicKey.export({format:"der",type:"spki"}).subarray(-32).toString("base64url"),key.publicKey);
const nonce=Buffer.alloc(16,17).toString("base64url"), nextNonce=Buffer.alloc(16,18).toString("base64url");
function base(method,target,who,keyID,nonce,created=now,expires=now+300){
 const params='("@method" "@target-uri" "circlepost-member-id");created='+created+';expires='+expires+';keyid="'+keyID+'";nonce="'+nonce+'";tag="circlepost-v1"';
 return ['"@method": '+method,'"@target-uri": '+target,'"circlepost-member-id": '+who,'"@signature-params": '+params].join("\n");
}
const original=base("POST",uri,member,key.keyID,nonce), sig=sign(null,Buffer.from(original),privateKey);
assert.equal(sig.length,64); assert(verify(null,Buffer.from(original),publicKey,sig));
for(const changed of [base("GET",uri,member,key.keyID,nonce),base("POST",uri+"/",member,key.keyID,nonce),base("POST",uri.replace(CIRCLE_ID,p.formationID),member,key.keyID,nonce),base("POST",uri,p.roster[1].memberID,key.keyID,nonce),base("POST",uri,member,p.roster[1].authorizationKey.keyID,nonce),base("POST",uri,member,key.keyID,nextNonce),base("POST",uri,member,key.keyID,nonce,now,now+299)])assert(!verify(null,Buffer.from(changed),publicKey,sig));
const retry=base("POST",uri,member,key.keyID,nextNonce,now+1,now+301);
const retrySig=sign(null,Buffer.from(retry),privateKey);assert(verify(null,Buffer.from(retry),publicKey,retrySig));assert(!sig.equals(retrySig));
const env=new Proxy({},{get(){throw Error("unexpected storage lookup");}});
const scaffold=await worker.fetch(new Request(uri,{method:"POST"}),env);
assert.equal(scaffold.status,501);assert.equal((await scaffold.json()).code,"circlepost.reference_provider_incomplete");
console.log("PASS CP-CL-001: 4 closure fixtures, exact receipt/window and >2^53 finalHead, conditional snapshots, bodyless contract, "+cases+" policy decisions, "+shapeCases+" shape negatives, genuine Ed25519 Leave and fresh retry primitive (7 tampering negatives), Worker remains fail-closed.");
console.log("NOT_RUN full signature/HTTP dispatch, durable provider nonce/revocation/concurrency, client/MLS, backup and deployment qualification.");
