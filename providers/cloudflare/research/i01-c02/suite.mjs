import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {canonicalCircle} from "./signed-driver.mjs";
const T=1800000000;
const DAY=86400;
const bytesToB64=b=>Buffer.from(b).toString("base64url");
const nonce=n=>bytesToB64(Buffer.from(Array.from({length:16},(_,i)=>(n+i)&255)));
const messageID=(issued,n)=>"m1."+issued+"."+nonce(n);
let counter=0;
const proof=(f,member,now)=>({
 // Draft.21 (CDA-E04): formation routes are addressed by FormationID,
 // all other routes by the Provider-assigned CircleID.
 circleID:f.circleID,formationID:f.formationID,origin:f.providerOrigin,memberID:member.memberID,keyID:member.authorizationKey.keyID,
 nonce:nonce(++counter),createdAt:now-1,expiresAt:now+299
});
export async function runSuite(driver,fixtures) {
 const formation=fixtures.formation;
 const memberA=formation.roster[0],memberB=formation.roster[1];
 const small={origin:formation.providerOrigin,retentionSeconds:2*DAY,maxRetainedMessages:2,
  maxRetainedPayloadBytes:131072,dataRequestsPerMemberPerMinute:100,
  controlRequestsPerMemberPerMinute:20,newAppendsPerMemberPerDay:100,
  maxLiveCircles:10};
 const scopes=new Map();
 const call=async(circleID,op,extra={})=>driver.call({circleID,scope:scopes.get(circleID),op,now:extra.now??T,...extra});
 const seed=async(circleID,offer=small)=>{
  const f={...formation,circleID};
  scopes.set(circleID,{circleID,offer});
  assert.equal((await call(circleID,"seed",{formation:f,offer,now:T})).kind,"seeded");
  return f;
 };
 const admit=async(f,member,operation,now,grantID,mutateAfterAdmit=false)=>{
  const p=proof(f,member,now);
  const result=await call(f.circleID,"admit",{proof:p,operation,grantID,now,mutateAfterAdmit});
  return {result,proof:p};
 };
 // The draft.21 descriptor carries no CircleID; this test world assigns one.
 assert(!Object.hasOwn(formation,"circleID"));
 const mainID=canonicalCircle("main");
 const f=await seed(mainID);
 let a=await admit(f,memberA,{kind:"head"},T,"head-0");
 assert.equal(a.result.kind,"admitted");
 let h=await call(mainID,"head",{grantID:"head-0",now:T});
 assert.equal(h.status,200);assert.equal(h.head,"0");assert.equal(h.retentionFloor,"1");
 // One-use grant and durable proof nonce survive an object restart.
 const spent=await admit(f,memberA,{kind:"head"},T,"restart-old");
 assert.equal(spent.result.kind,"admitted");
 await driver.restart();
 const old=await call(mainID,"head",{grantID:"restart-old",now:T});
 assert.equal(old.code,"cda.authentication_failed");
 const replay=await call(mainID,"admit",{proof:spent.proof,operation:{kind:"head"},grantID:"restart-replay",now:T});
 assert.equal(replay.code,"cda.nonce_replayed");

 // Append one; the store owns an immutable copy of the exact payload.
 const body1=Uint8Array.from([1,2,3,4]);
 const id1=messageID(T,21);
 const first=await admit(f,memberA,{kind:"append",messageID:id1,atHead:"0",payload:bytesToB64(body1)},T,"append-1",true);
 assert.equal(first.result.kind,"admitted");
 const r1=await call(mainID,"append",{grantID:"append-1",now:T});
 assert.equal(r1.status,201,JSON.stringify(r1));assert.equal(r1.sequence,"1");assert.equal(r1.messageID,id1);

 // Retained exact retry uses a fresh proof and same immutable MessageID/body/predecessor.
 const retry=await admit(f,memberA,{kind:"append",messageID:id1,atHead:"0",payload:bytesToB64(Uint8Array.from([1,2,3,4]))},T+1,"retry-1");
 assert.equal(retry.result.kind,"admitted");
 const rr=await call(mainID,"append",{grantID:"retry-1",now:T+1});
 assert.equal(rr.status,200);assert.equal(rr.sequence,"1");assert.equal(rr.storedAt,r1.storedAt);

 const conflict=await admit(f,memberA,{kind:"append",messageID:id1,atHead:"0",payload:bytesToB64(Uint8Array.from([9]))},T+1,"conflict-body");
 assert.equal((await call(mainID,"append",{grantID:"conflict-body",now:T+1})).code,"cda.message_id_conflict");
 const predecessor=await admit(f,memberA,{kind:"append",messageID:id1,atHead:"1",payload:bytesToB64(Uint8Array.from([1,2,3,4]))},T+1,"conflict-predecessor");
 assert.equal((await call(mainID,"append",{grantID:"conflict-predecessor",now:T+1})).code,"cda.message_id_conflict");

 const secondID=messageID(T+1,22);
 const second=await admit(f,memberB,{kind:"append",messageID:secondID,atHead:"1",payload:bytesToB64(new Uint8Array(65536).fill(7))},T+1,"append-2");
 assert.equal(second.result.kind,"admitted");
 const r2=await call(mainID,"append",{grantID:"append-2",now:T+1});
 assert.equal(r2.status,201);assert.equal(r2.sequence,"2");

 const capacityID=messageID(T+2,23);
 await admit(f,memberA,{kind:"append",messageID:capacityID,atHead:"2",payload:bytesToB64(Uint8Array.from([8]))},T+2,"capacity");
 const capResult=await call(mainID,"append",{grantID:"capacity",now:T+2});
 assert.equal(capResult.status,429);assert.equal(capResult.code,"cda.circle_capacity");
 assert.equal(capResult.retryAfter,2*DAY-2);

 const page=await admit(f,memberB,{kind:"fetch",after:"0",limit:"100"},T+2,"fetch-1");
 assert.equal(page.result.kind,"admitted");
 const fetched=await call(mainID,"fetch",{grantID:"fetch-1",now:T+2});
 assert.equal(fetched.status,200);assert.equal(fetched.messages.length,2);
 assert.equal(fetched.messages[0].sequence,"1");assert.equal(fetched.messages[1].sequence,"2");
 assert.equal(fetched.messages[0].payload,bytesToB64(Uint8Array.from([1,2,3,4])));
 assert.equal(fetched.hasMore,false);assert.equal(fetched.nextCursor,"2");

 // Wrong operation consumes the one-use grant; it cannot be retargeted.
 await admit(f,memberA,{kind:"append",messageID:messageID(T+3,24),atHead:"2",payload:bytesToB64(Uint8Array.from([1]))},T+3,"wrong-kind");
 assert.equal((await call(mainID,"head",{grantID:"wrong-kind",now:T+3})).code,"cda.authentication_failed");
 assert.equal((await call(mainID,"append",{grantID:"wrong-kind",now:T+3})).code,"cda.authentication_failed");

 // Rollback witness in a separate Circle with available capacity.
 const rollbackID="rollback-circle";
 const rollbackOffer={...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576};
 const rf=await seed(rollbackID,rollbackOffer);
 await call(rollbackID,"inject-head-abort",{sequence:"1",now:T});
 const thirdID=messageID(T,25),thirdBody=Uint8Array.from([3,3,3]);
 const failedProof=await admit(rf,memberA,{kind:"append",messageID:thirdID,atHead:"0",payload:bytesToB64(thirdBody)},T,"abort-append");
 assert.equal(failedProof.result.kind,"admitted");
 const aborted=await call(rollbackID,"append",{grantID:"abort-append",now:T});
 assert.equal(aborted.status,503);assert.equal(aborted.code,"cda.provider_unavailable");
 await call(rollbackID,"remove-head-abort",{now:T});
 const afterAbort=await call(rollbackID,"inspect",{now:T});
 assert.equal(afterAbort.meta.head_sequence,"0");assert.equal(afterAbort.meta.retained_message_count,0);
 assert.equal(afterAbort.windows.find(x=>x.member_id===memberA.memberID).new_appends,0);
 await driver.restart();
 const replayAbort=await call(rollbackID,"admit",{proof:failedProof.proof,operation:{kind:"append",messageID:thirdID,atHead:"0",payload:bytesToB64(thirdBody)},grantID:"replayed-abort",now:T});
 assert.equal(replayAbort.code,"cda.nonce_replayed");
 const proofAfterAbort=proof(rf,memberA,T);
 const retryAdmission=await call(rollbackID,"admit",{proof:proofAfterAbort,operation:{kind:"append",messageID:thirdID,atHead:"0",payload:bytesToB64(thirdBody)},grantID:"retry-after-abort",now:T});
 assert.equal(retryAdmission.kind,"admitted");
 const committed=await call(rollbackID,"append",{grantID:"retry-after-abort",now:T});
 assert.equal(committed.status,201);

 // Capacity is freed only at the exact first-message expiry boundary.
 const before=await admit(f,memberA,{kind:"head"},T+2*DAY-1,"before-expiry");
 const hb=await call(mainID,"head",{grantID:"before-expiry",now:T+2*DAY-1});
 assert.equal(hb.status,200);assert.equal(hb.retentionFloor,"1");
 const at=await admit(f,memberA,{kind:"head"},T+2*DAY,"at-expiry");
 const ha=await call(mainID,"head",{grantID:"at-expiry",now:T+2*DAY});
 assert.equal(ha.status,200);assert.equal(ha.head,"2");assert.equal(ha.retentionFloor,"2");
 const gap=await admit(f,memberA,{kind:"fetch",after:"0"},T+2*DAY,"gap");
 const gapResult=await call(mainID,"fetch",{grantID:"gap",now:T+2*DAY});
 assert.equal(gapResult.status,410);assert.equal(gapResult.code,"cda.cursor_expired");
 const suffix=await admit(f,memberB,{kind:"fetch",after:"1"},T+2*DAY,"suffix");
 const suffixResult=await call(mainID,"fetch",{grantID:"suffix",now:T+2*DAY});
 assert.equal(suffixResult.status,200);assert.equal(suffixResult.messages.length,1);
 assert.equal(suffixResult.messages[0].sequence,"2");

 // Exact data-lane limit: a rejected proof does not consume its nonce; after
 // the UTC minute rolls over, the same still-valid nonce may be admitted.
 const rateID="rate-circle";
 const rateOffer={...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576,dataRequestsPerMemberPerMinute:1};
 const rateFormation=await seed(rateID,rateOffer);
 const rateProof=proof(rateFormation,memberA,T);
 const firstRate=await call(rateID,"admit",{proof:rateProof,operation:{kind:"head"},grantID:"rate-1",now:T});
 assert.equal(firstRate.kind,"admitted");
 await call(rateID,"head",{grantID:"rate-1",now:T});
 const limitedProof=proof(rateFormation,memberA,T);
 const limited=await call(rateID,"admit",{proof:limitedProof,operation:{kind:"head"},grantID:"rate-2",now:T});
 assert.equal(limited.status,429);assert.equal(limited.code,"cda.rate_limited");
 const unspent=await call(rateID,"admit",{proof:limitedProof,operation:{kind:"head"},grantID:"rate-3",now:T+60});
 assert.equal(unspent.kind,"admitted");
 await call(rateID,"head",{grantID:"rate-3",now:T+60});

 // Concurrent exact-slot attempts serialize: one commit, one stale predecessor.
 const raceID="race-circle";
 const raceFormation=await seed(raceID,{...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576});
 const raceOne=await admit(raceFormation,memberA,{kind:"append",messageID:messageID(T,41),atHead:"0",payload:bytesToB64(Uint8Array.from([4]))},T,"race-one");
 const raceTwo=await admit(raceFormation,memberB,{kind:"append",messageID:messageID(T,42),atHead:"0",payload:bytesToB64(Uint8Array.from([5]))},T,"race-two");
 const raceResults=await Promise.all([
  call(raceID,"append",{grantID:"race-one",now:T}),
  call(raceID,"append",{grantID:"race-two",now:T})
 ]);
 assert.equal(raceResults.filter(x=>x.status===201).length,1);
 assert.equal(raceResults.filter(x=>x.status===409&&x.code==="cda.head_changed").length,1);
 const raceState=await call(raceID,"inspect",{now:T});
 assert.equal(raceState.meta.head_sequence,"1");assert.equal(raceState.meta.retained_message_count,1);

 // Full-width decimal sequences remain exact above JavaScript's safe integer.
 const highID="wide-sequence-circle";
 const highFormation=await seed(highID,{...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576});
 const wideHead="9007199254740993";
 await call(highID,"set-high-head",{head:wideHead,now:T});
 const wideMessage=messageID(T,43);
 await admit(highFormation,memberA,{kind:"append",messageID:wideMessage,atHead:wideHead,payload:bytesToB64(Uint8Array.from([6]))},T,"wide-append");
 const wideResult=await call(highID,"append",{grantID:"wide-append",now:T});
 assert.equal(wideResult.status,201);assert.equal(wideResult.sequence,"9007199254740994");
 const widePage=await admit(highFormation,memberA,{kind:"fetch",after:wideHead,limit:"100"},T,"wide-fetch");
 const wideFetched=await call(highID,"fetch",{grantID:"wide-fetch",now:T});
 assert.equal(wideFetched.status,200);assert.equal(wideFetched.messages[0].sequence,"9007199254740994");

 // A decimal width transition must join the two indexed seeks in exact
 // numeric order. A retained suffix can begin beyond a purged prefix.
 const widthID="decimal-width",dfw=await seed(widthID,{...small,maxRetainedMessages:10,maxRetainedPayloadBytes:65536});
 assert.equal((await call(widthID,"set-high-head",{head:"8"})).kind,"high-head-set");
 for(let i=9;i<=11;i++){
  const op={kind:"append",messageID:messageID(T,100+i),atHead:String(i-1),payload:bytesToB64(Uint8Array.from([i]))};
  assert.equal((await admit(dfw,memberA,op,T,"width-"+i)).result.kind,"admitted");
  assert.equal((await call(widthID,"append",{grantID:"width-"+i,now:T})).sequence,String(i));
 }
 assert.equal((await admit(dfw,memberB,{kind:"fetch",after:"8"},T,"width-page")).result.kind,"admitted");
 const widthPage=await call(widthID,"fetch",{grantID:"width-page",now:T});
 assert.deepEqual(widthPage.messages.map(m=>m.sequence),["9","10","11"]);
 assert.equal(widthPage.nextCursor,"11");assert.equal(widthPage.hasMore,false);
 // A known execution/clock loss revokes the entire in-memory grant lifetime.
 const revokeID="revoked-execution-circle";
 const revokeFormation=await seed(revokeID,{...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576});
 const revokeProof=proof(revokeFormation,memberA,T);
 const revoked=await call(revokeID,"admit",{proof:revokeProof,operation:{kind:"head"},grantID:"revoked-proof",now:T,trustworthy:false});
 assert.equal(revoked.status,503);
 const stillRevoked=await call(revokeID,"admit",{proof:proof(revokeFormation,memberA,T),operation:{kind:"head"},grantID:"after-revocation",now:T});
 assert.equal(stillRevoked.status,503);
 await driver.restart();
 const recovered=await call(revokeID,"admit",{proof:proof(revokeFormation,memberA,T+60),operation:{kind:"head"},grantID:"fresh-execution",now:T+60});
 assert.equal(recovered.kind,"admitted");
 assert.equal((await call(revokeID,"head",{grantID:"fresh-execution",now:T+60})).status,200);

 // Per-Member daily new-append budget is separate from row/byte capacity.
 const dailyID="daily-circle";
 const dailyOffer={...small,maxRetainedMessages:10,maxRetainedPayloadBytes:1048576,newAppendsPerMemberPerDay:1};
 const dailyFormation=await seed(dailyID,dailyOffer);
 const dailyMessage=messageID(T,31);
 await admit(dailyFormation,memberA,{kind:"append",messageID:dailyMessage,atHead:"0",payload:bytesToB64(Uint8Array.from([1]))},T,"daily-first");
 assert.equal((await call(dailyID,"append",{grantID:"daily-first",now:T})).status,201);
 const dailyNext=messageID(T+1,32);
 await admit(dailyFormation,memberA,{kind:"append",messageID:dailyNext,atHead:"1",payload:bytesToB64(Uint8Array.from([2]))},T+1,"daily-second");
 const dailyDenied=await call(dailyID,"append",{grantID:"daily-second",now:T+1});
 assert.equal(dailyDenied.status,429);assert.equal(dailyDenied.code,"cda.rate_limited");
 assert.equal(dailyDenied.retryAfter,86400-(T+1)%86400);

 // Proof time is persisted even without executing the operation.
 const watermarkID="proof-watermark", wf=await seed(watermarkID);
 const unused=await admit(wf,memberA,{kind:"head"},T+100,"unused");assert.equal(unused.result.kind,"admitted");
 assert.equal((await call(watermarkID,"inspect")).meta.last_retention_second,T+100);
 await driver.restart();
 assert.equal((await admit(wf,memberB,{kind:"head"},T+99,"regressed")).result.status,503);
 // Inclusive nonce expiry: at expiry the row stays, after expiry it is pruned.
 const nonceID="nonce-inclusive", nf=await seed(nonceID);
 const oldNonce=await admit(nf,memberA,{kind:"head"},T,"old-nonce");assert.equal(oldNonce.result.kind,"admitted");
 const expiry=oldNonce.proof.expiresAt;
 const expiredOp=await call(nonceID,"head",{grantID:"old-nonce",now:expiry});assert.equal(expiredOp.code,"cda.signature_expired");
 assert.equal((await admit(nf,memberB,{kind:"head"},expiry,"inclusive")).result.kind,"admitted");
 assert((await call(nonceID,"inspect")).nonces.some(n=>n.nonce===oldNonce.proof.nonce));
 assert.equal((await admit(nf,memberB,{kind:"head"},expiry+1,"after-inclusive")).result.kind,"admitted");
 assert(!(await call(nonceID,"inspect")).nonces.some(n=>n.nonce===oldNonce.proof.nonce));
 // Stable persisted offer must match an independent runtime pin on reopen.
 const pinID="offer-mismatch",pf=await seed(pinID);
 await driver.restart();
 const mismatch=await call(pinID,"admit",{scope:{circleID:pinID,offer:{...small,retentionSeconds:small.retentionSeconds+1}},proof:proof(pf,memberA,T),operation:{kind:"head"},grantID:"mismatch"});
 assert.equal(mismatch.status,503);
 await driver.restart();
 assert.equal((await admit(pf,memberA,{kind:"head"},T,"correct-pin")).result.kind,"admitted");
 // Restart reconciliation and physical expiry are bounded. No partial read
 // is exposed while either backlog remains. 257 rows => three 128-row cuts.
 const batchID="bounded-expiry",bf=await seed(batchID,{...small,maxRetainedMessages:300,maxRetainedPayloadBytes:65536,dataRequestsPerMemberPerMinute:100});
 assert.equal((await call(batchID,"seed-many",{memberID:memberA.memberID,count:257,storedAt:T})).kind,"seeded-many");
 await driver.restart();
 for(let i=0;i<2;i++)assert.equal((await admit(bf,memberA,{kind:"head"},T,"audit-"+i)).result.status,503);
 assert.equal((await admit(bf,memberA,{kind:"head"},T,"audit-done")).result.kind,"admitted");
 assert.equal((await call(batchID,"head",{grantID:"audit-done",now:T})).head,"257");
 for(const [i,n] of [129,1,0].entries()){
  const time=T+small.retentionSeconds;
  assert.equal((await admit(bf,memberA,{kind:"head"},time,"purge-"+i)).result.kind,"admitted");
  const result=await call(batchID,"head",{grantID:"purge-"+i,now:time});
  assert.equal(result.status,n?503:200);
  assert.equal((await call(batchID,"inspect")).meta.retained_message_count,n);
  if(!n)assert.equal(result.retentionFloor,"258");
 }
 // Full UInt64 cursor and terminal sequence: exact retry still works.
 const maxID="max-sequence",mf=await seed(maxID);
 assert.equal((await call(maxID,"set-high-head",{head:"18446744073709551613"})).kind,"high-head-set");
 const maxOp={kind:"append",messageID:messageID(T,81),atHead:"18446744073709551613",payload:bytesToB64(Uint8Array.from([7]))};
 assert.equal((await admit(mf,memberA,maxOp,T,"last-seq")).result.kind,"admitted");
 assert.equal((await call(maxID,"append",{grantID:"last-seq",now:T})).sequence,"18446744073709551614");
 assert.equal((await admit(mf,memberA,maxOp,T,"last-retry")).result.kind,"admitted");
 assert.equal((await call(maxID,"append",{grantID:"last-retry",now:T})).status,200);
 await admit(mf,memberA,{...maxOp,messageID:messageID(T,82),atHead:"18446744073709551614"},T,"overflow");
 assert.equal((await call(maxID,"append",{grantID:"overflow",now:T})).status,503);
 assert.equal((await admit(mf,memberA,{kind:"fetch",after:"18446744073709551615"},T,"ahead")).result.kind,"admitted");
 assert.equal((await call(maxID,"fetch",{grantID:"ahead",now:T})).code,"cda.cursor_ahead");
 // A >128-row capacity prefix still returns the exact normal quota delay.
 const capID="capacity-prefix",cf=await seed(capID,{...small,maxRetainedMessages:300,maxRetainedPayloadBytes:65536,dataRequestsPerMemberPerMinute:100});
 assert.equal((await call(capID,"seed-many",{memberID:memberA.memberID,count:257,storedAt:T,staggered:true})).kind,"seeded-many");
 const capTime=T+256;
 for(let i=0;i<2;i++)assert.equal((await admit(cf,memberA,{kind:"head"},capTime,"cap-audit-"+i)).result.status,503);
 const capOp={kind:"append",messageID:messageID(capTime,90),atHead:"257",payload:bytesToB64(new Uint8Array(65536))};
 assert.equal((await admit(cf,memberA,capOp,capTime,"cap-prefix")).result.kind,"admitted");
 const exactCapacity=await call(capID,"append",{grantID:"cap-prefix",now:capTime});
 assert.equal(exactCapacity.status,429);assert.equal(exactCapacity.code,"cda.circle_capacity");assert.equal(exactCapacity.retryAfter,small.retentionSeconds);
 assert.equal((await call(capID,"inspect")).meta.retained_message_count,257);

 // Fetch returns the longest prefix under both limits, without reading the
 // ninth 64 KiB BLOB into the returned page; no missing or silently skipped row.
 const pageID="byte-page",pg=await seed(pageID,{...small,maxRetainedMessages:110,maxRetainedPayloadBytes:1048576});
 assert.equal((await call(pageID,"seed-many",{memberID:memberA.memberID,count:9,storedAt:T,size:65536})).kind,"seeded-many");
 assert.equal((await admit(pg,memberA,{kind:"fetch",after:"0",limit:"999999999999999999999"},T,"byte-page")).result.kind,"admitted");
 const firstPage=await call(pageID,"fetch",{grantID:"byte-page",now:T});
 assert.equal(firstPage.status,200);assert.equal(firstPage.messages.length,8);assert.equal(firstPage.nextCursor,"8");
 assert.equal(firstPage.hasMore,true);assert.equal(firstPage.retentionFloorAtRead,"1");
 assert.equal(firstPage.messages.reduce((n,x)=>n+Buffer.from(x.payload,"base64url").length,0),524288);
 assert.equal((await admit(pg,memberA,{kind:"fetch",after:"8"},T,"byte-last")).result.kind,"admitted");
 const lastPage=await call(pageID,"fetch",{grantID:"byte-last",now:T});
 assert.equal(lastPage.messages.length,1);assert.equal(lastPage.nextCursor,"9");assert.equal(lastPage.hasMore,false);
 const rowID="row-page",rowf=await seed(rowID,{...small,maxRetainedMessages:110,maxRetainedPayloadBytes:65536});
 assert.equal((await call(rowID,"seed-many",{memberID:memberA.memberID,count:101,storedAt:T})).kind,"seeded-many");
 assert.equal((await admit(rowf,memberA,{kind:"fetch",after:"0",limit:"999999999999999999999"},T,"row-page")).result.kind,"admitted");
 const rowsPage=await call(rowID,"fetch",{grantID:"row-page",now:T});
 assert.equal(rowsPage.messages.length,100);assert.equal(rowsPage.nextCursor,"100");assert.equal(rowsPage.hasMore,true);

 // Horizon: an already retained exact retry remains admissible even when a
 // new retention deadline would exceed year 9999.
 const horizonID="time-horizon",hf=await seed(horizonID,{...small,retentionSeconds:86461});
 const maxTime=253402300799, lastNew=maxTime-86461;
 const horizonOp={kind:"append",messageID:messageID(lastNew,91),atHead:"0",payload:bytesToB64(Uint8Array.from([9]))};
 assert.equal((await admit(hf,memberA,horizonOp,lastNew,"horizon-first")).result.kind,"admitted");
 const horizonFirst=await call(horizonID,"append",{grantID:"horizon-first",now:lastNew});assert.equal(horizonFirst.status,201);
 assert.equal((await admit(hf,memberA,horizonOp,lastNew+1,"horizon-retry")).result.kind,"admitted");
 const horizonRetry=await call(horizonID,"append",{grantID:"horizon-retry",now:lastNew+1});assert.equal(horizonRetry.status,200);
 assert.equal(horizonRetry.storedAt,horizonFirst.storedAt);
 assert.equal((await admit(hf,memberA,{...horizonOp,messageID:messageID(lastNew,92),atHead:"1"},lastNew+1,"horizon-new")).result.kind,"admitted");
 assert.equal((await call(horizonID,"append",{grantID:"horizon-new",now:lastNew+1})).status,503);
 // Closure precedence and immutable closed head at the operation cut.
 const closeID="closed-cut",cl=await seed(closeID);
 const closingOp={kind:"append",messageID:messageID(T,93),atHead:"0",payload:bytesToB64(Uint8Array.from([1]))};
 assert.equal((await admit(cl,memberA,closingOp,T,"before-close")).result.kind,"admitted");
 assert.equal((await call(closeID,"close-fixture",{now:T+1})).kind,"closed-fixture");
 assert.equal((await call(closeID,"append",{grantID:"before-close",now:T+1})).code,"cda.circle_closed");
 assert.equal((await admit(cl,memberB,{kind:"head"},T+1,"closed-head")).result.kind,"admitted");
 const closedHead=await call(closeID,"head",{grantID:"closed-head",now:T+1});
 assert.equal(closedHead.state,"closed");assert.equal(closedHead.head,"0");assert.equal(closedHead.closedAt,T+1);
 assert.equal((await admit(cl,memberB,{kind:"head"},T+1+small.retentionSeconds,"closed-cutoff")).result.code,"cda.resource_not_found");
 // Restart refuses catalog drift, not just missing version rows.
 const driftID="schema-drift",sf=await seed(driftID);
 assert.equal((await call(driftID,"damage-catalog")).kind,"damaged");
 await driver.restart();
 const drift=await call(driftID,"admit",{proof:proof(sf,memberA,T),operation:{kind:"head"},grantID:"drift",expectCatalogFailure:true});
 assert.equal(drift.status,500);assert.match(drift.error,/schema version or catalog drift/);
 // C03.2 additional real signed-request and native admission/output witnesses.
 const secureID="authenticated-store",af=await seed(secureID,{...small,maxRetainedMessages:10,maxRetainedPayloadBytes:65536});
 const authState=()=>call(secureID,"inspect",{now:T});
 const pristine=await authState();
 const req={kind:"append",messageID:messageID(T,117),atHead:"0",payload:bytesToB64(Uint8Array.from([1]))};
 assert.equal((await call(secureID,"admit-forged",{grantID:"fake"})).code,"cda.authentication_failed");
 assert.equal((await call(secureID,"foreign-token",{proof:proof(af,memberA,T),operation:req,grantID:"foreign"})).code,"cda.authentication_failed");
 for(const [tamper,status,code] of [["target",401,"cda.authentication_failed"],["body",401,"cda.authentication_failed"],["duplicate",401,"cda.authentication_failed"],["origin",503,"cda.provider_unavailable"]]){
  const rejected=await call(secureID,"handle",{proof:proof(af,memberA,T),operation:req,tamper});
  assert.equal(rejected.status,status);assert.equal(rejected.code,code);
  assert.equal(rejected.wireHeaders["cache-control"],"no-store");
  assert.equal(rejected.wireHeaders["www-authenticate"],status===401?'CDA-Signature realm="cda-v1"':undefined);
 }
 assert.deepEqual(await authState(),pristine,"unverified/foreign/forged requests must not touch storage");
 // A cryptographic token expires before admission without a nonce charge.
 const expired=proof(af,memberA,T);
 assert.equal((await call(secureID,"verify-only",{proof:expired,operation:req,grantID:"expired-token"})).kind,"verified-request");
 const expiredAdmission=await call(secureID,"admit-token",{grantID:"expired-token",now:expired.expiresAt});
 assert.equal(expiredAdmission.code,"cda.signature_expired");
 assert.equal((await call(secureID,"admit-token",{grantID:"expired-token",now:expired.expiresAt})).code,"cda.authentication_failed");
 assert.equal((await authState()).nonces.length,0);
 // A real verification token does not survive replacement execution.
 const tokenTime=expired.expiresAt+1;
 assert.equal((await call(secureID,"verify-only",{proof:proof(af,memberA,tokenTime),operation:{kind:"head"},grantID:"restart-token",now:tokenTime})).kind,"verified-request");
 await driver.restart();
 assert.equal((await call(secureID,"admit-token",{grantID:"restart-token",now:tokenTime})).code,"cda.authentication_failed");
 // One-step authenticated dispatch produces exact wire receipt, no internal
 // fields or raw bytes, and replay uses the same durable nonce state.
 const dispatchProof=proof(af,memberA,tokenTime);
 const dispatchOp={...req,messageID:messageID(tokenTime,118)};
 const dispatched=await call(secureID,"handle",{proof:dispatchProof,operation:dispatchOp,now:tokenTime});
 assert.equal(dispatched.status,201);assert.equal(dispatched.sequence,"1");
 assert.equal(dispatched.wireHeaders["content-type"],"application/json");
 assert.equal(dispatched.wireHeaders["cache-control"],"no-store");
 assert.deepEqual(Object.keys(dispatched).sort(),["messageID","payloadDigest","sequence","status","storedAt","wireHeaders"].sort());
 const dup=await call(secureID,"handle",{proof:dispatchProof,operation:dispatchOp,now:tokenTime});
 assert.equal(dup.code,"cda.nonce_replayed");assert.equal(dup.wireHeaders["www-authenticate"],'CDA-Signature realm="cda-v1"');
 // Retire a key after verification and before admission; no proof charge.
 const beforeKeyID="key-before-admission",ka=await seed(beforeKeyID);
 const kProof=proof(ka,memberA,T);
 assert.equal((await call(beforeKeyID,"verify-only",{proof:kProof,operation:{kind:"head"},grantID:"before-key"})).kind,"verified-request");
 assert.equal((await call(beforeKeyID,"retire-key",{memberID:memberA.memberID,keyID:memberA.authorizationKey.keyID})).kind,"retired-key-fixture");
 assert.equal((await call(beforeKeyID,"admit-token",{grantID:"before-key"})).code,"cda.authorization_key_inactive");
 assert.equal((await call(beforeKeyID,"inspect")).nonces.length,0);
 // Retire key after admission; operation denied but proof remains spent.
 const afterKeyID="key-after-admission",kb=await seed(afterKeyID);
 assert.equal((await admit(kb,memberA,{kind:"head"},T,"after-key")).result.kind,"admitted");
 assert.equal((await call(afterKeyID,"retire-key",{memberID:memberA.memberID,keyID:memberA.authorizationKey.keyID})).kind,"retired-key-fixture");
 assert.equal((await call(afterKeyID,"head",{grantID:"after-key"})).code,"cda.authorization_key_inactive");
 assert.equal((await call(afterKeyID,"inspect")).nonces.length,1);
 // Exact key material must be re-read, not just key ID/state. Deliberate
 // isolated corrupt-row fixture; no supported update path.
 for(const stage of ["before","after"]){
  const id="material-"+stage,kf=await seed(id);
  const phase=stage==="before"?"verify-only":"admit";
  const first=await call(id,phase,{proof:proof(kf,memberA,T),operation:{kind:"head"},grantID:"material"});
  assert.equal(first.kind,stage==="before"?"verified-request":"admitted");
  const replacement=bytesToB64(new Uint8Array(32).fill(17));
  assert.equal((await call(id,"damage-key-material",{memberID:memberA.memberID,keyID:memberA.authorizationKey.keyID,publicKey:replacement})).kind,"damaged-key-fixture");
  const denied=await call(id,stage==="before"?"admit-token":"head",{grantID:"material"});
  assert.equal(denied.code,"cda.provider_unavailable");assert.equal(denied.status,503);
  assert.equal((await call(id,"inspect")).nonces.length,stage==="before"?0:1);
  assert.equal((await call(id,"handle",{proof:proof(kf,memberB,T),operation:{kind:"head"}})).status,503);
 }
 // Active read cannot silently switch to closed reader authorization class.
 const classID="class-change",cc=await seed(classID);
 assert.equal((await admit(cc,memberB,{kind:"head"},T,"active-class")).result.kind,"admitted");
 assert.equal((await call(classID,"close-fixture",{now:T+1})).kind,"closed-fixture");
 assert.equal((await call(classID,"head",{grantID:"active-class",now:T+1})).code,"cda.member_not_authorized");
 assert.equal((await admit(cc,memberB,{kind:"head"},T+1,"closed-class")).result.kind,"admitted");
 assert.equal((await call(classID,"head",{grantID:"closed-class",now:T+1})).state,"closed");
 // Observed loss before operation: no new message; after commit but before
 // response authorization: generic 503, committed exact retry recoverable.
 for(const lossOnSample of [1,2]){
  const id="loss-cut-"+lossOnSample,lf=await seed(id);
  const op={kind:"append",messageID:messageID(T,120+lossOnSample),atHead:"0",payload:bytesToB64(Uint8Array.from([7,8]))};
  assert.equal((await admit(lf,memberA,op,T,"loss")).result.kind,"admitted");
  const lost=await call(id,"append",{grantID:"loss",lossOnSample});
  assert.equal(lost.status,503);assert.equal(lost.code,"cda.provider_unavailable");assert.equal(lost.sequence,undefined);
  assert.equal((await call(id,"inspect")).meta.head_sequence,lossOnSample===1?"0":"1");
  assert.equal((await call(id,"inspect")).nonces.length,1);
  assert.equal((await admit(lf,memberA,op,T,"same-execution")).result.status,503);
  await driver.restart();
  assert.equal((await admit(lf,memberA,op,T+1,"fresh-loss-retry")).result.kind,"admitted");
  const recovered=await call(id,"append",{grantID:"fresh-loss-retry",now:T+1});
  assert.equal(recovered.status,lossOnSample===1?201:200);assert.equal(recovered.sequence,"1");
 }
 // C03.3A: actual signed Leave, Control Lane and earned historical receipts.
 const leaveOp={kind:"leave"};
 const memberC=formation.roster[2];
 const invoke=(f,member,operation,now,extra={})=>call(f.circleID,"handle",{proof:proof(f,member,now),operation,now,...extra});
 const lifecycle=f=>call(f.circleID,"inspect-lifecycle");
 const omitAccounting=s=>{const {nonces,windows,...facts}=s;return facts;};
 const lid="actual-leave",lf=await seed(lid,{...small,maxRetainedMessages:10,dataRequestsPerMemberPerMinute:1,controlRequestsPerMemberPerMinute:2});
 const historicalID=nonce(193),pendingA=nonce(194),pendingB=nonce(195),expiredA=nonce(196);
 const extraKeys=[
  {memberID:memberA.memberID,oldKeyID:memberA.authorizationKey.keyID,keyID:historicalID,state:"retired"},
  {memberID:memberA.memberID,oldKeyID:memberA.authorizationKey.keyID,keyID:pendingA,state:"pending"},
  {memberID:memberB.memberID,oldKeyID:memberB.authorizationKey.keyID,keyID:pendingB,state:"pending"},
  {memberID:memberA.memberID,oldKeyID:memberA.authorizationKey.keyID,keyID:expiredA,state:"expired"}
 ];
 assert.equal((await call(lid,"seed-lifecycle",{extraKeys,pushMember:memberB.memberID})).kind,"seeded-lifecycle");
 const beforeLeave=await lifecycle(lf);
 assert.equal((await invoke(lf,memberA,{kind:"append",messageID:messageID(T,201),atHead:"0",payload:bytesToB64(Uint8Array.from([1,2]))},T)).status,201);
 const deniedData=await invoke(lf,memberA,{kind:"head"},T);
 assert.equal(deniedData.code,"cda.rate_limited");
 const wrongPending={...memberA,authorizationKey:{...memberA.authorizationKey,keyID:pendingA}};
 assert.equal((await invoke(lf,wrongPending,leaveOp,T)).code,"cda.authorization_key_inactive");
 // Exhausted data lane cannot block independently earned control budget.
 const leaveProof=proof(lf,memberA,T);
 const firstLeave=await call(lid,"handle",{proof:leaveProof,operation:leaveOp,now:T});
 assert.equal(firstLeave.status,200);assert.equal(firstLeave.state,"closed");assert.equal(firstLeave.finalHead,"1");
 assert.equal(firstLeave.closedAt,T);assert.equal(firstLeave.departedAt,T);assert.equal(firstLeave.receiptExpiresAt,T+DAY);
 assert.equal(firstLeave.memberID,memberA.memberID);
 assert.deepEqual(Object.keys(firstLeave).sort(),["circleID","memberID","state","closedAt","finalHead","departedAt","receiptExpiresAt","status","wireHeaders"].sort());
 const closed=await lifecycle(lf);
 assert.equal(closed.circle.formation_outcome,"activated");assert.equal(closed.circle.head_sequence,"1");
 assert.equal(closed.circle.retained_message_count,1);assert.equal(closed.receipts.length,1);assert.equal(closed.push.length,0);
 assert.equal(closed.members.find(x=>x.member_id===memberA.memberID).member_state,"departed");
 assert(closed.keys.filter(x=>x.member_id===memberA.memberID).every(x=>x.key_state==="revoked"));
 assert.equal(closed.keys.find(x=>x.key_id===pendingB).key_state,"revoked");
 assert.equal(closed.keys.find(x=>x.key_id===memberB.authorizationKey.keyID).key_state,"active");
 assert.equal(closed.rotations.find(x=>x.new_key_id===pendingA).rotation_state,"cancelled");
 assert.equal(closed.rotations.find(x=>x.new_key_id===pendingB).rotation_state,"cancelled");
 assert.equal(closed.rotations.find(x=>x.new_key_id===expiredA).rotation_state,"expired");
 assert.deepEqual(closed.confirmations,beforeLeave.confirmations);assert.deepEqual(closed.identity,beforeLeave.identity);
 const ownWindow=closed.windows.find(x=>x.member_id===memberA.memberID);
 assert.equal(ownWindow.data_count,1);assert.equal(ownWindow.control_count,1);
 assert.equal((await call(lid,"handle",{proof:leaveProof,operation:leaveOp,now:T})).code,"cda.nonce_replayed");
 const wrongHistorical={...memberA,authorizationKey:{...memberA.authorizationKey,keyID:historicalID}};
 const historicalDenied=await invoke(lf,wrongHistorical,leaveOp,T);
 assert.equal(historicalDenied.code,"cda.resource_not_found");assert.equal(historicalDenied.closedAt,undefined);
 assert.equal((await invoke(lf,memberA,{kind:"head"},T)).code,"cda.resource_not_found");
 const sameReceipt=await invoke(lf,memberA,leaveOp,T);
 assert.deepEqual(sameReceipt,firstLeave);
 const controlFull=await invoke(lf,memberA,leaveOp,T);
 assert.equal(controlFull.status,429);assert.equal(controlFull.code,"cda.rate_limited");
 assert.equal(controlFull.retryAfter,60-T%60);
 assert.deepEqual(omitAccounting(await lifecycle(lf)),omitAccounting(closed),"receipt retries and denials do not mutate departure facts");
 // Reader survives closure, but no Append retry or new append may succeed.
 const read=await invoke(lf,memberB,{kind:"fetch",after:"0"},T);
 assert.equal(read.status,200);assert.equal(read.stateAtRead,"closed");assert.equal(read.headAtRead,"1");assert.equal(read.messages.length,1);
 assert.equal(read.messages[0].payload,bytesToB64(Uint8Array.from([1,2])));
 const noAppend=await invoke(lf,memberB,{kind:"append",messageID:messageID(T,202),atHead:"1",payload:bytesToB64(Uint8Array.from([2]))},T);
 assert.equal(noAppend.code,"cda.circle_closed");
 await driver.restart();
 assert.deepEqual(await invoke(lf,memberA,leaveOp,T+60),firstLeave);
 // Second departure just before ordinary closed cutoff earns independent
 // receipt lifetime. It is still recoverable AFTER that cutoff.
 const C=T+small.retentionSeconds,late=C-1;
 const secondLeave=await invoke(lf,memberB,leaveOp,late);
 assert.equal(secondLeave.status,200);assert.equal(secondLeave.closedAt,T);assert.equal(secondLeave.finalHead,"1");
 assert.equal(secondLeave.departedAt,late);assert.equal(secondLeave.receiptExpiresAt,late+DAY);
 assert.equal((await invoke(lf,memberC,leaveOp,C)).code,"cda.resource_not_found");
 assert.deepEqual(await invoke(lf,memberB,leaveOp,C),secondLeave);
 assert.equal((await invoke(lf,memberA,leaveOp,C)).code,"cda.resource_not_found");
 assert.deepEqual(await invoke(lf,memberB,leaveOp,late+DAY-1),secondLeave);
 assert.equal((await invoke(lf,memberB,leaveOp,late+DAY)).code,"cda.resource_not_found");
 assert.equal((await lifecycle(lf)).receipts.length,2);
 // Active->closed and operational->receipt class races need fresh admission.
 const classLeaveID="leave-class-race",clf=await seed(classLeaveID);
 assert.equal((await admit(clf,memberA,leaveOp,T,"leave-a")).result.kind,"admitted");
 assert.equal((await admit(clf,memberA,leaveOp,T,"leave-a-duplicate")).result.kind,"admitted");
 assert.equal((await admit(clf,memberB,leaveOp,T,"leave-b")).result.kind,"admitted");
 const aLeave=await call(classLeaveID,"leave",{grantID:"leave-a"});
 assert.equal(aLeave.status,200);
 assert.equal((await call(classLeaveID,"leave",{grantID:"leave-a-duplicate"})).code,"cda.member_not_authorized");
 assert.equal((await call(classLeaveID,"leave",{grantID:"leave-b"})).code,"cda.member_not_authorized");
 assert.equal((await lifecycle(clf)).nonces.length,3);
 assert.deepEqual(await invoke(clf,memberA,leaveOp,T),aLeave);
 assert.equal((await invoke(clf,memberB,leaveOp,T)).status,200);
 assert.equal((await invoke(clf,memberC,leaveOp,T)).status,200);
 assert((await lifecycle(clf)).keys.every(k=>k.key_state==="revoked"));
 // Both serialization orders: an earlier Append belongs to immutable final
 // head; an Append after terminal close cannot create another row.
 for(const appendFirst of [true,false]){
  const id="append-leave-order-"+appendFirst,rf=await seed(id);
  const aop={kind:"append",messageID:messageID(T,appendFirst?203:204),atHead:"0",payload:bytesToB64(Uint8Array.from([9]))};
  assert.equal((await admit(rf,memberA,aop,T,"append-race")).result.kind,"admitted");
  assert.equal((await admit(rf,memberB,leaveOp,T,"leave-race")).result.kind,"admitted");
  const order=appendFirst?["append","leave"]:["leave","append"];
  const outcomes={};
  for(const kind of order)outcomes[kind]=await call(id,kind,{grantID:kind+"-race"});
  assert.equal(outcomes.append.status,appendFirst?201:410);
  assert.equal(outcomes.leave.status,200);assert.equal(outcomes.leave.finalHead,appendFirst?"1":"0");
  assert.equal((await lifecycle(rf)).circle.retained_message_count,appendFirst?1:0);
 }
 // Inject failure late in the Leave mutation: all closure/departure/key
 // effects roll back, proof and lane remain spent. New qualified execution
 // may retry with a fresh signature.
 const rollbackLeaveID="leave-rollback",rlf=await seed(rollbackLeaveID);
 assert.equal((await call(rollbackLeaveID,"seed-lifecycle",{extraKeys,pushMember:memberB.memberID})).kind,"seeded-lifecycle");
 const beforeRollback=await lifecycle(rlf);
 const failedLeave=await admit(rlf,memberA,leaveOp,T,"abort-leave");
 assert.equal(failedLeave.result.kind,"admitted");
 assert.equal((await call(rollbackLeaveID,"inject-leave-abort")).kind,"trigger-installed");
 assert.equal((await call(rollbackLeaveID,"leave",{grantID:"abort-leave"})).status,503);
 assert.deepEqual(omitAccounting(await lifecycle(rlf)),omitAccounting(beforeRollback));
 assert.equal((await lifecycle(rlf)).nonces.length,1);
 assert.equal((await lifecycle(rlf)).windows.find(x=>x.member_id===memberA.memberID).control_count,1);
 await call(rollbackLeaveID,"remove-leave-abort");await driver.restart();
 assert.equal((await call(rollbackLeaveID,"handle",{proof:failedLeave.proof,operation:leaveOp})).code,"cda.nonce_replayed");
 assert.equal((await invoke(rlf,memberA,leaveOp,T)).status,200);
 // Post-commit output denial still leaves the exact immutable receipt.
 const lostLeaveID="leave-output-loss",lof=await seed(lostLeaveID);
 assert.equal((await admit(lof,memberA,leaveOp,T,"loss-leave")).result.kind,"admitted");
 const lostLeave=await call(lostLeaveID,"leave",{grantID:"loss-leave",lossOnSample:2});
 assert.equal(lostLeave.status,503);assert.equal(lostLeave.closedAt,undefined);
 assert.equal((await lifecycle(lof)).circle.circle_state,"closed");assert.equal((await lifecycle(lof)).receipts.length,1);
 await driver.restart();
 const recoveredLeave=await invoke(lof,memberA,leaveOp,T+1);
 assert.equal(recoveredLeave.status,200);assert.equal(recoveredLeave.departedAt,T);
 // First Leave cannot promise an unrepresentable closed retention horizon.
 const lhID="leave-horizon",lhf=await seed(lhID,{...small,retentionSeconds:86461});
 const horizon=253402300799-86461;
 assert.equal((await invoke(lhf,memberA,leaveOp,horizon+1)).status,503);
 assert.equal((await lifecycle(lhf)).circle.circle_state,"active");
 assert.equal((await lifecycle(lhf)).receipts.length,0);
 console.log(JSON.stringify({kind:"C03_3A_LEAVE_CONTROL_COMPLETE",witnessAreas:["control-lane-independent-of-data","terminal-closure-and-frozen-head","all-departing-keys-and-pending-rotations","push-subscription-removal-fixture","earned-receipt-exact-key-and-replay","receipt-and-ordinary-cutoff-independence","authorization-class-races","append-leave-both-orders","atomic-late-rollback","lost-output-exact-receipt","unrepresentable-horizon"],actualConformance:"NOT_RUN",actualFormation:"NOT_RUN",nativePushDispatch:"NOT_RUN",trustedIngress:"SYNTHETIC",clock:"SYNTHETIC"}));
 const rotate=(newKeyID,extra={})=>({kind:"rotation-register",newKeyID,...extra});
 const confirm=newKeyID=>({kind:"rotation-confirm",newKeyID});
 const asKey=(member,keyID)=>({...member,authorizationKey:{...member.authorizationKey,keyID}});
 const rotFacts=s=>({members:s.members,keys:s.keys,rotations:s.rotations,receipts:s.receipts,push:s.push,circle:s.circle,confirmations:s.confirmations,identity:s.identity});
 { // C03.3B: actual two-phase key rotation and owner-ratified W04 ordering.
 const fixture=fixtures.rotationW04;
 assert.equal(fixture.revision,"CR-W04-R1");
 const w04Cases=new Map(fixture.cases.map(x=>[x.id,x]));
 const seenW04=new Set();
 const expectW04=(id,result)=>{
  const expected=w04Cases.get(id);assert(expected,id);
  assert.equal(result.status,expected.status,id);
  if(expected.code!==undefined)assert.equal(result.code,expected.code,id);
  seenW04.add(id);return result;
 };
 const canonicalDate=n=>new Date(n*1000).toISOString().replace(".000Z","Z");
 const invalidPoint=bytesToB64(Uint8Array.from([1,...Array(31).fill(0)])); // Ed25519 identity
 const rid="key-rotation",rft=await seed(rid,{...small,dataRequestsPerMemberPerMinute:100,controlRequestsPerMemberPerMinute:20});
 const rk=nonce(210),rk2=nonce(211),replacement=asKey(memberA,rk);
 const beforeRotation=await lifecycle(rft);
 const regProof=proof(rft,memberA,T);
 const reg=await call(rid,"handle",{proof:regProof,operation:rotate(rk)});
 assert.equal(reg.status,201);assert.equal(reg.state,"pending");
 assert.equal(reg.memberID,memberA.memberID);assert.equal(reg.oldKeyID,memberA.authorizationKey.keyID);assert.equal(reg.newKeyID,rk);
 assert.equal(reg.createdAt,canonicalDate(T));assert.equal(reg.expiresAt,canonicalDate(T+3600));
 assert.deepEqual(Object.keys(reg).sort(),["memberID","oldKeyID","newKeyID","state","createdAt","expiresAt","status","wireHeaders"].sort());
 assert.equal((await call(rid,"handle",{proof:regProof,operation:rotate(rk)})).code,"cda.nonce_replayed");
 assert.deepEqual(expectW04("valid-exact-pending-retry",await invoke(rft,memberA,rotate(rk),T+1)),{...reg,status:200});
 assert.equal((await invoke(rft,memberA,{kind:"head"},T+1)).status,200);
 assert.equal((await invoke(rft,replacement,{kind:"head"},T+1)).code,"cda.authorization_key_inactive");
 assert.equal((await invoke(rft,memberA,confirm(rk),T+1)).code,"cda.authentication_failed");
 assert.equal((await invoke(rft,memberA,confirm(memberA.authorizationKey.keyID),T+1)).code,"cda.member_not_authorized");
 assert.equal((await invoke(rft,asKey(memberA,rk2),confirm(rk2),T+1)).code,"cda.authentication_failed");
 // Point validation before same-ID, used material, and pending diagnostics.
 assert.equal((await invoke(rft,memberA,rotate(rk,{publicKey:invalidPoint}),T+1)).code,"cda.semantic_error");
 expectW04("invalid-point-reused-id",await invoke(rft,memberA,rotate(memberA.authorizationKey.keyID,{publicKey:invalidPoint}),T+1));
 expectW04("invalid-encoding-reused-id",await invoke(rft,memberA,rotate(memberA.authorizationKey.keyID,{publicKey:"not-a-canonical-key"}),T+1));
 expectW04("invalid-point-pending",await invoke(rft,memberA,rotate(rk2,{publicKey:invalidPoint}),T+1));
 expectW04("valid-reused-material",await invoke(rft,memberA,rotate(rk2,{reuse:{memberID:memberB.memberID,keyID:memberB.authorizationKey.keyID}}),T+1));
 expectW04("valid-other-pending",await invoke(rft,memberA,rotate(rk2),T+1));
 const beforeMalformed=await lifecycle(rft);
 // Signed malformed control JSON: duplicate decoded keys, invalid UTF-8,
 // BOM, non-scalar strings, excess depth/count and noncanonical numeric tokens.
 const malformed=[
  Buffer.from('{"algorithm":"ed25519","publicKey":"x","public\\u004bey":"y"}'),
  Buffer.from([0xc3,0x28]),
  Buffer.concat([Buffer.from([0xef,0xbb,0xbf]),Buffer.from("{}")]),
  Buffer.from('{"algorithm":"ed25519","publicKey":"\\ud800"}'),
  Buffer.from("[".repeat(17)+"0"+"]".repeat(17)),
  Buffer.from("["+Array(129).fill("0").join(",")+"]"),
  Buffer.from('{"x":1e0}'),
  Buffer.from('{"x":-0}'),
  Buffer.from('{"x":9007199254740992}'),
  Buffer.from('{"algorithm":"ed25519","publicKey":"x","extra":0}')
 ];
 // Use distinct qualified minute buckets to avoid masking JSON results with
 // rate limiting. All malformed attempts leave rotation facts unchanged.
 for(const [i,raw] of malformed.entries()){
  const x=await invoke(rft,memberA,rotate(rk,{rawBody:bytesToB64(raw)}),T+60*(i+1));
  assert.equal(x.status,400,JSON.stringify(x));
  assert.equal(x.code,"cda.invalid_request");
 }
 assert.deepEqual(rotFacts(await lifecycle(rft)),rotFacts(beforeMalformed));
 const confirmTime=T+660;
 const oldGrant=await admit(rft,memberA,{kind:"head"},confirmTime,"old-reader");
 const confirmGrant=await admit(rft,replacement,confirm(rk),confirmTime,"confirm-real");
 const duplicateConfirm=await admit(rft,replacement,confirm(rk),confirmTime,"confirm-class-race");
 assert.equal(oldGrant.result.kind,"admitted");assert.equal(confirmGrant.result.kind,"admitted");assert.equal(duplicateConfirm.result.kind,"admitted");
 const confirmed=await call(rid,"rotation-confirm",{grantID:"confirm-real",now:confirmTime});
 assert.equal(confirmed.status,200);assert.equal(confirmed.state,"confirmed");
 assert.equal(confirmed.confirmedAt,canonicalDate(confirmTime));assert.equal(confirmed.expiresAt,reg.expiresAt);
 assert.equal((await call(rid,"rotation-confirm",{grantID:"confirm-class-race",now:confirmTime})).code,"cda.member_not_authorized");
 assert.equal((await call(rid,"head",{grantID:"old-reader",now:confirmTime})).code,"cda.authorization_key_inactive");
 assert.deepEqual(await invoke(rft,replacement,confirm(rk),confirmTime+1),confirmed);
 assert.equal((await invoke(rft,memberA,{kind:"head"},confirmTime+1)).code,"cda.authorization_key_inactive");
 assert.equal((await invoke(rft,replacement,{kind:"head"},confirmTime+1)).status,200);
 assert.equal((await invoke(rft,replacement,rotate(rk,{publicKey:invalidPoint}),confirmTime+1)).code,"cda.semantic_error");
 assert.equal((await invoke(rft,replacement,rotate(memberA.authorizationKey.keyID),confirmTime+1)).code,"cda.authorization_key_rotation_conflict");
 const rotated=await lifecycle(rft);
 assert.equal(rotated.keys.filter(k=>k.member_id===memberA.memberID&&k.key_state==="active").length,1);
 assert.equal(rotated.keys.find(k=>k.key_id===memberA.authorizationKey.keyID).key_state,"retired");
 assert.equal(rotated.keys.length,beforeRotation.keys.length+1);
 assert.deepEqual(rotated.confirmations,beforeRotation.confirmations);assert.deepEqual(rotated.identity,beforeRotation.identity);
 await driver.restart();
 assert.deepEqual(await invoke(rft,replacement,confirm(rk),confirmTime+2),confirmed);
 // Member-scoped control allowance is shared across old and new key IDs.
 const laneID="rotation-control-lane",laneF=await seed(laneID,{...small,controlRequestsPerMemberPerMinute:2,dataRequestsPerMemberPerMinute:1});
 const laneKey=nonce(212),laneNew=asKey(memberA,laneKey);
 assert.equal((await invoke(laneF,memberA,{kind:"head"},T)).status,200);
 assert.equal((await invoke(laneF,memberA,rotate(laneKey),T)).status,201);
 assert.equal((await invoke(laneF,laneNew,confirm(laneKey),T)).status,200);
 const laneDenied=await invoke(laneF,laneNew,leaveOp,T);
 assert.equal(laneDenied.code,"cda.rate_limited");
 assert.equal((await lifecycle(laneF)).windows.find(w=>w.member_id===memberA.memberID).control_count,2);
 assert.equal((await invoke(laneF,laneNew,{kind:"head"},T)).code,"cda.rate_limited");
 assert.equal((await invoke(laneF,laneNew,leaveOp,T+60)).status,200);
 // Inclusive expiry cut and the historical error-only class.
 const expiryID="rotation-expiry",ef=await seed(expiryID);
 const expKey=nonce(213),expNew=asKey(memberA,expKey),nextKey=nonce(214);
 assert.equal((await invoke(ef,memberA,rotate(expKey),T)).status,201);
 assert.equal((await admit(ef,expNew,confirm(expKey),T+3599,"expiry-race")).result.kind,"admitted");
 const expiredDuring=await call(expiryID,"rotation-confirm",{grantID:"expiry-race",now:T+3600});
 assert.equal(expiredDuring.code,"cda.member_not_authorized");
 const expState=await lifecycle(ef);
 assert.equal(expState.rotations.find(r=>r.new_key_id===expKey).rotation_state,"expired");
 assert.equal(expState.keys.find(k=>k.key_id===expKey).key_state,"expired");
 assert.equal(expState.keys.find(k=>k.key_id===memberA.authorizationKey.keyID).key_state,"active");
 const expProof=proof(ef,expNew,T+3600);
 expectW04("exact-expired-confirmation",await call(expiryID,"handle",{proof:expProof,operation:confirm(expKey),now:T+3600}));
 assert.equal((await call(expiryID,"handle",{proof:expProof,operation:confirm(expKey),now:T+3600})).code,"cda.nonce_replayed");
 assert.equal((await invoke(ef,expNew,{kind:"head"},T+3600)).code,"cda.authorization_key_inactive");
 assert.equal((await invoke(ef,memberA,rotate(expKey),T+3600)).code,"cda.authorization_key_rotation_conflict");
 expectW04("fresh-id-expired-material",await invoke(ef,memberA,rotate(nextKey,{reuse:{memberID:memberA.memberID,keyID:expKey}}),T+3600));
 expectW04("fresh-id-fresh-material",await invoke(ef,memberA,rotate(nextKey),T+3600));
 // One Circle-local public point claim wins across competing Members.
 const dupID="rotation-material-race",dupF=await seed(dupID);
 const dupA=nonce(215),dupB=nonce(216);
 assert.equal((await admit(dupF,memberA,rotate(dupA),T,"dupa")).result.kind,"admitted");
 assert.equal((await admit(dupF,memberB,rotate(dupB,{reuse:{memberID:memberA.memberID,keyID:dupA}}),T,"dupb")).result.kind,"admitted");
 const duplicateOutcomes=await Promise.all([call(dupID,"rotation-register",{grantID:"dupa"}),call(dupID,"rotation-register",{grantID:"dupb"})]);
 assert.deepEqual(duplicateOutcomes.map(r=>r.status).sort(),[201,409]);
 assert.equal(duplicateOutcomes.find(r=>r.status===409).code,"cda.authorization_key_rotation_conflict");
 assert.equal((await lifecycle(dupF)).rotations.length,1);
 // Budget overlap: 64 lifetime records, validity precedes conflict which
 // precedes budget. Fixture records remain scoped and immutable.
 const budgetID="rotation-key-budget",bf=await seed(budgetID,{...small,controlRequestsPerMemberPerMinute:20});
 const retiredKeys=Array.from({length:63},(_,i)=>({memberID:memberA.memberID,oldKeyID:memberA.authorizationKey.keyID,keyID:nonce(140+i),state:"retired"}));
 assert.equal((await call(budgetID,"seed-lifecycle",{extraKeys:retiredKeys})).kind,"seeded-lifecycle");
 const budgetFresh=nonce(217),usedID=retiredKeys[0].keyID;
 assert.equal((await invoke(bf,memberA,rotate(usedID,{publicKey:invalidPoint}),T)).code,"cda.semantic_error");
 expectW04("invalid-point-budget",await invoke(bf,memberA,rotate(budgetFresh,{publicKey:invalidPoint}),T));
 assert.equal((await invoke(bf,memberA,rotate(usedID),T)).code,"cda.authorization_key_rotation_conflict");
 expectW04("valid-new-budget-exhausted",await invoke(bf,memberA,rotate(budgetFresh),T));
 assert.equal((await lifecycle(bf)).keys.filter(k=>k.member_id===memberA.memberID).length,64);
 assert.equal((await invoke(bf,memberA,{kind:"head"},T)).status,200);
 // At budget with an existing valid pending rotation, exact retry succeeds
 // without allocation, fresh different rotation returns pending before budget.
 const pendBudgetID="rotation-pending-budget",pbf=await seed(pendBudgetID);
 const finalSlot=nonce(218);
 assert.equal((await call(pendBudgetID,"seed-lifecycle",{extraKeys:retiredKeys.slice(0,62)})).kind,"seeded-lifecycle");
 const lastRegistration=await invoke(pbf,memberA,rotate(finalSlot),T);
 assert.equal(lastRegistration.status,201);
 assert.deepEqual(await invoke(pbf,memberA,rotate(finalSlot),T+1),{...lastRegistration,status:200});
 assert.equal((await invoke(pbf,memberA,rotate(nonce(219)),T+1)).code,"cda.authorization_key_rotation_pending");
 assert.equal((await invoke(pbf,memberA,rotate(finalSlot,{publicKey:invalidPoint}),T+1)).code,"cda.semantic_error");
 // Late native rollback at confirmation: old/new state and rotation record
 // unchanged, proof remains spent; restart and fresh new-key proof succeeds.
 const rollbackRotID="rotation-confirm-rollback",rrf=await seed(rollbackRotID);
 const rrKey=nonce(220),rrNew=asKey(memberA,rrKey);
 assert.equal((await invoke(rrf,memberA,rotate(rrKey),T)).status,201);
 const rrBefore=await lifecycle(rrf);
 const failedRot=await admit(rrf,rrNew,confirm(rrKey),T,"abort-rotation");
 assert.equal(failedRot.result.kind,"admitted");
 assert.equal((await call(rollbackRotID,"inject-rotation-abort")).kind,"trigger-installed");
 assert.equal((await call(rollbackRotID,"rotation-confirm",{grantID:"abort-rotation"})).status,503);
 assert.deepEqual(rotFacts(await lifecycle(rrf)),rotFacts(rrBefore));
 assert.equal((await lifecycle(rrf)).nonces.length,rrBefore.nonces.length+1);
 await call(rollbackRotID,"remove-rotation-abort");await driver.restart();
 assert.equal((await call(rollbackRotID,"handle",{proof:failedRot.proof,operation:confirm(rrKey)})).code,"cda.nonce_replayed");
 assert.equal((await invoke(rrf,rrNew,confirm(rrKey),T+1)).status,200);
 // Closure/confirmation precedence in both serialization orders.
 for(const confirmFirst of [true,false]){
  const id="rotation-leave-race-"+confirmFirst,rf=await seed(id);
  const k=nonce(confirmFirst?221:222),next=asKey(memberA,k);
  assert.equal((await invoke(rf,memberA,rotate(k),T)).status,201);
  assert.equal((await admit(rf,next,confirm(k),T,"confirm-race")).result.kind,"admitted");
  assert.equal((await admit(rf,memberA,leaveOp,T,"leave-race")).result.kind,"admitted");
  if(confirmFirst){
   assert.equal((await call(id,"rotation-confirm",{grantID:"confirm-race"})).status,200);
   assert.equal((await call(id,"leave",{grantID:"leave-race"})).code,"cda.authorization_key_inactive");
   assert.equal((await invoke(rf,next,leaveOp,T)).status,200);
   assert.equal((await lifecycle(rf)).rotations[0].rotation_state,"confirmed");
  }else{
   assert.equal((await call(id,"leave",{grantID:"leave-race"})).status,200);
   assert.equal((await call(id,"rotation-confirm",{grantID:"confirm-race"})).code,"cda.resource_not_found");
   assert.equal((await lifecycle(rf)).rotations[0].rotation_state,"cancelled");
  }
  assert.equal((await invoke(rf,memberB,rotate(nonce(223),{publicKey:invalidPoint}),T)).code,"cda.circle_closed");
  assert((await lifecycle(rf)).keys.filter(k=>k.member_id===memberA.memberID).every(k=>k.key_state==="revoked"));
 }
 // New expiry promise near representable horizon fails without allocation.
 const rotationHorizonID="rotation-horizon",rhf=await seed(rotationHorizonID);
 assert.equal((await invoke(rhf,memberA,rotate(nonce(224)),253402300799-3599)).status,503);
 assert.equal((await lifecycle(rhf)).rotations.length,0);
 assert.deepEqual([...seenW04].sort(),[...w04Cases.keys()].sort());
 console.log(JSON.stringify({kind:"C03_3B_ROTATION_W04_R1_COMPLETE",w04FixtureExecuted:[...seenW04].sort(),witnessAreas:["real-two-phase-registration-confirmation","exact-retries-and-restart","pending-key-isolation","strict-json-and-key-validity-first-owner-ratified-W04","shared-member-control-lane","strict-expiry-and-historical-error-proof","authorization-class-change","cross-member-unique-material-race","64-key-budget-and-overlap-order","late-confirmation-rollback-spent-proof","confirmation-leave-both-orders","unrepresentable-deadline"],normativeW04:"OWNER_RATIFIED_W04_R1",actualFormation:"NOT_RUN",actualConformance:"NOT_RUN",trustedIngress:"SYNTHETIC",clock:"SYNTHETIC"}));
 }
 { // C03.3C.1 existing pending formation; no first-provision authority.
 // Independent Node fixture construction of ASCII JCS descriptor and R.
 // The formation context commitment is deliberately synthetic. This is a
 // test-only already reserved state, NOT local G03 or namespace evidence.
 const canonical=v=>Array.isArray(v)?"["+v.map(canonical).join(",")+"]":v!==null&&typeof v==="object"?"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}":JSON.stringify(v);
 const seedPending=async(label,offer=small,F=T)=>{
  const circleID=canonicalCircle("pending:"+label);
  const D={formationProfile:formation.formationProfile,formationID:canonicalCircle("formation:"+label),
    providerOrigin:formation.providerOrigin,creatorMemberID:formation.creatorMemberID,issuedAt:F,expiresAt:F+DAY,
    roster:[...formation.roster].sort((a,b)=>a.memberID<b.memberID?-1:a.memberID>b.memberID?1:0)};
  const C=formation.formationContextCommitment;
  const R=createHash("sha256").update("CDA/1/roster-commitment\0","ascii").update(canonical({descriptor:D,formationContextCommitment:C}),"utf8").digest("base64url");
  // circleID is the test world's Provider-assigned routing ID, never in D.
  const f={...D,formationContextCommitment:C,rosterCommitment:R,circleID};
  scopes.set(circleID,{circleID,offer});
  const result=await call(circleID,"seed",{formation:f,offer,pending:true,descriptorJCS:bytesToB64(Buffer.from(canonical(D),"utf8")),now:F});
  assert.equal(result.kind,"seeded",JSON.stringify(result));return f;
 };
 const act=(f,extra={})=>({kind:"activate",formationID:f.formationID,rosterCommitment:f.rosterCommitment,...extra});
 const abort=(f,extra={})=>({kind:"abort",formationID:f.formationID,rosterCommitment:f.rosterCommitment,...extra});
 const formationStatus=(x,f,status,state,outcome,n)=>{
  assert.equal(x.status,status,JSON.stringify(x));
  assert.equal(x.state,state);assert.equal(x.formationOutcome,outcome);
  assert.equal(x.circleID,f.circleID);assert.equal(x.formationID,f.formationID);assert.equal(x.rosterCommitment,f.rosterCommitment);
  assert.equal(x.rosterSize,f.roster.length);assert.equal(x.confirmationsReceived,n);assert.equal(x.expiresAt,f.expiresAt);
  assert.deepEqual(Object.keys(x).sort(),["circleID","state","rosterCommitment","rosterSize","confirmationsReceived","formationID","expiresAt","formationOutcome","status","wireHeaders"].sort());
 };
 const pending=await seedPending("happy");
 const id=pending.circleID;
 const initial=await lifecycle(pending);
 assert.equal(initial.circle.circle_state,"pending");
 assert(initial.members.every(x=>x.member_state==="pending")&&initial.keys.every(x=>x.key_state==="pending"));
 // A pending key has no ordinary operational authority, before proof
 // admission. Malformed/tampered proof also never charges its Member.
 for(const operation of [{kind:"head"},{kind:"fetch",after:"0"},leaveOp,rotate(nonce(225)),
  {kind:"append",messageID:messageID(T,226),atHead:"0",payload:bytesToB64(Uint8Array.from([1]))}]){
  const result=await invoke(pending,memberA,operation,T);
  assert.equal(result.code,"cda.authorization_key_inactive");
 }
 const tampered=await invoke(pending,memberA,act(pending),T,{tamper:"body"});
 assert.equal(tampered.code,"cda.authentication_failed");
 assert.deepEqual(await lifecycle(pending),initial);
 // JCS bytes must match exactly, not just decoded semantic JSON.
 const correct={formationID:pending.formationID,rosterCommitment:pending.rosterCommitment};
 const noncanonical=[
  JSON.stringify({rosterCommitment:correct.rosterCommitment,formationID:correct.formationID}),
  JSON.stringify(correct,null,2),
  '{"formationID":"'+correct.formationID+'","formationID":"'+correct.formationID+'","rosterCommitment":"'+correct.rosterCommitment+'"}',
  JSON.stringify({...correct,extra:0}),
  JSON.stringify({...correct,rosterCommitment:"not-a-canonical-commitment"})
 ];
 for(const raw of noncanonical)assert.equal((await invoke(pending,memberA,act(pending,{rawBody:bytesToB64(Buffer.from(raw))}),T)).code,"cda.invalid_request");
 assert.equal((await invoke(pending,memberA,act(pending,{formationID:nonce(227)}),T)).code,"cda.roster_commitment_conflict");
 assert.equal((await lifecycle(pending)).confirmations.length,0);
 const aProof=proof(pending,memberA,T);
 const first=await call(id,"handle",{proof:aProof,operation:act(pending)});
 formationStatus(first,pending,202,"pending","pending",1);
 assert.equal((await call(id,"handle",{proof:aProof,operation:act(pending)})).code,"cda.nonce_replayed");
 assert.deepEqual(await invoke(pending,memberA,act(pending),T+1),first);
 formationStatus(await invoke(pending,memberB,act(pending),T+1),pending,202,"pending","pending",2);
 // Final confirmation rolls back completely if the last state write fails.
 const finalBefore=await lifecycle(pending);
 const finalGrant=await admit(pending,memberC,act(pending),T+1,"final-activation-abort");
 assert.equal(finalGrant.result.kind,"admitted");
 assert.equal((await call(id,"inject-activation-abort",{now:T+1})).kind,"trigger-installed");
 assert.equal((await call(id,"activate",{grantID:"final-activation-abort",now:T+1})).status,503);
 assert.deepEqual(rotFacts(await lifecycle(pending)),rotFacts(finalBefore));
 assert.equal((await lifecycle(pending)).nonces.length,finalBefore.nonces.length+1);
 assert.equal((await call(id,"remove-activation-abort",{now:T+1})).kind,"trigger-removed");
 await driver.restart();
 assert.equal((await call(id,"handle",{proof:finalGrant.proof,operation:act(pending),now:T+1})).code,"cda.nonce_replayed");
 const final=await invoke(pending,memberC,act(pending),T+2);
 formationStatus(final,pending,200,"active","activated",3);
 const active=await lifecycle(pending);
 assert(active.members.every(x=>x.member_state==="active")&&active.keys.every(x=>x.key_state==="active"));
 assert.equal(active.circle.head_sequence,"0");assert.equal(active.circle.retained_message_count,0);
 assert.deepEqual(active.identity,initial.identity);
 assert.deepEqual(await invoke(pending,memberA,act(pending),T+3),final);
 assert.equal((await invoke(pending,memberA,{kind:"head"},T+3)).status,200);
 // An already-active result does not expire or renew the original E.
 const E=pending.expiresAt;
 assert.deepEqual(await invoke(pending,memberB,act(pending),E+1),final);
 assert.equal((await invoke(pending,memberB,abort(pending),E+1)).code,"cda.formation_already_active");
 assert.equal((await invoke(pending,memberB,abort(pending,{formationID:nonce(228)}),E+1)).code,"cda.roster_commitment_conflict");
 // Active replacement key can report active abort error, but cannot pretend
 // to be the original initial key to retry activation.
 const replaceID=nonce(229),replacement=asKey(memberA,replaceID);
 assert.equal((await invoke(pending,memberA,rotate(replaceID),E+1)).status,201);
 assert.equal((await invoke(pending,replacement,confirm(replaceID),E+1)).status,200);
 assert.equal((await invoke(pending,memberA,act(pending),E+1)).code,"cda.authorization_key_inactive");
 assert.equal((await invoke(pending,replacement,act(pending),E+1)).code,"cda.member_not_authorized");
 assert.equal((await invoke(pending,replacement,abort(pending),E+1)).code,"cda.formation_already_active");
 assert.equal((await invoke(pending,replacement,leaveOp,E+2)).status,200);
 assert.equal((await invoke(pending,memberB,act(pending),E+2)).code,"cda.circle_closed");

 // Noncreator may abort pending; only that exact initial historical key
 // earns matching abort receipt. Other matching requests are error-only.
 const af=await seedPending("abort");
 const aid=af.circleID;
 formationStatus(await invoke(af,memberA,act(af),T),af,202,"pending","pending",1);
 const abortProof=proof(af,memberB,T);
 const aborted=await call(aid,"handle",{proof:abortProof,operation:abort(af)});
 formationStatus(aborted,af,200,"closed","aborted",1);
 const terminal=await lifecycle(af);
 assert.equal(terminal.circle.formation_abort_member_id,memberB.memberID);
 assert(terminal.keys.every(x=>x.key_state==="revoked")&&terminal.members.every(x=>x.member_state==="pending"));
 assert.equal(terminal.circle.closed_at,null);assert.equal(terminal.circle.final_head,null);
 assert.equal(terminal.receipts.length,0);assert.equal(terminal.circle.head_sequence,"0");
 assert.equal((await call(aid,"handle",{proof:abortProof,operation:abort(af)})).code,"cda.nonce_replayed");
 assert.deepEqual(await invoke(af,memberB,abort(af),T+1),aborted);
 assert.equal((await invoke(af,memberB,act(af),T+1)).code,"cda.formation_aborted");
 assert.equal((await invoke(af,memberA,abort(af),T+1)).code,"cda.formation_aborted");
 const beforeMismatch=await lifecycle(af);
 assert.equal((await invoke(af,memberB,abort(af,{formationID:nonce(230)}),T+1)).code,"cda.resource_not_found");
 assert.equal((await invoke(af,memberA,{kind:"head"},T+1)).code,"cda.resource_not_found");
 assert.deepEqual(await lifecycle(af),beforeMismatch);
 await driver.restart();
 assert.deepEqual(await invoke(af,memberB,abort(af),af.expiresAt+300),aborted);
 assert.equal((await invoke(af,memberB,abort(af),af.expiresAt+301)).code,"cda.resource_not_found");

 // Strict E: pending grant crosses into historical error class at E,
 // consumes no new confirmation, and requires fresh eligible signature.
 const ef=await seedPending("expiry");
 const eid=ef.circleID,expiry=ef.expiresAt;
 formationStatus(await invoke(ef,memberA,act(ef),expiry-1),ef,202,"pending","pending",1);
 const eGrant=await admit(ef,memberB,act(ef),expiry-1,"expiry-cross");
 assert.equal(eGrant.result.kind,"admitted");
 assert.equal((await call(eid,"activate",{grantID:"expiry-cross",now:expiry})).code,"cda.member_not_authorized");
 const expired=await lifecycle(ef);
 assert.equal(expired.circle.circle_state,"closed");assert.equal(expired.circle.formation_outcome,"expired");assert.equal(expired.confirmations.length,1);
 assert.equal(expired.circle.formation_abort_member_id,null);assert(expired.keys.every(x=>x.key_state==="revoked"));
 assert.equal((await invoke(ef,memberB,act(ef),expiry)).code,"cda.formation_expired");
 assert.equal((await invoke(ef,memberC,abort(ef),expiry)).code,"cda.formation_expired");
 const graceProof=proof(ef,memberC,expiry+300);
 assert.equal((await call(eid,"handle",{proof:graceProof,operation:act(ef),now:expiry+300})).code,"cda.formation_expired");
 const graceState=await lifecycle(ef);
 assert(graceState.nonces.some(n=>n.nonce===graceProof.nonce&&n.expires_at===graceProof.expiresAt));
 assert.equal((await invoke(ef,memberC,act(ef),expiry+301)).code,"cda.resource_not_found");
 assert((await lifecycle(ef)).nonces.some(n=>n.nonce===graceProof.nonce),"terminal access cutoff is not nonce-retention cutoff");
 assert.equal((await lifecycle(ef)).confirmations.length,1);

 // Final activation / abort in both serial orders, and class changes.
 for(const activationFirst of [true,false]){
  const rf=await seedPending("activation-abort-"+activationFirst),cid=rf.circleID;
  formationStatus(await invoke(rf,memberA,act(rf),T),rf,202,"pending","pending",1);
  formationStatus(await invoke(rf,memberB,act(rf),T),rf,202,"pending","pending",2);
  assert.equal((await admit(rf,memberC,act(rf),T,"activate-race")).result.kind,"admitted");
  assert.equal((await admit(rf,memberA,abort(rf),T,"abort-race")).result.kind,"admitted");
  if(activationFirst){
   formationStatus(await call(cid,"activate",{grantID:"activate-race"}),rf,200,"active","activated",3);
   assert.equal((await call(cid,"abort",{grantID:"abort-race"})).code,"cda.member_not_authorized");
   assert.equal((await invoke(rf,memberA,abort(rf),T)).code,"cda.formation_already_active");
  }else{
   formationStatus(await call(cid,"abort",{grantID:"abort-race"}),rf,200,"closed","aborted",2);
   assert.equal((await call(cid,"activate",{grantID:"activate-race"})).code,"cda.member_not_authorized");
   assert.equal((await invoke(rf,memberC,act(rf),T)).code,"cda.formation_aborted");
  }
  assert.equal((await lifecycle(rf)).confirmations.length,activationFirst?3:2);
 }
 // Final success committed but output qualification lost. An independent
 // fresh admitted exact initial-key retry observes the same active result.
 const of=await seedPending("output-loss"),oid=of.circleID;
 await invoke(of,memberA,act(of),T);await invoke(of,memberB,act(of),T);
 assert.equal((await admit(of,memberC,act(of),T,"final-lost")).result.kind,"admitted");
 const lost=await call(oid,"activate",{grantID:"final-lost",lossOnSample:2});
 assert.equal(lost.status,503);assert.equal(lost.formationOutcome,undefined);
 assert.equal((await lifecycle(of)).circle.formation_outcome,"activated");
 await driver.restart();
 formationStatus(await invoke(of,memberC,act(of),T+1),of,200,"active","activated",3);

 // C03.3C.2: authenticated existing provision, canonical descriptor and
 // commitment integrity. No actual first-provision allocation or fallback.
 const bodyOf=f=>{const {circleID,...body}=f;return body;};
 const provision=(f,body=canonical(bodyOf(f)),extra={})=>({kind:"provision",rawBody:bytesToB64(Buffer.from(body,"utf8")),...extra});
 const dOf=f=>{const {formationContextCommitment,rosterCommitment,circleID,...D}=f;return D;};
 const refreshR=f=>({...f,rosterCommitment:createHash("sha256").update("CDA/1/roster-commitment\0","ascii").update(canonical({descriptor:dOf(f),formationContextCommitment:f.formationContextCommitment}),"utf8").digest("base64url")});
 const custody=f=>call(f.circleID,"inspect-custody");
 const pf=await seedPending("provision-retry"),pid=pf.circleID;
 const originalPending=await lifecycle(pf),initialCustody=await custody(pf);
 const pp=proof(pf,memberA,T);
 const p1=await call(pid,"handle",{proof:pp,operation:provision(pf)});
 formationStatus(p1,pf,200,"pending","pending",0);
 assert.equal((await call(pid,"handle",{proof:pp,operation:provision(pf)})).code,"cda.nonce_replayed");
 assert.deepEqual(await invoke(pf,memberA,provision(pf),T+1),p1);
 assert.deepEqual(rotFacts(await lifecycle(pf)),rotFacts(originalPending));
 // Exact immutable body retry survives restart and never counts a member.
 await driver.restart();
 assert.deepEqual(await invoke(pf,memberA,provision(pf),T+2),p1);
 formationStatus(await invoke(pf,memberB,act(pf),T+2),pf,202,"pending","pending",1);
 const observed=await invoke(pf,memberA,provision(pf),T+2);
 formationStatus(observed,pf,200,"pending","pending",1);
 // No role or key fallback, no charge for ineligible proofs.
 const beforeDenied=await custody(pf);
 assert.equal((await invoke(pf,memberB,provision(pf),T+2)).code,"cda.member_not_authorized");
 const forgedKey=nonce(231),unknown=asKey(memberA,forgedKey);
 assert.equal((await invoke(pf,unknown,provision(pf),T+2)).code,"cda.authentication_failed");
 const otherSigner=nonce(232);
 // Generate actual alternate private key in the independent test signer,
 // then claim the stored initial keyID while signing with the other key.
 await invoke(pf,asKey(memberA,otherSigner),provision(pf),T+2);
 assert.equal((await invoke(pf,memberA,provision(pf,canonical(bodyOf(pf)),{testSignWithKeyID:otherSigner}),T+2)).code,"cda.authentication_failed");
 assert.equal((await invoke(pf,memberA,provision(pf),T+2,{tamper:"body"})).code,"cda.authentication_failed");
 assert.deepEqual(await custody(pf),beforeDenied);
 // Existing creator's different canonical body is a conflict, not fresh
 // formation; malformed/noncanonical wire shape remains 400.
 const wrong=refreshR({...pf,formationID:canonicalCircle("different-formation")});
 assert.equal((await invoke(pf,memberA,provision(wrong),T+2)).code,"cda.circle_conflict");
 const wrongR={...pf,rosterCommitment:Buffer.alloc(32,4).toString("base64url")};
 assert.equal((await invoke(pf,memberA,provision(wrongR),T+2)).code,"cda.circle_conflict");
 assert.equal((await invoke(pf,memberA,provision(pf,JSON.stringify(pf,null,2)),T+2)).code,"cda.invalid_request");
 assert.equal((await invoke(pf,memberA,provision(pf,canonical({...bodyOf(pf),label:"forbidden"})),T+2)).code,"cda.invalid_request");
 assert.equal((await lifecycle(pf)).confirmations.length,1);
 assert.equal((await lifecycle(pf)).circle.formation_expires_at,pf.expiresAt);
 // Initial creator proof admitted pending, activation wins before op:
 // cannot silently switch to active retry; fresh current proof can retry.
 assert.equal((await admit(pf,memberA,provision(pf),T+3,"provision-class")).result.kind,"admitted");
 formationStatus(await invoke(pf,memberA,act(pf),T+3),pf,202,"pending","pending",2);
 formationStatus(await invoke(pf,memberC,act(pf),T+3),pf,200,"active","activated",3);
 assert.equal((await call(pid,"provision",{grantID:"provision-class",now:T+3})).code,"cda.member_not_authorized");
 const activeP=await invoke(pf,memberA,provision(pf),pf.expiresAt+1);
 formationStatus(activeP,pf,200,"active","activated",3);
 assert.equal((await invoke(pf,memberB,provision(pf),pf.expiresAt+1)).code,"cda.member_not_authorized");
 const activeCustody=await custody(pf);
 for(const key of ["circleCount","memberCount","keyCount","windowCount"])assert.equal(activeCustody[key],initialCustody[key],key);
 // Original creator loses retry authority on rotation; new active key is
 // not an initial key, and ordinary closure takes precedence.
 const newCreatorKey=nonce(233),newCreator=asKey(memberA,newCreatorKey),late=pf.expiresAt+2;
 assert.equal((await invoke(pf,memberA,rotate(newCreatorKey),late)).status,201);
 assert.equal((await invoke(pf,newCreator,confirm(newCreatorKey),late)).status,200);
 assert.equal((await invoke(pf,memberA,provision(pf),late)).code,"cda.authorization_key_inactive");
 assert.equal((await invoke(pf,newCreator,provision(pf),late)).code,"cda.member_not_authorized");
 assert.equal((await invoke(pf,memberB,leaveOp,late)).status,200);
 assert.equal((await invoke(pf,newCreator,provision(pf),late)).code,"cda.circle_closed");

 for(const outcome of ["aborted","expired"]){
  const tf=await seedPending("terminal-provision-"+outcome),tid=tf.circleID,E=tf.expiresAt;
  if(outcome==="aborted")formationStatus(await invoke(tf,memberB,abort(tf),T),tf,200,"closed","aborted",0);
  else{
   assert.equal((await admit(tf,memberA,provision(tf),E-1,"pending-provision")).result.kind,"admitted");
   assert.equal((await call(tid,"provision",{grantID:"pending-provision",now:E})).code,"cda.member_not_authorized");
  }
  const time=outcome==="aborted"?T+1:E;
  const code="cda.formation_"+outcome;
  assert.equal((await invoke(tf,memberA,provision(tf),time)).code,code);
  const old=await custody(tf);
  assert.equal((await invoke(tf,memberB,provision(tf),time)).code,"cda.resource_not_found");
  assert.equal((await invoke(tf,memberA,provision(tf,canonical({...bodyOf(tf),rosterCommitment:Buffer.alloc(32,8).toString("base64url")})),time)).code,"cda.resource_not_found");
  assert.deepEqual(await custody(tf),old);
  const finalProof=proof(tf,memberA,E+300);
  assert.equal((await call(tid,"handle",{proof:finalProof,operation:provision(tf),now:E+300})).code,code);
  assert.equal((await invoke(tf,memberA,provision(tf),E+301)).code,"cda.resource_not_found");
  assert((await lifecycle(tf)).nonces.some(n=>n.nonce===finalProof.nonce));
  assert.equal((await lifecycle(tf)).confirmations.length,0);
 }
 // Unknown scope and empty state do not accept even a fully formed,
 // correctly signed candidate. Test harness has an empty initialized DB,
 // so only NO LOGICAL ALLOCATION is witnessed, not actual DO nonallocation.
 const unknownID=canonicalCircle("never-asserted-authority");
 const uf=refreshR({...pf,circleID:unknownID,issuedAt:T,expiresAt:T+DAY});
 scopes.set(unknownID,{circleID:unknownID,offer:small});
 const empty=await custody(uf);
 assert.deepEqual(empty,{circleCount:0,memberCount:0,keyCount:0,confirmationCount:0,nonceCount:0,windowCount:0});
 assert.equal((await invoke(uf,memberA,provision(uf),T)).code,"cda.authentication_failed");
 assert.deepEqual(await custody(uf),empty);
 // Stored D/C/R or an unrelated initial public key may not be changed
 // after cryptographic validation; both native cuts must fail closed.
 for(const fault of ["descriptor","other-initial-key"]){
  for(const phase of ["before-admission","after-admission"]){
   const f=await seedPending("integrity-"+fault+"-"+phase),cid=f.circleID;
   const before=await custody(f),grantID="integrity";
   if(phase==="before-admission"){
    const v=await call(cid,"verify-only",{proof:proof(f,memberA,T),operation:provision(f),grantID});
    assert.equal(v.kind,"verified-request");
   }else assert.equal((await admit(f,memberA,provision(f),T,grantID)).result.kind,"admitted");
   if(fault==="descriptor"){
    assert.equal((await call(cid,"damage-descriptor",{descriptorJCS:bytesToB64(Buffer.from(canonical({...dOf(f),formationID:canonicalCircle("damaged")})))})).kind,"damaged-descriptor-fixture");
   }else{
    assert.equal((await call(cid,"damage-initial-roster",{memberID:memberB.memberID,keyID:memberB.authorizationKey.keyID,publicKey:bytesToB64(new Uint8Array(32).fill(2))})).kind,"damaged-initial-roster-fixture");
   }
   const result=await call(cid,phase==="before-admission"?"admit-token":"provision",{grantID});
   assert.equal(result.status,503);assert.equal(result.code,"cda.provider_unavailable");
   assert.equal((await custody(f)).nonceCount,before.nonceCount+(phase==="after-admission"?1:0));
   assert.equal((await invoke(f,memberC,act(f),T)).status,503);
  }
 }
 // Revocation after admitted retry also suppresses status output.
 const lf=await seedPending("provision-output-loss"),lid=lf.circleID;
 assert.equal((await admit(lf,memberA,provision(lf),T,"output-lost-provision")).result.kind,"admitted");
 const unavailable=await call(lid,"provision",{grantID:"output-lost-provision",lossOnSample:2});
 assert.equal(unavailable.status,503);assert.equal(unavailable.formationID,undefined);
 await driver.restart();
 formationStatus(await invoke(lf,memberA,provision(lf),T+1),lf,200,"pending","pending",0);
 console.log(JSON.stringify({kind:"C03_3C2_EXISTING_PROVISION_COMPLETE",witnessAreas:["pending-exact-provision-status-and-replay","restart-and-preserved-confirmations","creator-role-and-stored-key-only","changed-canonical-body-conflict","noncanonical-shape-denial","pending-active-class-race","active-retry-after-E","rotation-and-ordinary-closure-precedence","terminal-aborted-and-expired-exact-proof","terminal-grace-and-nonce-custody","absent-state-no-logical-allocation","stored-descriptor-and-other-initial-key-integrity-both-cuts","known-loss-output-exact-retry"],actualFirstProvision:"NOT_RUN",actualNamespace:"NOT_RUN",actualConformance:"NOT_RUN",trustedIngress:"SYNTHETIC",clock:"SYNTHETIC"}));

 console.log(JSON.stringify({kind:"C03_3C1_EXISTING_FORMATION_COMPONENT_COMPLETE",witnessAreas:["pending-initial-key-isolation","actual-proof-and-strict-JCS","immutable-formation-scope","distinct-confirmations-and-exact-retry","final-native-rollback-and-spent-proof","atomic-final-activation","active-initial-key-retry-after-E","rotation-and-ordinary-closure-precedence","noncreator-terminal-abort","exact-historical-terminal-proof-and-grace","expiry-before-operation-class-change","terminal-nonce-custody-independent","activation-abort-both-orders","lost-final-response-exact-retry"],actualFormation:"NOT_RUN",actualConformance:"NOT_RUN",firstProvision:"DISABLED",trustedIngress:"SYNTHETIC",clock:"SYNTHETIC"}));
 }
 const inspected=await call(mainID,"inspect",{now:T+2*DAY});
 assert.equal(inspected.meta.head_sequence,"2");
 assert.equal(inspected.meta.retention_floor,"2");
 return {kind:"C02_BOUNDED_STORE_SUITE_COMPLETE",additionalWitnesses:["proof-cut-watermark","inclusive-nonce-expiry","independent-offer-pin","bounded-restart-audit-and-prefix-expiry","full-UInt64-limit","decimal-width-index-join","exact-large-capacity-prefix","byte-and-row-page-bounds","retained-retry-at-time-horizon","closed-operation-cut","schema-catalog-drift","real-signed-request-replay","forged-and-foreign-token-no-effects","verification-token-expiry-and-restart","key-state-races-at-both-cuts","exact-key-material-recheck-at-both-cuts","authorization-class-change","known-loss-before-operation-and-output","exact-wire-response-projection","C03.3A-native-Leave-control-and-earned-receipt","C03.3B-native-key-rotation-W04-R1","C03.3C1-existing-formation-component","C03.3C2-existing-provision-and-descriptor"],actualConformance:"NOT_RUN",authentication:"ACTUAL_ED25519_SIGNED_REQUESTS_SYNTHETIC_TRUSTED_INGRESS_AND_LIFECYCLE",clock:"SYNTHETIC_QUALIFIED_SAMPLE",cloudflareProduction:"NOT_RUN"};
}
