import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {cutDigest,admitCandidate,reconcileLog,releaseDecision,routeDecision} from "../protocol/conformance/backup-policy.mjs";
const fixture=JSON.parse(await readFile(new URL("../protocol/fixtures/backup-receipt-boundaries.json",import.meta.url),"utf8"));
assert.equal(fixture.status,"synthetic-design-contract-not-provider-qualification");
assert.equal(fixture.logicalRetentionSeconds,90*86400);assert.equal(fixture.physicalDeletionDeadline,null);
assert.equal(fixture.productionPITR,false);assert.equal(fixture.applicationManagedHistoricalBackups,false);
const T=1796200000,R=fixture.logicalRetentionSeconds,H=9007199254740993n;
const state={state:"closed",formationOutcome:"activated",head:String(H+1n),finalHead:String(H+1n),floor:String(H),closedAt:T+2,clock:T+2,
 formation:{deadline:T+86400,commitment:"synthetic"},confirmations:["A","B"],
 keys:[{member:"A",id:"a",state:"revoked"},{member:"B",id:"b-old",state:"retired"},{member:"B",id:"b-current",state:"active"}],
 rotations:[{id:"b-current",state:"confirmed"}],nonces:[{member:"A",id:"n",expiresAt:T+300}],
 windows:[{member:"B",minute:1,data:5,day:2,appends:8}],keyCounts:{A:1,B:2},
 leaveReceipts:[{member:"A",keyID:"a",closedAt:T+2,finalHead:String(H+1n),receiptExpiresAt:T+2+86400}],
 messages:[{sequence:String(H),storedAt:T,bytes:"00",messageID:"one"},{sequence:String(H+1n),storedAt:T+1,bytes:"01",messageID:"two"}],
 reservations:{live:["circle"],lifetime:["circle","retired-circle"]},pushSubscriptions:[],pendingDispatch:[]};
