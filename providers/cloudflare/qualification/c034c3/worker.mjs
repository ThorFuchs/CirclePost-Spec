// Separate disposable qualification build. Never wire this into the
// reference Worker, a production service binding, or a Circle namespace.
// Even a successful probe is NOT CDA authentication or Circle allocation.
import {readProbePolicy,admitProbeTransport,probeFraming,sha256hex,PROBE_MAX_BYTES,PROBE_LIMIT,withinProbeWindow} from "../../src/cloudflare-probe-gate.mjs";
import {decodeRelayObservation,boundedBytes,relayProblem} from "../../src/relay-envelope.mjs";
import {syntheticBytes,PROBE_TARGET} from "./fixture.mjs";
const PRIVATE_URL="http://cda-private-probe.invalid/increment";
const NAME="c034c3-disposable-probe-v1"; // no caller-derived object identity
const closed=()=>relayProblem(404,"cda.resource_not_found");
const unavailable=()=>relayProblem();
const malformed=()=>relayProblem(400,"cda.invalid_request");
const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const receipt=(p,count)=>({kind:"cda-c034c3-probe-receipt-v1",runID:p.runID,sourceTree:p.sourceTree,envelopeSHA256:p.bodyPin,count});
const json=v=>new Response(JSON.stringify(v),{status:200,headers:{"Cache-Control":"no-store","Content-Type":"application/json"}});
export class QualificationProbeObject {
 constructor(ctx,env){this.storage=ctx.storage;this.env=env;this.revoked=false;}
 async fetch(request){
  try{
   if(this.revoked)return unavailable();
   const p=readProbePolicy(this.env);
   if(!p||!withinProbeWindow(p))return unavailable();
   if(request.method!=="POST"||request.url!==PRIVATE_URL)return closed();
   const bytes=await boundedBytes(request.body,64);
   const pin=new TextDecoder("utf-8",{fatal:true}).decode(bytes);
   if(pin!==p.bodyPin||await sha256hex(syntheticBytes(p.external))!==p.bodyPin)return closed();
   const count=this.storage.transactionSync(()=>{
    if(!withinProbeWindow(p))return null;
    // This is a throwaway test counter, not a namespace, a proof or a
    // durability/anti-rollback certificate. No Circle/member data persisted.
    this.storage.sql.exec("CREATE TABLE IF NOT EXISTS probe_counter(singleton INTEGER PRIMARY KEY CHECK(singleton=1),run_id TEXT NOT NULL,source_tree TEXT NOT NULL,body_pin TEXT NOT NULL,n INTEGER NOT NULL CHECK(n BETWEEN 1 AND "+PROBE_LIMIT+"))");
    const rows=this.storage.sql.exec("SELECT run_id,source_tree,body_pin,n FROM probe_counter WHERE singleton=1").toArray();
    if(rows.length===0){
     this.storage.sql.exec("INSERT INTO probe_counter VALUES(1,?,?,?,1)",p.runID,p.sourceTree,p.bodyPin);return 1;
    }
    const r=rows[0];if(rows.length!==1||r.run_id!==p.runID||r.source_tree!==p.sourceTree||r.body_pin!==p.bodyPin||
      !Number.isSafeInteger(r.n)||r.n<1||r.n>PROBE_LIMIT)throw Error("probe identity drift");
    if(r.n===PROBE_LIMIT)return null;
    this.storage.sql.exec("UPDATE probe_counter SET n=n+1 WHERE singleton=1");return r.n+1;
   });
   if(count===null)return unavailable();
   await this.storage.sync();
   return this.revoked||!withinProbeWindow(p)?unavailable():json(receipt(p,count));
  }catch{this.revoked=true;return unavailable();}
 }
}
export default {async fetch(request,env){
 let p;
 try{p=readProbePolicy(env);}catch{return unavailable();}
 if(!p||!withinProbeWindow(p))return unavailable();
 if(!admitProbeTransport(request,p))return closed(); // before body or env.PROBE
 const framing=probeFraming(request);if(!framing)return malformed();
 let bytes;
 try{
  bytes=await boundedBytes(request.body,PROBE_MAX_BYTES);
  if(!bytes.length||(framing.length!==null&&bytes.length!==framing.length))return malformed();
  // Exact fixture equality AND independent configured body hash; a valid
  // mTLS client cannot choose arbitrary probe or Circle data.
  if(!equal(bytes,syntheticBytes(p.external))||await sha256hex(bytes)!==p.bodyPin)return malformed();
  const v=decodeRelayObservation(bytes,p.external);
  if(v.operation!=="appendMessage"||v.route.target!==PROBE_TARGET)return malformed();
  // Deliberately never call v.raw(), preflight, a Member verifier or a store.
 }catch{return malformed();}
 try{
  if(!withinProbeWindow(p))return unavailable();
  const stub=env.PROBE.get(env.PROBE.idFromName(NAME));
  const result=await stub.fetch(PRIVATE_URL,{method:"POST",body:p.bodyPin});
  if(result.status!==200)return unavailable();
  const out=await boundedBytes(result.body,2048);
  const r=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(out));
  if(!Number.isSafeInteger(r?.count)||r.count<1||r.count>PROBE_LIMIT||
   JSON.stringify(r)!==JSON.stringify(receipt(p,r.count)))return unavailable();
  return withinProbeWindow(p)?json(receipt(p,r.count)):unavailable();
 }catch{return unavailable();}
}};
