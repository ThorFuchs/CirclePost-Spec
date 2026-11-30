-- Design-only schema sketch for one Durable Object per Circle.
-- Not applied by the current fail-closed scaffold.
-- V1 auth profile is defined in CDA-AP-001 / CDA-KL-001; this schema is design-only.
-- Retention and Push token protection remain open.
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
  rotation_state TEXT NOT NULL CHECK (rotation_state IN ('pending', 'confirmed', 'expired')),
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  confirmed_at TEXT,
  PRIMARY KEY (member_id, new_key_id),
  FOREIGN KEY (member_id, new_key_id) REFERENCES member_authorization_keys(member_id, key_id),
  FOREIGN KEY (member_id, old_key_id) REFERENCES member_authorization_keys(member_id, key_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_pending_authorization_key_rotation_per_member
  ON authorization_key_rotations(member_id) WHERE rotation_state = 'pending';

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
  stored_at TEXT NOT NULL,
  UNIQUE (sender_member_id, message_id),
  FOREIGN KEY (sender_member_id) REFERENCES members(member_id)
);

CREATE TABLE IF NOT EXISTS welcomes (
  recipient_member_id TEXT NOT NULL,
  sequence TEXT NOT NULL,
  sender_member_id TEXT NOT NULL,
  welcome_id TEXT NOT NULL,
  payload BLOB NOT NULL,
  stored_at TEXT NOT NULL,
  UNIQUE (recipient_member_id, sequence),
  UNIQUE (recipient_member_id, welcome_id)
);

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
