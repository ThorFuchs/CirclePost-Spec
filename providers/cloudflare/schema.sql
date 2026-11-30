-- Design-only schema sketch for one Durable Object per Circle.
-- Not applied by the current fail-closed scaffold.
-- Key IDs, key rotation, retention and Push token protection remain open.
-- Sequence strings are not lexically sortable unless a separate order key is used;
-- implementation MUST use exact numeric comparison / an order-preserving key, not raw text order.

CREATE TABLE IF NOT EXISTS circle_meta (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  circle_state TEXT NOT NULL CHECK (circle_state IN ('pending', 'active', 'closed')),
  roster_commitment TEXT NOT NULL,
  head_sequence TEXT NOT NULL DEFAULT '0',
  retention_floor TEXT NOT NULL DEFAULT '1',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS members (
  member_id TEXT PRIMARY KEY,
  activation_commitment TEXT,
  member_state TEXT NOT NULL CHECK (member_state IN ('pending', 'active', 'departed'))
);

-- One or more Circle-local Ed25519 authorization public keys per Member.
-- The corresponding private key is never stored by the Provider.
CREATE TABLE IF NOT EXISTS member_authorization_keys (
  member_id TEXT NOT NULL,
  key_id TEXT NOT NULL,
  algorithm TEXT NOT NULL CHECK (algorithm = 'ed25519'),
  public_key BLOB NOT NULL CHECK (length(public_key) = 32),
  key_state TEXT NOT NULL CHECK (key_state IN ('active', 'retired', 'revoked')),
  registered_at TEXT NOT NULL,
  PRIMARY KEY (member_id, key_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id)
);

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
