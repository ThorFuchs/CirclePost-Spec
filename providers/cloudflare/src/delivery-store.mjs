const SCHEMA_VERSION = "cda-draft20-i01-c02";
const MAX_UTC_SECOND = 253402300799;
const MAX_SEQUENCE = 18446744073709551614n;
const MAX_FLOOR = MAX_SEQUENCE + 1n;
const FIRST_ADMISSION_SECONDS = 86400;
const FUTURE_CREATED_SECONDS = 60;
const MAX_SIGNATURE_SECONDS = 300;
const MAX_PAGE_ROWS = 100;
const MAX_PAGE_BYTES = 524288;
const MESSAGE_ID = /^m1\.(0|[1-9][0-9]{0,11})\.([A-Za-z0-9_-]{21}[AQgw])$/;
const NONCE = /^[A-Za-z0-9_-]{21}[AQgw]$/;
const DECIMAL = /^(0|[1-9][0-9]*)$/;

const denied = (status, code, extra = {}) => ({ kind: "denied", status, code, ...extra });
const unavailable = () => denied(503, "cda.provider_unavailable");
const unauthorized = () => denied(401, "cda.authentication_failed");
const signatureExpired = () => denied(401, "cda.signature_expired");

function hex(bytes) {
  return Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
}
function base64url(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}
function asBytes(value) {
  if (value instanceof Uint8Array) return new Uint8Array(value);
  if (value instanceof ArrayBuffer) return new Uint8Array(value.slice(0));
  if (ArrayBuffer.isView(value)) return new Uint8Array(value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength));
  throw new Error("invalid SQLite BLOB");
}
function safeInteger(value, minimum = 0, maximum = Number.MAX_SAFE_INTEGER) {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw new Error("invalid safe integer");
  }
  return value;
}
function sequence(value, allowZero = true) {
  if (typeof value !== "string" || value.length > 20 || !DECIMAL.test(value)) throw new Error("invalid sequence");
  const parsed = BigInt(value);
  if (parsed > MAX_SEQUENCE || (!allowZero && parsed === 0n)) throw new Error("sequence outside protocol range");
  return parsed;
}
function floorSequence(value) {
  if (typeof value !== "string" || value.length > 20 || !DECIMAL.test(value)) throw new Error("invalid retention floor");
  const parsed = BigInt(value);
  if (parsed < 1n || parsed > MAX_FLOOR) throw new Error("retention floor outside protocol range");
  return parsed;
}
function messageIssuedAt(id) {
  const match = typeof id === "string" ? MESSAGE_ID.exec(id) : null;
  if (!match || match[0] !== id) throw new Error("invalid MessageID");
  const issued = Number(match[1]);
  safeInteger(issued, 0, MAX_UTC_SECOND - FIRST_ADMISSION_SECONDS);
  return issued;
}
function canonicalLimit(value) {
  if (value === undefined) return MAX_PAGE_ROWS;
  if (typeof value !== "string" || value.length > 4096 || !/^[1-9][0-9]*$/.test(value)) {
    throw new Error("invalid Fetch limit");
  }
  return value.length > 3 ? MAX_PAGE_ROWS : Math.min(Number(value), MAX_PAGE_ROWS);
}
function cloneOperation(input) {
  if (!input || typeof input !== "object") throw new Error("invalid operation binding");
  if (input.kind === "head") return Object.freeze({ kind: "head" });
  if (input.kind === "fetch") {
    sequence(input.after);
    return Object.freeze({ kind: "fetch", after: input.after, pageLimit: canonicalLimit(input.limit) });
  }
  if (input.kind === "append") {
    messageIssuedAt(input.messageID);
    sequence(input.atHead);
    if (!(input.payload instanceof Uint8Array) || input.payload.byteLength < 1 || input.payload.byteLength > 65536) {
      throw new Error("invalid Append payload");
    }
    return Object.freeze({
      kind: "append",
      messageID: input.messageID,
      atHead: input.atHead,
      payload: new Uint8Array(input.payload),
    });
  }
  throw new Error("unsupported operation binding");
}
function validProofTime(proof, now) {
  const created = proof.createdAt, expires = proof.expiresAt;
  if (!Number.isSafeInteger(created) || !Number.isSafeInteger(expires) ||
      created < 0 || expires < 0 || expires > MAX_UTC_SECOND ||
      created > now + FUTURE_CREATED_SECONDS ||
      created < now - MAX_SIGNATURE_SECONDS ||
      expires <= now || expires <= created ||
      expires - created > MAX_SIGNATURE_SECONDS ||
      expires - now > MAX_SIGNATURE_SECONDS) return false;
  return true;
}
function isoSecond(seconds) {
  return new Date(seconds * 1000).toISOString().replace(".000Z", "Z");
}
function bytesEqual(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

export class DeliveryStore {
  constructor(storage, clock = () => ({ now: 0, trustworthy: false, executionQualified: false })) {
    this.storage = storage;
    this.clock = clock;
    this.grants = new WeakMap();
    this.executionRevoked = false;
    this.initialized = false;
  }

  rows(query, ...bindings) {
    return this.storage.sql.exec(query, ...bindings).toArray();
  }

  one(query, ...bindings) {
    const result = this.rows(query, ...bindings);
    if (result.length !== 1) throw new Error("incoherent SQLite row cardinality");
    return result[0];
  }

  async initialize(schemaText) {
    if (this.initialized) return;
    if (typeof schemaText !== "string" || schemaText.length === 0) throw new Error("successor schema text is required");
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(schemaText)));
    const schemaHash = hex(digest);
    this.storage.transactionSync(() => {
      const tables = this.rows(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
      ).map(row => row.name);
      if (tables.length === 0) {
        this.storage.sql.exec(schemaText);
        this.storage.sql.exec(
          "INSERT INTO cda_schema_migrations(version, schema_sha256) VALUES (?, ?)",
          SCHEMA_VERSION, schemaHash
        );
      } else {
        if (!tables.includes("cda_schema_migrations")) throw new Error("unversioned or legacy Circle store");
        const versions = this.rows(
          "SELECT version, schema_sha256 AS schemaHash FROM cda_schema_migrations ORDER BY version"
        );
        if (versions.length !== 1 || versions[0].version !== SCHEMA_VERSION || versions[0].schemaHash !== schemaHash) {
          throw new Error("unsupported or drifted Circle schema; fail closed");
        }
        const required = [
          "circle_meta", "members", "member_resource_windows", "member_authorization_keys",
          "formation_confirmations", "formation_tombstone", "authorization_key_rotations",
          "leave_receipts", "request_nonces", "messages", "push_subscriptions",
        ];
        if (required.some(name => !tables.includes(name))) throw new Error("incomplete Circle schema; fail closed");
      }
    });
    this.initialized = true;
  }

  revokeExecution() {
    this.executionRevoked = true;
  }

  sampleClock(meta) {
    if (this.executionRevoked) return null;
    const sample = this.clock();
    if (!sample || sample.trustworthy !== true || sample.executionQualified !== true) {
      this.revokeExecution();
      return null;
    }
    try {
      const now = safeInteger(sample.now, 0, MAX_UTC_SECOND);
      if (meta && now < safeInteger(meta.lastRetentionSecond, 0, MAX_UTC_SECOND)) {
        this.revokeExecution();
        return null;
      }
      return now;
    } catch {
      this.revokeExecution();
      return null;
    }
  }

  readMeta() {
    const rows = this.rows("SELECT " +
      "circle_id AS circleID, circle_state AS circleState, provider_origin AS providerOrigin, " +
      "retention_seconds AS retentionSeconds, max_retained_messages AS maxRetainedMessages, " +
      "max_retained_payload_bytes AS maxRetainedPayloadBytes, " +
      "data_requests_per_member_per_minute AS dataRequestsPerMemberPerMinute, " +
      "control_requests_per_member_per_minute AS controlRequestsPerMemberPerMinute, " +
      "new_appends_per_member_per_day AS newAppendsPerMemberPerDay, " +
      "head_sequence AS headSequence, retention_floor AS retentionFloor, " +
      "closed_at AS closedAt, final_head AS finalHead, " +
      "retained_message_count AS retainedMessageCount, retained_payload_bytes AS retainedPayloadBytes, " +
      "last_retention_second AS lastRetentionSecond FROM circle_meta WHERE singleton=1");
    return rows.length === 1 ? rows[0] : null;
  }

  readMember(memberID, keyID) {
    const rows = this.rows("SELECT m.member_state AS memberState, k.key_state AS keyState " +
      "FROM members m JOIN member_authorization_keys k ON k.member_id=m.member_id " +
      "WHERE m.member_id=? AND k.key_id=?", memberID, keyID);
    return rows.length === 1 ? rows[0] : null;
  }

  authorized(meta, proof, operation, now) {
    if (!meta || meta.circleID !== proof.circleID) return unauthorized();
    if (!validProofTime(proof, now)) return signatureExpired();
    const member = this.readMember(proof.memberID, proof.keyID);
    if (!member || member.memberState !== "active" || member.keyState !== "active") {
      return denied(403, "cda.authorization_key_inactive");
    }
    if (meta.circleState !== "active" && meta.circleState !== "closed") return denied(403, "cda.member_not_authorized");
    if (meta.circleState === "closed") {
      const cutoff = safeInteger(meta.closedAt, 0, MAX_UTC_SECOND) + safeInteger(meta.retentionSeconds, 86461, 7776000);
      if (now >= cutoff) return denied(404, "cda.resource_not_found");
      if (operation.kind === "append") return denied(410, "cda.circle_closed");
    }
    if (operation.kind === "append" && meta.circleState !== "active") return denied(410, "cda.circle_closed");
    return null;
  }

  admitVerifiedProof(proofInput, operationInput) {
    if (!this.initialized || this.executionRevoked) return unavailable();
    if (!proofInput || proofInput.verified !== true ||
        typeof proofInput.circleID !== "string" || typeof proofInput.memberID !== "string" ||
        typeof proofInput.keyID !== "string" || typeof proofInput.nonce !== "string" ||
        !NONCE.test(proofInput.nonce)) return unauthorized();
    let operation;
    try {
      operation = cloneOperation(operationInput);
    } catch {
      return denied(400, "cda.invalid_request");
    }
    const proof = Object.freeze({
      verified: true,
      circleID: proofInput.circleID,
      memberID: proofInput.memberID,
      keyID: proofInput.keyID,
      nonce: proofInput.nonce,
      createdAt: proofInput.createdAt,
      expiresAt: proofInput.expiresAt,
    });

    const decision = this.storage.transactionSync(() => {
      const meta = this.readMeta();
      const now = this.sampleClock(meta);
      if (now === null) return unavailable();
      const denial = this.authorized(meta, proof, operation, now);
      if (denial) return denial;

      const windowRows = this.rows("SELECT minute_bucket AS minuteBucket, data_count AS dataCount, " +
        "control_count AS controlCount FROM member_resource_windows WHERE member_id=?", proof.memberID);
      if (windowRows.length !== 1) return unavailable();
      const window = windowRows[0];
      const minute = Math.floor(now / 60);
      if (!Number.isSafeInteger(window.minuteBucket) || window.minuteBucket > minute ||
          !Number.isSafeInteger(window.dataCount) || !Number.isSafeInteger(window.controlCount) ||
          window.dataCount < 0 || window.controlCount < 0) {
        this.revokeExecution();
        return unavailable();
      }

      // Only a verified, time-valid proof reaches replay pruning or quota state.
      this.storage.sql.exec("DELETE FROM request_nonces WHERE CAST(expires_at AS INTEGER) <= ?", now);
      if (this.rows("SELECT 1 AS found FROM request_nonces WHERE member_id=? AND key_id=? AND nonce=?",
        proof.memberID, proof.keyID, proof.nonce).length) return denied(401, "cda.nonce_replayed");

      const dataCount = window.minuteBucket === minute ? window.dataCount : 0;
      const limit = safeInteger(meta.dataRequestsPerMemberPerMinute, 1);
      if (dataCount >= limit) return denied(429, "cda.rate_limited", { retryAfter: 60 - (now % 60) });

      this.storage.sql.exec(
        "INSERT INTO request_nonces(member_id,key_id,nonce,expires_at,consumed_at) VALUES (?,?,?,?,?)",
        proof.memberID, proof.keyID, proof.nonce, String(proof.expiresAt), String(now)
      );
      this.storage.sql.exec(
        "UPDATE member_resource_windows SET minute_bucket=?, data_count=?, control_count=? WHERE member_id=?",
        minute, dataCount + 1, window.minuteBucket === minute ? window.controlCount : 0, proof.memberID
      );
      return { kind: "admitted" };
    });

    if (decision.kind !== "admitted") return decision;
    const grant = Object.freeze({});
    this.grants.set(grant, { proof, operation });
    return { kind: "admitted", grant };
  }

  takeGrant(grant, expectedKind) {
    if (!grant || typeof grant !== "object" || this.executionRevoked) return null;
    const record = this.grants.get(grant);
    if (!record) return null;
    this.grants.delete(grant);
    if (record.operation.kind !== expectedKind) return null;
    return record;
  }

  assertAccounting(meta) {
    const head = sequence(meta.headSequence);
    const floor = floorSequence(meta.retentionFloor);
    if (floor > head + 1n) throw new Error("incoherent retained suffix");
    const stats = this.rows("SELECT COUNT(*) AS rowCount, COALESCE(SUM(length(payload)),0) AS payloadBytes, " +
      "MAX(stored_at) AS latestStoredAt FROM messages")[0];
    const count = safeInteger(stats.rowCount, 0);
    const bytes = safeInteger(stats.payloadBytes, 0);
    if (count !== safeInteger(meta.retainedMessageCount, 0, meta.maxRetainedMessages) ||
        bytes !== safeInteger(meta.retainedPayloadBytes, 0, meta.maxRetainedPayloadBytes) ||
        BigInt(count) !== head - floor + 1n ||
        (stats.latestStoredAt !== null && safeInteger(stats.latestStoredAt, 0) > meta.lastRetentionSecond)) {
      throw new Error("incoherent retained accounting");
    }
    return { head, floor, count, bytes };
  }

  refreshRetention(meta, now) {
    const before = this.assertAccounting(meta);
    const cutoff = now - meta.retentionSeconds;
    const expired = cutoff < 0 ? [] : this.rows(
      "SELECT sequence, stored_at AS storedAt FROM messages WHERE stored_at <= ? " +
      "ORDER BY length(sequence), sequence", cutoff
    );
    if (expired.length) {
      let expected = before.floor;
      let previousStoredAt = -1;
      for (const row of expired) {
        if (sequence(row.sequence, false) !== expected) throw new Error("expired rows are not a contiguous prefix");
        const storedAt = safeInteger(row.storedAt, 0, MAX_UTC_SECOND - meta.retentionSeconds);
        if (storedAt < previousStoredAt || storedAt > cutoff) throw new Error("expired timestamp order is invalid");
        previousStoredAt = storedAt;
        expected++;
      }
      this.storage.sql.exec("DELETE FROM messages WHERE stored_at <= ?", cutoff);
      if (expected > MAX_FLOOR) throw new Error("retention floor overflow");
      this.storage.sql.exec(
        "UPDATE circle_meta SET retention_floor=?, last_retention_second=? WHERE singleton=1",
        expected.toString(), now
      );
    } else {
      this.storage.sql.exec("UPDATE circle_meta SET last_retention_second=? WHERE singleton=1", now);
    }
    const refreshed = this.readMeta();
    this.assertAccounting(refreshed);
    return refreshed;
  }

  currentOperation(record, operationKind) {
    const meta = this.readMeta();
    const now = this.sampleClock(meta);
    if (now === null) return { denial: unavailable() };
    const denial = this.authorized(meta, record.proof, record.operation, now);
    if (denial) return { denial };
    if (record.operation.kind !== operationKind) return { denial: unauthorized() };
    return { meta, now };
  }

  head(grant) {
    const record = this.takeGrant(grant, "head");
    if (!record) return unauthorized();
    return this.storage.transactionSync(() => {
      const current = this.currentOperation(record, "head");
      if (current.denial) return current.denial;
      const meta = this.refreshRetention(current.meta, current.now);
      const result = {
        kind: "head", status: 200, circleID: meta.circleID, state: meta.circleState,
        head: meta.circleState === "closed" ? meta.finalHead : meta.headSequence,
        retentionFloor: meta.retentionFloor, minimumRetentionSeconds: meta.retentionSeconds,
      };
      if (meta.circleState === "closed") result.closedAt = meta.closedAt;
      return result;
    });
  }

  fetch(grant) {
    const record = this.takeGrant(grant, "fetch");
    if (!record) return unauthorized();
    return this.storage.transactionSync(() => {
      const current = this.currentOperation(record, "fetch");
      if (current.denial) return current.denial;
      const meta = this.refreshRetention(current.meta, current.now);
      const head = sequence(meta.circleState === "closed" ? meta.finalHead : meta.headSequence);
      const floor = floorSequence(meta.retentionFloor);
      const after = sequence(record.operation.after);
      if (after > head) return denied(400, "cda.cursor_ahead");
      if (after + 1n < floor) return denied(410, "cda.cursor_expired", {
        requestedCursor: record.operation.after, retentionFloor: meta.retentionFloor, head: head.toString(),
      });

      const rows = this.rows(
        "SELECT sequence, sender_member_id AS senderMemberID, message_id AS messageID, payload, " +
        "stored_at AS storedAt FROM messages " +
        "WHERE length(sequence)>? OR (length(sequence)=? AND sequence>?) " +
        "ORDER BY length(sequence), sequence LIMIT ?",
        record.operation.after.length, record.operation.after.length,
        record.operation.after, record.operation.pageLimit
      );
      const messages = [];
      let bytes = 0;
      let expected = after + 1n;
      for (const row of rows) {
        const seq = sequence(row.sequence, false);
        if (seq !== expected) throw new Error("noncontiguous Fetch snapshot");
        const payload = asBytes(row.payload);
        if (messages.length >= record.operation.pageLimit || bytes + payload.byteLength > MAX_PAGE_BYTES) break;
        messages.push({
          sequence: row.sequence, senderMemberID: row.senderMemberID, messageID: row.messageID,
          payload, storedAt: safeInteger(row.storedAt, 0, MAX_UTC_SECOND),
        });
        bytes += payload.byteLength;
        expected++;
      }
      const nextCursor = messages.length ? messages[messages.length - 1].sequence : record.operation.after;
      const more = this.rows(
        "SELECT sequence FROM messages WHERE length(sequence)>? OR (length(sequence)=? AND sequence>?) " +
        "ORDER BY length(sequence), sequence LIMIT 1",
        nextCursor.length, nextCursor.length, nextCursor
      );
      if (more.length && sequence(more[0].sequence, false) !== sequence(nextCursor) + 1n) {
        throw new Error("noncontiguous Fetch continuation");
      }
      const result = {
        kind: "fetch", status: 200, circleID: meta.circleID, stateAtRead: meta.circleState,
        headAtRead: meta.circleState === "closed" ? meta.finalHead : meta.headSequence,
        retentionFloor: meta.retentionFloor, messages, nextCursor, hasMore: more.length > 0,
      };
      if (meta.circleState === "closed") result.closedAt = meta.closedAt;
      return result;
    });
  }

  capacityDelay(meta, now, payloadBytes) {
    const rows = this.rows(
      "SELECT stored_at AS storedAt, length(payload) AS payloadBytes FROM messages " +
      "ORDER BY length(sequence), sequence"
    );
    let freedRows = 0;
    let freedBytes = 0n;
    let delay = 0;
    const totalRows = BigInt(meta.retainedMessageCount);
    const totalBytes = BigInt(meta.retainedPayloadBytes);
    const rowLimit = BigInt(meta.maxRetainedMessages);
    const byteLimit = BigInt(meta.maxRetainedPayloadBytes);
    const incoming = BigInt(payloadBytes);
    while (totalRows - BigInt(freedRows) + 1n > rowLimit ||
           totalBytes - freedBytes + incoming > byteLimit) {
      const row = rows[freedRows++];
      if (!row) throw new Error("capacity accounting cannot be satisfied");
      freedBytes += BigInt(safeInteger(row.payloadBytes, 1, 65536));
      const expiry = safeInteger(row.storedAt, 0, MAX_UTC_SECOND - meta.retentionSeconds) + meta.retentionSeconds;
      delay = expiry - now;
      if (delay <= 0) throw new Error("expired capacity row was not purged");
    }
    return delay;
  }

  async append(grant) {
    const record = this.takeGrant(grant, "append");
    if (!record) return unauthorized();
    const payload = record.operation.payload;
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", payload));
    const digestValue = base64url(digest);
    return this.storage.transactionSync(() => {
      const current = this.currentOperation(record, "append");
      if (current.denial) return current.denial;
      const meta = this.refreshRetention(current.meta, current.now);
      const now = current.now;
      if (now > MAX_UTC_SECOND - meta.retentionSeconds) return unavailable();

      const existing = this.rows(
        "SELECT sequence, payload, payload_sha256 AS payloadDigest, stored_at AS storedAt " +
        "FROM messages WHERE sender_member_id=? AND message_id=?",
        record.proof.memberID, record.operation.messageID
      );
      if (existing.length > 1) throw new Error("duplicate retained MessageID index");
      if (existing.length === 1) {
        const row = existing[0];
        const samePayload = bytesEqual(asBytes(row.payload), payload);
        const samePredecessor = BigInt(record.operation.atHead) === sequence(row.sequence, false) - 1n;
        if (!samePayload || !samePredecessor) return denied(409, "cda.message_id_conflict");
        return {
          kind: "append-retry", status: 200, messageID: record.operation.messageID,
          sequence: row.sequence, payloadDigest: { algorithm: "sha-256", value: row.payloadDigest },
          storedAt: isoSecond(safeInteger(row.storedAt, 0, MAX_UTC_SECOND)),
        };
      }

      let issuedAt;
      try { issuedAt = messageIssuedAt(record.operation.messageID); }
      catch { return denied(400, "cda.invalid_request"); }
      if (issuedAt > now + FUTURE_CREATED_SECONDS) return denied(400, "cda.invalid_request");
      if (now >= issuedAt + FIRST_ADMISSION_SECONDS) return denied(410, "cda.message_id_expired");

      const head = sequence(meta.headSequence);
      const predecessor = sequence(record.operation.atHead);
      if (predecessor < head) return denied(409, "cda.head_changed");
      if (predecessor > head) return denied(400, "cda.invalid_request");
      if (head >= MAX_SEQUENCE) return unavailable();

      const usage = this.one(
        "SELECT day_bucket AS dayBucket, new_appends AS newAppends " +
        "FROM member_resource_windows WHERE member_id=?",
        record.proof.memberID
      );
      const day = Math.floor(now / 86400);
      if (!Number.isSafeInteger(usage.dayBucket) || usage.dayBucket > day ||
          !Number.isSafeInteger(usage.newAppends) || usage.newAppends < 0) {
        this.revokeExecution();
        return unavailable();
      }
      const dailyUsed = usage.dayBucket === day ? usage.newAppends : 0;
      const dailyDelay = dailyUsed >= meta.newAppendsPerMemberPerDay ? 86400 - (now % 86400) : 0;
      const storageDelay = this.capacityDelay(meta, now, payload.byteLength);
      if (dailyDelay || storageDelay) {
        if (storageDelay) return denied(429, "cda.circle_capacity", { retryAfter: Math.max(storageDelay, dailyDelay) });
        return denied(429, "cda.rate_limited", { retryAfter: dailyDelay });
      }

      const next = (head + 1n).toString();
      this.storage.sql.exec(
        "UPDATE member_resource_windows SET day_bucket=?, new_appends=? WHERE member_id=?",
        day, dailyUsed + 1, record.proof.memberID
      );
      this.storage.sql.exec(
        "INSERT INTO messages(sequence,sender_member_id,message_id,payload,payload_sha256,stored_at) VALUES (?,?,?,?,?,?)",
        next, record.proof.memberID, record.operation.messageID, payload, digestValue, now
      );
      this.storage.sql.exec("UPDATE circle_meta SET head_sequence=? WHERE singleton=1", next);
      const updated = this.readMeta();
      this.assertAccounting(updated);
      return {
        kind: "append", status: 201, messageID: record.operation.messageID, sequence: next,
        payloadDigest: { algorithm: "sha-256", value: digestValue }, storedAt: isoSecond(now),
      };
    });
  }
}
