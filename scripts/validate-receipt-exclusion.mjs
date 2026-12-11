import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import worker from "../providers/cloudflare/src/index.ts";
import {checkDiscovery} from "../protocol/conformance/http-probes.mjs";
import {signedRequest,syntheticCircle,canonical} from "../protocol/conformance/http-probes.mjs";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const fixture=await read("protocol/fixtures/backup-receipt-boundaries.json"),api=await read("specification/openapi/circlepost-v1.json"),core=await read("protocol/fixtures/capabilities-core.json"),push=await read("protocol/fixtures/capabilities-push.json");
const names=fixture.receiptFeaturesForbidden,families=fixture.unassignedReceiptSegments;
assert.equal(fixture.endpointReceiptCapability,false);
const ops=Object.values(api.paths).flatMap(v=>Object.values(v)).filter(x=>x.operationId);
assert.equal(ops.length,13);assert.equal(Object.keys(api.components.schemas).length,17);
assert.deepEqual(Object.keys(api.components.schemas).filter(x=>/receipt/i.test(x)).sort(),["AppendReceipt","LeaveReceipt"]);
assert(!Object.keys(api.paths).some(p=>p.split("/").some(s=>families.includes(s))));
const cap=api.components.schemas.Capabilities;
assert(!Object.hasOwn(cap.properties,"deliveryReceipts"));
assert(cap.allOf.some(x=>x.not?.required?.includes("deliveryReceipts")));
let discoveryNegatives=0;
for(const c of [core,push]){
 checkDiscovery(c,core,api.info.version);
 for(const field of ["supportedCoreFeatures","supportedOptionalFeatures"]){
   assert(cap.properties[field].items.allOf.some(x=>names.every(n=>x.not?.enum?.includes(n))));
   for(const name of names){const x=structuredClone(c);x[field].push(name);assert.throws(()=>checkDiscovery(x,core,api.info.version));discoveryNegatives++;}
 }
 const x={...c,deliveryReceipts:{supported:true}};assert.throws(()=>checkDiscovery(x,core,api.info.version));discoveryNegatives++;
}
const origin="https://delivery.example",c=syntheticCircle(origin),tripwire=new Proxy({},{get(){throw Error("unexpected lookup");}});
const expected={type:"about:blank",title:"Resource not found.",status:404,code:"circlepost.resource_not_found"};
let negatives=0;
for(const circle of ["missing","AAAAAAAAAAAAAAAAAAAAAA",c.D.formationID,"malformed-id"]){
 for(const family of families){
  for(const suffix of ["/"+family,"/members/"+c.a.memberID+"/"+family+"/","/messages/42/"+family+"/item?after=0"]){
   const path="/v1/circles/"+circle+suffix;
   for(const method of ["GET","HEAD","POST","PUT","DELETE","PATCH","OPTIONS"]){
    for(const mode of ["none","invalid","signed"]){
     const body=["GET","HEAD"].includes(method)?null:Buffer.from(canonical({opaque:"synthetic"}));
     const headers=mode==="none"?{}:mode==="invalid"?{"CirclePost-Member-ID":"bad","Signature":"bad","Signature-Input":"bad"}:signedRequest(origin,path,method,c.a,body).headers;
     const request=new Request(origin+path,{method,headers,body:body??undefined});
     const response=await worker.fetch(request,tripwire);
     assert.equal(response.status,404);assert.deepEqual(await response.json(),expected);assert.equal(request.bodyUsed,false);negatives++;
    }
   }
  }
 }
}
for(const path of ["/v1/capabilities",c.path+"/head",c.path+"/messages",c.path+"/leave",c.path+"/receipts-elsewhere",c.path+"/members/"+c.a.memberID+"/authorization-key-rotations/"+c.a.authorizationKey.keyID]){
 const response=await worker.fetch(new Request(origin+path),tripwire);
 assert.equal(response.status,501);assert.equal((await response.json()).code,"circlepost.reference_provider_incomplete");
}
const sql=await readFile(new URL("../providers/cloudflare/schema.sql",import.meta.url),"utf8");
const tables=[...sql.matchAll(/CREATE TABLE IF NOT EXISTS ([a-z_]+)/g)].map(x=>x[1]).sort();
assert.deepEqual(tables,["authorization_key_rotations","circle_meta","formation_confirmations","leave_receipts","member_authorization_keys","member_resource_windows","members","messages","push_subscriptions","request_nonces"]);
assert(!tables.some(x=>/delivery|read_marker|cursor|acknowledgement/.test(x)));
console.log("PASS CP-DR-001: "+discoveryNegatives+" contradictory discovery negatives, "+negatives+" actual scaffold path/method/proof-shape witnesses without lookup/body consumption, 13 operations/17 schemas, exact 10 design tables; preserve AppendReceipt/LeaveReceipt.");
console.log("NOT_RUN actual authenticated Provider receipt exclusion, native client presentation, encrypted app acknowledgement, deployment and independent review.");
