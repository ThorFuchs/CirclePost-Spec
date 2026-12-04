import assert from "node:assert/strict";
import {requestFlow} from "../protocol/conformance/incident-policy.mjs";
const spent=new Set();let qualified=true;
const commitProof=r=>{if(spent.has(r.proof))return false;spent.add(r.proof);return true;};
const current=()=>qualified;
const flow=requestFlow("live",commitProof,current);
const req={scope:"circle",execution:"live",proof:"one",operation:"operation",requestBinding:"immutable bytes/id/predecessor"};
let x=flow.admit(req);assert(x);
assert.equal(flow.admit(req),null);
assert(!flow.beginOperation({},req));assert(!flow.beginOperation(structuredClone(x),req));
assert(flow.beginOperation(x,req));assert(!flow.beginOperation(x,req));
assert(!flow.publish(x)); // before durable commit
assert(flow.finishOperation(x,{qualified:true,durable:true}));assert(!flow.finishOperation(x,{qualified:true,durable:true}));
assert(flow.publish(x));assert(!flow.publish(x));
let next={...req,proof:"two"};x=flow.admit(next);assert(x);assert(!flow.beginOperation(x,{...next,operation:"snapshot"}));assert(!flow.beginOperation(x,next));assert(spent.has(next.proof));
next={...req,proof:"three"};x=flow.admit(next);assert(flow.beginOperation(x,next));assert(!flow.finishOperation(x,{qualified:true,durable:false}));assert(!flow.publish(x));assert.equal(flow.admit(next),null);
next={...req,proof:"four"};x=flow.admit(next);assert(flow.beginOperation(x,next));assert(flow.finishOperation(x,{qualified:true,durable:true}));flow.abandon(x);assert(!flow.publish(x));
const restarted=requestFlow("fresh",commitProof,current);assert(!restarted.beginOperation(x,next));assert(!restarted.publish(x));assert.equal(restarted.admit(next),null);
assert.equal(restarted.admit({...req,proof:"wrong-lifetime"}),null);assert(!spent.has("wrong-lifetime"));
next={...req,proof:"five",execution:"fresh"};x=restarted.admit(next);assert(restarted.beginOperation(x,next));assert(restarted.finishOperation(x,{qualified:true,durable:true}));qualified=false;assert(!restarted.publish(x));qualified=true;assert(!restarted.publish(x));
assert.equal(restarted.admit({...next,proof:"revoked-lifetime"}),null);assert(!spent.has("revoked-lifetime"));
const snapshotFlow=requestFlow("snapshot-execution",commitProof,current);
next={...req,proof:"six",execution:"snapshot-execution",operation:"snapshot"};x=snapshotFlow.admit(next);assert(snapshotFlow.beginOperation(x,next));assert(!snapshotFlow.finishOperation(x,{qualified:true,durable:true}));assert(!snapshotFlow.publish(x));
next={...next,proof:"seven"};x=snapshotFlow.admit(next);assert(snapshotFlow.beginOperation(x,next));assert(snapshotFlow.finishOperation(x,{qualified:true,snapshotSelected:true}));assert(snapshotFlow.publish(x));assert(!snapshotFlow.publish(x));
next={...req,proof:"eight"};x=flow.admit(next);qualified=false;assert(!flow.beginOperation(x,next));qualified=true;assert(!flow.beginOperation(x,next));assert.equal(flow.admit(next),null);
const unqualified=requestFlow("unqualified",commitProof,current);
qualified=false;assert.equal(unqualified.admit({...req,execution:"unqualified",proof:"nine"}),null);assert(!spent.has("nine"));
qualified=true;assert.equal(unqualified.admit({...req,execution:"unqualified",proof:"nine"}),null);
console.log("PASS B3 one-use volatile execution witness: exact admission, duplicate and cloned capability, wrong binding, rollback, abandoned reply, restart, stale output, read snapshot, fresh proof. Synthetic durable admission adapter, not production enforcement.");

// R1: loss/requalification between calls, including a cut that never sees
// the false boolean. The synthetic lifecycle must revoke before requalifying.
let cutPairs=0;
for(const loss of ["incident","clock","deployment"]){
 for(const cut of ["before-begin","before-finish","before-publish"]){
  const oldID=loss+"/"+cut+"/old",newID=loss+"/"+cut+"/new";
  const old=requestFlow(oldID,commitProof,current);
  const oldReq={...req,execution:oldID,proof:oldID};
  const token=old.admit(oldReq);assert(token);
  const interrupt=()=>{qualified=false;old.revoke();old.revoke();qualified=true;};
  if(cut==="before-begin"){
   interrupt();assert(!old.beginOperation(token,oldReq));
  }else{
   assert(old.beginOperation(token,oldReq));
   if(cut==="before-finish"){
    interrupt();assert(!old.finishOperation(token,{qualified:true,durable:true}));
   }else{
    assert(old.finishOperation(token,{qualified:true,durable:true}));
    interrupt();
   }
  }
  assert(!old.publish(token));assert(!old.beginOperation(token,oldReq));
  assert(!old.finishOperation(token,{qualified:true,durable:true}));
  assert(spent.has(oldReq.proof));
  assert.equal(old.admit({...oldReq,proof:oldID+"/unused"}),null);
  assert(!spent.has(oldID+"/unused"));
  const fresh=requestFlow(newID,commitProof,current);
  assert(!fresh.publish(token));assert(!fresh.beginOperation(token,oldReq));
  assert.equal(fresh.admit({...oldReq,proof:oldID+"/wrong"}),null);
  assert.equal(fresh.admit({...oldReq,execution:newID}),null);
  const retry={...oldReq,execution:newID,proof:newID};
  const t=fresh.admit(retry);assert(t);assert(fresh.beginOperation(t,retry));
  assert(fresh.finishOperation(t,{qualified:true,durable:true}));assert(fresh.publish(t));
  assert(!fresh.publish(t));cutPairs++;
 }
}
// Even if proof admission itself commits then loses qualification, no grant
// escapes; it cannot be recreated from the spent proof.
let during;
during=requestFlow("during-proof",r=>{const ok=commitProof(r);during.revoke();return ok;},current);
const duringReq={...req,execution:"during-proof",proof:"during-proof"};
assert.equal(during.admit(duringReq),null);assert(spent.has(duringReq.proof));
// Already authorized output is not recalled; revocation forbids NEW output.
const inFlight=requestFlow("in-flight",commitProof,current);
const flightReq={...req,execution:"in-flight",proof:"in-flight",operation:"snapshot"};
const flight=inFlight.admit(flightReq);assert(flight);assert(inFlight.beginOperation(flight,flightReq));
assert(inFlight.finishOperation(flight,{qualified:true,snapshotSelected:true}));assert(inFlight.publish(flight));
inFlight.revoke();assert(!inFlight.publish(flight));
console.log("PASS B4-F01: "+cutPairs+" interruption-cut pairs (old denied / fresh exact binding authorized), observed loss, proof-cut loss, already authorized snapshot distinction. Synthetic revocation input; no actual runtime fencing qualification.");
