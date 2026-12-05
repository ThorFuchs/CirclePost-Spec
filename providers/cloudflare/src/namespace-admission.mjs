// C03.4A/B1 local namespace coordinator. One per origin, not one per ID.
// No MemberID, key, request bytes, roster, payload or per-operation ticket in
// persistent namespace storage. Private internal first-provision entry only.
import {validateServiceOffer,MAX_UTC_SECOND} from "./service-offer.mjs";
import {prepareFirstProvision,checkPreparedFirst,firstUnavailable,firstUnauthorized} from "./first-provision.mjs";
const VERSION="cda-draft20-w04-c034-namespace-v1";
const ID=/^[A-Za-z0-9_-]{21}[AQgw]$/;
const MAX=Number.MAX_SAFE_INTEGER;
export const NAMESPACE_AUDIT_BATCH=128;
const SCHEMA=[
 "CREATE TABLE namespace_meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),version TEXT NOT NULL,offer_json TEXT NOT NULL,catalog_sql TEXT NOT NULL,max_live INTEGER NOT NULL CHECK(typeof(max_live)='integer' AND max_live BETWEEN 1 AND 9007199254740991),max_lifetime INTEGER NOT NULL CHECK(typeof(max_lifetime)='integer' AND max_lifetime BETWEEN max_live AND 9007199254740991),live_count INTEGER NOT NULL DEFAULT 0 CHECK(typeof(live_count)='integer' AND live_count BETWEEN 0 AND max_live),lifetime_count INTEGER NOT NULL DEFAULT 0 CHECK(typeof(lifetime_count)='integer' AND lifetime_count BETWEEN live_count AND max_lifetime),last_second INTEGER NOT NULL CHECK(typeof(last_second)='integer' AND last_second BETWEEN 0 AND 253402300799))",
 "CREATE TABLE circle_custody(circle_id TEXT PRIMARY KEY NOT NULL CHECK(length(circle_id)=22 AND circle_id NOT GLOB '*[^A-Za-z0-9_-]*' AND substr(circle_id,22,1) IN ('A','Q','g','w')),phase TEXT NOT NULL CHECK(phase IN ('reserved','committed','retired')))",
 "CREATE TRIGGER custody_no_delete BEFORE DELETE ON circle_custody BEGIN SELECT RAISE(ABORT,'permanent CircleID custody'); END",
 "CREATE TRIGGER custody_insert_reserved BEFORE INSERT ON circle_custody WHEN NEW.phase<>'reserved' BEGIN SELECT RAISE(ABORT,'first custody must be reserved'); END",
 "CREATE TRIGGER custody_transition BEFORE UPDATE ON circle_custody WHEN NEW.circle_id IS NOT OLD.circle_id OR NOT ((OLD.phase='reserved' AND NEW.phase='committed') OR (OLD.phase='committed' AND NEW.phase='retired')) BEGIN SELECT RAISE(ABORT,'invalid custody transition'); END",
 "CREATE TRIGGER custody_count_insert AFTER INSERT ON circle_custody BEGIN UPDATE namespace_meta SET live_count=live_count+1,lifetime_count=lifetime_count+1 WHERE singleton=1; END",
 "CREATE TRIGGER custody_count_retired AFTER UPDATE OF phase ON circle_custody WHEN NEW.phase='retired' BEGIN UPDATE namespace_meta SET live_count=live_count-1 WHERE singleton=1; END",
 "CREATE TRIGGER namespace_pin_immutable BEFORE UPDATE ON namespace_meta WHEN NEW.singleton IS NOT OLD.singleton OR NEW.version IS NOT OLD.version OR NEW.offer_json IS NOT OLD.offer_json OR NEW.catalog_sql IS NOT OLD.catalog_sql OR NEW.max_live IS NOT OLD.max_live OR NEW.max_lifetime IS NOT OLD.max_lifetime OR NEW.lifetime_count<OLD.lifetime_count OR NEW.last_second<OLD.last_second BEGIN SELECT RAISE(ABORT,'immutable namespace pin or regression'); END",
 "CREATE TRIGGER namespace_pin_no_delete BEFORE DELETE ON namespace_meta BEGIN SELECT RAISE(ABORT,'permanent namespace pin'); END"
].join(";\n")+";";
const rows=(storage,q,...a)=>storage.sql.exec(q,...a).toArray();
function one(storage,q,...a){const r=rows(storage,q,...a);if(r.length!==1)throw Error("namespace cardinality");return r[0];}
const catalog=storage=>JSON.stringify(rows(storage,"SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type,name"));
const tables=storage=>rows(storage,"SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").map(r=>r.name);
const isID=v=>typeof v==="string"&&v.length===22&&ID.test(v);
const int=(v,lo=0,hi=MAX)=>{if(!Number.isSafeInteger(v)||v<lo||v>hi)throw Error("namespace integer");return v;};
const tag=m=>JSON.stringify([m.live_count,m.lifetime_count]);
function clockSecond(clock){
 const s=clock();
 if(s?.trustworthy!==true||s.executionQualified!==true)throw Error("unqualified namespace clock/execution");
 return int(s.now,0,MAX_UTC_SECOND);
}
// Explicit operator-only fresh-origin genesis. Not invoked by request paths
// or a failed open; the caller must separately establish distinct fresh
// origin/namespace authority. Local empty storage is NOT that proof.
export async function initializeFreshNamespace(storage,offer,clock){
 const pinned=validateServiceOffer(offer);
 const now=clockSecond(clock);
 storage.transactionSync(()=>{
  if(tables(storage).length)throw Error("namespace genesis requires empty storage");
  storage.sql.exec(SCHEMA);
  storage.sql.exec("INSERT INTO namespace_meta(singleton,version,offer_json,catalog_sql,max_live,max_lifetime,last_second) VALUES(1,?,?,?,?,?,?)",VERSION,JSON.stringify(pinned),catalog(storage),pinned.maxLiveCircles,pinned.maxLifetimeCircleIDs,now);
 });
 await storage.sync();
 return {kind:"namespace-genesis",origin:pinned.origin};
}

