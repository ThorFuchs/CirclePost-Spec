// Executes exact candidate Worker bundle in actual local workerd. Synthetic
// request.cf values are intentionally injected by the privileged Miniflare
// host. Never label this as actual Cloudflare mTLS or route isolation.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
import {mkdtempSync,rmSync,readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve,dirname} from "node:path";
import {spawnSync} from "node:child_process";
import worker from "./worker.mjs";
import {prepareProbe} from "./prepare.mjs";
import {decodeRelayObservation} from "../../src/relay-envelope.mjs";
import {PROBE_TARGET,syntheticBytes} from "./fixture.mjs";
import {readProbePolicy,admitProbeTransport,probeFraming,canonicalDNSOrigin,PROBE_PATH,PROBE_LIMIT,probeWindow,withinProbeWindow} from "../../src/cloudflare-probe-gate.mjs";
const require=createRequire(resolve(process.env.CDA_SMOKE_NPM_DIR||".","package.json"));
const {Miniflare}=await import(pathToFileURL(require.resolve("miniflare")).href);
const hash=b=>createHash("sha256").update(b).digest("hex");
const bundle=resolve(process.env.CDA_PROBE_BUNDLE??"missing-probe-bundle.mjs"),code=readFileSync(bundle);
const dir=mkdtempSync(join(tmpdir(),"cda-c034c3-"));
const iso=n=>new Date(Math.floor(n/1000)*1000).toISOString().replace(".000Z","Z");
const now=Date.now(),manifest={
 kind:"C034C3_PROBE_ONLY_CANDIDATE",workerName:"cda-c034c3-probe-ci-only",backendOrigin:"https://relay.example.invalid",externalOrigin:"https://provider.example.invalid",
 gatewayCertSHA256:"ab".repeat(32),sourceCommit:process.env.CDA_PROBE_SOURCE_COMMIT,sourceTree:process.env.CDA_PROBE_SOURCE_TREE,
 bundleSHA256:hash(code),runID:"01".repeat(12),approvalReference:"CI synthetic fixture; NOT deployment authority",
 windowUTC:{start:iso(now-60000),end:iso(now+1800000)},maximumSpendUSD:0};
