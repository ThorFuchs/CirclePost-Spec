import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash,createPublicKey,verify} from "node:crypto";
import worker from "../conformance/model/route-model.ts";
import {CHALLENGE,rawRoute,trustedOrigin,checkHeaders,classify,admit,recheck,responseHeaders,timeValid} from "../conformance/http-policy.mjs";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const f=await read("test-vectors/fixtures/http-policy-boundaries.json"),api=await read("schemas/openapi/circlepost-v1.json");
assert.equal(f.challenge,CHALLENGE);assert.equal(f.registeredScheme,false);
const A="AAECAwQFBgcICQoLDA0ODw",B="EBESExQVFhcYGRobHB0eHw",C="ICEiIyQlJicoKSorLC0uLw",base="/v1/circles/"+A;
const targetCases=[];
for(const [path,methods] of Object.entries(api.paths))for(const [method,op] of Object.entries(methods)){
 const p=path.replace(/\{circleID\}/g,A).replace(/\{formationID\}/g,A).replace(/\{memberID\}/g,B).replace(/\{newKeyID\}/g,C).replace(/\{subscriptionID\}/g,C);
 const target=p+(op.operationId==="fetchMessages"?"?after=0&limit=100":op.operationId==="appendMessage"?"?atHead=0":"");
 assert.equal(rawRoute(method.toUpperCase(),target).kind,"route",target);targetCases.push(target);
 assert(op.parameters.some(p=>p.name==="Cache-Control"&&p.schema.const===f.requestCacheControl));
 for(const [status,response] of Object.entries(op.responses)){
   const r=response.$ref?api.components.responses[response.$ref.split("/").at(-1)]:response;
   assert.equal(r.headers["Cache-Control"].schema.const,f.responseCacheControl);
   if(status==="401")assert.equal(r.headers["WWW-Authenticate"].schema.const,CHALLENGE);
 }
}
assert.equal(targetCases.length,13);
// Formation operations use /v1/formations.
assert.equal(rawRoute("PUT","/v1/circles/"+A).status,404);assert.equal(rawRoute("POST","/v1/circles/"+A+"/activation").status,404);assert.equal(rawRoute("POST","/v1/circles/"+A+"/formation-abort").status,404);
assert.equal(rawRoute("PUT","/v1/formations/"+A).operation,"provision");assert.equal(rawRoute("PUT","/v1/formations/"+A).params.formation,A);
assert.equal(rawRoute("GET","/v1/formations/"+A+"/head").status,404);assert.equal(rawRoute("POST","/v1/admission/tokens").operation,"admission-issue");assert.equal(rawRoute("POST","/v1/admission/tokens?x=1").status,400);
assert.equal(rawRoute("POST",base+"/messages?atHead=9007199254740993").atHead,"9007199254740993");
for(const q of ["","?atHead=00","?atHead=-1","?atHead=0&atHead=1","?atHead=%30","?after=0","?atHead=1&x=2"])assert.equal(rawRoute("POST",base+"/messages"+q).status,400);
let routeNeg=0;
for(const [method,path,status] of [
 ["GET",base+"/head/",404],["HEAD",base+"/head",404],["get",base+"/head",404],["GET",base+"/head?x=1",400],
 ["GET",base+"/messages",400],["GET",base+"/messages?limit=1&after=0",400],["GET",base+"/messages?after=0&after=1",400],
 ["GET",base+"/messages?after=00",400],["GET",base+"/messages?after=0&limit=0",400],["GET",base+"/messages?after=0&limit=1&x=1",400],
 ["GET",base+"/messages?after=%30",400],["GET",base+"/messages?after=+0",400],["GET",base+"/messages?after=0;",400],
 ["GET",base+"/messages?after=0?",400],["GET",base+"/%68ead",400],["GET",base+"/../head",400],["GET",base+"//head",400],
 ["GET",base+"/head\n",400],["GET",base+"\\head",400],["GET","https://delivery.example"+base+"/head",400],
 ["GET","/v1/circles/short/head",400],["GET",base+"/messages?after="+"9".repeat(4096),414],
 ["POST","/v1/circles/short/welcomes?after=0",404],["PUT",base+"/members/"+B+"/read-markers/",404],
 ["GET","/v1/circles/missing/welcomes/",404],["GET",base+"/messages/42/receipts",404]
]){
 assert.equal(rawRoute(method,path).status,status,path);routeNeg++;
}
assert.equal(rawRoute("GET",base+"/messages?after=9007199254740993&limit=9007199254740999999").after,"9007199254740993");
assert.equal(rawRoute("GET",base+"/messages?after=0&limit=999999999999999999999").limit,100);
const edge={pinnedOrigin:"https://delivery.example",externalOrigin:"https://delivery.example",rawTargetPreserved:true,occurrencesPreserved:true,authorityAgrees:true};
assert(trustedOrigin(edge));
for(const bad of [{rawTargetPreserved:false},{occurrencesPreserved:false},{authorityAgrees:false},{externalOrigin:"https://other.example"},{pinnedOrigin:"http://delivery.example"}])assert(!trustedOrigin({...edge,...bad}));
const h=[["CirclePost-Member-ID",B],["Signature-Input","synthetic"],["Signature","synthetic"]];
assert.equal(checkHeaders("head",h,0).kind,"verify");
assert.equal(checkHeaders("head",[],0).code,"circlepost.authentication_required");
let framing=0;
for(const [headers,status] of [
 [[...h,["signature","duplicate"]],401],[[h[0]],401],[[...h,["Cookie","x"]],400],[[...h,["Authorization","Bearer x"]],400],
 [[...h,["Range","bytes=0-5"]],400],[[...h,["If-None-Match","x"]],400],[[...h,["Content-Type","application/json"]],400],
 [[...h,["Content-Encoding","gzip"]],400],[[...h,["X-Long","a".repeat(16400)]],431],
 [[...h,["Content-Length","0"],["Transfer-Encoding","chunked"]],400],[[...h,["Content-Length","1"]],400],
 [[...h,["Trailer","Signature"]],400],[[...h,["CirclePost-Message-ID","x"]],400]
]){assert.equal(checkHeaders("head",headers,0).status,status);framing++;}
assert.equal(checkHeaders("append",h,1).status,415);
// CP-CA-001: issuance carries no CirclePost proof; elsewhere the token header never decides at ingress.
const json=[["Content-Type","application/json"]],tok="A".repeat(472);
assert.equal(checkHeaders("admission-issue",json,10).kind,"public");
assert.equal(checkHeaders("admission-issue",[...json,["CirclePost-Admission-Token",tok]],10).kind,"public");
for(const extra of [h[0],h[1],h[2],["CirclePost-Message-ID","x"]])assert.equal(checkHeaders("admission-issue",[...json,extra],10).status,400);
assert.equal(checkHeaders("admission-issue",json,16385).status,413);assert.equal(checkHeaders("admission-issue",[["Content-Type","text/plain"]],10).status,415);
const signed=[...h,...json,["Content-Digest","synthetic"]];
for(const token of [[tok],[tok+"A"],["A".repeat(471)],["="+"A".repeat(471)],[tok,tok]]){
 const fields=token.map(v=>["CirclePost-Admission-Token",v]);
 for(const op of ["provision","activate","abort"])assert.equal(checkHeaders(op,[...signed,...fields],10).kind,"verify");
 assert.equal(checkHeaders("head",[...h,...fields],0).kind,"verify");
}
assert.equal(checkHeaders("append",h,65537).status,413);
// CP-AP-001 §13: a repeated field line and a comma-combined value get the same answer.
const octets=["Content-Type","application/octet-stream"],digest=["Content-Digest","synthetic"],message=["CirclePost-Message-ID","m1."+1796200000+"."+A];
const appendFields=[...h,octets,digest,message];
assert.equal(checkHeaders("append",appendFields,1).kind,"verify");
let duplicates=0;
for(const [name,value] of appendFields){
 const [status,code]=name==="Content-Type"?[400,"circlepost.invalid_request"]:[401,"circlepost.authentication_failed"];
 const others=appendFields.filter(([n])=>n!==name);
 for(const occurrences of [[[name,value],[name.toLowerCase(),value]],[[name,value+", "+value]],[[name,value+","]]]){
  const d=checkHeaders("append",[...others,...occurrences],1);
  assert.equal(d.status,status,name);assert.equal(d.code,code,name);duplicates++;
 }
}
// Earlier checks keep their answer: missing proof, forbidden fields, media and size.
assert.equal(checkHeaders("append",[octets,digest,digest,message],1).code,"circlepost.authentication_required");
assert.equal(checkHeaders("head",[...h,digest,digest],0).status,400);
assert.equal(checkHeaders("head",[...h,message,message],0).status,400);
assert.equal(checkHeaders("append",[...h,["Content-Type","text/plain"],digest,digest,message],1).status,415);
assert.equal(checkHeaders("append",[...appendFields,digest],65537).status,413);
const T=1796200000,R=7776000;
const proof={presence:"complete",verified:true,exactScope:true,pathMatches:true,keyID:"initial",keyState:"active",created:T,expires:T+120,nonce:"synthetic",matchingFormation:true};
const state={state:"active",outcome:"activated",currentStateQualified:true,clockTrusted:true,clock:T,namespaceCertain:true,memberState:"active",currentKeyID:"initial",initialKeyID:"initial",creator:true,formationIssuedAt:T,formationExpiresAt:T+86400};
const check=(s,p,op,t,kind,value)=>{
 const d=classify(s,p,op,t);assert.equal(d.kind,kind,JSON.stringify({s,p,op,t,d}));assert.equal(kind==="eligible"?d.class:d.code,value);return d;
};
for(const op of ["head","fetch","append","leave","rotation-register","push-register","push-unregister"])check(state,proof,op,T,"eligible","active-"+op);
check(state,proof,"provision",T,"eligible","active-provision-retry");
check(state,proof,"activate",T,"eligible","active-activation-retry");
check(state,proof,"abort",T,"eligible","active-abort-error");
check(state,proof,"rotation-confirm",T,"deny","circlepost.member_not_authorized");
const pending={...state,state:"pending",outcome:"pending",memberState:"pending",currentKeyID:null};
const pi={...proof,keyState:"pending"};
for(const op of ["provision","activate","abort"])check(pending,pi,op,T,"eligible","pending-"+op);
check({...pending,creator:false},pi,"provision",T,"deny","circlepost.member_not_authorized");
for(const op of ["head","fetch","append","leave","rotation-register","rotation-confirm","push-register","push-unregister"])check(pending,pi,op,T,"deny","circlepost.authorization_key_inactive");
const renewed={...proof,keyID:"new",keyState:"pending"};
const rotating={...state,rotation:{keyID:"new",state:"pending",expiresAt:T+60}};
check(rotating,renewed,"rotation-confirm",T+59,"eligible","rotation-confirm");
check(rotating,renewed,"rotation-confirm",T+60,"eligible","rotation-expired-error");
check(rotating,renewed,"append",T,"deny","circlepost.authorization_key_inactive");
check({...rotating,rotation:{...rotating.rotation,state:"expired"}},{...renewed,keyState:"expired"},"rotation-confirm",T+60,"eligible","rotation-expired-error");
check({...rotating,currentKeyID:"new",rotation:{...rotating.rotation,state:"confirmed"}},{...renewed,keyState:"active"},"rotation-confirm",T+61,"eligible","rotation-confirm-retry");
const closed={...state,state:"closed",closedAt:T+1};
for(const op of ["head","fetch","leave"])check(closed,proof,op,T+1,"eligible","closed-"+op);
for(const op of ["provision","activate","abort","append","rotation-register","rotation-confirm","push-register","push-unregister"])check(closed,proof,op,T+1,"deny","circlepost.circle_closed");
check(closed,{...proof,keyState:"retired"},"head",T+1,"deny","circlepost.authorization_key_inactive");
const gone={...closed,memberState:"departed",currentKeyID:null,receipt:{keyID:"initial",departedAt:T+1,receiptExpiresAt:T+86401}},revoked={...proof,keyState:"revoked"};
check(gone,revoked,"leave",T+1,"eligible","leave-receipt");check(gone,revoked,"head",T+1,"deny","circlepost.resource_not_found");
const fresh=t=>({...proof,created:t,expires:t+120});
check(gone,{...fresh(T+86401),keyState:"revoked"},"leave",T+86401,"deny","circlepost.resource_not_found");
check(closed,fresh(T+1+R),"head",T+1+R,"deny","circlepost.resource_not_found");
const late={...gone,receipt:{keyID:"initial",departedAt:T+R,receiptExpiresAt:T+R+86400}};
check(late,{...fresh(T+R+1),keyState:"revoked"},"leave",T+R+1,"eligible","leave-receipt");
const expiry=T+86400;
const expired={...pending,formationExpiresAt:expiry};
check(expired,{...fresh(expiry),keyState:"pending"},"activate",expiry,"eligible","formation-expired");
const terminal={...pending,state:"closed",outcome:"aborted",originalAborter:true};
check(terminal,revoked,"abort",T,"eligible","formation-abort-receipt");
check(terminal,revoked,"activate",T,"eligible","formation-aborted");
check(terminal,{...revoked,matchingFormation:false},"activate",T,"deny","circlepost.resource_not_found");
check(terminal,{...fresh(expiry+300),keyState:"revoked"},"activate",expiry+300,"eligible","formation-aborted");
check(terminal,{...fresh(expiry+301),keyState:"revoked"},"activate",expiry+301,"deny","circlepost.resource_not_found");
for(const s of [state,pending,closed,gone,terminal,{...state,state:"unknown"},{...state,state:"retired"}]){
 for(const patch of [{verified:false},{exactScope:false},{pathMatches:false}])assert.deepEqual(classify(s,{...proof,...patch},"head",T),classify(state,{...proof,verified:false},"head",T));
}
assert.deepEqual(classify({...state,state:"retired"},proof,"head",T),classify(state,{...proof,verified:false},"head",T));
check({...state,currentStateQualified:false},proof,"append",T,"deny","circlepost.delivery_service_unavailable");
check({...state,clockTrusted:false},proof,"append",T,"deny","circlepost.delivery_service_unavailable");
const usage={minute:Math.floor(T/60),data:0,control:0};
const before=structuredClone(usage),a=admit(state,proof,"append",T,usage,[]);
assert.equal(a.kind,"admitted");assert.equal(a.usage.data,1);assert.deepEqual(usage,before);
assert.equal(admit(state,proof,"append",T,{...usage,data:60},[a.nonce]).code,"circlepost.nonce_replayed");
assert.equal(admit(state,proof,"append",T,{...usage,data:60},[]).code,"circlepost.rate_limited");
assert.equal(admit(state,proof,"append",T+120,usage,[a.nonce]).code,"circlepost.signature_expired");
assert.equal(admit(closed,proof,"append",T+1,usage,[a.nonce]).code,"circlepost.circle_closed");
assert.equal(recheck(a,state,proof,"append",T+120).code,"circlepost.signature_expired");
assert.equal(recheck(a,closed,proof,"append",T+1).code,"circlepost.circle_closed");
assert.equal(recheck(a,{...state,currentStateQualified:false},proof,"append",T+1).code,"circlepost.delivery_service_unavailable");
assert.equal(recheck(a,state,proof,"append",T+1).kind,"defer-to-operation");assert.equal(a.usage.data,1);
assert.equal(recheck(a,{...state,currentKeyID:"new"},{...proof,keyState:"retired"},"append",T+1).code,"circlepost.authorization_key_inactive");
assert.equal(recheck(a,gone,revoked,"append",T+1).code,"circlepost.resource_not_found");
assert.equal(recheck(a,{...state,state:"retired"},{...proof,verified:false},"append",T+1).code,"circlepost.authentication_failed");
assert.equal(recheck(a,state,{...proof,nonce:"different"},"append",T+1).code,"circlepost.member_not_authorized");
const l=admit(state,proof,"leave",T,usage,[]);assert.equal(recheck(l,closed,proof,"leave",T+1).code,"circlepost.member_not_authorized");
const rot=admit(rotating,renewed,"rotation-confirm",T+59,usage,[]);assert.equal(recheck(rot,rotating,renewed,"rotation-confirm",T+60).code,"circlepost.member_not_authorized");
assert.equal(recheck(rot,{...rotating,rotation:{...rotating.rotation,state:"expired"}},{...renewed,keyState:"expired"},"rotation-confirm",T+60).code,"circlepost.member_not_authorized");
const never={...state,state:"never-reserved"};const submitted={...proof,submittedCreator:true};
check(never,submitted,"provision",T,"eligible","new-provision");check({...never,namespaceCertain:false},submitted,"provision",T,"deny","circlepost.delivery_service_unavailable");check({...never,formationIssuedAt:T-86400,formationExpiresAt:T},submitted,"provision",T,"deny","circlepost.formation_expired");
check({...never,formationIssuedAt:T+1,formationExpiresAt:T+86401},submitted,"provision",T,"deny","circlepost.semantic_error");
check({...never,formationExpiresAt:T+86401},submitted,"provision",T,"deny","circlepost.semantic_error");
const maxF=253402300799-601-86400;
check({...never,formationIssuedAt:maxF,formationExpiresAt:maxF+86400,clock:maxF},{...submitted,created:maxF,expires:maxF+120},"provision",maxF,"eligible","new-provision");
check({...never,formationIssuedAt:maxF+1,formationExpiresAt:maxF+86401,clock:maxF+1},{...submitted,created:maxF+1,expires:maxF+121},"provision",maxF+1,"deny","circlepost.delivery_service_unavailable");
assert.equal(timeValid({...proof,created:T-299,expires:T+1},T),true);
assert.equal(timeValid({...proof,created:T-300,expires:T+1},T),false);
assert.equal(timeValid({...proof,created:T+61},T),false);
// Full deterministic cross-product, including intentionally inconsistent
// synthetic credentials. Verify denial has no admitted state and eligible
// recheck cannot change class. Not a real credential or transaction test.
let matrix=0;
for(const s of [pending,state,rotating,closed,gone,terminal,{...state,state:"retired"}])
 for(const keyState of ["pending","active","retired","revoked","expired"])
 for(const keyID of ["initial","new","other"])
 for(const op of ["provision","activate","abort","head","fetch","append","leave","rotation-register","rotation-confirm","push-register","push-unregister"]){
   const p={...proof,keyState,keyID};
   const d=admit(s,p,op,T+1,usage,[]);
   if(d.kind==="admitted")assert.equal(recheck(d,s,p,op,T+1).kind,"defer-to-operation");
   else {assert.equal(d.kind,"deny");assert(!Object.hasOwn(d,"usage"));assert(!Object.hasOwn(d,"nonce"));assert.equal(d.headers["Cache-Control"],"no-store");}
   matrix++;
 }
