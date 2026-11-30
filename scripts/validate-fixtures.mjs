import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";

const root = new URL("../protocol/fixtures/", import.meta.url);
const entries = await readdir(root);
const failures = [];
const fixtures = new Map();

for (const name of entries.filter((entry) => entry.endsWith(".json"))) {
  try {
    fixtures.set(name, JSON.parse(await readFile(new URL(name, root), "utf8")));
  } catch (error) {
    failures.push(name + ": invalid JSON: " + String(error));
  }
}

const core = fixtures.get("capabilities-core.json");
const push = fixtures.get("capabilities-push.json");
const receipt = fixtures.get("append-receipt.json");
const page = fixtures.get("message-page.json");
const expired = fixtures.get("cursor-expired.json");
const wakeup = fixtures.get("push-wakeup.json");
const provision = fixtures.get("circle-provision.json");
const signature = fixtures.get("http-signature-request.json");

if (!core?.supportedCoreFeatures?.includes("ordered-log")) failures.push("Core capabilities missing ordered-log");
if (core?.push?.supported !== false) failures.push("Core-only fixture must not advertise Push");
if (push?.push?.supported !== true) failures.push("Push fixture must advertise Push");
if (!push?.supportedOptionalFeatures?.includes("push")) failures.push("Push feature must be optional");
if (receipt?.sequence !== "42") failures.push("Append receipt sequence must remain a decimal string");
if (page?.messages?.length !== 2 || page?.messages?.[1]?.sequence !== "42") failures.push("Message page fixture invalid");
if (page?.nextCursor !== "42" || page?.hasMore !== true) failures.push("Message page cursor semantics invalid");
if (expired?.status !== 410 || expired?.code !== "cda.cursor_expired") failures.push("Cursor-expired fixture invalid");
if (wakeup && Object.keys(wakeup).some((key) => ["circleID", "memberID", "messageID", "sender", "content", "payload"].includes(key))) failures.push("Push fixture leaks protected metadata");
if (!provision?.roster?.every((member) => member.authorizationKey?.algorithm === "ed25519" && !("privateKey" in member.authorizationKey))) failures.push("Provision fixture must contain only Circle-scoped Ed25519 public keys");
if (signature?.circleScope?.algorithm !== "ed25519") failures.push("HTTP signature fixture must pin Ed25519");
if (signature?.request?.headers?.["Content-Digest"]?.startsWith("sha-256=:") !== true) failures.push("HTTP signature fixture must use RFC 9530 Content-Digest");
if (signature?.request?.headers?.["Signature-Input"]?.includes("alg=")) failures.push("HTTP signature fixture must omit runtime alg parameter");
if (signature?.request?.headers?.["Signature-Input"]?.includes("cda-member-id") !== true) failures.push("HTTP signature must cover CDA-Member-ID");
if (!fixtures.has("circle-provision.json")) failures.push("Missing Circle provisioning fixture");

if (failures.length) {
  for (const failure of failures) console.error("FAIL " + failure);
  process.exitCode = 1;
} else {
  console.log("PASS " + fixtures.size + " JSON fixtures parsed; core/push/cursor invariants checked.");
}
