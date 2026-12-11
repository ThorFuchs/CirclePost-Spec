import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { LIMITS as L, MAX_LIVE_NONCES, validateOffer, liveNonceBound, bodyDecision, ingressDecision, rosterDecision, pageLimit, pagePrefix, proofAdmission, newAppendAdmission, keyBudget, pushBudget, namespaceAdmission } from "../providers/cloudflare/src/resource-policy.ts";
import { decideAppendID, RETENTION_SECONDS as R } from "../providers/cloudflare/src/retention-policy.ts";
const read=async p=>JSON.parse(await readFile(new URL("../"+p,import.meta.url),"utf8"));
const api=await read("specification/openapi/circlepost-v1.json"),cap=api.components.schemas.Capabilities, schemas=api.components.schemas;
const expected={maxMembers:8,maxMessageBytes:65536,maxControlBodyBytes:16384,maxRequestTargetBytes:4096,maxRequestHeaderBytes:16384,maxPageSize:100,maxPagePayloadBytes:524288,maxRetainedMessages:10000,maxRetainedPayloadBytes:16777216,dataRequestsPerMemberPerMinute:60,controlRequestsPerMemberPerMinute:12,newAppendsPerMemberPerDay:120,maxLifetimeKeysPerMember:64,maxPushSubscriptionsPerMember:1,maxPushTokenBytes:4096,pendingFormationSeconds:86400,minimumRetentionSeconds:7776000};
assert.deepEqual(L,expected); assert.equal(R,L.minimumRetentionSeconds);
assert.equal(MAX_LIVE_NONCES,3456);
assert.deepEqual(cap.properties.limits.required.sort(),Object.keys(expected).sort());
assert.equal(cap.properties.limits.additionalProperties,false);
for(const [k,v] of Object.entries(expected)){const p=cap.properties.limits.properties[k];if(Object.hasOwn(p,"const"))assert.equal(p.const,v);else assert(p.type==="integer"&&v>=p.minimum&&v<=p.maximum);}
for(const name of ["capabilities-core","capabilities-push"]){
  const c=await read("protocol/fixtures/"+name+".json");
  assert.deepEqual(c.limits,L);assert.deepEqual(c.namespaceCapacity,{maxLiveCircles:100});
  assert(!Object.hasOwn(c.namespaceCapacity,"occupancy"));
}
assert(cap.required.includes("namespaceCapacity"));
assert.equal(schemas.CircleProvision.properties.roster.maxItems,8);
assert.equal(schemas.MessagePage.properties.messages.maxItems,100);
const ops=Object.values(api.paths).flatMap(x=>Object.values(x)).filter(x=>x.operationId);
assert.equal(ops.length,13);
for(const op of ops){assert(op.responses["429"],op.operationId);assert(op.responses["503"],op.operationId);if(op.requestBody)assert(op.responses["413"],op.operationId);}
assert.equal(api.components.responses.RateLimited.headers["Retry-After"].required,true);
assert.equal(api.components.responses.RateLimited.headers["Retry-After"].schema.pattern,"^[1-9][0-9]*$");
let ingress=0;
for(const [v,a,status] of [[0,true,400],[1,true,200],[65536,true,200],[65537,true,413],[16384,false,200],[16385,false,413]]){assert.equal(bodyDecision(v,a).status,status);ingress++;}
for(const [a,b,s] of [[4096,16384,200],[4097,1,414],[1,16385,431]]){assert.equal(ingressDecision(a,b),s);ingress++;}
for(const [n,s] of [[0,422],[1,422],[2,200],[3,200],[4,200],[5,200],[6,200],[7,200],[8,200],[9,422]]){assert.equal(rosterDecision(n),s);ingress++;}
assert.throws(()=>bodyDecision(-1,true));assert.throws(()=>bodyDecision(1.5,true));
assert.equal(pageLimit(),100);assert.equal(pageLimit("1"),1);assert.equal(pageLimit("100"),100);assert.equal(pageLimit("101"),100);assert.equal(pageLimit("9".repeat(300)),100);
for(const v of ["","0","01","-1","+1","1.5","1e2"," 1","1\n"])assert.throws(()=>pageLimit(v));
assert.deepEqual(pagePrefix([]),{rows:0,bytes:0,hasMore:false});
assert.deepEqual(pagePrefix(Array(101).fill(1)),{rows:100,bytes:100,hasMore:true});
assert.deepEqual(pagePrefix(Array(9).fill(65536)),{rows:8,bytes:524288,hasMore:true});
assert.deepEqual(pagePrefix([...Array(7).fill(65536),65535,2,1]),{rows:8,bytes:524287,hasMore:true}); // do not skip 2-byte row
assert.deepEqual(pagePrefix([65536,1],"1"),{rows:1,bytes:65536,hasMore:true});
assert.deepEqual(pagePrefix([65536,1],"2"),{rows:2,bytes:65537,hasMore:false});
assert.throws(()=>pagePrefix([0]));assert.throws(()=>pagePrefix([65537]));

