import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { RETENTION_SECONDS as R, FIRST_ADMISSION_SECONDS as A, FUTURE_ISSUED_SECONDS as S,
  configuredRetention, parseMessageID, decideAppendID, planRetention, cursorDecision, trustedSecond, closedAccessDeadline, canRetireClosed } from "../providers/cloudflare/src/retention-policy.ts";
import { decideClosure, createLeaveReceipt } from "../providers/cloudflare/src/closure-policy.ts";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixture=n=>read("protocol/fixtures/"+n+".json");
const api=await read("specification/openapi/circlepost-v1.json"), schemas=api.components.schemas;
assert.equal(R,90*86400); assert.equal(A,86400); assert.equal(S,60);
const expected={policy:"time-based",minimumSeconds:R,maximumSeconds:R,firstAdmissionSeconds:A,maximumFutureIssuedSeconds:S};
for(const name of ["capabilities-core","capabilities-push"]){
  const c=await fixture(name);
  assert.deepEqual(c.retention,expected); assert.equal(c.limits.minimumRetentionSeconds,R);
}
for(const [k,v] of Object.entries(expected)){const p=schemas.Capabilities.properties.retention.properties[k];if(k==="minimumSeconds"||k==="maximumSeconds"){assert.equal(p.minimum,86461);assert.equal(p.maximum,7776000);}else assert.equal(p.const,v);}
assert.equal(schemas.LogHead.properties.minimumRetentionSeconds.minimum,86461);assert.equal(schemas.LogHead.properties.minimumRetentionSeconds.maximum,R);
assert.equal((await fixture("log-head-closed")).minimumRetentionSeconds,R);
const post=api.paths["/v1/circles/{circleID}/messages"].post;
assert(post.responses["400"]); assert(post.responses["410"].description.includes("circlepost.message_id_expired"));
const pattern=new RegExp(post.parameters.find(x=>x.name==="CirclePost-Message-ID").schema.pattern);
for(const message of [await fixture("append-receipt"),...(await fixture("message-page")).messages]){
  assert(pattern.test(message.messageID));
  const issued=parseMessageID(message.messageID);
  assert(issued<=Date.parse(message.storedAt)/1000+S);
}
assert.equal(Object.values(api.paths).flatMap(x=>Object.values(x)).filter(x=>x.operationId).length,13);
assert(!Object.keys(api.paths).some(x=>/recall|archive|restore|successor|projection|delete-message/i.test(x)));

const time=1796040300, make=(t)=>"m1."+t+".AAAAAAAAAAAAAAAAAAAAAA";
let idCases=0;
for(const bad of ["","m1.01.AAAAAAAAAAAAAAAAAAAAAA","m1.-1.AAAAAAAAAAAAAAAAAAAAAA","m1.1.1.AAAAAAAAAAAAAAAAAAAAAA","m1.1.AAAAAAAAAAAAAAAAAAAAAB","m1.1.AAAAAAAAAAAAAAAAAAAAAA=","m1.9007199254740992.AAAAAAAAAAAAAAAAAAAAAA","m1.9007199254740991.AAAAAAAAAAAAAAAAAAAAAA",make(time)+"\n","m2.1.AAAAAAAAAAAAAAAAAAAAAA"]){
  assert.throws(()=>parseMessageID(bad));idCases++;
}
const body=new Uint8Array([0,1,255]), altered=new Uint8Array([0,1,254]);
function decision(id,now,retained,kind,status){
 const v=decideAppendID(id,now,body,retained);assert.equal(v.kind,kind);if(status)assert.equal(v.status,status);idCases++;
}
decision(make(time),time,undefined,"admit");
decision(make(time-A+1),time,undefined,"admit");
decision(make(time-A),time,undefined,"deny",410);
decision(make(time+S),time,undefined,"admit");
decision(make(time+S+1),time,undefined,"deny",400);
decision(make(time),time+R-1,body,"retry");
decision(make(time),time+R-1,altered,"deny",409);
decision(make(time),time+R,undefined,"deny",410);
// Strongest possible future-issued ID at first acceptance is still stale after purge.
decision(make(time+S),time+R,undefined,"deny",410);
decision(make(time),time+2*R,undefined,"deny",410);
assert.throws(()=>trustedSecond(time-1,time,true));assert.throws(()=>trustedSecond(time,time,false));
assert.throws(()=>trustedSecond(Number.MAX_SAFE_INTEGER,time,true));
assert.throws(()=>trustedSecond(time+0.5,time,true));

const a=9007199254740991n,b=a+1n,c=b+1n,d=c+1n;
const rows=[{sequence:String(a),storedAt:time},{sequence:String(b),storedAt:time+1},{sequence:String(c),storedAt:time+1},{sequence:String(d),storedAt:time+2}];
const before=planRetention(String(d),String(a),rows,time+R-1,time,true);
assert.deepEqual(before.expiredSequences,[]);assert.equal(before.retentionFloor,String(a));
const at=planRetention(String(d),String(a),rows,time+R,time,true);
assert.deepEqual(at.expiredSequences,[String(a)]);assert.equal(at.retentionFloor,String(b));assert.equal(at.head,String(d));
const next=planRetention(String(d),String(b),rows.slice(1),time+R+1,time+R,true);
assert.deepEqual(next.expiredSequences,[String(b),String(c)]);assert.equal(next.retentionFloor,String(d));
const all=planRetention(String(d),String(d),rows.slice(3),time+R+2,time+R+1,true);
assert.deepEqual(all.expiredSequences,[String(d)]);assert.equal(all.retentionFloor,String(d+1n));assert.equal(all.head,String(d));
assert.equal(planRetention("0","1",[],time,0,true).retentionFloor,"1");
assert.equal(planRetention(String(d),String(d+1n),[],time+R+3,time+R+2,true).head,String(d));
assert.deepEqual(cursorDecision(String(a-1n),String(d),String(b)),{status:410,code:"circlepost.cursor_expired",requestedCursor:String(a-1n),retentionFloor:String(b),head:String(d)});
assert.equal(cursorDecision(String(a),String(d),String(b)).status,200);
assert.equal(cursorDecision(String(d),String(d),String(d+1n)).status,200);
assert.equal(cursorDecision(String(d-1n),String(d),String(d+1n)).status,410);
assert.equal(cursorDecision(String(d+1n),String(d),String(d+1n)).status,400);
for(const badRows of [rows.slice(1),[rows[0],rows[2],rows[1],rows[3]],[rows[0],{...rows[1],storedAt:time-1},rows[2],rows[3]],[...rows.slice(0,3),{...rows[3],storedAt:time+R+1}]]){
  assert.throws(()=>planRetention(String(d),String(a),badRows,time+R,time,true));
}
assert.throws(()=>planRetention("00","1",[],time,0,true));
assert.throws(()=>planRetention("0","0",[],time,0,true));

