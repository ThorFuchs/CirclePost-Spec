import {DeliveryStore} from "../../src/delivery-store.mjs";
import {verifyExistingRequest} from "../../src/http-auth.mjs";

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
  this.grants=new Map();this.tokens=new Map();this.samples=0;this.lossOnSample=null;
  this.ready=null;
 }
 async fetch(request) {
  const input=await request.json();
  this.now=input.now??this.now;
  this.trustworthy=input.trustworthy??true;
  this.executionQualified=input.executionQualified??true;
  this.samples=0;this.lossOnSample=input.lossOnSample??null;
  const sql=this.ctx.storage.sql;
  try {
   if(!this.ready) {
    this.store=new DeliveryStore(this.ctx.storage,()=>({
     now:this.now,trustworthy:this.trustworthy,
     executionQualified:this.executionQualified&&(++this.samples!==this.lossOnSample)
    }),input.scope);
    this.ready=this.ctx.blockConcurrencyWhile(async()=>this.store.initialize());
   }
   await this.ready;
   if(input.op==="seed") {
    this.ctx.storage.transactionSync(()=>{
     const f=input.formation,o=input.offer,pending=input.pending===true;
     const state=pending?"pending":"active",outcome=pending?"pending":"activated";
     if(sql.exec("SELECT 1 FROM circle_meta WHERE singleton=1").toArray().length)throw Error("already seeded");
     sql.exec("INSERT INTO circle_meta("+
       "singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,"+
       "retention_seconds,max_retained_messages,max_retained_payload_bytes,"+
       "data_requests_per_member_per_minute,control_requests_per_member_per_minute,"+
       "new_appends_per_member_per_day,max_live_circles,max_lifetime_circle_ids,"+
       "creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,"+
       "formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at"+
       ") VALUES(1,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
      state,f.circleID,f.formationID,f.formationProfile,o.origin,o.retentionSeconds,o.maxRetainedMessages,
      o.maxRetainedPayloadBytes,o.dataRequestsPerMemberPerMinute,o.controlRequestsPerMemberPerMinute,
      o.newAppendsPerMemberPerDay,o.maxLiveCircles,o.maxLifetimeCircleIDs,f.creatorMemberID,
      f.issuedAt,f.expiresAt,outcome,f.formationContextCommitment,input.descriptorJCS?decode(input.descriptorJCS):new Uint8Array([123,125]),
      f.rosterCommitment,String(this.now));
     if(input.initialHead!==undefined) {
      const initial=BigInt(input.initialHead);
      sql.exec("UPDATE circle_meta SET head_sequence=?, retention_floor=?",initial.toString(),(initial+1n).toString());
     }
     sql.exec("INSERT INTO formation_tombstone(circle_id) VALUES (?)",f.circleID);
     for(const member of f.roster) {
      sql.exec("INSERT INTO members(member_id,initial_key_id,member_state) VALUES (?,?,?)",member.memberID,member.authorizationKey.keyID,state);
      sql.exec("INSERT INTO member_authorization_keys("+
       "member_id,key_id,algorithm,public_key,key_state,registered_at,activated_at"+
       ") VALUES (?,?,'ed25519',?,?,?,?)",
       member.memberID,member.authorizationKey.keyID,decode(member.authorizationKey.publicKey),state,String(this.now),pending?null:String(this.now));
      sql.exec("INSERT INTO member_resource_windows(member_id,minute_bucket,data_count,control_count,day_bucket,new_appends) VALUES (?,?,0,0,?,0)",
       member.memberID,Math.floor(this.now/60),Math.floor(this.now/86400));
      if(!pending)sql.exec("INSERT INTO formation_confirmations(member_id,initial_key_id,formation_id,roster_commitment,confirmed_at) VALUES (?,?,?,?,?)",
       member.memberID,member.authorizationKey.keyID,f.formationID,f.rosterCommitment,this.now);
     }
    });
    return json({kind:"seeded"});
   }
   // Test-only internal raw occurrence transport. The independently signed
   // request arrives as exact facts and base64url bytes, not a proof boolean.
   function rawRequest(wire){
    const owned=wire.body===null?null:decode(wire.body);
    const raw={...wire,headerOccurrences:wire.headerOccurrences.map(x=>[...x]),body:owned===null?null:new ReadableStream({start(c){c.enqueue(owned);c.close();}})};
    return {raw,owned};
   }
   async function unpack(response){
    const body=await response.json();
    return {status:response.status,...body,wireHeaders:Object.fromEntries(response.headers),...(response.headers.has("retry-after")?{retryAfter:Number(response.headers.get("retry-after"))}:{})};
   }
   if(input.op==="admit"||input.op==="verify-only"||input.op==="handle"||input.op==="foreign-token"){
    const {raw,owned}=rawRequest(input.raw);
    if(input.op==="handle")return json(await unpack(await this.store.handleExistingRequest(raw)));
    // A real token from the general verifier is still foreign to this store.
    if(input.op==="foreign-token"){
     const v=await verifyExistingRequest(raw,input.scope.offer.origin,scope=>{
      const r=sql.exec("SELECT algorithm,public_key FROM member_authorization_keys WHERE member_id=? AND key_id=?",scope.memberID,scope.keyID).toArray()[0];
      return r?{...scope,algorithm:r.algorithm,publicKey:new Uint8Array(r.public_key)}:null;
     });
     if(v.kind!=="verified-request")throw Error("foreign token fixture did not verify");
     return json(await this.store.admitVerifiedRequest(v.token));
    }
    const v=await this.store.verifyRequest(raw);
    if(v.kind!=="verified-request")return json(v);
    if(input.mutateAfterAdmit){
     // Mutate caller-owned raw metadata and BLOB after verification, before
     // admission. The operation must still use the verified immutable copy.
     raw.rawTarget="/v1/circles/changed/messages?atHead=999";
     raw.headerOccurrences.forEach(h=>h[1]="changed");
     owned?.fill(0);
    }
    if(input.op==="verify-only"){this.tokens.set(input.grantID,{token:v.token,kind:input.signedKind});return json({kind:"verified-request"});}
    const result=await this.store.admitVerifiedRequest(v.token);
    if(result.kind==="admitted")this.grants.set(input.grantID,{grant:result.grant,kind:input.signedKind});
    return json(result.kind==="admitted"?{kind:"admitted"}:result);
   }
   if(input.op==="admit-token"||input.op==="admit-forged"){
    const entry=this.tokens.get(input.grantID);
    if(input.op==="admit-token")this.tokens.delete(input.grantID);
    const token=input.op==="admit-forged"?{verified:true}:entry?.token;
    const result=await this.store.admitVerifiedRequest(token);
    if(result.kind==="admitted")this.grants.set(input.grantID,{grant:result.grant,kind:entry.kind});
    return json(result.kind==="admitted"?{kind:"admitted"}:result);
   }
   if(["head","fetch","append","leave","rotation-register","rotation-confirm","activate","abort","provision"].includes(input.op)){
    const entry=this.grants.get(input.grantID);this.grants.delete(input.grantID);
    // Wrong-operation substitution attempts are intentionally rejected by
    // the same sole completion API, not by a test-only authorization shim.
    const result=entry&&entry.kind!==input.op
     ?await this.store.execute(entry.grant,input.op)
     :await this.store.execute(entry?.grant);
    return json(await unpack(result));
   }
   if(input.op==="inspect-custody"){
    return json({
     circleCount:sql.exec("SELECT count(*) AS n FROM circle_meta").toArray()[0].n,
     tombstoneCount:sql.exec("SELECT count(*) AS n FROM formation_tombstone").toArray()[0].n,
     memberCount:sql.exec("SELECT count(*) AS n FROM members").toArray()[0].n,
     keyCount:sql.exec("SELECT count(*) AS n FROM member_authorization_keys").toArray()[0].n,
     confirmationCount:sql.exec("SELECT count(*) AS n FROM formation_confirmations").toArray()[0].n,
     nonceCount:sql.exec("SELECT count(*) AS n FROM request_nonces").toArray()[0].n,
     windowCount:sql.exec("SELECT count(*) AS n FROM member_resource_windows").toArray()[0].n
    });
   }
   if(input.op==="damage-descriptor"){
    // Isolated fault injection only; no operational mutation API.
    sql.exec("UPDATE circle_meta SET formation_descriptor_jcs=? WHERE singleton=1",decode(input.descriptorJCS));
    return json({kind:"damaged-descriptor-fixture"});
   }
   if(input.op==="damage-initial-roster"){
    // Isolate a non-signer initial-key corruption witness.
    sql.exec("DROP TRIGGER authorization_key_identity_immutable");
    sql.exec("UPDATE member_authorization_keys SET public_key=? WHERE member_id=? AND key_id=?",decode(input.publicKey),input.memberID,input.keyID);
    return json({kind:"damaged-initial-roster-fixture"});
   }
   if(input.op==="seed-lifecycle"){
    // Isolated fixture only: use independently generated test public keys.
    // Actual registration/confirmation/Push admission belong to later gates.
    this.ctx.storage.transactionSync(()=>{
     for(const k of input.extraKeys){
      sql.exec("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,?,?)",k.memberID,k.keyID,decode(k.publicKey),k.state,String(this.now));
      if(k.state==="pending"||k.state==="expired"){
       sql.exec("INSERT INTO authorization_key_rotations(member_id,new_key_id,old_key_id,rotation_state,created_at,expires_at) VALUES (?,?,?,?,?,?)",k.memberID,k.keyID,k.oldKeyID,k.state==="pending"?"pending":"expired",String(this.now),String(this.now+3600));
      }
     }
     if(input.pushMember){
      const envelope=new Uint8Array(4159);envelope[0]=1;
      sql.exec("INSERT INTO push_subscriptions(subscription_id,member_id,platform,token_protected,notification_mode,updated_at,generation,key_version,audience_id) VALUES (?,?,'apns',?,'generic-alert',?,?,1,?)","AAAAAAAAAAAAAAAAAAAAAA",input.pushMember,envelope,String(this.now),"AAAAAAAAAAAAAAAAAAAAAQ","AAAAAAAAAAAAAAAAAAAAAg".slice(0,21)+"Q");
     }
    });
    return json({kind:"seeded-lifecycle"});
   }
   if(input.op==="inspect-lifecycle"){
    return json({
     circle:sql.exec("SELECT circle_id,circle_state,formation_outcome,formation_abort_member_id,formation_issued_at,formation_expires_at,closed_at,final_head,head_sequence,retention_floor,retained_message_count FROM circle_meta").toArray()[0],
     members:sql.exec("SELECT member_id,member_state FROM members ORDER BY member_id").toArray(),
     keys:sql.exec("SELECT member_id,key_id,key_state FROM member_authorization_keys ORDER BY member_id,key_id").toArray(),
     rotations:sql.exec("SELECT member_id,new_key_id,rotation_state FROM authorization_key_rotations ORDER BY member_id,new_key_id").toArray(),
     receipts:sql.exec("SELECT member_id,authorizing_key_id,departed_at,receipt_expires_at FROM leave_receipts ORDER BY member_id").toArray(),
     push:sql.exec("SELECT subscription_id FROM push_subscriptions").toArray(),
     nonces:sql.exec("SELECT member_id,key_id,nonce,expires_at FROM request_nonces ORDER BY member_id,key_id,nonce").toArray(),
     windows:sql.exec("SELECT member_id,minute_bucket,data_count,control_count,day_bucket,new_appends FROM member_resource_windows ORDER BY member_id").toArray(),
     confirmations:sql.exec("SELECT member_id,initial_key_id,confirmed_at FROM formation_confirmations ORDER BY member_id").toArray(),
     tombstones:sql.exec("SELECT circle_id FROM formation_tombstone").toArray()
    });
   }
   if(input.op==="inject-activation-abort"){
    sql.exec("CREATE TRIGGER c03_test_abort_activation BEFORE UPDATE OF circle_state ON circle_meta WHEN NEW.circle_state='active' BEGIN SELECT RAISE(ABORT,'C03 injected final activation rollback'); END");
    return json({kind:"trigger-installed"});
   }
   if(input.op==="remove-activation-abort"){sql.exec("DROP TRIGGER c03_test_abort_activation");return json({kind:"trigger-removed"});}
   if(input.op==="inject-rotation-abort"){
    sql.exec("CREATE TRIGGER c03_test_abort_rotation BEFORE UPDATE OF rotation_state ON authorization_key_rotations WHEN NEW.rotation_state='confirmed' BEGIN SELECT RAISE(ABORT,'C03 injected rotation rollback'); END");
    return json({kind:"trigger-installed"});
   }
   if(input.op==="remove-rotation-abort"){sql.exec("DROP TRIGGER c03_test_abort_rotation");return json({kind:"trigger-removed"});}
   if(input.op==="inject-leave-abort"){
    sql.exec("CREATE TRIGGER c03_test_abort_receipt BEFORE INSERT ON leave_receipts BEGIN SELECT RAISE(ABORT,'C03 injected Leave rollback'); END");
    return json({kind:"trigger-installed"});
   }
   if(input.op==="remove-leave-abort"){sql.exec("DROP TRIGGER c03_test_abort_receipt");return json({kind:"trigger-removed"});}
   if(input.op==="retire-key"){
    sql.exec("UPDATE member_authorization_keys SET key_state='retired' WHERE member_id=? AND key_id=?",input.memberID,input.keyID);
    return json({kind:"retired-key-fixture"});
   }
   if(input.op==="damage-key-material"){
    // Deliberate isolated storage-integrity fault. Never a real mutation path.
    sql.exec("DROP TRIGGER authorization_key_identity_immutable");
    sql.exec("UPDATE member_authorization_keys SET public_key=? WHERE member_id=? AND key_id=?",decode(input.publicKey),input.memberID,input.keyID);
    return json({kind:"damaged-key-fixture"});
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