const now=1796040300,minute=Math.floor(now/60),day=Math.floor(now/86400);
let u, admissions=0;
for(let i=0;i<60;i++){u=proofAdmission(now,u,"data",false);assert.equal(u.kind,"admit");admissions++;}
assert.equal(u.data,60);assert.equal(u.control,0);
assert.deepEqual(proofAdmission(now,u,"data",false),{kind:"deny",status:429,code:"circlepost.rate_limited",retryAfter:60});
assert.equal(proofAdmission(now,u,"data",true).status,401);
assert.equal(proofAdmission(now+59,u,"data",false).retryAfter,1);
for(let i=0;i<12;i++){u=proofAdmission(now,u,"control",false);assert.equal(u.kind,"admit");admissions++;}
assert.equal(u.control,12);assert.equal(u.data,60);
assert.equal(proofAdmission(now,u,"control",false).status,429);
assert.deepEqual(proofAdmission(now+60,u,"data",false),{kind:"admit",minute:minute+1,data:1,control:0});
assert.deepEqual(proofAdmission(now,undefined,"data",false),{kind:"admit",minute,data:1,control:0}); // independent Member
assert.throws(()=>proofAdmission(now-60,u,"control",false));
assert.throws(()=>proofAdmission(now,{minute,data:61,control:0},"data",false));
for(let t=0;t<60;t++)assert(Math.floor((now+t)/60)-Math.floor((now+t-300)/60)+1<=6);

const big=Array.from({length:256},(_,i)=>({bytes:65536,storedAt:now-255+i}));
const tiny=Array.from({length:10000},()=>({bytes:1,storedAt:now}));
assert.deepEqual(newAppendAdmission(now,{day,appends:119},[],65536),{kind:"admit",day,appends:120,retainedMessages:1,retainedPayloadBytes:65536});
assert.deepEqual(newAppendAdmission(now,{day,appends:120},[],1),{kind:"deny",status:429,code:"circlepost.rate_limited",retryAfter:86400-now%86400});
assert.equal(newAppendAdmission((day+1)*86400,{day,appends:120},[],1).appends,1);
assert.deepEqual(newAppendAdmission(now,undefined,big,65536),{kind:"deny",status:429,code:"circlepost.circle_capacity",retryAfter:R-255});
assert.deepEqual(newAppendAdmission(now,undefined,tiny,1),{kind:"deny",status:429,code:"circlepost.circle_capacity",retryAfter:R});
const nearExpiry=big.map((v,i)=>({...v,storedAt:now-R+1+i}));
assert.deepEqual(newAppendAdmission(now,{day,appends:120},nearExpiry,1),{kind:"deny",status:429,code:"circlepost.circle_capacity",retryAfter:86400-now%86400});
assert.equal(newAppendAdmission(now,undefined,big.slice(1),65536).retainedPayloadBytes,L.maxRetainedPayloadBytes);
assert.equal(newAppendAdmission(now,undefined,tiny.slice(1),1).retainedMessages,L.maxRetainedMessages);
const needTwo=[{bytes:1,storedAt:now-100},{bytes:65536,storedAt:now-99},...Array.from({length:255},()=>({bytes:65535,storedAt:now}))];
// fill exactly by using 255 maximal rows plus a 1-byte oldest and 65535-byte next row
const split=[{bytes:1,storedAt:now-100},{bytes:65535,storedAt:now-99},...Array.from({length:255},()=>({bytes:65536,storedAt:now}))];
assert.equal(newAppendAdmission(now,undefined,split,65536).retryAfter,R-99);
assert.throws(()=>newAppendAdmission(now,undefined,[{bytes:1,storedAt:now-R}],1));
assert.throws(()=>newAppendAdmission(now,undefined,[{bytes:1,storedAt:now+1}],1));
assert.throws(()=>newAppendAdmission(now,{day:day+1,appends:0},[],1));
assert.throws(()=>newAppendAdmission(now,{day,appends:121},[],1));
assert.throws(()=>newAppendAdmission(now,undefined,[...big,{bytes:1,storedAt:now}],1));
const body=new Uint8Array([0,1,255]),id="m1."+now+".AAAAAAAAAAAAAAAAAAAAAA";
assert.equal(decideAppendID(id,now+1,body,body).kind,"retry"); // retry is classified before newAppendAdmission
assert.equal(decideAppendID(id,now+1,body,new Uint8Array([1])).status,409);
assert.equal(decideAppendID(id,now+R,body).status,410);
assert.equal(keyBudget(63,true).status,200);assert.equal(keyBudget(64,true).code,"circlepost.key_budget_exhausted");assert.equal(keyBudget(64,false).status,200);assert.throws(()=>keyBudget(65,true));
assert.equal(pushBudget(undefined,"id","x".repeat(4096)).status,200);
assert.equal(pushBudget("id","id","é".repeat(2048)).status,200);
assert.equal(pushBudget("id","id","é".repeat(2049)).status,413);
assert.equal(pushBudget("id","id","").status,400);
assert.equal(pushBudget("id","other","x").code,"circlepost.push_subscription_limit");
// Live ceiling only; a retired formation is "new" again
// (fresh provider CircleID); no tombstone/lifetime branch exists.
const ceilings={maxLiveCircles:2};
assert.deepEqual(namespaceAdmission(ceilings,1,"new",true),{kind:"reserve",live:2});
assert.equal(namespaceAdmission(ceilings,2,"new",true).status,503);
assert.equal(namespaceAdmission(ceilings,2,"existing",false).kind,"existing");
assert.equal(namespaceAdmission(ceilings,0,"new",false).status,503);
assert.deepEqual(namespaceAdmission(ceilings,0,"new",true),{kind:"reserve",live:1}); // after qualified retirement and release
assert.throws(()=>namespaceAdmission(ceilings,3,"new",true));
assert.throws(()=>namespaceAdmission(ceilings,0,"tombstoned",true));
assert.throws(()=>namespaceAdmission({maxLiveCircles:2,maxLifetimeCircleIDs:3},0,"new",true));
assert.throws(()=>namespaceAdmission({maxLiveCircles:0},0,"new",true));
console.log("PASS CP-RL-001: 17 capability fields at the legacy-sized configured offer, "+ingress+" ingress/roster boundaries, exact contiguous page row/byte cap, "+admissions+" proof-lane admissions plus replay/rollover/isolation negatives, 3456 nonce bound, daily and retained row/byte admission incl. multi-row expiry delay, key/Push limits and namespace slot admission policy (physical qualification remains open).");
console.log("NOT_RUN actual authenticated dispatch, streaming ingress, namespace coordinator, pre-auth abuse, physical capacity/cost, MLS and deployment qualification.");

