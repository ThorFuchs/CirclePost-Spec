// Independent Node test signer; private keys remain ONLY in this Node process.
// Public fixture identities are retained; test-only key material is replaced
// with unique deterministic Ed25519 keys. This is not a formation witness.
import {createHash,createPrivateKey,createPublicKey,sign} from "node:crypto";
const sha=bytes=>createHash("sha256").update(bytes).digest();
export function canonicalCircle(name){
 if(typeof name==="string"&&name.length===22&&/^[A-Za-z0-9_-]{21}[AQgw]$/.test(name))return name;
 return sha("C03.2 TEST ONLY circle "+name).subarray(0,16).toString("base64url");
}
export function signedDriver(transport,fixture){
 const keys=new Map();
 function testKey(memberID,keyID){
  const seed=sha("C03.3 TEST ONLY member "+memberID+" key "+keyID);
  const privateKey=createPrivateKey({key:Buffer.concat([Buffer.from("302e020100300506032b657004220420","hex"),seed]),format:"der",type:"pkcs8"});
  const publicKey=createPublicKey(privateKey).export({format:"der",type:"spki"}).subarray(-32).toString("base64url");
  keys.set(memberID+":"+keyID,privateKey);return publicKey;
 }
 const roster=fixture.roster.map(m=>({...m,authorizationKey:{...m.authorizationKey,publicKey:testKey(m.memberID,m.authorizationKey.keyID)}}));
 const formation={...fixture,roster};
 function wire(p,operation,circleID){
  // Draft.21 (CDA-E04): provision/activation/formation-abort are addressed by
  // the client FormationID; every other operation by the CircleID.
  const origin=p.origin,base="/v1/circles/"+circleID,formationBase="/v1/formations/"+p.formationID;
  let method="GET",target,body=null;
  if(operation.kind==="head")target=base+"/head";
  else if(operation.kind==="leave"){method="POST";target=base+"/leave";}
  else if(operation.kind==="provision"){
   method="PUT";target=formationBase;body=Buffer.from(operation.rawBody,"base64url");
  }
  else if(operation.kind==="activate"||operation.kind==="abort"){
   method="POST";target=formationBase+(operation.kind==="activate"?"/activation":"/formation-abort");
   body=operation.rawBody!==undefined?Buffer.from(operation.rawBody,"base64url"):Buffer.from(JSON.stringify({formationID:operation.formationID,rosterCommitment:operation.rosterCommitment}),"utf8");
  }
  else if(operation.kind==="rotation-register"){
   method="PUT";target=base+"/members/"+p.memberID+"/authorization-key-rotations/"+operation.newKeyID;
   const key=testKey(p.memberID,operation.newKeyID);
   const reuse=operation.reuse?testKey(operation.reuse.memberID,operation.reuse.keyID):key;
   body=operation.rawBody!==undefined?Buffer.from(operation.rawBody,"base64url"):Buffer.from(JSON.stringify({algorithm:"ed25519",publicKey:operation.publicKey??reuse}),"utf8");
  }
  else if(operation.kind==="rotation-confirm"){
   method="POST";target=base+"/members/"+p.memberID+"/authorization-key-rotations/"+operation.newKeyID+"/confirm";
  }
  else if(operation.kind==="fetch")target=base+"/messages?after="+operation.after+(operation.limit===undefined?"":"&limit="+operation.limit);
  else if(operation.kind==="append"){method="POST";target=base+"/messages?atHead="+operation.atHead;body=Buffer.from(operation.payload,"base64url");}
  else throw Error("test signer operation not supported");
  const components=['"@method"','"@target-uri"','"cda-member-id"'];
  const lines=['"@method": '+method,'"@target-uri": '+origin+target,'"cda-member-id": '+p.memberID];
  const authority=new URL(origin).host,headers=[["Host",authority],["CDA-Member-ID",p.memberID]];
  if(body!==null){
   const digest="sha-256=:"+sha(body).toString("base64")+":";
   const media=operation.kind==="append"?"application/octet-stream":"application/json";
   headers.push(["Content-Type",media],["Content-Digest",digest],["Content-Length",String(body.length)]);
   components.push('"content-digest";sf','"content-type"');
   lines.push('"content-digest";sf: '+digest,'"content-type": '+media);
   if(operation.kind==="append"){
    headers.push(["CDA-Message-ID",operation.messageID]);
    components.push('"cda-message-id"');lines.push('"cda-message-id": '+operation.messageID);
   }
  }
  const params="("+components.join(" ")+");created="+p.createdAt+";expires="+p.expiresAt+';keyid="'+p.keyID+'";nonce="'+p.nonce+'";tag="cda-v1"';
  lines.push('"@signature-params": '+params);
  if(!keys.has(p.memberID+":"+p.keyID))testKey(p.memberID,p.keyID);
  const signature=sign(null,Buffer.from(lines.join("\n"),"ascii"),keys.get(p.memberID+":"+(operation.testSignWithKeyID??p.keyID)));
  headers.push(["Signature-Input","cda="+params],["Signature","cda=:"+signature.toString("base64")+":"]);
  return {method,rawTarget:target,externalOrigin:origin,rawTargetPreserved:true,occurrencesPreserved:true,authorityAgrees:true,framingQualified:true,contentIsExact:true,httpVersion:"1.1",authority,headerOccurrences:headers,body:body===null?null:body.toString("base64url")};
 }
 return {formation,driver:{
  async call(input){
   const circleID=canonicalCircle(input.circleID),out={...input,circleID};
   if(input.scope)out.scope={...input.scope,circleID:canonicalCircle(input.scope.circleID)};
   if(input.formation)out.formation={...input.formation,circleID};
   if(input.op==="seed-lifecycle")out.extraKeys=input.extraKeys.map(k=>({...k,publicKey:testKey(k.memberID,k.keyID)}));
   if(["admit","verify-only","handle","foreign-token"].includes(input.op)){
    const raw=wire(input.proof,input.operation,canonicalCircle(input.proof.circleID));
    if(input.tamper==="target")raw.rawTarget=raw.rawTarget.replace("atHead=0","atHead=1");
    if(input.tamper==="body"){
     const changed=Buffer.from(raw.body,"base64url");
     if(!changed.length)throw Error("body tamper fixture requires content");
     changed[0]^=1;raw.body=changed.toString("base64url");
    }
    if(input.tamper==="duplicate")raw.headerOccurrences.push(raw.headerOccurrences.find(h=>h[0]==="Signature"));
    if(input.tamper==="origin")raw.externalOrigin="https://other.invalid";
    out.raw=raw;out.signedKind=input.operation.kind;
    delete out.proof;delete out.operation;delete out.tamper;
   }
   return transport.call(out);
  },
  restart:()=>transport.restart()
 }};
}
