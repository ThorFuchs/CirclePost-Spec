// AC-05 bounded wire/design witness. No production HTTP parser, crypto
// verifier, general JSON Schema engine or native SDK qualification.
import {isDeepStrictEqual as equal} from "node:util";
export const MAX_SECOND=253402300799;
export const MAX_SEQ=18446744073709551614n;
export const MAX_U64=MAX_SEQ+1n;
export const PAGE_BYTES=1048576,OTHER_BYTES=16384;
const check=(x,message="invalid CirclePost representation")=>{if(!x)throw new Error(message);};
const own=(o,k)=>Object.hasOwn(o,k);
const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
const digits=s=>typeof s==="string"&&/^(0|[1-9][0-9]*)$/.test(s)&&s===s.trim();
export function sequence(s,{positive=false,head=false}={}){
 check(digits(s)&&s.length<=20,"sequence syntax/length");
 const n=BigInt(s);check(n<=(head?MAX_SEQ:MAX_U64)&&(!positive||n>0n),"sequence domain");return n;
}
export function second(n){check(Number.isSafeInteger(n)&&n>=0&&n<=MAX_SECOND,"UTC second domain");return n;}
export function utc(s){
 check(typeof s==="string"&&s.length===20&&/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/.test(s),"UTC syntax");
 const n=Date.parse(s)/1000;second(n);
 check(new Date(n*1000).toISOString().replace(".000Z","Z")===s,"UTC calendar");return n;
}
export function b64url(s,min,max){
 check(typeof s==="string"&&s.length>=1&&s.length<=Math.ceil(max*4/3)&&/^[A-Za-z0-9_-]+$/.test(s)&&s===s.trim(),"base64url syntax");
 const b=Buffer.from(s,"base64url");check(b.length>=min&&b.length<=max&&b.toString("base64url")===s,"base64url canonical");return b;
}
export function messageID(s){
 check(typeof s==="string"&&s.length<=38,"MessageID length");
 const a=s.split(".");check(a.length===3&&a[0]==="m1"&&digits(a[1])&&a[1].length<=12,"MessageID syntax");
 const t=second(Number(a[1]));check(t+86400<=MAX_SECOND,"MessageID deadline");b64url(a[2],16,16);return t;
}
function scalar(s){
 for(let i=0;i<s.length;i++){
  const n=s.charCodeAt(i);
  if(n>=0xd800&&n<=0xdbff){check(i+1<s.length&&s.charCodeAt(i+1)>=0xdc00&&s.charCodeAt(i+1)<=0xdfff,"unpaired surrogate");i++;}
  else check(n<0xdc00||n>0xdfff,"unpaired surrogate");
 }
 return s;
}
export function strictJSON(bytes,{maxBytes=OTHER_BYTES,maxDepth=16,maxMembers=128,maxItems=128}={}){
 check(bytes instanceof Uint8Array&&bytes.byteLength>0&&bytes.byteLength<=maxBytes,"JSON byte limit");
 check(!(bytes[0]===0xef&&bytes[1]===0xbb&&bytes[2]===0xbf),"BOM prohibited");
 const s=new TextDecoder("utf-8",{fatal:true}).decode(bytes);let i=0;
 const ws=()=>{while(i<s.length&&" \t\r\n".includes(s[i]))i++;};
 function string(){
  check(s[i]==='"',"expected string");const start=i++;
  while(i<s.length){
   const c=s[i++];
   if(c==='"')return scalar(JSON.parse(s.slice(start,i)));
   if(c==="\\"){check(i<s.length,"truncated escape");i++;}
   else check(c.charCodeAt(0)>=32,"raw JSON control");
  }
  throw Error("unterminated string");
 }
 function value(depth){
  check(depth<=maxDepth,"JSON nesting bound");ws();const c=s[i];
  if(c==='"')return string();
  if(c==="{"){
   i++;ws();const o={},names=new Set();
   if(s[i]==="}"){i++;return o;}
   for(;;){
    ws();const k=string();check(!names.has(k)&&names.size<maxMembers,"duplicate or excessive object names");names.add(k);
    ws();check(s[i++]===":","object separator");
    Object.defineProperty(o,k,{value:value(depth+1),enumerable:true,writable:true,configurable:true});
    ws();const d=s[i++];if(d==="}")return o;check(d===",","object delimiter");
   }
  }
  if(c==="["){
   i++;ws();const a=[];if(s[i]==="]"){i++;return a;}
   for(;;){check(a.length<maxItems,"array bound");a.push(value(depth+1));ws();const d=s[i++];if(d==="]")return a;check(d===",","array delimiter");}
  }
  for(const [literal,v] of [["true",true],["false",false],["null",null]])if(s.startsWith(literal,i)){i+=literal.length;return v;}
  check(c!==undefined&&c>="0"&&c<="9","canonical integer token required");
  const start=i++;while(i<s.length&&s[i]>="0"&&s[i]<="9")i++;
  const raw=s.slice(start,i);check(raw.length<=16&&digits(raw),"integer token syntax/length");
  const n=Number(raw);check(Number.isSafeInteger(n)&&String(n)===raw,"integer precision");return n;
 }
 const result=value(1);ws();check(i===s.length,"trailing JSON");return result;
}
// Restricted evaluator for the exact keywords used in CirclePost OpenAPI component
// schemas. It is intentionally not a general JSON Schema 2020-12 validator.
// Reject unsupported keywords at inventory time, even in unselected branches.
const annotations=new Set(["description","title","format","contentEncoding","default","example","examples","deprecated","readOnly","writeOnly"]);
const keywords=new Set(["$ref","type","const","enum","minimum","maximum","minLength","maxLength","pattern","properties","required","additionalProperties","items","minItems","maxItems","uniqueItems","contains","allOf","anyOf","oneOf","not","if","then","else"]);
function resolveRef(api,ref){check(typeof ref==="string"&&ref.startsWith("#/components/schemas/")&&!ref.slice(21).includes("/"),"unsupported schema ref");const v=api.components.schemas[ref.split("/").at(-1)];check(obj(v),"unknown schema ref");return v;}
function inspect(s,api,seen){
 if(typeof s==="boolean")return;check(obj(s),"invalid schema");
 if(seen.has(s))return;seen.add(s);
 for(const k of Object.keys(s))check(keywords.has(k)||annotations.has(k),"unsupported schema keyword: "+k);
 if(s.$ref)inspect(resolveRef(api,s.$ref),api,seen);
 for(const t of Object.values(s.properties??{}))inspect(t,api,seen);
 for(const k of ["additionalProperties","items","contains","not","if","then","else"])if(own(s,k))inspect(s[k],api,seen);
 for(const k of ["allOf","anyOf","oneOf"])for(const t of s[k]??[])inspect(t,api,seen);
 if(s.format)check(["date-time","uri","uri-reference"].includes(s.format),"unsupported format");
}
export function auditSchemas(api){const seen=new Set();for(const s of Object.values(api.components.schemas))inspect(s,api,seen);}
function match(s,v,api,depth=0){
 if(depth>48)throw Error("schema recursion");
 if(typeof s==="boolean")return s;
 const sub=(q,x=v)=>match(q,x,api,depth+1);
 if(s.$ref&&!sub(resolveRef(api,s.$ref)))return false;
 if(s.type&&!(s.type==="object"?obj(v):s.type==="array"?Array.isArray(v):s.type==="integer"?Number.isSafeInteger(v):typeof v===s.type))return false;
 if(own(s,"const")&&!equal(s.const,v)||s.enum&&!s.enum.some(x=>equal(x,v)))return false;
 if(typeof v==="number"&&(own(s,"minimum")&&v<s.minimum||own(s,"maximum")&&v>s.maximum))return false;
 if(typeof v==="string"){
  const l=[...v].length;if(own(s,"minLength")&&l<s.minLength||own(s,"maxLength")&&l>s.maxLength||s.pattern&&!new RegExp(s.pattern,"u").test(v))return false;
  if(s.format==="date-time")try{utc(v);}catch{return false;}
  if(s.format==="uri"||s.format==="uri-reference"){
   if(!v||/[\x00-\x20\x7f]/.test(v)||/%(?![0-9a-f]{2})/i.test(v))return false;
   try{if(s.format==="uri")new URL(v);else new URL(v,"https://validation.example");}catch{return false;}
  }
 }
 if(obj(v)){
  if(s.required?.some(k=>!own(v,k)))return false;
  for(const k of Object.keys(v)){if(own(s.properties??{},k)){if(!sub(s.properties[k],v[k]))return false;}
   else if(own(s,"additionalProperties")&&!sub(s.additionalProperties,v[k]))return false;}
 }
 if(Array.isArray(v)){
  if(own(s,"minItems")&&v.length<s.minItems||own(s,"maxItems")&&v.length>s.maxItems)return false;
  if(s.uniqueItems&&v.some((x,i)=>v.slice(0,i).some(y=>equal(x,y))))return false;
  if(own(s,"items")&&v.some(x=>!sub(s.items,x))||own(s,"contains")&&!v.some(x=>sub(s.contains,x)))return false;
 }
 if(s.allOf&&!s.allOf.every(q=>sub(q))||s.anyOf&&!s.anyOf.some(q=>sub(q))||s.oneOf&&s.oneOf.filter(q=>sub(q)).length!==1||s.not&&sub(s.not))return false;
 if(own(s,"if")){const branch=sub(s.if)?s.then:s.else;if(branch!==undefined&&!sub(branch))return false;}
 return true;
}
const fieldsHead=new Set(["head","headAtRead","finalHead","sequence","atHead"]);
const fieldsCursor=new Set(["nextCursor","requestedCursor"]);
const fieldsFloor=new Set(["retentionFloor","retentionFloorAtRead"]);
const fieldsTime=new Set(["issuedAt","expiresAt","closedAt","departedAt","receiptExpiresAt","createdAt","confirmedAt","storedAt"]);
function semanticTree(v){
 if(Array.isArray(v)){for(const x of v)semanticTree(x);return;}
 if(!obj(v))return;
 for(const [k,x] of Object.entries(v)){
  if(fieldsHead.has(k))sequence(x,{head:true,positive:k==="sequence"});
  if(fieldsCursor.has(k))sequence(x);
  if(fieldsFloor.has(k))sequence(x,{positive:true});
  if(fieldsTime.has(k)){if(typeof x==="number")second(x);else utc(x);}
  if(k==="messageID")messageID(x);
  if(k==="payload")b64url(x,1,65536);
  semanticTree(x);
 }
}
export function validatePage(v,after,limit=100){
 const h=sequence(v.headAtRead,{head:true}),f=sequence(v.retentionFloorAtRead,{positive:true}),n=sequence(v.nextCursor);
 check(f<=h+1n,"floor/head");
 const a=sequence(after);check(a<=h&&a+1n>=f,"requested range");
 check(Number.isSafeInteger(limit)&&limit>=1&&limit<=100&&v.messages.length<=limit,"row limit");
 let last=-1,total=0;
 for(let i=0;i<v.messages.length;i++){
   const m=v.messages[i];check(sequence(m.sequence,{head:true,positive:true})===a+BigInt(i+1)&&BigInt(m.sequence)<=h,"page continuity");
   total+=b64url(m.payload,1,65536).length;const t=utc(m.storedAt);
   check(t>=last&&(v.stateAtRead!=="closed"||t<=v.closedAt),"timestamp order");last=t;
 }
 check(total<=524288&&n===a+BigInt(v.messages.length)&&n<=h&&v.hasMore===(n<h),"page bounds/next");
 check(v.messages.length>0||a===h,"empty nonterminal page");
 // A full longest-prefix proof requires the next retained row size, which a
 // client cannot infer from this response. Separate provider witness needed.
 return {decodedBytes:total,rows:v.messages.length};
}
export function validateNamed(api,name,v){
 const schema=api.components.schemas[name];check(obj(schema),"unknown named schema");auditSchemas(api);
 check(match(schema,v,api),"named schema mismatch: "+name);
 semanticTree(v);
 if(name==="Capabilities"){
  const l=v.limits,t=v.retention;
  check(t.minimumSeconds===t.maximumSeconds&&t.minimumSeconds===l.minimumRetentionSeconds&&t.minimumSeconds>t.firstAdmissionSeconds+t.maximumFutureIssuedSeconds,"configured retention coupling");
  check(48n*(BigInt(l.dataRequestsPerMemberPerMinute)+BigInt(l.controlRequestsPerMemberPerMinute))<=BigInt(Number.MAX_SAFE_INTEGER),"nonce capacity bound");
  check(8n*BigInt(l.newAppendsPerMemberPerDay)<=BigInt(Number.MAX_SAFE_INTEGER),"daily bound");
  check(l.maxRetainedPayloadBytes>=l.maxMessageBytes&&l.maxRetainedMessages>=1,"offer capacity");
  // Only the live ceiling applies. CP-CA-001 §2 couples the optional object to the feature.
  const ca=v.clientAdmission,f=v.supportedOptionalFeatures.includes("client-admission");
  check(f===(ca!==undefined),"client-admission feature/object coupling");
  if(ca){
   const keys=ca.issuerKeys.map(k=>k.notAfter);
   check(keys.every((n,i)=>i===0||keys[i-1]<=n)&&new Set(ca.issuerKeys.map(k=>k.tokenKeyID)).size===ca.issuerKeys.length,"issuer key order/uniqueness");
   check(ca.issuance.maxTokensPerRequest<=64,"issuance batch bound");
  }
 }
 if(name==="CircleProvision"){
  check(v.deliveryOrigin.length<=512&&new URL(v.deliveryOrigin).protocol==="https:"&&new URL(v.deliveryOrigin).origin===v.deliveryOrigin,"origin");
  check(v.expiresAt===v.issuedAt+86400&&v.expiresAt<=MAX_SECOND-601&&v.roster.some(x=>x.memberID===v.creatorMemberID),"formation deadline/creator");
  const ids=v.roster.map(x=>x.memberID),pub=v.roster.map(x=>x.authorizationKey.publicKey);
  check(ids.every((x,i)=>i===0||ids[i-1]<x)&&new Set(pub).size===pub.length,"roster order/key uniqueness");
 }
 if(name==="CircleStatus")check(v.confirmationsReceived<=v.rosterSize&&(v.formationOutcome!=="activated"||v.confirmationsReceived===v.rosterSize)&&(v.state!=="pending"||v.confirmationsReceived<v.rosterSize),"confirmation count");
 if(name==="LogHead")check(BigInt(v.retentionFloor)<=BigInt(v.head)+1n,"floor/head");
 if(name==="LeaveReceipt")check(v.closedAt<=v.departedAt&&v.receiptExpiresAt===v.departedAt+86400,"leave deadlines");
 if(name==="AuthorizationKeyRotationStatus"){
  const start=utc(v.createdAt),end=utc(v.expiresAt);
  check(end===start+3600&&v.oldKeyID!==v.newKeyID,"rotation deadline");
  if(v.state==="confirmed")check(utc(v.confirmedAt)>=start&&utc(v.confirmedAt)<end,"confirmation time");
 }
 if(name==="PushSubscription"){
  scalar(v.token);check(Buffer.byteLength(v.token,"utf8")<=4096&&!/[\x00-\x1f\x7f]/.test(v.token),"token bytes");
  if(v.platform==="apns")check(/^(?:[0-9a-f]{2})+$/.test(v.token)&&v.token===v.token.trim(),"APNs hex");
 }
 if(name==="CursorExpiredProblem"||name==="Problem"&&v.code==="circlepost.cursor_expired")check(BigInt(v.requestedCursor)+1n<BigInt(v.retentionFloor)&&BigInt(v.retentionFloor)<=BigInt(v.head)+1n&&v.status===410,"cursor expired relation");
 return v;
}
const features=x=>Array.isArray(x)&&x.length<=32&&new Set(x).size===x.length&&x.every(s=>typeof s==="string"&&s.length<=64&&/^[a-z][a-z0-9-]*$/.test(s)&&s===s.trim());
export function compatibility(data,fixture,edition,api){
 validateNamed(api,"Capabilities",data);
 check(typeof edition==="string"&&data.version===edition&&fixture.version===edition&&api.info.version===edition,"edition mismatch");
 const a=data.supportedCoreFeatures,b=data.supportedOptionalFeatures;
 check(features(a)&&features(b)&&features(data.formationProfiles),"feature list");
 check(a.length===fixture.supportedCoreFeatures.length&&fixture.supportedCoreFeatures.every(v=>a.includes(v))&&!b.some(v=>a.includes(v)),"required features");
 check(equal(data.welcomeDelivery,{supported:false}),"bootstrap exclusion"); // fixed fields checked by the schema; stable offer checked at binding
 check(Number.isSafeInteger(data.namespaceCapacity.maxLiveCircles)&&data.formationProfiles.length===1&&data.formationProfiles[0]==="circlepost-formation-async-v1","capacity/profile");
 const p=data.push;if(p?.supported===true)check(b.includes("push")&&p.tokenProtectionProfile==="circlepost-push-token-v1"&&p.targetProfile==="circlepost-native-target-v1","positive push");
 else check(!b.includes("push")&&(p===undefined||equal(p,{supported:false})),"negative push");
 return true;
}
// A separately stored selected offer is required for continuity within a canonical origin.
export function assertStableOffer(selected,observed){
 check(equal(selected.limits,observed.limits)&&equal(selected.retention,observed.retention)&&equal(selected.namespaceCapacity,observed.namespaceCapacity)&&equal(selected.clientAdmission?.required??null,observed.clientAdmission?.required??null)&&equal(selected.clientAdmission?.attesters??null,observed.clientAdmission?.attesters??null),"stable offer changed");
 return true;
}
export function responseContract(api,contract,operation,status,media,v,{bytes,cacheControl,challenge,retryAfter,after,limit}){
 const row=contract.operations.find(o=>o.id===operation)?.responses[String(status)];
 check(row,"undocumented operation/status");
 check(media===row.media,"media mismatch");
 check(Number.isSafeInteger(bytes)&&bytes>=0&&bytes<=(row.schema==="MessagePage"?PAGE_BYTES:OTHER_BYTES),"response byte limit");
 check(cacheControl==="no-store"&&(status===401?challenge==='CirclePost-Signature realm="circlepost-v1"':challenge==null),"cache/challenge");
 if(status===429||status===503&&retryAfter!=null)check(typeof retryAfter==="string"&&/^[1-9][0-9]*$/.test(retryAfter)&&retryAfter.length<=12&&retryAfter===retryAfter.trim()&&Number(retryAfter)<=MAX_SECOND,"Retry-After");
 if(row.schema===null){check(bytes===0&&v===null,"bodyless success");return true;}
 check(bytes>0,"missing JSON");validateNamed(api,row.schema,v);
 if(status>=400)check(v.status===status&&row.codes.includes(v.code),"status/code mismatch");
 if(row.schema==="MessagePage")validatePage(v,after,limit);
 return true;
}
