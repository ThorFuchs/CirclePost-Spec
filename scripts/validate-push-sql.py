"""CDA-PT-001 SQLite design witness; synthetic envelopes, not native or secret-store qualification."""
import base64
import concurrent.futures
import contextlib
import json
from pathlib import Path
import sqlite3
import tempfile
import threading

ROOT=Path(__file__).resolve().parent.parent
P=json.loads((ROOT/"protocol/fixtures/circle-provision-provider-regression.json").read_text())
# CDA-E04: the provision body carries no CircleID; the Provider generates it. Synthetic provider-assigned value.
PROVIDER_CIRCLE_ID="AAECAwQFBgcICQoLDA0ODw"
assert "circleID" not in P and PROVIDER_CIRCLE_ID!=P["formationID"]
SCHEMA=(ROOT/"providers/cloudflare/schema.sql").read_text()
M=[r["memberID"] for r in P["roster"]]
K=[r["authorizationKey"]["keyID"] for r in P["roster"]]
T=P["issuedAt"]+300
def ident(n):
    return base64.urlsafe_b64encode(n.to_bytes(16,"big")).decode().rstrip("=")
S,G1,G2,A=map(ident,(101,102,103,104))
def envelope(n):return b"\x01"+bytes([n])*4158
E1,E2,E3=map(envelope,(1,2,3))
def connect(path=":memory:"):
    db=sqlite3.connect(path,isolation_level=None,timeout=10)
    db.execute("PRAGMA foreign_keys=ON")
    return db
@contextlib.contextmanager
def tx(db):
    db.execute("BEGIN IMMEDIATE")
    try:yield
    except BaseException:db.rollback();raise
    else:db.commit()
def state(db):return db.execute("SELECT circle_state FROM circle_meta").fetchone()[0]
def current(db):
    return db.execute("SELECT member_id,subscription_id,generation,key_version,token_protected,platform,notification_mode,audience_id,updated_at FROM push_subscriptions WHERE subscription_id=?",(S,)).fetchone()
