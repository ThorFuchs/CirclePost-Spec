import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {signedDriver,canonicalCircle} from "./signed-driver.mjs";
const T=1800000000,DAY=86400,MAX=253402300799;
const b64=b=>Buffer.from(b).toString("base64url");
const canon=v=>Array.isArray(v)?"["+v.map(canon).join(",")+"]":v!==null&&typeof v==="object"?"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canon(v[k])).join(",")+"}":JSON.stringify(v);
const R=f=>{const {formationContextCommitment:C,rosterCommitment:_,...D}=f;return createHash("sha256").update("CDA/1/roster-commitment\0","ascii").update(canon({descriptor:D,formationContextCommitment:C}),"utf8").digest("base64url");};
const bind=f=>({...f,rosterCommitment:R(f)});
const nonce=n=>{const b=Buffer.alloc(16);b.writeBigUInt64BE(BigInt(n),8);return b.toString("base64url");};
export async function runNamespaceSuite(transport,fixture){
 // Adapt the existing independent Node signer; no private key enters DO.
 const signed=signedDriver({call:input=>transport.call({...input,op:input.namespaceOp??input.op}),restart:()=>transport.restart()},fixture);
 const driver=signed.driver,formation=signed.formation;
 const roster=[...formation.roster].sort((a,b)=>a.memberID<b.memberID?-1:1);
 const A=roster.find(m=>m.memberID===formation.creatorMemberID),B=roster.find(m=>m!==A),C=roster.find(m=>m!==A&&m!==B);
 const offer={origin:formation.providerOrigin,retentionSeconds:2*DAY,maxRetainedMessages:10,maxRetainedPayloadBytes:65536,dataRequestsPerMemberPerMinute:100,controlRequestsPerMemberPerMinute:20,newAppendsPerMemberPerDay:100,maxLiveCircles:4,maxLifetimeCircleIDs:8};
 const offers=new Map();let seq=0;
 const f=(label,F=T)=>bind({...formation,roster,circleID:canonicalCircle("c034-circle-"+label),formationID:canonicalCircle("c034-formation-"+label),issuedAt:F,expiresAt:F+DAY});
 const call=(lab,op,extra={})=>driver.call({lab,op,offer:offers.get(lab)??offer,now:T,...extra});
 const genesis=async(lab,o=offer,now=T)=>{offers.set(lab,o);assert.equal((await call(lab,"genesis",{now})).kind,"namespace-genesis",lab);};
 const inspect=lab=>call(lab,"inspect");
 const proof=(f,m,now,keyID=m.authorizationKey.keyID)=>({origin:f.providerOrigin,circleID:f.circleID,memberID:m.memberID,keyID,nonce:nonce(++seq),createdAt:now-1,expiresAt:now+299});
 const provision=(f,body=canon(f),extra={})=>({kind:"provision",rawBody:b64(Buffer.from(body)),...extra});
 const send=async(lab,f,m,operation,now=T,extra={})=>call(lab,"handle",{namespaceOp:extra.existing?"existing":"new",circleID:f.circleID,proof:extra.proof??proof(f,m,now),operation,now,...extra});
 const act=f=>({kind:"activate",formationID:f.formationID,rosterCommitment:f.rosterCommitment});
 const route=(lab,f,m,op,now=T,extra={})=>send(lab,f,m,op,now,{...extra,existing:true});
 const ok=(r,f,status,count,state="pending")=>{
  assert.equal(r.status,status,JSON.stringify(r));assert.equal(r.circleID,f.circleID);assert.equal(r.formationID,f.formationID);
  assert.equal(r.rosterCommitment,f.rosterCommitment);assert.equal(r.expiresAt,f.expiresAt);assert.equal(r.state,state);
  assert.equal(r.rosterSize,f.roster.length);assert.equal(r.confirmationsReceived,count);
 };
 const phase=(s,f)=>s.custody.find(x=>x.circleID===f.circleID)?.phase;
 const noAllocation=async(lab,before)=>{
  const after=await inspect(lab);assert.deepEqual(after.custody,before.custody);assert.deepEqual(after.counts,before.counts);assert.equal(after.dispatches,before.dispatches);
 };
 const lab="main";await genesis(lab);
 const before=await inspect(lab);
 assert.deepEqual(before.columns,["circle_id","phase"]);
 const candidate=f("main");
 const bad=[];
 bad.push(await send(lab,candidate,A,provision(candidate),T,{tamper:"body"}));
 assert.equal(bad[0].code,"cda.authentication_failed");
 assert.equal((await send(lab,candidate,B,provision(candidate))).code,"cda.authentication_failed");
 const unknownKey=nonce(999);
 assert.equal((await send(lab,candidate,A,provision(candidate),T,{proof:proof(candidate,A,T,unknownKey)})).code,"cda.authentication_failed");
 assert.equal((await send(lab,candidate,A,provision(candidate,JSON.stringify(candidate,null,2)))).code,"cda.invalid_request");
 const invalidR={...candidate,rosterCommitment:b64(Buffer.alloc(32,7))};
 assert.equal((await send(lab,candidate,A,provision(invalidR))).code,"cda.semantic_error");
 const only=bind({...candidate,roster:[A]});
 assert.equal((await send(lab,candidate,A,provision(only))).code,"cda.semantic_error");
 const badPoint=bind({...candidate,roster:candidate.roster.map(m=>m.memberID===B.memberID?{...m,authorizationKey:{...m.authorizationKey,publicKey:b64(Buffer.from([1,...Array(31).fill(0)]))}}:m)});
 assert.equal((await send(lab,candidate,A,provision(badPoint))).code,"cda.semantic_error");
 const future=f("future",T+1);
 assert.equal((await send(lab,future,A,provision(future))).code,"cda.semantic_error");
 const elapsed=f("elapsed",T-DAY);
 assert.equal((await send(lab,elapsed,A,provision(elapsed))).code,"cda.formation_expired");
 const expiredSig={...proof(candidate,A,T),createdAt:T-301,expiresAt:T-1};
 assert.equal((await send(lab,candidate,A,provision(candidate),T,{proof:expiredSig})).code,"cda.signature_expired");
 assert.equal((await route(lab,candidate,A,act(candidate))).code,"cda.authentication_failed");
 await noAllocation(lab,before);
 // Combined first proof/initial state, only creator lane charged once.
 const firstProof=proof(candidate,A,T);
 const first=await send(lab,candidate,A,provision(candidate),T,{proof:firstProof});ok(first,candidate,201,0);
 const committed=await inspect(lab);assert.equal(phase(committed,candidate),"committed");
 assert.deepEqual(committed.counts.map(({live,lifetime})=>[live,lifetime]),[[1,1]]);
 assert.equal(committed.dispatches,1);
 const initial=await call(lab,"inspect-circle",{circleID:candidate.circleID});
 assert.equal(initial.meta[0].circle_state,"pending");assert.equal(initial.tombstones.length,1);assert.equal(initial.confirmations.length,0);
 assert.equal(initial.members.length,roster.length);assert(initial.keys.every(k=>k.key_state==="pending"&&k.bytes===32));
 assert.deepEqual(initial.nonces,[{member_id:A.memberID,key_id:A.authorizationKey.keyID,nonce:firstProof.nonce,expires_at:firstProof.expiresAt,consumed_at:T}]);
 for(const w of initial.windows)assert.equal(w.control_count,w.member_id===A.memberID?1:0);
 // Never accept the initial submitted-key path for any previously reserved ID.
 const already=await inspect(lab);
 assert.equal((await send(lab,candidate,A,provision(candidate))).code,"cda.authentication_failed");
 await noAllocation(lab,already);
 assert.equal((await route(lab,candidate,A,provision(candidate),T,{proof:firstProof})).code,"cda.nonce_replayed");
 await driver.restart();
 ok(await route(lab,candidate,A,provision(candidate),T+1),candidate,200,0);
 ok(await route(lab,candidate,A,act(candidate),T+1),candidate,202,1);
 ok(await route(lab,candidate,B,act(candidate),T+1),candidate,202,2);
 ok(await route(lab,candidate,C,act(candidate),T+1),candidate,200,3,"active");
 assert.equal((await route(lab,candidate,A,{kind:"head"},T+1)).status,200);
 ok(await route(lab,candidate,A,provision(candidate),candidate.expiresAt+1),candidate,200,3,"active");
 assert.equal((await call(lab,"illegal-custody-change",{circleID:candidate.circleID,change:"delete"})).kind,"backstop-denied");
 assert.equal((await call(lab,"illegal-custody-change",{circleID:candidate.circleID,change:"reset"})).kind,"backstop-denied");

 // Concurrent same-ID claims and distinct IDs at one-live-slot ceiling.
 for(const same of [true,false]){
  const world="race-"+same;await genesis(world,{...offer,maxLiveCircles:1,maxLifetimeCircleIDs:2});
  const x=f(world+"-x"),y=same?bind({...x,formationID:canonicalCircle("other-formation")}):f(world+"-y");
  const both=await Promise.all([send(world,x,A,provision(x)),send(world,y,A,provision(y))]);
  assert.equal(both.filter(r=>r.status===201).length,1,JSON.stringify(both));
  assert.equal(both.filter(r=>r.status===(same?401:503)).length,1,JSON.stringify(both));
  const s=await inspect(world);assert.equal(s.custody.length,1);assert.equal(s.custody[0].phase,"committed");assert.equal(s.dispatches,1);
  assert.equal(s.counts[0].live,1);assert.equal(s.counts[0].lifetime,1);
 }
 // Lifetime capacity remains consumed even if a test-only retired slot
 // releases live capacity. Actual qualified retirement is NOT implemented.
 const lifetimeLab="lifetime";await genesis(lifetimeLab,{...offer,maxLiveCircles:1,maxLifetimeCircleIDs:2});
 const x=f("life1"),y=f("life2"),z=f("life3");
 ok(await send(lifetimeLab,x,A,provision(x)),x,201,0);
 assert.equal((await call(lifetimeLab,"fixture-retired",{circleID:x.circleID})).kind,"fixture-retired");
 ok(await send(lifetimeLab,y,A,provision(y)),y,201,0);
 await call(lifetimeLab,"fixture-retired",{circleID:y.circleID});
 const full=await inspect(lifetimeLab);assert.equal(full.counts[0].live,0);assert.equal(full.counts[0].lifetime,2);
 assert.equal((await send(lifetimeLab,z,A,provision(z))).status,503);await noAllocation(lifetimeLab,full);
 assert.equal((await send(lifetimeLab,x,A,provision(x))).code,"cda.authentication_failed");
 await noAllocation(lifetimeLab,full);

 // Aborted first reservation transaction must not consume any slot.
 const rollbackLab="reserve-rollback";await genesis(rollbackLab);const rf=f(rollbackLab);
 const rb=await inspect(rollbackLab);
 assert.equal((await send(rollbackLab,rf,A,provision(rf),T,{fault:"reserve-rollback"})).status,503);
 await noAllocation(rollbackLab,rb);
 await driver.restart();
 ok(await send(rollbackLab,rf,A,provision(rf)),rf,201,0);
 // Every loss after the reservation and before publication conserves the
 // original permanent+live slot. A restarted execution cannot resurrect it.
 const faults=[
  ["reserve-sync-loss",false],["before-circle",false],["circle-rollback",false],
  ["circle-ack-loss",true],["after-circle",true],["publish-rollback",true],
  ["known-loss-before-publish",true],["mismatched-ack",true],["deadline-before-circle",false]
 ];
 for(const [fault,circleCommitted] of faults){
  const world="fault-"+fault;await genesis(world);const x=f(world);
  const failed=await send(world,x,A,provision(x),T,{fault});
  assert.equal(failed.status,503,fault+": "+JSON.stringify(failed));assert.equal(failed.formationID,undefined);
  const reserved=await inspect(world);assert.equal(phase(reserved,x),"reserved",fault);
  assert.equal(reserved.counts[0].live,1);assert.equal(reserved.counts[0].lifetime,1);
  if(!["reserve-sync-loss","before-circle"].includes(fault)){
   const state=await call(world,"inspect-circle",{circleID:x.circleID});
   assert.equal(state.tables>0,circleCommitted,fault);
   if(circleCommitted){assert.equal(state.nonces.length,1);assert.equal(state.members.length,roster.length);}
  }else assert.equal(reserved.dispatches,0,fault);
  await driver.restart();
  const after=await inspect(world);
  assert.equal((await send(world,x,A,provision(x))).code,"cda.authentication_failed",fault);
  assert.equal((await route(world,x,A,provision(x))).code,"cda.authentication_failed",fault);
  await noAllocation(world,after);
 }
 // Lost success after publication does not create a second reservation;
 // fresh stored-key retry recovers the committed original status.
 for(const fault of ["lost-http-success","known-loss-before-output"]){
  const world="lost-"+fault;await genesis(world);const x=f(world);
  const noReply=await send(world,x,A,provision(x),T,{fault});assert.equal(noReply.status,503);
  assert.equal(phase(await inspect(world),x),"committed");
  await driver.restart();
  ok(await route(world,x,A,provision(x),T+1),x,200,0);
 }
 // A missing/unversioned coordinator cannot be initialized by request.
 const missing="missing-genesis",m=f(missing);
 assert.equal((await send(missing,m,A,provision(m))).status,503);
 assert.deepEqual((await inspect(missing)).tables,[]);
 // Pin mismatch, regression across restart and known execution loss.
 const trust="namespace-trust";await genesis(trust);const tx=f(trust);
 ok(await send(trust,tx,A,provision(tx),T+10),tx,201,0);
 assert.equal((await call(trust,"open-other-offer",{now:T+10,alternateOffer:{...offer,retentionSeconds:7*DAY}})).status,503);
 await driver.restart();
 assert.equal((await call(trust,"lookup",{circleID:tx.circleID,now:T+9})).status,503);
 assert.equal((await call(trust,"lookup",{circleID:tx.circleID,now:T+10})).status,503);
 await driver.restart();
 assert.equal((await call(trust,"lookup",{circleID:tx.circleID,now:T+10})).phase,"committed");
 assert.equal((await call(trust,"revoke",{now:T+10})).kind,"revoked");
 assert.equal((await send(trust,f("trust-new"),A,provision(f("trust-new")),T+10)).status,503);
 // Committed directory entry without current Circle state never silently
 // creates a schema or re-provisions. Deliberate isolated storage-loss fault.
 await driver.restart();await call(trust,"erase-circle-test-only",{circleID:tx.circleID,now:T+10});
 assert.equal((await route(trust,tx,A,provision(tx),T+10)).status,503);
 assert.equal((await call(trust,"inspect-circle",{circleID:tx.circleID,now:T+10})).tables,0);
 assert.equal((await send(trust,tx,A,provision(tx),T+10)).code,"cda.authentication_failed");

 // Bounded audit over 257 permanent rows: two partial passes deny,
 // only the third completed indexed pass authorizes a lookup.
 const audit="audit";await genesis(audit,{...offer,maxLiveCircles:300,maxLifetimeCircleIDs:301});
 const ids=Array.from({length:257},(_,i)=>canonicalCircle("audit-id-"+i));
 await call(audit,"fixture-reserved",{ids});
 const seek=canonicalCircle("audit-unknown");
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).phase,"never-reserved");
 assert.equal((await inspect(audit)).dispatches,0);
 await call(audit,"fixture-count-drift");
 await driver.restart();
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 console.log(JSON.stringify({kind:"C03_4AB1_NATIVE_NAMESPACE_FIRST_PROVISION_COMPLETE",witnessAreas:["unverified-invalid-first-provision-no-dispatch-or-allocation","exact-combined-initial-circle-proof-and-creator-lane","stored-key-only-existing-retry-and-full-activation","same-ID-and-live-ceiling-concurrency","permanent-lifetime-ceiling-and-synthetic-retired-slot","reservation-rollback-no-charge","nine-reserved-fault-boundaries-no-reconstitution","lost-HTTP-success-and-known-loss-output-exact-retry","missing-genesis-no-auto-reset","immutable-origin-offer-and-clock-regression","known-execution-revocation","committed-custody-missing-circle-fail-closed","bounded-restart-audit-and-count-drift","permanent-custody-SQL-backstops"],actualConformance:"NOT_RUN",actualRawTLSIngress:"NOT_RUN",actualCloudflarePhysicalAllocation:"NOT_RUN",actualRetirement:"NOT_RUN",time:"SYNTHETIC_QUALIFIED_SAMPLE",runtime:"LOCAL_TWO_SQLITE_DO_BINDINGS"}));
}
