// R3-A: offline qualification controller. No Cloudflare transport, credentials,
// deployment, Wrangler invocation, external HTTP/TLS requests or live authority.
// The existing preflight collector remains the separate GET-only entry point.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,lstatSync,mkdirSync,writeFileSync} from "node:fs";
import {join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {prepareProbe} from "./prepare.mjs";
import {PROBE_LIMIT} from "../../src/cloudflare-probe-gate.mjs";

const MATRIX_BLOB="d71dd0422462a2212a219d3ecfa1be62d04b0ca2";
const MATRIX_URL=new URL("../../../../specification/review/cir-f03b4-q2-challenge/CR-W02-I01/C03-4C3-QUALIFICATION-MATRIX.json",import.meta.url);
const sha=b=>createHash("sha256").update(b).digest("hex");
const gitBlob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const CHECKOUT="503de2b97043195ba04e02a1d8920323e97c368e",TREE="e2380bb5300938a2deede537ea70370e54393afc";
const CANDIDATE="10fff765d2816227fbcbdef9e19de15930cb8517";
const ARCHIVE="d8d0429f575e0c40f4e8b4ef37645b6918c25f8a4611abc71327c2be1a3bbf28";
const BUNDLE="8bcc220d04e0c359b17fce18432e3e100a5e6eed2ff47428b2a778ddd91af4d9";
const OFFLINE="probe-offline-candidate/";
const PINS=Object.freeze({
 "checkout.txt":"ba8bb52a043a617307bf0af6e4f3281a045211b3a5e320f0964c242b411ad81d",
 "probe-import-isolation.log":"306746be23c2d888fcb70c664bb65d939e4175ee3ef2e712c02711df7b01ceed",
 "probe-wrangler-version.txt":"0d3ee9d1e42d5e92e43a1b06afcc12d2a6571b12fbbd91564d4fec09fb5a8e6e",
 "probe-bundle-meta.json":"3f46be1afb00678b1ae9a78895c750a95162c4567ae3b69624a83bcb623ad9a4",
 "probe-bundle.mjs":BUNDLE,
 [OFFLINE+"probe-bundle.mjs"]:BUNDLE,
 [OFFLINE+"wrangler.probe.json"]:"c009f57c45a783b8fb9fbad11931b6a4a9ac450d08052692fce193a1a3d88686",
 [OFFLINE+"synthetic-observation.json"]:"6cad9bbbbecfd2cbbcdb41c5501fb38f702bf24f31437e618a43785e48ecdd8e",
 [OFFLINE+"qualification-index.json"]:"d21efd72316eb6ebb1aebe11445c617d68e25b3d20b7c87db7d79d8703439b5f"
});
const RUN="a4e2c91f8b703c3b20261206";
const HOST="cda-relay-lab-"+RUN.slice(0,12)+".equivetica.app";
const WORKER="cda-c034c3-probe-"+RUN;
const SOURCE="ccb7826ec28a51992b72ae9f591f82a899787626b872a24f9f562977ec5e66d3";
const ZONE_SHA="b0509615d98749ddd4665c772839c05c55d98a41c4d50451a391b9ba601a5561";
const ACCOUNT_SHA="7f67d3076cf9ffaeb85f3f499241789b7a11730df4404d86fa1157d8a1e75fb2";
const MAX_ATTEMPTS=50, MAX_WINDOW_MS=7200000, MAX_SPEND=10;
const isRecord=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const need=(v,code)=>{if(!v)throw Error(code);};
const same=(a,b)=>a.equals(b);
function readBounded(path,limit=5*1024*1024){
 const s=lstatSync(path);need(s.isFile()&&s.size>0&&s.size<=limit,"invalid-local-file");
 const b=readFileSync(path);need(b.length===s.size,"local-file-drift");return b;
}
function matrix(){
 const b=readBounded(MATRIX_URL,65536);
 need(gitBlob(b)===MATRIX_BLOB,"matrix-pin-mismatch");
 const m=JSON.parse(b);
 need(m.kind==="C034C3B_EXTERNAL_QUALIFICATION_MATRIX"&&m.status==="NOT_RUN"&&m.scope==="PROBE_ONLY_NO_CIRCLE_AUTHORITY"&&m.maxPositiveReceipts===PROBE_LIMIT&&m.checks.length===18,"matrix-contract");
 need(new Set(m.checks.map(x=>x.id)).size===18&&m.checks.every((x,i)=>x.id==="C3B-"+String(i+1).padStart(2,"0")&&x.status==="NOT_RUN"),"matrix-case-contract");
 return m;
}
function notRun(m){return m.checks.map(({id})=>({id,status:"NOT_RUN"}));}
function plan(m){
 const candidate={runID:RUN,zone:"equivetica.app",backendOrigin:"https://"+HOST,worker:WORKER,externalOrigin:"https://provider.example.invalid",sourceCandidate:CANDIDATE,sourceCheckout:CHECKOUT,sourceTree:TREE,bundleSHA256:BUNDLE,originalArchiveSHA256:ARCHIVE,matrixBlob:MATRIX_BLOB,wranglerVersion:"4.171.0",maximumSpendUSD:MAX_SPEND,maxAttempts:MAX_ATTEMPTS,maxPositiveReceipts:PROBE_LIMIT,maxWindowSeconds:MAX_WINDOW_MS/1000};
 return {kind:"C034C3B_R3_OFFLINE_PLAN",candidate,planSHA256:sha(JSON.stringify(candidate)),externalExecutionAuthorized:false,liveAdapters:"NOT_IMPLEMENTED",actualCases:notRun(m)};
}
function readArtifact(root){
 const files={};
 for(const [name,pin] of Object.entries(PINS)){
  const b=readBounded(join(root,name));need(sha(b)===pin,"artifact-member-pin-mismatch");files[name]=b;
 }
 const idx=JSON.parse(files[OFFLINE+"qualification-index.json"]);
 need(idx.kind==="C034C3_OFFLINE_PACKAGE_NOT_DEPLOYMENT_AUTHORIZATION"&&idx.sourceCommit===CHECKOUT&&idx.sourceTree===TREE,"artifact-index-identity");
 // Replay the admitted CI-only package with the existing packager. Never turn
 // a synthetic pin or an approvalReference string into a live configuration.
 need(idx.manifest.backendOrigin==="https://relay.example.invalid"&&idx.manifest.externalOrigin==="https://provider.example.invalid","not-ci-offline-manifest");
 const bundle=files["probe-bundle.mjs"],p=prepareProbe(idx.manifest,bundle);
 need(same(p.configBytes,files[OFFLINE+"wrangler.probe.json"])&&same(Buffer.from(p.body),files[OFFLINE+"synthetic-observation.json"])&&same(Buffer.from(JSON.stringify(p.index,null,2)+"\n"),files[OFFLINE+"qualification-index.json"])&&same(bundle,files[OFFLINE+"probe-bundle.mjs"]),"offline-replay-mismatch");
 return {bundle,prepared:p,summary:{pinnedMembers:Object.keys(PINS).length,offlineReplay:"PASS",sourceCheckout:CHECKOUT,sourceTree:TREE,originalArchiveSHA256:ARCHIVE,archiveBytesRead:false,wranglerInvoked:false}};
}
function inspectReport(r){
 const names=["zone","dns","workers","customDomains","zoneWorkerRoutes","durableObjectNamespaces","managedCertificateInventory","managedCAHostnames","zoneRulesetMetadata","accountRulesetMetadata","workersSubscription"];
 need(isRecord(r)&&r.kind==="C034C3B_STUDIO_READONLY_PREFLIGHT_V1"&&r.zone==="equivetica.app"&&r.runID===RUN&&r.backendOrigin==="https://"+HOST&&r.worker===WORKER&&r.sourceSHA256===SOURCE&&r.authorization==="READ_ONLY_PREFLIGHT_ONLY"&&r.externalExecutionAuthorized===false,"preflight-identity");
 const c=r.checks;
 need(isRecord(c)&&Object.keys(c).length===names.length&&names.every(k=>isRecord(c[k])),"preflight-check-inventory");
 need(c.zone.status==="OBSERVED"&&c.zone.zoneIDsha256===ZONE_SHA&&c.zone.accountIDsha256===ACCOUNT_SHA&&c.zone.zoneStatus==="active"&&c.zone.zonePlan==="free","preflight-zone-account");
 const zero=["workers","customDomains","zoneWorkerRoutes","durableObjectNamespaces"];
 const good=r.disposition==="INVENTORY_COLLECTED_REVIEW_REQUIRED"&&names.every(k=>c[k].status!=="BLOCKED")&&c.dns.status==="NO_MATCH_IN_RETURNED_METADATA"&&c.dns.exactOrWildcardRecords===0&&zero.every(k=>c[k].status==="NO_MATCH_IN_RETURNED_METADATA"&&c[k].conflicts===0)&&c.managedCAHostnames.status==="NO_MATCH_IN_RETURNED_METADATA"&&c.managedCAHostnames.matchingAssociations===0&&c.managedCAHostnames.existingAssociationCount===0&&c.managedCertificateInventory.status==="OBSERVED_COUNT_REVIEW_ENTITLEMENT"&&c.managedCertificateInventory.defaultQuotaWouldAllowTwo===true&&c.workersSubscription.status==="OBSERVED_REVIEW_USAGE"&&Array.isArray(c.workersSubscription.workerRelatedSubscriptions)&&c.workersSubscription.workerRelatedSubscriptions.some(s=>s?.ratePlanID==="workers_paid"&&s.state==="Paid"&&s.scope==="account");
 return {inventory:good?"OBSERVED_NO_MATCH":"BLOCKED",groups:names.length,freshness:"RECHECK_REQUIRED",effectiveRules:"OPEN",costBound:"OPEN",serverLeaf:"OPEN",ownerExecutionAuthority:"OPEN",reportAuthenticity:"OWNER_INPUT_NOT_ATTESTED"};
}

// Pure synthetic model. It cannot call a live adapter or accept a real approval.
// Reserve attempts before dispatch; an uncertain result stops the model and
// retains the pending attempt. A negative result alone does not prove no dispatch.
function simulate(m,digest,events){
 let phase="NEW",clock=-1,attempts=0,receipts=0,pending=null,reason=null;
 const seen=new Set(),journal=[],cases=new Set(m.checks.map(c=>c.id));
 const start=1000,end=start+MAX_WINDOW_MS;
 const auth=(e,scope)=>e.approval?.kind==="SIMULATION_ONLY"&&e.approval.scope===scope&&e.approval.planSHA256===digest;
 const inWindow=t=>t>=start&&t<end;
 const halt=code=>{reason??=code;phase="STOPPED";};
 for(const e of events){
  if(phase==="CLEANED")break;
  if(!Number.isSafeInteger(e.at)||e.at<clock){halt("clock-drift");break;}
  clock=e.at;
  if(phase==="STOPPED"&&e.kind!=="teardown")break;
  switch(e.kind){
   case "inspect":
    if(phase!=="NEW"||e.ok!==true)halt("inspection-blocked");else phase="INSPECTED";
    break;
   case "package":
    if(phase!=="INSPECTED"||e.ok!==true)halt("package-blocked");else phase="PACKAGED";
    break;
   case "provision":
    if(phase!=="PACKAGED"||!auth(e,"provision")||!inWindow(clock)||e.costBoundVerified!==true)halt("provision-blocked");else phase="PROVISIONED";
    break;
   case "verify":
    if(phase!=="PROVISIONED"||!inWindow(clock)||e.ok!==true)halt("readback-blocked");else phase="VERIFIED";
    break;
   case "activate":
    if(phase!=="VERIFIED"||!auth(e,"activate")||!inWindow(clock))halt("activation-blocked");else phase="ACTIVE";
    break;
   case "attempt":{
    const group=m.checks.find(c=>c.id===e.caseID)?.group;
    const separate=group==="Boundary"||group==="Revocation"||group==="Pin change";
    if(phase!=="ACTIVE"||!inWindow(clock)||pending||attempts>=MAX_ATTEMPTS||receipts>=PROBE_LIMIT||!cases.has(e.caseID)||!Number.isSafeInteger(e.attemptID)||e.attemptID<1||seen.has(e.attemptID)||!["receipt","denial"].includes(e.expect)||e.costBoundVerified!==true||(separate&&!auth(e,e.caseID))){
     halt("attempt-blocked");break;
    }
    seen.add(e.attemptID);attempts++;pending={attemptID:e.attemptID,caseID:e.caseID,expect:e.expect};
    break;
   }
   case "outcome":
    if(phase!=="ACTIVE"||!pending||e.attemptID!==pending.attemptID||!inWindow(clock)||e.known!==true){halt("outcome-uncertain");break;}
    if(pending.expect==="receipt"&&e.receiptCount===receipts+1&&e.receiptCount<=PROBE_LIMIT){receipts++;pending=null;}
    else if(pending.expect==="denial"&&e.receiptCount===null){pending=null;}
    else halt("unexpected-receipt-or-counter");
    break;
   case "stop":
    halt(pending?"pending-at-stop":"operator-stop");break;
   case "teardown":
    // Cleanup is separately authorized even after expiry; no retry or resumption.
    if(phase!=="STOPPED"||!auth(e,"teardown")||e.ok!==true){halt("teardown-blocked");break;}
    phase="CLEANED";break;
   default:halt("unknown-event");
  }
  journal.push({kind:e.kind,phase,attempts,receipts,reason});
 }
 return {kind:"C034C3B_R3_SYNTHETIC_MODEL_NOT_LIVE_EVIDENCE",phase,reason,attempts,receipts,pending,journal,actualCases:notRun(m),externalExecutionAuthorized:false};
}
function example(m,digest){
 const a=scope=>({kind:"SIMULATION_ONLY",scope,planSHA256:digest});
 return [
  {kind:"inspect",at:1000,ok:true},{kind:"package",at:1001,ok:true},
  {kind:"provision",at:1002,approval:a("provision"),costBoundVerified:true},
  {kind:"verify",at:1003,ok:true},{kind:"activate",at:1004,approval:a("activate")},
  {kind:"attempt",at:1005,attemptID:1,caseID:"C3B-05",expect:"receipt",costBoundVerified:true},
  {kind:"outcome",at:1006,attemptID:1,known:true,receiptCount:1},
  {kind:"attempt",at:1007,attemptID:2,caseID:"C3B-06",expect:"denial",costBoundVerified:true},
  {kind:"outcome",at:1008,attemptID:2,known:true,receiptCount:null},
  {kind:"attempt",at:1009,attemptID:3,caseID:"C3B-14",expect:"receipt",costBoundVerified:true},
  {kind:"outcome",at:1010,attemptID:3,known:true,receiptCount:2},
  {kind:"stop",at:1011},{kind:"teardown",at:1012,approval:a("teardown"),ok:true}
 ];
}
function selftest(m){
 const digest=plan(m).planSHA256,base=example(m,digest),run=events=>simulate(m,digest,events);
 const checks=[];function check(name,fn){fn();checks.push(name);}
 check("matrix-and-plan",()=>{const p=plan(m);assert.equal(p.actualCases.length,18);assert(p.actualCases.every(c=>c.status==="NOT_RUN"));assert.equal(p.externalExecutionAuthorized,false);});
 check("synthetic-staged-bookend",()=>{const r=run(base);assert.equal(r.phase,"CLEANED");assert.equal(r.attempts,3);assert.equal(r.receipts,2);assert(r.actualCases.every(c=>c.status==="NOT_RUN"));assert.equal(r.externalExecutionAuthorized,false);});
 const mutate=(n,change)=>base.map((e,i)=>i===n?{...e,...change}:e);
 for(const [name,n,change,reason] of [
  ["inspection-failure",0,{ok:false},"inspection-blocked"],
  ["package-failure",1,{ok:false},"package-blocked"],
  ["missing-provision-approval",2,{approval:null},"provision-blocked"],
  ["wrong-plan-approval",2,{approval:{...base[2].approval,planSHA256:"wrong"}},"provision-blocked"],
  ["cost-bound-missing",2,{costBoundVerified:false},"provision-blocked"],
  ["readback-failure",3,{ok:false},"readback-blocked"],
  ["missing-activation-approval",4,{approval:null},"activation-blocked"],
  ["wrong-activation-scope",4,{approval:base[2].approval},"activation-blocked"],
  ["unknown-case",5,{caseID:"C3B-99"},"attempt-blocked"],
  ["unadmitted-boundary",5,{caseID:"C3B-15"},"attempt-blocked"],
  ["unadmitted-revocation",5,{caseID:"C3B-16"},"attempt-blocked"],
  ["unadmitted-pin-change",5,{caseID:"C3B-17"},"attempt-blocked"],
  ["cost-drift",5,{costBoundVerified:false},"attempt-blocked"],
  ["expired-window",5,{at:7201000},"attempt-blocked"],
  ["unknown-outcome",6,{known:false},"outcome-uncertain"],
  ["wrong-receipt-counter",6,{receiptCount:2},"unexpected-receipt-or-counter"],
  ["duplicate-attempt",7,{attemptID:1},"attempt-blocked"],
  ["unexpected-negative-receipt",8,{receiptCount:2},"unexpected-receipt-or-counter"],
  ["clock-drift",6,{at:1004},"clock-drift"]
 ])check(name,()=>{const r=run(mutate(n,change));assert.equal(r.phase,"STOPPED");assert.equal(r.reason,reason);assert(r.actualCases.every(c=>c.status==="NOT_RUN"));});
 check("pending-uncertainty-retained",()=>{const r=run(mutate(6,{known:false}));assert.equal(r.pending.attemptID,1);assert.equal(r.attempts,1);assert.equal(r.receipts,0);});
 check("inflight-exclusion",()=>{const r=run([...base.slice(0,6),{...base[7],at:1006}]);assert.equal(r.reason,"attempt-blocked");assert.equal(r.attempts,1);});
 check("cleanup-requires-separate-approval",()=>{const r=run(mutate(12,{approval:base[2].approval}));assert.equal(r.phase,"STOPPED");});
 check("no-resume-after-stop",()=>{const r=run([...base.slice(0,12),{...base[5],at:1012,attemptID:4}]);assert.equal(r.phase,"STOPPED");assert.equal(r.attempts,3);});
 for(const [name,limit,positive] of [["attempt-cap",MAX_ATTEMPTS,false],["receipt-cap",PROBE_LIMIT,true]]){
  check(name,()=>{const e=base.slice(0,5);for(let i=1;i<=limit;i++){e.push({kind:"attempt",at:1004+2*i,attemptID:i,caseID:positive?"C3B-05":"C3B-06",expect:positive?"receipt":"denial",costBoundVerified:true},{kind:"outcome",at:1005+2*i,attemptID:i,known:true,receiptCount:positive?i:null});}e.push({kind:"attempt",at:1006+2*limit,attemptID:limit+1,caseID:"C3B-05",expect:"receipt",costBoundVerified:true});const r=run(e);assert.equal(r.reason,"attempt-blocked");assert.equal(r.attempts,limit);assert.equal(r.receipts,positive?limit:0);});
 }
 const fixture={kind:"C034C3_PROBE_ONLY_CANDIDATE",workerName:"cda-c034c3-probe-offline-test",backendOrigin:"https://relay.example.invalid",externalOrigin:"https://provider.example.invalid",gatewayCertSHA256:"a".repeat(64),sourceCommit:CHECKOUT,sourceTree:TREE,bundleSHA256:sha("synthetic-bundle"),runID:"01".repeat(12),approvalReference:"SIMULATION ONLY",windowUTC:{start:"2026-12-06T12:00:00Z",end:"2026-12-06T13:00:00Z"},maximumSpendUSD:0};
 check("reuse-existing-packager",()=>{const b=Buffer.from("synthetic-bundle"),p=prepareProbe(fixture,b),q=prepareProbe(fixture,b);assert(same(p.configBytes,q.configBytes));assert.equal(p.index.kind,"C034C3_OFFLINE_PACKAGE_NOT_DEPLOYMENT_AUTHORIZATION");assert.equal(p.config.workers_dev,false);assert.equal(p.config.preview_urls,false);assert.equal(p.config.routes[0].previews_enabled,false);assert.deepEqual(p.config.durable_objects.bindings,[{name:"PROBE",class_name:"QualificationProbeObject"}]);assert.throws(()=>prepareProbe(fixture,Buffer.from("wrong-bundle")));});
 return {kind:"C034C3B_R3_OFFLINE_SELF_TEST",status:"PASS",checks,actualCases:notRun(m),actualCloudflareReads:"NOT_RUN",actualCloudflareMutations:"NOT_RUN",externalExecutionAuthorized:false};
}
function output(v){console.log(JSON.stringify(v,null,2));}
function main(){
 const [command,...args]=process.argv.slice(2);
 if(["provision","verify-live","activate","test","revoke","teardown"].includes(command)){output({kind:"C034C3B_R3_LIVE_BLOCK",status:"BLOCKED",reason:"live-adapters-and-authority-not-admitted",externalExecutionAuthorized:false});process.exitCode=2;return;}
 const m=matrix(),p=plan(m);
 if(command==="plan"&&args.length===0)return output(p);
 if(command==="--self-test"&&args.length===0)return output(selftest(m));
 if(command==="simulate"&&args.length===0)return output(simulate(m,p.planSHA256,example(m,p.planSHA256)));
 if(command==="inspect"&&args.length===2){
  const report=JSON.parse(readBounded(args[0],65536)),inventory=inspectReport(report),artifact=readArtifact(args[1]);
  output({...p,kind:"C034C3B_R3_OFFLINE_INSPECTION",inventory,artifact:artifact.summary});
  if(inventory.inventory==="BLOCKED")process.exitCode=2;
  return;
 }
 if(command==="package"&&args.length===2){
  const a=readArtifact(args[0]),out=resolve(args[1]),q=a.prepared;
  mkdirSync(out,{mode:0o700});
  const files={"probe-bundle.mjs":a.bundle,"wrangler.probe.json":q.configBytes,"synthetic-observation.json":q.body,"qualification-index.json":Buffer.from(JSON.stringify(q.index,null,2)+"\n")};
  for(const [name,bytes] of Object.entries(files))writeFileSync(join(out,name),bytes,{mode:0o600,flag:"wx"});
  output({...p,kind:"C034C3B_R3_CI_ONLY_PACKAGE_REPLAY",artifact:a.summary,files:Object.fromEntries(Object.entries(files).map(([k,b])=>[k,sha(b)])),deployable:false});return;
 }
 throw Error("usage-plan-self-test-simulate-inspect-package");
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{main();}catch(e){const code=typeof e?.message==="string"&&/^[a-z][a-z-]{1,80}$/.test(e.message)?e.message:"local-verification-failed";output({kind:"C034C3B_R3_OFFLINE_BLOCK",status:"BLOCKED",reason:code,externalExecutionAuthorized:false});process.exitCode=2;}
}
