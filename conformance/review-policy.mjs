// AC-05 offline structural/signature/custody verifier. This does not inspect
// semantic truth or prove independence; only out-of-band trusted review
// pins can authenticate human statements. No automatic certification.
import {createHash,createPublicKey,verify} from "node:crypto";
import {isDeepStrictEqual as equal} from "node:util";
import {strictJSON,b64url} from "./wire-policy.mjs";
const check=(x,m="invalid evidence package")=>{if(!x)throw Error(m);};
const own=(o,k)=>Object.hasOwn(o,k);
const obj=o=>o&&typeof o==="object"&&!Array.isArray(o);
const exact=(o,k)=>obj(o)&&equal(Object.keys(o).sort(),[...k].sort());
const sha=b=>createHash("sha256").update(b).digest("hex");
const digest=s=>typeof s==="string"&&s.length===64&&/^[a-f0-9]{64}$/.test(s);
const git=s=>typeof s==="string"&&[40,64].includes(s.length)&&/^[a-f0-9]+$/.test(s);
const label=s=>typeof s==="string"&&s.length>=1&&s.length<=128&&/^[A-Za-z0-9][A-Za-z0-9 ._:/@+-]*$/.test(s)&&s===s.trim();
const reason=s=>typeof s==="string"&&s.length>=1&&s.length<=512&&!/[\x00-\x1f\x7f]/.test(s);
const id=s=>typeof s==="string"&&/^[a-z][a-z0-9-]{0,63}$/.test(s)&&s===s.trim();
const pathOK=s=>typeof s==="string"&&s.length<=256&&/^artifacts\/[A-Za-z0-9_-][A-Za-z0-9_.-]*(\/[A-Za-z0-9_-][A-Za-z0-9_.-]*)*$/.test(s)&&s===s.trim();
const sortedUnique=a=>Array.isArray(a)&&a.every((x,i)=>i===0||a[i-1]<x);
const artifactKinds=new Set(["actual-execution","actual-observation","independent-inspection","actual-discovery"]);
export const MAX_STATEMENT_BYTES=2*1024*1024,MAX_ARTIFACT_BYTES=8*1024*1024,MAX_TOTAL_BYTES=64*1024*1024;
const parse=b=>strictJSON(b,{maxBytes:MAX_STATEMENT_BYTES,maxDepth:16,maxMembers:128,maxItems:4096});
const signedBytes=(domain,b)=>Buffer.concat([Buffer.from(domain+"\0","ascii"),Buffer.from(b)]);
export const EXEC_DOMAIN="CirclePost/1/executor-evidence",REVIEW_DOMAIN="CirclePost/1/reviewer-evidence";
function signature(publicPin,sig,domain,bytes){
 const key=b64url(publicPin,32,32),s=b64url(sig,64,64);
 const der=Buffer.concat([Buffer.from("302a300506032b6570032100","hex"),key]);
 return verify(null,signedBytes(domain,bytes),createPublicKey({type:"spki",format:"der",key:der}),s);
}
function bindingOK(b){
 if(!exact(b,["reviewID","origin","targetID","sourceCommit","sourceTree","buildSHA256","configurationSHA256","environment","scope","clientBuildSHA256","clientConfigurationSHA256","platforms","modes"]))return false;
 try{if(typeof b.origin!=="string"||b.origin.length>512||new URL(b.origin).protocol!=="https:"||new URL(b.origin).origin!==b.origin||!label(b.targetID))return false;}catch{return false;}
 if(!label(b.reviewID)||!git(b.sourceCommit)||!git(b.sourceTree)||!digest(b.buildSHA256)||!digest(b.configurationSHA256)||!label(b.environment)||!["provider","product"].includes(b.scope))return false;
 if(b.scope==="product"?(!digest(b.clientBuildSHA256)||!digest(b.clientConfigurationSHA256)):(b.clientBuildSHA256!==null||b.clientConfigurationSHA256!==null))return false;
 return sortedUnique(b.platforms)&&sortedUnique(b.modes)&&b.platforms.every(p=>["apns","fcm"].includes(p))&&b.modes.every(m=>["background-wakeup","generic-alert"].includes(m))&&(b.platforms.length===0)===(b.modes.length===0);
}
// CP-CF-001 section 6.1: applicability follows only from manifest and binding.
export function expectedCells(manifest,b){
 check(bindingOK(b),"invalid binding");
 const cells=[],product=b.scope==="product";
 const add=(c,scope,applies,method=c.evidenceRequired)=>{
  const subject=c.subject??"service";
  if(subject!=="client")cells.push({caseID:c.id,scope,selected:applies,method});
  if(subject!=="service")cells.push({caseID:c.id,scope:scope+":client",selected:applies&&product,method:"client-integration"});
 };
 for(const c of manifest.cases){
  if(c.suite==="core")add(c,"core",true);
  else if(c.suite==="client-mls")cells.push({caseID:c.id,scope:"client-mls",selected:product,method:c.evidenceRequired});
  else if(c.suite==="push"){
   const absent=c.push?.when==="absent";
   if(!b.platforms.length)cells.push(absent?{caseID:c.id,scope:"push:absent",selected:true,method:"provider-http"}:{caseID:c.id,scope:"push:not-selected",selected:false,method:c.evidenceRequired});
   else for(const platform of b.platforms)for(const mode of b.modes)
    add(c,"push:"+platform+":"+mode,!absent&&(c.push?.platforms??[platform]).includes(platform)&&(c.push?.modes??[mode]).includes(mode));
  }else throw Error("unknown manifest suite");
 }
 return cells;
}
export async function verifyReviewPackage({manifestBytes,statementBytes,reviewBytes,executorSignature,reviewerSignature,trust,readArtifact}){
 check(exact(trust,["schemaVersion","manifestSHA256","binding","executorPublicKey","reviewerPublicKey"]),"trust context shape");
 check(trust.schemaVersion===1&&digest(trust.manifestSHA256)&&trust.manifestSHA256===sha(manifestBytes)&&bindingOK(trust.binding),"manifest/trust binding");
 const executor=b64url(trust.executorPublicKey,32,32),reviewer=b64url(trust.reviewerPublicKey,32,32);
 check(!executor.equals(reviewer),"distinct pinned keys required");
 check(statementBytes instanceof Uint8Array&&reviewBytes instanceof Uint8Array&&statementBytes.length<=MAX_STATEMENT_BYTES&&reviewBytes.length<=MAX_STATEMENT_BYTES,"statement bound");
 check(signature(trust.executorPublicKey,executorSignature,EXEC_DOMAIN,statementBytes)&&signature(trust.reviewerPublicKey,reviewerSignature,REVIEW_DOMAIN,reviewBytes),"invalid detached signature");
 // Manifest comes from a separately pinned checkout, not the bundle.
 const m=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(manifestBytes)),s=parse(statementBytes),v=parse(reviewBytes);
 check(exact(s,["schemaVersion","protocolVersion","manifestSHA256","binding","artifacts","cases"]),"executor shape");
 check(s.schemaVersion===1&&s.protocolVersion===m.protocolVersion&&s.manifestSHA256===trust.manifestSHA256&&equal(s.binding,trust.binding),"executor binding");
 check(exact(v,["schemaVersion","reviewID","statementSHA256","targetBindingVerified","scopeAccepted","decisions"]),"review shape");
 check(v.schemaVersion===1&&v.reviewID===trust.binding.reviewID&&v.statementSHA256===sha(statementBytes)&&v.targetBindingVerified===true&&v.scopeAccepted===true,"review binding/acceptance");
 check(Array.isArray(s.artifacts)&&s.artifacts.length>0&&s.artifacts.length<=2048,"artifact inventory");
 const byID=new Map(),paths=new Set();let total=0;
 for(const a of s.artifacts){
  check(exact(a,["id","path","bytes","sha256","kind"])&&id(a.id)&&pathOK(a.path)&&Number.isSafeInteger(a.bytes)&&a.bytes>0&&a.bytes<=MAX_ARTIFACT_BYTES&&digest(a.sha256)&&artifactKinds.has(a.kind)&&!byID.has(a.id)&&!paths.has(a.path),"artifact record");
  total+=a.bytes;check(total<=MAX_TOTAL_BYTES,"bundle byte limit");byID.set(a.id,a);paths.add(a.path);
 }
 const cells=expectedCells(m,trust.binding);
 check(Array.isArray(s.cases)&&s.cases.length===cells.length&&Array.isArray(v.decisions)&&v.decisions.length===cells.length,"complete scope cells");
 const counts={PASS:0,FAIL:0,NOT_RUN:0,NOT_SELECTED:0},referenced=new Set();
 const accepted=[];
 for(let i=0;i<cells.length;i++){
  const c=cells[i],x=s.cases[i],d=v.decisions[i];
  check(exact(x,["caseID","scope","outcome","method","evidenceIDs","reason"])&&x.caseID===c.caseID&&x.scope===c.scope&&reason(x.reason),"case identity/shape");
  check(exact(d,["caseID","scope","decision"])&&d.caseID===c.caseID&&d.scope===c.scope&&["accepted","rejected"].includes(d.decision),"review decision identity");
  check(Array.isArray(x.evidenceIDs)&&x.evidenceIDs.length<=32&&new Set(x.evidenceIDs).size===x.evidenceIDs.length&&x.evidenceIDs.every(k=>byID.has(k)),"case artifact references");
  for(const k of x.evidenceIDs)referenced.add(k);
  if(!c.selected){
    check(x.outcome==="NOT_SELECTED"&&x.method==="scope-review"&&d.decision==="accepted"&&x.evidenceIDs.some(k=>byID.get(k).kind==="actual-discovery"),"unreviewed exclusion");
    counts.NOT_SELECTED++;continue;
  }
  check(["PASS","FAIL","NOT_RUN"].includes(x.outcome),"applicable outcome");
  if(x.outcome==="NOT_RUN"){check(x.method===null,"NOT_RUN method");counts.NOT_RUN++;continue;}
  check(x.method===c.method&&x.evidenceIDs.length>0,"method/evidence required");
  const required=x.method==="independent-review"?"independent-inspection":x.method==="provider-http"?"actual-observation":"actual-execution";
  check(x.evidenceIDs.some(k=>byID.get(k).kind===required),"required actual evidence kind");
  if(d.decision==="rejected"){counts.NOT_RUN++;continue;}
  counts[x.outcome]++;accepted.push({caseID:c.caseID,scope:c.scope,outcome:x.outcome});
 }
 check(referenced.size===byID.size&&[...byID.values()].some(a=>a.kind==="actual-discovery"),"unreferenced artifact or missing discovery witness");
 // Verify exact bytes from a bounded reader, not supplied path/metadata alone.
 for(const a of s.artifacts){const b=await readArtifact(a.path,a.bytes);check(b instanceof Uint8Array&&b.byteLength===a.bytes&&sha(b)===a.sha256,"artifact custody mismatch");}
 const gate=counts.FAIL?"FAIL":counts.NOT_RUN?"NOT_RUN":"PASS";
 return {kind:"review-evidence",gate,counts,accepted,certification:"NONE",independence:"operator-reviewed-not-proven-by-verifier"};
}
