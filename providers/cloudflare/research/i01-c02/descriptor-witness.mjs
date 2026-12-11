// Pure local descriptor component, independent Node SHA-256 reference.
// No request admission, namespace or storage effect.
import assert from "node:assert/strict";
import {createHash,createPrivateKey,createPublicKey} from "node:crypto";
import {readFileSync} from "node:fs";
import {validateProvisionBody,validateStoredFormation,firstProvisionFacts,canonicalProvisionShape} from "../../src/formation-descriptor.mjs";
const fixture=readFileSync(new URL("../../fixtures/circle-provision.jcs.json",import.meta.url));
const original=JSON.parse(fixture.toString("utf8"));
// Draft.21 (CDA-E04): seven-field D; a client never proposes a CircleID.
assert(!Object.hasOwn(original,"circleID"));
const canon=v=>Array.isArray(v)?"["+v.map(canon).join(",")+"]":v!==null&&typeof v==="object"?"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canon(v[k])).join(",")+"}":JSON.stringify(v);
const bytes=v=>Buffer.from(canon(v),"utf8");
const recompute=v=>{
 const {formationContextCommitment:C,rosterCommitment:_,...D}=v;
 return {...D,formationContextCommitment:C,rosterCommitment:createHash("sha256").update("CDA/1/roster-commitment\0","ascii").update(canon({descriptor:D,formationContextCommitment:C}),"utf8").digest("base64url")};
};
const expected=await validateProvisionBody(fixture);
assert.equal(expected.kind,"validated-descriptor",JSON.stringify(expected));
assert.equal(expected.rosterCommitment,original.rosterCommitment);
assert.equal(recompute(original).rosterCommitment,original.rosterCommitment);
assert.deepEqual(Buffer.from(expected.fullJCS),fixture);
const restored=await validateStoredFormation(expected.descriptorJCS,expected.formationContextCommitment,expected.rosterCommitment);
assert.equal(restored.kind,"validated-descriptor");assert.deepEqual(Buffer.from(restored.fullJCS),fixture);
const checked=["historical-exact-JCS-and-independent-R","stored-D-C-R-reconstruction"];
const test=async(name,b,status,code)=>{
 const r=await validateProvisionBody(b);assert.equal(r.status,status,name+": "+JSON.stringify(r));assert.equal(r.code,"cda."+code,name);checked.push(name);
};
const mutate=async(name,change,status=422,code="semantic_error",bind=true)=>{
 const v=structuredClone(original);change(v);await test(name,bytes(bind?recompute(v):v),status,code);
};
await test("pretty-printed-not-JCS",Buffer.from(JSON.stringify(original,null,2)),400,"invalid_request");
await test("leading-whitespace",Buffer.concat([Buffer.from(" "),fixture]),400,"invalid_request");
await test("duplicate-unescaped-name",Buffer.from(fixture.toString().replace('"formationID":','"formationID":"AAECAwQFBgcICQoLDA0ODw","formation\\u0049D":')),400,"invalid_request");
await test("BOM",Buffer.concat([Buffer.from([239,187,191]),fixture]),400,"invalid_request");
await test("invalid-UTF8",Buffer.from([0xc3,0x28]),400,"invalid_request");
await test("negative-zero-number",Buffer.from(fixture.toString().replace('"issuedAt":'+original.issuedAt,'"issuedAt":-0')),400,"invalid_request");
await test("exponent-number",Buffer.from(fixture.toString().replace('"issuedAt":'+original.issuedAt,'"issuedAt":1e9')),400,"invalid_request");
await test("oversized",Buffer.alloc(16385,32),400,"invalid_request");
await mutate("extra-domain-field",v=>v.label="forbidden",400,"invalid_request");
await mutate("client-proposed-circleID",v=>v.circleID="AAECAwQFBgcICQoLDA0ODw",400,"invalid_request");
await mutate("missing-C",v=>delete v.formationContextCommitment,400,"invalid_request",false);
await mutate("unknown-formation-profile",v=>v.formationProfile="other",400,"invalid_request");
await mutate("wrong-algorithm",v=>v.roster[0].authorizationKey.algorithm="other",400,"invalid_request");
await mutate("one-member",v=>v.roster=v.roster.slice(0,1),422,"semantic_error");
await mutate("nine-members",v=>v.roster=Array(9).fill(v.roster[0]),422,"semantic_error");
await mutate("unsorted-roster",v=>v.roster.reverse());
await mutate("duplicate-member-id",v=>v.roster[1].memberID=v.roster[0].memberID);
await mutate("duplicate-public-material",v=>v.roster[1].authorizationKey.publicKey=v.roster[0].authorizationKey.publicKey);
await mutate("missing-creator",v=>v.creatorMemberID=Buffer.alloc(16,123).toString("base64url"));
await mutate("noncanonical-id",v=>v.formationID=v.formationID.slice(0,-1)+"B");
await mutate("noncanonical-key-encoding",v=>v.roster[0].authorizationKey.publicKey+="=");
await mutate("identity-public-point",v=>v.roster[0].authorizationKey.publicKey=Buffer.from([1,...Array(31).fill(0)]).toString("base64url"));
await mutate("small-order-public-point",v=>v.roster[0].authorizationKey.publicKey=Buffer.alloc(32).toString("base64url"));
await mutate("invalid-C-encoding",v=>v.formationContextCommitment="wrong");
await mutate("R-not-recomputed",v=>v.formationContextCommitment=Buffer.alloc(32,7).toString("base64url"),422,"semantic_error",false);
await mutate("noncanonical-origin-default-port",v=>v.providerOrigin="https://provider.example:443");
await mutate("noncanonical-origin-path",v=>v.providerOrigin="https://provider.example/");
await mutate("unequal-fixed-window",v=>v.expiresAt++);
await mutate("numeric-range",v=>v.expiresAt=253402300800,400,"invalid_request");
assert.equal((await validateStoredFormation(Buffer.from("{}"),expected.formationContextCommitment,expected.rosterCommitment)).status,400);
assert.equal((await validateStoredFormation(expected.descriptorJCS,Buffer.alloc(32,7).toString("base64url"),expected.rosterCommitment)).status,422);
checked.push("corrupt-persisted-D-C-R");
const D=expected.descriptor,creator=D.roster.find(m=>m.memberID===D.creatorMemberID);
assert(!Object.hasOwn(D,"circleID"));assert.equal(Object.keys(D).length,7);
const scope={origin:D.providerOrigin,formationID:D.formationID,memberID:D.creatorMemberID,keyID:creator.authorizationKey.keyID};
const temporal=(name,record,s,now,status,code)=>{
 const r=firstProvisionFacts(record,s,now);
 if(status===200){assert.equal(r.kind,"local-provision-facts",name);assert.equal(r.authority,"NONE",name);}
 else{assert.equal(r.status,status,name);assert.equal(r.code,"cda."+code,name);}
 checked.push(name);
};
temporal("F-minus-one-no-skew",expected,scope,D.issuedAt-1,422,"semantic_error");
temporal("F-inclusive",expected,scope,D.issuedAt,200);
temporal("E-minus-one",expected,scope,D.expiresAt-1,200);
temporal("E-exclusive",expected,scope,D.expiresAt,410,"formation_expired");
temporal("wrong-origin-scope",expected,{...scope,origin:"https://other.invalid"},D.issuedAt,401,"authentication_failed");
temporal("wrong-formation-scope",expected,{...scope,formationID:Buffer.alloc(16,2).toString("base64url")},D.issuedAt,401,"authentication_failed");
temporal("circle-route-scope-is-not-provision",expected,{origin:scope.origin,circleID:D.formationID,memberID:scope.memberID,keyID:scope.keyID},D.issuedAt,401,"authentication_failed");
temporal("wrong-creator-scope",expected,{...scope,memberID:D.roster.find(m=>m.memberID!==D.creatorMemberID).memberID},D.issuedAt,401,"authentication_failed");
temporal("wrong-key-scope",expected,{...scope,keyID:Buffer.alloc(16,8).toString("base64url")},D.issuedAt,401,"authentication_failed");
temporal("unrepresentable-clock",expected,scope,NaN,503,"provider_unavailable");
const limit=253402300799;
for(const [offset,status,code] of [[601,200,undefined],[600,503,"provider_unavailable"],[0,503,"provider_unavailable"]]){
 const v=recompute({...original,issuedAt:limit-offset-86400,expiresAt:limit-offset});
 const r=await validateProvisionBody(bytes(v));assert.equal(r.kind,"validated-descriptor");
 temporal("E-plus-horizon-"+offset,r,scope,v.issuedAt,status,code);
 if(offset===600)temporal("elapsed-before-horizon-denial",r,scope,v.expiresAt,410,"formation_expired");
}
// Upper roster bound and real independently generated test-only points.
const members=Array.from({length:8},(_,i)=>{
 const pk=createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),Buffer.alloc(32,i+1)]),format:"der",type:"pkcs8"});
 return {memberID:Buffer.alloc(16,i+10).toString("base64url"),authorizationKey:{algorithm:"ed25519",keyID:Buffer.alloc(16,i+40).toString("base64url"),publicKey:createPublicKey(pk).export({format:"der",type:"spki"}).subarray(-32).toString("base64url")}};
}).sort((a,b)=>a.memberID<b.memberID?-1:1);
const eight=recompute({...original,roster:members,creatorMemberID:members[0].memberID});
assert.equal((await validateProvisionBody(bytes(eight))).kind,"validated-descriptor");
assert.equal(canonicalProvisionShape(bytes(eight)),true);
checked.push("eight-member-upper-bound");
console.log(JSON.stringify({kind:"C03_3C2_PURE_DESCRIPTOR_COMPLETE",checks:checked.length,passed:checked,actualConformance:"NOT_RUN",firstProvisionAuthority:"NONE"}));
