"""AC-05 exact SQLite storage bounds design witness; not live provider qualification."""
import base64
import concurrent.futures
import contextlib
import json
from pathlib import Path
import sqlite3
import tempfile
import threading

ROOT=Path(__file__).resolve().parent.parent
P=json.loads((ROOT/"test-vectors/fixtures/circle-provision-provider-regression.json").read_text())
# CDA-E04: the provision body carries no CircleID; the Provider generates it. Synthetic provider-assigned value.
PROVIDER_CIRCLE_ID="AAECAwQFBgcICQoLDA0ODw"
assert "circleID" not in P and PROVIDER_CIRCLE_ID!=P["formationID"]
SCHEMA=(ROOT/"conformance/model/schema.sql").read_text()
R=7776000
B=16777216
N=10000
T=P["issuedAt"]+300
M=[r["memberID"] for r in P["roster"]]
K=[r["authorizationKey"]["keyID"] for r in P["roster"]]
BIG=9007199254740995
def ident(n):
    return base64.urlsafe_b64encode(n.to_bytes(16,"big")).decode().rstrip("=")
def mid(t,n):return "m1."+str(t)+"."+ident(n)
def connect(path=":memory:"):
    db=sqlite3.connect(path,isolation_level=None,timeout=20)
    db.execute("PRAGMA foreign_keys=ON")
    return db
@contextlib.contextmanager
def tx(db):
    db.execute("BEGIN IMMEDIATE")
    try:yield
    except BaseException:db.rollback();raise
    else:db.commit()
def facts(db):
    return db.execute("SELECT circle_state,head_sequence,retention_floor,retained_message_count,retained_payload_bytes,last_retention_second FROM circle_meta").fetchone()
def usage(db,i):
    return db.execute("SELECT minute_bucket,data_count,control_count,day_bucket,new_appends FROM member_resource_windows WHERE member_id=?",(M[i],)).fetchone()
def addkey(db,m,k,state,public):
    db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,?,?)",(m,k,public,state,str(T)))
