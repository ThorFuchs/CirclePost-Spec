// Isolated bridge from actual Go loopback TLS observations to the already
// implemented CDA verifier. NEVER used by a public Worker or relay. Reading
// this synthetic evidence file is not proof of a real gateway's identity.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {classifyRawTarget,verifyExistingRequest,takeVerifiedRequest} from "../../src/http-auth.mjs";
const e=JSON.parse(readFileSync(process.argv[2],"utf8"));
assert.equal(e.Kind,"C03_4C1_ACTUAL_LOOPBACK_TLS_BOUNDARY");
const kinds={getCapabilities:"discovery",provisionCircle:"provision",confirmCircleActivation:"activate",getCircleHead:"head",appendMessage:"append",fetchMessages:"fetch",leaveCircle:"leave",registerPushSubscription:"push-register",unregisterPushSubscription:"push-unregister",registerAuthorizationKeyRotation:"rotation-register",confirmAuthorizationKeyRotation:"rotation-confirm",abortCircleFormation:"abort"};
for(const r of e.RouteChecks){
 const a=classifyRawTarget(r.Method,r.Target);
 if(r.Status===200){assert.equal(a.kind,"route",JSON.stringify(r));assert.equal(a.route.kind,kinds[r.ID]);}
 else assert.equal(a.status,r.Status,JSON.stringify(r));
}
let verified=0,coreDenials=0,edgeDenials=0;
const pk=new Uint8Array(Buffer.from(e.PublicKey,"base64url"));
for(const x of e.Observations){
 if(x.Status!==200){assert.equal(x.Envelope,null);edgeDenials++;continue;}
 const v=x.Envelope;
 assert.deepEqual(Object.keys(v).sort(),["method","rawTarget","externalOrigin","authority","httpVersion","headerOccurrences","body","operation"].sort());
 const bytes=Buffer.from(v.body,"base64");
 assert.deepEqual(bytes,Buffer.from(x.ExpectedBody,"base64"),x.Name);
 const route=classifyRawTarget(v.method,v.rawTarget);
 assert.equal(route.kind,"route",x.Name);assert.equal(route.route.kind,kinds[v.operation],x.Name);
 // Explicit isolated witness adapter only. No operational claims from
 // a serialized envelope or untrusted flags.
 const raw={method:v.method,rawTarget:v.rawTarget,externalOrigin:v.externalOrigin,authority:v.authority,httpVersion:v.httpVersion,headerOccurrences:v.headerOccurrences,
 rawTargetPreserved:true,occurrencesPreserved:true,authorityAgrees:true,framingQualified:true,contentIsExact:true,
 body:bytes.length?new ReadableStream({start(c){c.enqueue(new Uint8Array(bytes));c.close();}}):null};
 let lookups=0;
 const r=await verifyExistingRequest(raw,e.Scope.origin,scope=>{
  lookups++;assert.deepEqual(scope,e.Scope,x.Name);return {...scope,algorithm:"ed25519",publicKey:pk};
 });
 if(x.ExpectedCore==="verified-request"){
  assert.equal(r.kind,"verified-request",x.Name+": "+JSON.stringify(r));assert.equal(lookups,1,x.Name);
  const proof=takeVerifiedRequest(r.token);assert.deepEqual(Buffer.from(proof.body),bytes,x.Name);
  assert.equal(proof.route.target,v.rawTarget,x.Name);assert.equal(proof.verificationMode,"existing");
  verified++;
 }else{
  assert.equal(r.code,x.ExpectedCore,x.Name+": "+JSON.stringify(r));assert.equal(lookups,0,x.Name);coreDenials++;
 }
}
assert.equal(verified+coreDenials+edgeDenials,e.Observations.length);
console.log(JSON.stringify({kind:"C03_4C1_EXISTING_VERIFIER_OVER_ACTUAL_TLS_OBSERVATIONS",go:e.Runtime,actualTLSExchanges:e.Observations.length,routeChecks:e.RouteChecks.length,verified,coreDenials,edgeDenials,backendTransportIdentity:"NOT_RUN",actualConformance:"NOT_RUN",actualCloudflareIngress:"NOT_RUN"}));
