import {DeliveryStore} from "../../src/delivery-store.mjs";

function decode(value) {
 const padded=value.replace(/-/g,"+").replace(/_/g,"/")+"=".repeat((4-value.length%4)%4);
 const binary=atob(padded);return Uint8Array.from(binary,c=>c.charCodeAt(0));
}
function encode(value) {
 let binary="";for(const b of value)binary+=String.fromCharCode(b);
 return btoa(binary).replace(/=/g,"").replace(/\+/g,"-").replace(/\//g,"_");
}
const json=(value,status=200)=>Response.json(value,{status});
export class DeliveryStoreTestObject {
 constructor(ctx) {
  this.ctx=ctx;this.now=0;this.trustworthy=true;this.executionQualified=true;
  this.store=null;
  this.grants=new Map();
  this.ready=null;
 }
 async fetch(request) {
  const input=await request.json();
  this.now=input.now??this.now;
  this.trustworthy=input.trustworthy??true;
  this.executionQualified=input.executionQualified??true;
  const sql=this.ctx.storage.sql;
  try {
   if(!this.ready) {
    this.store=new DeliveryStore(this.ctx.storage,()=>({now:this.now,trustworthy:this.trustworthy,executionQualified:this.executionQualified}),input.scope);
    this.ready=this.ctx.blockConcurrencyWhile(async()=>this.store.initialize());
   }
   await this.ready;
   if(input.op==="seed") {
    this.ctx.storage.transactionSync(()=>{
     const f=input.formation,o=input.offer;
     if(sql.exec("SELECT 1 FROM circle_meta WHERE singleton=1").toArray().length)throw Error("already seeded");
     sql.exec("INSERT INTO circle_meta("+
       "singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,"+
       "retention_seconds,max_retained_messages,max_retained_payload_bytes,"+
       "data_requests_per_member_per_minute,control_requests_per_member_per_minute,"+
       "new_appends_per_member_per_day,max_live_circles,max_lifetime_circle_ids,"+
       "creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,"+
       "formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at"+
       ") VALUES(1,'active',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'activated',?,?,?,?)",
      f.circleID,f.formationID,f.formationProfile,o.origin,o.retentionSeconds,o.maxRetainedMessages,
      o.maxRetainedPayloadBytes,o.dataRequestsPerMemberPerMinute,o.controlRequestsPerMemberPerMinute,
      o.newAppendsPerMemberPerDay,o.maxLiveCircles,o.maxLifetimeCircleIDs,f.creatorMemberID,
      f.issuedAt,f.expiresAt,f.formationContextCommitment,new Uint8Array([123,125]),
      f.rosterCommitment,String(this.now));
     if(input.initialHead!==undefined) {
      const initial=BigInt(input.initialHead);
      sql.exec("UPDATE circle_meta SET head_sequence=?, retention_floor=?",initial.toString(),(initial+1n).toString());
     }
     sql.exec("INSERT INTO formation_tombstone(circle_id) VALUES (?)",f.circleID);
     for(const member of f.roster) {
      sql.exec("INSERT INTO members(member_id,initial_key_id,member_state) VALUES (?,?,'active')",member.memberID,member.authorizationKey.keyID);
      sql.exec("INSERT INTO member_authorization_keys("+
       "member_id,key_id,algorithm,public_key,key_state,registered_at,activated_at"+
       ") VALUES (?,?,'ed25519',?,'active',?,?)",
       member.memberID,member.authorizationKey.keyID,decode(member.authorizationKey.publicKey),String(this.now),String(this.now));
      sql.exec("INSERT INTO member_resource_windows(member_id,minute_bucket,data_count,control_count,day_bucket,new_appends) VALUES (?,?,0,0,?,0)",
       member.memberID,Math.floor(this.now/60),Math.floor(this.now/86400));
      sql.exec("INSERT INTO formation_confirmations(member_id,initial_key_id,formation_id,roster_commitment,confirmed_at) VALUES (?,?,?,?,?)",
       member.memberID,member.authorizationKey.keyID,f.formationID,f.rosterCommitment,this.now);
     }
    });
    return json({kind:"seeded"});
   }
   if(input.op==="admit") {
    const operation={...input.operation};
    if(operation.kind==="append")operation.payload=decode(operation.payload);
    const result=this.store.admitVerifiedProof({...input.proof,verified:true},operation);
    if(result.kind==="admitted") {
     this.grants.set(input.grantID,result.grant);
     if(input.mutateAfterAdmit&&operation.kind==="append") {
      operation.messageID="m1.1800000000.AAAAAAAAAAAAAAAAAAAAAA";
      operation.atHead="999";
      operation.payload.fill(0);
     }
    }
    return json(result.kind==="admitted"?{kind:"admitted"}:result);
   }
   if(input.op==="head"||input.op==="fetch"||input.op==="append") {
    const grant=this.grants.get(input.grantID);this.grants.delete(input.grantID);
    if(input.op==="head")return json(this.store.head(grant));
    if(input.op==="fetch") {
     const result=this.store.fetch(grant);
     return json({...result,messages:result.messages?.map(m=>({...m,payload:encode(m.payload)}))});
    }
    return json(await this.store.append(grant));
   }
   if(input.op==="seed-many") {
    // Test-only already-accepted contiguous suffix. No public route or proof path.
    this.ctx.storage.transactionSync(()=>{
     const member=input.memberID;
     for(let i=1;i<=input.count;i++){
      const n=String(i);
      const id="m1."+input.storedAt+".AAAAAAAAAAAAAAAAAAAAAA";
      // Distinct deterministic canonical synthetic MessageIDs, no key material.
      const suffix=new Uint8Array(16);new DataView(suffix.buffer).setUint32(12,i);
      const stored=input.storedAt+(input.staggered?i-1:0);
      const size=input.size??1;
      sql.exec("INSERT INTO messages(sequence,sender_member_id,message_id,payload,payload_sha256,stored_at) VALUES (?,?,?,?,?,?)",n,member,id.slice(0,id.lastIndexOf(".")+1)+encode(suffix),new Uint8Array(size).fill(i%256),"synthetic-digest",stored);
     }
     sql.exec("UPDATE circle_meta SET head_sequence=?,last_retention_second=?",String(input.count),input.storedAt+(input.staggered?input.count-1:0));
    });return json({kind:"seeded-many"});
   }
   if(input.op==="close-fixture") {
    // Test-only lifecycle transition; actual Leave transaction belongs to C03.
    sql.exec("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence,last_retention_second=?",this.now,this.now);
    return json({kind:"closed-fixture"});
   }
   if(input.op==="damage-catalog") {
    sql.exec("DROP INDEX message_sequence_order");return json({kind:"damaged"});
   }
   if(input.op==="set-high-head") {
    const value=String(input.head);
    sql.exec("UPDATE circle_meta SET head_sequence=?,retention_floor=?",value,(BigInt(value)+1n).toString());
    return json({kind:"high-head-set"});
   }
   if(input.op==="inspect") {
    return json({
     meta:sql.exec("SELECT head_sequence,retention_floor,retained_message_count,retained_payload_bytes,last_retention_second FROM circle_meta").toArray()[0],
     messages:sql.exec("SELECT sequence,message_id,stored_at,length(payload) AS bytes FROM messages ORDER BY length(sequence),sequence").toArray(),
     nonces:sql.exec("SELECT member_id,key_id,nonce,expires_at FROM request_nonces ORDER BY member_id,key_id,nonce").toArray(),
     windows:sql.exec("SELECT member_id,minute_bucket,data_count,control_count,day_bucket,new_appends FROM member_resource_windows ORDER BY member_id").toArray()
    });
   }
   if(input.op==="inject-head-abort") {
    if(input.sequence!=="1")throw Error("unexpected injected sequence");
    sql.exec("CREATE TRIGGER c02_test_abort_head BEFORE UPDATE OF head_sequence ON circle_meta "+
      "WHEN NEW.head_sequence='1' BEGIN SELECT RAISE(ABORT,'C02 injected rollback'); END");
    return json({kind:"trigger-installed"});
   }
   if(input.op==="remove-head-abort") {sql.exec("DROP TRIGGER c02_test_abort_head");return json({kind:"trigger-removed"});}
   if(input.op==="revoke") {this.store.revokeExecution();return json({kind:"revoked"});}
   return json({error:"unknown test operation"},400);
  } catch(error) {return json({status:500,error:String(error?.message??error)});}
 }
}
export default {
 async fetch(request,env) {
  const input=await request.clone().json();
  const stub=env.CIRCLES.get(env.CIRCLES.idFromName(input.circleID));
  return stub.fetch("http://cda-i01-c02-test.invalid/",request);
 }
};
