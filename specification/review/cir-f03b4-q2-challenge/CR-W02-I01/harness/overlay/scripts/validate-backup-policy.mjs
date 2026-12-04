import assert from "node:assert/strict";
import {currentQualified,incidentDisposition} from "../protocol/conformance/incident-policy.mjs";
const pin={scope:"circle",origin:"https://provider.invalid",build:"build",config:"offer",execution:"current"};
const current={...pin,knownIncident:false,currentStateQualified:true,currentExecution:true,clockTrusted:true,namespaceCertain:true};
for(const kind of ["proof","operation","snapshot","maintenance","provision","retire","push-admit","push-result"]){
 assert.equal(currentQualified(current,pin,kind).kind,"defer-to-current-transaction");
 for(const bad of [{scope:"other"},{origin:"https://old.invalid"},{build:"old"},{config:"old"},{execution:"old"},{knownIncident:true},{currentStateQualified:false},{currentExecution:false},{clockTrusted:false},{namespaceCertain:false}])assert.equal(currentQualified({...current,...bad},pin,kind).status,503);
}
assert.equal(currentQualified(current,pin,"unassigned").status,503);
const good={scopeKnown:true,namespaceCertain:true,currentStateEstablished:true,knownIncident:false,oldExecutionsDrained:true,clockTrusted:true,irrecoverable:false};
assert.equal(incidentDisposition(good),"ORDINARY_CURRENT_STATE_ONLY");
for(const bad of [{knownIncident:true},{currentStateEstablished:false},{oldExecutionsDrained:false},{clockTrusted:false}])assert.equal(incidentDisposition({...good,...bad}),"QUARANTINE");
assert.equal(incidentDisposition({...good,irrecoverable:true}),"ABANDON_SCOPE_FRESH_FORMATION_ONLY");
assert.equal(incidentDisposition({...good,namespaceCertain:false}),"STOP_NAMESPACE_NEW_DISTINCT_ORIGIN_IF_IRRECOVERABLE");
assert.equal(incidentDisposition({...good,scopeKnown:false}),"STOP_NAMESPACE_NEW_DISTINCT_ORIGIN_IF_IRRECOVERABLE");
// Matching flags are an assumed input, not detection of silent rollback.
console.log("PASS B3 backup-policy: 8 protected effect classes, 80 state/execution/time/scope/config/incident negatives, incident isolation and fresh-formation decisions. Synthetic current-state input; no historical recovery or independent rollback detection.");
