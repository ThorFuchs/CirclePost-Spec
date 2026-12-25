// Client of the case adapters: raw HTTPS requests with exact header lines,
// CP-AP-001 signatures that a test can bend, fresh synthetic Circles, and the
// test control (clock and restart) of a local server. Fresh keys per
// membership; no MLS. Error texts hold only statuses and codes.
import https from "node:https";
import {createHash,generateKeyPairSync,randomBytes,sign} from "node:crypto";
import {readFileSync} from "node:fs";
import {canonical,canonicalOrigin} from "./http-probes.mjs";
import {rawRoute} from "./http-policy.mjs";
import {strictJSON,responseContract,PAGE_BYTES} from "./wire-policy.mjs";
const load=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),"utf8"));
const api=load("../schemas/openapi/circlepost-v1.json"),contract=load("wire-contract.json");
export const MAX_REQUESTS=6000;
export const CHALLENGE='CirclePost-Signature realm="circlepost-v1"';
const OPERATIONS={discovery:"getCapabilities",provision:"provisionCircle",activate:"confirmCircleActivation",abort:"abortCircleFormation",head:"getCircleHead",append:"appendMessage",fetch:"fetchMessages",leave:"leaveCircle","rotation-register":"registerAuthorizationKeyRotation","rotation-confirm":"confirmAuthorizationKeyRotation","push-register":"registerPushSubscription","push-unregister":"unregisterPushSubscription"};
export const randomID=()=>randomBytes(16).toString("base64url");
export const sha256=b=>createHash("sha256").update(b).digest();
export class ObservationError extends Error {}
export function check(ok,text){if(!ok)throw new ObservationError(text);}
export function newKey(){
 const {publicKey,privateKey}=generateKeyPairSync("ed25519");
 return {keyID:randomID(),publicKey:publicKey.export({type:"spki",format:"der"}).subarray(-32).toString("base64url"),privateKey};
}
export const newMember=()=>({memberID:randomID(),...newKey()});

/** The control listener belongs to a test server on this machine and never to a deployment. */
export function controlOrigin(value){
 if(!/^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}$/.test(value??""))throw new Error("the test control must be http://127.0.0.1:<port>");
 return value;
}

export class CaseClient {
 constructor({origin,control=null}){
  this.origin=canonicalOrigin(origin);this.url=new URL(origin);
  this.control=control&&controlOrigin(control);
  this.agent=new https.Agent({keepAlive:true,maxSockets:8});
  this.offset=0;this.requests=0;
  this.violations={headers:[],contract:[]}; // of every response of the run
  this.seen=new Set(); // "operation status" pairs that were checked
 }
 now(){return Math.floor(Date.now()/1000)+this.offset;}
 close(){this.agent.destroy();}