const checked=[];
const check=(name,fn)=>{fn();checked.push(name);};
const asyncCheck=async(name,fn)=>{await fn();checked.push(name);};
const prepared=prepareProbe(manifest,code),env=prepared.config.vars;
const validCf={tlsVersion:"TLSv1.3",httpProtocol:"HTTP/1.1",tlsClientAuth:{certPresented:"1",certVerified:"SUCCESS",certRevoked:"0",certFingerprintSHA256:manifest.gatewayCertSHA256}};
const url=prepared.index.probeURL,body=prepared.body,headers={"content-type":"application/json","cache-control":"no-store"};
check("exact-offline-config-only-probe-binding",()=>{
 const c=prepared.config;
 assert.equal(c.workers_dev,false);assert.equal(c.preview_urls,false);assert.equal(c.observability.enabled,false);assert.equal(c.logpush,false);assert.equal(c.no_bundle,true);assert.equal(c.find_additional_modules,false);
 assert.deepEqual(c.routes,[{pattern:"relay.example.invalid",custom_domain:true,previews_enabled:false}]);
 assert.deepEqual(c.durable_objects,{bindings:[{name:"PROBE",class_name:"QualificationProbeObject"}]});
 assert.deepEqual(c.migrations,[{tag:"v1",new_sqlite_classes:["QualificationProbeObject"]}]);
 assert.equal(prepared.index.files["probe-bundle.mjs"],hash(code));assert.equal(prepared.index.files["synthetic-observation.json"],hash(body));assert.equal(prepared.index.files["wrangler.probe.json"],hash(prepared.configBytes));
 assert.equal(prepared.index.kind,"C034C3_OFFLINE_PACKAGE_NOT_DEPLOYMENT_AUTHORIZATION");
});
for(const [name,patch] of [
 ["missing-host",{backendOrigin:null}],["same-origins",{backendOrigin:manifest.externalOrigin}],["production-like-name",{workerName:"circle-delivery-api-reference"}],
 ["bad-bundle-hash",{bundleSHA256:"0".repeat(64)}],["missing-approval-reference",{approvalReference:""}],["missing-budget",{maximumSpendUSD:null}],
 ["unbounded-window",{windowUTC:{start:iso(now-60000),end:iso(now+3*3600000)}}],["extra-secret-field",{apiToken:"synthetic-forbidden"}],
 ["uppercase-pin",{gatewayCertSHA256:"AB".repeat(32)}],["wrong-source-tree",{sourceTree:"wrong"}],
])check("offline-reject-"+name,()=>assert.throws(()=>prepareProbe({...manifest,...patch},code)));
check("offline-incomplete-example-rejected",()=>assert.throws(()=>prepareProbe(JSON.parse(readFileSync(new URL("./manifest.example.json",import.meta.url),"utf8")),code)));
check("offline-exact-CLI-package-and-no-overwrite",()=>{
 const input=join(dir,"input.json"),out=join(dir,"candidate");
 writeFileSync(input,JSON.stringify(manifest),{mode:0o600});
 const script=new URL("./prepare.mjs",import.meta.url).pathname;
 const run=()=>spawnSync(process.execPath,[script,input,bundle,out],{encoding:"utf8"});
 const first=run();assert.equal(first.status,0,first.stderr);
 for(const [name,digest] of Object.entries(prepared.index.files))assert.equal(hash(readFileSync(join(out,name))),digest);
 assert.deepEqual(JSON.parse(readFileSync(join(out,"qualification-index.json"),"utf8")),prepared.index);
 assert.notEqual(run().status,0);
});
check("exact-synthetic-observation-parser",()=>{
 assert.deepEqual(body,syntheticBytes(manifest.externalOrigin));
 const v=decodeRelayObservation(body,manifest.externalOrigin);
 assert.equal(v.operation,"appendMessage");assert.equal(v.route.target,PROBE_TARGET);
});
await asyncCheck("direct-candidate-valid-fixed-length-to-private-binding",async()=>{
 const expected={kind:"cda-c034c3-probe-receipt-v1",runID:manifest.runID,sourceTree:manifest.sourceTree,envelopeSHA256:hash(body),count:1};
 let dispatch=0;
 const e={...env,PROBE:{idFromName(name){assert.equal(name,"c034c3-disposable-probe-v1");return name;},get(){return {async fetch(target,init){dispatch++;assert.equal(target,"http://cda-private-probe.invalid/increment");assert.equal(init.body,hash(body));return Response.json(expected);}};}}};
 const req=new Request(url,{method:"POST",headers:{...headers,"content-length":String(body.length)},body});
 Object.defineProperty(req,"cf",{value:validCf});
 const result=await worker.fetch(req,e);assert.equal(result.status,200,await result.clone().text());assert.deepEqual(await result.json(),expected);assert.equal(dispatch,1);
});
check("origin-domain-no-repair",()=>{
 assert(canonicalDNSOrigin(manifest.backendOrigin));
 for(const x of ["http://relay.example.invalid","https://relay.example.invalid/","https://relay.example.invalid:443","https://relay.example.invalid:8443","https://RELAY.example.invalid","https://127.0.0.1","https://[::1]","https://x..example.invalid","https://user@relay.example.invalid"])assert.equal(canonicalDNSOrigin(x),false,x);
});
check("window-exact-boundary",()=>{
 const w=probeWindow(manifest.windowUTC.start,manifest.windowUTC.end),p={window:w};
 assert(!withinProbeWindow(p,w.start-1));assert(withinProbeWindow(p,w.start));assert(withinProbeWindow(p,w.end-1));assert(!withinProbeWindow(p,w.end));
});
check("strict-framing-declared-or-stream",()=>{
 assert.deepEqual(probeFraming({headers:new Headers(headers)}),{length:null});
 assert.deepEqual(probeFraming({headers:new Headers({...headers,"content-length":"123"})}),{length:123});
 for(const value of ["0","01","1, 1","8193","99999999999"])assert.equal(probeFraming({headers:new Headers({...headers,"content-length":value})}),null);
});
await asyncCheck("pre-body-pre-binding-tripwires",async()=>{
 let touched=0;
 const e={...env,get PROBE(){touched++;throw Error("private binding accessed");}};
 const input={method:"POST",url,cf:{},get headers(){touched++;throw Error("headers accessed");},get body(){touched++;throw Error("body accessed");}};
 assert.equal((await worker.fetch(input,e)).status,404);assert.equal(touched,0);
 assert.equal((await worker.fetch(input,{})).status,503);assert.equal(touched,0);
});

