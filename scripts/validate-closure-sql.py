"""CDA-CL-001 independent SQLite design witness; NOT a Worker or production auth implementation."""
import base64
import concurrent.futures
import contextlib
import json
from pathlib import Path
import sqlite3
import tempfile
import threading

ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "protocol/fixtures/circle-provision-provider-regression.json").read_text())
# CDA-E04: the provision body carries no CircleID; the Provider generates it. Synthetic provider-assigned value.
PROVIDER_CIRCLE_ID="AAECAwQFBgcICQoLDA0ODw"
assert "circleID" not in P and PROVIDER_CIRCLE_ID!=P["formationID"]
SCHEMA = (ROOT / "providers/cloudflare/schema.sql").read_text()
MEMBERS = [r["memberID"] for r in P["roster"]]
KEYS = [r["authorizationKey"]["keyID"] for r in P["roster"]]
NOW = P["issuedAt"] + 300
BIG = 9007199254740992
TABLES = ["circle_meta", "members", "member_authorization_keys", "authorization_key_rotations", "push_subscriptions", "messages", "leave_receipts", "formation_confirmations"]
def ident(n):
    return base64.urlsafe_b64encode(bytes([n])*16).decode().rstrip("=")
PENDING = [ident(150), ident(151), ident(152)]
OLD, EXPIRED = ident(153), ident(154)
def connect(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None, timeout=10)
    db.execute("PRAGMA foreign_keys=ON")
    return db
@contextlib.contextmanager
def tx(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.rollback()
        raise
    else:
        db.commit()
def meta(db):
    return db.execute("SELECT circle_state,formation_outcome,head_sequence,retention_floor,closed_at,final_head FROM circle_meta").fetchone()
def key_state(db,m,k):
    row=db.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(m,k)).fetchone()
    return row[0] if row else None
def member_state(db,m):
    row=db.execute("SELECT member_state FROM members WHERE member_id=?",(m,)).fetchone()
    return row[0] if row else None
def current(db,m,k):
    return member_state(db,m)=="active" and key_state(db,m,k)=="active"
def addkey(db,m,k,state,public):
    db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,?,?)",(m,k,public,state,str(NOW-60)))
