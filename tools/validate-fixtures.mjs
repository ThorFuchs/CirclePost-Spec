import { readdir, readFile } from "node:fs/promises";
const root=new URL("../test-vectors/fixtures/",import.meta.url), entries=await readdir(root), failures=[], fixtures=new Map();
for (const name of entries.filter(x=>x.endsWith(".json"))) { try { fixtures.set(name,JSON.parse(await readFile(new URL(name,root),"utf8"))); } catch(e) { failures.push(name+": invalid JSON: "+String(e)); } }
const core=fixtures.get("capabilities-core.json"), push=fixtures.get("capabilities-push.json"), receipt=fixtures.get("append-receipt.json"), page=fixtures.get("message-page.json"), expired=fixtures.get("cursor-expired.json"), wakeup=fixtures.get("push-wakeup.json"), provision=fixtures.get("circle-provision.json"), signature=fixtures.get("http-signature-request.json");
for (const v of [core,push]) { if (JSON.stringify(v?.welcomeDelivery)!=='{"supported":false}' || [v?.supportedCoreFeatures,v?.supportedOptionalFeatures].some(a=>!Array.isArray(a)||a.includes("welcome-delivery"))) failures.push("V1 must not advertise Welcome delivery"); }
if (!core?.supportedCoreFeatures?.includes("ordered-log")) failures.push("Core capabilities missing ordered-log");
if (core?.push?.supported!==false) failures.push("Core-only fixture must not advertise Push");
if (push?.push?.supported!==true||!push?.supportedOptionalFeatures?.includes("push")||push?.push?.targetProfile!=="circlepost-native-target-v1") failures.push("Push fixture must advertise an optional Push capability and native target profile");
if (!["generic-alert","background-wakeup"].every(m=>push?.push?.modes?.includes(m))) failures.push("Push fixture must advertise both OI-08 modes");
if (receipt?.sequence!=="42") failures.push("Append receipt sequence must remain a decimal string");
if (page?.stateAtRead!=="active" || Object.hasOwn(page??{},"closedAt")) failures.push("Active message page must omit closure timestamp");
if (page?.messages?.length!==2||page?.messages?.[1]?.sequence!=="42"||page?.nextCursor!=="42"||page?.hasMore!==true) failures.push("Message page fixture invalid");
if (expired?.status!==410||expired?.code!=="circlepost.cursor_expired") failures.push("Cursor-expired fixture invalid");
if (wakeup&&Object.keys(wakeup).some(k=>["circleID","memberID","messageID","sender","content","payload"].includes(k))) failures.push("Push fixture leaks protected metadata");
if (!provision?.roster?.every(m=>/^[A-Za-z0-9_-]{22}$/.test(m.authorizationKey?.keyID??"")&&m.authorizationKey?.algorithm==="ed25519"&&/^[A-Za-z0-9_-]{43}$/.test(m.authorizationKey?.publicKey??"")&&!Object.hasOwn(m.authorizationKey,"privateKey"))) failures.push("Provision fixture must contain only correctly encoded Circle-local Ed25519 public keys");
if (JSON.stringify(core?.formationProfiles)!=='["circlepost-formation-async-v1"]' || JSON.stringify(push?.formationProfiles)!=='["circlepost-formation-async-v1"]') failures.push("Missing formation profile discovery");
if (signature?.status!=="valid-test-vector"||signature?.signatureValueLengthOctets!==64) failures.push("HTTP signature fixture must be a valid 64-octet Ed25519 test vector");
if (signature?.circleScope?.algorithm!=="ed25519"||!signature?.request?.headers?.["Content-Digest"]?.startsWith("sha-256=:")) failures.push("HTTP signature fixture must use Ed25519 and RFC 9530 Content-Digest");
if (signature?.request?.headers?.["Signature-Input"]?.includes("alg=")) failures.push("HTTP signature fixture must omit runtime alg parameter");
if (!signature?.request?.headers?.["Signature-Input"]?.includes("circlepost-member-id")) failures.push("HTTP signature must cover CirclePost-Member-ID");
for (const [name,states] of [["authorization-key-rotation-pending.json",["pending","active","pending"]],["authorization-key-rotation-confirmed.json",["confirmed","retired","active"]],["authorization-key-rotation-expired.json",["expired","active","expired"]]]) { const v=fixtures.get(name); if (!v||[v.state,v.oldKeyState,v.newKeyState].join("|")!==states.join("|")) failures.push("Key rotation fixture invalid: "+name); }
if (fixtures.get("authorization-key-rotation-pending.json")?.expiresAfterSeconds!==3600) failures.push("Pending rotation must expire after 3600 seconds");
if (failures.length) { for (const failure of failures) console.error("FAIL "+failure); process.exitCode=1; }
else console.log("PASS "+fixtures.size+" JSON fixtures parsed; Circle key, rotation, cursor and Push invariants checked.");
