import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import worker, { CircleDurableObject } from "../providers/cloudflare/src/index.ts";
const read = async path => JSON.parse(await readFile(new URL("../" + path, import.meta.url), "utf8"));
const api = await read("specification/openapi/circlepost-v1.json");
assert(!Object.hasOwn(api.paths, "/v1/circles/{circleID}/welcomes"));
assert(!Object.keys(api.paths).some(path => /welcome|keypackage|bootstrap|invitation/i.test(path)));
const ids = Object.values(api.paths).flatMap(path => Object.values(path)).map(op => op.operationId).filter(Boolean);
assert.equal(ids.length, 13, "exact V1 operation count (draft.21 adds optional issueAdmissionTokens)");
assert(!ids.some(id => /welcome|keypackage|bootstrap|invitation/i.test(id)));
assert(!Object.keys(api.components.schemas).some(name => /^Welcome/.test(name)));
const cap = api.components.schemas.Capabilities;
assert(cap.required.includes("welcomeDelivery"));
assert.deepEqual(cap.properties.welcomeDelivery.required, ["supported"]);
assert.deepEqual(cap.properties.welcomeDelivery.properties, {supported:{const:false}});
assert.equal(cap.properties.welcomeDelivery.additionalProperties, false);
for (const featureList of ["supportedCoreFeatures", "supportedOptionalFeatures"]) {
  assert.deepEqual(cap.properties[featureList].items.not, {const:"welcome-delivery"});
}
for (const file of ["capabilities-core.json", "capabilities-push.json"]) {
  const fixture = await read("protocol/fixtures/" + file);
  assert.deepEqual(fixture.welcomeDelivery, {supported:false});
  assert(!fixture.supportedCoreFeatures.includes("welcome-delivery"));
  assert(!fixture.supportedOptionalFeatures.includes("welcome-delivery"));
}
console.log("PASS CDA-D03 OpenAPI and fixtures: 13 operations; strict negative marker; no Welcome resources.");
const tripwire = new Proxy({}, {get(_target, key) { throw new Error("unexpected environment/storage lookup: " + String(key)); }});
const expected = {type:"about:blank",title:"Resource not found.",status:404,code:"circlepost.resource_not_found"};
let count = 0;
for (const circleID of ["missing", "AAAAAAAAAAAAAAAAAAAAAA", "BBBBBBBBBBBBBBBBBBBBBA", "malformed-id"]) {
  for (const suffix of ["", "/", "?after=0&limit=2"]) {
    for (const method of ["GET","HEAD","POST","PUT","DELETE","PATCH","OPTIONS"]) {
      for (const headers of [{}, {"CirclePost-Member-ID":"test-member","Signature-Input":"invalid","Signature":"invalid"}]) {
        const request = new Request("https://delivery.example/v1/circles/"+circleID+"/welcomes"+suffix, {
          method, headers, ...(["GET","HEAD"].includes(method)?{}:{body:"arbitrary unparsed bytes"})
        });
        const response = await worker.fetch(request, tripwire);
        assert.equal(response.status, 404);
        assert.equal(response.headers.get("content-type"), "application/problem+json");
        assert.deepEqual(await response.json(), expected);
        assert.equal(request.bodyUsed, false, "unassigned route must not consume the body");
        count++;
      }
    }
  }
}
for (const path of ["/v1/capabilities","/v1/circles/anything/messages","/v1/circles/anything/activation"]) {
  const response = await worker.fetch(new Request("https://delivery.example"+path), tripwire);
  assert.equal(response.status,501);
  assert.equal((await response.json()).code,"circlepost.reference_provider_incomplete");
}
const direct = new CircleDurableObject(tripwire,tripwire);
const directResponse = await direct.fetch(new Request("https://delivery.example/v1/circles/anything/welcomes"));
assert.equal(directResponse.status,501);
assert.equal((await directResponse.json()).code,"circlepost.reference_provider_incomplete");
const health = await worker.fetch(new Request("https://delivery.example/healthz"),tripwire);
assert.equal((await health.json()).status,"not-conformant");
console.log("PASS CDA-D03 Worker scaffold: "+count+" generic negative route cases, no environment lookup/body consumption; ordinary routes and direct DO fail closed.");
console.log("NOT_RUN actual provider lifecycle/valid-signature/concurrency, client MLS/local-transfer and deployment qualification.");
