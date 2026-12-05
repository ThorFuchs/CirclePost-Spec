import type {ServiceOffer} from "./service-offer.mjs";
export const STORAGE_BATCH_ROWS: number;
export const STORAGE_QUERIES: Readonly<Record<"sameLength"|"longer"|"capacityPrefix"|"expiredMessage"|"expiredNonce"|"pruneNonce",string>>;
export interface ClockSample {
  now: number;
  trustworthy: boolean;
  executionQualified: boolean;
}
export interface VerifiedProof {
  verified: true;
  circleID: string;
  origin: string;
  memberID: string;
  keyID: string;
  nonce: string;
  createdAt: number;
  expiresAt: number;
}
export type OperationBinding =
  | { kind: "head" }
  | { kind: "fetch"; after: string; limit?: string }
  | { kind: "append"; messageID: string; atHead: string; payload: Uint8Array };
export type ProofAdmission =
  | { kind: "admitted"; grant: object }
  | { kind: "denied"; status: number; code: string; retryAfter?: number };
export class DeliveryStore {
  constructor(storage: DurableObjectStorage, clock?: () => ClockSample, scope?: Readonly<{circleID:string;offer:ServiceOffer}>);
  initialize(): Promise<void>;
  revokeExecution(): void;
  admitVerifiedProof(proof: VerifiedProof, operation: OperationBinding): ProofAdmission;
  head(grant: object): Record<string, unknown>;
  fetch(grant: object): Record<string, unknown>;
  append(grant: object): Promise<Record<string, unknown>>;
}
