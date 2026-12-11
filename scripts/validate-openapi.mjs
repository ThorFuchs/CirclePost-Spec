import { readFile } from "node:fs/promises";
const document = JSON.parse(await readFile(new URL("../specification/openapi/circlepost-v1.json", import.meta.url), "utf8"));
const failures = [];
if (document.openapi !== "3.1.0") failures.push("OpenAPI version must be 3.1.0");
if (document.info?.version !== "0.1.0-draft.23") failures.push("OpenAPI draft version must be 0.1.0-draft.23");
if (!document.paths || typeof document.paths !== "object") failures.push("Missing paths");
const operationIDs = new Set(), schemas = document.components?.schemas ?? {};
function resolveRef(ref) { if (!ref.startsWith("#/")) return undefined; return ref.slice(2).split("/").reduce((v,k)=>v&&Object.hasOwn(v,k)?v[k]:undefined,document); }
function dereference(value) { return value && typeof value.$ref === "string" ? resolveRef(value.$ref) : value; }
function walk(value, location) { if (!value || typeof value !== "object") return; if (typeof value.$ref === "string" && resolveRef(value.$ref) === undefined) failures.push("Unresolved $ref at "+location+": "+value.$ref); for (const [k,v] of Object.entries(value)) walk(v,location+"/"+k); }
for (const [route,item] of Object.entries(document.paths ?? {})) {
  const pathParams=[...route.matchAll(/\{([^}]+)\}/g)].map(m=>m[1]);
  for (const [method,op] of Object.entries(item)) {
    if (!["get","put","post","delete","patch","options","head"].includes(method)) continue;
    if (!op.operationId) failures.push("Missing operationId: "+method.toUpperCase()+" "+route);
    if (op.operationId && operationIDs.has(op.operationId)) failures.push("Duplicate operationId: "+op.operationId);
    operationIDs.add(op.operationId);
    const params=(op.parameters??[]).map(dereference).filter(Boolean);
    for (const name of pathParams) if (!params.some(p=>p.in==="path"&&p.name===name&&p.required===true)) failures.push("Missing required path parameter "+name+": "+route);
    if (!op.responses || !Object.keys(op.responses).length) failures.push("Missing responses: "+op.operationId);
    if (op.requestBody && op.operationId!=="issueAdmissionTokens") { const digest=params.find(p=>p.in==="header"&&p.name==="Content-Digest"); if (!digest?.required) failures.push("Body-bearing operation requires Content-Digest: "+op.operationId); }
  }
}
walk(document,"#");
for (const name of ["Capabilities","CircleProvision","ActivationConfirmation","LogHead","AppendReceipt","MessagePage","LeaveReceipt","PushSubscription","Problem","EndpointAuthorizationKey","AuthorizationKeyRotationRequest","AuthorizationKeyRotationStatus"]) if (!schemas[name]) failures.push("Missing schema: "+name);
if (document.paths["/v1/circles/{circleID}/welcomes"] || Object.keys(schemas).some(k=>/^Welcome/.test(k))) failures.push("V1 must not expose Welcome operations or schemas");
const cap=schemas.Capabilities;
if (!cap?.required?.includes("welcomeDelivery") || cap?.properties?.welcomeDelivery?.properties?.supported?.const!==false || cap?.properties?.welcomeDelivery?.additionalProperties!==false) failures.push("Missing strict negative Welcome capability marker");
const forbiddenReceiptFeatures=["delivery-receipts","delivery-receipt","read-receipts","read-receipt","endpoint-receipts","acknowledgements","cursors"];
for (const name of ["supportedCoreFeatures","supportedOptionalFeatures"]) {
  const values=cap?.properties?.[name]?.items?.allOf?.flatMap(x=>x.not?.enum??[])??[];
  if (!forbiddenReceiptFeatures.every(x=>values.includes(x))) failures.push("Missing receipt capability exclusion");
}
if (Object.hasOwn(cap?.properties??{},"deliveryReceipts")||Object.keys(document.paths).some(path=>path.split("/").some(s=>["receipts","delivery-receipts","read-receipts","endpoint-receipts","acknowledgements","acks","cursors","read-markers"].includes(s)))) failures.push("Unexpected receipt resource");
const leave=document.paths["/v1/circles/{circleID}/leave"]?.post;
if (!leave || leave.requestBody || leave.parameters?.some(p=>p.$ref==="#/components/parameters/ContentDigest"||p.in==="query") || leave.responses?.["200"]?.content?.["application/json"]?.schema?.$ref!=="#/components/schemas/LeaveReceipt") failures.push("Missing bodyless LeaveReceipt contract");
for (const name of ["LogHead","MessagePage"]) if (!schemas[name]?.properties?.closedAt||!schemas[name]?.allOf?.some(v=>v.then?.required?.includes("closedAt"))) failures.push("Missing conditional closure timestamp: "+name);
const rt=schemas.Capabilities?.properties?.retention?.properties??{};
const rBound=x=>x?.type==="integer"&&x.minimum===86461&&x.maximum===7776000&&!Object.hasOwn(x,"const");
if (rt.policy?.const!=="time-based"||!rBound(rt.minimumSeconds)||!rBound(rt.maximumSeconds)||rt.firstAdmissionSeconds?.const!==86400||rt.maximumFutureIssuedSeconds?.const!==60||!rBound(schemas.LogHead?.properties?.minimumRetentionSeconds)) failures.push("Missing configured V1 retention contract");
const rl=schemas.Capabilities?.properties?.limits;
const variable={maxRetainedMessages:[1,9007199254740991],maxRetainedPayloadBytes:[65536,9007199254740991],dataRequestsPerMemberPerMinute:[1,187649984473769],controlRequestsPerMemberPerMinute:[1,187649984473769],newAppendsPerMemberPerDay:[1,1125899906842623],minimumRetentionSeconds:[86461,7776000]};
if(rl?.properties?.maxMembers?.const!==8||rl?.properties?.maxMessageBytes?.const!==65536||!schemas.Capabilities?.required?.includes("namespaceCapacity")||Object.entries(variable).some(([k,[lo,hi]])=>{const p=rl?.properties?.[k];return p?.type!=="integer"||p.minimum!==lo||p.maximum!==hi||Object.hasOwn(p,"const");}))failures.push("Missing bounded configured resource profile");
const pp=schemas.Capabilities?.properties?.push;
if (pp?.properties?.tokenProtectionProfile?.const!=="circlepost-push-token-v1"||!pp?.allOf?.some(v=>v.then?.required?.includes("tokenProtectionProfile"))) failures.push("Missing conditional positive Push protection profile");
if(pp?.properties?.targetProfile?.const!=="circlepost-native-target-v1"||!pp?.allOf?.some(v=>v.then?.required?.includes("targetProfile")&&v.else?.not?.anyOf?.some(q=>q.required?.includes("targetProfile")))) failures.push("Missing conditional positive native target profile");
if (!["generic-alert","background-wakeup"].every(m=>pp?.properties?.modes?.items?.enum?.includes(m)) ||
    !["generic-alert","background-wakeup"].every(m=>schemas.PushSubscription?.properties?.mode?.enum?.includes(m))) failures.push("Missing OI-08 V1 Push modes");
