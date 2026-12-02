import assert from "node:assert/strict";
import {acquire,localAdmission,finalize,quarantine,publicationPermit,mayResumeAfterRestart,scheduleMaintenance,createScheduler,noteOpportunity,beginPass,takeVisit,finishVisit,endPass,nativeResumeDecision,SCHEDULER_LIMITS} from "../protocol/conformance/operational-policy.mjs";
const id=n=>Buffer.alloc(16,n).toString("base64url"),cut=n=>n.repeat(64),scope=id(1),execution=id(2);
const a={scope,fence:"9007199254740993",revision:"9007199254740995",cut:cut("a"),build:"build",config:"cfg",phase:"idle",ticket:null};
const c={...a,execution,independentAuthority:true,executionGate:true,namespaceCertain:true,clockTrusted:true,currentExecution:true};
const x=acquire(a,c,id(3),"proof");
assert.equal(x.kind,"acquired");assert.equal(a.phase,"idle");
assert.equal(acquire(x.authority,c,id(4),"operation").status,503);
assert.equal(localAdmission(x.authority,x.grant,c).kind,"defer-to-serialized-local-transaction");
assert.equal(localAdmission(x.authority,x.grant,{...c,ticketAlreadyCommitted:true}).status,503);
let negatives=0;
for(const patch of [{independentAuthority:false},{executionGate:false},{namespaceCertain:false},{clockTrusted:false},{currentExecution:false},{scope:id(8)},{fence:"9007199254740992"},{revision:"9007199254740994"},{cut:cut("b")},{build:"old"},{config:"old"}]){
 assert.equal(acquire(a,{...c,...patch},id(3),"proof").status,503);negatives++;
}
for(const op of ["proof","operation","snapshot","maintenance","provision","retire","push-admit","push-result"])assert.equal(acquire(a,c,id(3),op).kind,"acquired");
assert.equal(acquire(a,c,id(3),"unassigned").status,503);
assert(!mayResumeAfterRestart(x.authority,c));assert(!mayResumeAfterRestart(quarantine(x.authority),c));
const w={durable:true,complete:true,scope,ticket:x.grant.id,execution,fence:a.fence,revision:a.revision,preCut:a.cut,postCut:cut("b")};
for(const patch of [{durable:false},{complete:false},{ticket:id(4)},{execution:id(4)},{scope:id(8)},{fence:"1"},{revision:"1"},{preCut:cut("c")},{postCut:"bad"}]){
 assert.equal(finalize(x.authority,x.grant,c,{...w,...patch}).status,503);negatives++;
}
assert.equal(finalize(quarantine(x.authority),x.grant,c,w).status,503);
assert.equal(finalize(x.authority,{...x.grant,id:id(4)},c,w).status,503);
const y=finalize(x.authority,x.grant,c,w);
assert.equal(y.kind,"finalized");assert.equal(y.authority.revision,"9007199254740996");assert.equal(y.authority.cut,cut("b"));
const lost=finalize(x.authority,x.grant,c,w);assert(!publicationPermit(lost,false,execution,true)());assert(!publicationPermit(lost,true,execution,true)());
const revoked=finalize(x.authority,x.grant,c,w);assert(!publicationPermit(revoked,true,execution,false)());
assert(!publicationPermit(structuredClone(y),true,execution,true)());
const permit=publicationPermit(y,true,execution,true);assert(permit());assert(!permit());assert(!publicationPermit(y,true,execution,true)());
assert(!mayResumeAfterRestart(y.authority,c)); // stale local pre-cut
const current={...c,...y.authority,execution:id(4)};assert(mayResumeAfterRestart(y.authority,current));
assert.equal(finalize(y.authority,x.grant,c,w).status,503);assert.equal(localAdmission(y.authority,x.grant,c).status,503);
assert.equal(acquire(y.authority,c,id(5),"operation").status,503);
const z=acquire(y.authority,current,id(5),"operation");assert.equal(z.kind,"acquired");
assert(!mayResumeAfterRestart(z.authority,current)); // no timeout takeover
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[105,130],clockTrusted:true,authorityCurrent:true}).at,105);
assert.deepEqual(scheduleMaintenance({now:110,lastCleanup:99,deadlines:[105],clockTrusted:true,authorityCurrent:true}),{kind:"due",at:110});
assert.equal(scheduleMaintenance({now:99,lastCleanup:100,deadlines:[],clockTrusted:true,authorityCurrent:true}).status,503);
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[],clockTrusted:true,authorityCurrent:false}).status,503);
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[],clockTrusted:true,authorityCurrent:true}).at,86499);
assert.deepEqual(SCHEDULER_LIMITS,{visits:4,pages:4,milliseconds:20000});
let s=noteOpportunity(createScheduler()),circles=Array.from({length:9},(_,i)=>id(i+10));
s=beginPass(s,circles,1000,30000);assert.equal(s.active.deadline,21000);
assert.equal(beginPass(s,circles,1000,30000),null);
let visited=[];
for(let pass=0;pass<3;pass++){
 if(pass)s=beginPass(s,circles,1000+pass*100,30000);
 for(let i=0;i<4;i++){const v=takeVisit(s,1000+pass*100);if(!v)break;visited.push(v.circle);assert(v.maxPages>0);s=finishVisit(v.scheduler,v.circle,1,false);}
 assert.equal(takeVisit(s,999999),null);
 s=endPass(s);
}
assert.deepEqual(visited,circles);assert.equal(beginPass(s,circles,2000,30000),null);
s=beginPass(noteOpportunity(s),circles,2000,500);assert.equal(s.active.deadline,2500);
const first=takeVisit(s,2000);s=noteOpportunity(first.scheduler);assert.equal(beginPass(s,circles,2001,500),null);
assert.throws(()=>finishVisit(s,first.circle,5,false));
s=finishVisit(s,first.circle,4,true);assert.equal(takeVisit(s,2001),null);s=endPass(s);assert(s.dirty);
s=beginPass(s,circles,3000,500);const interrupted=takeVisit(s,3000);assert(interrupted);s=endPass(interrupted.scheduler);assert(s.dirty);
const native={historyAvailable:true,liveStateAvailable:true,installationMatches:true,continuityProven:true,singleWriter:true,restoredInstallation:false,protectedStorageUnlocked:true};
assert.equal(nativeResumeDecision(native).kind,"defer-to-normal-sync");
for(const patch of [{liveStateAvailable:false},{installationMatches:false},{continuityProven:false},{singleWriter:false},{restoredInstallation:true}]){
 assert.deepEqual(nativeResumeDecision({...native,...patch}),{kind:"new-circle-required",preserveHistory:true,maySend:false});
}
assert.equal(nativeResumeDecision({...native,protectedStorageUnlocked:false}).kind,"defer");
console.log("PASS AC-04 operational policy: "+negatives+" continuity denial variations, one outstanding ticket, exact cut and revision, lost acknowledgement, stale grant, one-shot volatile publication, quarantine, maintenance deadlines, bounded scheduler/sweep/interruption and native no-restore policy.");
console.log("NOT_RUN actual independent authority/fence, trusted clock, deployed alarms, device storage/backup and scheduling.");
