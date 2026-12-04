/**
 * I01-C01 internal selected service offer. No wire discovery, proof admission,
 * qualified clock, deployment admission, or provider advertisement.
 * Use one canonical origin offer; first provision binds all values in the
 * existing Circle metadata row. Never fill missing configuration with defaults.
 */
const MAX = Number.MAX_SAFE_INTEGER;
export const MAX_UTC_SECOND = 253402300799;
export const OFFER_FIELDS = Object.freeze([
  "origin", "retentionSeconds", "maxRetainedMessages", "maxRetainedPayloadBytes",
  "dataRequestsPerMemberPerMinute", "controlRequestsPerMemberPerMinute",
  "newAppendsPerMemberPerDay", "maxLiveCircles", "maxLifetimeCircleIDs"
] as const);
export type ServiceOffer = Readonly<{
  origin: string;
  retentionSeconds: number;
  maxRetainedMessages: number;
  maxRetainedPayloadBytes: number;
  dataRequestsPerMemberPerMinute: number;
  controlRequestsPerMemberPerMinute: number;
  newAppendsPerMemberPerDay: number;
  maxLiveCircles: number;
  maxLifetimeCircleIDs: number;
}>;
export const OFFER_COLUMNS = Object.freeze([
  "provider_origin", "retention_seconds", "max_retained_messages", "max_retained_payload_bytes",
  "data_requests_per_member_per_minute", "control_requests_per_member_per_minute",
  "new_appends_per_member_per_day", "max_live_circles", "max_lifetime_circle_ids"
] as const);
export const SELECT_CIRCLE_OFFER =
  "SELECT " + OFFER_COLUMNS.map((column,i)=>column+" AS "+OFFER_FIELDS[i]).join(", ") +
  " FROM circle_meta WHERE singleton=1";

function integer(v:unknown, lo:number, hi=MAX):number {
  if(typeof v!=="number"||!Number.isSafeInteger(v)||v<lo||v>hi)throw Error("invalid offer integer");
  return v;
}
function canonicalOrigin(v:unknown):string {
  if(typeof v!=="string"||v.length>512)throw Error("invalid offer origin");
  const parsed=new URL(v);
  if(parsed.protocol!=="https:"||parsed.origin!==v)throw Error("invalid offer origin");
  return v;
}
export function validateServiceOffer(input:unknown):ServiceOffer {
  if(input===null||typeof input!=="object"||Array.isArray(input))throw Error("invalid offer");
  const fields=Reflect.ownKeys(input);
  if(fields.length!==OFFER_FIELDS.length||!OFFER_FIELDS.every(k=>Object.hasOwn(input,k)))throw Error("invalid offer fields");
  const raw=input as Record<string,unknown>;
  const offer:ServiceOffer=Object.freeze({
    origin:canonicalOrigin(raw.origin),
    retentionSeconds:integer(raw.retentionSeconds,86461,7776000),
    maxRetainedMessages:integer(raw.maxRetainedMessages,1),
    maxRetainedPayloadBytes:integer(raw.maxRetainedPayloadBytes,65536),
    dataRequestsPerMemberPerMinute:integer(raw.dataRequestsPerMemberPerMinute,1),
    controlRequestsPerMemberPerMinute:integer(raw.controlRequestsPerMemberPerMinute,1),
    newAppendsPerMemberPerDay:integer(raw.newAppendsPerMemberPerDay,1),
    maxLiveCircles:integer(raw.maxLiveCircles,1),
    maxLifetimeCircleIDs:integer(raw.maxLifetimeCircleIDs,1),
  });
  const d=BigInt(offer.dataRequestsPerMemberPerMinute),c=BigInt(offer.controlRequestsPerMemberPerMinute);
  if(48n*(d+c)>BigInt(MAX)||8n*BigInt(offer.newAppendsPerMemberPerDay)>BigInt(MAX)||
      offer.maxLiveCircles>offer.maxLifetimeCircleIDs)throw Error("invalid derived offer bound");
  return offer;
}
export function derivedOfferBounds(input:unknown) {
  const o=validateServiceOffer(input);
  return Object.freeze({
    liveNonces:Number(48n*(BigInt(o.dataRequestsPerMemberPerMinute)+BigInt(o.controlRequestsPerMemberPerMinute))),
    newAppendsPerCirclePerDay:Number(8n*BigInt(o.newAppendsPerMemberPerDay))
  });
}
export function offerBindings(input:unknown):readonly (string|number)[] {
  const o=validateServiceOffer(input);
  return Object.freeze(OFFER_FIELDS.map(k=>o[k]));
}
/** Caller must read these rows from the CURRENT serialized Circle transaction.
 * Missing, malformed or incompatible persisted facts are NOT a new offer.
 */
export function requirePinnedOffer(expected:unknown, rows:readonly unknown[]):ServiceOffer {
  const configured=validateServiceOffer(expected);
  if(rows.length!==1)throw Error("missing or ambiguous pinned offer");
  const pinned=validateServiceOffer(rows[0]);
  if(!OFFER_FIELDS.every(k=>configured[k]===pinned[k]))throw Error("incompatible pinned offer");
  return pinned;
}
export function retentionDeadline(storedAt:number, input:unknown):number {
  const o=validateServiceOffer(input);
  return integer(storedAt,0,MAX_UTC_SECOND-o.retentionSeconds)+o.retentionSeconds;
}