// AC-01: conserve the existing canonical encodings, including unused bits.
const id128="^[A-Za-z0-9_-]{21}[AQgw]$",key256="^[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$";
const exact=(x,p,n)=>x?.pattern===p&&x?.minLength===n&&x?.maxLength===n;
for (const x of [schemas.EndpointAuthorizationKey?.properties?.keyID, schemas.AuthorizationKeyRotationStatus?.properties?.memberID, schemas.AuthorizationKeyRotationStatus?.properties?.oldKeyID, schemas.AuthorizationKeyRotationStatus?.properties?.newKeyID, schemas.LogMessage?.properties?.senderMemberID])
  if(!exact(x,id128,22)) failures.push("Noncanonical 128-bit identifier schema");
for (const x of [schemas.EndpointAuthorizationKey?.properties?.publicKey, schemas.AuthorizationKeyRotationRequest?.properties?.publicKey, schemas.AppendReceipt?.properties?.payloadDigest?.properties?.value])
  if(!exact(x,key256,43)) failures.push("Noncanonical 256-bit encoding schema");
const idrx=new RegExp(id128),keyrx=new RegExp(key256);
for(const c of "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"){
 if(idrx.test("A".repeat(21)+c)!=="AQgw".includes(c)) failures.push("128-bit unused-bit witness");
 if(keyrx.test("A".repeat(42)+c)!=="AEIMQUYcgkosw048".includes(c)) failures.push("256-bit unused-bit witness");
}
for (const methods of Object.values(document.paths)) for (const op of Object.values(methods))
  if (op.requestBody&&!op.responses["415"]) failures.push("Missing documented 415: "+op.operationId);
