// CR-W02-I01-B4-R1 design-only current-state and volatile execution witnesses.
// The inputs stand for already qualified platform state and a durable proof
// admission adapter. This does not detect silent platform-domain rollback,
// perform cryptographic verification or enforce actual runtime fencing.
const kinds = new Set(["proof","operation","snapshot","maintenance","provision","retire","push-admit","push-result"]);
const deny = () => ({kind:"deny",status:503,code:"cda.provider_unavailable"});
export function currentQualified(state,expected,kind){
 if(!state||!expected||!kinds.has(kind)||state.knownIncident!==false||state.currentStateQualified!==true||
    state.currentExecution!==true||state.clockTrusted!==true||state.namespaceCertain!==true)return deny();
 for(const field of ["scope","origin","build","config","execution"]){
  if(typeof expected[field]!=="string"||!expected[field]||state[field]!==expected[field])return deny();
 }
 return {kind:"defer-to-current-transaction"};
}
// Volatile continuation, not a distributed ticket or persistent authorization.
// A new dispatcher cannot reconstruct one of these capabilities from stored data.
// commitProof models the separately durable nonce/lane transaction; it must
// reject a previously admitted proof. beginOperation is one-shot even on denial.
// A flow belongs to one qualified execution lifetime. Loss must be delivered
// to revoke() even between cuts; an observed false check also revokes it.
// A fresh qualified execution uses a new flow and identity, never resets this
// one. These are synthetic lifecycle inputs, not actual runtime fencing.
export function requestFlow(execution,commitProof,checkCurrent){
 if(typeof execution!=="string"||!execution)throw Error("execution identity required");
 const active=new WeakMap();
 let revoked=false;
 const revoke=()=>{revoked=true;};
 const eligible=request=>{
  if(revoked||request?.execution!==execution)return false;
  if(checkCurrent(request)!==true){revoke();return false;}
  return !revoked;
 };
 const same=(a,b)=>a.scope===b.scope&&a.execution===b.execution&&a.proof===b.proof&&a.operation===b.operation&&a.requestBinding===b.requestBinding;
 return Object.freeze({
  revoke,
  admit(request){
   if(!eligible(request)||!commitProof(request))return null;
   if(!eligible(request))return null; // admitted proof stays spent
   const token=Object.freeze({});active.set(token,{request:Object.freeze({...request}),phase:"admitted"});return token;
  },
  beginOperation(token,request){
   const rec=active.get(token);if(rec?.phase!=="admitted")return false;
   rec.phase="consumed"; // a second attempt requires a fresh proof, even if denied
   if(!same(rec.request,request)||!eligible(rec.request)){rec.phase="abandoned";return false;}
   return true;
  },
  finishOperation(token,outcome){
   const rec=active.get(token);if(rec?.phase!=="consumed")return false;
   rec.phase="abandoned";
   if(!eligible(rec.request)||outcome?.qualified!==true||
       (rec.request.operation==="snapshot"?outcome.snapshotSelected!==true:outcome.durable!==true))return false;
   rec.phase="ready";return true;
  },
  publish(token){
   const rec=active.get(token);if(rec?.phase!=="ready")return false;
   rec.phase="abandoned";
   if(!eligible(rec.request))return false;
   rec.phase="published";return true;
  },
  abandon(token){const rec=active.get(token);if(rec)rec.phase="abandoned";}
 });
}
export function incidentDisposition({scopeKnown,namespaceCertain,currentStateEstablished,knownIncident,oldExecutionsDrained,clockTrusted,irrecoverable}){
 if(scopeKnown!==true||namespaceCertain!==true)return "STOP_NAMESPACE_NEW_DISTINCT_ORIGIN_IF_IRRECOVERABLE";
 if(irrecoverable===true)return "ABANDON_SCOPE_FRESH_FORMATION_ONLY";
 if(knownIncident!==false||currentStateEstablished!==true||oldExecutionsDrained!==true||clockTrusted!==true)return "QUARANTINE";
 return "ORDINARY_CURRENT_STATE_ONLY";
}
