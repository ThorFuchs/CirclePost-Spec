// CI orchestration only. Ephemeral CA/certificates and Miniflare persist
// directory are removed; never archive private keys or real payload data.
import assert from "node:assert/strict";
import {execFileSync,spawn} from "node:child_process";
import {createHash,X509Certificate} from "node:crypto";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
import {mkdtempSync,rmSync,readFileSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve,dirname} from "node:path";
import {createLocalRelayReceiver} from "./relay-mtls.mjs";
const require=createRequire(resolve(process.env.CDA_SMOKE_NPM_DIR||".","package.json"));
const {Miniflare}=await import(pathToFileURL(require.resolve("miniflare")).href);
const dir=mkdtempSync(join(tmpdir(),"cda-c034c2-"));
let mf,server;
const run=(args)=>execFileSync("openssl",args,{cwd:dir,stdio:["ignore","ignore","pipe"]});
const generate=()=>{
 run(["ecparam","-name","prime256v1","-genkey","-noout","-out","ca.key"]);
 run(["req","-x509","-new","-key","ca.key","-days","1","-subj","/CN=CDA synthetic relay CA","-addext","basicConstraints=critical,CA:TRUE","-addext","keyUsage=critical,keyCertSign,cRLSign","-out","ca.pem"]);
 for(const name of ["backend","gateway","other"]){
  run(["ecparam","-name","prime256v1","-genkey","-noout","-out",name+".key"]);
  run(["req","-new","-key",name+".key","-subj","/CN="+name,"-out",name+".csr"]);
  writeFileSync(join(dir,name+".ext"),"basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage="+(name==="backend"?"serverAuth\nsubjectAltName=IP:127.0.0.1\n":"clientAuth\n"));
  run(["x509","-req","-in",name+".csr","-CA","ca.pem","-CAkey","ca.key","-CAcreateserial","-days","1","-extfile",name+".ext","-out",name+".pem"]);
 }
};
const read=name=>readFileSync(join(dir,name));
try{
 generate();
 const bundle=resolve(process.env.CDA_RELAY_BUNDLE??"missing-relay-bundle.mjs");
 mf=new Miniflare({modules:true,modulesRoot:dirname(bundle),scriptPath:bundle,compatibilityDate:"2026-07-30",
  durableObjects:{RELAY_NS:{className:"RelayNamespaceTestObject",useSQLite:true},RELAY_CIRCLES:{className:"RelayCircleTestObject",useSQLite:true}},durableObjectsPersist:join(dir,"state")});
 const bindings=await mf.getBindings();
 const ns=bindings.RELAY_NS.get(bindings.RELAY_NS.idFromName("cda-c2-only-origin"));
 const privateCall=(path,body)=>ns.fetch("http://private.cda.invalid"+path,{method:"POST",...(body===undefined?{}:{body})});
 assert.equal((await (await privateCall("/genesis")).json()).kind,"namespace-genesis");
 const before=await (await privateCall("/metrics")).json();
 assert.deepEqual(before.records,[]);
 // Even a direct public emulator Worker request cannot dispatch any of
 // the private RPC paths (and cannot initialize or inspect the namespace).
 for(const path of ["/internal/relay","/relay","/genesis","/reserved","/existing","/metrics","/v1/circles/anything"]){
  const res=await mf.dispatchFetch("http://public-worker.invalid"+path,{method:"POST",headers:{"cda-private-circle":"forged"},body:"{}"});
  assert.equal(res.status,404,path);assert.equal(res.headers.get("cache-control"),"no-store");
 }
 assert.deepEqual(await (await privateCall("/metrics")).json(),before);
 const pin=name=>createHash("sha256").update(new X509Certificate(read(name+".pem")).raw).digest();
 const receiver=createLocalRelayReceiver({key:read("backend.key"),cert:read("backend.pem"),ca:read("ca.pem"),clientPin:pin("gateway"),
  dispatch:bytes=>privateCall("/relay",bytes)});
 server=receiver.server;
 await new Promise((ok,fail)=>{server.once("error",fail);server.listen(0,"127.0.0.1",ok);});
 const endpoint="https://127.0.0.1:"+server.address().port+"/internal/relay";
 const child=spawn("go",["test","-count=1","-race","-v","-run","^TestIntegratedMTLS$","./..."],{cwd:resolve(process.env.CDA_GATEWAY_DIR??"providers/ingress-gateway"),env:{...process.env,CDA_RELAY_ENDPOINT:endpoint,CDA_RELAY_CERT_DIR:dir,CDA_RELAY_SERVER_PIN:pin("backend").toString("hex")},stdio:"inherit"});
 const exit=await new Promise((ok,fail)=>{child.once("error",fail);child.once("exit",(code,signal)=>ok({code,signal}));});
 assert.deepEqual(exit,{code:0,signal:null});
 const after=await (await privateCall("/metrics")).json();
 assert.equal(after.records.length,1);assert.equal(after.records[0].phase,"committed");
 assert.notEqual(after.records[0].circle_id,after.records[0].formation_id); // Provider-assigned (CDA-E04)
 assert.deepEqual(after.counts,[{live_count:1}]);
 // Exact lookup/dispatch expectations are independent of TLS acceptance:
 // invalid/missing proof, forged observation and direct public calls do not
 // enter the directory, and an unknown Circle never dispatches a Circle DO.
 assert.equal(after.lookups,14,JSON.stringify(after));assert.equal(after.dispatches,13,JSON.stringify(after));
 assert(receiver.metrics.wrongLeaf>=1);
 console.log(JSON.stringify({kind:"C03_4C2_MTLS_NATIVE_PROVIDER_INTEGRATION_COMPLETE",receiver:receiver.metrics,privateLookups:after.lookups,privateCircleDispatches:after.dispatches,committedCircles:1,publicWorkerDirectDenials:7,clock:"SYNTHETIC_QUALIFIED_SAMPLE",cloudflareProduction:"NOT_RUN",actualConformance:"NOT_RUN"}));
}finally{
 if(server){server.closeAllConnections();await new Promise(ok=>server.close(ok));}
 if(mf)await mf.dispose();
 rmSync(dir,{recursive:true,force:true});
}