// AC-02: every response, including references and bodyless success.
for(const methods of Object.values(document.paths)) for(const op of Object.values(methods)){
  if(!op.parameters?.some(p=>p.name==="Cache-Control"&&p.in==="header"&&p.required&&p.schema?.const==="no-store, no-cache")) failures.push("Missing request cache policy: "+op.operationId);
  for(const [status,r] of Object.entries(op.responses)){
    const response=r.$ref?document.components.responses[r.$ref.split("/").at(-1)]:r;
    if(response?.headers?.["Cache-Control"]?.schema?.const!=="no-store"||!response.headers["Cache-Control"].required) failures.push("Missing response no-store: "+op.operationId+" "+status);
    if(status==="401"&&response?.headers?.["WWW-Authenticate"]?.schema?.const!=='CirclePost-Signature realm="circlepost-v1"') failures.push("Missing private challenge");
  }
}
const atHead=document.paths["/v1/circles/{circleID}/messages"]?.post?.parameters?.find(p=>p.name==="atHead");
if(atHead?.in!=="query"||atHead.required!==true||atHead.schema?.pattern!=="^(0|[1-9][0-9]*)$") failures.push("Missing conditional Append predecessor");
if(schemas.Capabilities?.properties?.supportedCoreFeatures?.contains?.const!=="conditional-append") failures.push("Missing conditional Append capability");
const schemes=document.components?.securitySchemes??{};
if (!schemes["CirclePost-Member-ID"]||!schemes["Signature-Input"]||!schemes.Signature) failures.push("Missing CirclePost HTTP signature security schemes");
if (schemes["CDA-Authorization"]) failures.push("Obsolete CDA-Authorization scheme must not be present");
if (schemas.EndpointAuthorizationKey?.properties?.keyID?.pattern!=="^[A-Za-z0-9_-]{21}[AQgw]$") failures.push("KeyID must be a 128-bit canonical base64url identifier");
if (schemas.EndpointAuthorizationKey?.properties?.algorithm?.const!=="ed25519") failures.push("Ed25519 must be pinned in key schema");
const put=document.paths["/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}"]?.put;
const confirm=document.paths["/v1/circles/{circleID}/members/{memberID}/authorization-key-rotations/{newKeyID}/confirm"]?.post;
const abort=document.paths["/v1/formations/{formationID}/formation-abort"]?.post;
if (!abort?.requestBody || !abort?.responses?.["410"]) failures.push("Missing formation abort contract");
if (schemas.CircleProvision?.properties?.circleID || schemas.CircleProvision?.required?.includes("circleID")) failures.push("CircleProvision must not carry a client CircleID (CDA-E04)");
for (const p of ["/v1/circles/{circleID}","/v1/circles/{circleID}/activation","/v1/circles/{circleID}/formation-abort"]) if (document.paths[p]) failures.push("draft.20 formation route still present: "+p);
if (!document.paths["/v1/formations/{formationID}"]?.put || !document.paths["/v1/formations/{formationID}/activation"]?.post) failures.push("Missing draft.21 formation routes");
if (!schemas.CircleStatus?.required?.includes("circleID")) failures.push("CircleStatus must return the provider CircleID");
if (schemas.Capabilities?.properties?.namespaceCapacity?.properties?.maxLifetimeCircleIDs) failures.push("maxLifetimeCircleIDs removed by CDA-E04");
const adm=document.paths["/v1/admission/tokens"]?.post;
if (!adm || JSON.stringify(adm.security)!=="[]" || !schemas.AdmissionTokenRequest || !schemas.AdmissionTokenResponse || !schemas.Capabilities?.properties?.clientAdmission || schemas.Capabilities?.required?.includes("clientAdmission")) failures.push("Missing optional CP-CA-001 admission contract");
for (const name of ["formationProfile","formationID","deliveryOrigin","creatorMemberID","issuedAt","expiresAt","roster","formationContextCommitment","rosterCommitment"]) if (!schemas.CircleProvision?.required?.includes(name)) failures.push("Missing formation field "+name);
if (!put||!confirm) failures.push("Missing two-phase authorization-key rotation operations");
if (confirm?.requestBody) failures.push("Key rotation confirmation must be bodyless");
if (document.paths["/v1/capabilities"]?.get?.security?.length!==0) failures.push("Capabilities discovery must remain public");
const requiredSecurity=document.security?.[0]??{};
for (const name of ["CirclePost-Member-ID","Signature-Input","Signature"]) if (!Object.hasOwn(requiredSecurity,name)) failures.push("Global protected-operation security missing "+name);
if (document.components.parameters.ContentDigest?.schema?.pattern!=="^sha-256=:[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=:$") failures.push("Content-Digest schema must require one canonical SHA-256 base64 value");
if (failures.length) { for (const failure of failures) console.error("FAIL "+failure); process.exitCode=1; }
else console.log("PASS OpenAPI 3.1; "+operationIDs.size+" unique operations; "+Object.keys(schemas).length+" schemas; refs, path parameters, auth headers and body digests validated.");