def seed(db,empty=False):
    db.executescript(SCHEMA)
    d={k:v for k,v in P.items() if k not in ("rosterCommitment","formationContextCommitment")}
    with tx(db):
        db.execute("""INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
                      VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)""",
                   (PROVIDER_CIRCLE_ID,P["formationID"],P["formationProfile"],P["providerOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
        for i,r in enumerate(P["roster"]):
            m,k=MEMBERS[i],KEYS[i]
            db.execute("INSERT INTO members VALUES (?,?,'pending')",(m,k))
            addkey(db,m,k,"pending",base64.urlsafe_b64decode(r["authorizationKey"]["publicKey"]+"="))
            db.execute("INSERT INTO formation_confirmations VALUES (?,?,?,?,?)",(m,k,P["formationID"],P["rosterCommitment"],NOW-60))
        db.execute("UPDATE members SET member_state='active'")
        db.execute("UPDATE member_authorization_keys SET key_state='active'")
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated'")
        for i,m in enumerate(MEMBERS):
            addkey(db,m,PENDING[i],"pending",bytes([i+70])*32)
            db.execute("INSERT INTO authorization_key_rotations(member_id,new_key_id,old_key_id,rotation_state,created_at,expires_at) VALUES (?,?,?,'pending',?,?)",(m,PENDING[i],KEYS[i],str(NOW-30),str(NOW+3570)))
            db.execute("INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,1,?)",(ident(100+i),m,b"\x01"+bytes(4158),str(NOW-30),ident(110+i),ident(120)))
        addkey(db,MEMBERS[0],OLD,"retired",bytes([91])*32)
        addkey(db,MEMBERS[0],EXPIRED,"expired",bytes([92])*32)
        db.execute("INSERT INTO authorization_key_rotations(member_id,new_key_id,old_key_id,rotation_state,created_at,expires_at,confirmed_at) VALUES (?,?,?,'confirmed',?,?,?)",(MEMBERS[0],KEYS[0],OLD,str(NOW-7200),str(NOW-3600),str(NOW-7100)))
        db.execute("INSERT INTO authorization_key_rotations(member_id,new_key_id,old_key_id,rotation_state,created_at,expires_at) VALUES (?,?,?,'expired',?,?)",(MEMBERS[0],EXPIRED,KEYS[0],str(NOW-4000),str(NOW-400)))
        if not empty:
            db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(BIG),MEMBERS[1],"existing-message",b"old","digest",str(NOW-10)))
            db.execute("UPDATE circle_meta SET head_sequence=?,retention_floor=?",(str(BIG),str(BIG)))
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
def snapshot(db):
    return {t:db.execute("SELECT * FROM "+t+" ORDER BY rowid").fetchall() for t in TABLES}
def nonce(db,m,k,n,now):
    # A proof has already been cryptographically verified. Accepted nonce
    # consumption commits independently, before the state transaction.
    try:
        with tx(db):
            db.execute("INSERT INTO request_nonces(member_id,key_id,nonce,expires_at,consumed_at) VALUES (?,?,?,?,?)",(m,k,n,str(now+300),str(now)))
        return True
    except sqlite3.IntegrityError:
        return False
def receipt(db,m):
    state,outcome,head,floor,closed,final=meta(db)
    row=db.execute("SELECT authorizing_key_id,departed_at,receipt_expires_at FROM leave_receipts WHERE member_id=?",(m,)).fetchone()
    if row is None:return None
    k,departed,expiry=row
    return (k,{"circleID":PROVIDER_CIRCLE_ID,"memberID":m,"state":"closed","closedAt":closed,"finalHead":final,"departedAt":departed,"receiptExpiresAt":expiry})
class Fault(Exception):pass
def leave(db,m,k,now,fail=0):
    # This serialized transaction intentionally uses only current database facts,
    # never the key state or Circle state cached during signature verification.
    def checkpoint(i):
        if fail==i:raise Fault(str(i))
    with tx(db):
        state,outcome,head,floor,closed,final=meta(db)
        if state=="closed" and outcome=="activated" and member_state(db,m)=="departed":
            r=receipt(db,m)
            if r and r[0]==k and key_state(db,m,k)=="revoked":
                if now<r[1]["departedAt"]:return 503,None
                if now<r[1]["receiptExpiresAt"]:return 200,r[1]
            return 404,None
        if outcome!="activated" or not current(db,m,k):return 403,None
        if not 0<=now<=9007199254654591 or (closed is not None and now<closed):return 503,None
        if state=="active":
            db.execute("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence",(now,))
            checkpoint(1)
            db.execute("""UPDATE member_authorization_keys SET key_state='revoked'
                          WHERE (member_id,key_id) IN (SELECT member_id,new_key_id FROM authorization_key_rotations WHERE rotation_state='pending')""")
            checkpoint(2)
            db.execute("UPDATE authorization_key_rotations SET rotation_state='cancelled' WHERE rotation_state='pending'")
            checkpoint(3)
            db.execute("DELETE FROM push_subscriptions")
            checkpoint(4)
        db.execute("UPDATE members SET member_state='departed' WHERE member_id=?",(m,))
        checkpoint(5)
        db.execute("UPDATE member_authorization_keys SET key_state='revoked' WHERE member_id=?",(m,))
        checkpoint(6)
        db.execute("INSERT INTO leave_receipts VALUES (?,?,?,?)",(m,k,now,now+86400))
        checkpoint(7)
        return 200,receipt(db,m)[1]
def append(db,m,k,mid,now):
    with tx(db):
        if not current(db,m,k):return (404 if member_state(db,m)=="departed" else 403),None
        if meta(db)[0]!="active":return 410,None
        old=db.execute("SELECT sequence FROM messages WHERE sender_member_id=? AND message_id=?",(m,mid)).fetchone()
        if old:return 200,old[0]
        seq=str(int(meta(db)[2])+1)
        db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(seq,m,mid,b"opaque","digest",str(now)))
        db.execute("UPDATE circle_meta SET head_sequence=?",(seq,))
        return 201,seq
def read(db,m,k):
    with tx(db):
        if not current(db,m,k):return (404 if member_state(db,m)=="departed" else 403),None
        s=meta(db)
        if s[1]!="activated":return 403,None
        rows=db.execute("SELECT sequence,payload FROM messages").fetchall()
        return 200,(s,rows)
