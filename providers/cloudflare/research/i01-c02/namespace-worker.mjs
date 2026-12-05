// Isolated workerd only. The public production Worker is NOT this entry.
// One native SQLite coordinator per lab world + separate SQLite Circle DOs.
// All controls (clock, fault, genesis, inspection) are test-only and cannot
// be reached by the production scaffold. No real trusted TLS claim.
import {NamespaceAdmission,initializeFreshNamespace} from "../../src/namespace-admission.mjs";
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
 constructor(ctx){this.ctx=ctx;}
 async fetch(request){
  const input=await request.json(),native=this.ctx.storage;
  const state={now:input.now,trustworthy:input.trustworthy??true,executionQualified:input.executionQualified??true};
  const clock=()=>state;
  if(input.op==="inspect"){
   if(!tables(native).length)return json({tables:0});
   return json({tables:tables(native).length,
    meta:rows(native,"SELECT circle_id,circle_state,formation_outcome,head_sequence,retention_floor,formation_issued_at,formation_expires_at,last_retention_second FROM circle_meta"),
    tombstones:rows(native,"SELECT circle_id FROM formation_tombstone"),
    members:rows(native,"SELECT member_id,initial_key_id,member_state FROM members ORDER BY member_id"),
    keys:rows(native,"SELECT member_id,key_id,key_state,length(public_key) AS bytes FROM member_authorization_keys ORDER BY member_id,key_id"),
    confirmations:rows(native,"SELECT member_id FROM formation_confirmations"),
    nonces:rows(native,"SELECT member_id,key_id,nonce,expires_at,consumed_at FROM request_nonces ORDER BY member_id,key_id,nonce"),
    windows:rows(native,"SELECT member_id,minute_bucket,data_count,control_count,day_bucket,new_appends FROM member_resource_windows ORDER BY member_id")});
  }
  if(input.op==="erase-test-only"){await native.deleteAll();return json({kind:"erased-test-only"});}
  const storage=sqlFault(native,q=>input.fault==="circle-rollback"&&q.startsWith("INSERT INTO request_nonces"),async()=>{
   if(input.fault==="circle-ack-loss")throw Error("injected Circle sync acknowledgment loss");
  });
  const store=new DeliveryStore(storage,clock,{circleID:input.circleID,offer:input.offer});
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
 constructor(ctx,env){this.ctx=ctx;this.env=env;this.store=null;this.dispatches=0;this.syncs=0;this.fault=null;this.current={};}
 async fetch(request){
  const input=await request.json(),native=this.ctx.storage;
  // A test world is a distinct isolated namespace and its own Circle name
  // domain. No production global directory or real origin configured.
  const clock=()=>this.current;
  this.current={now:input.now,trustworthy:input.trustworthy??true,executionQualified:input.executionQualified??true};
  const send=async(circleID,payload)=>{
   this.dispatches++;
   const stub=this.env.BOOT_CIRCLES.get(this.env.BOOT_CIRCLES.idFromName(input.lab+"/"+circleID));
   return (await stub.fetch("http://private-c03-4-circle.invalid/",{method:"POST",body:JSON.stringify({...payload,circleID,offer:input.offer,now:payload.now??this.current.now})})).json();
  };
  if(input.op==="genesis"){
   try{return json(await initializeFreshNamespace(native,input.offer,clock));}catch{return json(deny());}
  }
  if(input.op==="inspect"){
   const t=tables(native);
   return json({tables:t,dispatches:this.dispatches,
    counts:t.length?rows(native,"SELECT live_count AS live,lifetime_count AS lifetime,last_second AS watermark FROM namespace_meta"):[],
    custody:t.length?rows(native,"SELECT circle_id AS circleID,phase FROM circle_custody ORDER BY circle_id"):[],
    columns:t.length?rows(native,"PRAGMA table_info(circle_custody)").map(x=>x.name):[]});
  }
  if(input.op==="inspect-circle"||input.op==="erase-circle-test-only")return json(await send(input.circleID,{op:input.op==="inspect-circle"?"inspect":"erase-test-only"}));
  if(input.op==="fixture-retired"){
   // Only an isolated synthetic already-cleaned row; not a retirement API
   // and not evidence that any actual retirement conditions were met.
   native.transactionSync(()=>native.sql.exec("UPDATE circle_custody SET phase='retired' WHERE circle_id=? AND phase='committed'",input.circleID));
   this.store=null;return json({kind:"fixture-retired"});
  }
  if(input.op==="fixture-reserved"){
   native.transactionSync(()=>{for(const id of input.ids)native.sql.exec("INSERT INTO circle_custody(circle_id,phase) VALUES (?,'reserved')",id);});
   this.store=null;return json({kind:"fixture-reserved"});
  }
  if(input.op==="fixture-count-drift"){
   native.transactionSync(()=>native.sql.exec("UPDATE namespace_meta SET live_count=0 WHERE singleton=1"));
   this.store=null;return json({kind:"fixture-count-drift"});
  }
  if(input.op==="illegal-custody-change"){
   try{
    native.transactionSync(()=>{
     if(input.change==="delete")native.sql.exec("DELETE FROM circle_custody WHERE circle_id=?",input.circleID);
     else native.sql.exec("UPDATE circle_custody SET phase='reserved' WHERE circle_id=?",input.circleID);
    });
    return json({kind:"UNEXPECTED"});
   }catch{return json({kind:"backstop-denied"});}
  }
  // Fault hooks wrap real native SQL calls, throwing after the selected
  // write inside transactionSync. They do NOT fake the rollback engine.
  this.fault=input.fault??null;this.syncs=0;
  if(!this.store){
   const storage=sqlFault(native,q=>
    (this.fault==="reserve-rollback"&&q.startsWith("INSERT INTO circle_custody"))||
    (this.fault==="publish-rollback"&&q.startsWith("UPDATE circle_custody SET phase='committed'")),
    async()=>{
     const n=++this.syncs;
     if(this.fault==="reserve-sync-loss"&&n===1)throw Error("injected reservation sync acknowledgment loss");
     if(this.fault==="known-loss-before-output"&&n===2)this.store.revokeExecution();
    });
   this.store=new NamespaceAdmission(storage,input.offer,clock,async(circleID,envelope,offer)=>{
    if(this.fault==="before-circle")throw Error("injected failure before Circle dispatch");
    const result=await send(circleID,{op:"private-reserved",envelope:{...envelope,bodyBytes:[...envelope.bodyBytes]},
     now:this.fault==="deadline-before-circle"?this.current.now+301:this.current.now,
     fault:this.fault,offer});
    if(this.fault==="after-circle")throw Error("injected loss of private Circle acknowledgment");
    if(this.fault==="known-loss-before-publish")this.store.revokeExecution();
    if(this.fault==="mismatched-ack")return {...result,rosterCommitment:"wrong"};
    return result;
   });
  }
  // Input offers are fixed per test world. A requested alternate offer
  // must be checked by a fresh coordinator, never replace persisted pin.
  if(input.op==="open-other-offer"){
   return json(new NamespaceAdmission(native,input.alternateOffer,clock,()=>{throw Error("must not deliver");}).openExisting());
  }
  const opened=this.store.openExisting();
  if(opened.kind!=="namespace-open")return json(opened);
  if(input.op==="lookup")return json(this.store.lookup(input.circleID));
  if(input.op==="revoke"){this.store.revokeExecution();return json({kind:"revoked"});}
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
   const id=route.route.circleID;
   if(!id)return json(deny());
   const found=this.store.lookup(id);
   if(found.kind!=="namespace-custody")return json(found);
   if(found.phase!=="committed")return json(deny(401,"authentication_failed"));
   return json(await send(id,{op:"existing",raw:input.raw,trustworthy:this.current.trustworthy,executionQualified:this.current.executionQualified}));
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
