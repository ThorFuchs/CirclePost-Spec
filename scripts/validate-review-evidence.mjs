import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {generateKeyPairSync,sign,createHash} from "node:crypto";
import {verifyReviewPackage,expectedCells,EXEC_DOMAIN,REVIEW_DOMAIN} from "../protocol/conformance/review-policy.mjs";
const manifestBytes=await readFile(new URL("../protocol/conformance/manifest.json",import.meta.url)),manifest=JSON.parse(manifestBytes);
const sha=b=>createHash("sha256").update(b).digest("hex"),raw=x=>Buffer.from(JSON.stringify(x));
const ex=generateKeyPairSync("ed25519"),rv=generateKeyPairSync("ed25519");
const pin=k=>k.publicKey.export({format:"der",type:"spki"}).subarray(-32).toString("base64url");
const sig=(k,d,b)=>sign(null,Buffer.concat([Buffer.from(d+"\0","ascii"),b]),k.privateKey).toString("base64url");
const binding={reviewID:"synthetic-witness-not-release",origin:"https://synthetic.example",targetID:"synthetic-isolated-target",sourceCommit:"a".repeat(40),sourceTree:"b".repeat(40),buildSHA256:"c".repeat(64),configurationSHA256:"d".repeat(64),environment:"synthetic-test",scope:"provider",clientBuildSHA256:null,clientConfigurationSHA256:null,platforms:[],modes:[]};
const trust={schemaVersion:1,manifestSHA256:sha(manifestBytes),binding,executorPublicKey:pin(ex),reviewerPublicKey:pin(rv)};
const kinds=["actual-execution","actual-observation","independent-inspection","actual-discovery"];
const artifacts=kinds.map((kind,i)=>{const b=raw({label:"SYNTHETIC REVIEW VERIFIER TEST ONLY",kind});return {id:"fixture-"+i,path:"artifacts/test-"+i+".json",bytes:b.length,sha256:sha(b),kind};});
const contents=new Map(artifacts.map((a,i)=>[a.path,raw({label:"SYNTHETIC REVIEW VERIFIER TEST ONLY",kind:kinds[i]})]));
const artifactFor=method=>method==="independent-review"?"fixture-2":method==="provider-http"?"fixture-1":"fixture-0";
function statements(b,overrides={}){
 const cells=expectedCells(manifest,b);
 const s={schemaVersion:1,protocolVersion:manifest.protocolVersion,manifestSHA256:sha(manifestBytes),binding:structuredClone(b),artifacts:structuredClone(artifacts),cases:cells.map(c=>({caseID:c.caseID,scope:c.scope,outcome:c.selected?"PASS":"NOT_SELECTED",method:c.selected?c.method:"scope-review",evidenceIDs:[c.selected?artifactFor(c.method):"fixture-3"],reason:"synthetic verifier test, not actual evidence"}))};
 // Keep discovery witness referenced even in product with all scopes selected.
 s.cases[0].evidenceIDs.push("fixture-3");
 if(overrides.statement)overrides.statement(s);
 const statementBytes=raw(s),v={schemaVersion:1,reviewID:b.reviewID,statementSHA256:sha(statementBytes),targetBindingVerified:true,scopeAccepted:true,decisions:s.cases.map(c=>({caseID:c.caseID,scope:c.scope,decision:"accepted"}))};
 if(overrides.review)overrides.review(v);
 const reviewBytes=raw(v);
 return {manifestBytes,statementBytes,reviewBytes,executorSignature:sig(ex,EXEC_DOMAIN,statementBytes),reviewerSignature:sig(rv,REVIEW_DOMAIN,reviewBytes),trust:{...trust,binding:b},readArtifact:async p=>contents.get(p)};
}
const valid=statements(binding),result=await verifyReviewPackage(valid);
const core=manifest.cases.filter(c=>c.suite==="core").length,push=manifest.cases.filter(c=>c.suite==="push").length,client=manifest.cases.filter(c=>c.suite==="client-mls").length;
assert.equal(result.gate,"PASS");assert.equal(result.counts.PASS,core);assert.equal(result.counts.NOT_SELECTED,push+client);assert.equal(result.certification,"NONE");
const prod={...binding,scope:"product",clientBuildSHA256:"e".repeat(64),clientConfigurationSHA256:"f".repeat(64),platforms:["apns","fcm"],modes:["background-wakeup","generic-alert"]};
const product=await verifyReviewPackage(statements(prod));assert.equal(product.counts.PASS,core+client+4*push);assert.equal(product.counts.NOT_SELECTED,0);
const missing=await verifyReviewPackage(statements(binding,{statement:s=>{const c=s.cases.find(x=>x.method==="provider-http");c.outcome="NOT_RUN";c.method=null;}}));assert.equal(missing.gate,"NOT_RUN");
const fail=await verifyReviewPackage(statements(binding,{statement:s=>s.cases.find(x=>x.outcome==="PASS").outcome="FAIL"}));assert.equal(fail.gate,"FAIL");
const rejected=await verifyReviewPackage(statements(binding,{review:v=>v.decisions[0].decision="rejected"}));assert.equal(rejected.gate,"NOT_RUN");
let negatives=0;
for(const patch of [
 x=>({...x,executorSignature:x.reviewerSignature}),
 x=>({...x,reviewBytes:Buffer.concat([x.reviewBytes,Buffer.from(" ")])}),
 x=>({...x,statementBytes:Buffer.concat([x.statementBytes,Buffer.from(" ")])}),
 x=>({...x,trust:{...x.trust,reviewerPublicKey:x.trust.executorPublicKey}}),
 x=>({...x,trust:{...x.trust,manifestSHA256:"0".repeat(64)}}),
 x=>({...x,trust:{...x.trust,binding:{...binding,environment:"other"}}}),
 x=>({...x,trust:{...x.trust,binding:{...binding,origin:"https://other.example"}}}),
 x=>({...x,trust:{...x.trust,binding:{...binding,targetID:"other"}}}),
 x=>({...x,readArtifact:async p=>Buffer.concat([contents.get(p),Buffer.from("x")])}),
 x=>({...x,readArtifact:async()=>undefined})
]){await assert.rejects(verifyReviewPackage(patch(valid)));negatives++;}
for(const statement of [
 s=>s.cases.pop(),s=>s.cases[1]=s.cases[0],s=>s.cases[0].caseID="CDA-X999",
 s=>s.cases.find(c=>c.outcome==="PASS").outcome="NOT_SELECTED",
 s=>s.cases.find(c=>c.outcome==="NOT_SELECTED").outcome="PASS",
 s=>s.cases.find(c=>c.outcome==="NOT_SELECTED").evidenceIDs=[],
 s=>s.cases.find(c=>c.outcome==="PASS").method="design",
 s=>s.cases.find(c=>c.outcome==="PASS").evidenceIDs=[],
 s=>s.artifacts[0].kind="design",s=>s.artifacts[0].path="artifacts/../outside",
 s=>s.artifacts[0].bytes=8388609,s=>s.artifacts[0].sha256="0".repeat(64),
 s=>s.artifacts[1].path=s.artifacts[0].path,s=>s.artifacts[0].id=s.artifacts[1].id,
 s=>s.manifestSHA256="0".repeat(64),s=>s.binding.buildSHA256="0".repeat(64),
 s=>s.extra=true
]){await assert.rejects(verifyReviewPackage(statements(binding,{statement})));negatives++;}
for(const review of [v=>v.decisions.pop(),v=>v.decisions[1]=v.decisions[0],v=>v.scopeAccepted=false,v=>v.targetBindingVerified=false,v=>v.statementSHA256="0".repeat(64),v=>v.reviewID="other"]){await assert.rejects(verifyReviewPackage(statements(binding,{review})));negatives++;}
const duplicated=Buffer.from(valid.statementBytes.toString().replace('"schemaVersion":1','"schemaVersion":1,"schemaVersion":1'));
await assert.rejects(verifyReviewPackage({...valid,statementBytes:duplicated,executorSignature:sig(ex,EXEC_DOMAIN,duplicated)}));negatives++;
console.log("PASS AC-05 review verifier: "+negatives+" signature/binding/coverage/artifact/scope negatives; "+result.counts.PASS+" synthetic Core cells, "+product.counts.PASS+" synthetic all-platform product cells, explicit FAIL/NOT_RUN/NOT_SELECTED, certification NONE. NOT_RUN real independent review, trust provisioning and actual provider/native evidence.");
