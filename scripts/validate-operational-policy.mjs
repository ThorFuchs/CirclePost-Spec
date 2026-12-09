import assert from "node:assert/strict";
import "./validate-operation-once.mjs";
import {scheduleMaintenance,createScheduler,noteOpportunity,beginPass,takeVisit,finishVisit,endPass,nativeResumeDecision,SCHEDULER_LIMITS} from "../protocol/conformance/operational-policy.mjs";
const id=n=>Buffer.alloc(16,n).toString("base64url");
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[105,130],clockTrusted:true,currentStateQualified:true}).at,105);
assert.deepEqual(scheduleMaintenance({now:110,lastCleanup:99,deadlines:[105],clockTrusted:true,currentStateQualified:true}),{kind:"due",at:110});
assert.equal(scheduleMaintenance({now:99,lastCleanup:100,deadlines:[],clockTrusted:true,currentStateQualified:true}).status,503);
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[],clockTrusted:true,currentStateQualified:false}).status,503);
assert.equal(scheduleMaintenance({now:100,lastCleanup:99,deadlines:[],clockTrusted:true,currentStateQualified:true}).at,86499);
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
console.log("PASS AC-04 retained scheduler/maintenance/native no-restore design witnesses; current-state and single-use operation model replaces obsolete tickets.");
console.log("NOT_RUN actual platform current-state/execution boundary, trusted clock, deployed alarms, device storage/backup and scheduling.");