const tripwire=new Proxy({},{get(){throw Error("unexpected lookup");}});
for(const path of ["/v1/capabilities",base+"/head",base+"/welcomes",base+"/receipts"]){
 const res=await worker.fetch(new Request("https://delivery.example"+path),tripwire);
 assert.equal(res.headers.get("cache-control"),"no-store");assert([404,501].includes(res.status));assert.equal(res.headers.get("www-authenticate"),null);
}
assert.deepEqual(responseHeaders(401),{"Cache-Control":"no-store","WWW-Authenticate":CHALLENGE});
assert.deepEqual(responseHeaders(204),{"Cache-Control":"no-store"});
console.log("PASS AC-02 design: "+targetCases.length+" assigned route witnesses, "+routeNeg+" raw route negatives, "+framing+" framing negatives, "+matrix+" synthetic lifecycle cross-product decisions, exact historical windows, admission/operation expiry and class races, no-store/challenge shape and scaffold fail-closed.");
console.log("PASS CP-AP-001 §13: "+duplicates+" repeated or comma-combined fields answered alike.");
// CP-E10: shared request cases through the reference checks, the proof grammar of CP-AP-001 §§4 to 7 and Ed25519.
const shared=await read("test-vectors/fixtures/http-request-cases.json"),verifier=shared.verifier;
const publicKey=createPublicKey({key:{kty:"OKP",crv:"Ed25519",x:verifier.publicKey},format:"jwk"});
const CIRCLE_ID="[A-Za-z0-9_-]{21}[AQgw]",MESSAGE_ID=new RegExp("^m1\\.(0|[1-9][0-9]{0,11})\\."+CIRCLE_ID+"$");
const PARAMETERS=new RegExp('^; *created=([0-9]{1,15}); *expires=([0-9]{1,15}); *keyid="('+CIRCLE_ID+')"; *nonce="('+CIRCLE_ID+')"; *tag="circlepost-v1"$');
// Canonical base64, or the same value with its padding omitted completely.
const bytesOf=(value,length)=>{const m=/^:([A-Za-z0-9+/]+={0,2}):$/.exec(value),b=m&&Buffer.from(m[1],"base64"),s=b?.toString("base64");return b&&b.length===length&&(m[1]===s||m[1]===s.replace(/=+$/,""))?b:null;};
function answer(method,target,headers,content){
 const route=rawRoute(method,target);if(route.kind!=="route")return route;
 const checked=checkHeaders(route.operation,headers,content.length);if(checked.kind==="public")return {status:null,code:null};if(checked.kind!=="verify")return checked;
 const failed={status:401,code:"circlepost.authentication_failed"},field=name=>headers.find(([n])=>n.toLowerCase()===name)?.[1];
 const lines=[['"@method"',method],['"@target-uri"',verifier.origin+target],['"circlepost-member-id"',field("circlepost-member-id")]];
 if(content.length)lines.push(['"content-digest";sf',field("content-digest")],['"content-type"',field("content-type")]);
 if(route.operation==="append"){
  if(!MESSAGE_ID.test(field("circlepost-message-id")))return {status:400,code:"circlepost.invalid_request"};
  lines.push(['"circlepost-message-id"',field("circlepost-message-id")]);
 }
 const input=/^([a-z*][a-z0-9_.*-]*)=(\([^()]*\))(;.*)$/.exec(field("signature-input")),signature=/^([a-z*][a-z0-9_.*-]*)=(:.*:)$/.exec(field("signature"));
 if(!input||!signature||input[1]!==signature[1]||!new RegExp("^\\( *"+lines.map(([name])=>name.replace(";sf","; *sf(?:=\\?1)?")).join(" +")+" *\\)$").test(input[2]))return failed;
 const parameters=PARAMETERS.exec(input[3]),value=bytesOf(signature[2],64);if(!parameters||!value)return failed;
 const created=Number(parameters[1]),expires=Number(parameters[2]);if(created>253402300799||expires>253402300799)return failed;
 if(content.length){
  const digest=field("content-digest"),received=digest.startsWith("sha-256=")?bytesOf(digest.slice(8),32):null;
  if(!received?.equals(createHash("sha256").update(content).digest()))return failed;
  lines.find(([name])=>name==='"content-digest";sf')[1]="sha-256=:"+received.toString("base64")+":";
 }
 const member=field("circlepost-member-id");
 if(route.params.circle!==verifier.circleID||member!==verifier.memberID||(route.params.member??member)!==member||parameters[3]!==verifier.keyID)return failed;
 // The signature covers the canonical serialization, not the received spelling.
 const canonical="("+lines.map(([name])=>name).join(" ")+");created="+created+";expires="+expires+';keyid="'+parameters[3]+'";nonce="'+parameters[4]+'";tag="circlepost-v1"';
 const base=[...lines,['"@signature-params"',canonical]].map(([name,v])=>name+": "+v).join("\n");
 if(!verify(null,Buffer.from(base,"latin1"),publicKey,value))return failed;
 return timeValid({created,expires},verifier.now)?{status:null,code:null}:{status:401,code:"circlepost.signature_expired"};
}
for(const c of shared.cases){
 const request=shared.requests[c.request],removed=new Set(c.remove.map(n=>n.toLowerCase()));
 const headers=[...request.headers.filter(([n])=>!removed.has(n.toLowerCase())),...c.add];
 if(c.padHeadersTo)headers.push(["X-Padding","a".repeat(c.padHeadersTo-headers.flat().join("").length-"X-Padding".length)]);
 const content=c.contentSize===undefined?Buffer.from(c.contentHex??request.contentHex,"hex"):Buffer.alloc(c.contentSize,"x");
 const d=answer(request.method,request.target,headers,content);
 assert.deepEqual([d.status,d.code],[c.status,c.code],"request case "+c.id);
}
console.log("PASS CP-E10 to CP-E12 shared request cases: "+shared.cases.length+" cases against the reference checks. NOT_RUN every Delivery Service and raw HTTP transport.");
console.log("NOT_RUN actual raw ingress/duplicate headers across HTTP versions, edge/cache bypass, challenge interoperability, authenticated cryptography and provider transactions, timing and independent review.");

const configured={...state,retentionSeconds:172800,dataRequestsPerMemberPerMinute:3,controlRequestsPerMemberPerMinute:2};
assert.equal(admit(configured,proof,"append",T,{...usage,data:3},[]).code,"circlepost.rate_limited");
assert.equal(admit(configured,proof,"leave",T,{...usage,data:3,control:0},[]).kind,"admitted");
assert.equal(admit(configured,proof,"append",T,{...usage,data:4},[]).status,503);
assert.equal(admit({...configured,currentStateQualified:false},proof,"append",T,usage,[]).status,503);
console.log("PASS configured proof-lane policy and unqualified current-state denial.");
