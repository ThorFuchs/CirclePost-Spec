import assert from "node:assert/strict";
export const STATUSES=["PASS","FAIL","NOT_RUN"];
export const PROBES=[
 "discovery","welcome-negative","provision","activate","missing-auth","empty-log",
 "append-receipt","replay-nonce","append-conflict","second-append","initial-fetch",
 "exclusive-fetch","repeat-fetch","append-retry","cursor-ahead","leave",
 "append-after-leave","departed-fetch","cleanup"
];
const GROUPS=["core","push","client-mls"];
const digest=/^[a-f0-9]{64}$/;
export function parseCatalogue(text){
 return text.split(/\r?\n/).filter(x=>/^\| CDA-[A-Z]\d{3} \|/.test(x)).map(line=>{
   const parts=line.slice(1,-1).split(" | ").map(x=>x.trim());
   assert.equal(parts.length,3,"catalogue row shape");
   const [id,title,expected]=parts;return {id,title,expected};
 });
}
export function validateManifest(m,catalogue){
 assert.equal(m.schemaVersion,1);
 assert.match(m.protocolVersion,/^0\.1\.0-draft\.\d+$/);
 assert.equal(m.harnessVersion,"0.1.1");
 assert.equal(m.catalogue,"protocol/PROVIDER-CONFORMANCE.md");
 const rows=parseCatalogue(catalogue);
 assert.equal(rows.length,170);
 assert.deepEqual(m.cases.map(({id,title,expected})=>({id,title,expected})),rows);
 assert.equal(new Set(m.cases.map(x=>x.id)).size,rows.length);
 assert.deepEqual(m.retiredIDs,["CDA-W001","CDA-W002","CDA-W003","CDA-W004","CDA-W005"]);
 assert(!m.cases.some(x=>m.retiredIDs.includes(x.id)));
 const ids=m.designSuites.map(x=>x.id);
 assert.equal(ids.length,18);assert.equal(new Set(ids).size,18);
 for(const x of m.designSuites){
   assert(["node","python3"].includes(x.runtime));
   assert.match(x.path,/^scripts\/validate-[a-z0-9-]+\.(mjs|py)$/);
   assert.equal(x.runtime==="node",x.path.endsWith(".mjs"));
 }
 for(const x of m.cases){
   const expected=x.id.startsWith("CDA-F1")||x.id.startsWith("CDA-M")?"client-mls":/^CDA-[PT]/.test(x.id)?"push":"core";
   assert.equal(x.suite,expected);
   assert(["provider-http","instrumented-provider","independent-review","native-integration","client-integration"].includes(x.evidenceRequired));
   assert(Array.isArray(x.relatedDesignSuites));assert(x.relatedDesignSuites.every(id=>ids.includes(id)));
   if(x.automatedProbe){assert.equal(x.suite,"core");assert.equal(x.evidenceRequired,"provider-http");assert(PROBES.includes(x.automatedProbe));assert(!["discovery","cleanup","welcome-negative"].includes(x.automatedProbe));}
 }
 assert.deepEqual(Object.fromEntries(GROUPS.map(g=>[g,m.cases.filter(c=>c.suite===g).length])),{core:116,push:34,"client-mls":20});
}
export function notRun(id,reason){return {id,status:"NOT_RUN",reason};}
export function summarize(rows){
 const counts={PASS:0,FAIL:0,NOT_RUN:0};
 for(const r of rows){assert(STATUSES.includes(r.status));counts[r.status]++;}
 return {status:counts.FAIL?"FAIL":counts.NOT_RUN||!rows.length?"NOT_RUN":"PASS",counts};
}
export function caseResults(manifest,mode,probes){
 const lookup=new Map(probes.map(p=>[p.id,p]));
 return manifest.cases.map(c=>{
   if(mode==="design")return {...notRun(c.id,"design evidence is not normative provider/client case execution"),suite:c.suite};
   if(c.id==="CDA-G001"&&lookup.get("discovery")?.status==="FAIL")return {id:c.id,suite:c.suite,status:"FAIL",reason:"public capability discovery failed",probe:"discovery"};
   const p=c.automatedProbe?lookup.get(c.automatedProbe):undefined;
   if(p&&p.status!=="NOT_RUN")return {id:c.id,suite:c.suite,status:p.status,reason:p.status==="PASS"?"implemented HTTP assertions passed":"implemented HTTP assertions failed",probe:p.id};
   return {...notRun(c.id,p?.reason??(c.id==="CDA-G001"?"discovery shape observed only; truth of declared capabilities unqualified":"required case adapter or independent evidence not executed")),suite:c.suite};
 });
}
export function assemble(manifest,{mode,provenance,target,designResults,probes,startedAt,finishedAt}){
 const cases=caseResults(manifest,mode,probes);
 return {schemaVersion:1,protocolVersion:manifest.protocolVersion,harnessVersion:manifest.harnessVersion,mode,provenance,target,startedAt,finishedAt,
   designResults,probes,cases,gates:{design:summarize(designResults),core:summarize(cases.filter(c=>c.suite==="core")),push:summarize(cases.filter(c=>c.suite==="push")),"client-mls":summarize(cases.filter(c=>c.suite==="client-mls"))},certification:"NONE"};
}
function checkRows(rows,ids){
 assert.deepEqual(rows.map(x=>x.id),ids);
 for(const r of rows){assert(STATUSES.includes(r.status));assert(typeof r.reason==="string"&&r.reason.length>0);}
}
export function validateReport(report,manifest){
 assert.equal(report.schemaVersion,1);assert.equal(report.protocolVersion,manifest.protocolVersion);assert.equal(report.harnessVersion,manifest.harnessVersion);
 assert(["design","provider"].includes(report.mode));assert.equal(report.certification,"NONE");
 assert(Number.isFinite(Date.parse(report.startedAt)));assert(Date.parse(report.finishedAt)>=Date.parse(report.startedAt));
 const p=report.provenance;assert(digest.test(p.manifestSHA256));assert(typeof p.dirty==="boolean");assert.match(p.gitCommit,/^[a-f0-9]{40,64}$/);assert.match(p.gitTree,/^[a-f0-9]{40,64}$/);
 for(const inventory of [p.fixtures,p.sources]){
   assert(inventory.length>0);const names=inventory.map(x=>x.path);assert.equal(new Set(names).size,names.length);assert.deepEqual(names,[...names].sort());assert(inventory.every(x=>digest.test(x.sha256)));
 }
 checkRows(report.designResults,manifest.designSuites.map(s=>s.id));checkRows(report.probes,PROBES);checkRows(report.cases,manifest.cases.map(c=>c.id));
 if(report.mode==="design"){
   assert.equal(report.target,null);assert(report.probes.every(p=>p.status==="NOT_RUN"));
 }else{
   assert(report.target&&typeof report.target.origin==="string"&&typeof report.target.build==="string"&&typeof report.target.environment==="string");
   assert.equal(report.target.buildBinding,"operator-declared-not-independently-verified");
   assert(report.designResults.every(x=>x.status==="NOT_RUN"));
 }
 assert.deepEqual(report.cases,caseResults(manifest,report.mode,report.probes));
 assert.deepEqual(report.gates,{design:summarize(report.designResults),core:summarize(report.cases.filter(c=>c.suite==="core")),push:summarize(report.cases.filter(c=>c.suite==="push")),"client-mls":summarize(report.cases.filter(c=>c.suite==="client-mls"))});
}
