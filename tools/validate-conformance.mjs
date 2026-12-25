import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash,createPublicKey,verify} from "node:crypto";
import {spawnSync} from "node:child_process";
import {mkdtemp,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
import {validateManifest,assemble,validateReport,PROBES,notRun,caseResults} from "../conformance/evidence.mjs";
import {canonicalOrigin,canonical,syntheticCircle,signedRequest,checkDiscovery,runProviderProbes} from "../conformance/http-probes.mjs";
import {ADAPTERS,validateCoverage,caseRows} from "../conformance/case-adapters.mjs";
import {CaseClient,controlOrigin,newMember,expect} from "../conformance/case-client.mjs";
import worker from "../conformance/model/route-model.ts";
const load=p=>readFile(new URL("../"+p,import.meta.url),"utf8");
const manifest=JSON.parse(await load("conformance/manifest.json")),catalogue=await load(manifest.catalogue),fixture=JSON.parse(await load("test-vectors/fixtures/capabilities-core.json")),push=JSON.parse(await load("test-vectors/fixtures/capabilities-push.json"));
validateManifest(manifest,catalogue);
assert.equal(fixture.version,manifest.protocolVersion);assert.equal(push.version,manifest.protocolVersion);
const cp=structuredClone(manifest);cp.cases.pop();assert.throws(()=>validateManifest(cp,catalogue));
const dup=structuredClone(manifest);dup.cases[1]=dup.cases[0];assert.throws(()=>validateManifest(dup,catalogue));
const ret=structuredClone(manifest);ret.cases[0].id="CP-W001";assert.throws(()=>validateManifest(ret,catalogue));
const mis=structuredClone(manifest);mis.cases[0].suite="push";assert.throws(()=>validateManifest(mis,catalogue));
const origin="https://delivery.example",version=manifest.protocolVersion;
for(const bad of ["http://delivery.example",origin+"/",origin+"/path",origin+"?x=1","https://user@delivery.example","https://PROVIDER.example","https://delivery.example:443"])assert.throws(()=>canonicalOrigin(bad));
const configured=JSON.parse(await load("test-vectors/fixtures/capabilities-core-configured-example.json"));
for(const cap of [fixture,push,configured])checkDiscovery(cap,fixture,version);
for(const mutate of [x=>x.version="old",x=>x.welcomeDelivery.supported=true,x=>x.limits.maxMembers=5,x=>x.retention.minimumSeconds=1,x=>x.namespaceCapacity.maxLiveCircles=0,x=>x.supportedCoreFeatures.pop(),x=>x.supportedOptionalFeatures.push("push"),x=>x.push={supported:true,platforms:["fcm"],modes:["unknown"]}]){
 const c=structuredClone(fixture);mutate(c);assert.throws(()=>checkDiscovery(c,fixture,version));
}
const c=syntheticCircle(origin,1796190000),c2=syntheticCircle(origin,1796190000);
assert.notEqual(c.D.formationID,c2.D.formationID);assert(!Object.hasOwn(c.D,"circleID")&&!Object.hasOwn(c.provision,"circleID")&&c.path==="/v1/formations/"+c.D.formationID);c.circleID="AAECAwQFBgcICQoLDA0ODw";assert.notEqual(c.a.authorizationKey.publicKey,c2.a.authorizationKey.publicKey);
assert.deepEqual(c.D.roster.map(x=>x.memberID),c.D.roster.map(x=>x.memberID).sort());
const {formationContextCommitment:C,rosterCommitment:R,...D}=c.provision;
assert.equal(R,createHash("sha256").update("CirclePost/1/roster-commitment\0"+canonical({descriptor:D,formationContextCommitment:C})).digest("base64url"));
const body=Buffer.from([1,0,255]),messageID="m1.1796190000."+c.D.formationID;
const circlePath="/v1/circles/"+c.circleID;
const req=signedRequest(origin,circlePath+"/messages?atHead=0","POST",c.a,body,messageID,1796190000);
const params=req.headers["Signature-Input"].slice(4);
const pub=createPublicKey({type:"spki",format:"der",key:Buffer.concat([Buffer.from("302a300506032b6570032100","hex"),Buffer.from(c.a.authorizationKey.publicKey,"base64url")])});
const base=['"@method": POST','"@target-uri": '+req.url,'"circlepost-member-id": '+c.a.memberID,'"content-digest";sf: '+req.headers["Content-Digest"],'"content-type": application/octet-stream','"circlepost-message-id": '+messageID,'"@signature-params": '+params].join("\n");
const sig=Buffer.from(req.headers.Signature.slice(5,-1),"base64");
assert(verify(null,Buffer.from(base),pub,sig));assert(!verify(null,Buffer.from(base.replace("?atHead=0","?atHead=1")),pub,sig));assert(!verify(null,Buffer.from(base.replace(messageID,messageID+"x")),pub,sig));
assert.equal(req.headers["Content-Digest"],"sha-256=:"+createHash("sha256").update(body).digest("base64")+":");
const head=signedRequest(origin,circlePath+"/head","GET",c.a,null,null,1796190000);
assert(!Object.hasOwn(head.headers,"Content-Type"));assert(!Object.hasOwn(head.headers,"Content-Digest"));
assert.notEqual(head.headers["Signature-Input"],signedRequest(origin,circlePath+"/head","GET",c.a,null,null,1796190000).headers["Signature-Input"]);
const localTransport=async r=>{
 const response=await worker.fetch(new Request(r.url,{method:r.method,headers:r.headers,body:r.body??undefined}),new Proxy({},{get(){throw new Error("unexpected storage");}}));
 return {status:response.status,type:response.headers.get("content-type").split(";")[0],json:await response.json(),cacheControl:response.headers.get("cache-control"),challenge:response.headers.get("www-authenticate")};
};
const scaffold=await runProviderProbes({origin,transport:localTransport,fixture,version,allowWrites:true});
assert.equal(scaffold.find(x=>x.id==="discovery").status,"FAIL");
assert.equal(scaffold.find(x=>x.id==="welcome-negative").status,"PASS");
assert(scaffold.slice(2).every(p=>p.status==="NOT_RUN"));
const mockPublic=async r=>r.url.endsWith("/v1/capabilities")?{status:200,type:"application/json",json:fixture,cacheControl:"no-store"}:{status:404,type:"application/problem+json",cacheControl:"no-store",json:{type:"about:blank",title:"Resource not found.",status:404,code:"circlepost.resource_not_found"}};
let requests=0;
const readOnly=await runProviderProbes({origin,fixture,version,transport:async r=>{requests++;assert.equal(r.method,"GET");assert.deepEqual(r.headers,{"Cache-Control":"no-store, no-cache"});return mockPublic(r);}});
assert.equal(requests,2);assert(readOnly.slice(2).every(p=>p.status==="NOT_RUN"));
assert.equal(caseResults(manifest,"provider",readOnly).find(x=>x.id==="CP-G001").status,"NOT_RUN");
// Independent synthetic HTTP test double exercises harness success and failure branches.
// Its responses are never imported into a real provider report.
function syntheticTransport({badReceipt=false,cap=fixture}={}){
 let provision=null,active=false,closed=false,confirmed=new Set(),departed=new Set(),log=[],nonces=new Set(),abortCalls=0,leaveCalls=0;
 const good=(status,json)=>({status,type:"application/json",json,cacheControl:"no-store"});
 const problem=(status,code)=>({status,type:"application/problem+json",cacheControl:"no-store",challenge:status===401?'CirclePost-Signature realm="circlepost-v1"':null,json:{type:"about:blank",title:"test",status,code}});
 const member=r=>r.headers["CirclePost-Member-ID"];
 const f=async r=>{
   const u=new URL(r.url);if(u.pathname==="/v1/capabilities")return good(200,cap);
   if(u.pathname.endsWith("/welcomes"))return problem(404,"circlepost.resource_not_found");
   if(!member(r))return problem(401,"circlepost.authentication_required");
   const who=member(r),p=u.pathname.split("/"),suffix=p.slice(4).join("/");
   const nonce=r.headers["Signature-Input"].match(/;nonce="([^"]+)"/)[1];
   if(nonces.has(who+nonce))return problem(401,"circlepost.nonce_replayed");nonces.add(who+nonce);
   const payload=r.body===null?null:Buffer.from(r.body);
   if(r.method==="PUT"){
     if(p[2]!=="formations")throw new Error("draft.20 provision route");provision={...JSON.parse(payload),circleID:"AAECAwQFBgcICQoLDA0ODw"};return good(201,status("pending"));
   }
   function status(state){return {circleID:provision.circleID,formationID:provision.formationID,rosterCommitment:provision.rosterCommitment,rosterSize:2,confirmationsReceived:confirmed.size,expiresAt:provision.expiresAt,state,formationOutcome:state==="active"?"activated":"pending"};}
   if(["activation","formation-abort"].includes(suffix)&&p[2]!=="formations")throw new Error("draft.20 formation route");
   if(!["activation","formation-abort"].includes(suffix)&&(p[2]!=="circles"||p[3]!==provision.circleID))throw new Error("unpinned circle route");
   if(suffix==="activation"){confirmed.add(who);active=confirmed.size===2;return good(active?200:202,status(active?"active":"pending"));}
   if(suffix==="formation-abort"){abortCalls++;return good(200,{});}
   if(suffix==="leave"){
     leaveCalls++;closed=true;departed.add(who);
     return good(200,{circleID:provision.circleID,memberID:who,state:"closed",closedAt:1796190100,finalHead:String(log.length),departedAt:1796190100,receiptExpiresAt:1796276500});
   }
   if(departed.has(who))return problem(404,"circlepost.resource_not_found");
   if(suffix==="head")return good(200,{state:closed?"closed":"active",head:String(log.length),retentionFloor:"1",minimumRetentionSeconds:cap.retention.minimumSeconds});
   if(suffix==="messages"&&r.method==="POST"){
      if(closed)return problem(410,"circlepost.circle_closed");
      const id=r.headers["CirclePost-Message-ID"],prior=log.find(x=>x.messageID===id&&x.senderMemberID===who);
      const atHead=u.searchParams.get("atHead");
      if(atHead===null||!/^(0|[1-9][0-9]*)$/.test(atHead))return problem(400,"circlepost.invalid_request");
      if(prior)return prior.payload===payload.toString("base64url")&&BigInt(atHead)===BigInt(prior.sequence)-1n?good(200,prior.receipt):problem(409,"circlepost.message_id_conflict");
      if(BigInt(atHead)<BigInt(log.length))return problem(409,"circlepost.head_changed");
      if(BigInt(atHead)>BigInt(log.length))return problem(400,"circlepost.invalid_request");
      const sequence=String(log.length+1),storedAt="2026-12-02T10:00:00Z";
      const receipt={messageID:id,sequence,payloadDigest:{algorithm:"sha-256",value:createHash("sha256").update(payload).digest("base64url")},storedAt};
      log.push({messageID:id,senderMemberID:who,sequence,storedAt,payload:payload.toString("base64url"),receipt});
      return good(201,badReceipt?{...receipt,sequence:"999"}:receipt);
   }
   if(suffix==="messages"&&r.method==="GET"){
     const after=Number(u.searchParams.get("after"));
     if(after>log.length)return problem(400,"circlepost.cursor_ahead");
     return good(200,{messages:log.slice(after).map(({receipt,...x})=>x),nextCursor:String(log.length),headAtRead:String(log.length),retentionFloorAtRead:"1",hasMore:false,stateAtRead:"active"});
   }
   throw new Error("unexpected test request");
 };
 return {transport:f,counts:()=>({abortCalls,leaveCalls})};
}
const fake=syntheticTransport();
const observed=await runProviderProbes({origin,fixture,version,transport:fake.transport,allowWrites:true});
assert(observed.every(p=>p.status==="PASS"),JSON.stringify(observed));
assert.equal(fake.counts().leaveCalls,2);
const alternate=syntheticTransport({cap:configured});
const alternateObserved=await runProviderProbes({origin,fixture,version,transport:alternate.transport,allowWrites:true});
assert(alternateObserved.every(p=>p.status==="PASS"),JSON.stringify(alternateObserved));
assert.equal(alternate.counts().leaveCalls,2);
const mapped=caseResults(manifest,"provider",observed);
assert(mapped.every(c=>c.status==="NOT_RUN"));
assert.equal(mapped.filter(c=>c.observedStatus==="PASS").length,14); // 13 mapped + discovery observation
assert(mapped.filter(c=>c.suite!=="core").every(c=>c.status==="NOT_RUN"));
const bad=syntheticTransport({badReceipt:true});
const failed=await runProviderProbes({origin,fixture,version,transport:bad.transport,allowWrites:true});
assert.equal(failed.find(p=>p.id==="append-receipt").status,"FAIL");
assert.equal(failed.find(p=>p.id==="initial-fetch").status,"NOT_RUN");
assert.equal(bad.counts().leaveCalls,2);
assert.equal(failed.find(p=>p.id==="cleanup").status,"PASS");
const digest="a".repeat(64),provenance={gitCommit:"b".repeat(40),gitTree:"c".repeat(40),dirty:false,manifestSHA256:digest,fixtures:[{path:"fixture",sha256:digest}],sources:[{path:"source",sha256:digest}]};
const time="2026-12-02T10:00:00.000Z";
const paramsReport={mode:"design",provenance,target:null,designResults:manifest.designSuites.map(s=>({id:s.id,status:"PASS",reason:"synthetic harness self-test"})),probes:PROBES.map(id=>notRun(id,"design only")),startedAt:time,finishedAt:time};
const report=assemble(manifest,paramsReport);validateReport(report,manifest);
assert.equal(report.gates.design.status,"PASS");assert.equal(report.gates.core.status,"NOT_RUN");assert(report.cases.every(c=>c.status==="NOT_RUN"));assert.equal(report.certification,"NONE");
for(const mutate of [r=>r.cases.pop(),r=>r.cases[0].status="PASS",r=>r.gates.core.status="PASS",r=>r.certification="CORE",r=>r.probes[0].status="PASS",r=>r.designResults[0].status="INVALID"]){
 const x=structuredClone(report);mutate(x);assert.throws(()=>validateReport(x,manifest));
}
const pr=assemble(manifest,{...paramsReport,mode:"provider",target:{origin,build:"synthetic-test",environment:"isolated-sandbox",buildBinding:"operator-declared-not-independently-verified"},designResults:manifest.designSuites.map(s=>notRun(s.id,"provider mode")),probes:scaffold});
validateReport(pr,manifest);assert.equal(pr.gates.core.status,"NOT_RUN");assert.equal(pr.cases.find(x=>x.id==="CP-G001").observedStatus,"FAIL");assert.equal(pr.certification,"NONE");
// Case adapters: every Core case has an adapter or a reason, observations never
// become a verdict, and the client signs like the portable probes.
validateCoverage(manifest);
{
 const outcome=s=>ADAPTERS.map(a=>({id:a.id,status:s,reason:"synthetic"}));
 for(const s of ["PASS","FAIL","NOT_RUN"]){const rows=caseRows(manifest,outcome(s));assert.equal(rows.length,166);assert(rows.every(r=>r.status==="NOT_RUN"&&r.reason));assert(rows.every(r=>r.observed===(r.adapters.length?s:"NOT_RUN")));}
 for(const bad of ["http://localhost:1","http://10.0.0.1:1","https://127.0.0.1:1","http://127.0.0.1:1/x",undefined])assert.throws(()=>controlOrigin(bad));
 assert.throws(()=>expect({status:401,code:"circlepost.nonce_replayed"},401,"authentication_failed"),/got 401 circlepost.nonce_replayed/);
 const client=new CaseClient({origin}),who=newMember(),payload=Buffer.from([1,2]),id=client.messageID(1796190000),nonce=c.D.formationID;
 const lines=Object.fromEntries(client.proof(who,"POST",circlePath+"/messages?atHead=0",{body:payload,messageID:id,created:1796190000,nonce}));
 const same=signedRequest(origin,circlePath+"/messages?atHead=0","POST",{memberID:who.memberID,authorizationKey:{keyID:who.keyID},privateKey:who.privateKey},payload,id,1796190000).headers;
 const steady=s=>s.replace(/nonce="[^"]+"/,"nonce");
 assert.equal(steady(lines["Signature-Input"]),steady(same["Signature-Input"]));assert.equal(lines["Content-Digest"],same["Content-Digest"]);
 const input=lines["Signature-Input"].slice(4),text=['"@method": POST','"@target-uri": '+origin+circlePath+"/messages?atHead=0",'"circlepost-member-id": '+who.memberID,'"content-digest";sf: '+lines["Content-Digest"],'"content-type": application/octet-stream','"circlepost-message-id": '+id,'"@signature-params": '+input].join("\n");
 const key=createPublicKey({type:"spki",format:"der",key:Buffer.concat([Buffer.from("302a300506032b6570032100","hex"),Buffer.from(who.publicKey,"base64url")])});
 assert(verify(null,Buffer.from(text),key,Buffer.from(lines.Signature.slice(5,-1),"base64")));client.close();
}
// The command line itself in provider mode. Port 1 on loopback refuses the
// connection, so discovery fails and no request leaves this machine.
const scratch=await mkdtemp(join(tmpdir(),"circlepost-runner-"));
try{
 const run=(...a)=>spawnSync(process.execPath,[fileURLToPath(new URL("run-conformance.mjs",import.meta.url)),...a],{encoding:"utf8",timeout:60000});
 const out=join(scratch,"report.json"),target=["--origin","https://localhost:1","--build","self-test","--environment","isolated-sandbox"];
 const refused=run("--mode","provider",...target,"--allow-sandbox-writes","--out",out);
 assert.equal(refused.status,1,refused.stderr);
 const written=JSON.parse(await readFile(out,"utf8"));validateReport(written,manifest);
 assert.equal(written.mode,"provider");assert.equal(written.probes[0].status,"FAIL");assert(written.probes.slice(2).every(p=>p.status==="NOT_RUN"));
 const plain=run("--mode","provider","--origin","http://localhost:1","--out",join(scratch,"unused.json"));
 assert.equal(plain.status,1);assert.match(plain.stderr,/^Invalid invocation: canonical HTTPS origin required/);
}finally{await rm(scratch,{recursive:true,force:true});}
console.log("PASS CP-CF-001: 235 exact catalogue IDs (166 Core, 40 Push, 29 client/MLS), 30 design commands, 19 HTTP probe slots, 13 mapped observable cases; manifest/report negatives, fresh Ed25519/JCS test signing, read-only gate, synthetic success/failure/cleanup, actual local fail-closed Worker rejected; no model promotion.");
console.log("NOT_RUN full external Provider, instrumented operations, native Push, independent review, MLS and restore qualification.");