let mf;
async function start(bindings=env,persist=join(dir,"state")){
 mf=new Miniflare({modules:true,modulesRoot:dirname(bundle),scriptPath:bundle,compatibilityDate:"2026-07-30",bindings,
  durableObjects:{PROBE:{className:"QualificationProbeObject",useSQLite:true}},durableObjectsPersist:persist});
}
function fixedLengthInit(method,cf,data,h){
 const init={method,headers:{...h},cf};
 if(method!=="GET"&&method!=="HEAD"){
  // Exact bytes plus explicit length for the isolated Node-to-workerd
  // transport. This is a fixed-length witness, NOT relaxation of the
  // deployed outer framing contract or inference from a normalized header.
  init.body=Buffer.from(data);
  init.headers["content-length"]=String(data.byteLength);
 }
 return init;
}
async function request({target=url,method="POST",cf=validCf,data=body,h=headers}={}){
 return mf.dispatchFetch(target,fixedLengthInit(method,cf,data,h));
}
await asyncCheck("local-fixed-length-emulator-boundary-diagnostic",async()=>{
 const diagnostic=new Miniflare({modules:true,compatibilityDate:"2026-07-30",script:`export default {async fetch(r){
 const b=new Uint8Array(await r.arrayBuffer());
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");
 return Response.json({length:r.headers.get("content-length"),transferEncoding:r.headers.get("transfer-encoding"),type:r.headers.get("content-type"),cache:r.headers.get("cache-control"),bytes:b.length,hash});
 }}`});
 try{
  // Preserve the actual emulator behavior of the predecessor input; its
  // failure is not inferred to be a platform defect.
  const before=await (await diagnostic.dispatchFetch(url,{method:"POST",headers,cf:validCf,body})).json();
  const after=await (await diagnostic.dispatchFetch(url,fixedLengthInit("POST",validCf,body,headers))).json();
  console.log(JSON.stringify({kind:"C034C3_LOCAL_EMULATOR_FRAMING_DIAGNOSTIC",predecessor:before,fixedLength:after,syntheticOnly:true}));
  assert.equal(after.bytes,body.length);assert.equal(after.hash,hash(body));
  assert.equal(after.type,"application/json");assert.equal(after.cache,"no-store");
  assert.equal(after.transferEncoding,null);assert.equal(after.length,String(body.length));
 }finally{await diagnostic.dispose();}
});
async function denial(name,status,options){
 await asyncCheck(name,async()=>{
  const r=await request(options),b=await r.json();assert.equal(r.status,status,name+": "+JSON.stringify(b));
  assert.equal(r.headers.get("cache-control"),"no-store");assert.equal(b.kind,undefined);
  assert.equal(b.envelopeSHA256,undefined);assert.equal(b.count,undefined);
 });
}
async function positive(name,count){
 await asyncCheck(name,async()=>{
  const r=await request(),b=await r.json();assert.equal(r.status,200,name+": "+JSON.stringify(b));
  assert.equal(r.headers.get("cache-control"),"no-store");
  assert.deepEqual(b,{kind:"cda-c034c3-probe-receipt-v1",runID:manifest.runID,sourceTree:manifest.sourceTree,envelopeSHA256:hash(body),count});
 });
}
try{
 await start();
 for(const [name,cf] of [
  ["missing-cf-mtls",{}],["missing-certificate", {...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certPresented:"0"}}],
  ["boolean-not-string",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certPresented:true,certVerified:true,certRevoked:false}}],
  ["unverified-none",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certVerified:"NONE"}}],
  ["unverified-failed",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certVerified:"FAILED:unable to get local issuer certificate"}}],
  ["revoked",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certRevoked:"1"}}],
  ["missing-revoked-field",{...validCf,tlsClientAuth:{certPresented:"1",certVerified:"SUCCESS",certFingerprintSHA256:manifest.gatewayCertSHA256}}],
  ["different-same-CA-leaf",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certFingerprintSHA256:"cd".repeat(32)}}],
  ["noncanonical-fingerprint",{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certFingerprintSHA256:manifest.gatewayCertSHA256.toUpperCase()}}],
  ["wrong-tls-version",{...validCf,tlsVersion:"TLSv1.2"}],["wrong-http-protocol",{...validCf,httpProtocol:"HTTP/2"}],
 ])await denial("runtime-identity-"+name,404,{cf});
 await denial("runtime-spoofed-external-headers",404,{cf:{},h:{...headers,"cf-tls-client-auth-cert-verified":"SUCCESS","cf-tls-client-cert-sha256":manifest.gatewayCertSHA256,"x-gateway-identity":"trusted","x-forwarded-host":"relay.example.invalid","client-cert":"synthetic"}});
 for(const [name,target] of [["workers-dev","https://worker.example.workers.dev"+PROBE_PATH],["preview","https://preview.relay.example.invalid"+PROBE_PATH],["alternate-zone","https://other.example.invalid"+PROBE_PATH],["normal-relay",manifest.backendOrigin+"/internal/relay"],["v1-capabilities",manifest.backendOrigin+"/v1/capabilities"],["genesis",manifest.backendOrigin+"/genesis"],["private-binding-path",manifest.backendOrigin+"/increment"],["query",url+"?x=1"]])await denial("runtime-route-"+name,404,{target});
 await denial("runtime-method-get",404,{method:"GET"});
 for(const [name,h] of [["wrong-media",{...headers,"content-type":"text/plain"}],["cacheable",{...headers,"cache-control":"public"}],["compressed",{...headers,"content-encoding":"gzip"}],["cookie",{...headers,cookie:"x=y"}],["conditional",{...headers,"if-none-match":"*"}]])await denial("runtime-framing-"+name,400,{h});
 const bad=new Uint8Array(body);bad[bad.length-2]^=1;
 for(const [name,data] of [["changed-byte",bad],["duplicate-name",new TextEncoder().encode(new TextDecoder().decode(body).slice(0,-1)+',"method":"POST"}')],
  ["caller-trust-flag",new TextEncoder().encode(new TextDecoder().decode(body).slice(0,-1)+',"rawTargetPreserved":true}')],
  ["empty",new Uint8Array(0)],["oversize",new Uint8Array(8193)],["noncanonical-whitespace",new TextEncoder().encode(" "+new TextDecoder().decode(body))]])await denial("runtime-body-"+name,400,{data});
 await positive("first-positive-after-all-denials",1);
 await mf.dispose();mf=null;await start();
 await positive("counter-persists-across-runtime-restart",2);
 await denial("wrong-cert-after-positive",404,{cf:{...validCf,tlsClientAuth:{...validCf.tlsClientAuth,certFingerprintSHA256:"00".repeat(32)}}});
 await positive("denied-request-did-not-charge",3);
 // One shared fixed object under concurrent authorized requests.
 const results=await Promise.all([request(),request(),request()]);
 const values=await Promise.all(results.map(async r=>{assert.equal(r.status,200);return (await r.json()).count;}));
 assert.deepEqual(values.sort((a,b)=>a-b),[4,5,6]);checked.push("concurrent-native-counter");
 for(let i=7;i<=PROBE_LIMIT;i++){
  const r=await request();assert.equal(r.status,200);assert.equal((await r.json()).count,i);
 }
 checked.push("exact-positive-probe-capacity");
 await denial("bounded-counter-exhaustion",503,{});
 await mf.dispose();mf=null;await start();
 await denial("capacity-not-reset-on-restart",503,{});
 await mf.dispose();mf=null;
 // Different environment values cannot attach another run to the same
 // existing counter. No reset. Actual production current-state authority
 // is deliberately outside this disposable probe.
 await start({...env,CDA_PROBE_RUN_ID:"02".repeat(12)});
 await denial("same-object-incompatible-run-id",503,{});
 await mf.dispose();mf=null;
 await start({...env,UNEXPECTED_BINDING:"synthetic"},join(dir,"unexpected"));
 await denial("extra-binding-denied",503,{});
 await mf.dispose();mf=null;
 await start({...env,CDA_PROBE_NOT_BEFORE:iso(now-3600000),CDA_PROBE_NOT_AFTER:iso(now-1800000)},join(dir,"expired"));
 await denial("expired-probe-window",503,{});
 await mf.dispose();mf=null;
 await start({...env,CDA_PROBE_BODY_SHA256:"00".repeat(32)},join(dir,"wrong-body-pin"));
 await denial("configured-body-pin-mismatch",400,{});
 if(process.env.CDA_PROBE_OFFLINE_PACKAGE_DIR){
  const out=process.env.CDA_PROBE_OFFLINE_PACKAGE_DIR;
  mkdirSync(out,{mode:0o700});
  for(const [name,bytes] of [["wrangler.probe.json",prepared.configBytes],["probe-bundle.mjs",code],["synthetic-observation.json",prepared.body],["qualification-index.json",Buffer.from(JSON.stringify(prepared.index,null,2)+"\n")]])writeFileSync(join(out,name),bytes,{mode:0o600,flag:"wx"});
 }
 console.log(JSON.stringify({kind:"C03_4C3A_OFFLINE_PROBE_QUALIFICATION_COMPLETE",checks:checked.length,passed:checked,positiveCounterCap:PROBE_LIMIT,localRuntime:"WORKERD_SQLITE",metadata:"PRIVILEGED_SYNTHETIC_CF",actualCloudflareMTLS:"NOT_RUN",actualDeployment:"NOT_RUN",actualPlatformBindingIsolation:"NOT_RUN",actualConformance:"NOT_RUN"}));
}finally{if(mf)await mf.dispose();rmSync(dir,{recursive:true,force:true});}