export class NamespaceAdmission {
 #storage;#offer;#clock;#deliver;#retire;#retirement=null;
 #opened=false;#revoked=false;#last=-1;#audit=null;#checked=null;
 #inflight=new WeakSet();
 constructor(storage,offer,clock,deliverReservedCircle,retireCommittedCircle){
  this.#storage=storage;this.#offer=validateServiceOffer(offer);this.#clock=clock;this.#deliver=deliverReservedCircle;this.#retire=retireCommittedCircle;
 }
 revokeExecution(){this.#revoked=true;this.#inflight=new WeakSet();this.#retirement=null;this.#audit=null;this.#checked=null;}
 #rows(q,...a){return rows(this.#storage,q,...a);}
 #one(q,...a){return one(this.#storage,q,...a);}
 #exec(q,...a){this.#storage.sql.exec(q,...a);}
 #cut(f){
  try{return this.#storage.transactionSync(f);}
  catch{this.revokeExecution();return firstUnavailable();}
 }
 #meta(){
  if(!this.#opened||this.#revoked)throw Error("namespace not qualified");
  const m=this.#one("SELECT * FROM namespace_meta WHERE singleton=1");
  if(m.version!==VERSION||m.offer_json!==JSON.stringify(this.#offer)||m.max_live!==this.#offer.maxLiveCircles||m.max_lifetime!==this.#offer.maxLifetimeCircleIDs)throw Error("namespace offer mismatch");
  int(m.live_count,0,m.max_live);int(m.lifetime_count,m.live_count,m.max_lifetime);int(m.last_second,0,MAX_UTC_SECOND);
  return m;
 }
 #sample(m=null){
  if(this.#revoked||!this.#opened)return null;
  try{
   const now=clockSecond(this.#clock);
   if(now<this.#last||(m&&now<m.last_second))throw Error("namespace clock regression");
   this.#last=now;return now;
  }catch{this.revokeExecution();return null;}
 }
 openExisting(){
  if(this.#revoked)return firstUnavailable();
  if(this.#opened)return {kind:"namespace-open"};
  return this.#cut(()=>{
   const t=tables(this.#storage);
   if(t.length!==2||t[0]!=="circle_custody"||t[1]!=="namespace_meta")throw Error("missing/unversioned namespace: never initialize on open");
   const m=this.#one("SELECT * FROM namespace_meta WHERE singleton=1");
   if(m.catalog_sql!==catalog(this.#storage))throw Error("namespace schema drift");
   this.#opened=true;this.#meta();
   if(this.#sample(m)===null)return firstUnavailable();
   return {kind:"namespace-open"};
  });
 }
 // Exact bounded restart audit of permanent rows vs transaction-maintained
 // counters. No unbounded count scan, no partial authority. Trusted exclusive
 // writer/current-state model; this does not detect silent whole-domain rollback.
 #auditStep(m){
  const current=tag(m);
  if(this.#checked!==null){
   if(this.#checked!==current)throw Error("unexpected namespace counter mutation");
   return true;
  }
  if(!this.#audit)this.#audit={tag:current,cursor:"",lifetime:0,live:0};
  const a=this.#audit;
  if(a.tag!==current)throw Error("namespace changed during audit");
  const r=this.#rows("SELECT circle_id AS circleID,phase FROM circle_custody WHERE circle_id>? ORDER BY circle_id LIMIT ?",a.cursor,NAMESPACE_AUDIT_BATCH+1);
  for(const entry of r.slice(0,NAMESPACE_AUDIT_BATCH)){
   if(!isID(entry.circleID)||entry.circleID<=a.cursor||!["reserved","committed","retired"].includes(entry.phase))throw Error("invalid custody row");
   a.cursor=entry.circleID;a.lifetime++;if(entry.phase!=="retired")a.live++;
   if(a.lifetime>m.lifetime_count||a.live>m.live_count)throw Error("namespace audit count mismatch");
  }
  if(r.length>NAMESPACE_AUDIT_BATCH)return false;
  if(a.lifetime!==m.lifetime_count||a.live!==m.live_count)throw Error("namespace audit final mismatch");
  this.#audit=null;this.#checked=current;return true;
 }
 #phase(circleID){
  const r=this.#rows("SELECT phase FROM circle_custody WHERE circle_id=?",circleID);
  if(r.length>1)throw Error("ambiguous custody");
  return r[0]?.phase??"never-reserved";
 }
 // Internal routing fact ONLY; never expose phase or occupancy on the wire.
 // Read-only, no Circle object is looked up here.
 lookup(circleID){
  if(!isID(circleID)||!this.#opened||this.#revoked)return firstUnavailable();
  return this.#cut(()=>{
   const m=this.#meta();if(this.#sample(m)===null||!this.#auditStep(m))return firstUnavailable();
   const phase=this.#phase(circleID);
   if(!["never-reserved","reserved","committed","retired"].includes(phase))throw Error("invalid custody phase");
   return {kind:"namespace-custody",circleID,phase};
  });
 }
 #reserve(prepared){
  return this.#cut(()=>{
   const m=this.#meta(),now=this.#sample(m);
   if(now===null||!this.#auditStep(m))return firstUnavailable();
   const facts=checkPreparedFirst(prepared,now);if(facts.kind!=="local-provision-facts")return facts;
   if(this.#phase(facts.circleID)!=="never-reserved")return firstUnauthorized();
   if(m.live_count>=m.max_live||m.lifetime_count>=m.max_lifetime)return firstUnavailable();
   this.#exec("INSERT INTO circle_custody(circle_id,phase) VALUES (?,'reserved')",facts.circleID);
   this.#exec("UPDATE namespace_meta SET last_second=? WHERE singleton=1",now);
   const next=this.#meta();
   if(next.live_count!==m.live_count+1||next.lifetime_count!==m.lifetime_count+1||this.#phase(facts.circleID)!=="reserved")throw Error("namespace reservation mismatch");
   this.#checked=tag(next);
   return {kind:"reserved",circleID:facts.circleID};
  });
 }
 #publish(continuation,prepared,result){
  if(!this.#inflight.has(continuation))return firstUnavailable();
  this.#inflight.delete(continuation);
  return this.#cut(()=>{
   const m=this.#meta(),now=this.#sample(m);
   if(now===null||!this.#auditStep(m))return firstUnavailable();
   const D=prepared.validated.descriptor;
   if(this.#phase(D.circleID)!=="reserved"||result?.kind!=="committed-first-provision"||
      result.status!==201||result.circleID!==D.circleID||result.formationID!==D.formationID||
      result.rosterCommitment!==prepared.validated.rosterCommitment||result.state!=="pending"||
      result.formationOutcome!=="pending"||result.rosterSize!==D.roster.length||result.confirmationsReceived!==0||
      result.expiresAt!==D.expiresAt)throw Error("unqualified/mismatched private first commit acknowledgment");
   this.#exec("UPDATE circle_custody SET phase='committed' WHERE circle_id=?",D.circleID);
   this.#exec("UPDATE namespace_meta SET last_second=? WHERE singleton=1",now);
   const next=this.#meta();
   if(this.#phase(D.circleID)!=="committed"||tag(next)!==tag(m))throw Error("namespace publication mismatch");
   this.#checked=tag(next);
   // Exact public projection; not an internal authority token.
   return {kind:"provisioned",status:201,circleID:D.circleID,formationID:D.formationID,rosterCommitment:result.rosterCommitment,
    state:"pending",formationOutcome:"pending",rosterSize:D.roster.length,confirmationsReceived:0,expiresAt:D.expiresAt};
  });
 }
 // Private scheduled/administrative maintenance only. Neither request
 // absence nor an elapsed timeout is a cleanup proof. The private callback
 // is bound by the deployment to the same committed Circle object.
 async retire(circleID){
  if(!isID(circleID)||!this.#opened||this.#revoked||typeof this.#retire!=="function")return firstUnavailable();
  if(this.#retirement!==null)return {kind:"retirement-deferred",reason:"maintenance-busy"};
  const start=this.lookup(circleID);
  if(start.kind!=="namespace-custody")return firstUnavailable();
  if(start.phase==="retired")return {kind:"retired",circleID};
  if(start.phase==="reserved")return {kind:"retirement-deferred",reason:"uncertain-reservation"};
  if(start.phase!=="committed")return firstUnavailable();
  const continuation=Object.freeze({});this.#retirement=continuation;
  try{
   const result=await this.#retire(circleID,this.#offer);
   if(this.#revoked||this.#retirement!==continuation||this.#sample()===null)return firstUnavailable();
   if(result?.kind==="retirement-deferred")return result;
   if(result?.kind!=="retirement-sealed"||result.circleID!==circleID||result.origin!==this.#offer.origin)
    throw Error("missing or mismatched private retirement seal");
   const released=this.#cut(()=>{
    const m=this.#meta(),now=this.#sample(m);
    if(now===null||this.#retirement!==continuation||!this.#auditStep(m))return firstUnavailable();
    if(this.#phase(circleID)!=="committed")throw Error("retirement custody mismatch");
    this.#exec("UPDATE circle_custody SET phase='retired' WHERE circle_id=? AND phase='committed'",circleID);
    this.#exec("UPDATE namespace_meta SET last_second=? WHERE singleton=1",now);
    const after=this.#meta();
    if(this.#phase(circleID)!=="retired"||after.live_count!==m.live_count-1||after.lifetime_count!==m.lifetime_count)throw Error("retirement counter mismatch");
    this.#checked=tag(after);
    return {kind:"retired",circleID};
   });
   if(released.kind!=="retired")return firstUnavailable();
   await this.#storage.sync();
   if(this.#revoked||this.#retirement!==continuation||this.#sample()===null)return firstUnavailable();
   return released;
  }catch{this.revokeExecution();return firstUnavailable();}
  finally{if(this.#retirement===continuation)this.#retirement=null;}
 }
 async provision(raw){
  if(!this.#opened||this.#revoked||typeof this.#deliver!=="function")return firstUnavailable();
  let prepared,uncertain=false;
  try{
   prepared=await prepareFirstProvision(raw,this.#offer,scope=>{
    const f=this.lookup(scope.circleID);
    if(f.kind!=="namespace-custody"){uncertain=true;return false;}
    return f.phase==="never-reserved";
   },()=>this.#sample());
  }catch{this.revokeExecution();return firstUnavailable();}
  if(uncertain||this.#revoked)return firstUnavailable();
  if(prepared.kind!=="prepared-first-proof")return prepared;
  const reservation=this.#reserve(prepared);
  if(reservation.kind!=="reserved")return reservation;
  // Only this volatile continuation can publish. Never reconstruct it from
  // a persisted reserved row, restart, timeout or repeated user request.
  const continuation=Object.freeze({});this.#inflight.add(continuation);
  try{
   await this.#storage.sync();
   if(this.#revoked||!this.#inflight.has(continuation)||checkPreparedFirst(prepared,this.#sample()).kind!=="local-provision-facts")return firstUnavailable();
   // Private trusted binding, not a public HTTP route or user bearer ticket.
   // Reserved Circle re-verifies exact signed envelope, time and local
   // emptiness, and commits first proof + initial state in one native cut.
   const result=await this.#deliver(reservation.circleID,prepared.ownedEnvelope,this.#offer);
   if(this.#revoked||this.#sample()===null)return firstUnavailable();
   const publication=this.#publish(continuation,prepared,result);
   if(publication.kind!=="provisioned")return firstUnavailable();
   await this.#storage.sync();
   if(this.#revoked||this.#sample()===null)return firstUnavailable();
   return publication;
  }catch{
   this.#inflight.delete(continuation);
   // Preserve uncertain live and permanent slot. Known execution loss
   // prevents subsequent authorization; no cleanup or reservation refund.
   this.revokeExecution();return firstUnavailable();
  }finally{this.#inflight.delete(continuation);}
 }
}