const cfg=(await read("protocol/fixtures/capabilities-core-configured-example.json")).limits;
assert.equal(validateOffer(cfg),cfg);assert.equal(liveNonceBound(cfg),5280);
const small={...cfg,maxRetainedMessages:2,maxRetainedPayloadBytes:65536,dataRequestsPerMemberPerMinute:3,controlRequestsPerMemberPerMinute:2,newAppendsPerMemberPerDay:4,minimumRetentionSeconds:172800};
assert.equal(liveNonceBound(small),240);
let v;
for(let i=0;i<3;i++){v=proofAdmission(now,v,"data",false,small);assert.equal(v.kind,"admit");}
assert.equal(proofAdmission(now,v,"data",false,small).status,429);
assert.equal(proofAdmission(now,v,"data",true,small).status,401);
for(let i=0;i<2;i++){v=proofAdmission(now,v,"control",false,small);assert.equal(v.kind,"admit");}
assert.equal(proofAdmission(now,v,"control",false,small).status,429);
assert.equal(proofAdmission(now+60,v,"data",false,small).data,1);
assert.equal(newAppendAdmission(now,{day,appends:4},[],1,small).code,"circlepost.rate_limited");
assert.equal(newAppendAdmission(now,undefined,[{bytes:65536,storedAt:now-7}],1,small).retryAfter,172793);
assert.equal(newAppendAdmission(now,undefined,[{bytes:1,storedAt:now-3},{bytes:1,storedAt:now-2}],1,small).retryAfter,172797);
assert.equal(newAppendAdmission(now,undefined,Array.from({length:272},()=>({bytes:65536,storedAt:now})),1,cfg).retainedPayloadBytes,17*1024*1024+1);
assert.equal(pagePrefix(Array(101).fill(1),undefined,cfg).rows,100);
for(const patch of [{maxRetainedPayloadBytes:65535},{maxRetainedMessages:0},{maxMembers:9},{minimumRetentionSeconds:86460},{newAppendsPerMemberPerDay:1125899906842624},{dataRequestsPerMemberPerMinute:287649984473769,controlRequestsPerMemberPerMinute:1},{controlRequestsPerMemberPerMinute:0}]){
 assert.throws(()=>validateOffer({...cfg,...patch}));
}
console.log("PASS configured offer arithmetic, derived nonce and daily bounds, lane isolation/replay, row/byte admission and expiry Retry-After beyond legacy limits.");

const lastRateOffer={...cfg,dataRequestsPerMemberPerMinute:187649984473769,controlRequestsPerMemberPerMinute:1};
assert.equal(liveNonceBound(lastRateOffer),9007199254740960);
assert.throws(()=>validateOffer({...lastRateOffer,controlRequestsPerMemberPerMinute:2}));
console.log("PASS exact combined nonce-capacity safe-integer boundary.");
