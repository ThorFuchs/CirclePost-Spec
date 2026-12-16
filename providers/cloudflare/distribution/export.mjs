// Explicit Git-object projection. No network, publication, deploy or recursive copying.
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import {lstatSync,mkdirSync,readFileSync,realpathSync,writeFileSync,existsSync} from "node:fs";
import {dirname,basename,join,resolve,relative,isAbsolute} from "node:path";
import {fileURLToPath} from "node:url";
const TEMPLATE="providers/cloudflare/distribution/bootstrap/";
const VERSION="0.0.0-scaffold.1";
const LOCK_SHA="7e4d6e0e43b3721445c9a5a8127a0e69380c4d546b3693f673a7abe8e8140c96";
const ARCHIVE_SHA="d8d0429f575e0c40f4e8b4ef37645b6918c25f8a4611abc71327c2be1a3bbf28";
const BASELINE="5c508a811f1d43d269f4cf3e6d70d21ffc8e1a27";
const DRAFT20="5f152fe7ee83fd8ea792842f41aec07d5f9963ad";
const SOURCE_PINS={
 "LICENSE":"261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64",
 "providers/cloudflare/src/index.ts":"b5dc78e91edb9899d00ba1422ae5453a876604ce",
 "providers/cloudflare/src/circle-object.ts":"1e19ed25d093dab736422ffb48e9789586ff1f06",
 "providers/cloudflare/src/cloudflare-types.d.ts":"4f1563177472a870acbc413e38f803e148856c70",
 "providers/cloudflare/tsconfig.json":"d3dda802ecbfdf4312a8422b1ebff2f9d607c2a1"
};
const TEMPLATES=[".gitignore",".node-version","README.md","package.json","wrangler.toml","scripts/build.mjs","scripts/verify.mjs","tests/bootstrap.test.mjs"];
const sha=b=>createHash("sha256").update(b).digest("hex");
const gitBlob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const hex40=x=>typeof x==="string"&&/^[0-9a-f]{40}$/.test(x);
function git(root,...args){
 const r=spawnSync("git",["--no-replace-objects","-C",root,...args],{env:{PATH:process.env.PATH??"",HOME:process.env.HOME??"/",GIT_CONFIG_NOSYSTEM:"1",GIT_CONFIG_GLOBAL:"/dev/null"},maxBuffer:4*1024*1024,timeout:30000});
 assert.equal(r.status,0,"git read failed");return r.stdout;
}
export function safePath(path){
 assert(typeof path==="string"&&/^[A-Za-z0-9._/-]+$/.test(path)&&!path.startsWith("/")&&path.split("/").every(x=>x!==""&&x!=="."&&x!==".."&&x!==".git"),"unsafe export path");return path;
}
function blob(root,commit,path,pin){
 safePath(path);
 const result=git(root,"ls-tree","-z",commit,"--",path).toString("utf8");
 const m=/^100644 blob ([0-9a-f]{40})\t([^\0]+)\0$/.exec(result);
 assert(m&&m[2]===path,"not an exact regular Git blob: "+path);
 if(pin)assert.equal(m[1],pin,"pinned source drift: "+path);
 const data=git(root,"cat-file","blob",m[1]);assert.equal(gitBlob(data),m[1]);
 assert(data.length>0&&data.length<=1024*1024,"invalid source size");
 return {data,blob:m[1]};
}
function validatedLock(raw,pkg){
 assert.equal(sha(raw),LOCK_SHA,"historical Wrangler lock digest mismatch");
 const lock=JSON.parse(raw);
 assert.equal(lock.lockfileVersion,3);assert.equal(lock.requires,true);
 assert.deepEqual(lock.packages[""].dependencies,pkg.dependencies);
 assert.equal(lock.packages["node_modules/wrangler"].version,"4.171.0");
 for(const [path,v] of Object.entries(lock.packages)){
  if(!path)continue;safePath(path.replace(/@/g,"_"));assert(path.startsWith("node_modules/"));
  assert.equal(typeof v.version,"string");
  const u=new URL(v.resolved);assert.equal(u.origin,"https://registry.npmjs.org");assert(!u.username&&!u.password&&!u.search&&!u.hash);
  assert(/^sha512-[A-Za-z0-9+/]+={0,2}$/.test(v.integrity));assert(!v.link);
 }
 // Preserve every resolved package record; only root metadata changes.
 lock.name=pkg.name;lock.version=pkg.version;
 Object.assign(lock.packages[""],{name:pkg.name,version:pkg.version,engines:pkg.engines});
 return Buffer.from(JSON.stringify(lock,null,2)+"\n");
}
export function project(root,commit,tree,raw){
 assert(hex40(commit)&&hex40(tree),"full exact Git commit and tree required");
 assert.equal(git(root,"rev-parse","HEAD").toString().trim(),commit,"checkout mismatch");
 assert.equal(git(root,"rev-parse",commit+"^{tree}").toString().trim(),tree,"tree mismatch");
 assert.equal(git(root,"status","--porcelain","--untracked-files=all").length,0,"dirty canonical checkout");
 git(root,"merge-base","--is-ancestor",BASELINE,commit);
 assert.equal(git(root,"rev-parse",commit+":specification/review/cir-f03b4-q2-challenge/CR-W02-I01/draft.20").toString().trim(),DRAFT20,"draft.20 source drift");
 const out=new Map(),origins=new Map();
 function add(path,data,origin){
  safePath(path);assert(!out.has(path));out.set(path,data);origins.set(path,origin);
 }
 for(const [path,pin] of Object.entries(SOURCE_PINS)){
  const v=blob(root,commit,path,pin),dest=path==="LICENSE"?path:path.slice("providers/cloudflare/".length);
  add(dest,v.data,{sourcePath:path,sourceBlob:v.blob});
 }
 for(const path of TEMPLATES){
  const v=blob(root,commit,TEMPLATE+path);
  add(path,v.data,{sourcePath:TEMPLATE+path,sourceBlob:v.blob});
 }
 const pkg=JSON.parse(out.get("package.json"));
 assert.equal(pkg.name,"circlecloudflare");assert.equal(pkg.version,VERSION);assert.deepEqual(pkg.dependencies,{wrangler:"4.171.0"});
 add("package-lock.json",validatedLock(raw,pkg),{origin:"historical-pinned-Wrangler-lock",originalSHA256:LOCK_SHA});
 const manifest={kind:"CIRCLECLOUDFLARE_BOOTSTRAP_NOT_DEPLOYMENT_AUTHORIZATION",version:VERSION,sourceCommit:commit,sourceTree:tree,sourceBaseline:BASELINE,protocol:{root:"0.1.0-draft.19",candidate:"0.1.0-draft.20",candidateTree:DRAFT20,compatibility:"NOT_QUALIFIED"},toolchain:{node:"22.16.0",npm:"10.9.2",wrangler:"4.171.0"},lockOrigin:{artifactID:15987212211,runID:47648060638,archiveSHA256:ARCHIVE_SHA,member:"probe-wrangler-package-lock.json",memberSHA256:LOCK_SHA},externalExecutionAuthorized:false,conformance:"NOT_RUN",files:[...out.keys()].sort().map(path=>({path,bytes:out.get(path).length,sha256:sha(out.get(path)),...origins.get(path)}))};
 add("release-manifest.json",Buffer.from(JSON.stringify(manifest,null,2)+"\n"),null);
 add("SHA256SUMS",Buffer.from([...out.keys()].sort().map(p=>sha(out.get(p))+"  "+p+"\n").join("")),null);
 return out;
}
export function writeFresh(root,requested,out){
 const parent=realpathSync(dirname(resolve(requested))),dest=join(parent,basename(requested));
 const rel=relative(realpathSync(root),dest);
 assert(rel.startsWith("../")||isAbsolute(rel),"output must be outside canonical checkout");
 assert(!existsSync(dest),"output exists");
 mkdirSync(dest,{mode:0o700});
 for(const path of [...out.keys()].sort()){
  safePath(path);const p=join(dest,path);mkdirSync(dirname(p),{recursive:true,mode:0o700});
  writeFileSync(p,out.get(path),{mode:0o600,flag:"wx"});
 }
 return dest;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [commit,tree,lockPath,outPath]=process.argv.slice(2);
 assert.equal(process.argv.length,6,"usage: node export.mjs COMMIT TREE HISTORICAL_LOCK NEW_OUTPUT_DIR");
 const root=git(process.cwd(),"rev-parse","--show-toplevel").toString().trim();
 const st=lstatSync(lockPath);assert(st.isFile()&&st.size>0&&st.size<1024*1024,"regular lockfile required");
 const out=project(root,commit,tree,readFileSync(lockPath)),path=writeFresh(root,outPath,out);
 console.log(JSON.stringify({kind:"CIRCLECLOUDFLARE_EXPORT",status:"PASS",sourceCommit:commit,sourceTree:tree,files:out.size,manifestSHA256:sha(out.get("release-manifest.json")),path,externalExecutionAuthorized:false}));
}