 async #control(path,body){
  if(!this.control)throw new Error("no test control");
  // Keep-alive connections may not survive the restart of the server.
  this.agent.destroy();this.agent=new https.Agent({keepAlive:true,maxSockets:8});
  const r=await fetch(this.control+path,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(body),signal:AbortSignal.timeout(60000)});
  check(r.status===200,"the test control answered "+r.status);
  const {now}=await r.json();check(Number.isSafeInteger(now),"the test control named no time");
  this.offset=now-Math.floor(Date.now()/1000);
 }
 /** Takes over the clock of the server. */
 sync(){return this.control?this.advance(0):Promise.resolve();}
 advance(seconds){return this.#control("/clock",{advanceSeconds:seconds});}
 restart(){return this.#control("/restart",{});}
 /** To the first seconds of the next window, so that a test stays inside one. */
 toNext(window){return this.advance(window-this.now()%window);}

 /** One request with exactly these header lines, plus Host, Connection and Content-Length. */
 async send({method,path,lines=[],body=null}){
  if(++this.requests>MAX_REQUESTS)throw new Error("request budget exceeded");
  const headers=["Host",this.url.host,"Connection","keep-alive"];
  for(const [k,v] of lines)headers.push(k,v);
  if((body!==null||method!=="GET")&&!lines.some(([k])=>/^(content-length|transfer-encoding)$/i.test(k)))headers.push("Content-Length",String(body?.length??0));
  const res=await new Promise((done,fail)=>{
   const q=https.request({host:this.url.hostname,port:this.url.port||443,method,path,headers,agent:this.agent,timeout:20000},r=>{
    const chunks=[];let size=0;
    r.on("data",d=>{size+=d.length;if(size>PAGE_BYTES){q.destroy(new ObservationError("response bound exceeded"));return;}chunks.push(d);});
    r.on("end",()=>done({status:r.statusCode,raw:r.rawHeaders,bytes:Buffer.concat(chunks)}));
    r.on("error",fail);
   });
   q.on("timeout",()=>q.destroy(new ObservationError("no answer in 20 s")));
   q.on("error",fail);q.end(body??undefined);
  }).catch(e=>{throw e instanceof ObservationError?e:new ObservationError(method+": the connection failed ("+(e.code??"no code")+")");});
  return this.#read(method,path,res);
 }
 #read(method,path,{status,raw,bytes}){
  const fields=[];for(let i=0;i<raw.length;i+=2)fields.push([raw[i].toLowerCase(),raw[i+1]]);
  const all=name=>fields.filter(([k])=>k===name).map(([,v])=>v);
  const type=all("content-type")[0]??null,route=rawRoute(method,path);
  const operation=route.kind==="route"?OPERATIONS[route.operation]:undefined,label=(route.operation??"unassigned")+" "+status;
  let json=null;
  if(bytes.length&&/^application\/(problem\+)?json$/.test(type??""))try{json=strictJSON(bytes,{maxBytes:PAGE_BYTES});}catch{this.violations.contract.push(label+": invalid JSON");}
  const cache=all("cache-control"),challenge=all("www-authenticate");
  // A message that the HTTP layer refuses itself needs no Problem body (CP-AP-001 §13).
  const refusedBelow=[400,431].includes(status)&&json===null;
  if(!refusedBelow){
   if(cache.length!==1||cache[0]!=="no-store"||all("etag").length||all("last-modified").length)this.violations.headers.push(label+": cache fields");
   if(status===401?challenge.length!==1||challenge[0]!==CHALLENGE:challenge.length)this.violations.headers.push(label+": challenge");
   if(operation){
    try{responseContract(api,contract,operation,status,type,json,{bytes:bytes.length,cacheControl:cache[0]??null,challenge:challenge[0]??null,retryAfter:all("retry-after")[0]??null,after:route.after,limit:route.limit});this.seen.add(label);}
    catch(e){this.violations.contract.push(label+": "+e.message.slice(0,80));}
   }
  }
  return {status,type,json,code:json?.code??null,retryAfter:all("retry-after")[0]??null};
 }

 /** The header lines of a CP-AP-001 proof. Every option bends one part of it. */
 proof(who,method,path,{body=null,type,messageID=null,created=this.now(),expires=created+120,nonce=randomID(),keyID=who.keyID,privateKey=who.privateKey,tag="circlepost-v1",label="sig",signatureLabel=label,extra="",names=x=>x,params=x=>x,digest}={}){
  const lines=[["CirclePost-Member-ID",who.memberID],["Cache-Control","no-store, no-cache"]];
  const value={'"@method"':method,'"@target-uri"':this.origin+path,'"circlepost-member-id"':who.memberID};
  if(body!==null){
   const ct=type===undefined?(messageID!==null?"application/octet-stream":"application/json"):type;
   const d=digest??"sha-256=:"+sha256(body).toString("base64")+":";
   value['"content-digest";sf']=d;lines.push(["Content-Digest",d]);
   if(ct!==null){value['"content-type"']=ct;lines.push(["Content-Type",ct]);}
  }
  if(messageID!==null){value['"circlepost-message-id"']=messageID;lines.push(["CirclePost-Message-ID",messageID]);}
  const covered=names(Object.keys(value));
  const input="("+covered.join(" ")+")"+params([";created="+created,";expires="+expires,';keyid="'+keyID+'"',';nonce="'+nonce+'"',';tag="'+tag+'"']).join("")+extra;
  const base=[...covered.map(n=>n+": "+(value[n]??"")),'"@signature-params": '+input].join("\n");
  lines.push(["Signature-Input",label+"="+input],["Signature",signatureLabel+"=:"+sign(null,Buffer.from(base),privateKey).toString("base64")+":"]);
  return lines;
 }
 /** `lines` changes the finished header lines, `sent` replaces the body after signing. */
 prepare(who,method,path,{lines=x=>x,sent,...options}={}){
  return {method,path,lines:lines(this.proof(who,method,path,options)),body:sent===undefined?options.body??null:sent};
 }
 signed(...a){return this.send(this.prepare(...a));}

 // ---- operations -----------------------------------------------------------
 newCircle(size=2,{issuedAt=this.now()-2,expiresAt=issuedAt+86400,members=Array.from({length:size},newMember),roster=x=>x}={}){
  const creator=members[0],D={formationProfile:"circlepost-formation-async-v1",formationID:randomID(),deliveryOrigin:this.origin,creatorMemberID:creator.memberID,issuedAt,expiresAt,
   roster:roster([...members].sort((x,y)=>x.memberID<y.memberID?-1:1).map(m=>({memberID:m.memberID,authorizationKey:{keyID:m.keyID,algorithm:"ed25519",publicKey:m.publicKey}})))};
  const C=randomBytes(32).toString("base64url");
  const R=sha256(Buffer.from("CirclePost/1/roster-commitment\0"+canonical({descriptor:D,formationContextCommitment:C}))).toString("base64url");
  return {creator,members,D,body:{...D,formationContextCommitment:C,rosterCommitment:R},confirmation:{formationID:D.formationID,rosterCommitment:R},formation:"/v1/formations/"+D.formationID,circleID:null,get path(){return "/v1/circles/"+this.circleID;}};
 }
 json(x){return Buffer.from(canonical(x));}
 provision(c,o={}){return this.signed(o.who??c.creator,"PUT",c.formation,{body:this.json(c.body),...o});}
 activate(c,who,o={}){return this.signed(who,"POST",c.formation+"/activation",{body:this.json(c.confirmation),...o});}
 abort(c,who,o={}){return this.signed(who,"POST",c.formation+"/formation-abort",{body:this.json(c.confirmation),...o});}
 head(c,who,o={}){return this.signed(who,"GET",c.path+"/head",o);}
 fetch(c,who,after=0,limit=100,o={}){return this.signed(who,"GET",c.path+"/messages?after="+after+"&limit="+limit,o);}
 messageID(issuedAt=this.now()){return "m1."+issuedAt+"."+randomID();}
 append(c,who,atHead,body,{messageID=this.messageID(),...o}={}){return this.signed(who,"POST",c.path+"/messages?atHead="+atHead,{body,messageID,...o});}
 leave(c,who,o={}){return this.signed(who,"POST",c.path+"/leave",o);}
 rotation(c,who,key){return c.path+"/members/"+who.memberID+"/authorization-key-rotations/"+key.keyID;}
 register(c,who,key,o={}){return this.signed(who,"PUT",this.rotation(c,who,key),{body:this.json({algorithm:"ed25519",publicKey:key.publicKey}),...o});}
 confirm(c,who,key,o={}){return this.signed({...key,memberID:who.memberID},"POST",this.rotation(c,who,key)+"/confirm",o);}

 async pending(size=2,options){
  const c=this.newCircle(size,options),r=expect(await this.provision(c),201);
  c.circleID=r.json.circleID;return c;
 }
 async active(size=2){
  const c=await this.pending(size);
  for(const [i,m] of c.members.entries())expect(await this.activate(c,m),i===size-1?200:202);
  return c;
 }
 async say(c,who,atHead,text="x"){return expect(await this.append(c,who,atHead,Buffer.from(text)),201).json;}
 /** Repeats a request in the next minute when its lane is full. Needs the test control. */
 async paced(fn){
  const r=await fn();if(r.code!=="circlepost.rate_limited")return r;
  await this.toNext(60);return fn();
 }
}
/** The answer has this status and, for a problem, one of these codes (without the prefix). */
export function expect(r,status,...codes){
 const got=r.status+(r.code?" "+r.code:"");
 check(r.status===status,"expected "+[status,...codes].join(" ")+", got "+got);
 if(codes.length)check(codes.some(c=>r.code==="circlepost."+c),"expected "+[status,...codes].join(" ")+", got "+got);
 return r;
}
/** One of several allowed answers: [status, code] pairs. */
export function expectAny(r,...pairs){
 check(pairs.some(([s,c])=>r.status===s&&r.code==="circlepost."+c),"expected "+pairs.map(p=>p.join(" ")).join(" or ")+", got "+r.status+(r.code?" "+r.code:""));
 return r;
}
