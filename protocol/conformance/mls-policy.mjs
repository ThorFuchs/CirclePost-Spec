// CDA-MLS-001 *synthetic client policy witness*, not an MLS engine, wire
// parser, crypto verification routine, SDK or durable storage implementation.
// All "verified" metadata represents an already fully authenticated engine
// result. Never use these booleans as a security boundary in production.
import {createHash} from "node:crypto";
import {isDeepStrictEqual as equal} from "node:util";
export const PROFILE=Object.freeze({
 profile:"circle-mls-v1",protocolVersion:1,cipherSuite:1,
 cipherSuiteName:"MLS_128_DHKEMX25519_AES128GCM_SHA256_Ed25519",
 wireFormat:2,credentialType:1,initialEpoch:"1",
 maxKeyPackageLifetimeSeconds:86400,maxMessageBytes:65536,
 maxPastEpochs:0,maxSkippedGenerationKeys:0,maxForwardGenerationSteps:1024,
 maxRecordsPerLanePerEpoch:4096,suggestedSelfUpdateSeconds:604800
});
const U64=(1n<<64n)-1n;
function require(ok,msg){if(!ok)throw new Error(msg);}
function b64(v,n){
 return typeof v==="string"&&Buffer.from(v,"base64url").toString("base64url")===v&&(n===undefined||Buffer.from(v,"base64url").length===n);
}
function dec(v){require(typeof v==="string"&&v.length<=20&&/^(0|[1-9][0-9]*)$/.test(v)&&v===v.trim()&&BigInt(v)<=18446744073709551615n,"noncanonical or out-of-domain decimal");return BigInt(v);}
function epoch(v){const x=dec(v);require(x>=1n&&x<=U64,"epoch range");return x;}
function nextEpoch(v){const x=epoch(v);require(x<U64,"epoch exhausted");return String(x+1n);}
function second(v){return Number.isSafeInteger(v)&&v>=0&&v<=253402300799;}
function origin(v){try{return typeof v==="string"&&/^https:\/\/[\x21-\x7e]+$/.test(v)&&new URL(v).origin===v;}catch{return false;}}
function messageID(v){
 if(typeof v!=="string")return false;
 const a=v.split(".");return a.length===3&&a[0]==="m1"&&/^(0|[1-9][0-9]*)$/.test(a[1])&&a[1]===a[1].trim()&&second(Number(a[1]))&&b64(a[2],16);
}
export function authenticatedData({origin:o,circleID,memberID,messageID:id,atHead}){
 require(origin(o)&&b64(circleID,16)&&b64(memberID,16)&&messageID(id),"invalid binding scope");
 require(dec(atHead)<U64,"reserved floor is not a predecessor");return Buffer.from(JSON.stringify(["CDA/1/MLS-log",o,circleID,memberID,id,atHead]),"utf8");
}
export function validKeyPackageWindow({notBefore,notAfter,finalizationExpiresAt,now,clockTrusted}){
 return clockTrusted===true&&[notBefore,notAfter,finalizationExpiresAt,now].every(second)&&notBefore<=now&&now<notAfter&&notAfter<=finalizationExpiresAt&&notAfter-notBefore<=PROFILE.maxKeyPackageLifetimeSeconds;
}
export function generationAllowed(next,generation){
 return Number.isSafeInteger(next)&&Number.isSafeInteger(generation)&&next>=0&&generation>=next&&generation<PROFILE.maxRecordsPerLanePerEpoch&&generation-next<=PROFILE.maxForwardGenerationSteps;
}
function rosterValid(roster,own){
 return Array.isArray(roster)&&roster.length>=2&&roster.length<=8&&
 roster.every(x=>b64(x.memberID,16)&&b64(x.mlsSignatureKey,32)&&b64(x.cdaKey,32)&&x.mlsSignatureKey!==x.cdaKey)&&
 new Set(roster.map(x=>x.memberID)).size===roster.length&&
 new Set(roster.flatMap(x=>[x.mlsSignatureKey,x.cdaKey])).size===2*roster.length&&roster.some(x=>x.memberID===own);
}
function sorted(roster){return [...roster].sort((a,b)=>a.memberID<b.memberID?-1:a.memberID>b.memberID?1:0);}
export function createState(scope,roster){
 // draft.21 (CDA-E04): the MLS group_id is the FormationID; the provider-assigned CircleID is bound in the AAD.
 require(origin(scope.origin)&&b64(scope.circleID,16)&&b64(scope.formationID,16)&&scope.formationID!==scope.circleID&&b64(scope.memberID,16)&&rosterValid(roster,scope.memberID),"invalid pinned scope");
 return {scope:structuredClone(scope),roster:structuredClone(sorted(roster)),epoch:"1",cursor:"0",head:"0",closure:null,blocked:null,
  liveSecrets:true,incomplete:false,send:{application:0,commit:0},echoNext:{application:0,commit:0},receive:{},outbox:null,outcomes:[],intent:null};
}
const copy=s=>structuredClone(s);
function fail(s,reason){const x=copy(s);x.blocked=x.blocked??reason;return x;}
function eraseIfDrained(s){
 if(s.closure&&s.cursor===s.closure.finalHead){
   if(s.outbox)s.outcomes.push({kind:"unresolved-at-drain",messageID:s.outbox.messageID});
   s.outbox=null;s.liveSecrets=false;s.send={};s.echoNext={};s.receive={};
 }
 return s;
}
export function observeHead(s,h){
 try{
   require(h&&["active","closed"].includes(h.state),"invalid head state");
   const head=dec(h.head),floor=dec(h.retentionFloor),cursor=dec(s.cursor);
   require(head<U64,"reserved floor is not a head");
   require(floor>=1n&&floor<=head+1n,"invalid floor");
   if(s.closure&&h.state==="active")return copy(s); // stale active response cannot reopen
   if(h.state==="active")require(!Object.hasOwn(h,"closedAt"),"active closure timestamp");
   if(h.state==="closed"){
     require(second(h.closedAt)&&(!s.closure||equal(s.closure,{finalHead:h.head,closedAt:h.closedAt})),"inconsistent closure");
   }
   require(head>=cursor&&head>=dec(s.head),"regressed head");
   const x=copy(s);x.head=h.head;
   if(h.state==="closed")x.closure={finalHead:h.head,closedAt:h.closedAt};
   if(cursor+1n<floor){x.incomplete=true;return fail(x,"retention-gap");}
   return eraseIfDrained(x);
 }catch{return fail(s,"invalid-head");}
}
function validOuter(s,e){
 return e&&e.wire&&e.wire.version===1&&e.wire.format===2&&e.wire.groupID===s.scope.formationID&&
  ["application","commit"].includes(e.wire.kind)&&b64(e.payload)&&
  Buffer.from(e.payload,"base64url").length>=1&&Buffer.from(e.payload,"base64url").length<=PROFILE.maxMessageBytes&&
  messageID(e.messageID)&&s.roster.some(x=>x.memberID===e.senderMemberID);
}
function expectedAAD(s,e){return authenticatedData({origin:s.scope.origin,circleID:s.scope.circleID,memberID:e.senderMemberID,messageID:e.messageID,atHead:s.cursor}).toString("utf8");}
function verifiedResult(s,e,v){
 const pinned=s.roster.find(x=>x.memberID===e.senderMemberID);
 return v&&v.verified===true&&v.senderMemberID===e.senderMemberID&&v.signatureKey===pinned?.mlsSignatureKey&&
  v.epoch===e.wire.epoch&&v.kind===e.wire.kind&&v.aad===e.wire.aad&&v.aad===expectedAAD(s,e);
}
function commitAllowed(s,v){
 return v.proposalCount===0&&v.hasPath===true&&v.freshPath===true&&v.extensionsEmpty===true&&
  v.nextEpoch===nextEpoch(s.epoch)&&rosterValid(v.resultingRoster,s.scope.memberID)&&equal(sorted(v.resultingRoster),s.roster);
}
function digest(e){return createHash("sha256").update(Buffer.from(e.payload,"base64url")).digest("base64url");}
function ownMatch(s,e){
 const o=s.outbox;
 return o&&e.senderMemberID===s.scope.memberID&&o.messageID===e.messageID&&o.payload===e.payload&&equal(o.wire,e.wire)&&
  dec(e.sequence)===dec(o.atHead)+1n&&(!o.receiptSequence||o.receiptSequence===e.sequence);
}
export function prepareOutbound(s,e,v){
 // Caller may expose bytes only after this complete state is committed
 // durably. A failed/uncertain real engine preparation requires recovery.
 require(!s.blocked&&!s.closure&&s.liveSecrets&&!s.outbox&&s.head===s.cursor,"outbound not eligible");
 require(validOuter(s,e)&&e.senderMemberID===s.scope.memberID&&e.wire.epoch===s.epoch&&verifiedResult(s,e,v),"unverified local preparation");
 const lane=e.wire.kind;require(generationAllowed(s.echoNext[lane],v.generation)&&v.generation===s.send[lane],"invalid sending generation or burned-generation gap");
 require(!s.outcomes.some(o=>o.messageID===e.messageID&&(o.kind.startsWith("own-")||o.kind==="slot-lost")),"reused prepared MessageID");
 if(lane==="commit")require(commitAllowed(s,v),"invalid staged Commit");
 const x=copy(s);x.send[lane]=v.generation+1;
 x.outbox={messageID:e.messageID,atHead:s.cursor,payload:e.payload,wire:copy(e.wire),digest:digest(e),generation:v.generation,stagedCommit:lane==="commit",receiptSequence:null,intentID:null};
 return x;
}
export function retryBytes(s){
 if(s.blocked||s.closure||!s.liveSecrets||!s.outbox||s.outbox.wire.epoch!==s.epoch||(s.outbox.intentID!==null&&s.intent?.cancelRequested))return null;
 return {messageID:s.outbox.messageID,atHead:s.outbox.atHead,payload:s.outbox.payload};
}
export function acceptReceipt(s,r){
 try{
   const o=s.outbox;
   if(!o||r.messageID!==o.messageID){
     // A late response for a prior exact echo is independent of a new outbox.
     // Never recreate pending state, merge a Commit or advance the cursor.
     const previous=s.outcomes.find(x=>x.messageID===r.messageID&&["own-application","own-commit"].includes(x.kind));
     if(previous){require(previous.sequence===r.sequence&&previous.digest===r.digest,"conflicting late receipt");return copy(s);}
     if(s.outcomes.some(x=>x.messageID===r.messageID&&["abandoned-uncertain","unresolved-at-drain"].includes(x.kind)))return copy(s);
     require(false,"receipt has no durable witness");
   }
   require(r.messageID===o.messageID&&r.digest===o.digest&&dec(r.sequence)===dec(o.atHead)+1n&&dec(r.sequence)>dec(s.cursor)&&(!o.receiptSequence||o.receiptSequence===r.sequence),"receipt mismatch");
   const x=copy(s);x.outbox.receiptSequence=r.sequence;return x;
 }catch{return fail(s,"invalid-receipt");}
}
export function integrate(s,e,v){
 if(s.blocked)return copy(s);
 try{
   require(s.liveSecrets,"no operational state");
   require(dec(e.sequence)===dec(s.cursor)+1n&&dec(e.sequence)<=dec(s.head),"missing or unexpected sequence");
   require(!s.closure||dec(e.sequence)<=dec(s.closure.finalHead),"past final head");
   require(validOuter(s,e),"invalid outer framing");
   const current=epoch(s.epoch),entryEpoch=epoch(e.wire.epoch),x=copy(s);
   if(entryEpoch<current){x.incomplete=true;return fail(x,"stale-epoch-deviation");}
   require(entryEpoch===current,"future epoch");
   const lane=e.wire.kind,own=e.senderMemberID===s.scope.memberID;
   if(own){
      require(ownMatch(s,e),"own echo not exactly prepared");
      require((lane==="commit")===s.outbox.stagedCommit,"staged state mismatch");
   }else{
      require(verifiedResult(s,e,v),"invalid authenticated sender or AAD");
      const next=s.receive[e.senderMemberID]?.[lane]??0;
      require(generationAllowed(next,v.generation),"generation bound or replay");
      if(lane==="commit")require(commitAllowed(s,v),"invalid Commit policy");
      x.receive[e.senderMemberID]={...x.receive[e.senderMemberID],[lane]:v.generation+1};
   }
   x.outcomes.push({kind:(own?"own-":"peer-")+lane,sequence:e.sequence,messageID:e.messageID,digest:digest(e),authenticated:true});
   if(own){
      x.echoNext[lane]=s.outbox.generation+1;
      if(s.outbox.intentID!==null){require(x.intent?.id===s.outbox.intentID,"intent mismatch");x.intent.status="accepted";}
      x.outbox=null;
   }else if(s.outbox){
      // A fully authenticated *different* Member occupies the only possible
      // successor slot. A known positive receipt would contradict this.
      require(dec(e.sequence)===dec(s.outbox.atHead)+1n&&!s.outbox.receiptSequence,"contradictory successor evidence");
      x.outcomes.push({kind:"slot-lost",messageID:s.outbox.messageID,atHead:s.outbox.atHead,winnerSequence:e.sequence,winnerDigest:digest(e)});
      if(s.outbox.intentID!==null){require(x.intent?.id===s.outbox.intentID,"intent mismatch");x.intent.status=x.intent.cancelRequested?"cancelled":"pending";}
      x.outbox=null;
   }
   if(lane==="commit"){
      x.epoch=nextEpoch(s.epoch);x.send={application:0,commit:0};x.echoNext={application:0,commit:0};x.receive={};
   }
   x.cursor=e.sequence;return eraseIfDrained(x);
 }catch{return fail(s,"blocked-entry");}
}
export function abandon(s){
 const x=copy(s);if(x.outbox)x.outcomes.push({kind:"abandoned-uncertain",messageID:x.outbox.messageID});
 x.outbox=null;x.liveSecrets=false;x.send={};x.echoNext={};x.receive={};x.blocked=x.blocked??"local-abandonment";return x;
}

// Separate local application intent witness. The revision is an opaque local
// immutable reference, not wire content or proof of actual secure storage.
export function queueIntent(s,id,revision){
 require(typeof id==="string"&&id.length>0&&typeof revision==="string"&&revision.length>0&&!s.outbox&&(!s.intent||["accepted","cancelled"].includes(s.intent.status)),"unresolved local intent");
 const x=copy(s);x.intent={id,revision,status:"pending",cancelRequested:false};return x;
}
export function prepareIntent(s,e,v){
 require(s.intent?.status==="pending"&&!s.intent.cancelRequested&&e.wire.kind==="application","no pending application intent");
 const x=prepareOutbound(s,e,v);x.outbox.intentID=x.intent.id;x.intent.status="prepared";return x;
}
export function cancelIntent(s){
 const x=copy(s);if(!x.intent||["accepted","cancelled"].includes(x.intent.status))return x;
 x.intent.cancelRequested=true;if(!x.outbox)x.intent.status="cancelled";return x;
}
