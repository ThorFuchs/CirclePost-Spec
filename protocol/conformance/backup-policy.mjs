// CP-BR-001 design oracle only. The authority/fence objects are synthetic
// inputs; this module establishes neither independent durable authority,
// cryptographic authentication, a distributed fence nor a Cloudflare restore.
import {createHash} from "node:crypto";
const R=7776000, MAX=Number.MAX_SAFE_INTEGER;
const DIGEST=/^[a-f0-9]{64}$/;
function req(x){if(!x)throw new Error("invalid recovery facts");}
function second(x){return Number.isSafeInteger(x)&&x>=0&&x<=MAX-R;}
function decimal(x){req(typeof x==="string"&&/^(0|[1-9][0-9]*)$/.test(x)&&x===x.trim());return BigInt(x);}
function encode(x){
 if(x===null||typeof x==="string"||typeof x==="boolean")return JSON.stringify(x);
 if(typeof x==="number"){req(Number.isSafeInteger(x));return JSON.stringify(x);}
 if(Array.isArray(x)){req(Object.keys(x).length===x.length);return "["+x.map(encode).join(",")+"]";}
 req(x&&Object.getPrototypeOf(x)===Object.prototype);
 return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+encode(x[k])).join(",")+"}";
}
export function cutDigest(state){return createHash("sha256").update("CirclePost/BR/model-only\0"+encode(state),"utf8").digest("hex");}
export function admitCandidate(authority,session,candidate,now){
 try{
   req(authority.phase==="quarantined"&&authority.independent===true&&authority.authenticated===true&&authority.namespaceLedgerCertain===true&&authority.noUnresolvedMutations===true);
   req(session.oldExecutionsFenced===true&&session.exclusive===true&&session.namespaceID===authority.namespaceID&&session.fence===authority.fence);
   req(candidate.namespaceID===authority.namespaceID&&candidate.circleID===authority.circleID&&candidate.revision===authority.revision);
   req(decimal(authority.fence)>0n&&decimal(authority.revision)>=0n&&DIGEST.test(authority.cutDigest));
   req(authority.build===session.build&&authority.configuration===session.configuration);
   req(second(now)&&second(authority.lastObservedSecond)&&now>=authority.lastObservedSecond&&session.clockTrusted===true);
   req(candidate.state.clock===authority.lastObservedSecond&&cutDigest(candidate.state)===authority.cutDigest);
   return {status:"candidate-only",fence:authority.fence,revision:authority.revision,preDigest:authority.cutDigest,now};
 }catch{return {status:"quarantine",code:"circlepost.delivery_service_unavailable"};}
}
export function reconcileLog(state,now){
 req(second(now)&&second(state.clock)&&now>=state.clock);
 const h=decimal(state.head),f=decimal(state.floor);
 req(f>=1n&&f<=h+1n&&BigInt(state.messages.length)===h-f+1n);
 let previous=-1,drop=0;
 for(let i=0;i<state.messages.length;i++){
   const m=state.messages[i];
   req(decimal(m.sequence)===f+BigInt(i)&&second(m.storedAt)&&m.storedAt>=previous&&m.storedAt<=now);
   previous=m.storedAt;if(now>=m.storedAt+R)drop++;
 }
 if(state.state==="closed"&&state.formationOutcome==="activated"){
   req(state.finalHead===state.head&&second(state.closedAt)&&state.closedAt<=now);
 }
 // Only model the exact prefix cleanup and destructive Push reset. All
 // other deadline/counter/retirement policies must be executed by the
 // qualified implementation before the release facts below can be true.
 const out=structuredClone(state);
 out.messages=out.messages.slice(drop);out.floor=String(f+BigInt(drop));out.clock=now;
 out.pushSubscriptions=[];out.pendingDispatch=[];
 return out;
}
export function releaseDecision(authority,session,admission,postState,release){
 try{
   req(authority.phase==="quarantined"&&authority.independent===true&&authority.authenticated===true&&authority.namespaceLedgerCertain===true&&authority.noUnresolvedMutations===true);
   req(admission.status==="candidate-only"&&admission.fence===authority.fence&&admission.revision===authority.revision&&admission.preDigest===authority.cutDigest);
   req(session.fence===authority.fence&&session.namespaceID===authority.namespaceID&&session.exclusive===true&&session.oldExecutionsFenced===true&&session.clockTrusted===true);
   req(session.build===authority.build&&session.configuration===authority.configuration);
   req(release.fence===authority.fence&&release.namespaceID===authority.namespaceID&&release.circleID===authority.circleID);
   req(release.oldExecutionsFenced===true&&release.allProfileCleanupVerified===true&&release.reservationVerified===true&&release.newAuthorityCommitDurable===true);
   req(release.revision===String(decimal(authority.revision)+1n)&&release.cutDigest===cutDigest(postState));
   req(second(postState.clock)&&postState.clock>=admission.now&&release.lastObservedSecond===postState.clock&&postState.pushSubscriptions.length===0&&postState.pendingDispatch.length===0);
   return {status:"release-model",fence:release.fence,revision:release.revision};
 }catch{return {status:"quarantine",code:"circlepost.delivery_service_unavailable"};}
}
export function routeDecision({namespaceLedgerCertain,phase,currentFence,requestFence},operation){
 if(!namespaceLedgerCertain||phase!=="serving"||currentFence!==requestFence)return {status:503,code:"circlepost.delivery_service_unavailable",maySelectSnapshot:false,mayMutate:false,mayDispatch:false};
 // Passing recovery gate is not proof of request authorization.
 return {status:"defer-to-normal-policy",operation};
}
