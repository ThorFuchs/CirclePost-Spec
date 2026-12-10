// S04 local reference provider harness. RESEARCH ONLY — DO NOT DEPLOY.
//
// Serves the existing candidate components over real HTTP/1.1 on the
// loopback interface so that independent clients (the Circle SDK) can run
// two-endpoint Core/Pull interop against them:
//   - NamespaceAdmission (src/namespace-admission.mjs): first provision,
//     CircleID custody;
//   - DeliveryStore (src/delivery-store.mjs): proof verification and
//     admission, activation/abort, head, append, fetch, leave, rotation.
// Storage is Node's built-in SQLite through a Durable Object storage shim,
// not workerd. The listener is plain HTTP on 127.0.0.1; it stands in for a
// TLS edge whose verifier view is the configured external origin (AC-02 as
// amended by CDA-D14). The clock is this host's wall clock, trusted as is.
// No conformance, qualification or deployment claim follows from a run.
import {createServer} from "node:http";
import {mkdtempSync,mkdirSync,readFileSync,existsSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {NamespaceAdmission,initializeFreshNamespace} from "../../src/namespace-admission.mjs";
import {DeliveryStore} from "../../src/delivery-store.mjs";
import {classifyRawTarget} from "../../src/http-auth.mjs";
import {validateServiceOffer} from "../../src/service-offer.mjs";
import {openStorage} from "./node-storage.mjs";

const MAX_BODY=65536+16384;

/** Frozen F1 discovery fixture; the offer is derived from it, never defaulted. */
export function loadCapabilities(file){
 const capabilities=JSON.parse(readFileSync(file,"utf8"));
 if(capabilities.protocol!=="CDA"||capabilities.push?.supported!==false)throw Error("unexpected capabilities fixture");
 return capabilities;
}
export function offerFrom(capabilities,origin){
 const l=capabilities.limits;
 return validateServiceOffer({
  origin,retentionSeconds:l.minimumRetentionSeconds,maxRetainedMessages:l.maxRetainedMessages,
  maxRetainedPayloadBytes:l.maxRetainedPayloadBytes,dataRequestsPerMemberPerMinute:l.dataRequestsPerMemberPerMinute,
  controlRequestsPerMemberPerMinute:l.controlRequestsPerMemberPerMinute,newAppendsPerMemberPerDay:l.newAppendsPerMemberPerDay,
  ...capabilities.namespaceCapacity
 });
}

function problemResponse(status,code){
 const titles={401:"Authentication failed.",404:"Resource not found.",503:"Provider unavailable."};
 const headers={"Cache-Control":"no-store","Content-Type":"application/problem+json"};
 if(status===401)headers["WWW-Authenticate"]='CDA-Signature realm="cda-v1"';
 return new Response(JSON.stringify({type:"about:blank",title:titles[status]??"Request denied.",status,code}),{status,headers});
}
const deniedResponse=r=>problemResponse(r.status,r.code);
function jsonResponse(status,body){
 return new Response(JSON.stringify(body),{status,headers:{"Cache-Control":"no-store","Content-Type":"application/json"}});
}

/**
 * Creates the harness. `origin` is the external CDA origin the clients pin;
 * `dir` holds one SQLite file per Circle plus the namespace file.
 */
export function createProvider({origin,dir,capabilities,clock=()=>Math.floor(Date.now()/1000)}){
 const offer=offerFrom(capabilities,origin);
 const authority=new URL(origin).host;
 mkdirSync(dir,{recursive:true});
 const sample=()=>({now:clock(),trustworthy:true,executionQualified:true});
 const circles=new Map();
 const circleStorage=id=>{
  if(!circles.has(id))circles.set(id,{storage:openStorage(join(dir,"circle-"+id+".sqlite")),store:null});
  return circles.get(id);
 };
 // One store per Circle execution. After a revocation (any unqualified
 // fault) the next request gets a fresh execution, like an object restart.
 const circleStore=id=>{
  const c=circleStorage(id);
  if(!c.store)c.store=new DeliveryStore(c.storage,sample,{circleID:id,offer});
  return c;
 };
 const nsFile=join(dir,"namespace.sqlite"),fresh=!existsSync(nsFile);
 const nsStorage=openStorage(nsFile);
 let namespace=null,ready=null;
 const deliver=async(circleID,envelope)=>{
  const c=circleStore(circleID);
  const result=await c.store.commitReservedFirstProvision(envelope);
  // The committed execution continues serving existing requests.
  if(result?.kind!=="committed-first-provision")c.store=null;
  return result;
 };
 const retire=async circleID=>circleStore(circleID).store.retireCommittedCircle();
 async function openNamespace(){
  if(fresh&&!ready)ready=initializeFreshNamespace(nsStorage,offer,sample);
  await ready;
  if(!namespace){
   namespace=new NamespaceAdmission(nsStorage,offer,sample,deliver,retire);
   const opened=namespace.openExisting();
   if(opened.kind!=="namespace-open"){namespace=null;return null;}
  }
  return namespace;
 }

 async function existing(id,raw){
  const c=circleStore(id);
  try{await c.store.openExisting();}catch{c.store=null;return problemResponse(503,"cda.provider_unavailable");}
  const response=await c.store.handleExistingRequest(raw);
  if(response.status===503)c.store=null;
  return response;
 }

 /** Handles one RawIngress (src/http-auth.d.mts) and returns a Response. */
 async function handle(raw){
  const classified=classifyRawTarget(raw.method,raw.rawTarget);
  if(classified.kind!=="route")return deniedResponse(classified);
  const route=classified.route;
  if(route.kind==="discovery")return jsonResponse(200,capabilities);
  if(route.kind==="push-register"||route.kind==="push-unregister")return problemResponse(404,"cda.resource_not_found");
  const ns=await openNamespace();
  if(!ns)return problemResponse(503,"cda.provider_unavailable");
  const found=ns.lookup(route.circleID);
  if(found.kind!=="namespace-custody"){namespace=null;return deniedResponse(found);}
  if(found.phase==="committed")return existing(route.circleID,raw);
  if(found.phase==="never-reserved"&&route.kind==="provision"){
   const result=await ns.provision(raw);
   if(result.kind==="provisioned"){
    const {kind,status,...body}=result;
    return jsonResponse(201,{circleID:body.circleID,state:body.state,rosterCommitment:body.rosterCommitment,
     rosterSize:body.rosterSize,confirmationsReceived:body.confirmationsReceived,formationID:body.formationID,
     expiresAt:body.expiresAt,formationOutcome:body.formationOutcome});
   }
   if(result.status===503)namespace=null;
   return deniedResponse(result);
  }
  // No key can be resolved for a Circle that was never committed here.
  if(found.phase==="never-reserved")return problemResponse(401,"cda.authentication_failed");
  return problemResponse(503,"cda.provider_unavailable");
 }

 function close(){
  nsStorage.close();
  for(const c of circles.values())c.storage.close();
 }
 return {handle,close,offer,authority};
}

/** Adapts one Node request to RawIngress, as the TLS edge would. */
async function rawFromNode(req,provider,listenAuthorities){
 const chunks=[];let size=0;
 for await(const chunk of req){
  size+=chunk.length;if(size>MAX_BODY)return null;
  chunks.push(chunk);
 }
 const bytes=Buffer.concat(chunks);
 const headerOccurrences=[];
 for(let i=0;i<req.rawHeaders.length;i+=2){
  let [name,value]=[req.rawHeaders[i],req.rawHeaders[i+1]];
  // The loopback listener stands in for the edge of the external origin.
  if(name.toLowerCase()==="host"&&listenAuthorities.has(value))value=provider.authority;
  headerOccurrences.push([name,value]);
 }
 const hasBody=bytes.length>0||req.headers["content-length"]!==undefined||req.headers["transfer-encoding"]!==undefined;
 return {
  method:req.method,rawTarget:req.url,externalOrigin:provider.offer.origin,
  rawTargetPreserved:true,occurrencesPreserved:true,authorityAgrees:true,framingQualified:true,contentIsExact:true,
  httpVersion:req.httpVersion==="1.1"?"1.1":req.httpVersion,authority:provider.authority,headerOccurrences,
  body:hasBody?new ReadableStream({start(c){if(bytes.length)c.enqueue(new Uint8Array(bytes));c.close();}}):null
 };
}

export function listen(provider,{port=0,host="127.0.0.1",log=()=>{}}={}){
 const listenAuthorities=new Set();
 const server=createServer(async(req,res)=>{
  let response;
  try{
   const raw=await rawFromNode(req,provider,listenAuthorities);
   response=raw?await provider.handle(raw):problemResponse(413,"cda.payload_too_large");
  }catch{
   response=problemResponse(503,"cda.provider_unavailable");
  }
  const body=Buffer.from(await response.arrayBuffer());
  // Wire-level observation only: method, target, status and problem code.
  let code;
  if(response.headers.get("content-type")==="application/problem+json"){try{code=JSON.parse(body).code;}catch{}}
  log({method:req.method,target:req.url,status:response.status,...(code?{code}:{})});
  const headers={};
  response.headers.forEach((v,k)=>{headers[k]=v;});
  headers["content-length"]=String(body.length);
  res.writeHead(response.status,headers);
  res.end(body);
 });
 return new Promise(resolve=>server.listen(port,host,()=>{
  const actual=server.address().port;
  for(const name of [host,"localhost"])listenAuthorities.add(name+":"+actual);
  resolve({server,port:actual});
 }));
}

// Command line: node server.mjs [--origin https://...] [--port N] [--dir path]
if(import.meta.url===`file://${process.argv[1]}`){
 const arg=name=>{const i=process.argv.indexOf("--"+name);return i>0?process.argv[i+1]:undefined;};
 const origin=arg("origin")??"https://provider.example:8443";
 const dir=arg("dir")??mkdtempSync(join(tmpdir(),"cda-s04-"));
 const capabilities=loadCapabilities(arg("capabilities")??new URL("../../../../protocol/fixtures/capabilities-core.json",import.meta.url));
 const provider=createProvider({origin,dir,capabilities});
 const {port}=await listen(provider,{port:Number(arg("port")??0),log:entry=>console.log(JSON.stringify({kind:"request",...entry}))});
 // One machine-readable line for the client harness, then serve.
 console.log(JSON.stringify({kind:"cda-s04-local-provider",origin,listen:"http://127.0.0.1:"+port,dir,
  conformance:"NOT_RUN",deployment:"NONE"}));
 const stop=()=>{provider.close();process.exit(0);};
 process.on("SIGINT",stop);process.on("SIGTERM",stop);
}
