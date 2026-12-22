// AC-02 design oracle. Not a raw HTTP parser, cryptographic verifier,
// production edge, actual runtime current-state/transaction implementation.
export const CHALLENGE='CirclePost-Signature realm="circlepost-v1"';
const id=s=>typeof s==="string"&&s.length===22&&/^[A-Za-z0-9_-]{21}[AQgw]$/.test(s);
const receipts=new Set(["receipts","delivery-receipts","read-receipts","endpoint-receipts","acknowledgements","acks","cursors","read-markers"]);
const DEFAULT_R=7776000; // one regression offer, not a fixed contract
const MAX_SECOND=253402300799;
function uint64(s,head=false){return typeof s==="string"&&s.length<=20&&/^(0|[1-9][0-9]*)$/.test(s)&&s===s.trim()&&BigInt(s)<=(head?18446744073709551614n:18446744073709551615n);}
const unavailable=()=>deny(503,"delivery_service_unavailable");
const invalid=()=>deny(400,"invalid_request");
const unknown=()=>deny(401,"authentication_failed");
const missing=()=>deny(404,"resource_not_found");
const inactive=()=>deny(403,"authorization_key_inactive");
const forbidden=()=>deny(403,"member_not_authorized");
export function deny(status,code){return {kind:"deny",status,code:"circlepost."+code,headers:responseHeaders(status)};}
export function responseHeaders(status){return {"Cache-Control":"no-store",...(status===401?{"WWW-Authenticate":CHALLENGE}:{})};}
const routes=[
 ["GET",["v1","capabilities"],"discovery"],
 // Formation operations are addressed by the client FormationID.
 ["PUT",["v1","formations",":formation"],"provision"],
 ["POST",["v1","formations",":formation","activation"],"activate"],
 ["POST",["v1","formations",":formation","formation-abort"],"abort"],
 // Optional CP-CA-001 issuance; no CirclePost proof.
 ["POST",["v1","admission","tokens"],"admission-issue"],
 ["GET",["v1","circles",":circle","head"],"head"],
 ["POST",["v1","circles",":circle","messages"],"append"],
 ["GET",["v1","circles",":circle","messages"],"fetch"],
 ["POST",["v1","circles",":circle","leave"],"leave"],
 ["PUT",["v1","circles",":circle","members",":member","authorization-key-rotations",":key"],"rotation-register"],
 ["POST",["v1","circles",":circle","members",":member","authorization-key-rotations",":key","confirm"],"rotation-confirm"],
 ["PUT",["v1","circles",":circle","push-subscriptions",":subscription"],"push-register"],
 ["DELETE",["v1","circles",":circle","push-subscriptions",":subscription"],"push-unregister"]
];
export function rawRoute(method,target){
 if(typeof target!=="string"||target.length>4096)return deny(414,"invalid_request");
 const pieces=target.split("?"),path=pieces[0],query=pieces[1];
 if(pieces.length>2||!/^\/[A-Za-z0-9_/-]+$/.test(path)||path.includes("//")||
    /[^A-Za-z0-9_/-]/.test(path)||query!==undefined&&(!query||/[^A-Za-z0-9_=&-]/.test(query)))return invalid();
 const seg=path.slice(1).split("/");
 if(seg[0]==="v1"&&seg[1]==="circles"&&seg[2]&&
   ((seg[3]==="welcomes"&&(seg.length===4||seg.length===5&&seg[4]===""))||seg.slice(3).some(s=>receipts.has(s))))return missing();
 for(const [m,pattern,operation] of routes){
  if(method!==m||pattern.length!==seg.length||!pattern.every((s,i)=>s.startsWith(":")||s===seg[i]))continue;
  const params={};for(let i=0;i<pattern.length;i++)if(pattern[i].startsWith(":")){
   if(!id(seg[i]))return invalid();params[pattern[i].slice(1)]=seg[i];
  }
  if(operation==="fetch"){
   const match=/^after=(0|[1-9][0-9]*)(?:&limit=([1-9][0-9]*))?$/.exec(query??"");
   if(!match||match[0]!==query)return invalid();
   if(!uint64(match[1]))return invalid();
   const digits=match[2]??"100";const limit=digits.length>3?100:Math.min(100,Number(digits));return {kind:"route",operation,params,after:match[1],limit};
  }
  if(operation==="append"){
   const match=/^atHead=(0|[1-9][0-9]*)$/.exec(query??"");
   if(!match||match[0]!==query||!uint64(match[1],true))return invalid();
   return {kind:"route",operation,params,atHead:match[1]};
  }
  if(query!==undefined)return invalid();
  return {kind:"route",operation,params};
 }
 return missing();
}
export function trustedOrigin({pinnedOrigin,externalOrigin,rawTargetPreserved,occurrencesPreserved,authorityAgrees}){
 try{
   const u=new URL(pinnedOrigin);
   return u.protocol==="https:"&&u.origin===pinnedOrigin&&pinnedOrigin===externalOrigin&&rawTargetPreserved===true&&occurrencesPreserved===true&&authorityAgrees===true;
 }catch{return false;}
}
const data=new Set(["head","fetch","append","push-register","push-unregister"]);
const ordinary=new Set([...data,"leave","rotation-register"]);
const formation=new Set(["provision","activate","abort"]);
const bodyOps=new Set(["provision","activate","abort","append","rotation-register","push-register","admission-issue"]);
const ADMISSION_TOKEN=/^[A-Za-z0-9_-]{472}$/;
export function checkHeaders(op,headers,bodyBytes){
 // headers is the original ordered occurrence list, not Fetch Headers.
 if(!Number.isSafeInteger(bodyBytes)||bodyBytes<0)return invalid();
 const values=new Map();let total=0;
 for(const [name,value] of headers){
   if(typeof name!=="string"||typeof value!=="string"||!/^[!#$%&'*+.^_\x60|~0-9A-Za-z-]+$/.test(name)||/[\r\n\x00]/.test(value))return invalid();
   total+=Buffer.byteLength(name)+Buffer.byteLength(value);const k=name.toLowerCase();values.set(k,[...(values.get(k)??[]),value]);
 }
 if(total>16384)return deny(431,"invalid_request");
 for(const k of values.keys())if(["authorization","cookie","range","content-encoding","trailer"].includes(k)||k.startsWith("if-"))return invalid();
 // HTTP framing validation is external. CP-AP-001 §13: a comma counts as a
 // duplicate occurrence. Duplicate framing, Content-Type or admission token is a
 // generic 400; a duplicate of any other listed field is an invalid proof (below).
 const duplicate=k=>(values.get(k)?.length??0)>1||values.get(k)?.[0].includes(",")===true;
 for(const k of ["content-type","content-length","transfer-encoding","circlepost-admission-token"])if(duplicate(k))return invalid();
 if(values.has("content-length")&&values.has("transfer-encoding"))return invalid();
 if(values.has("content-length")&&(!/^(0|[1-9][0-9]*)$/.test(values.get("content-length")[0])||BigInt(values.get("content-length")[0])!==BigInt(bodyBytes)))return invalid();
 if(bodyOps.has(op)){
   if(bodyBytes>(op==="append"?65536:16384))return deny(413,"payload_too_large");
   if(values.get("content-type")?.[0]!== (op==="append"?"application/octet-stream":"application/json"))return deny(415,"unsupported_media_type");
   if(!bodyBytes)return invalid();
   if(op==="admission-issue"){
     // CP-CA-001 §4.1: no CirclePost proof fields and no Content-Digest requirement.
     if(["circlepost-member-id","signature-input","signature","circlepost-admission-token"].some(k=>values.has(k)))return invalid();
     return {kind:"public"};
   }
 }else if(bodyBytes||values.has("content-type")||values.has("content-digest"))return invalid();
 if(op!=="append"&&values.has("circlepost-message-id"))return invalid();
 // CP-CA-001 §3: only first provision/activation may carry an admission token.
 if(values.has("circlepost-admission-token")&&(!["provision","activate"].includes(op)||!ADMISSION_TOKEN.test(values.get("circlepost-admission-token")[0])))return invalid();
 if(op==="append"&&!values.has("circlepost-message-id"))return invalid();
 if(op==="discovery")return {kind:"public"};
 const required=["circlepost-member-id","signature-input","signature"];
 if(required.every(k=>!values.has(k)))return deny(401,"authentication_required");
 // Framing, media, size and forbidden fields are checked above, proof syntax last (§15 step 1).
 if(bodyOps.has(op)&&!values.has("content-digest"))return unknown();
 if([...required,"content-digest","circlepost-message-id"].some(duplicate))return unknown();
 if(required.some(k=>!values.has(k))||!id(values.get("circlepost-member-id")[0]))return unknown();
 return {kind:"verify"}; // not proof verification
}
export function timeValid(proof,t){
 const {created,expires}=proof;
 return [created,expires,t].every(x=>Number.isSafeInteger(x)&&x>=0&&x<=MAX_SECOND)&&
 created<=t+60&&created>=t-300&&expires>t&&expires>created&&expires-created<=300&&expires-t<=300;
}
const eligible=cls=>({kind:"eligible",class:cls});
export function classify(s,p,op,t){
 if(p.presence==="missing")return deny(401,"authentication_required");
 if(p.verified!==true||p.exactScope!==true||p.pathMatches!==true)return unknown();
 if(s.state==="retired"||s.state==="unknown")return unknown();
 if(s.currentStateQualified!==true||!s.clockTrusted||!Number.isSafeInteger(t)||t>MAX_SECOND||t<s.clock)return unavailable();
 if(!timeValid(p,t))return deny(401,"signature_expired");
 if(s.state==="never-reserved"){
   if(!s.namespaceCertain)return unavailable();
   if(op!=="provision"||!p.submittedCreator)return unknown();
   const F=s.formationIssuedAt,E=s.formationExpiresAt;
   if(![F,E].every(v=>Number.isSafeInteger(v)&&v>=0&&v<=MAX_SECOND)||E-F!==86400||F>t)return deny(422,"semantic_error");
   if(t>=E)return deny(410,"formation_expired");
   if(E>MAX_SECOND-601)return unavailable();
   return eligible("new-provision");
 }
 const current=s.memberState==="active"&&p.keyState==="active"&&p.keyID===s.currentKeyID;
 const initial=p.keyID===s.initialKeyID;
 const pendingExpired=s.state==="pending"&&t>=s.formationExpiresAt;
 const terminalFormation=pendingExpired||s.state==="closed"&&["aborted","expired"].includes(s.outcome);
 if(terminalFormation){
   if(initial&&formation.has(op)&&(op!=="provision"||s.creator)&&p.matchingFormation&&t<=s.formationExpiresAt+300&&(p.keyState==="revoked"||pendingExpired&&p.keyState==="pending"))
     return eligible(pendingExpired||s.outcome==="expired"?"formation-expired":op==="abort"&&s.originalAborter?"formation-abort-receipt":"formation-aborted");
   return missing();
 }
 if(s.state==="closed"){
   if(s.outcome!=="activated"||!Number.isSafeInteger(s.closedAt)||s.closedAt>t)return unavailable();
   const R=s.retentionSeconds??DEFAULT_R;
   if(!Number.isSafeInteger(R)||R<=86460||R>7776000||s.closedAt>MAX_SECOND-R)return unavailable();
   const cutoff=s.closedAt+R;
   if(s.memberState==="departed"){
      const q=s.receipt;
      if(op==="leave"&&p.keyState==="revoked"&&q&&q.keyID===p.keyID&&q.departedAt<cutoff&&q.departedAt<=t&&t<q.receiptExpiresAt)return eligible("leave-receipt");
      return missing();
   }
   if(t>=cutoff)return missing();
   if(!current)return inactive();
   return ["head","fetch","leave"].includes(op)?eligible("closed-"+op):deny(410,"circle_closed");
 }
 if(s.state==="pending"){
   if(initial&&p.keyState==="pending"&&s.memberState==="pending"){
      if(op==="provision"&&!s.creator)return forbidden();
      return formation.has(op)?eligible("pending-"+op):inactive();
   }
   return inactive();
 }
 if(s.state!=="active")return unavailable();
 if(current){
   if(ordinary.has(op))return eligible("active-"+op);
   if(op==="provision")return initial&&s.creator?eligible("active-provision-retry"):forbidden();
   if(op==="activate")return initial?eligible("active-activation-retry"):forbidden();
   if(op==="abort")return eligible("active-abort-error");
   if(op==="rotation-confirm")return s.rotation?.keyID===p.keyID&&s.rotation?.state==="confirmed"?eligible("rotation-confirm-retry"):forbidden();
   return forbidden();
 }
 if(op==="rotation-confirm"&&s.memberState==="active"&&s.rotation?.keyID===p.keyID){
    if(p.keyState==="pending"&&s.rotation.state==="pending"&&t<s.rotation.expiresAt)return eligible("rotation-confirm");
    if((p.keyState==="expired"&&s.rotation.state==="expired")||(p.keyState==="pending"&&s.rotation.state==="pending"&&t>=s.rotation.expiresAt))return eligible("rotation-expired-error");
 }
 return inactive();
}
export function admit(s,p,op,t,usage,nonces){
 const c=classify(s,p,op,t);
 if(c.kind!=="eligible")return c;
 if(nonces.some(n=>n.keyID===p.keyID&&n.nonce===p.nonce))return deny(401,"nonce_replayed");
 const minute=Math.floor(t/60),lane=data.has(op)?"data":"control";
 if(usage.minute>minute)return unavailable();
 const next=usage.minute===minute?{...usage}:{minute,data:0,control:0};
 const D=s.dataRequestsPerMemberPerMinute??60,C=s.controlRequestsPerMemberPerMinute??12;
 if(![D,C].every(v=>Number.isSafeInteger(v)&&v>0)||48n*(BigInt(D)+BigInt(C))>BigInt(Number.MAX_SAFE_INTEGER)||![next.data,next.control].every(v=>Number.isSafeInteger(v)&&v>=0)||next.data>D||next.control>C)return unavailable();
 if(next[lane]>=(lane==="data"?D:C))return {...deny(429,"rate_limited"),retryAfter:60-t%60};
 next[lane]++;
 return {kind:"admitted",class:c.class,op,proof:immutableProof(p),usage:next,nonce:{keyID:p.keyID,nonce:p.nonce,expires:p.expires}};
}
// The caller supplies newly resolved key state and scope facts at each check.
// This models immutable proof identity, not verification of HTTP bytes.
function immutableProof(p){return JSON.stringify([p.keyID,p.created,p.expires,p.nonce,p.requestBinding??null]);}
export function recheck(admission,s,p,op,t){
 if(admission?.kind!=="admitted"||admission.op!==op||admission.proof!==immutableProof(p))return forbidden();
 const c=classify(s,p,op,t);
 return c.kind!=="eligible"?c:c.class!==admission.class?forbidden():{kind:"defer-to-operation",class:c.class};
}
