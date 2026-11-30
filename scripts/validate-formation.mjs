// Test-only formation contract model. No MLS engine or production verifier.
import assert from "node:assert/strict";
import { createHash, createPublicKey, verify } from "node:crypto";
import { readFile } from "node:fs/promises";
const load = async name => JSON.parse(await readFile(new URL("../protocol/fixtures/"+name,import.meta.url),"utf8"));
const v=await load("formation-v1.json"), provision=await load("circle-provision.json");
assert.equal(v.status,"formation-contract-vector-not-MLS");
const canonical=x=>{
  if(x===null)return "null";
  if(typeof x==="string"){assert.match(x,/^[\x20-\x7e]*$/);return JSON.stringify(x);}
  if(typeof x==="number"){assert(Number.isSafeInteger(x)&&x>=0);return String(x);}
  if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
  assert(x&&typeof x==="object");return "{"+Object.keys(x).sort().map(k=>canonical(k)+":"+canonical(x[k])).join(",")+"}";
};
const hash=(label,x)=>createHash("sha256").update(label+"\0"+canonical(x),"utf8").digest("base64url");
const b64=(s,n)=>typeof s==="string"&&Buffer.from(s,"base64url").length===n&&Buffer.from(s,"base64url").toString("base64url")===s;
const fields=(x,keys)=>assert.deepEqual(Object.keys(x).sort(),[...keys].sort());
const distinct=xs=>assert.equal(new Set(xs).size,xs.length);
const dkeys=["formationProfile","circleID","formationID","providerOrigin","creatorMemberID","issuedAt","expiresAt"];
function route(i,offers){
  fields(i,["type",...dkeys,"mlsVersion","cipherSuite"]);
  assert.equal(i.type,"invite");assert.equal(i.formationProfile,"cda-formation-v1");
  for(const k of ["circleID","formationID","creatorMemberID"])assert(b64(i[k],16));
  assert.notEqual(i.circleID,i.formationID);
  assert(i.providerOrigin.startsWith("https://")&&new URL(i.providerOrigin).origin===i.providerOrigin);
  assert(Number.isSafeInteger(i.issuedAt)&&Number.isSafeInteger(i.expiresAt)&&i.expiresAt-i.issuedAt===86400);
  assert.equal(i.mlsVersion,1);assert(Number.isInteger(i.cipherSuite)&&i.cipherSuite>0&&i.cipherSuite<=65535);
  const I=hash("CDA/1/invitation",i);assert(offers.length>=2);
  for(const o of offers){
    fields(o,["type","invitationCommitment","memberID","authorizationKey","mlsCredentialDigest","mlsSignatureKeyDigest","keyPackageDigest"]);
    assert.equal(o.type,"offer");assert.equal(o.invitationCommitment,I);assert(b64(o.memberID,16));
    fields(o.authorizationKey,["keyID","algorithm","publicKey"]);assert.equal(o.authorizationKey.algorithm,"ed25519");assert(b64(o.authorizationKey.keyID,16)&&b64(o.authorizationKey.publicKey,32));
    assert(b64(o.mlsCredentialDigest,32)&&b64(o.mlsSignatureKeyDigest,32));
    assert(o.memberID===i.creatorMemberID?o.keyPackageDigest===null:b64(o.keyPackageDigest,32));
  }
  const mids=offers.map(o=>o.memberID);distinct(mids);assert.deepEqual(mids,[...mids].sort());assert(mids.includes(i.creatorMemberID));
  distinct(offers.map(o=>o.authorizationKey.publicKey));distinct(offers.map(o=>o.mlsSignatureKeyDigest));distinct(offers.filter(o=>o.keyPackageDigest!==null).map(o=>o.keyPackageDigest));
  const D=Object.fromEntries(dkeys.map(k=>[k,i[k]]));D.roster=offers.map(({memberID,authorizationKey})=>({memberID,authorizationKey}));return D;
}
function derive(i,offers,e){
  const D=route(i,offers),routingCommitment=hash("CDA/1/routing-roster",D);
  fields(e,["mlsGroupID","mlsEpoch","groupContextDigest","welcomeDigest","epochAuthenticator"]);
  assert.equal(e.mlsGroupID,i.circleID);assert.equal(e.mlsEpoch,"1");for(const k of ["groupContextDigest","welcomeDigest","epochAuthenticator"])assert(b64(e[k],32)); // synthetic suite-1 fixture only
  const C=hash("CDA/1/formation-context",{invitation:i,offers,routingCommitment,...e});
  return {D,invitationCommitment:hash("CDA/1/invitation",i),routingCommitment,formationContextCommitment:C,rosterCommitment:hash("CDA/1/roster-commitment",{descriptor:D,formationContextCommitment:C})};
}
const {D,...result}=derive(v.invitation,v.offers,v.localEvidence);assert.deepEqual(result,v.expected);assert.deepEqual(provision,{...D,formationContextCommitment:result.formationContextCommitment,rosterCommitment:result.rosterCommitment});
const i=v.invitation, ids=D.roster.map(m=>m.memberID), R=result.rosterCommitment;
const clone=x=>JSON.parse(JSON.stringify(x));
const qr=x=>"CDA1:"+Buffer.from(canonical(x)).toString("base64url");
function decodeQR(s){assert(s.startsWith("CDA1:"));const bytes=Buffer.from(s.slice(5),"base64url");assert.equal(bytes.toString("base64url"),s.slice(5));const raw=new TextDecoder("utf-8",{fatal:true}).decode(bytes),x=JSON.parse(raw);assert.equal(raw,canonical(x));return x;}
for(const x of [i,...v.offers])assert.deepEqual(decodeQR(qr(x)),x);
assert.throws(()=>decodeQR("CDA1:"+Buffer.from('{"type":"invite","type":"invite"}').toString("base64url")));
assert.throws(()=>derive(i,[...v.offers].reverse(),v.localEvidence));
assert.throws(()=>derive(i,[v.offers[0],v.offers[0]],v.localEvidence));
for(const k of ["circleID","formationID","providerOrigin","cipherSuite"]){const x=clone(i);x[k]=k==="providerOrigin"?"https://other.example":k==="cipherSuite"?2:ids[1];assert.throws(()=>derive(x,v.offers,v.localEvidence));}
for(const k of ["mlsCredentialDigest","mlsSignatureKeyDigest","keyPackageDigest"]){const x=clone(v.offers);x[1][k]=Buffer.alloc(32,7).toString("base64url");assert.notEqual(derive(i,x,v.localEvidence).rosterCommitment,R);}
const otherKey=clone(v.offers);otherKey[1].authorizationKey.publicKey=Buffer.alloc(32,9).toString("base64url");assert.notEqual(derive(i,otherKey,v.localEvidence).rosterCommitment,R);
for(const k of ["groupContextDigest","welcomeDigest","epochAuthenticator"]){const e={...v.localEvidence,[k]:Buffer.alloc(32,13).toString("base64url")};assert.notEqual(derive(i,v.offers,e).rosterCommitment,R);}
assert.throws(()=>derive(i,v.offers,{...v.localEvidence,mlsEpoch:"2"}));assert.throws(()=>derive(i,v.offers,{...v.localEvidence,mlsGroupID:ids[0]}));
const ready=ids.map(memberID=>({type:"ready",invitationCommitment:result.invitationCommitment,memberID,rosterCommitment:R}));
function readySet(qrs){const got=qrs.map(decodeQR);for(const q of got){fields(q,["type","invitationCommitment","memberID","rosterCommitment"]);assert.equal(q.type,"ready");assert.equal(q.invitationCommitment,result.invitationCommitment);assert.equal(q.rosterCommitment,R);}assert.deepEqual(got.map(q=>q.memberID).sort(),ids);}
readySet(ready.map(qr));assert.throws(()=>readySet(ready.slice(0,2).map(qr)));assert.throws(()=>readySet([ready[0],ready[0],ready[2]].map(qr)));assert.throws(()=>readySet([ready[0],{...ready[1],rosterCommitment:result.routingCommitment},ready[2]].map(qr)));
const body={formationID:i.formationID,rosterCommitment:R};
function signatureBase(r,payload,alter={}){
  const key=D.roster.find(m=>m.memberID===r.memberID).authorizationKey;
  const digest="sha-256=:"+createHash("sha256").update(canonical(payload)).digest("base64")+":";
  const params='("@method" "@target-uri" "cda-member-id" "content-digest";sf "content-type");created=1796040120;expires=1796040420;keyid="'+key.keyID+'";nonce="'+r.nonce+'";tag="cda-v1"';
  return {digest,key,base:[ '"@method": '+(alter.method??r.method),'"@target-uri": '+(alter.origin??i.providerOrigin)+"/v1/circles/"+i.circleID+r.suffix,'"cda-member-id": '+(alter.memberID??r.memberID),'"content-digest";sf: '+digest,'"content-type": application/json','"@signature-params": '+params].join("\n")};
}
function verifyRequest(r,payload,alter){const {digest,key,base}=signatureBase(r,payload,alter);const pub=createPublicKey({key:Buffer.concat([Buffer.from("302a300506032b6570032100","hex"),Buffer.from(key.publicKey,"base64url")]),format:"der",type:"spki"});return digest===r.contentDigest&&verify(null,Buffer.from(base),pub,Buffer.from(r.signatureValueBase64,"base64"));}
for(const r of v.requests){const p=r.method==="PUT"?provision:body;assert(verifyRequest(r,p));assert(!verifyRequest(r,p,{origin:"https://other.example"}));assert(!verifyRequest(r,p,{method:"GET"}));assert(!verifyRequest(r,p,{memberID:ids.find(x=>x!==r.memberID)}));assert(!verifyRequest(r,{...p,rosterCommitment:result.routingCommitment}));}
// Pure sequential state model: no claim about real provider transactions or durable replay protection.
function model(){return {state:"pending",outcome:"pending",confirmed:new Set(),nonces:new Set(),keys:new Map(ids.map(x=>[x,"pending"])),aborter:null};}
function step(s,who,p,n,now,op="activate"){
  if(!ids.includes(who))return 403;
  if(s.nonces.has(who+":"+n))return 401;s.nonces.add(who+":"+n);
  if(canonical(p)!==canonical(body))return 409;
  if(s.state==="pending"&&now>=i.expiresAt){s.state="closed";s.outcome="expired";for(const x of ids)s.keys.set(x,"revoked");}
  if(s.state==="closed")return op==="abort"&&s.outcome==="aborted"&&s.aborter===who?200:410;
  if(s.state==="active")return op==="abort"?409:200;
  if(op==="abort"){s.state="closed";s.outcome="aborted";s.aborter=who;for(const x of ids)s.keys.set(x,"revoked");return 200;}
  s.confirmed.add(who);if(s.confirmed.size!==ids.length)return 202;
  s.state="active";s.outcome="activated";for(const x of ids)s.keys.set(x,"active");return 200;
}
let m=model(), now=i.issuedAt+120;
assert.equal(step(m,ids[0],body,"1",now),202);assert.equal(step(m,ids[0],body,"1",now),401);assert.equal(step(m,ids[0],body,"2",now),202);assert.equal(m.confirmed.size,1);
assert.equal(step(m,ids[1],{...body,formationID:ids[1]},"3",now),409);assert.equal(step(m,ids[1],body,"4",now),202);assert.equal(step(m,ids[2],body,"5",now),200);assert([...m.keys.values()].every(k=>k==="active"));assert.equal(step(m,ids[2],body,"6",now),200);assert.equal(step(m,ids[1],body,"7",now,"abort"),409);
m=model();assert.equal(step(m,ids[1],body,"8",now,"abort"),200);assert.equal(step(m,ids[1],body,"9",now,"abort"),200);assert.equal(step(m,ids[0],body,"10",now),410);assert([...m.keys.values()].every(k=>k==="revoked"));
m=model();assert.equal(step(m,ids[0],body,"11",i.expiresAt),410);assert.equal(m.outcome,"expired");assert.equal(step(m,ids[1],body,"12",i.expiresAt+1),410);
console.log("PASS formation: 4 independently generated commitments; 5 Ed25519 HTTP signatures; QR/canonicalization and substitution negatives; sequential activation/abort/expiry model. MLS, devices and provider transactions NOT_RUN.");
