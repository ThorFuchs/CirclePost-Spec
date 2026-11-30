import { readFile } from "node:fs/promises";

const path = new URL("../specification/openapi/cda-v1.json", import.meta.url);
const document = JSON.parse(await readFile(path, "utf8"));
const failures = [];

if (document.openapi !== "3.1.0") failures.push("OpenAPI version must be 3.1.0");
if (!document.info?.version) failures.push("Missing info.version");
if (!document.paths || typeof document.paths !== "object") failures.push("Missing paths");

const operationIDs = new Set();
const schemas = document.components?.schemas ?? {};

function resolveRef(ref) {
  if (!ref.startsWith("#/")) return undefined;
  return ref.slice(2).split("/").reduce((value, key) => {
    if (value && Object.hasOwn(value, key)) return value[key];
    return undefined;
  }, document);
}

function dereference(value) {
  if (value && typeof value.$ref === "string") return resolveRef(value.$ref);
  return value;
}

function walk(value, location) {
  if (!value || typeof value !== "object") return;
  if (typeof value.$ref === "string" && resolveRef(value.$ref) === undefined) {
    failures.push("Unresolved $ref at " + location + ": " + value.$ref);
  }
  for (const [key, child] of Object.entries(value)) walk(child, location + "/" + key);
}

for (const [route, pathItem] of Object.entries(document.paths ?? {})) {
  const pathParams = [...route.matchAll(/\{([^}]+)\}/g)].map((match) => match[1]);
  for (const [method, operation] of Object.entries(pathItem)) {
    if (!["get", "put", "post", "delete", "patch", "options", "head"].includes(method)) continue;
    if (!operation.operationId) failures.push("Missing operationId: " + method.toUpperCase() + " " + route);
    if (operation.operationId && operationIDs.has(operation.operationId)) failures.push("Duplicate operationId: " + operation.operationId);
    operationIDs.add(operation.operationId);
    const declared = (operation.parameters ?? []).map(dereference).filter(Boolean).filter((p) => p.in === "path").map((p) => p.name);
    for (const name of pathParams) if (!declared.includes(name)) failures.push("Missing path parameter " + name + ": " + method.toUpperCase() + " " + route);
    for (const parameter of operation.parameters ?? []) {
      const resolved = dereference(parameter);
      if (resolved?.in === "path" && resolved.required !== true) failures.push("Path parameter must be required: " + route + "/" + resolved.name);
    }
    if (!operation.responses || Object.keys(operation.responses).length === 0) failures.push("Missing responses: " + operation.operationId);
  }
}

walk(document, "#");

for (const required of ["Capabilities", "CircleProvision", "ActivationConfirmation", "LogHead", "AppendReceipt", "MessagePage", "WelcomeEnvelope", "WelcomePage", "PushSubscription", "Problem", "EndpointAuthorizationKey"]) {
  if (!schemas[required]) failures.push("Missing schema: " + required);
}

if (!document.components.securitySchemes["CDA-Member-ID"] || !document.components.securitySchemes["Signature-Input"] || !document.components.securitySchemes["Signature"]) failures.push("Missing Ed25519 HTTP signature header schemes");
if (document.components.securitySchemes["CDA-Authorization"]) failures.push("Obsolete CDA-Authorization scheme must not be present");
for (const [route, pathItem] of Object.entries(document.paths ?? {})) {
  for (const [method, operation] of Object.entries(pathItem)) {
    if (!["get", "put", "post", "delete", "patch", "options", "head"].includes(method) || !operation.requestBody) continue;
    const hasDigest = (operation.parameters ?? []).some((parameter) => (parameter.$ref ? resolveRef(parameter.$ref) : parameter)?.name === "Content-Digest");
    if (!hasDigest) failures.push("Missing Content-Digest parameter: " + method.toUpperCase() + " " + route);
  }
}
if (failures.length) {
  for (const failure of failures) console.error("FAIL " + failure);
  process.exitCode = 1;
} else {
  console.log("PASS OpenAPI JSON parse; " + operationIDs.size + " operations; " + Object.keys(schemas).length + " schemas; all local $refs resolve.");
}
