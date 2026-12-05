import assert from "node:assert/strict";
import {createHash,createPrivateKey,createPublicKey,sign} from "node:crypto";
import {readFileSync} from "node:fs";
import {ed25519} from "@noble/curves/ed25519.js";
import {verifyExistingRequest,takeVerifiedRequest,strictlyValidPublicKey,classifyRawTarget} from "../src/http-auth.mjs";
const T=1800000000, origin="https://provider.example", id=n=>Buffer.alloc(16,n).toString("base64url");
const circleID=id(1),memberID=id(2),keyID=id(3),otherID=id(4),nonce=id(5);
const seed=Buffer.from("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60","hex");
const privateKey=createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),seed]),format:"der",type:"pkcs8"});
const publicKey=new Uint8Array(createPublicKey(privateKey).export({format:"der",type:"spki"}).subarray(-32));
const base="/v1/circles/"+circleID;
const bytes=new Uint8Array([0,1,2,255,128,10]);
const target=base+"/messages?atHead=0";
const messages=[];
const check=(name,f)=>{f();messages.push(name);};
const asyncCheck=async(name,f)=>{await f();messages.push(name);};
let resolves=0,reads=0;
const resolver=async scope=>{resolves++;return {...scope,algorithm:"ed25519",publicKey};};
const stream=(chunks)=>new ReadableStream({pull(controller){reads++;const next=chunks.shift();if(next===undefined)controller.close();else controller.enqueue(next);}}, {highWaterMark:0});
function signed({method="POST",rawTarget=target,body=bytes,member=memberID,key=keyID,created=T,expires=T+300,label="cda",nonceValue=nonce,media="application/octet-stream",messageID="m1."+T+"."+id(6),paramsOverride=null,signatureInputOverride=null}={}){
 const has=body!==null,append=method==="POST"&&rawTarget.includes("/messages?");
 const components=['"@method"','"@target-uri"','"cda-member-id"'];
 const lines=['"@method": '+method,'"@target-uri": '+origin+rawTarget,'"cda-member-id": '+member];
 const headers=[["Host","provider.example"],["CDA-Member-ID",member]];
 if(has){
  const digest="sha-256=:"+createHash("sha256").update(body).digest("base64")+":";
  headers.push(["Content-Type",media],["Content-Digest",digest],["Content-Length",String(body.length)]);
  components.push('"content-digest";sf','"content-type"');lines.push('"content-digest";sf: '+digest,'"content-type": '+media);
 }
 if(append){headers.push(["CDA-Message-ID",messageID]);components.push('"cda-message-id"');lines.push('"cda-message-id": '+messageID);}
 const params=paramsOverride??("("+components.join(" ")+");created="+created+";expires="+expires+';keyid="'+key+'";nonce="'+nonceValue+'";tag="cda-v1"');
 lines.push('"@signature-params": '+params);
 const signature=sign(null,Buffer.from(lines.join("\n"),"ascii"),privateKey);
 headers.push(["Signature-Input",signatureInputOverride??label+"="+params],["Signature",label+"=:"+signature.toString("base64")+":"]);
 return {method,rawTarget,externalOrigin:origin,rawTargetPreserved:true,occurrencesPreserved:true,authorityAgrees:true,framingQualified:true,contentIsExact:true,httpVersion:"1.1",authority:"provider.example",headerOccurrences:headers,body:has?stream([new Uint8Array(body)]):null};
}
const mutate=(raw,name,value)=>{raw.headerOccurrences=raw.headerOccurrences.map(([k,v])=>[k,k.toLowerCase()===name.toLowerCase()?value(v):v]);return raw;};
async function denial(name,raw,status,code,lookup=0,res=resolver){
 await asyncCheck(name,async()=>{
  const before=resolves,r=await verifyExistingRequest(raw,origin,res);
  assert.equal(r.status,status,name+": "+JSON.stringify(r));assert.equal(r.code,"cda."+code);assert.equal(r.headers["Cache-Control"],"no-store");
  assert.equal(r.headers["WWW-Authenticate"],status===401?'CDA-Signature realm="cda-v1"':undefined);
  assert.equal(resolves-before,lookup);
 });
}
async function success(name,raw,expect){
 await asyncCheck(name,async()=>{
  const result=await verifyExistingRequest(raw,origin,resolver);assert.equal(result.kind,"verified-request",name+": "+JSON.stringify(result));
  assert.equal(takeVerifiedRequest(structuredClone(result.token)),null);
  const proof=takeVerifiedRequest(result.token);assert(proof);assert.equal(takeVerifiedRequest(result.token),null);
  assert.equal(proof.scope.circleID,circleID);assert.equal(proof.scope.memberID,memberID);assert.equal(proof.scope.keyID,keyID);
  assert.equal(proof.scope.origin,origin);assert.equal(proof.nonce,nonce);assert.deepEqual(proof.publicKey,publicKey);expect(proof);
 });
}
check("strict valid key",()=>assert(strictlyValidPublicKey(publicKey)));
const identity=new Uint8Array(32);identity[0]=1;
const torsion=new Uint8Array(32);
const nonCanonical=Uint8Array.from(Buffer.from("ed"+"ff".repeat(30)+"7f","hex"));
const negativeZero=new Uint8Array(identity);negativeZero[31]=128;
const mixed=ed25519.Point.fromBytes(publicKey,false).add(ed25519.Point.fromBytes(torsion,false)).toBytes();
for(const [n,k] of [["identity",identity],["torsion",torsion],["noncanonical",nonCanonical],["negative-zero",negativeZero],["mixed-order",mixed],["wrong-length",new Uint8Array(31)]]){
 check("strict public point "+n,()=>assert.equal(strictlyValidPublicKey(k),false));
 await denial("reject verification key "+n,signed(),401,"authentication_failed",1,async s=>{resolves++;return {...s,algorithm:"ed25519",publicKey:k};});
}
await success("independent Ed25519 signed Append",signed(),p=>{assert.equal(p.route.kind,"append");assert.equal(p.route.atHead,"0");assert.equal(p.route.target,target);assert.equal(p.messageID,"m1."+T+"."+id(6));assert.deepEqual(p.body,bytes);});
await success("bodyless Head",signed({method:"GET",rawTarget:base+"/head",body:null,label:"*proof-2"}),p=>{assert.equal(p.route.kind,"head");assert.equal(p.body.length,0);});
await success("Fetch full UInt64 cursor and long limit",signed({method:"GET",rawTarget:base+"/messages?after=18446744073709551615&limit=123456789012345678901234567890",body:null}),p=>{assert.equal(p.route.after,"18446744073709551615");assert.equal(p.route.limit,"123456789012345678901234567890");});
await success("control body exact bytes, not reencoded JSON",signed({method:"POST",rawTarget:base+"/activation",body:Buffer.from('{"x": 1}'),media:"application/json"}),p=>assert.equal(Buffer.from(p.body).toString(),'{"x": 1}'));
await success("valid SF spacing and true parameter canonicalization",mutate(signed(),"Signature-Input",v=>v.replace('=("','=(  "').replace('" "@target-uri"','"  "@target-uri"').replace(";sf ","; sf=?1 ").replace(");created=", " ); created=")),p=>assert.equal(p.route.kind,"append"));
await success("valid missing SF byte-sequence padding",mutate(mutate(signed(),"Signature",s=>s.replace(/=+:$/,":")),"Content-Digest",s=>s.replace(/=+:$/,":")),p=>assert.deepEqual(p.body,bytes));
await success("well-formed expired proof is cryptographic fact only",signed({created:T-600,expires:T-300}),p=>{assert.equal(p.expiresAt,T-300);assert.equal(p.createdAt,T-600);});
const chunked=signed();chunked.body=stream([bytes.slice(0,1),bytes.slice(1,4),bytes.slice(4)]);
await success("streamed exact body",chunked,p=>assert.deepEqual(p.body,bytes));
for(const [n,field] of [["target preservation","rawTargetPreserved"],["header preservation","occurrencesPreserved"],["authority agreement","authorityAgrees"],["framing","framingQualified"],["content preservation","contentIsExact"]]){
 await denial("unqualified "+n,{...signed(),[field]:false},503,"provider_unavailable");
}
await denial("origin mismatch",{...signed(),externalOrigin:"https://other.invalid"},503,"provider_unavailable");
for(const rawTarget of [base+"/messages?atHead=00",base+"/messages?atHead=18446744073709551615",base+"/messages?atHead=0&atHead=1",base+"/messages?atHead=%30",base+"/../head",base+"//head"]){
 await denial("raw target rejects "+rawTarget,signed({rawTarget}),400,"invalid_request");
}
await denial("assigned Head rejects query",signed({method:"GET",rawTarget:base+"/head?x=1",body:null}),400,"invalid_request");
await denial("unsupported method is unassigned",signed({method:"POST",rawTarget:base+"/head?x=1",body:null}),404,"resource_not_found");
for(const rawTarget of [base+"/welcomes",base+"/welcomes/?after=0",base+"/receipts",base+"/messages/acks",base+"/unknown"]){
 const raw=signed({rawTarget});const before=reads;
 await denial("unassigned "+rawTarget,raw,404,"resource_not_found");
 assert.equal(reads,before,"unassigned body was read");
}
const huge=signed();huge.rawTarget="/"+ "a".repeat(4096);
await denial("oversized target",huge,414,"invalid_request");
const bigHeaders=signed();bigHeaders.headerOccurrences.push(["X-Test","x".repeat(16384)]);
await denial("oversized headers",bigHeaders,431,"invalid_request");
for(const h of ["Signature","Signature-Input","CDA-Member-ID"]){
 const raw=signed();raw.headerOccurrences.push(raw.headerOccurrences.find(([k])=>k===h).map((x,i)=>i?x:x.toLowerCase()));
 await denial("duplicate security occurrence "+h,raw,401,"authentication_failed");
}
for(const h of ["Content-Type","Content-Digest","Content-Length","CDA-Message-ID","Host"]){
 const raw=signed();raw.headerOccurrences.push(raw.headerOccurrences.find(([k])=>k===h));
 await denial("duplicate framing occurrence "+h,raw,400,"invalid_request");
}
for(const h of ["Authorization","Cookie","Range","If-Match","Content-Encoding","Trailer"]){
 const raw=signed();raw.headerOccurrences.push([h,"x"]);
 await denial("forbidden header "+h,raw,400,"invalid_request");
}
const allMissing=signed();allMissing.headerOccurrences=allMissing.headerOccurrences.filter(([k])=>!["Signature","Signature-Input","CDA-Member-ID"].includes(k));
await denial("missing all proof headers",allMissing,401,"authentication_required");
const partial=signed();partial.headerOccurrences=partial.headerOccurrences.filter(([k])=>k!=="Signature");
await denial("partial proof",partial,401,"authentication_failed");
for(const [name,change] of [
 ["wrong label",v=>v.replace(/^cda=/,"other=")],["multiple signatures",v=>v+",x=:AA==:"],["malformed signature",v=>v.replace(/=:/,"=:!")]]){
 await denial(name,mutate(signed(),"Signature",change),401,"authentication_failed");
}
for(const [name,change] of [
 ["wrong components",v=>v.replace('"@method" "@target-uri"','"@target-uri" "@method"')],
 ["extra alg",v=>v+';alg="ed25519"'],["wrong tag",v=>v.replace('tag="cda-v1"','tag="other"')],
 ["duplicate params",v=>v+';nonce="'+nonce+'"'],["wrong parameter order",v=>v.replace(/;created=(\d+);expires=(\d+)/,";expires=$2;created=$1")],
 ["noninteger timestamp",v=>v.replace("created="+T,"created="+T+".1")],
 ["out-of-range timestamp",v=>v.replace("created="+T,"created=253402300800")],
 ["multiple dictionary members",v=>v+",other=()"],
 ["bad nonce",v=>v.replace(nonce,"A".repeat(21)+"B")]]){
 await denial(name,mutate(signed(),"Signature-Input",change),401,"authentication_failed");
}
const tamperedTarget=signed();tamperedTarget.rawTarget=base+"/messages?atHead=1";
await denial("signed predecessor tamper",tamperedTarget,401,"authentication_failed",1);
const tamperedCircle=signed();tamperedCircle.rawTarget=target.replace(circleID,otherID);
await denial("signed Circle tamper",tamperedCircle,401,"authentication_failed",1);
await denial("signed Member tamper",mutate(signed(),"CDA-Member-ID",()=>otherID),401,"authentication_failed",1);
await denial("signed MessageID tamper",mutate(signed(),"CDA-Message-ID",()=> "m1."+T+"."+id(9)),401,"authentication_failed",1);
await denial("signed expiry tamper",mutate(signed(),"Signature-Input",v=>v.replace("expires="+(T+300),"expires="+(T+299))),401,"authentication_failed",1);
const tamperedBody=signed();tamperedBody.body=stream([new Uint8Array(bytes.map((v,i)=>i===0?v^255:v))]);
await denial("exact digest rejects altered body before lookup",tamperedBody,401,"authentication_failed");
const short=signed();short.body=stream([bytes.slice(0,-1)]);
await denial("Content-Length mismatch",short,400,"invalid_request");
const over=signed();over.headerOccurrences=over.headerOccurrences.filter(([k])=>k!=="Content-Length");
over.body=stream([new Uint8Array(65536),new Uint8Array(1)]);
await denial("stream overflow without declared length",over,413,"payload_too_large");
const empty=signed({body:new Uint8Array(0)});
await denial("empty append",empty,400,"invalid_request");
const invalidMedia=signed({media:"application/json"});
await denial("wrong append media",invalidMedia,415,"unsupported_media_type");
await denial("wrong resolver scope",signed(),401,"authentication_failed",1,async s=>{resolves++;return {...s,circleID:otherID,algorithm:"ed25519",publicKey};});
await denial("unknown key has same uniform denial",signed(),401,"authentication_failed",1,async()=>{resolves++;return null;});
await denial("resolver unavailability",signed(),503,"provider_unavailable",1,async()=>{resolves++;throw Error("unavailable");});
const wrongKey=ed25519.getPublicKey(new Uint8Array(32).fill(2));
await denial("wrong valid public key",signed(),401,"authentication_failed",1,async s=>{resolves++;return {...s,algorithm:"ed25519",publicKey:wrongKey};});
const badSig=mutate(signed(),"Signature",v=>{const b=Buffer.from(v.slice(v.indexOf(":")+1,-1),"base64");b.fill(255,32);return "cda=:"+b.toString("base64")+":";});
await denial("noncanonical signature scalar",badSig,401,"authentication_failed",1);
const wrongMemberPath=signed({method:"PUT",rawTarget:base+"/members/"+otherID+"/authorization-key-rotations/"+keyID,body:Buffer.from("{}"),media:"application/json"});
await denial("rotation Member path mismatch",wrongMemberPath,401,"authentication_failed");
const wrongKeyPath=signed({method:"POST",rawTarget:base+"/members/"+memberID+"/authorization-key-rotations/"+otherID+"/confirm",body:null});
await denial("rotation confirmation key mismatch",wrongKeyPath,401,"authentication_failed");
await denial("discovery remains unavailable",signed({method:"GET",rawTarget:"/v1/capabilities",body:null}),503,"provider_unavailable");
// Historical primitive test vector remains valid at crypto level, not a
// canonical draft.20 HTTP route. It has intentionally placeholder identities.
const fixture=JSON.parse(readFileSync(new URL("../fixtures/http-signature-request.json",import.meta.url),"utf8"));
check("historical primitive exact vector",()=>assert(ed25519.verify(Buffer.from(fixture.signatureValueBase64,"base64"),Buffer.from(fixture.signatureBase,"ascii"),Buffer.from(fixture.publicKeyRawBase64url,"base64url"),{zip215:false})));
check("historical fixture not draft20 routing",()=>assert.equal(classifyRawTarget(fixture.request.method,new URL(fixture.request.targetURI).pathname).status,400));
console.log(JSON.stringify({kind:"C03_1_EXISTING_CIRCLE_CRYPTO_COMPONENT",node:process.version,library:"@noble/curves@2.4.0",checks:messages.length,passed:messages,actualConformance:"NOT_RUN",actualRawTLSIngress:"NOT_RUN",lifecycleTimeNonce:"NOT_RUN",publicRoutes:"DISABLED"}));
