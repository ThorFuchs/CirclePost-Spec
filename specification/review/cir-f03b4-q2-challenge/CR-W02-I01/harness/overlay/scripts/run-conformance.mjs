import {readFile,readdir,writeFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {resolve} from "node:path";
import {assemble,validateManifest,validateReport,PROBES,notRun} from "../protocol/conformance/evidence.mjs";
import {canonicalOrigin,makeHttpTransport,runProviderProbes} from "../protocol/conformance/http-probes.mjs";
const root=fileURLToPath(new URL("../",import.meta.url));
const file=p=>readFile(resolve(root,p));
const json=async p=>JSON.parse(await file(p));
const sha=b=>createHash("sha256").update(b).digest("hex");
function git(args){
 const r=spawnSync("git",args,{cwd:root,encoding:"utf8",timeout:10000,maxBuffer:2*1024*1024});
 if(r.status!==0)throw new Error("git provenance unavailable");
 return r.stdout;
}
function args(argv){
 const out={};
 for(let i=0;i<argv.length;i++){
   const k=argv[i];
   if(!["--mode","--out","--origin","--build","--environment","--allow-sandbox-writes"].includes(k)||Object.hasOwn(out,k))throw new Error("invalid or duplicate option");
   if(k==="--allow-sandbox-writes"){out[k]=true;continue;}
   const v=argv[++i];if(!v||v.startsWith("--"))throw new Error("missing option value");out[k]=v;
 }
 if(!["design","provider"].includes(out["--mode"])||!out["--out"])throw new Error("mode and output path required");
 if(out["--mode"]==="design"&&Object.keys(out).some(k=>!["--mode","--out"].includes(k)))throw new Error("design mode does not accept a network target");
 if(out["--mode"]==="provider"){
   canonicalOrigin(out["--origin"]);
   for(const k of ["--build","--environment"])if(!/^[A-Za-z0-9][A-Za-z0-9 ._:/@+-]{0,127}$/.test(out[k]??""))throw new Error("safe declared build and environment required");
   if(out["--allow-sandbox-writes"]&&out["--environment"]!=="isolated-sandbox")throw new Error("writes require isolated-sandbox environment");
 }
 return out;
}
async function provenance(manifestBytes){
 const commit=git(["rev-parse","HEAD"]).trim(),tree=git(["rev-parse","HEAD^{tree}"]).trim();
 const dirty=git(["status","--porcelain","--untracked-files=normal"]).length>0;
 const tracked=git(["ls-files","-z"]).split("\0").filter(Boolean);
 const paths=(await readdir(resolve(root,"protocol/fixtures"))).filter(x=>x.endsWith(".json")).map(x=>"protocol/fixtures/"+x).sort();
 const inventory=async paths=>Promise.all(paths.map(async path=>({path,sha256:sha(await file(path))})));
 const sources=tracked.filter(p=>/^(scripts\/|protocol\/conformance\/|protocol\/formation\/|security\/|specification\/|providers\/cloudflare\/|\.github\/workflows\/)/.test(p)||["package.json","protocol/PROVIDER-CONFORMANCE.md","protocol/ERROR-CODES.md","protocol/MLS-ENGINE-QUALIFICATION.md"].includes(p)).sort();
 const py=spawnSync("python3",["--version"],{encoding:"utf8",timeout:10000});
 return {gitCommit:commit,gitTree:tree,dirty,manifestSHA256:sha(manifestBytes),fixtures:await inventory(paths),sources:await inventory(sources),runtime:{node:process.version,python:py.status===0?(py.stdout||py.stderr).trim():"unavailable",platform:process.platform,arch:process.arch}};
}
async function design(suites){
 const results=[];
 for(const suite of suites){
   const start=Date.now(),cmd=suite.runtime==="node"?process.execPath:"python3";
   const params=suite.runtime==="node"?["--experimental-transform-types",suite.path]:[suite.path];
   const p=spawnSync(cmd,params,{cwd:root,timeout:120000,maxBuffer:2*1024*1024});
   const stdout=p.stdout??Buffer.alloc(0),stderr=p.stderr??Buffer.alloc(0),success=p.status===0&&!p.error;
   const rec={id:suite.id,status:success?"PASS":"FAIL",reason:success?"design command exited zero":"design command failed or could not complete",exitCode:p.status??null,durationMs:Date.now()-start,stdoutSHA256:sha(stdout),stderrSHA256:sha(stderr),stdout:stdout.subarray(0,16384).toString("utf8"),stderr:stderr.subarray(0,16384).toString("utf8"),logsTruncated:stdout.length>16384||stderr.length>16384||!!p.error};
   results.push(rec);console.log(rec.status+" DESIGN "+suite.id);
   if(!success)console.error(rec.stderr||rec.stdout||rec.reason);
 }
 return results;
}
async function main(){
 const opts=args(process.argv.slice(2)),mode=opts["--mode"],startedAt=new Date().toISOString();
 if(mode!=="design")throw Error("isolated successor harness is design-only");
 const mb=await file("protocol/conformance/manifest.json"),m=JSON.parse(mb);
 validateManifest(m,(await file(m.catalogue)).toString("utf8"));
 const source=await provenance(mb);
 let target=null,designResults,probes;
 if(mode==="design"){
   designResults=await design(m.designSuites);
   probes=PROBES.map(id=>notRun(id,"design run performs no external Provider execution"));
 }else{
   target={origin:opts["--origin"],build:opts["--build"],environment:opts["--environment"],buildBinding:"operator-declared-not-independently-verified",sandboxWrites:opts["--allow-sandbox-writes"]===true};
   designResults=m.designSuites.map(s=>notRun(s.id,"provider run does not execute local design commands"));
   const fixture=await json("protocol/fixtures/capabilities-core.json");
   probes=await runProviderProbes({origin:target.origin,transport:makeHttpTransport(target.origin),fixture,version:m.protocolVersion,allowWrites:target.sandboxWrites});
   for(const p of probes)console.log(p.status+" PROBE "+p.id);
 }
 const report=assemble(m,{mode,provenance:source,target,designResults,probes,startedAt,finishedAt:new Date().toISOString()});
 validateReport(report,m);
 await writeFile(resolve(opts["--out"]),JSON.stringify(report,null,2)+"\n",{flag:"wx",mode:0o600});
 console.log("GATES "+JSON.stringify(report.gates)+"; certification NONE");
 if(mode==="design")process.exitCode=report.gates.design.status==="PASS"?0:1;
 else process.exitCode=probes.some(p=>p.status==="FAIL")?1:2; // deliberately incomplete; no automatic certificate
}
main().catch(()=>{console.error("Conformance runner failed; check invocation, checkout, manifest and output path. Raw diagnostics suppressed.");process.exitCode=1;});
