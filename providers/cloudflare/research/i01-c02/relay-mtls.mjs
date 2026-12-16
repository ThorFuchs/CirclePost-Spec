// Local C.2 witness adapter only. Actual Node HTTPS mTLS authenticates
// the pinned gateway leaf before body consumption or private dispatch.
// This is NOT a Cloudflare transport implementation or public entrypoint.
import {createServer} from "node:https";
import {createHash,timingSafeEqual} from "node:crypto";
import {decodeRelayObservation,MAX_ENVELOPE_BYTES,boundedBytes} from "../../src/relay-envelope.mjs";
import {strictJSON} from "../../src/strict-json.mjs";
const challenge='CDA-Signature realm="cda-v1"';
const origin="https://provider.example";
const plainProblem=(status,code)=>({status,body:Buffer.from(JSON.stringify({type:"about:blank",title:status===404?"Resource not found.":status===503?"Provider unavailable.":"Request denied.",status,code})),headers:{"Cache-Control":"no-store","Content-Type":"application/problem+json"}});
export function createLocalRelayReceiver({key,cert,ca,clientPin,dispatch}){
 if(!Buffer.isBuffer(clientPin)||clientPin.length!==32||typeof dispatch!=="function")throw Error("invalid receiver pin/binding");
 const expected=Buffer.from(clientPin);
 const metrics={accepted:0,dispatched:0,invalid:0,wrongLeaf:0};
 const peerOK=socket=>{
  if(!socket.encrypted||!socket.authorized||socket.isSessionReused()||socket.alpnProtocol!=="http/1.1")return false;
  const raw=socket.getPeerCertificate()?.raw;
  return Buffer.isBuffer(raw)&&timingSafeEqual(createHash("sha256").update(raw).digest(),expected);
 };
 const send=(res,out)=>{
  if(res.destroyed||res.headersSent)return;
  res.writeHead(out.status,{...out.headers,"Content-Length":String(out.body.length),"Connection":"close"});
  res.end(out.body);
 };
 const deny=(res,status=503,code="cda.provider_unavailable")=>send(res,plainProblem(status,code));
 const server=createServer({key,cert,ca,requestCert:true,rejectUnauthorized:true,minVersion:"TLSv1.3",maxVersion:"TLSv1.3",ALPNProtocols:["http/1.1"],
  handshakeTimeout:2000,headersTimeout:3000,requestTimeout:5000,keepAliveTimeout:1,maxHeaderSize:16384},async(req,res)=>{
  if(!peerOK(req.socket)){req.socket.destroy();return;}
  metrics.accepted++;
  // No direct access to private control, genesis, metrics or Circle paths.
  if(req.method!=="POST"||req.url!=="/internal/relay"||req.httpVersion!=="1.1"){metrics.invalid++;deny(res,404,"cda.resource_not_found");return;}
  let started=false;
  try{
   const counts=new Map();
   for(let i=0;i<req.rawHeaders.length;i+=2){
    const k=req.rawHeaders[i].toLowerCase();counts.set(k,(counts.get(k)??0)+1);
   }
   for(const name of ["content-length","content-type","host"])if(counts.get(name)!==1)throw Error("invalid relay header occurrences");
   for(const name of ["transfer-encoding","content-encoding","trailer","expect","upgrade"])if(counts.has(name))throw Error("invalid relay framing");
   if(req.headers["content-type"]!=="application/json"||!/^(0|[1-9][0-9]*)$/.test(req.headers["content-length"]??""))throw Error("invalid relay framing");
   const length=Number(req.headers["content-length"]);
   if(!Number.isSafeInteger(length)||length<1||length>MAX_ENVELOPE_BYTES)throw Error("invalid relay length");
   const chunks=[];let n=0;
   for await(const b of req){n+=b.length;if(n>length||n>MAX_ENVELOPE_BYTES)throw Error("relay body bound");chunks.push(b);}
   if(!req.complete||n!==length||Object.keys(req.trailers).length)throw Error("incomplete relay");
   const bytes=Buffer.concat(chunks,n);
   // Strict shape is not the identity check; mTLS was verified above.
   const observed=decodeRelayObservation(bytes,origin);
   if(req.destroyed&&!req.complete)throw Error("request abandoned");
   metrics.dispatched++;started=true;
   const response=await dispatch(bytes);
   const cap=observed.operation==="fetchMessages"&&response.status===200?1048576:16384;
   const content=Buffer.from(await boundedBytes(response.body,cap));
   if(response.headers.get("cache-control")!=="no-store"||response.status<200||response.status>=600||response.status===206||response.status===304)throw Error("invalid core response");
   const h={"Cache-Control":"no-store"};
   for(const name of ["content-encoding","content-range","etag","last-modified","location","set-cookie","trailer","vary","age","expires","content-location","refresh"])if(response.headers.has(name))throw Error("forbidden core response field");
   const media=response.headers.get("content-type");
   if(content.length){if(media!=="application/json"&&media!=="application/problem+json")throw Error("core response media");
    strictJSON(content,{maxBytes:cap,maxDepth:16,maxMembers:128,maxItems:128});
    h["Content-Type"]=media;
   }else if(media!==null)throw Error("bodyless response has media");
   if(response.status===401){if(response.headers.get("www-authenticate")!==challenge)throw Error("core challenge");h["WWW-Authenticate"]=challenge;}
   else if(response.headers.has("www-authenticate"))throw Error("unexpected challenge");
   const retry=response.headers.get("retry-after");
   if(retry!==null){if(!/^[1-9][0-9]*$/.test(retry)||Number(retry)>7776000||![429,503].includes(response.status))throw Error("retry-after");h["Retry-After"]=retry;}
   else if(response.status===429)throw Error("missing retry-after");
   send(res,{status:response.status,headers:h,body:content});
  }catch{
   metrics.invalid++;
   // Invalid envelope/framing before dispatch is a generic relay error.
   // No internal exception, raw headers, identity or payload diagnostics.
   // After dispatch, failure says nothing about commit/nonacceptance.
   // Preserve the protocol's unknown outcome, never synthesize 400.
   const malformedBeforeDispatch=!started&&req.complete;
   deny(res,malformedBeforeDispatch?400:503,malformedBeforeDispatch?"cda.invalid_request":"cda.provider_unavailable");
  }
 });
 server.on("secureConnection",socket=>{
  if(!peerOK(socket)){metrics.wrongLeaf++;socket.destroy();return;}
  socket.setTimeout(5000,()=>socket.destroy());
 });
 server.on("clientError",(_error,socket)=>socket.destroy());
 server.on("tlsClientError",()=>{});
 server.on("checkContinue",(req,res)=>{req.socket.destroy();});
 server.maxRequestsPerSocket=1;
 server.maxConnections=16;
 return {server,metrics};
}
