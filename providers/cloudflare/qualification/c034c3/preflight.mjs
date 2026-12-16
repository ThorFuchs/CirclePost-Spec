// C03.4C.3B-G01: targeted READ-ONLY Studio inventory. No deployment,
// DNS/certificate mutation, credential creation, billing setting change,
// Worker invocation, user data or DO object read. Only documented API GETs.
// Run --self-test offline, or --collect with existing scoped read-only token.
// All raw responses stay in memory; emit minimal collision/count evidence.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
const ZONE="equivetica.app",RUN="a4e2c91f8b703c3b20261206";
const HOST="cda-relay-lab-"+RUN.slice(0,12)+"."+ZONE;
const WORKER="cda-c034c3-probe-"+RUN;
const BASE="https://api.cloudflare.com/client/v4";
const MAX_RESPONSE=4*1024*1024,MAX_PAGES=20;
const id=x=>typeof x==="string"&&/^[0-9a-f]{32}$/.test(x);
const digest=x=>createHash("sha256").update(x).digest("hex");
const sha=x=>digest(String(x));
const fail=reason=>{throw Error(reason)};
function ensure(x,reason){if(!x)fail(reason);}
function allowedPath(path){
 return path==="/zones"||
 /^\/zones\/[0-9a-f]{32}\/(?:dns_records|workers\/routes|client_certificates|certificate_authorities\/hostname_associations|rulesets)$/.test(path)||
 /^\/accounts\/[0-9a-f]{32}\/(?:workers\/scripts|workers\/domains|workers\/durable_objects\/namespaces|subscriptions|rulesets)$/.test(path);
}
function getAPI(token){
 ensure(typeof token==="string"&&token.length>0&&token.length<=4096&&!/[\s\x00-\x1f\x7f]/.test(token),"invalid-local-token");
 return async(path,query={})=>{
  ensure(allowedPath(path),"endpoint-not-allowlisted");
  const url=BASE+path+(Object.keys(query).length?"?"+new URLSearchParams(query):"");
  let response;
  try{response=await fetch(url,{method:"GET",redirect:"error",cache:"no-store",headers:{"Authorization":"Bearer "+token,"Accept":"application/json"},signal:AbortSignal.timeout(15000)});}
  catch{fail("transport-unavailable");}
  if(!response.ok){try{await response.body?.cancel()}catch{}fail("HTTP-"+response.status);}
  let n=0;const chunks=[];const reader=response.body?.getReader();
  ensure(reader,"missing-response-body");
  try{
   for(;;){const r=await reader.read();if(r.done)break;n+=r.value.length;ensure(n<=MAX_RESPONSE,"response-over-bound");chunks.push(Buffer.from(r.value));}
  }finally{try{await reader.cancel()}catch{}reader.releaseLock();}
  let v;try{v=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(Buffer.concat(chunks,n)));}catch{fail("malformed-response");}
  ensure(v?.success===true&&Object.hasOwn(v,"result"),"api-rejected-or-incomplete");
  return v;
 };
}
function rows(v){ensure(Array.isArray(v.result)&&v.result.every(r=>r&&typeof r==="object"&&!Array.isArray(r)),"invalid-list");return v.result;}
function single(v){
 const a=rows(v),i=v.result_info??{};
 ensure(!i.cursors?.after&&!i.cursor&&!i.next_cursor&&(i.total_pages===undefined||i.total_pages<=1)&&(i.total_count===undefined||i.total_count===a.length),"partial-list");
 return a;
}
async function pages(get,path,query={},size=100){
 let all=[],expected=null;
 for(let page=1;page<=MAX_PAGES;page++){
  const v=await get(path,{...query,page:String(page),per_page:String(size)}),a=rows(v),i=v.result_info??{};
  ensure(!i.cursors?.after&&!i.cursor&&!i.next_cursor,"unsupported-cursor-pagination");
  ensure(i.page===undefined||i.page===page,"page-mismatch");
  if(i.total_count!==undefined){
   ensure(Number.isSafeInteger(i.total_count)&&i.total_count>=0&&(expected===null||expected===i.total_count),"changing-list-count");expected=i.total_count;
  }
  all.push(...a);
  if(i.total_pages!==undefined){
   ensure(Number.isSafeInteger(i.total_pages)&&i.total_pages>=0,"invalid-page-count");
   if(page>=i.total_pages){ensure(expected===null||expected===all.length,"partial-list");return all;}
   ensure(a.length>0,"empty-intermediate-page");
  }else if(expected!==null){
   ensure(all.length<=expected,"list-overrun");
   if(all.length===expected)return all;
   ensure(a.length>0,"empty-intermediate-page");
  }else{
   // Without explicit completion metadata, a full page is not absence
   // evidence. Continue only on documented offset-paginated endpoints.
   if(a.length<size)return all;
  }
 }
 fail("page-budget-exhausted");
}
async function rulesetList(get,path){
 let all=[],cursor,seen=new Set();
 for(let n=0;n<MAX_PAGES;n++){
  const v=await get(path,{per_page:"50",...(cursor?{cursor}:{})}),a=rows(v);all.push(...a);
  const i=v.result_info??{},next=i.cursors?.after;
  if(!next){ensure(i.total_count===undefined||i.total_count===all.length,"partial-list");return all;}
  ensure(typeof next==="string"&&next.length<=6144&&!seen.has(next),"bad-cursor");seen.add(next);cursor=next;
 }
 fail("page-budget-exhausted");
}
const listCount=(a,predicate)=>({returned:a.length,conflicts:a.filter(predicate).length});
function hostOverlap(value,preview=false){
 if(typeof value!=="string"||!value)return true; // unknown -> manual review
 const name=value.toLowerCase().replace(/\.$/,"");
 if(name===HOST)return true;
 if(preview&&HOST.endsWith("."+name))return true;
 if(!/^[a-z0-9.*-]+$/.test(name))return true;
 const escape=s=>s.replace(/[.]/g,"\\.");
 return new RegExp("^"+name.split("*").map(escape).join(".*")+"$").test(HOST);
}
function routeOverlap(pattern){
 if(typeof pattern!=="string")return true;
 const h=pattern.replace(/^https?:\/\//i,"").split("/")[0];
 return hostOverlap(h);
}
const status=(n,details={})=>({status:n?"REVIEW_REQUIRED":"NO_MATCH_IN_RETURNED_METADATA",...details});
async function collect(get){
 const report={kind:"C034C3B_STUDIO_READONLY_PREFLIGHT_V1",createdUTC:new Date().toISOString(),zone:ZONE,runID:RUN,backendOrigin:"https://"+HOST,worker:WORKER,declaredWorkersPlan:"paid",operatorHost:"studio",maximumIncrementalSpendUSD:10,
 sourceSHA256:digest(readFileSync(new URL(import.meta.url))),authorization:"READ_ONLY_PREFLIGHT_ONLY",externalExecutionAuthorized:false,checks:{},unresolved:["actual token scope and selected account ownership","current usage/remaining included quota and incremental billing risk","effective zone/account rule expressions, route precedence and all alternate entry paths","certificate coverage, actual server leaf and approved pin","fresh actual execution window and explicit mutation/teardown scope","actual cloudflare mTLS and all 18 external witnesses"]};
 const check=async(name,fn)=>{
  try{report.checks[name]=await fn();return report.checks[name];}
  catch(e){const code=typeof e?.message==="string"&&/^(HTTP-\d{3}|[a-z][a-z-]{1,60})$/.test(e.message)?e.message:"unexpected-read-error";report.checks[name]={status:"BLOCKED",reason:code};return null;}
 };
 let z,a,zonePlan;
 const selected=await check("zone",async()=>{
  const results=single(await get("/zones",{name:ZONE,match:"all",per_page:"5"}));
  ensure(results.length===1&&results[0].name?.toLowerCase()===ZONE,"zone-missing-or-ambiguous");
  const r=results[0];ensure(id(r.id)&&id(r.account?.id),"invalid-zone-account-identity");
  ensure(r.status==="active"&&r.paused===false,"zone-not-active");
  z=r.id;a=r.account.id;zonePlan=r.plan?.legacy_id??r.plan?.name??null;
  return {status:"OBSERVED",zoneIDsha256:sha(z),accountIDsha256:sha(a),zoneStatus:r.status,zoneType:r.type??null,zonePlan,zonePlanIsWorkersPlan:false,assignedNameserverCount:Array.isArray(r.name_servers)?r.name_servers.length:null};
 });
 if(!selected){report.disposition="BLOCKED_ZONE_IDENTITY";return report;}
 const zp="/zones/"+z,ap="/accounts/"+a;
 await check("dns",async()=>{
  let found=0,types=[];
  for(const name of [HOST,"*."+ZONE]){
   const r=await pages(get,zp+"/dns_records",{"name.exact":name});
   ensure(r.every(x=>typeof x.name==="string"&&x.name.toLowerCase()===name),"dns-filter-mismatch");
   found+=r.length;types.push(...r.map(x=>typeof x.type==="string"?x.type:"UNKNOWN"));
  }
  return status(found,{exactOrWildcardRecords:found,recordTypes:[...new Set(types)].sort()});
 });
 await check("workers",async()=>{
  const r=single(await get(ap+"/workers/scripts"));
  ensure(r.every(x=>typeof x.id==="string"&&x.id),"missing-script-id");
  const v=listCount(r,x=>x.id===WORKER);
  return status(v.conflicts,v);
 });
 await check("customDomains",async()=>{
  const r=single(await get(ap+"/workers/domains",{zone_id:z}));
  ensure(r.every(x=>x.zone_id===z&&typeof x.hostname==="string"),"domain-filter-mismatch");
  const v=listCount(r,x=>hostOverlap(x.hostname,x.previews_enabled!==false)||x.service===WORKER);
  return status(v.conflicts,{...v,previewRoutingRequiresReview:true});
 });
 await check("zoneWorkerRoutes",async()=>{
  const r=single(await get(zp+"/workers/routes")),v=listCount(r,x=>routeOverlap(x.pattern)||x.script===WORKER);
  return status(v.conflicts,v);
 });
 await check("durableObjectNamespaces",async()=>{
  const r=await pages(get,ap+"/workers/durable_objects/namespaces");
  ensure(r.every(x=>typeof x.script==="string"||typeof x.name==="string"),"namespace-name-missing");
  const v=listCount(r,x=>x.script===WORKER||String(x.name??"").includes(WORKER));
  return status(v.conflicts,v);
 });
 await check("managedCertificateInventory",async()=>{
  const r=single(await get(zp+"/client_certificates",{limit:"200"}));
  ensure(r.length<200,"certificate-inventory-may-be-truncated");
  ensure(r.every(x=>typeof x.status==="string"),"certificate-status-missing");
  const active=r.filter(x=>x.status==="active").length;
  // Default quota is only a conservative screening value, not entitlement.
  return {status:active<=98?"OBSERVED_COUNT_REVIEW_ENTITLEMENT":"REVIEW_REQUIRED",returned:r.length,active,plannedManagedLeaves:2,defaultStandardZoneQuota:100,defaultQuotaWouldAllowTwo:active<=98};
 });
 await check("managedCAHostnames",async()=>{
  const response=await get(zp+"/certificate_authorities/hostname_associations"),v=response.result;
  ensure(v&&typeof v==="object"&&!Array.isArray(v)&&Object.hasOwn(v,"hostnames"),"association-list-missing");
  // Cloudflare documents null when there are no associations; confirmed
  // by the owner-operated C03.4C.3B-R1 live response shape witness.
  // An absent or malformed field is not evidence of an empty inventory.
  const hostnames=v.hostnames===null?[]:v.hostnames;
  ensure(Array.isArray(hostnames)&&hostnames.every(x=>typeof x==="string"),"association-list-missing");
  const i=response.result_info??{};
  ensure(typeof i==="object"&&!Array.isArray(i)&&!i.cursors?.after&&!i.cursor&&!i.next_cursor&&(i.page===undefined||i.page===1)&&(i.total_pages===undefined||i.total_pages===0||i.total_pages===1)&&(i.total_count===undefined||i.total_count===hostnames.length),"partial-list");
  const n=hostnames.filter(x=>hostOverlap(x)).length;
  return status(n,{existingAssociationCount:hostnames.length,matchingAssociations:n,preserveAllOtherAssociations:true});
 });
 for(const [name,path] of [["zoneRulesetMetadata",zp+"/rulesets"],["accountRulesetMetadata",ap+"/rulesets"]]){
  await check(name,async()=>{
   const r=await rulesetList(get,path);
   const phases={};for(const x of r){ensure(typeof x.phase==="string"&&/^[a-z0-9_]{1,80}$/.test(x.phase),"ruleset-phase-missing");phases[x.phase]=(phases[x.phase]??0)+1;}
   return {status:"REVIEW_REQUIRED",returned:r.length,phases,ruleExpressionsNotRead:true};
  });
 }
 await check("workersSubscription",async()=>{
  const r=single(await get(ap+"/subscriptions"));
  const v=r.filter(x=>/worker/i.test(String(x.rate_plan?.id??"")+" "+String(x.rate_plan?.public_name??"")));
  return {status:v.length?"OBSERVED_REVIEW_USAGE":"REVIEW_REQUIRED",workerRelatedSubscriptions:v.map(x=>({ratePlanID:x.rate_plan?.id??null,publicName:x.rate_plan?.public_name??null,state:x.state??null,scope:x.rate_plan?.scope??null,currency:x.currency??null})),actualUsageNotRead:true,reportedPlanNotAutomaticallyAdmitted:true};
 });
 report.disposition=Object.values(report.checks).some(v=>v.status==="BLOCKED")?"PARTIAL_READONLY_PREFLIGHT":"INVENTORY_COLLECTED_REVIEW_REQUIRED";
 // Never turn this inventory into an execution admission, including all
 // zero-conflict results. The actual controls and owner gates remain open.
 return report;
}
async function selftest(){
 const a="a".repeat(32),z="b".repeat(32),secretMarker="DO_NOT_RETURN_SYNTHETIC_PRIVATE_METADATA";
 const response=result=>({success:true,result});
 function fake(overrides={}){
  const paths=[];
  const base={
   "/zones":response([{name:ZONE,id:z,account:{id:a,name:secretMarker},status:"active",paused:false,type:"full",plan:{legacy_id:"free"},name_servers:["ns.example","ns2.example"]}]),
   ["/zones/"+z+"/dns_records"]:response([]),
   ["/accounts/"+a+"/workers/scripts"]:response([{id:secretMarker}]),
   ["/accounts/"+a+"/workers/domains"]:response([]),
   ["/zones/"+z+"/workers/routes"]:response([]),
   ["/accounts/"+a+"/workers/durable_objects/namespaces"]:response([{name:secretMarker,script:"other"}]),
   ["/zones/"+z+"/client_certificates"]:response([{status:"active",certificate:secretMarker}]),
   ["/zones/"+z+"/certificate_authorities/hostname_associations"]:response({hostnames:["existing.example.invalid"]}),
   ["/zones/"+z+"/rulesets"]:response([{phase:"http_request_firewall_custom",name:secretMarker}]),
   ["/accounts/"+a+"/rulesets"]:response([]),
   ["/accounts/"+a+"/subscriptions"]:response([{state:"Paid",rate_plan:{id:"workers",public_name:"Workers Paid",scope:"account"},currency:"USD"},{rate_plan:{id:secretMarker}}])
  };
  return {paths,get:async(path,q={})=>{assert(allowedPath(path));paths.push([path,q]);const v=overrides[path]??base[path];if(v instanceof Error)throw v;assert(v,path);return structuredClone(v);}};
 }
 const ok=fake(),r=await collect(ok.get);
 assert.equal(r.disposition,"INVENTORY_COLLECTED_REVIEW_REQUIRED");
 assert.equal(r.checks.zone.zonePlan,"free");assert.equal(r.checks.zone.zonePlanIsWorkersPlan,false);
 assert.equal(r.checks.managedCertificateInventory.active,1);
 assert.equal(r.checks.workers.conflicts,0);assert.equal(r.checks.zoneWorkerRoutes.conflicts,0);
 assert.equal(r.externalExecutionAuthorized,false);assert(r.unresolved.length>0);
 assert(!JSON.stringify(r).includes(secretMarker));assert(!JSON.stringify(r).includes(a));assert(!JSON.stringify(r).includes(z));
 assert.equal(ok.paths[0][1].name,ZONE);
 assert(ok.paths.some(([path,q])=>path.endsWith("dns_records")&&q["name.exact"]==="*."+ZONE));
 const collisions=fake({["/accounts/"+a+"/workers/scripts"]:response([{id:WORKER}]),["/zones/"+z+"/workers/routes"]:response([{pattern:"*."+ZONE+"/*"}]),["/accounts/"+a+"/workers/domains"]:response([{hostname:ZONE,zone_id:z,previews_enabled:true}])});
 const c=await collect(collisions.get);
 for(const name of ["workers","zoneWorkerRoutes","customDomains"])assert.equal(c.checks[name].status,"REVIEW_REQUIRED");
 const partial=fake({["/accounts/"+a+"/workers/scripts"]:{success:true,result:[],result_info:{total_count:100}}});
 const x=await collect(partial.get);assert.equal(x.disposition,"PARTIAL_READONLY_PREFLIGHT");assert.equal(x.checks.workers.reason,"partial-list");
 const forbidden=fake({["/zones/"+z+"/client_certificates"]:Error("HTTP-403")});
 assert.equal((await collect(forbidden.get)).checks.managedCertificateInventory.reason,"HTTP-403");
 const associationPath="/zones/"+z+"/certificate_authorities/hostname_associations";
 const privateHostname="private-association-fixture.invalid";
 for(const [result,count,matches] of [
  [{hostnames:null},0,0],
  [{hostnames:[]},0,0],
  [{hostnames:[privateHostname,HOST,"*."+ZONE]},3,2]
 ]){
  const q=await collect(fake({[associationPath]:response(result)}).get);
  assert.deepEqual(q.checks.managedCAHostnames,status(matches,{existingAssociationCount:count,matchingAssociations:matches,preserveAllOtherAssociations:true}));
  assert.equal(q.disposition,"INVENTORY_COLLECTED_REVIEW_REQUIRED");
  assert.equal(q.externalExecutionAuthorized,false);
  assert(!JSON.stringify(q).includes(privateHostname));
 }
 for(const result of [{},null,[],{hostnames:""},{hostnames:{}},{hostnames:[null]},{hostnames:[42]}]){
  const q=await collect(fake({[associationPath]:response(result)}).get);
  assert.deepEqual(q.checks.managedCAHostnames,{status:"BLOCKED",reason:"association-list-missing"});
  assert.equal(q.disposition,"PARTIAL_READONLY_PREFLIGHT");
  assert.equal(q.externalExecutionAuthorized,false);
 }
 for(const result_info of [{total_count:1},{total_pages:2},{page:2},{cursors:{after:"next"}}]){
  const q=await collect(fake({[associationPath]:{...response({hostnames:null}),result_info}}).get);
  assert.deepEqual(q.checks.managedCAHostnames,{status:"BLOCKED",reason:"partial-list"});
  assert.equal(q.disposition,"PARTIAL_READONLY_PREFLIGHT");
 }
 const caForbidden=await collect(fake({[associationPath]:Error("HTTP-403")}).get);
 assert.deepEqual(caForbidden.checks.managedCAHostnames,{status:"BLOCKED",reason:"HTTP-403"});
 assert.equal(caForbidden.disposition,"PARTIAL_READONLY_PREFLIGHT");
 const missing=fake({"/zones":response([])}),m=await collect(missing.get);
 assert.equal(m.disposition,"BLOCKED_ZONE_IDENTITY");assert.equal(missing.paths.length,1);
 assert.equal(routeOverlap("https://*."+ZONE+"/anything"),true);assert.equal(routeOverlap("other."+ZONE+"/*"),false);
 assert.equal(allowedPath(apUnsafe()),false);
 assert.equal(allowedPath("/zones/"+z+"/dns_records/anything"),false);
 console.log(JSON.stringify({kind:"C034C3B_PREFLIGHT_OFFLINE_WITNESS",status:"PASS",checks:["fixed-zone-and-account","minimal-redacted-output","zone-vs-worker-plan","host-worker-wildcard-preview-collision","partial-list-fail-closed","permission-failure-preserved","managed-ca-association-response-shapes","managed-ca-association-partial-and-error","missing-zone-stops","allowlist-no-mutation-endpoints"],actualCloudflareReads:"NOT_RUN"}));
 function apUnsafe(){return "/accounts/"+a+"/workers/scripts/"+WORKER;}
}
if(process.argv.length===3&&process.argv[2]==="--self-test"){await selftest();}
else if(process.argv.length===3&&process.argv[2]==="--collect"){
 const token=process.env.CLOUDFLARE_API_TOKEN;
 if(!token){console.error("BLOCKED: existing scoped read-only CLOUDFLARE_API_TOKEN required locally; no token was requested or created.");process.exitCode=2;}
 else{
  try{const r=await collect(getAPI(token));console.log(JSON.stringify(r,null,2));if(r.disposition!=="INVENTORY_COLLECTED_REVIEW_REQUIRED")process.exitCode=2;}
  catch{console.error("BLOCKED: invalid local credential or preflight setup.");process.exitCode=2;}
 }
}else{console.error("Use --self-test (offline) or --collect (targeted read-only GETs).");process.exitCode=2;}
