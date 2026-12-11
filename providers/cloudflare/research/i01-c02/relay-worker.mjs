// Isolated C03.4C.2 integration. No ordinary public Worker entry accepts
// envelopes, genesis, inspection, raw flags or direct Circle RPC. Node's
// authenticated TLS recipient owns a privileged test binding handle only.
// All clocks/offer/namespace identity here are FIXED synthetic local facts.
import {NamespaceAdmission,initializeFreshNamespace} from "../../src/namespace-admission.mjs";
import {DeliveryStore} from "../../src/delivery-store.mjs";
import {preflightRawRequest} from "../../src/http-auth.mjs";
import {decodeRelayObservation,boundedBytes,relayProblem,MAX_ENVELOPE_BYTES} from "../../src/relay-envelope.mjs";
import {strictJSON} from "../../src/strict-json.mjs";
const offer=Object.freeze({origin:"https://provider.example",retentionSeconds:172800,maxRetainedMessages:300,maxRetainedPayloadBytes:524288,
 dataRequestsPerMemberPerMinute:100,controlRequestsPerMemberPerMinute:20,newAppendsPerMemberPerDay:100,maxLiveCircles:16});
const clock=()=>({now:1800000000,trustworthy:true,executionQualified:true}); // synthetic only
const deny=()=>relayProblem();
const privateURL=(request,path)=>request.method==="POST"&&request.url==="http://private.cda.invalid"+path;
function circleStatus(v){
 if(v?.kind!=="provisioned"||v.status!==201)return relayProblem(v?.status??503,v?.code??"cda.provider_unavailable");
 const {circleID,state,rosterCommitment,rosterSize,confirmationsReceived,formationID,expiresAt,formationOutcome}=v;
 return new Response(JSON.stringify({circleID,state,rosterCommitment,rosterSize,confirmationsReceived,formationID,expiresAt,formationOutcome}),{status:201,headers:{"Cache-Control":"no-store","Content-Type":"application/json"}});
}
const encode=b=>JSON.stringify({...b,bodyBytes:[...b.bodyBytes]});
export class RelayCircleTestObject {
 constructor(ctx){this.ctx=ctx;this.store=null;this.circleID=null;this.formationID=null;}
 async fetch(request){
  try{
   // This ID header is PRIVATE from the bound namespace RPC, never copied
   // from an external occurrence. Validate routing scope again in store.
   // Draft.21 (CDA-E04): the namespace supplies the Provider-assigned
   // CircleID and the FormationID it maps from; both are private facts.
   const circleID=request.headers.get("cda-private-circle"),formationID=request.headers.get("cda-private-formation");
   const valid=x=>typeof x==="string"&&x.length===22&&/^[A-Za-z0-9_-]{21}[AQgw]$/.test(x);
   if(!valid(circleID)||!valid(formationID)||circleID===formationID)return deny();
   if(this.circleID!==null&&(this.circleID!==circleID||this.formationID!==formationID))return deny();
   this.circleID=circleID;this.formationID=formationID;
   if(!this.store)this.store=new DeliveryStore(this.ctx.storage,clock,{circleID,formationID,offer});
   if(privateURL(request,"/reserved")){
    const b=strictJSON(await boundedBytes(request.body,MAX_ENVELOPE_BYTES*2),{maxBytes:MAX_ENVELOPE_BYTES*2,maxMembers:32,maxItems:65536,maxDepth:8});
    const result=await this.store.commitReservedFirstProvision({...b,bodyBytes:Uint8Array.from(b.bodyBytes)});
    return Response.json(result);
   }
   if(!privateURL(request,"/existing"))return deny();
   const v=decodeRelayObservation(await boundedBytes(request.body,MAX_ENVELOPE_BYTES),offer.origin);
   if(v.route.formationID!==undefined?v.route.formationID!==formationID:v.route.circleID!==circleID)return deny();
   await this.store.openExisting();
   return await this.store.handleExistingRequest(v.raw());
  }catch{return deny();}
 }
}
export class RelayNamespaceTestObject {
 constructor(ctx,env){
  this.ctx=ctx;this.env=env;this.lookups=0;this.dispatches=0;
  this.store=new NamespaceAdmission(ctx.storage,offer,clock,async(target,envelope)=>{
   const response=await this.circle(target,"/reserved",encode(envelope));
   if(!response.ok)throw Error("private commit failure");
   return response.json();
  });
 }
 circle(target,path,body){
  this.dispatches++;
  return this.env.RELAY_CIRCLES.get(this.env.RELAY_CIRCLES.idFromName(target.circleID)).fetch("http://private.cda.invalid"+path,{method:"POST",headers:{"cda-private-circle":target.circleID,"cda-private-formation":target.formationID,"content-type":"application/json"},body});
 }
 async fetch(request){
  try{
   // Genesis/metrics are accessible only to the isolated privileged test
   // harness binding, never to the TLS relay receiver or public Worker.
   if(privateURL(request,"/genesis"))return Response.json(await initializeFreshNamespace(this.ctx.storage,offer,clock));
   if(privateURL(request,"/metrics"))return Response.json({lookups:this.lookups,dispatches:this.dispatches,records:this.ctx.storage.sql.exec("SELECT formation_id,circle_id,phase FROM circle_records ORDER BY formation_id").toArray(),counts:this.ctx.storage.sql.exec("SELECT live_count FROM namespace_meta").toArray()});
   if(!privateURL(request,"/relay"))return relayProblem(404,"cda.resource_not_found");
   const bytes=await boundedBytes(request.body,MAX_ENVELOPE_BYTES);
   let v;try{v=decodeRelayObservation(bytes,offer.origin);}catch{return relayProblem(400,"cda.invalid_request");}
   const preflight=await preflightRawRequest(v.raw(),offer.origin);
   if(preflight.kind!=="preflight")return relayProblem(preflight.status,preflight.code);
   const r=preflight.route;
   const opened=this.store.openExisting();if(opened.kind!=="namespace-open")return deny();
   this.lookups++;
   // Formation routes resolve FormationID -> CircleID; others need a current CircleID.
   const found=r.formationID!==undefined?this.store.lookupFormation(r.formationID):this.store.lookupCircle(r.circleID);
   if(found.kind!=="namespace-formation"&&found.kind!=="namespace-circle")return deny();
   if(found.phase==="committed")return await this.circle({circleID:found.circleID,formationID:found.formationID},"/existing",bytes);
   if(found.phase==="absent"&&found.kind==="namespace-formation"&&r.kind==="provision")return circleStatus(await this.store.provision(v.raw()));
   return relayProblem(401,"cda.authentication_failed");
  }catch{return deny();}
 }
}
export default {fetch(){return relayProblem(404,"cda.resource_not_found");}};