def seed(db):
    db.executescript(SCHEMA)
    d={k:v for k,v in P.items() if k not in ("rosterCommitment","formationContextCommitment")}
    with tx(db):
        db.execute("""INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
          VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)""",
          (PROVIDER_CIRCLE_ID,P["formationID"],P["formationProfile"],P["providerOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
        for i,r in enumerate(P["roster"]):
            db.execute("INSERT INTO members VALUES (?,?,'active')",(M[i],K[i]))
            db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'active',?)",(M[i],K[i],base64.urlsafe_b64decode(r["authorizationKey"]["publicKey"]+"="),str(T)))
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated'")
        db.execute("INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,1,?)",(S,M[0],E1,str(T),G1,A))
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
class Fault(Exception):pass
def put(db,member,sub,generation,version,e,fail=False):
    # Eligible proof and newly sealed envelope supplied by caller. This is
    # a serialized model, not an actual HTTP/auth/crypto storage handler.
    with tx(db):
        if state(db)!="active":return 410
        if db.execute("SELECT member_state FROM members WHERE member_id=?",(member,)).fetchone()!=("active",):return 404
        owner=db.execute("SELECT member_id FROM push_subscriptions WHERE subscription_id=?",(sub,)).fetchone()
        if owner and owner[0]!=member:return 404
        existing=db.execute("SELECT subscription_id FROM push_subscriptions WHERE member_id=?",(member,)).fetchone()
        if existing and existing[0]!=sub:return 409
        if owner:
            db.execute("UPDATE push_subscriptions SET generation=?,key_version=?,token_protected=?,updated_at=? WHERE subscription_id=? AND member_id=?",(generation,version,e,str(T+1),sub,member))
        else:
            db.execute("INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,?,?)",(sub,member,e,str(T+1),generation,version,A))
        if fail:raise Fault()
        return 200 if owner else 201
def rewrap(db,old,version,e,fail=False):
    with tx(db):
        if state(db)!="active":return 0
        # Exact envelope/version/generation and owner; no UPSERT.
        n=db.execute("""UPDATE push_subscriptions SET key_version=?,token_protected=?
          WHERE member_id=? AND subscription_id=? AND generation=? AND key_version=? AND token_protected=? AND platform=? AND notification_mode=? AND audience_id=? AND updated_at=?""",(version,e,*old)).rowcount
        if fail:raise Fault()
        return n
def invalidate(db,old,outcome):
    with tx(db):
        if state(db)!="active" or outcome!="invalid":return 0
        # Rewrap deliberately preserves logical generation.
        return db.execute("DELETE FROM push_subscriptions WHERE member_id=? AND subscription_id=? AND generation=? AND platform=? AND notification_mode=? AND audience_id=?",(old[0],old[1],old[2],old[5],old[6],old[7])).rowcount
def unregister(db,member,sub):
    with tx(db):
        if state(db)!="active":return 410
        row=db.execute("SELECT member_id FROM push_subscriptions WHERE subscription_id=?",(sub,)).fetchone()
        if row and row[0]!=member:return 404
        db.execute("DELETE FROM push_subscriptions WHERE member_id=? AND subscription_id=?",(member,sub))
        return 204
def admit(db,old):
    with tx(db):
        if state(db)!="active":return False
        row=current(db)
        return bool(row and row[:3]==old[:3] and row[5:8]==old[5:8] and db.execute("SELECT member_state FROM members WHERE member_id=?",(old[0],)).fetchone()==("active",))
def close(db,fail=False):
    with tx(db):
        db.execute("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence",(T+2,))
        db.execute("DELETE FROM push_subscriptions")
        if fail:raise Fault()
        return 200
def rejects(db,statement,args=()):
    try:
        with tx(db):db.execute(statement,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected structural rejection")

db=connect();seed(db);old=current(db)
assert admit(db,old)
assert put(db,M[1],S,G2,2,E2)==404
assert unregister(db,M[1],S)==404
assert put(db,M[0],ident(105),G2,2,E2)==409
assert current(db)==old
for e in [b"raw-token",bytes(4159),b"\x01"+bytes(4157),b"\x01"+bytes(4159)]:
    rejects(db,"UPDATE push_subscriptions SET token_protected=?,generation=? WHERE subscription_id=?",(e,G2,S))
rejects(db,"UPDATE push_subscriptions SET generation='invalid' WHERE subscription_id=?",(S,))
rejects(db,"UPDATE push_subscriptions SET key_version=0 WHERE subscription_id=?",(S,))
rejects(db,"UPDATE push_subscriptions SET token_protected=? WHERE subscription_id=?",(E2,S)) # no generation change or newer root
rejects(db,"UPDATE push_subscriptions SET member_id=?,generation=? WHERE subscription_id=?",(M[1],G2,S))
rejects(db,"UPDATE push_subscriptions SET notification_mode='other',generation=? WHERE subscription_id=?",(G2,S))
for fn in [lambda:put(db,M[0],S,G2,2,E2,True),lambda:rewrap(db,old,2,E2,True),lambda:close(db,True)]:
    try:fn()
    except Fault:pass
    else:raise AssertionError("missing rollback")
    assert current(db)==old and state(db)=="active"
assert rewrap(db,old,2,E2)==1
rot=current(db);assert rot[2]==G1 and rot[3:5]==(2,E2) and rot[5:]==old[5:]
assert rewrap(db,old,3,E3)==0 # stale old envelope
assert admit(db,old) # rewrap is not replacement
assert invalidate(db,old,"transient")==0
assert invalidate(db,old,"invalid")==1
assert current(db) is None
assert rewrap(db,old,3,E3)==0
assert unregister(db,M[0],S)==204
assert put(db,M[0],S,G2,2,E2)==201
assert invalidate(db,old,"invalid")==0
assert not admit(db,old)
assert current(db)[2]==G2
assert unregister(db,M[0],S)==204
assert unregister(db,M[0],S)==204
assert rewrap(db,rot,3,E3)==0
assert not db.execute("PRAGMA foreign_key_check").fetchall()
db.close()

# Real two-connection SQLite serialization races: a stale mutation can
# never overwrite a new generation or recreate a deleted/closed row.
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
    for i in range(3):
        for kind in ("replace-invalidate","replace-rewrap","delete-rewrap","close-rewrap","close-admit"):
            path=str(Path(tmp)/f"{kind}-{i}.sqlite")
            db=connect(path);seed(db);old=current(db);db.close()
            if kind=="replace-invalidate":
                ops=[lambda db:put(db,M[0],S,G2,2,E2),lambda db:invalidate(db,old,"invalid")]
            elif kind=="replace-rewrap":
                ops=[lambda db:put(db,M[0],S,G2,2,E2),lambda db:rewrap(db,old,2,E3)]
            elif kind=="delete-rewrap":
                ops=[lambda db:unregister(db,M[0],S),lambda db:rewrap(db,old,2,E3)]
            elif kind=="close-rewrap":
                ops=[lambda db:close(db),lambda db:rewrap(db,old,2,E3)]
            else:
                ops=[lambda db:close(db),lambda db:admit(db,old)]
            a,b=race(path,ops)
            db=connect(path)
            if kind.startswith("replace"):
                assert a in (200,201) and b in (0,1)
                assert current(db)[2:5]==(G2,2,E2)
                assert invalidate(db,old,"invalid")==0
            elif kind=="delete-rewrap":
                assert a==204 and b in (0,1) and current(db) is None
                assert rewrap(db,old,2,E3)==0
            else:
                assert a==200 and state(db)=="closed" and current(db) is None
                assert not admit(db,old)
                assert rewrap(db,old,2,E3)==0
                assert put(db,M[0],S,G2,2,E2)==410
                assert invalidate(db,old,"invalid")==0
                rejects(db,"INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,2,?)",(S,M[0],E2,str(T),G2,A))
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            db.close()
print("PASS CDA-PT-001 SQLite design witness: protected shape and owner boundaries, 3 injected rollback points, exact-envelope CAS, generation-preserving rewrap, stale callback denial, 15 real two-connection replacement/delete/closure races; no resurrection.")
print("NOT_RUN native token confidentiality at rest in deployment, actual secret rotation, dispatcher transactions, logs, native adapter and backup qualification.")
