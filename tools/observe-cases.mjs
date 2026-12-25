// Runs the case adapters (conformance/case-adapters.mjs) against a Delivery
// Service in an isolated sandbox and reports every Core case with what was
// observed, or why nothing was. It qualifies nothing: the normative status of
// every case stays NOT_RUN.
//
//   node tools/observe-cases.mjs --origin https://localhost:8443 --build <commit> \
//     --environment isolated-sandbox --allow-sandbox-writes \
//     [--control http://127.0.0.1:<port>] [--only id,id] --out report.json
//
// --control is the test clock and restart of a local server. It is moved
// forward by months: use a server that was started only for this run.
// Exit 0: no adapter failed. Exit 1: one failed, or the run could not finish.
import {readFile,writeFile} from "node:fs/promises";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {resolve} from "node:path";
import {validateManifest} from "../conformance/evidence.mjs";
import {canonicalOrigin} from "../conformance/http-probes.mjs";
import {CaseClient,controlOrigin,sha256} from "../conformance/case-client.mjs";
import {ADAPTERS,observe,caseRows} from "../conformance/case-adapters.mjs";
const root=fileURLToPath(new URL("../",import.meta.url)),file=p=>readFile(resolve(root,p));

function options(argv){
 const o={};
 for(let i=0;i<argv.length;i++){
  const k=argv[i];
  if(!["--origin","--build","--environment","--allow-sandbox-writes","--control","--only","--out"].includes(k)||Object.hasOwn(o,k))throw new Error("invalid or duplicate option");
  if(k==="--allow-sandbox-writes"){o[k]=true;continue;}
  const v=argv[++i];if(!v||v.startsWith("--"))throw new Error("missing value of "+k);o[k]=v;
 }
 try{canonicalOrigin(o["--origin"]);}catch{throw new Error("--origin must be a canonical HTTPS origin, such as https://localhost:8443");}
 if(!/^[A-Za-z0-9][A-Za-z0-9 ._:/@+-]{0,127}$/.test(o["--build"]??""))throw new Error("--build must name the build");
 if(o["--environment"]!=="isolated-sandbox"||!o["--allow-sandbox-writes"])throw new Error("the adapters write: --environment isolated-sandbox and --allow-sandbox-writes are required");
 if(o["--control"])controlOrigin(o["--control"]);
 if(!o["--out"])throw new Error("--out is required");
 const only=o["--only"]?.split(",")??null;
 if(only?.some(id=>!ADAPTERS.some(a=>a.id===id)))throw new Error("--only must name adapters: "+ADAPTERS.map(a=>a.id).join(", "));
 return {origin:o["--origin"],build:o["--build"],control:o["--control"]??null,only,out:resolve(o["--out"])};
}
function git(...args){
 const r=spawnSync("git",args,{cwd:root,encoding:"utf8",timeout:10000});
 if(r.status!==0)throw new Error("this checkout has no Git history");
 return r.stdout.trim();
}
async function main(){
 const o=options(process.argv.slice(2)),bytes=await file("conformance/manifest.json"),manifest=JSON.parse(bytes);
 validateManifest(manifest,(await file(manifest.catalogue)).toString("utf8"));
 const fixture=JSON.parse(await file("test-vectors/fixtures/capabilities-core.json"));
 const startedAt=new Date().toISOString(),client=new CaseClient(o);
 let adapters;
 try{adapters=await observe({client,manifest,fixture,only:o.only,log:console.log});}finally{client.close();}
 const cases=caseRows(manifest,adapters),count=s=>cases.filter(c=>c.observed===s).length;
 const observed={PASS:count("PASS"),FAIL:count("FAIL"),NOT_RUN:count("NOT_RUN")};
 await writeFile(o.out,JSON.stringify({schemaVersion:1,kind:"case-observations",protocolVersion:manifest.protocolVersion,
  spec:{gitCommit:git("rev-parse","HEAD"),dirty:git("status","--porcelain")!=="",manifestSHA256:sha256(bytes).toString("hex")},
  target:{origin:o.origin,build:o.build,environment:"isolated-sandbox",testControl:o.control!==null,buildBinding:"operator-declared-not-independently-verified"},
  startedAt,finishedAt:new Date().toISOString(),requests:client.requests,adapters,cases,observed,certification:"NONE"},null,2)+"\n",{flag:"wx",mode:0o600});
 console.log("Core cases observed "+JSON.stringify(observed)+" in "+client.requests+" requests. Normative status of all "+cases.length+": NOT_RUN. Certification NONE.");
 process.exitCode=observed.FAIL?1:0;
}
main().catch(e=>{console.error("The observation could not run: "+(e.code==="EEXIST"?"the output file exists":e.message));process.exitCode=1;});
