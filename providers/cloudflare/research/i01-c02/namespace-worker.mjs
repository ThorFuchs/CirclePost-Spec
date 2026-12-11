// Isolated workerd only. The public production Worker is NOT this entry.
// One native SQLite coordinator per lab world + separate SQLite Circle DOs.
// All controls (clock, fault, genesis, inspection) are test-only and cannot
// be reached by the production scaffold. No real trusted TLS claim.
import {NamespaceAdmission,initializeFreshNamespace,generateCircleID} from "../../src/namespace-admission.mjs";
import {DeliveryStore} from "../../src/delivery-store.mjs";
import {classifyRawTarget} from "../../src/http-auth.mjs";
const json=v=>Response.json(v);
const deny=(status=503,code="provider_unavailable")=>({status,code:"cda."+code,kind:"denied"});
const decode=s=>Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")+"=".repeat((4-s.length%4)%4)),c=>c.charCodeAt(0));
function raw(wire){
 const b=wire.body===null?null:decode(wire.body);
 return {...wire,body:b===null?null:new ReadableStream({start(c){c.enqueue(b);c.close();}})};
}
const rows=(s,q,...a)=>s.sql.exec(q,...a).toArray();
const tables=s=>rows(s,"SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").map(x=>x.name);
async function unpack(response){const body=await response.json();return {status:response.status,...body,wireHeaders:Object.fromEntries(response.headers)};}
const sqlFault=(native,match,onSync=async()=>{})=>({
 sql:{exec(q,...args){const result=native.sql.exec(q,...args);if(match(q))throw Error("injected late native transaction failure");return result;}},
 transactionSync:fn=>native.transactionSync(fn),
 async sync(){await native.sync();await onSync();}
});
export class ProvisionCircleTestObject {
 constructor(ctx){this.ctx=ctx;this.store=null;this.current={};this.fault=null;}
 async fetch(request){
  const input=await request.json(),native=this.ctx.storage;
  const state={now:input.now,trustworthy:input.trustworthy??true,executionQualified:input.executionQualified??true};
  const clock=()=>state;
  if(input.op==="inspect"){
   if(!tables(native).length)return json({tables:0});
   return json({tables:tables(native).length,
    registry:rows(native,"SELECT version FROM cda_schema_migrations"),
    messages:rows(native,"SELECT sequence,stored_at,length(payload) AS bytes FROM messages ORDER BY length(sequence),sequence"),
    privateCounts:Object.fromEntries(["messages","request_nonces","push_subscriptions","leave_receipts","formation_confirmations","authorization_key_rotations","member_resource_windows","member_authorization_keys","members","circle_meta"].map(t=>[t,rows(native,"SELECT count(*) AS n FROM "+t)[0].n])),
    meta:rows(native,"SELECT circle_id,circle_state,formation_outcome,head_sequence,retention_floor,formation_issued_at,formation_expires_at,last_retention_second FROM circle_meta"),
    // Draft.21 (CDA-E04): no tombstone; immutable Provider-assigned identity.
    identity:rows(native,"SELECT circle_id,formation_id FROM circle_meta"),
    members:rows(native,"SELECT member_id,initial_key_id,member_state FROM members ORDER BY member_id"),
    keys:rows(native,"SELECT member_id,key_id,key_state,length(public_key) AS bytes FROM member_authorization_keys ORDER BY member_id,key_id"),
    confirmations:rows(native,"SELECT member_id FROM formation_confirmations"),
    nonces:rows(native,"SELECT member_id,key_id,nonce,expires_at,consumed_at FROM request_nonces ORDER BY member_id,key_id,nonce"),
    windows:rows(native,"SELECT member_id,minute_bucket,data_count,control_count,day_bucket,new_appends FROM member_resource_windows ORDER BY member_id")});
  }
  if(input.op==="erase-test-only"){await native.deleteAll();this.store=null;return json({kind:"erased-test-only"});}
  if(input.op==="bad-seal-test-only"){
   native.sql.exec("UPDATE cda_schema_migrations SET version='cda-draft21-e04-c034-retired'");
   this.store=null;return json({kind:"bad-seal-test-only"});
  }
  // One DeliveryStore per native Circle execution, shared by ordinary and
  // maintenance paths. Reset only on actual object restart or deliberate
  // isolated corruption fixture. No per-request audit/grant state reset.
  this.current=state;this.fault=input.fault??null;
  if(!this.store){
   const storage=sqlFault(native,q=>
    (this.fault==="circle-rollback"&&q.startsWith("INSERT INTO request_nonces"))||
    (this.fault==="retire-circle-rollback"&&q.startsWith("UPDATE cda_schema_migrations SET version=")),async()=>{
    if(this.fault==="circle-ack-loss")throw Error("injected Circle sync acknowledgment loss");
    if(this.fault==="retire-circle-sync-loss")throw Error("injected post-seal sync acknowledgment loss");
   });
   // Namespace-supplied scope: Provider-assigned CircleID and its FormationID.
   this.store=new DeliveryStore(storage,()=>this.current,{circleID:input.circleID,formationID:input.formationID,offer:input.offer});
  }
  const store=this.store;
  if(input.op==="private-retire")return json(await store.retireCommittedCircle());
  if(input.op==="private-reserved"){
   // Only the coordinator test object's private delivery closure calls
   // this binding. No ordinary public test Worker route to this method.
   return json(await store.commitReservedFirstProvision({...input.envelope,bodyBytes:Uint8Array.from(input.envelope.bodyBytes)}));
  }
  if(input.op==="existing"){
   try{await store.openExisting();}catch{return json(deny());}
   return json(await unpack(await store.handleExistingRequest(raw(input.raw))));
  }
  return json(deny());
 }
}
export class NamespaceTestObject {
 constructor(ctx,env){this.ctx=ctx;this.env=env;this.store=null;this.dispatches=0;this.syncs=0;this.fault=null;this.current={};this.nextIDs=[];}
 async fetch(request){
  const input=await request.json(),native=this.ctx.storage;
  // A test world is a distinct isolated namespace and its own Circle name
  // domain. No production global directory or real origin configured.
  const clock=()=>this.current;
  this.current={now:input.now,trustworthy:input.trustworthy??true,executionQualified:input.executionQualified??true};
  // Private binding to the Circle object named by the Provider-assigned
  // CircleID; the namespace supplies both IDs as the internal scope.
  const send=async(target,payload)=>{
   this.dispatches++;
   const stub=this.env.BOOT_CIRCLES.get(this.env.BOOT_CIRCLES.idFromName(input.lab+"/"+target.circleID));
   return (await stub.fetch("http://private-c03-4-circle.invalid/",{method:"POST",body:JSON.stringify({...payload,circleID:target.circleID,formationID:target.formationID,offer:input.offer,now:payload.now??this.current.now})})).json();
  };
  const inspectOnly=async(circleID,op)=>{
   const stub=this.env.BOOT_CIRCLES.get(this.env.BOOT_CIRCLES.idFromName(input.lab+"/"+circleID));
   return (await stub.fetch("http://private-c03-4-circle.invalid/",{method:"POST",body:JSON.stringify({op,circleID,offer:input.offer,now:this.current.now})})).json();
  };
  if(input.op==="genesis"){
   try{return json(await initializeFreshNamespace(native,input.offer,clock));}catch{return json(deny());}
  }
  if(input.op==="inspect"){
   const t=tables(native);
   return json({tables:t,dispatches:this.dispatches,
    counts:t.length?rows(native,"SELECT live_count AS live,last_second AS watermark FROM namespace_meta"):[],
    records:t.length?rows(native,"SELECT formation_id AS formationID,circle_id AS circleID,phase FROM circle_records ORDER BY formation_id"):[],
    columns:t.length?rows(native,"PRAGMA table_info(circle_records)").map(x=>x.name):[]});
  }
  if(input.op==="inspect-circle"||input.op==="erase-circle-test-only"||input.op==="bad-seal-test-only")return json(await inspectOnly(input.circleID,input.op==="inspect-circle"?"inspect":input.op==="erase-circle-test-only"?"erase-test-only":"bad-seal-test-only"));
  if(input.op==="fixture-released"){
   // Only an isolated synthetic namespace release of a committed record;
   // not a retirement API and not evidence of any retirement condition.
   native.transactionSync(()=>native.sql.exec("DELETE FROM circle_records WHERE circle_id=? AND phase='committed'",input.circleID));
   this.store=null;return json({kind:"fixture-released"});
  }
  if(input.op==="fixture-reserved"){
   native.transactionSync(()=>{for(const r of input.records)native.sql.exec("INSERT INTO circle_records(formation_id,circle_id,phase) VALUES (?,?,'reserved')",r.formationID,r.circleID);});
   this.store=null;return json({kind:"fixture-reserved"});
  }
  if(input.op==="fixture-next-circle-ids"){
   // Test-only generator queue to force CSPRNG collisions deterministically.
   this.nextIDs.push(...input.ids);return json({kind:"fixture-next-circle-ids"});
  }
  if(input.op==="fixture-count-drift"){
   native.transactionSync(()=>native.sql.exec("UPDATE namespace_meta SET live_count=0 WHERE singleton=1"));
   this.store=null;return json({kind:"fixture-count-drift"});
  }
  if(input.op==="illegal-custody-change"){
   try{
    native.transactionSync(()=>{
     if(input.change==="delete-reserved")native.sql.exec("DELETE FROM circle_records WHERE circle_id=?",input.circleID);
     else if(input.change==="reset")native.sql.exec("UPDATE circle_records SET phase='reserved' WHERE circle_id=?",input.circleID);
     else if(input.change==="rebind-circle")native.sql.exec("UPDATE circle_records SET circle_id=? WHERE circle_id=?",input.otherID,input.circleID);
     else if(input.change==="rebind-formation")native.sql.exec("UPDATE circle_records SET formation_id=? WHERE circle_id=?",input.otherID,input.circleID);
     else if(input.change==="insert-committed")native.sql.exec("INSERT INTO circle_records(formation_id,circle_id,phase) VALUES (?,?,'committed')",input.otherID,input.circleID);
     else if(input.change==="duplicate-circle")native.sql.exec("INSERT INTO circle_records(formation_id,circle_id,phase) VALUES (?,?,'reserved')",input.otherID,input.circleID);
     else if(input.change==="exceed-live")native.sql.exec("UPDATE namespace_meta SET live_count=max_live+1 WHERE singleton=1");
     else throw Error("unknown illegal change");
    });
    return json({kind:"UNEXPECTED"});
   }catch{return json({kind:"backstop-denied"});}
  }
  // Fault hooks wrap real native SQL calls, throwing after the selected
  // write inside transactionSync. They do NOT fake the rollback engine.
  this.fault=input.fault??null;this.syncs=0;
  if(!this.store){
   const storage=sqlFault(native,q=>
    (this.fault==="reserve-rollback"&&q.startsWith("INSERT INTO circle_records"))||
    (this.fault==="publish-rollback"&&q.startsWith("UPDATE circle_records SET phase='committed'"))||
    (this.fault==="retire-release-rollback"&&q.startsWith("DELETE FROM circle_records")),
    async()=>{
     const n=++this.syncs;
     if(this.fault==="reserve-sync-loss"&&n===1)throw Error("injected reservation sync acknowledgment loss");
     if(this.fault==="known-loss-before-output"&&n===2)this.store.revokeExecution();
     if(this.fault==="retire-release-sync-loss"&&n===1)throw Error("injected release sync acknowledgment loss");
    });
   this.store=new NamespaceAdmission(storage,input.offer,clock,async(target,envelope,offer)=>{
    if(this.fault==="before-circle")throw Error("injected failure before Circle dispatch");
    const result=await send(target,{op:"private-reserved",envelope:{...envelope,bodyBytes:[...envelope.bodyBytes]},
     now:this.fault==="deadline-before-circle"?this.current.now+301:this.current.now,
     fault:this.fault,offer});
    if(this.fault==="after-circle")throw Error("injected loss of private Circle acknowledgment");
    if(this.fault==="known-loss-before-publish")this.store.revokeExecution();
    if(this.fault==="mismatched-ack")return {...result,rosterCommitment:"wrong"};
    return result;
   },async(target,offer)=>{
    const result=await send(target,{op:"private-retire",now:this.current.now,fault:this.fault,offer,trustworthy:this.current.trustworthy,executionQualified:this.current.executionQualified});
    if(this.fault==="retire-ack-loss")throw Error("injected private retirement acknowledgment loss");
    if(this.fault==="retire-known-loss")this.store.revokeExecution();
    if(this.fault==="retire-mismatched-ack")return {...result,circleID:"wrong"};
    return result;
   },()=>this.nextIDs.length?this.nextIDs.shift():generateCircleID());
  }
  // Input offers are fixed per test world. A requested alternate offer
  // must be checked by a fresh coordinator, never replace persisted pin.
  if(input.op==="open-other-offer"){
   return json(new NamespaceAdmission(native,input.alternateOffer,clock,()=>{throw Error("must not deliver");}).openExisting());
  }
  const opened=this.store.openExisting();
  if(opened.kind!=="namespace-open")return json(opened);
  if(input.op==="lookup")return json(this.store.lookupCircle(input.circleID));
  if(input.op==="lookup-formation")return json(this.store.lookupFormation(input.formationID));
  if(input.op==="revoke"){this.store.revokeExecution();return json({kind:"revoked"});}
  if(input.op==="retire"){
   const result=await this.store.retire(input.circleID);
   if(input.fault==="retire-lost-reply"&&result.kind==="retired")return json(deny());
   return json(result);
  }
  if(input.op==="new"){
   const result=await this.store.provision(raw(input.raw));
   // Lost HTTP reply simulation only after the actual durable protocol.
   if(input.fault==="lost-http-success"&&result.status===201)return json(deny());
   return json(result);
  }
  if(input.op==="existing"){
   // Internal test router; not a qualified first ingress adapter. No
   // target ID lookup or Circle dispatch for unassigned/malformed target.
   const route=classifyRawTarget(input.raw.method,input.raw.rawTarget);
   if(route.kind!=="route")return json(route);
   // Formation routes resolve FormationID -> CircleID; all other routes
   // need an existing Provider-assigned CircleID. Absent/retired is generic.
   const r=route.route,found=r.formationID!==undefined?this.store.lookupFormation(r.formationID):r.circleID!==undefined?this.store.lookupCircle(r.circleID):null;
   if(!found)return json(deny());
   if(found.kind!=="namespace-formation"&&found.kind!=="namespace-circle")return json(found);
   if(found.phase!=="committed")return json(deny(401,"authentication_failed"));
   return json(await send({circleID:found.circleID,formationID:found.formationID},{op:"existing",raw:input.raw,trustworthy:this.current.trustworthy,executionQualified:this.current.executionQualified}));
  }
  return json(deny());
 }
}
export default {
 async fetch(request,env){
  const input=await request.clone().json();
  // Only test driver calls this Worker. Even here, arbitrary Circle IDs do
  // not directly invoke the private reserved-bootstrap binding.
  const stub=env.NAMESPACES.get(env.NAMESPACES.idFromName(input.lab));
  return stub.fetch("http://private-c03-4-namespace.invalid/",request);
 }
};