def rotate(db,m,new,now):
    with tx(db):
        if meta(db)[0]!="active" or key_state(db,m,new)!="pending":return 403
        row=db.execute("SELECT old_key_id,rotation_state,expires_at FROM authorization_key_rotations WHERE member_id=? AND new_key_id=?",(m,new)).fetchone()
        if not row or row[1]!="pending" or int(row[2])<=now or not current(db,m,row[0]):return 403
        db.execute("UPDATE member_authorization_keys SET key_state='retired' WHERE member_id=? AND key_id=?",(m,row[0]))
        db.execute("UPDATE member_authorization_keys SET key_state='active' WHERE member_id=? AND key_id=?",(m,new))
        db.execute("UPDATE authorization_key_rotations SET rotation_state='confirmed',confirmed_at=? WHERE member_id=? AND new_key_id=?",(str(now),m,new))
        return 200
def rejects(db,statement,args=()):
    try:
        with tx(db):db.execute(statement,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected structural rejection: "+statement)
def check_closed(db,head):
    s=meta(db)
    assert s[0:3]==("closed","activated",head) and s[5]==head
    assert db.execute("SELECT count(*) FROM push_subscriptions").fetchone()==(0,)
    assert db.execute("SELECT count(*) FROM authorization_key_rotations WHERE rotation_state='pending'").fetchone()==(0,)
    assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE key_state='pending'").fetchone()==(0,)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()

# Fault injection after every mutation. Nonce is deliberately outside rollback.
for fail in range(1,8):
    db=connect();seed(db);before=snapshot(db)
    assert nonce(db,MEMBERS[0],KEYS[0],"accepted",NOW)
    try:leave(db,MEMBERS[0],KEYS[0],NOW,fail)
    except Fault:pass
    else:raise AssertionError("fault not reached")
    assert snapshot(db)==before,fail
    assert db.execute("SELECT count(*) FROM request_nonces").fetchone()==(1,)
    assert not nonce(db,MEMBERS[0],KEYS[0],"accepted",NOW)
    assert nonce(db,MEMBERS[0],KEYS[0],"fresh",NOW+1)
    assert leave(db,MEMBERS[0],KEYS[0],NOW+1)[0]==200
    check_closed(db,str(BIG));db.close()

db=connect();seed(db)
m,k=MEMBERS[0],KEYS[0]
assert leave(db,m,PENDING[0],NOW)[0]==403
assert nonce(db,m,k,"leave-first",NOW)
status,first=leave(db,m,k,NOW);assert status==200
assert first["closedAt"]==first["departedAt"]==NOW and first["finalHead"]==str(BIG)
check_closed(db,str(BIG))
assert db.execute("SELECT DISTINCT key_state FROM member_authorization_keys WHERE member_id=?",(m,)).fetchall()==[("revoked",)]
assert db.execute("SELECT count(*) FROM authorization_key_rotations WHERE rotation_state='cancelled'").fetchone()==(3,)
assert db.execute("SELECT count(*) FROM authorization_key_rotations WHERE rotation_state IN ('confirmed','expired')").fetchone()==(2,)
assert read(db,m,k)[0]==404
assert read(db,MEMBERS[1],KEYS[1])[0]==200
assert read(db,MEMBERS[1],PENDING[1])[0]==403
assert append(db,MEMBERS[1],KEYS[1],"existing-message",NOW)[0]==410
assert append(db,MEMBERS[1],KEYS[1],"new-message",NOW)[0]==410
assert append(db,m,k,"new-message",NOW)[0]==404
assert rotate(db,MEMBERS[1],PENDING[1],NOW)==403
assert nonce(db,m,k,"leave-retry",NOW+1)
assert leave(db,m,k,NOW+1)==(200,first)
assert not nonce(db,m,k,"leave-retry",NOW+1)
for wrong in (OLD,EXPIRED,PENDING[0],KEYS[1]):assert leave(db,m,wrong,NOW+1)[0]==404
assert leave(db,m,k,NOW+86399)==(200,first)
assert leave(db,m,k,NOW+86400)[0]==404
assert leave(db,m,k,NOW-1)[0]==503
assert leave(db,MEMBERS[1],KEYS[1],NOW+90)[1]["closedAt"]==NOW
second=receipt(db,MEMBERS[1])[1];assert second["departedAt"]==NOW+90 and second["receiptExpiresAt"]==NOW+90+86400
assert read(db,MEMBERS[2],KEYS[2])[0]==200
assert leave(db,MEMBERS[2],KEYS[2],NOW+91)[0]==200
assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE key_state='active'").fetchone()==(0,)
assert db.execute("SELECT count(*) FROM leave_receipts").fetchone()==(3,)
check_closed(db,str(BIG))
rejects(db,"UPDATE circle_meta SET circle_state='active',closed_at=NULL,final_head=NULL")
rejects(db,"UPDATE circle_meta SET head_sequence='999',final_head='999'")
rejects(db,"UPDATE circle_meta SET closed_at=closed_at+1")
rejects(db,"UPDATE leave_receipts SET receipt_expires_at=receipt_expires_at+1")
rejects(db,"INSERT INTO messages VALUES ('999',?,'illegal',X'00','x','0')",(m,))
with tx(db):
    db.execute("DELETE FROM messages")
    db.execute("UPDATE circle_meta SET retention_floor=?",(str(BIG+1),))
assert meta(db)[2:6]==(str(BIG),str(BIG+1),NOW,str(BIG))
check_closed(db,str(BIG));db.close()

# Ordered witnesses demonstrate both sides of each race, including zero head.
db=connect();seed(db,empty=True)
assert leave(db,MEMBERS[0],KEYS[0],NOW)[1]["finalHead"]=="0"
assert append(db,MEMBERS[1],KEYS[1],"late",NOW)[0]==410
check_closed(db,"0");db.close()
db=connect();seed(db)
assert append(db,MEMBERS[1],KEYS[1],"before-leave",NOW)==(201,str(BIG+1))
assert leave(db,MEMBERS[0],KEYS[0],NOW)[1]["finalHead"]==str(BIG+1)
check_closed(db,str(BIG+1));db.close()
db=connect();seed(db)
assert rotate(db,MEMBERS[0],PENDING[0],NOW)==200
assert leave(db,MEMBERS[0],KEYS[0],NOW)[0]==403
assert leave(db,MEMBERS[0],PENDING[0],NOW)[0]==200
assert receipt(db,MEMBERS[0])[0]==PENDING[0]
assert leave(db,MEMBERS[0],KEYS[0],NOW+1)[0]==404
check_closed(db,str(BIG));db.close()

# Independent connections contend for actual SQLite write locks. Both serial
# orders are acceptable; assert a coherent final state, not timing assumptions.
def race(path,ops):
    barrier=threading.Barrier(2)
    def run(op):
        db=connect(path)
        try:
            barrier.wait(timeout=10)
            return op(db)
        finally:db.close()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a,b=[pool.submit(run,op) for op in ops]
        return a.result(timeout=15),b.result(timeout=15)
with tempfile.TemporaryDirectory() as tmp:
    for i in range(4):
        for kind in ("append","leave","rotate"):
            path=str(Path(tmp)/f"{kind}-{i}.sqlite")
            db=connect(path);seed(db);db.close()
            first=lambda db:leave(db,MEMBERS[0],KEYS[0],NOW)
            if kind=="append":other=lambda db:append(db,MEMBERS[1],KEYS[1],"racing",NOW)
            elif kind=="leave":other=lambda db:leave(db,MEMBERS[1],KEYS[1],NOW)
            else:other=lambda db:rotate(db,MEMBERS[0],PENDING[0],NOW)
            a,b=race(path,[first,other])
            db=connect(path)
            if kind=="append":
                assert a[0]==200 and b[0] in (201,410)
                final=str(BIG+1 if b[0]==201 else BIG)
                assert a[1]["finalHead"]==final
                check_closed(db,final)
            elif kind=="leave":
                assert a[0]==b[0]==200 and a[1]["closedAt"]==b[1]["closedAt"]==NOW
                assert a[1]["finalHead"]==b[1]["finalHead"]==str(BIG)
                assert db.execute("SELECT count(*) FROM leave_receipts").fetchone()==(2,)
                check_closed(db,str(BIG))
            elif b==200:
                assert a[0]==403 and meta(db)[0]=="active"
                assert leave(db,MEMBERS[0],PENDING[0],NOW)[0]==200
                check_closed(db,str(BIG))
            else:
                assert b==403 and a[0]==200 and key_state(db,MEMBERS[0],PENDING[0])=="revoked"
                check_closed(db,str(BIG))
            db.close()
print("PASS CDA-CL-001 SQLite design witness: 7 injected rollback points (nonce preserved), immutable closure/receipts, all-key revocation, pending rotations/Push cancelled, later/last departures, strict receipt expiry, read-only gate, empty and >2^53 heads, ordered races and 12 real two-connection SQLite contention cases.")
print("NOT_RUN real Durable Object persistence/authentication/dispatch races, native Push, actual MLS/client and backup qualification.")
