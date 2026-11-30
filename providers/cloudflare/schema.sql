-- Design-only schema sketch for one Durable Object per Circle.
-- Not applied by the current fail-closed scaffold.
-- V1 auth profile is defined in CDA-AP-001 / CDA-KL-001; this schema is design-only.
-- CDA-RT-001 fixes 90-day logical retention; backup/restore and Push token protection remain open.
-- Sequence strings are not lexically sortable unless a separate order key is used;
-- implementation MUST use exact numeric comparison / an order-preserving key, not raw text order.

CREATE TABLE IF NOT EXISTS circle_meta (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  circle_state TEXT NOT NULL CHECK (circle_state IN ('pending', 'active', 'closed')),
  circle_id TEXT NOT NULL UNIQUE,
  formation_id TEXT NOT NULL,
  formation_profile TEXT NOT NULL CHECK (formation_profile = 'cda-formation-v1'),
  provider_origin TEXT NOT NULL,
  creator_member_id TEXT NOT NULL,
  formation_issued_at INTEGER NOT NULL,
  formation_expires_at INTEGER NOT NULL CHECK (formation_expires_at - formation_issued_at = 86400),
  formation_outcome TEXT NOT NULL CHECK (formation_outcome IN ('pending','activated','aborted','expired')),
  formation_abort_member_id TEXT,
  formation_context_commitment TEXT NOT NULL,
  formation_descriptor_jcs BLOB NOT NULL,
  roster_commitment TEXT NOT NULL,
  head_sequence TEXT NOT NULL DEFAULT '0',
  retention_floor TEXT NOT NULL DEFAULT '1',
  created_at TEXT NOT NULL,
  closed_at INTEGER,
  final_head TEXT,
  last_retention_second INTEGER NOT NULL DEFAULT 0 CHECK (typeof(last_retention_second)='integer' AND last_retention_second BETWEEN 0 AND 9007199246964991),
  CHECK (
    (circle_state='closed' AND formation_outcome='activated'
     AND closed_at IS NOT NULL AND closed_at BETWEEN 0 AND 9007199254740991
     AND final_head IS NOT NULL AND final_head=head_sequence
     AND (final_head='0' OR (substr(final_head,1,1) BETWEEN '1' AND '9' AND final_head NOT GLOB '*[^0-9]*')))
    OR
    (NOT (circle_state='closed' AND formation_outcome='activated') AND closed_at IS NULL AND final_head IS NULL)
  ),
  CHECK ((circle_state = 'pending' AND formation_outcome = 'pending') OR (circle_state = 'active' AND formation_outcome = 'activated') OR (circle_state = 'closed' AND formation_outcome IN ('activated','aborted','expired')))
);

CREATE TABLE IF NOT EXISTS members (
  member_id TEXT PRIMARY KEY,
  initial_key_id TEXT NOT NULL,
  member_state TEXT NOT NULL CHECK (member_state IN ('pending', 'active', 'departed'))
);

