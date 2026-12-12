"""Design-schema witnesses only; not a Worker or production transaction test."""
import base64
import json
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parent.parent
# CDA-E04: the provision body carries no CircleID; the Provider generates it. Synthetic provider-assigned value.
PROVIDER_CIRCLE_ID = 'AAECAwQFBgcICQoLDA0ODw'
p = json.loads((root / 'test-vectors/fixtures/circle-provision-provider-regression.json').read_text())
db = sqlite3.connect(':memory:')
db.execute('PRAGMA foreign_keys=ON')
db.executescript((root / 'conformance/model/schema.sql').read_text())
tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
assert tables == {'circle_meta', 'members', 'member_authorization_keys', 'formation_confirmations', 'authorization_key_rotations', 'request_nonces', 'messages', 'push_subscriptions', 'leave_receipts', 'member_resource_windows'}, tables
assert db.execute("SELECT name FROM sqlite_master WHERE lower(name) LIKE '%welcome%'").fetchall() == []
assert 'formation_tombstone' not in tables  # CDA-E04: no CircleID tombstone
print('PASS CDA-D03: exact design table inventory; no Welcome storage/index; no CircleID tombstone (CDA-E04).')
assert 'circleID' not in p
d = {k: v for k, v in p.items() if k not in ('rosterCommitment', 'formationContextCommitment')}
with db:
    db.execute('''INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
                  VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)''',
               (PROVIDER_CIRCLE_ID, p['formationID'], p['formationProfile'], p['deliveryOrigin'], p['creatorMemberID'], p['issuedAt'], p['expiresAt'], p['formationContextCommitment'], json.dumps(d, sort_keys=True, separators=(',', ':')).encode(), p['rosterCommitment'], str(p['issuedAt'])))
    for member in p['roster']:
        m, k = member['memberID'], member['authorizationKey']
        db.execute("INSERT INTO members VALUES (?,?,'pending')", (m, k['keyID']))
        db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)", (m, k['keyID'], base64.urlsafe_b64decode(k['publicKey'] + '='), str(p['issuedAt'])))

def rejected(sql, params=()):
    try:
        with db:
            db.execute(sql, params)
    except sqlite3.IntegrityError:
        return
    raise AssertionError('Expected constraint rejection: ' + sql)

def confirm(member):
    db.execute('INSERT INTO formation_confirmations VALUES (?,?,?,?,?)', (member['memberID'], member['authorizationKey']['keyID'], p['formationID'], p['rosterCommitment'], p['issuedAt']+120))

def state():
    return db.execute('SELECT circle_state,formation_outcome FROM circle_meta').fetchone()

with db:
    confirm(p['roster'][0])
rejected('INSERT INTO formation_confirmations SELECT * FROM formation_confirmations')
rejected('INSERT INTO formation_confirmations VALUES (?,?,?,?,?)', ('unknown', 'unknown', p['formationID'], p['rosterCommitment'], p['issuedAt']+120))
rejected("UPDATE circle_meta SET circle_state='active'")
# One Circle per store: neither a second descriptor for the same formation nor
# a second Provider-assigned CircleID can be inserted next to the existing row.
rejected("INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at) SELECT 1,'pending','AQIDBAUGBwgJCgsMDQ4PEA',formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,'pending',formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at FROM circle_meta")
assert state() == ('pending', 'pending')
try:
    with db:
        for member in p['roster'][1:]:
            confirm(member)
        db.execute("UPDATE member_authorization_keys SET key_state='active'")
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated'")
        raise RuntimeError('simulated rollback')
except RuntimeError:
    pass
assert state() == ('pending', 'pending')
assert db.execute('SELECT count(*) FROM formation_confirmations').fetchone() == (1,)
assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE key_state='active'").fetchone() == (0,)
with db:
    for member in p['roster'][1:]:
        confirm(member)
    assert db.execute('SELECT count(*) FROM formation_confirmations').fetchone() == (len(p['roster']),)
    db.execute("UPDATE member_authorization_keys SET key_state='active'")
    db.execute("UPDATE members SET member_state='active'")
    db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated'")
assert state() == ('active', 'activated')
assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE key_state='active'").fetchone() == (len(p['roster']),)
rejected("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) SELECT member_id,'replacement',algorithm,public_key,'active',registered_at FROM member_authorization_keys LIMIT 1")
assert db.execute('PRAGMA foreign_key_check').fetchall() == []
print('PASS SQLite design schema: confirmation uniqueness/FK, state check, single Circle row per store (no tombstone), final transaction rollback/commit, one active key. Provider races NOT_RUN.')
