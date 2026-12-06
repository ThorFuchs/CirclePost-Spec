// Offline packaging only. Does not read Cloudflare, create resources,
// invoke wrangler, send requests, accept private keys or grant deployment.
// Usage: node prepare.mjs <manifest.json> <exact-probe-bundle.mjs> <new-output-dir>
import {readFileSync,writeFileSync,mkdirSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import {canonicalDNSOrigin,PROBE_PATH,PROBE_LIMIT,probeWindow} from "../../src/cloudflare-probe-gate.mjs";
import {syntheticBytes} from "./fixture.mjs";
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const fields=["kind","workerName","backendOrigin","externalOrigin","gatewayCertSHA256","sourceCommit","sourceTree","bundleSHA256","runID","approvalReference","windowUTC","maximumSpendUSD"];
const hex=(s,n)=>typeof s==="string"&&s.length===n&&!/[^0-9a-f]/.test(s);
export function prepareProbe(m,bundle){
 if(!m||typeof m!=="object"||Array.isArray(m)||Object.keys(m).length!==fields.length||!fields.every(k=>Object.hasOwn(m,k))||
  m.kind!=="C034C3_PROBE_ONLY_CANDIDATE"||typeof m.workerName!=="string"||!/^cda-c034c3-probe-[a-z0-9-]{1,30}$/.test(m.workerName)||
  !canonicalDNSOrigin(m.backendOrigin)||!canonicalDNSOrigin(m.externalOrigin)||m.backendOrigin===m.externalOrigin||
  !hex(m.gatewayCertSHA256,64)||!hex(m.sourceCommit,40)||!hex(m.sourceTree,40)||!hex(m.bundleSHA256,64)||!hex(m.runID,24)||
  typeof m.approvalReference!=="string"||!m.approvalReference.trim()||m.approvalReference.length>256||
  !m.windowUTC||typeof m.windowUTC!=="object"||Object.keys(m.windowUTC).length!==2||!probeWindow(m.windowUTC.start,m.windowUTC.end)||
  !Number.isSafeInteger(m.maximumSpendUSD)||m.maximumSpendUSD<0||m.maximumSpendUSD>1000||
  !(bundle instanceof Uint8Array)||bundle.length<1||bundle.length>5*1024*1024||hash(bundle)!==m.bundleSHA256)throw Error("incomplete or inconsistent candidate manifest");
 // Manifest is NOT authority: real owner decision and external resource
 // inventory are checked separately before any operator deploy action.
 const body=syntheticBytes(m.externalOrigin),bodyHash=hash(body);
 const config={name:m.workerName,main:"probe-bundle.mjs",no_bundle:true,find_additional_modules:false,compatibility_date:"2026-07-30",
  workers_dev:false,preview_urls:false,observability:{enabled:false},logpush:false,
  routes:[{pattern:new URL(m.backendOrigin).hostname,custom_domain:true,previews_enabled:false}],
  vars:{CDA_QUALIFICATION_MODE:"C034C3_PROBE_ONLY",CDA_PROBE_BACKEND_ORIGIN:m.backendOrigin,CDA_PROBE_EXTERNAL_ORIGIN:m.externalOrigin,
   CDA_PROBE_GATEWAY_CERT_SHA256:m.gatewayCertSHA256,CDA_PROBE_BODY_SHA256:bodyHash,CDA_PROBE_SOURCE_TREE:m.sourceTree,CDA_PROBE_RUN_ID:m.runID,
   CDA_PROBE_NOT_BEFORE:m.windowUTC.start,CDA_PROBE_NOT_AFTER:m.windowUTC.end},
  durable_objects:{bindings:[{name:"PROBE",class_name:"QualificationProbeObject"}]},
  migrations:[{tag:"v1",new_sqlite_classes:["QualificationProbeObject"]}]};
 const configBytes=Buffer.from(JSON.stringify(config,null,2)+"\n");
 const index={kind:"C034C3_OFFLINE_PACKAGE_NOT_DEPLOYMENT_AUTHORIZATION",sourceCommit:m.sourceCommit,sourceTree:m.sourceTree,
  runID:m.runID,probeURL:m.backendOrigin+PROBE_PATH,positiveProbeLimit:PROBE_LIMIT,manifest:m,
  files:{"wrangler.probe.json":hash(configBytes),"probe-bundle.mjs":hash(bundle),"synthetic-observation.json":bodyHash}};
 return {config,configBytes,body,index};
}
if(process.argv[1]&&resolve(process.argv[1])===new URL(import.meta.url).pathname){
 const [, ,manifestFile,bundleFile,out]=process.argv;
 if(!manifestFile||!bundleFile||!out||existsSync(out))throw Error("provide manifest, pinned bundle, and a new output directory");
 const manifest=JSON.parse(readFileSync(manifestFile,"utf8")),bundle=readFileSync(bundleFile),p=prepareProbe(manifest,bundle);
 mkdirSync(out,{mode:0o700});
 for(const [name,bytes] of [["wrangler.probe.json",p.configBytes],["probe-bundle.mjs",bundle],["synthetic-observation.json",p.body],["qualification-index.json",Buffer.from(JSON.stringify(p.index,null,2)+"\n")]])writeFileSync(join(out,name),bytes,{mode:0o600,flag:"wx"});
 console.log(JSON.stringify({kind:p.index.kind,files:p.index.files}));
}
