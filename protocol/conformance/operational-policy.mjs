// AC-04 synthetic policy oracle, NOT independent storage, authorization,
// a cryptographic state commitment, actual execution fencing or an OS job.
// Evidence booleans stand for independently qualified facts, not wire inputs.
const decimal=v=>typeof v==="string"&&/^(0|[1-9][0-9]*)$/.test(v)&&v===v.trim();
const hex=v=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v)&&v.length===64;
const id=v=>typeof v==="string"&&/^[A-Za-z0-9_-]{21}[AQgw]$/.test(v)&&v.length===22;
const clone=x=>structuredClone(x);
const denial=()=>({kind:"deny",status:503,code:"cda.provider_unavailable"});
function valid(a){
 return a&&["idle","outstanding","quarantined"].includes(a.phase)&&id(a.scope)&&decimal(a.fence)&&decimal(a.revision)&&hex(a.cut)&&typeof a.build==="string"&&typeof a.config==="string";
}
function matches(a,c){return c.scope===a.scope&&c.fence===a.fence&&c.revision===a.revision&&c.cut===a.cut&&c.build===a.build&&c.config===a.config;}
function trusted(c){return c.independentAuthority===true&&c.executionGate===true&&c.namespaceCertain===true&&c.clockTrusted===true&&c.currentExecution===true;}
export function acquire(a,c,ticket,operation){
 if(!valid(a)||a.phase!=="idle"||a.ticket!==null||!trusted(c)||!matches(a,c)||!id(ticket)||!id(c.execution)||!["proof","operation","snapshot","maintenance","provision","retire","push-admit","push-result"].includes(operation))return denial();
 const x=clone(a);
 x.phase="outstanding";x.ticket={id:ticket,execution:c.execution,operation,revision:a.revision,fence:a.fence,preCut:a.cut};
 return {kind:"acquired",authority:x,grant:clone(x.ticket)};
}
function exactGrant(a,g){return a.phase==="outstanding"&&a.ticket&&g&&Object.keys(g).length===6&&Object.keys(a.ticket).every(k=>g[k]===a.ticket[k]);}
function grantValid(a,g,c){return valid(a)&&trusted(c)&&matches(a,c)&&exactGrant(a,g)&&c.execution===g.execution;}
export function localAdmission(a,g,c){
 return grantValid(a,g,c)&&c.ticketAlreadyCommitted!==true?{kind:"defer-to-serialized-local-transaction"}:denial();
}
const issuedPermits=new WeakSet(); // synthetic volatile one-use identity, not durable authority
export function finalize(a,g,c,w){
 // Exact durable local binding, complete pre/post cut, same gate and
 // ticket. Actual verification of evidence is a deployment prerequisite.
 if(!grantValid(a,g,c)||!w||w.durable!==true||w.complete!==true||w.scope!==a.scope||w.ticket!==g.id||w.execution!==g.execution||w.fence!==a.fence||w.revision!==a.revision||w.preCut!==a.cut||!hex(w.postCut))return denial();
 const x=clone(a);x.phase="idle";x.revision=String(BigInt(a.revision)+1n);x.cut=w.postCut;x.ticket=null;
 const result={kind:"finalized",authority:x,permit:{ticket:g.id,execution:g.execution,scope:a.scope,fence:a.fence,revision:x.revision,operation:g.operation}};
 issuedPermits.add(result);return result;
}
export function quarantine(a){const x=clone(a);x.phase="quarantined";return x;}
// A one-shot volatile publication witness. The caller must receive the
// *actual* finalize acknowledgement in the live continuation. It is not
// persisted and cannot be reconstructed from current authority or replayed.
export function publicationPermit(result,acknowledged,liveExecution,fenceCurrent){
 if(!result||!issuedPermits.has(result))return ()=>false;
 issuedPermits.delete(result); // a lost reply or revoked fence never recovers a permit
 if(acknowledged!==true||liveExecution!==result.permit.execution||fenceCurrent!==true)return ()=>false;
 let unused=true;
 return (stillFenced=true)=>{if(!unused)return false;unused=false;return stillFenced===true;};
}
export function mayResumeAfterRestart(a,c){
 return valid(a)&&a.phase==="idle"&&a.ticket===null&&trusted(c)&&matches(a,c);
}
// No automatic takeover or repair method exists. Quarantine is terminal in
// this initial design model until a separately qualified admin procedure.
export function scheduleMaintenance({now,lastCleanup,deadlines,clockTrusted,authorityCurrent}){
 if(!clockTrusted||!authorityCurrent||![now,lastCleanup,...deadlines].every(v=>Number.isSafeInteger(v)&&v>=0)||now<lastCleanup||!Number.isSafeInteger(lastCleanup+86400))return denial();
 const next=Math.min(lastCleanup+86400,...deadlines);
 return {kind:next<=now?"due":"schedule",at:Math.max(now,next)};
}
export const SCHEDULER_LIMITS=Object.freeze({visits:4,pages:4,milliseconds:20000});
export function createScheduler(){return {dirty:false,remaining:[],active:null};}
export function noteOpportunity(s){const x=clone(s);x.dirty=true;return x;}
export function beginPass(s,circles,now,allowanceMs){
 if(s.active||!Number.isSafeInteger(now)||now<0||!Number.isSafeInteger(allowanceMs)||allowanceMs<=0||!Number.isSafeInteger(now+Math.min(allowanceMs,SCHEDULER_LIMITS.milliseconds)))return null;
 const x=clone(s),eligible=new Set(circles);
 x.remaining=x.remaining.filter(c=>eligible.has(c));
 if(!x.remaining.length){
   if(!x.dirty)return null;
   x.remaining=[...eligible];x.dirty=false;
 }
 if(!x.remaining.length)return {...x,active:null};
 x.active={started:now,deadline:now+Math.min(allowanceMs,SCHEDULER_LIMITS.milliseconds),last:now,visits:0,pages:0,visit:null};
 return x;
}
export function takeVisit(s,now){
 const a=s.active;
 if(!a||a.visit||!Number.isSafeInteger(now)||now<a.last||now>=a.deadline||a.visits>=SCHEDULER_LIMITS.visits||a.pages>=SCHEDULER_LIMITS.pages||!s.remaining.length)return null;
 const x=clone(s);const circle=x.remaining.shift();x.active.visit=circle;x.active.visits++;x.active.last=now;
 return {scheduler:x,circle,maxPages:SCHEDULER_LIMITS.pages-a.pages,deadline:a.deadline};
}
export function finishVisit(s,circle,pages,needsMore){
 if(!s.active||s.active.visit!==circle||!Number.isSafeInteger(pages)||pages<0||pages+s.active.pages>SCHEDULER_LIMITS.pages||typeof needsMore!=="boolean")throw new Error("invalid scheduling witness");
 const x=clone(s);x.active.pages+=pages;x.active.visit=null;if(needsMore)x.dirty=true;return x;
}
export function endPass(s){
 const x=clone(s);
 if(x.active?.visit)x.dirty=true; // uncertain interrupted visit is not complete
 x.active=null;return x;
}
export function nativeResumeDecision({historyAvailable,liveStateAvailable,installationMatches,continuityProven,singleWriter,restoredInstallation,protectedStorageUnlocked}){
 if(!liveStateAvailable||!installationMatches||restoredInstallation||!continuityProven||!singleWriter)return {kind:"new-circle-required",preserveHistory:historyAvailable===true,maySend:false};
 if(!protectedStorageUnlocked)return {kind:"defer",maySend:false};
 return {kind:"defer-to-normal-sync",maySend:false}; // no automatic append
}