-- One or more Circle-local Ed25519 authorization public keys per Member.
-- The corresponding private key is never stored by the Provider.
CREATE TABLE IF NOT EXISTS member_authorization_keys (
  member_id TEXT NOT NULL,
  key_id TEXT NOT NULL,
  algorithm TEXT NOT NULL CHECK (algorithm = 'ed25519'),
  public_key BLOB NOT NULL CHECK (length(public_key) = 32),
  key_state TEXT NOT NULL CHECK (key_state IN ('pending', 'active', 'retired', 'revoked', 'expired')),
  registered_at TEXT NOT NULL,
  activated_at TEXT,
  retired_at TEXT,
  PRIMARY KEY (member_id, key_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_authorization_key_per_member
  ON member_authorization_keys(member_id) WHERE key_state = 'active';

-- Initial confirmation is distinct from mutable key lifecycle.
CREATE TABLE IF NOT EXISTS formation_confirmations (
  member_id TEXT PRIMARY KEY,
  initial_key_id TEXT NOT NULL,
  formation_id TEXT NOT NULL,
  roster_commitment TEXT NOT NULL,
  confirmed_at INTEGER NOT NULL,
  FOREIGN KEY (member_id, initial_key_id) REFERENCES member_authorization_keys(member_id, key_id)
);

-- Implementation MUST serialize final confirmation/activation, abort and expiry.
-- Keep immutable formation metadata and initial public keys for the terminal
-- receipt window. CircleID non-reuse tombstones survive metadata cleanup.
CREATE TABLE IF NOT EXISTS formation_tombstone (
  circle_id TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS authorization_key_rotations (
  member_id TEXT NOT NULL,
  new_key_id TEXT NOT NULL,
  old_key_id TEXT NOT NULL,
  rotation_state TEXT NOT NULL CHECK (rotation_state IN ('pending', 'confirmed', 'expired', 'cancelled')),
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  confirmed_at TEXT,
  PRIMARY KEY (member_id, new_key_id),
  FOREIGN KEY (member_id, new_key_id) REFERENCES member_authorization_keys(member_id, key_id),
  FOREIGN KEY (member_id, old_key_id) REFERENCES member_authorization_keys(member_id, key_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_pending_authorization_key_rotation_per_member
  ON authorization_key_rotations(member_id) WHERE rotation_state = 'pending';

-- Ordinary Leave receipt: one per departed Member, exact authorizing key.
-- Immutable Circle closure metadata plus this row reconstructs the exact receipt.
-- Verification metadata is retained through the strict window; receipt rows may
-- be pruned later, but never restore access or allow CircleID reuse.
CREATE TABLE IF NOT EXISTS leave_receipts (
  member_id TEXT PRIMARY KEY,
  authorizing_key_id TEXT NOT NULL,
  departed_at INTEGER NOT NULL CHECK (departed_at BETWEEN 0 AND 9007199254654591),
  receipt_expires_at INTEGER NOT NULL CHECK (receipt_expires_at=departed_at+86400),
  FOREIGN KEY (member_id, authorizing_key_id) REFERENCES member_authorization_keys(member_id, key_id)
);

CREATE TABLE IF NOT EXISTS request_nonces (
  member_id TEXT NOT NULL,
  key_id TEXT NOT NULL,
  nonce TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  consumed_at TEXT NOT NULL,
  PRIMARY KEY (member_id, key_id, nonce),
  FOREIGN KEY (member_id, key_id) REFERENCES member_authorization_keys(member_id, key_id)
);

CREATE INDEX IF NOT EXISTS request_nonce_expiry ON request_nonces(expires_at);

CREATE TABLE IF NOT EXISTS messages (
  sequence TEXT PRIMARY KEY,
  sender_member_id TEXT NOT NULL,
  message_id TEXT NOT NULL,
  payload BLOB NOT NULL,
  payload_sha256 TEXT NOT NULL,
  -- Integer UTC acceptance second; wire uses canonical RFC 3339 UTC.
  stored_at INTEGER NOT NULL CHECK (typeof(stored_at)='integer' AND stored_at BETWEEN 0 AND 9007199246964991),
  UNIQUE (sender_member_id, message_id),
  FOREIGN KEY (sender_member_id) REFERENCES members(member_id)
);

CREATE INDEX IF NOT EXISTS message_retention_time ON messages(stored_at);

-- CDA-D03 candidate: no bootstrap mailbox, Welcome storage or recipient cursor.

CREATE TABLE IF NOT EXISTS push_subscriptions (
  subscription_id TEXT PRIMARY KEY,
  member_id TEXT NOT NULL,
  platform TEXT NOT NULL CHECK (platform IN ('apns', 'fcm')),
  token_protected BLOB NOT NULL,
  notification_mode TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (member_id, subscription_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id)
);

-- Structural backstops only; transactional policy and proof verification are
-- still required by CDA-CL-001. Retention may delete messages/advance floor.
CREATE TRIGGER IF NOT EXISTS terminal_circle_immutable
BEFORE UPDATE ON circle_meta
WHEN OLD.circle_state='closed' AND (
  NEW.circle_state IS NOT OLD.circle_state OR
  NEW.formation_outcome IS NOT OLD.formation_outcome OR
  NEW.head_sequence IS NOT OLD.head_sequence OR
  NEW.closed_at IS NOT OLD.closed_at OR NEW.final_head IS NOT OLD.final_head OR
  NEW.circle_id IS NOT OLD.circle_id OR NEW.formation_id IS NOT OLD.formation_id OR
  NEW.roster_commitment IS NOT OLD.roster_commitment OR
  NEW.formation_context_commitment IS NOT OLD.formation_context_commitment OR
  NEW.formation_descriptor_jcs IS NOT OLD.formation_descriptor_jcs
)
BEGIN
  SELECT RAISE(ABORT, 'terminal Circle facts are immutable');
END;

CREATE TRIGGER IF NOT EXISTS append_requires_active_circle
BEFORE INSERT ON messages
WHEN (SELECT circle_state FROM circle_meta WHERE singleton=1) IS NOT 'active'
BEGIN
  SELECT RAISE(ABORT, 'append requires active Circle');
END;

CREATE TRIGGER IF NOT EXISTS leave_receipt_immutable
BEFORE UPDATE ON leave_receipts
BEGIN
  SELECT RAISE(ABORT, 'leave receipt is immutable');
END;

-- CDA-RT-001 backstops. Atomic prefix planning, trusted time and safe retirement
-- remain transaction-policy obligations. These do not prove physical erasure.
CREATE TRIGGER IF NOT EXISTS retention_time_nonregression
BEFORE UPDATE OF last_retention_second ON circle_meta
WHEN NEW.last_retention_second < OLD.last_retention_second
BEGIN
  SELECT RAISE(ABORT, 'retention time must not regress');
END;
CREATE TRIGGER IF NOT EXISTS message_row_immutable
BEFORE UPDATE ON messages
BEGIN
  SELECT RAISE(ABORT, 'accepted message is immutable');
END;
CREATE TRIGGER IF NOT EXISTS retention_floor_nonregression
BEFORE UPDATE OF retention_floor ON circle_meta
WHEN length(NEW.retention_floor)<length(OLD.retention_floor)
  OR (length(NEW.retention_floor)=length(OLD.retention_floor) AND NEW.retention_floor<OLD.retention_floor)
BEGIN
  SELECT RAISE(ABORT, 'retention floor must not regress');
END;
CREATE TRIGGER IF NOT EXISTS nonreuse_tombstone_immutable
BEFORE UPDATE ON formation_tombstone
BEGIN
  SELECT RAISE(ABORT, 'non-reuse tombstone is immutable');
END;
CREATE TRIGGER IF NOT EXISTS nonreuse_tombstone_no_delete
BEFORE DELETE ON formation_tombstone
BEGIN
  SELECT RAISE(ABORT, 'non-reuse tombstone cannot be removed');
END;