const authority={phase:"quarantined",independent:true,authenticated:true,namespaceLedgerCertain:true,noUnresolvedMutations:true,namespaceID:"namespace",circleID:"circle",fence:"9007199254740994",revision:"9007199254740999",cutDigest:cutDigest(state),lastObservedSecond:T+2,build:"build",configuration:"config"};
const session={namespaceID:"namespace",fence:authority.fence,exclusive:true,oldExecutionsFenced:true,clockTrusted:true,build:"build",configuration:"config"};
const cut={namespaceID:"namespace",circleID:"circle",revision:authority.revision,state};
const at=T+R,admission=admitCandidate(authority,session,cut,at);
assert.equal(admission.status,"candidate-only");
let denied=0;
const reject=(a=authority,s=session,c=cut,now=at)=>{assert.deepEqual(admitCandidate(a,s,c,now),{status:"quarantine",code:"cda.provider_unavailable"});denied++;};
for(const patch of [{phase:"serving"},{independent:false},{authenticated:false},{namespaceLedgerCertain:false},{noUnresolvedMutations:false},{cutDigest:"0".repeat(64)},{fence:"0"},{revision:"01"}])reject({...authority,...patch});
for(const patch of [{exclusive:false},{oldExecutionsFenced:false},{clockTrusted:false},{namespaceID:"other"},{fence:"9007199254740993"},{build:"old"},{configuration:"other"}])reject(authority,{...session,...patch});
for(const patch of [{namespaceID:"other"},{circleID:"other"},{revision:"9007199254740998"}])reject(authority,session,{...cut,...patch});
reject(authority,session,cut,T+1);reject(authority,session,cut,NaN);reject(authority,session,cut,Number.MAX_SAFE_INTEGER);
for(const mutate of [
 s=>s.state="active",s=>s.closedAt++,s=>s.finalHead="0",s=>s.head=String(H),s=>s.floor="1",
 s=>s.keys[0].state="active",s=>s.keys[1].state="active",s=>s.rotations.pop(),s=>s.nonces.pop(),
 s=>s.windows[0].data=0,s=>s.keyCounts.B=1,s=>s.leaveReceipts[0].receiptExpiresAt++,
 s=>s.messages.pop(),s=>s.messages[1].bytes="ff",s=>s.messages[0].storedAt++,s=>s.messages[1].messageID="different",
 s=>s.reservations.lifetime.pop(),s=>s.reservations.live.pop(),s=>s.confirmations.pop(),s=>s.formation.deadline++,
 s=>s.pushSubscriptions.push({id:"old"}),s=>s.clock--
]){
 const x=structuredClone(state);mutate(x);reject(authority,session,{...cut,state:x});
}
const before=reconcileLog(state,at-1);assert.equal(before.floor,String(H));assert.equal(before.messages.length,2);
const after=reconcileLog(state,at);assert.equal(after.floor,String(H+1n));assert.equal(after.head,state.head);assert.equal(after.finalHead,state.finalHead);assert.deepEqual(after.messages,[state.messages[1]]);
const empty=reconcileLog(state,at+1);assert.equal(empty.floor,String(H+2n));assert.equal(empty.messages.length,0);assert.equal(empty.closedAt,state.closedAt);
assert.deepEqual(after.keys,state.keys);assert.deepEqual(after.leaveReceipts,state.leaveReceipts);
const active={...state,state:"active",formationOutcome:"activated",finalHead:null,closedAt:null,pushSubscriptions:[{id:"old",generation:"old"}],pendingDispatch:[{id:"old"}]};
const cleaned=reconcileLog(active,at);assert.deepEqual(cleaned.pushSubscriptions,[]);assert.deepEqual(cleaned.pendingDispatch,[]);
for(const mutate of [s=>s.messages.pop(),s=>s.messages[1].sequence="1",s=>s.messages[1].storedAt=T-1,s=>s.messages[1].storedAt=at+1,s=>s.finalHead="0"]){
 const x=structuredClone(state);mutate(x);assert.throws(()=>reconcileLog(x,at));
}
assert.throws(()=>reconcileLog(state,T+1));
const release={namespaceID:authority.namespaceID,circleID:authority.circleID,fence:authority.fence,revision:"9007199254741000",cutDigest:cutDigest(after),lastObservedSecond:at,oldExecutionsFenced:true,allProfileCleanupVerified:true,reservationVerified:true,newAuthorityCommitDurable:true};
assert.equal(releaseDecision(authority,session,admission,after,release).status,"release-model");
let releaseDenied=0;
for(const patch of [{oldExecutionsFenced:false},{allProfileCleanupVerified:false},{reservationVerified:false},{newAuthorityCommitDurable:false},{revision:authority.revision},{cutDigest:authority.cutDigest},{lastObservedSecond:T},{circleID:"other"},{fence:"9007199254740995"}]){
 assert.equal(releaseDecision(authority,session,admission,after,{...release,...patch}).status,"quarantine");releaseDenied++;
}
assert.equal(releaseDecision({...authority,fence:"9007199254740995"},session,admission,after,release).status,"quarantine");releaseDenied++;
const gate={namespaceLedgerCertain:true,phase:"serving",currentFence:authority.fence,requestFence:authority.fence};
for(const op of ["provision","activate","head","fetch","append","leave","receipt-retry","rotation","push","alarm"]){
 assert.equal(routeDecision(gate,op).status,"defer-to-normal-policy");
 for(const bad of [{phase:"quarantined"},{namespaceLedgerCertain:false},{requestFence:"9007199254740993"}]){
    assert.deepEqual(routeDecision({...gate,...bad},op),{status:503,code:"cda.provider_unavailable",maySelectSnapshot:false,mayMutate:false,mayDispatch:false});
 }
}
console.log("PASS CDA-BR-001 synthetic policy: "+denied+" admission denials, "+releaseDenied+" release denials, exact >2^53 fence/revision/sequence, original expiry, prefix cleanup, Push reset, 30 quarantined/stale-route denials; no authority promotion.");
console.log("NOT_RUN independent durable authority, distributed fencing, actual recovery, production PITR/permissions, physical deletion and platform qualification.");
