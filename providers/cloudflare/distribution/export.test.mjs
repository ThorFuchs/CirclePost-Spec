import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync,writeFileSync,symlinkSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
import {project,writeFresh,safePath} from "./export.mjs";
const root=process.cwd(),commit=process.env.P1_COMMIT,tree=process.env.P1_TREE,raw=readFileSync(process.env.P1_LOCK);
test("two projections match every path and byte",()=>{
 const a=project(root,commit,tree,raw),b=project(root,commit,tree,raw);
 assert.deepEqual(a,b);assert.equal(a.size,16);
});
test("stale commit/tree and altered lock fail closed",()=>{
 assert.throws(()=>project(root,"0".repeat(40),tree,raw));
 assert.throws(()=>project(root,commit,"0".repeat(40),raw));
 const changed=Buffer.from(raw);changed[0]^=1;assert.throws(()=>project(root,commit,tree,changed),/lock digest/);
});
test("export paths exclude traversal, absolute, Git metadata and empty components",()=>{
 for(const p of ["../x","/x","src//x","src/../x",".git/config","src/./x","a\\b"])assert.throws(()=>safePath(p));
});
test("fresh output and strict standalone verification, tamper and extra paths",()=>{
 const temp=mkdtempSync(join(tmpdir(),"circlecloudflare-test-"));
 try{
  const path=join(temp,"package"),out=project(root,commit,tree,raw);
  writeFresh(root,path,out);assert.throws(()=>writeFresh(root,path,out));
  assert.throws(()=>writeFresh(root,join(root,"never-write-here"),out));
  const check=()=>spawnSync(process.execPath,["scripts/verify.mjs","--strict"],{cwd:path}).status;
  assert.equal(check(),0);writeFileSync(join(path,"extra.txt"),"extra");assert.notEqual(check(),0);rmSync(join(path,"extra.txt"));
  const file=join(path,"src/index.ts"),original=readFileSync(file);
  writeFileSync(file,"changed");assert.notEqual(check(),0);rmSync(file);
  const external=join(temp,"outside.ts");writeFileSync(external,original);symlinkSync(external,file);assert.notEqual(check(),0);
 }finally{rmSync(temp,{recursive:true,force:true});}
});
