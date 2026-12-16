import type {ServiceOffer} from "./service-offer.mjs";
export const STORAGE_BATCH_ROWS: number;
export const STORAGE_QUERIES: Readonly<Record<"sameLength"|"longer"|"capacityPrefix"|"expiredMessage"|"expiredNonce"|"pruneNonce",string>>;
export interface ClockSample {
  now: number;
  trustworthy: boolean;
  executionQualified: boolean;
}
import type {RawIngress,VerificationResult} from "./http-auth.mjs";
export type ProofAdmission =
  | { kind: "admitted"; grant: object }
  | { kind: "denied"; status: number; code: string; retryAfter?: number };
export class DeliveryStore {
  constructor(storage: DurableObjectStorage, clock?: () => ClockSample, scope?: Readonly<{circleID:string;offer:ServiceOffer}>);
  initialize(): Promise<void>;
  openExisting(): Promise<void>;
  /** Private reservation-delivery binding only, never public dispatch. */
  commitReservedFirstProvision(ownedEnvelope: object): Promise<Record<string,unknown>>;
  /** Private qualified maintenance for committed custody only. */
  retireCommittedCircle(): Promise<Record<string,unknown>>;
  revokeExecution(): void;
  verifyRequest(raw: RawIngress): Promise<VerificationResult>;
  admitVerifiedRequest(token: object): Promise<ProofAdmission>;
  execute(grant: object): Promise<Response>;
  handleExistingRequest(raw: RawIngress): Promise<Response>;
}