// CDA-E04: provider-assigned synthetic CircleID (leave-receipt fixtures); no CircleID in the provision body.
const CIRCLE_ID="AAECAwQFBgcICQoLDA0ODw";
const p=await fixture("circle-provision-provider-regression"), member=p.roster[0].memberID,key=p.roster[0].authorizationKey.keyID, cutoff=closedAccessDeadline(time);
assert(!Object.hasOwn(p,"circleID"));assert.equal((await fixture("leave-receipt-first")).circleID,CIRCLE_ID);
const scope={circleID:CIRCLE_ID,state:"closed",formationOutcome:"activated",memberID:member,memberState:"active",currentKeyID:key,closedAt:time};
const proof={circleID:CIRCLE_ID,memberID:member,keyID:key,keyState:"active"};
for(const op of ["head","fetch","leave","other"]){
  assert.equal(decideClosure(scope,proof,op,cutoff).status,404);
  assert.equal(decideClosure(scope,proof,op,cutoff+1).status,404);
}
assert.equal(decideClosure(scope,proof,"head",cutoff-1).kind,"read");
assert.equal(decideClosure(scope,proof,"leave",cutoff-1).kind,"depart");
const receipt=createLeaveReceipt(CIRCLE_ID,member,time,String(d),cutoff-1);
const departed={...scope,memberState:"departed",currentKeyID:null,receipt:{authorizingKeyID:key,value:receipt}};
assert.deepEqual(decideClosure(departed,{...proof,keyState:"revoked"},"leave",cutoff).value,receipt);
assert.equal(decideClosure(departed,{...proof,keyState:"revoked"},"leave",receipt.receiptExpiresAt).status,404);
assert.equal(decideClosure(departed,{...proof,keyState:"revoked"},"fetch",cutoff).status,404);
assert.equal(decideClosure({...scope,closedAt:undefined},proof,"head",time).status,503);
assert(!canRetireClosed(cutoff-1,cutoff,false,[],[]));
assert(!canRetireClosed(cutoff,cutoff,true,[],[]));
assert(!canRetireClosed(cutoff,cutoff,false,[receipt.receiptExpiresAt],[]));
assert(!canRetireClosed(receipt.receiptExpiresAt,cutoff,false,[receipt.receiptExpiresAt],[receipt.receiptExpiresAt+300]));
assert(!canRetireClosed(receipt.receiptExpiresAt+300,cutoff,false,[],[receipt.receiptExpiresAt+300]));
assert(canRetireClosed(receipt.receiptExpiresAt+301,cutoff,false,[],[receipt.receiptExpiresAt+300]));
assert(!canRetireClosed(time+300,time,false,[],[],time+300));
assert(canRetireClosed(time+301,time,false,[],[],time+300));
console.log("PASS CP-RT-001: 90-day configured example, "+idCases+" MessageID admission/retry cases, strict expiry/prefix and cursor boundaries beyond 2^53, invalid storage/clock negatives, closed-reader cutoff, earned receipt/nonce and formation grace.");
console.log("NOT_RUN actual Provider clock, maintenance alarms, authenticated dispatch, client durable MLS integration, backup/physical erasure and deployment qualification.");

// Each selected stable offer uses the same expiry and idempotency contract.
for(const r of [86461,172800,604800,2592000,7776000]){
 assert.equal(configuredRetention(r),r);
 assert.equal(planRetention("1","1",[{sequence:"1",storedAt:time}],time+r-1,time,true,r).retentionFloor,"1");
 assert.equal(planRetention("1","1",[{sequence:"1",storedAt:time}],time+r,time,true,r).retentionFloor,"2");
 decision(make(time+S),time+r,undefined,"deny",410);
 const cut=closedAccessDeadline(time,r);
 assert.equal(decideClosure(scope,proof,"head",cut-1,r).kind,"read");
 assert.equal(decideClosure(scope,proof,"head",cut,r).status,404);
 const rr=createLeaveReceipt(CIRCLE_ID,member,time,String(d),cut-1);
 const ss={...scope,memberState:"departed",currentKeyID:null,receipt:{authorizingKeyID:key,value:rr}};
 assert.deepEqual(decideClosure(ss,{...proof,keyState:"revoked"},"leave",cut,r).value,rr);
 assert.equal(decideClosure(ss,{...proof,keyState:"revoked"},"leave",rr.receiptExpiresAt,r).status,404);
}
for(const r of [0,86460,86461.5,7776001,Number.MAX_SAFE_INTEGER+1])assert.throws(()=>configuredRetention(r));
console.log("PASS configured R boundaries, prefix expiry, tombstone-free MessageID non-reuse and independently earned LeaveReceipt grace (five offers).");
