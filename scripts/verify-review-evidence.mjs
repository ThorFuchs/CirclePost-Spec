import {readFile,lstat,realpath,open} from "node:fs/promises";
import {resolve,dirname,join,relative,isAbsolute} from "node:path";
import {fileURLToPath} from "node:url";
import {constants} from "node:fs";
import {strictJSON} from "../protocol/conformance/wire-policy.mjs";
import {verifyReviewPackage,MAX_STATEMENT_BYTES} from "../protocol/conformance/review-policy.mjs";
const repo=fileURLToPath(new URL("../",import.meta.url));
function check(x){if(!x)throw Error("unsafe evidence path or size");}
async function bounded(path,max,exact){
 const f=await open(path,constants.O_RDONLY|constants.O_NOFOLLOW);
 try{
  const s=await f.stat();check(s.isFile()&&s.size<=max&&(exact===undefined||s.size===exact));
  const b=Buffer.alloc(s.size);let pos=0;
  while(pos<b.length){const {bytesRead}=await f.read(b,pos,b.length-pos,pos);check(bytesRead>0);pos+=bytesRead;}
  const extra=Buffer.alloc(1);check((await f.read(extra,0,1,pos)).bytesRead===0);
  return b;
 }finally{await f.close();}
}
async function main(){
 check(process.argv.length===4);const root=await realpath(resolve(process.argv[2])),trustPath=await realpath(resolve(process.argv[3]));
 const rel=relative(root,trustPath);check(rel.startsWith(".."+(process.platform==="win32"?"\\":"/"))||isAbsolute(rel)); // trust outside bundle
 const trust=strictJSON(await bounded(trustPath,MAX_STATEMENT_BYTES),{maxBytes:MAX_STATEMENT_BYTES,maxItems:4096});
 async function safe(p,max,exact){
   const parts=p.split("/");let path=root;
   for(const [i,part] of parts.entries()){
     check(part!==""&&part!==".."&&part!==".");path=join(path,part);const st=await lstat(path);check(!st.isSymbolicLink()&&(i===parts.length-1?st.isFile():st.isDirectory()));
   }
   check(await realpath(path)===path);
   return bounded(path,max,exact);
 }
 const result=await verifyReviewPackage({manifestBytes:await readFile(join(repo,"protocol/conformance/manifest.json")),statementBytes:await safe("statement.json",MAX_STATEMENT_BYTES),reviewBytes:await safe("review.json",MAX_STATEMENT_BYTES),executorSignature:(await safe("statement.sig",86,86)).toString("ascii"),reviewerSignature:(await safe("review.sig",86,86)).toString("ascii"),trust,readArtifact:(p,n)=>safe(p,n,n)});
 console.log(JSON.stringify(result,null,2));process.exitCode=result.gate==="PASS"?0:result.gate==="FAIL"?1:2;
}
main().catch(()=>{console.error("Review package rejected: trust, signature, scope, shape or byte custody failed. No certification.");process.exitCode=1;});
