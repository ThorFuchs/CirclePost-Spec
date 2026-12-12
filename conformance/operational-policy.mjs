// B3 design: keep the existing scheduling/native-state model, not the
// superseded external-authority acquisition/finalization mechanism.
const denial=()=>({kind:"deny",status:503,code:"circlepost.delivery_service_unavailable"});
const clone=x=>structuredClone(x);
export function scheduleMaintenance({now,lastCleanup,deadlines,clockTrusted,currentStateQualified}){
 if(!clockTrusted||!currentStateQualified||![now,lastCleanup,...deadlines].every(v=>Number.isSafeInteger(v)&&v>=0)||now<lastCleanup||!Number.isSafeInteger(lastCleanup+86400))return denial();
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
