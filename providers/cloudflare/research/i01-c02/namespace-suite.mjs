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
 // Draft.21 (CDA-E04): live-only namespace capacity; no lifetime ceiling.
 const offer={origin:formation.providerOrigin,retentionSeconds:2*DAY,maxRetainedMessages:10,maxRetainedPayloadBytes:65536,dataRequestsPerMemberPerMinute:100,controlRequestsPerMemberPerMinute:20,newAppendsPerMemberPerDay:100,maxLiveCircles:4};
 const offers=new Map();let seq=0;
 assert(!Object.hasOwn(formation,"circleID"));
 // The descriptor is the seven-field D (+C,R); never a client CircleID. The
 // Provider-assigned CircleID is learned from the first validated status.
 const f=(label,F=T,formationLabel=label)=>bind({...formation,roster,formationID:canonicalCircle("c034-formation-"+formationLabel),issuedAt:F,expiresAt:F+DAY});
 const assigned=new Map(); // lab/formationID -> pinned Provider-assigned CircleID
 const key=(lab,x)=>lab+"/"+x.formationID;
 const cid=(lab,x)=>assigned.get(key(lab,x));
 const call=(lab,op,extra={})=>driver.call({lab,op,offer:offers.get(lab)??offer,now:T,...extra});
 const genesis=async(lab,o=offer,now=T)=>{offers.set(lab,o);assert.equal((await call(lab,"genesis",{now})).kind,"namespace-genesis",lab);};
 const inspect=lab=>call(lab,"inspect");
 const proofIn=(lab,f,m,now,keyID=m.authorizationKey.keyID)=>({origin:f.providerOrigin,formationID:f.formationID,circleID:cid(lab,f),memberID:m.memberID,keyID,nonce:nonce(++seq),createdAt:now-1,expiresAt:now+299});
 const provision=(f,body=canon(f),extra={})=>({kind:"provision",rawBody:b64(Buffer.from(body)),...extra});
 // The lab travels as a non-enumerable tag so that ok() can pin per world.
 const tagLab=(lab,r)=>{if(r&&typeof r==="object")Object.defineProperty(r,"lab",{value:lab,enumerable:false});return r;};
 const send=async(lab,f,m,operation,now=T,extra={})=>tagLab(lab,await call(lab,"handle",{namespaceOp:extra.existing?"existing":"new",circleID:cid(lab,f),proof:extra.proof??proofIn(lab,f,m,now),operation,now,...extra}));
 const act=f=>({kind:"activate",formationID:f.formationID,rosterCommitment:f.rosterCommitment});
 const route=(lab,f,m,op,now=T,extra={})=>send(lab,f,m,op,now,{...extra,existing:true});
 // Pin the CircleID from the first validated status; a later different
 // CircleID for the same live formation is a failure (CDA-E04 §1.3).
 const ok=(r,f,status,count,state="pending",lab=r?.lab)=>{
  assert.equal(r.status,status,JSON.stringify(r));assert.equal(r.formationID,f.formationID);
  assert(typeof r.circleID==="string"&&r.circleID.length===22&&r.circleID!==f.formationID,JSON.stringify(r));
  const pinned=assigned.get(key(lab,f));
  if(pinned===undefined)assigned.set(key(lab,f),r.circleID);else assert.equal(r.circleID,pinned);
  assert.equal(r.rosterCommitment,f.rosterCommitment);assert.equal(r.expiresAt,f.expiresAt);assert.equal(r.state,state);
  assert.equal(r.rosterSize,f.roster.length);assert.equal(r.confirmationsReceived,count);
 };
 const phase=(s,f)=>s.records.find(x=>x.formationID===f.formationID)?.phase;
 const recordOf=(s,f)=>s.records.find(x=>x.formationID===f.formationID);
 const noAllocation=async(lab,before)=>{
  const after=await inspect(lab);assert.deepEqual(after.records,before.records);assert.deepEqual(after.counts,before.counts);assert.equal(after.dispatches,before.dispatches);
 };
 const lab="main";await genesis(lab);
 const before=await inspect(lab);
 assert.deepEqual(before.columns,["formation_id","circle_id","phase"]);
 const candidate=f("main");
 const bad=[];
 bad.push(await send(lab,candidate,A,provision(candidate),T,{tamper:"body"}));
 assert.equal(bad[0].code,"cda.authentication_failed");
 assert.equal((await send(lab,candidate,B,provision(candidate))).code,"cda.authentication_failed");
 const unknownKey=nonce(999);
 assert.equal((await send(lab,candidate,A,provision(candidate),T,{proof:proofIn(lab,candidate,A,T,unknownKey)})).code,"cda.authentication_failed");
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
 const expiredSig={...proofIn(lab,candidate,A,T),createdAt:T-301,expiresAt:T-1};
 assert.equal((await send(lab,candidate,A,provision(candidate),T,{proof:expiredSig})).code,"cda.signature_expired");
 assert.equal((await route(lab,candidate,A,act(candidate))).code,"cda.authentication_failed");
 await noAllocation(lab,before);
 // Combined first proof/initial state, only creator lane charged once.
 const firstProof=proofIn(lab,candidate,A,T);
 const first=await send(lab,candidate,A,provision(candidate),T,{proof:firstProof});ok(first,candidate,201,0);
 const committed=await inspect(lab);assert.equal(phase(committed,candidate),"committed");
 assert.deepEqual(recordOf(committed,candidate),{formationID:candidate.formationID,circleID:cid(lab,candidate),phase:"committed"});
 assert.deepEqual(committed.counts.map(({live})=>live),[1]);
 assert.equal(committed.dispatches,1);
 const initial=await call(lab,"inspect-circle",{circleID:cid(lab,candidate)});
 assert.equal(initial.meta[0].circle_state,"pending");assert.equal(initial.confirmations.length,0);
 assert.equal(initial.meta[0].circle_id,cid(lab,candidate));
 assert.deepEqual(initial.identity,[{circle_id:cid(lab,candidate),formation_id:candidate.formationID}]);
 assert.equal(initial.members.length,roster.length);assert(initial.keys.every(k=>k.key_state==="pending"&&k.bytes===32));
 assert.deepEqual(initial.nonces,[{member_id:A.memberID,key_id:A.authorizationKey.keyID,nonce:firstProof.nonce,expires_at:firstProof.expiresAt,consumed_at:T}]);
 for(const w of initial.windows)assert.equal(w.control_count,w.member_id===A.memberID?1:0);
 // Never accept the initial submitted-key path while any record of this
 // FormationID exists; existing-path retries use the stored key only.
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
 // Current-record SQL backstops: no phase reset, no rebinding of either ID,
 // no direct committed insert, no duplicate CircleID and no live overflow.
 for(const change of ["reset","rebind-circle","rebind-formation","insert-committed","duplicate-circle","exceed-live"])
  assert.equal((await call(lab,"illegal-custody-change",{circleID:cid(lab,candidate),otherID:canonicalCircle("backstop-other"),change})).kind,"backstop-denied",change);
 // An ordinary request to a never-assigned CircleID is generic, no dispatch.
 {const d=(await inspect(lab)).dispatches;
  const ghost={...candidate,formationID:canonicalCircle("never-provisioned")};assigned.set(key(lab,ghost),canonicalCircle("never-assigned-circle"));
  const late=candidate.expiresAt+1; // namespace clock already advanced to E+1 above
  assert.equal((await route(lab,ghost,A,{kind:"head"},late)).code,"cda.authentication_failed");
  assert.equal((await route(lab,ghost,A,act(ghost),late)).code,"cda.authentication_failed");
  assert.equal((await inspect(lab)).dispatches,d);}

 // Concurrent same-ID claims and distinct IDs at one-live-slot ceiling.
 for(const same of [true,false]){
  // same: one FormationID, two different descriptors; else two FormationIDs.
  const world="race-"+same;await genesis(world,{...offer,maxLiveCircles:1});
  const x=f(world+"-x"),y=same?bind({...x,formationContextCommitment:b64(Buffer.alloc(32,9))}):f(world+"-y");
  const both=await Promise.all([send(world,x,A,provision(x)),send(world,y,A,provision(y))]);
  assert.equal(both.filter(r=>r.status===201).length,1,JSON.stringify(both));
  assert.equal(both.filter(r=>r.status===(same?401:503)).length,1,JSON.stringify(both));
  const s=await inspect(world);assert.equal(s.records.length,1);assert.equal(s.records[0].phase,"committed");assert.equal(s.dispatches,1);
  assert.equal(s.counts[0].live,1);
 }
 // Draft.21: only the live ceiling exists. Synthetic namespace releases
 // (not a retirement API) admit unboundedly many sequential Circles beyond
 // the old lifetime ceiling; a reused FormationID gets a FRESH CircleID and
 // the released CircleID stays absent, never reissued or revived.
 const liveLab="live-only";await genesis(liveLab,{...offer,maxLiveCircles:1});
 const lx=f("live1"),lz=f("live3");
 ok(await send(liveLab,lx,A,provision(lx)),lx,201,0);
 const full=await inspect(liveLab);assert.equal(full.counts[0].live,1);
 assert.equal((await send(liveLab,lz,A,provision(lz))).status,503);await noAllocation(liveLab,full);
 assert.equal((await send(liveLab,lx,A,provision(lx))).code,"cda.authentication_failed");await noAllocation(liveLab,full);
 const seen=new Set([cid(liveLab,lx)]);
 for(let round=0;round<3;round++){
  const old=cid(liveLab,lx);
  assert.equal((await call(liveLab,"fixture-released",{circleID:old})).kind,"fixture-released");
  assert.equal((await inspect(liveLab)).counts[0].live,0);
  assigned.delete(key(liveLab,lx));
  const again=f("live1",T+round+1); // same FormationID, fresh descriptor time
  ok(await send(liveLab,again,A,provision(again),T+round+1),again,201,0);
  const fresh=cid(liveLab,again);assert(!seen.has(fresh),"reused FormationID must receive a fresh CircleID");seen.add(fresh);
  const s=await inspect(liveLab);assert.equal(s.counts[0].live,1);assert.equal(s.records.length,1);
  assert(!s.records.some(r=>r.circleID===old));
  assert.equal((await call(liveLab,"lookup",{circleID:old,now:T+round+1})).phase,"absent");
 }
 // Collision with a current CircleID (or with the FormationID) is drawn
 // again inside the reservation cut; never reused.
 const collide="collision";await genesis(collide);const c1=f("collide-1"),c2=f("collide-2");
 ok(await send(collide,c1,A,provision(c1)),c1,201,0);
 const fresh2=canonicalCircle("collision-fresh");
 await call(collide,"fixture-next-circle-ids",{ids:[cid(collide,c1),c2.formationID,fresh2]});
 ok(await send(collide,c2,A,provision(c2)),c2,201,0);assert.equal(cid(collide,c2),fresh2);
 // A generator that keeps colliding is broken: fail closed, no allocation.
 const c3=f("collide-3"),pre=await inspect(collide);
 await call(collide,"fixture-next-circle-ids",{ids:Array(8).fill(cid(collide,c1))});
 assert.equal((await send(collide,c3,A,provision(c3))).status,503);
 await driver.restart();await noAllocation(collide,{...pre,dispatches:0});

 // Aborted first reservation transaction must not consume any slot.
 const rollbackLab="reserve-rollback";await genesis(rollbackLab);const rf=f(rollbackLab);
 const rb=await inspect(rollbackLab);
 assert.equal((await send(rollbackLab,rf,A,provision(rf),T,{fault:"reserve-rollback"})).status,503);
 await noAllocation(rollbackLab,rb);
 await driver.restart();
 ok(await send(rollbackLab,rf,A,provision(rf)),rf,201,0);
 // Every loss after the reservation and before publication conserves the
 // uncertain reserved record and its live slot (no refund, no reassignment).
 // A restarted execution cannot resurrect or publish it.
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
  assert.equal(reserved.counts[0].live,1);
  const rid=recordOf(reserved,x).circleID;assert.notEqual(rid,x.formationID);
  assert.equal((await call(world,"illegal-custody-change",{circleID:rid,change:"delete-reserved"})).kind,"backstop-denied",fault);
  if(!["reserve-sync-loss","before-circle"].includes(fault)){
   const state=await call(world,"inspect-circle",{circleID:rid});
   assert.equal(state.tables>0,circleCommitted,fault);
   if(circleCommitted){assert.equal(state.nonces.length,1);assert.equal(state.members.length,roster.length);assert.equal(state.meta[0].circle_id,rid);}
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
 assert.equal((await call(trust,"lookup",{circleID:cid(trust,tx),now:T+9})).status,503);
 assert.equal((await call(trust,"lookup",{circleID:cid(trust,tx),now:T+10})).status,503);
 await driver.restart();
 assert.deepEqual(await call(trust,"lookup",{circleID:cid(trust,tx),now:T+10}),{kind:"namespace-circle",circleID:cid(trust,tx),formationID:tx.formationID,phase:"committed"});
 assert.deepEqual(await call(trust,"lookup-formation",{formationID:tx.formationID,now:T+10}),{kind:"namespace-formation",formationID:tx.formationID,circleID:cid(trust,tx),phase:"committed"});
 assert.equal((await call(trust,"revoke",{now:T+10})).kind,"revoked");
 assert.equal((await send(trust,f("trust-new"),A,provision(f("trust-new")),T+10)).status,503);
 // Committed directory entry without current Circle state never silently
 // creates a schema or re-provisions. Deliberate isolated storage-loss fault.
 await driver.restart();await call(trust,"erase-circle-test-only",{circleID:cid(trust,tx),now:T+10});
 assert.equal((await route(trust,tx,A,provision(tx),T+10)).status,503);
 assert.equal((await route(trust,tx,A,{kind:"head"},T+10)).status,503);
 assert.equal((await call(trust,"inspect-circle",{circleID:cid(trust,tx),now:T+10})).tables,0);
 assert.equal((await send(trust,tx,A,provision(tx),T+10)).code,"cda.authentication_failed");

 // Bounded audit over 257 current records: two partial passes deny,
 // only the third completed indexed pass authorizes a lookup.
 const audit="audit";await genesis(audit,{...offer,maxLiveCircles:300});
 const records=Array.from({length:257},(_,i)=>({formationID:canonicalCircle("audit-formation-"+i),circleID:canonicalCircle("audit-circle-"+i)}));
 await call(audit,"fixture-reserved",{records});
 const seek=canonicalCircle("audit-unknown");
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).phase,"absent");
 assert.equal((await call(audit,"lookup",{circleID:records[200].circleID})).phase,"reserved");
 assert.equal((await call(audit,"lookup-formation",{formationID:records[200].formationID})).circleID,records[200].circleID);
 assert.equal((await inspect(audit)).dispatches,0);
 await call(audit,"fixture-count-drift");
 await driver.restart();
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 assert.equal((await call(audit,"lookup",{circleID:seek})).status,503);
 // C03.4B2: actual committed-Circle retirement via private native binding.
 const retire=(world,x,now,extra={})=>call(world,"retire",{circleID:cid(world,x),now,...extra});
 const stateOf=(world,x,now)=>call(world,"inspect-circle",{circleID:cid(world,x),now});
 const defer=(r,reason)=>{assert.equal(r.kind,"retirement-deferred",JSON.stringify(r));assert.equal(r.reason,reason);};
 // Released: the current record is DELETED (no tombstone, no lifetime
 // ledger), the CircleID is absent, and the Circle store holds only the
 // empty schema plus its retirement registry row (no CircleID survives).
 const released=async(world,x,now,expectedLive=0)=>{
  const s=await inspect(world);assert(!s.records.some(r=>r.circleID===cid(world,x)));assert.equal(s.counts[0].live,expectedLive);
  assert.equal((await call(world,"lookup",{circleID:cid(world,x),now})).phase,"absent");
  const local=await stateOf(world,x,now);
  assert.deepEqual(local.registry,[{version:"cda-draft21-e04-c034-retired"}]);
  assert.deepEqual(local.identity,[]);
  assert(Object.values(local.privateCounts).every(n=>n===0),JSON.stringify(local.privateCounts));
 };
 const make=async(world,o=offer)=>{
  await genesis(world,o);const x=f(world);ok(await send(world,x,A,provision(x)),x,201,0);return x;
 };
 const activate=async(world,x,t=T)=>{
  ok(await route(world,x,A,act(x),t),x,202,1);
  ok(await route(world,x,B,act(x),t),x,202,2);
  ok(await route(world,x,C,act(x),t),x,200,3,"active");
 };
 const abortOp=x=>({kind:"abort",formationID:x.formationID,rosterCommitment:x.rosterCommitment});
 const ordinary="retirement-ordinary",ox=await make(ordinary,{...offer,maxLiveCircles:1});
 defer(await retire(ordinary,ox,T),"pending");
 await activate(ordinary,ox);
 // Even a long-idle, empty active Circle never retires.
 const activeTime=T+3*DAY;
 defer(await retire(ordinary,ox,activeTime),"active");
 assert.equal(phase(await inspect(ordinary),ox),"committed");
 const append={kind:"append",messageID:"m1."+activeTime+"."+nonce(20001),atHead:"0",payload:b64(Uint8Array.from([1,2,3]))};
 assert.equal((await route(ordinary,ox,A,append,activeTime)).status,201);
 const closedAt=activeTime+1,cutoff=closedAt+offer.retentionSeconds;
 assert.equal((await route(ordinary,ox,A,{kind:"leave"},closedAt)).status,200);
 defer(await retire(ordinary,ox,cutoff-1),"ordinary-access");
 const later=await route(ordinary,ox,B,{kind:"leave"},cutoff-1);
 assert.equal(later.status,200);assert.equal(later.departedAt,cutoff-1);
 const receiptEnd=later.receiptExpiresAt;
 defer(await retire(ordinary,ox,cutoff),"leave-receipt");
 assert.equal((await route(ordinary,ox,C,{kind:"head"},cutoff)).code,"cda.resource_not_found");
 assert.deepEqual(await route(ordinary,ox,B,{kind:"leave"},receiptEnd-1),later);
 const receiptProofEnd=receiptEnd-1+299;
 defer(await retire(ordinary,ox,receiptEnd),"nonce-window");
 const held=await stateOf(ordinary,ox,receiptEnd);assert.equal(held.messages.length,0);
 assert.equal(held.meta[0].retention_floor,"2");assert(held.nonces.some(n=>n.expires_at===receiptProofEnd));
 defer(await retire(ordinary,ox,receiptProofEnd),"nonce-window");
 assert.equal((await retire(ordinary,ox,receiptProofEnd+1)).kind,"retired");
 await released(ordinary,ox,receiptProofEnd+1);
 const oldDispatches=(await inspect(ordinary)).dispatches;
 assert.equal((await retire(ordinary,ox,receiptProofEnd+1)).kind,"retired");
 assert.equal((await inspect(ordinary)).dispatches,oldDispatches);
 const oldNow=receiptProofEnd+1;
 // The retired Circle is not found on either route family.
 assert.equal((await route(ordinary,ox,A,provision(ox),oldNow)).code,"cda.authentication_failed");
 assert.equal((await route(ordinary,ox,A,{kind:"head"},oldNow)).code,"cda.authentication_failed");
 // The OLD descriptor cannot be revived: its fixed formation window ended.
 assert.equal((await send(ordinary,ox,A,provision(ox),oldNow)).code,"cda.formation_expired");
 // Live capacity is freed; a reused FormationID with a fresh descriptor forms
 // an unrelated Circle under a FRESH Provider-assigned CircleID.
 const oldCircle=cid(ordinary,ox),oy=f("retirement-ordinary",oldNow);assert.equal(oy.formationID,ox.formationID);
 assigned.delete(key(ordinary,ox));
 ok(await send(ordinary,oy,A,provision(oy),oldNow),oy,201,0);
 const newCircle=cid(ordinary,oy);assert.notEqual(newCircle,oldCircle);
 assigned.set(key(ordinary,ox),oldCircle);await released(ordinary,ox,oldNow,1);
 assert.equal((await route(ordinary,ox,A,{kind:"head"},oldNow)).code,"cda.authentication_failed");
 assigned.set(key(ordinary,ox),newCircle);
 // A former member's stale activation carries the old R: conflict, not join.
 assert.equal((await route(ordinary,ox,A,act(ox),oldNow)).code,"cda.roster_commitment_conflict");
 const fresh=await stateOf(ordinary,oy,oldNow);assert.equal(fresh.meta[0].circle_id,newCircle);assert.equal(fresh.meta[0].head_sequence,"0");
 
 // A due pending formation expires without a request; terminal proof
 // through E+300 and individual nonce expiry remain separate clocks.
 const expiryLab="retirement-expiry",ex=await make(expiryLab);
 defer(await retire(expiryLab,ex,ex.expiresAt-1),"pending");
 defer(await retire(expiryLab,ex,ex.expiresAt),"formation-grace");
 assert.equal((await stateOf(expiryLab,ex,ex.expiresAt)).meta[0].formation_outcome,"expired");
 const latest=ex.expiresAt+300;
 assert.equal((await route(expiryLab,ex,A,act(ex),latest)).code,"cda.formation_expired");
 defer(await retire(expiryLab,ex,latest),"formation-grace");
 defer(await retire(expiryLab,ex,latest+299),"nonce-window");
 assert.equal((await retire(expiryLab,ex,latest+300)).kind,"retired");
 await released(expiryLab,ex,latest+300);

 // Aborted Circle receipt proof preserves the same E+300 inclusive grace.
 const abortLab="retirement-abort",ax=await make(abortLab);
 const aborted=await route(abortLab,ax,B,abortOp(ax),T);assert.equal(aborted.status,200);
 defer(await retire(abortLab,ax,ax.expiresAt+300),"formation-grace");
 assert.deepEqual(await route(abortLab,ax,B,abortOp(ax),ax.expiresAt+300),aborted);
 const ar=await retire(abortLab,ax,ax.expiresAt+599);defer(ar,"nonce-window");
 assert.equal((await retire(abortLab,ax,ax.expiresAt+600)).kind,"retired");
 await released(abortLab,ax,ax.expiresAt+600);

 // Native bounded maintenance across >128 actual messages and nonces.
 const batchLab="retirement-batch",bx=await make(batchLab,{...offer,maxRetainedMessages:300,dataRequestsPerMemberPerMinute:300,newAppendsPerMemberPerDay:300});
 await activate(batchLab,bx);
 for(let i=0;i<129;i++){
  const op={kind:"append",messageID:"m1."+T+"."+nonce(21000+i),atHead:String(i),payload:b64(Uint8Array.of(i))};
  assert.equal((await route(batchLab,bx,A,op,T)).status,201,"batch append "+i);
 }
 assert.equal((await route(batchLab,bx,A,{kind:"leave"},T+1)).status,200);
 const bt=T+1+offer.retentionSeconds;
 assert.equal((await stateOf(batchLab,bx,bt)).messages.length,129);
 // Real object restart drops the previously reconciled volatile suffix
 // marker. Retirement must now complete a bounded fresh audit.
 await driver.restart();
 defer(await retire(batchLab,bx,bt),"log-audit");
 assert.equal((await stateOf(batchLab,bx,bt)).messages.length,129);
 defer(await retire(batchLab,bx,bt),"payload-batch");
 assert.equal((await stateOf(batchLab,bx,bt)).messages.length,1);
 defer(await retire(batchLab,bx,bt),"nonce-batch");
 assert.equal((await stateOf(batchLab,bx,bt)).messages.length,0);
 assert.equal(phase(await inspect(batchLab),bx),"committed");
 assert.equal((await retire(batchLab,bx,bt)).kind,"retired");
 await released(batchLab,bx,bt);

 // Failure cuts: a sealed Circle cannot serve or bootstrap, yet its
 // exact current retirement seal can be observed on qualified restart.
 for(const fault of ["retire-circle-rollback","retire-circle-sync-loss","retire-ack-loss","retire-known-loss","retire-mismatched-ack","retire-release-rollback","retire-release-sync-loss","retire-lost-reply"]){
  const world="fault-"+fault,x=await make(world);
  assert.equal((await route(world,x,B,abortOp(x),T)).status,200);
  const now=x.expiresAt+301;
  const failed=await retire(world,x,now,{fault});
  assert.equal(failed.status,503,fault+": "+JSON.stringify(failed));
  const namespace=await inspect(world),local=await stateOf(world,x,now);
  const wasReleased=["retire-release-sync-loss","retire-lost-reply"].includes(fault);
  assert.equal(phase(namespace,x),wasReleased?undefined:"committed",fault);
  assert.equal(namespace.counts[0].live,wasReleased?0:1,fault);
  if(fault==="retire-circle-rollback"){
   assert.equal(local.meta[0].formation_outcome,"aborted");
   assert.equal(local.members.length,roster.length);
  }else{
   assert.equal(local.meta.length,0);assert(Object.values(local.privateCounts).every(n=>n===0),fault);
   assert.equal(local.registry[0].version,"cda-draft21-e04-c034-retired");
  }
  await driver.restart();
  if(!wasReleased&&fault!=="retire-circle-rollback"){
   assert.equal((await route(world,x,A,provision(x),now)).status,503,"no service from unacknowledged seal");
  }
  assert.equal((await retire(world,x,now)).kind,"retired",fault);
  await released(world,x,now);
  await driver.restart();
  assert.equal((await retire(world,x,now+1)).kind,"retired");
  await released(world,x,now+1);
 }
 // Race at the release cut cannot double-decrement.
 const raceLab="retirement-race",rx=await make(raceLab);assert.equal((await route(raceLab,rx,B,abortOp(rx),T)).status,200);
 const rt=rx.expiresAt+301;
 const concurrent=await Promise.all([retire(raceLab,rx,rt),retire(raceLab,rx,rt)]);
 assert(concurrent.some(r=>r.kind==="retired"));assert(concurrent.every(r=>["retired","retirement-deferred"].includes(r.kind)),JSON.stringify(concurrent));
 await released(raceLab,rx,rt);

 // Reserved ambiguity is not retirement authority, even after long delay.
 for(const fault of ["before-circle","after-circle"]){
  const world="retirement-reserved-"+fault;await genesis(world);const x=f(world);
  assert.equal((await send(world,x,A,provision(x),T,{fault})).status,503);
  await driver.restart();const prev=await inspect(world);assigned.set(key(world,x),recordOf(prev,x).circleID);
  defer(await retire(world,x,T+10*DAY),"uncertain-reservation");
  const next=await inspect(world);assert.equal(next.dispatches,prev.dispatches);assert.deepEqual(next.records,prev.records);assert.deepEqual(next.counts,prev.counts);
  assert.equal(phase(next,x),"reserved");
 }
 // Neither physical absence nor a forged marker over live rows is a seal.
 for(const fault of ["erase-circle-test-only","bad-seal-test-only"]){
  const world="retirement-corrupt-"+fault,x=await make(world);
  assert.equal((await route(world,x,B,abortOp(x),T)).status,200);
  await call(world,fault,{circleID:cid(world,x),now:x.expiresAt+301});
  assert.equal((await retire(world,x,x.expiresAt+301)).status,503);
  assert.equal(phase(await inspect(world),x),"committed");assert.equal((await inspect(world)).counts[0].live,1);
 }
 console.log(JSON.stringify({kind:"C03_4B2_COMMITTED_RETIREMENT_COMPLETE",witnessAreas:["pending-and-active-idle-no-retirement","ordinary-cutoff-and-earned-late-receipt","inclusive-nonce-expiry-independent-of-receipt","terminal-expiry-and-abort-E-plus-grace","bounded-129-payload-and-nonce-batches","atomic-logical-seal-no-live-private-rows","eight-retirement-fault-cuts-and-idempotent-restart","concurrent-release-no-double-decrement","live-capacity-release-record-deletion-fresh-CircleID-for-reused-FormationID","reserved-uncertainty-hold-no-dispatch","absent-and-corrupt-seal-fail-closed"],actualRetirement:"LOCAL_COMPONENT_ONLY",actualConformance:"NOT_RUN",actualPhysicalErasure:"NOT_RUN",actualOperationalClock:"NOT_RUN",actualReservedRelease:"NOT_RUN"}));

 console.log(JSON.stringify({kind:"C03_4AB1_NATIVE_NAMESPACE_FIRST_PROVISION_COMPLETE",witnessAreas:["unverified-invalid-first-provision-no-dispatch-or-allocation","exact-combined-initial-circle-proof-and-creator-lane","stored-key-only-existing-retry-and-full-activation","same-FormationID-and-live-ceiling-concurrency","live-only-ceiling-unbounded-sequential-releases-fresh-CircleIDs","CircleID-collision-redraw-and-broken-generator-fail-closed","reservation-rollback-no-charge","nine-reserved-fault-boundaries-no-reconstitution","lost-HTTP-success-and-known-loss-output-exact-retry","missing-genesis-no-auto-reset","immutable-origin-offer-and-clock-regression","known-execution-revocation","committed-record-missing-circle-fail-closed","bounded-restart-audit-and-count-drift","current-record-SQL-backstops","provider-assigned-CircleID-pinning"],actualConformance:"NOT_RUN",actualRawTLSIngress:"NOT_RUN",actualCloudflarePhysicalAllocation:"NOT_RUN",actualRetirement:"NOT_RUN",time:"SYNTHETIC_QUALIFIED_SAMPLE",runtime:"LOCAL_TWO_SQLITE_DO_BINDINGS"}));
}