def seed(db,n=0,size=1,stored=None):
    if stored is None:stored=T-1
    db.executescript(SCHEMA)
    d={k:v for k,v in P.items() if k not in ("rosterCommitment","formationContextCommitment")}
    with tx(db):
        db.execute("""INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
          VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)""",
          (PROVIDER_CIRCLE_ID,P["formationID"],P["formationProfile"],P["deliveryOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
        for i,r in enumerate(P["roster"]):
            db.execute("INSERT INTO members VALUES (?,?,'active')",(M[i],K[i]))
            addkey(db,M[i],K[i],"active",base64.urlsafe_b64decode(r["authorizationKey"]["publicKey"]+"="))
            db.execute("INSERT INTO member_resource_windows VALUES (?,?,0,0,?,0)",(M[i],T//60,T//86400))
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated',head_sequence=?,retention_floor=?,last_retention_second=?",(str(BIG-1),str(BIG),T))
        if n:
            payload=b"x"*size
            db.executemany("INSERT INTO messages VALUES (?,?,?,?,?,?)",((str(BIG+i),M[0],mid(stored,i+1),payload,"synthetic-digest",stored) for i in range(n)))
            db.execute("UPDATE circle_meta SET head_sequence=?",(str(BIG+n-1),))
    check_counts(db)
def check_counts(db):
    c,b=db.execute("SELECT count(*),coalesce(sum(length(payload)),0) FROM messages").fetchone()
    assert facts(db)[3:5]==(c,b),facts(db)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
class Fault(Exception):pass
def proof(db,i,k,nonce,now,lane,fail=False):
    # Caller supplies a verified eligible proof. No cryptographic parser here.
    with tx(db):
        u=usage(db,i);minute=now//60
        assert minute>=u[0]
        if db.execute("SELECT 1 FROM request_nonces WHERE member_id=? AND key_id=? AND nonce=?",(M[i],k,nonce)).fetchone():return 401
        data,control=(u[1],u[2]) if minute==u[0] else (0,0)
        if (lane=="data" and data>=60) or (lane=="control" and control>=12):return 429
        db.execute("INSERT INTO request_nonces VALUES (?,?,?,?,?)",(M[i],k,nonce,str(now+300),str(now)))
        if fail:raise Fault()
        db.execute("UPDATE member_resource_windows SET minute_bucket=?,data_count=?,control_count=? WHERE member_id=?",(minute,data+(lane=="data"),control+(lane=="control"),M[i]))
        return 200
def purge(db,now):
    state,head,floor,_,_,last=facts(db)
    assert now>=last
    expired=db.execute("SELECT sequence FROM messages WHERE stored_at<=? ORDER BY length(sequence),sequence",(now-R,)).fetchall()
    for i,(seq,) in enumerate(expired):assert int(seq)==int(floor)+i
    db.execute("DELETE FROM messages WHERE stored_at<=?",(now-R,))
    db.execute("UPDATE circle_meta SET retention_floor=?,last_retention_second=?",(str(int(floor)+len(expired)),now))

# All calls below follow an independently admitted proof. These helpers
# witness serialized storage decisions, not a production provider or parser.

MAX=18446744073709551614
FLOOR=MAX+1
SECOND=253402300799
def rejects(db,sql,args=()):
    try:
        with tx(db):db.execute(sql,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected bounded storage rejection")
d=connect();seed(d)
for x in ["9007199254740995",str(MAX)]:
    with tx(d):d.execute("UPDATE circle_meta SET head_sequence=?,retention_floor=?",(x,str(int(x)+1)))
    assert facts(d)[1]==x
for x in ["", "01","-1","1e3","1\n",str(FLOOR),str(FLOOR+1),"9"*100]:
    rejects(d,"UPDATE circle_meta SET head_sequence=?",(x,))
# Empty retained suffix at maximum assignable head: reserved floor is valid.
with tx(d):d.execute("UPDATE circle_meta SET retention_floor=?",(str(FLOOR),))
assert facts(d)[2]==str(FLOOR)
for x in ["0","01",str(FLOOR+1),"9"*100]:
    rejects(d,"UPDATE circle_meta SET retention_floor=?",(x,))
with tx(d):d.execute("UPDATE circle_meta SET last_retention_second=?",(SECOND,))
rejects(d,"UPDATE circle_meta SET last_retention_second=?",(SECOND+1,))
d.close()
d=connect();seed(d)
for seq in ["0","01","-1",str(FLOOR),str(FLOOR+1),"9"*100]:
    rejects(d,"INSERT INTO messages VALUES (?,?,?,?,?,?)",(seq,M[0],mid(T,601),b"synthetic","digest",T))
with tx(d):
    d.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(MAX),M[0],mid(T,601),b"synthetic","digest",SECOND-R))
    d.execute("UPDATE circle_meta SET head_sequence=?,retention_floor=?,last_retention_second=?",(str(MAX),str(MAX),SECOND-R))
assert d.execute("SELECT sequence,stored_at FROM messages").fetchone()==(str(MAX),SECOND-R)
rejects(d,"INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(MAX-1),M[0],mid(T,602),b"x","digest",SECOND-R+1))
assert not d.execute("PRAGMA foreign_key_check").fetchall()
d.close()
# CP-E09: the stored domains agree with the shared boundary vectors.
SHARED=json.loads((ROOT/"test-vectors/fixtures/wire-boundaries.json").read_text())
def stores(db,sql,args):
    try:
        with tx(db):
            db.execute(sql,args)
            raise Fault()
    except Fault:return True
    except (sqlite3.IntegrityError,OverflowError):return False
d=connect();seed(d)
# Compare the value domains only: the seeded state must not refuse a smaller valid value.
for (name,) in d.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE '%nonregression%'").fetchall():d.execute("DROP TRIGGER "+name)
for c in SHARED["decimalStrings"]:
    # SQLite text functions stop at NUL, so these CHECKs cannot see it. The parser must refuse it first.
    if "\0" in c["text"]:continue
    assert stores(d,"UPDATE circle_meta SET head_sequence=?,retention_floor='1'",(c["text"],))==c["head"],c
    assert stores(d,"INSERT INTO messages VALUES (?,?,?,?,?,?)",(c["text"],M[0],mid(T,603),b"x","digest",T))==c["sequence"],c
    if c["floor"]:
        # floor is at most head+1, so test it as the empty suffix of its own head.
        assert stores(d,"UPDATE circle_meta SET head_sequence=?,retention_floor=?",(str(int(c["text"])-1),c["text"])),c
    else:
        assert not stores(d,"UPDATE circle_meta SET head_sequence=?,retention_floor=?",(str(MAX),c["text"])),c
for c in SHARED["utcStrings"]:
    if c["second"] is not None:
        assert stores(d,"UPDATE circle_meta SET last_retention_second=?",(c["second"],)),c
d.close()
print("PASS CP-E09 shared boundary vectors against the SQLite reference schema.")
print("PASS AC-05 SQLite wire storage: exact >2^53 and uint64-1 head/record, reserved final floor, canonical decimal domain negatives, UTC watermark and retention deadline bound. NOT_RUN real provider transactions, raw wire parser and native SQLite integration.")
