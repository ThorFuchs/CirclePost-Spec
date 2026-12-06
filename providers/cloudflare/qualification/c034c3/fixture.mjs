// Fixed synthetic observation. NOT a signed CDA request and NEVER sent to
// a Circle. The body pin is deployment-owned and independently generated.
import {canonicalDNSOrigin} from "../../src/cloudflare-probe-gate.mjs";
export const PROBE_CIRCLE="AAECAwQFBgcICQoLDA0ODw";
export const PROBE_TARGET="/v1/circles/"+PROBE_CIRCLE+"/messages?atHead=0";
export const PROBE_PAYLOAD="AP8BgA==";
export function syntheticObservation(origin){
 if(!canonicalDNSOrigin(origin))throw Error("invalid synthetic origin");
 const authority=new URL(origin).host;
 // Use exact ordered occurrence strings, Latin-1 codepoints and OWS.
 // No real member/MLS/signature material, no positive provider authority.
 return {method:"POST",rawTarget:PROBE_TARGET,externalOrigin:origin,authority,httpVersion:"1.1",
  headerOccurrences:[["hOsT"," "+authority],["Content-Type"," application/octet-stream"],["Content-Length"," 4"],
   ["X-Probe-Exact","    x \t "],["x-probe-exact"," \u0080\u00ff"],["Forwarded"," host=not-authority.invalid;proto=http"]],
  body:PROBE_PAYLOAD,operation:"appendMessage"};
}
export function syntheticBytes(origin){return new TextEncoder().encode(JSON.stringify(syntheticObservation(origin)));}
