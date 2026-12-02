# Protocol artifacts

This directory contains provider-observable examples and conformance materials.

- PROVIDER-CONFORMANCE.md is the behavioral test catalogue.
- fixtures/ contains illustrative JSON examples for the draft.
- These fixtures are not cryptographic test vectors. Public key values, digests and IDs are placeholders; the Ed25519 public-key example is not a valid deployable key.
- `http-signature-request.json` is a valid, reproducible RFC 9421 Ed25519/RFC 9530 Content-Digest test vector using the public RFC 8032 test seed #1. The private seed is test-only and MUST NEVER be used in a deployed service.
- `scripts/validate-http-signature-vector.mjs` verifies the signature, digest and tampering cases using Node's built-in Ed25519 implementation.
- Sequence values are decimal strings.
- Opaque MLS payload examples use base64url only to represent bytes in JSON.
- Do not use fixture credentials or IDs in a deployed service.

## Formation candidate

The formation-contract vector is synthetic at the MLS boundary but contains real deterministic CDA commitments and Ed25519 HTTP signatures. The provisioning fixture is the structured JSON example of the matching wire body; serialize with JCS before sending. The older append-signature fixture is a primitive signature witness with illustrative legacy identifiers, not a valid CDA-FP-001 Circle request. Run the formation validator with npm run validate:formation. No test fixture may be used as a production credential or MLS group.

Run python3 scripts/validate-formation-sql.py for the in-memory SQLite design-schema witness (uniqueness, foreign keys, rollback and transaction commit). It is not a deployed provider or concurrent Durable Object qualification.

## Bootstrap exclusion candidate

The capability fixtures explicitly decline Welcome delivery. Run npm run validate:welcome-exclusion on Node 22 to check the API and fixture boundary and exercise the real fail-closed Worker handler against the old route with a tripwire environment. The SQLite formation witness also checks the exact design-table set. These are local scaffold/contract witnesses, not a deployed Worker, real MLS or a full provider conformance result.

## Closure candidate

CDA-CL-001 fixtures illustrate the original closure, a later self-departure and closed log snapshots. Run npm run validate:closure and python3 scripts/validate-closure-sql.py. The policy/signature and SQLite transaction witnesses are design qualification, not a deployed authenticated Provider or real MLS implementation.

## Retention candidate

Run npm run validate:retention and python3 scripts/validate-retention-sql.py. CDA-RT-001 fixtures and witnesses cover the exact 90-day cutoff, bounded MessageID admission, stale retry denial, prefix/cursor arithmetic and closed metadata retirement. The old RFC 9421 append fixture is a primitive signature witness with legacy IDs, not a valid CDA-RT-001 Append. The SQL witnesses are not physical erasure, backup, live alarm or real Provider qualification.

## Resource candidate

Run npm run validate:resources and python3 scripts/validate-resource-sql.py. The fixtures advertise the fixed profile and illustrative namespace ceilings only; design witnesses check exact limits, page selection, per-Member lanes, retry/daily/retained budgets, metadata caps and independent SQLite contention. The namespace reservation policy is modeled, not a deployed coordinator or storage/cost qualification.

## Push token protection candidate

Run npm run validate:push-protection and python3 scripts/validate-push-sql.py. The Web Crypto witness uses synthetic tokens and test-only roots; independent Node HKDF/AES-GCM verification, tampering, fixed-size padding, mock dispatch and SQLite generation/CAS/closure witnesses do not qualify real secret storage, production logging or APNs/FCM delivery. Never use fixture or test secrets in a deployment.

## Push modes candidate

Run npm run validate:push-modes. The four APNs/FCM payload fixtures cover the two modes, fixed one-hour expiry, app-wide collapse identifiers and privacy allowlist. The mapper and fixtures do not qualify actual APNs/FCM credentials, device permissions, background scheduling, native presentation or platform error classification.

## Unified conformance (OI-09)

See [conformance/README.md](conformance/README.md), the [machine-readable manifest](conformance/manifest.json) and CDA-CF-001. The design runner executes the previous Node and SQLite tests unchanged in meaning, plus harness self-tests, and emits structured results without marking normative Provider cases PASS. Portable HTTP probes are separately invoked for a named, explicitly authorized isolated endpoint.

## Circle MLS profile candidate (OI-10)

Run `npm run validate:mls-policy` for the synthetic client policy witness. The fixture binds exact authenticated_data bytes, candidate limits, and ordered state decisions; it does not create, decrypt or verify an MLSMessage. See CDA-MLS-001 and [MLS-ENGINE-QUALIFICATION.md](MLS-ENGINE-QUALIFICATION.md). Actual native client gates remain NOT_RUN.

## Backup and receipt boundary candidates

Run npm run validate:backup-policy, python3 scripts/validate-backup-sql.py and npm run validate:receipt-exclusion. These test a synthetic recovery admission policy, independent SQLite backup/rollback witnesses and the actual fail-closed scaffold route exclusions. No cloud PITR, live restore, production log/deletion or receipt behavior is qualified.

AC-01: message-page and rotation witness identifiers use canonical 128-bit base64url. The three rotation fixtures are state-model witness records with extra fields, not literal wire responses; append-receipt contains an illustrative digest placeholder. Primitive fixtures may intentionally use synthetic inputs. Full schema-valid examples and genuine end-to-end cryptographic vectors are separate gates.

AC-03: the legacy HTTP signature fixture tests the original RFC 9421 primitive encoding only (not the current assigned request grammar); the portable harness signs an atHead target and rejects its modification. Do not treat old draft fixtures or independent earlier storage submodels as complete AC-03 provider execution. See continuity and continuity-sql design suites.

AC-04: native target fixtures are synthetic and use message.fid (never send them); the token-envelope primitive fixture is not a native registration witness. Operational and native response models are design evidence only.

AC-05 wire-contract.json and review-evidence.md define exact status/body and independent review package boundaries. Review verifier is offline, accepts only independently pinned context; no synthetic/probe promotion or automatic certification.
