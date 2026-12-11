"""CDA-RT-001 independent SQLite design witness; not deployed provider or erasure evidence."""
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
R=7776000
A=86400
S=60
T=P["issuedAt"]+300
BIG=9007199254740991
M=[r["memberID"] for r in P["roster"]]
K=[r["authorizationKey"]["keyID"] for r in P["roster"]]
def mid(t,n):
    return "m1."+str(t)+"."+base64.urlsafe_b64encode(bytes([n])*16).decode().rstrip("=")
def connect(path=":memory:"):
    db=sqlite3.connect(path,isolation_level=None,timeout=10)
    db.execute("PRAGMA foreign_keys=ON")
    return db
@contextlib.contextmanager
def tx(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.rollback();raise
    else:db.commit()
def facts(db):
    return db.execute("SELECT circle_state,formation_outcome,head_sequence,retention_floor,closed_at,final_head,last_retention_second FROM circle_meta").fetchone()
def rows(db):
    return db.execute("SELECT sequence,stored_at,message_id,payload FROM messages ORDER BY length(sequence),sequence").fetchall()
def seed(db,circle_id=PROVIDER_CIRCLE_ID):
    db.executescript(SCHEMA)
    d={k:v for k,v in P.items() if k not in ("rosterCommitment","formationContextCommitment")}
    with tx(db):
        db.execute("""INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
          VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)""",
          (circle_id,P["formationID"],P["formationProfile"],P["providerOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
        for i,r in enumerate(P["roster"]):
            db.execute("INSERT INTO members VALUES (?,?,'pending')",(M[i],K[i]))
            db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)",(M[i],K[i],base64.urlsafe_b64decode(r["authorizationKey"]["publicKey"]+"="),str(T)))
            db.execute("INSERT INTO formation_confirmations VALUES (?,?,?,?,?)",(M[i],K[i],P["formationID"],P["rosterCommitment"],T))
        db.execute("UPDATE members SET member_state='active'")
        db.execute("UPDATE member_authorization_keys SET key_state='active'")
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated',head_sequence=?,retention_floor=?,last_retention_second=?",(str(BIG-1),str(BIG),T))
        for i,stored in enumerate([T,T+1,T+1,T+2]):
            db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(BIG+i),M[0],mid(stored,i+1),b"opaque"+bytes([i]),"synthetic-digest",stored))
            db.execute("UPDATE circle_meta SET head_sequence=?,last_retention_second=?",(str(BIG+i),stored))
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
def current(db,m,k):
    return db.execute("SELECT count(*) FROM members m JOIN member_authorization_keys k ON m.member_id=k.member_id WHERE m.member_id=? AND k.key_id=? AND m.member_state='active' AND k.key_state='active'",(m,k)).fetchone()==(1,)
class Untrusted(Exception):pass
class Fault(Exception):pass
def purge(db,now,fail=0):
    # Caller holds the transaction. This witness scans the full suffix to verify
    # exact ordering, not a production work-bounded implementation.
    state,outcome,head,floor,closed,final,last=facts(db)
    if not isinstance(now,int) or now<last or now<0 or now>9007199254740991-R:raise Untrusted()
    data=rows(db);h=int(head);f=int(floor)
    if f<1 or f>h+1 or len(data)!=h-f+1:raise Untrusted()
    prev=-1;expired=[]
    for i,(seq,stored,_,_) in enumerate(data):
        if str(f+i)!=seq or not isinstance(stored,int) or stored<prev or stored>now:raise Untrusted()
        prev=stored
        if stored+R<=now:expired.append(seq)
    for seq in expired:db.execute("DELETE FROM messages WHERE sequence=?",(seq,))
    if fail==1:raise Fault()
    db.execute("UPDATE circle_meta SET retention_floor=?,last_retention_second=?",(str(f+len(expired)),now))
    if fail==2:raise Fault()
    return expired
def observe(db,now,after=None,fail=0):
    with tx(db):
        purge(db,now,fail)
        state,outcome,head,floor,closed,final,last=facts(db)
        if state=="closed" and now>=closed+R:return (404,None)
        if after is None:return (200,(head,floor))
        if int(after)>int(head):return (400,None)
        if int(after)+1<int(floor):return (410,(after,floor,head))
        return (200,[r for r in rows(db) if int(r[0])>int(after)])
def append(db,m,k,id,body,now):
    with tx(db):
        if not current(db,m,k):return (404,None)
        purge(db,now)
        state,outcome,head,floor,closed,final,last=facts(db)
        if state!="active":return (404 if now>=closed+R else 410,None)
        match=db.execute("SELECT sequence,payload,stored_at FROM messages WHERE sender_member_id=? AND message_id=?",(m,id)).fetchone()
        if match:return (200,(match[0],match[2])) if match[1]==body else (409,None)
        issued=int(id.split(".")[1])
        if issued>now+S:return (400,None)
        if now>=issued+A:return (410,None)
        seq=str(int(head)+1)
        db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(seq,m,id,body,"synthetic-digest",now))
        db.execute("UPDATE circle_meta SET head_sequence=?",(seq,))
        return (201,(seq,now))
def close(db,now):
    with tx(db):
        purge(db,now)
        state,outcome,head,floor,closed,final,last=facts(db)
        assert state=="active"
        db.execute("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence",(now,))
        db.execute("UPDATE members SET member_state='departed' WHERE member_id=?",(M[0],))
        db.execute("UPDATE member_authorization_keys SET key_state='revoked' WHERE member_id=?",(M[0],))
        db.execute("INSERT INTO leave_receipts VALUES (?,?,?,?)",(M[0],K[0],now,now+A))
        return head
def leave(db,i,now):
    with tx(db):
        purge(db,now)
        state,outcome,head,floor,closed,final,last=facts(db)
        if now>=closed+R or not current(db,M[i],K[i]):return 404
        db.execute("UPDATE members SET member_state='departed' WHERE member_id=?",(M[i],))
        db.execute("UPDATE member_authorization_keys SET key_state='revoked' WHERE member_id=?",(M[i],))
        db.execute("INSERT INTO leave_receipts VALUES (?,?,?,?)",(M[i],K[i],now,now+A))
        return 200
def receipt_retry(db,i,now):
    with tx(db):
        purge(db,now)
        rec=db.execute("SELECT authorizing_key_id,departed_at,receipt_expires_at FROM leave_receipts WHERE member_id=?",(M[i],)).fetchone()
        if not rec or rec[0]!=K[i] or now>=rec[2]:return 404
        db.execute("INSERT INTO request_nonces VALUES (?,?,?,?,?)",(M[i],K[i],str(now),str(now+300),str(now)))
        return 200
def retire(db,now):
    with tx(db):
        if not facts(db):return True
        purge(db,now)
        state,outcome,head,floor,closed,final,last=facts(db)
        if state!="closed" or now<closed+R:return False
        if db.execute("SELECT count(*) FROM messages").fetchone()!=(0,):return False
        if db.execute("SELECT count(*) FROM leave_receipts WHERE receipt_expires_at>?",(now,)).fetchone()!=(0,):return False
        if any(int(r[0])>=now for r in db.execute("SELECT expires_at FROM request_nonces")):return False
        for table in ["request_nonces","leave_receipts","authorization_key_rotations","formation_confirmations","push_subscriptions","member_resource_windows","member_authorization_keys","members","circle_meta"]:
            db.execute("DELETE FROM "+table)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        return True
def rejects(db,statement,args=()):
    try:
        with tx(db):db.execute(statement,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected structural rejection: "+statement)

# Boundary, exact arithmetic, retry expiry and rejected-read cleanup commits.
db=connect();seed(db)
original=rows(db);head=str(BIG+3)
assert observe(db,T+R-1)==(200,(head,str(BIG)))
assert append(db,M[0],K[0],mid(T,1),original[0][3],T+R-1)==(200,(str(BIG),T))
assert rows(db)==original
assert append(db,M[0],K[0],mid(T,1),b"different",T+R-1)[0]==409
assert observe(db,T+R,str(BIG-1))==(410,(str(BIG-1),str(BIG+1),head))
assert rows(db)==original[1:]
assert append(db,M[0],K[0],mid(T,1),original[0][3],T+R)[0]==410
assert observe(db,T+R,str(BIG))[0]==200
assert observe(db,T+R+1)==(200,(head,str(BIG+3)))
assert observe(db,T+R+2)==(200,(head,str(BIG+4)))
assert not rows(db)
assert observe(db,T+R+2,head)==(200,[])
assert observe(db,T+R+2,str(BIG+4))[0]==400
assert append(db,M[0],K[0],mid(T+S,99),b"old",T+R+2)[0]==410
now=T+R+3
assert append(db,M[0],K[0],mid(now-A,91),b"x",now)[0]==410
assert append(db,M[0],K[0],mid(now+S+1,92),b"x",now)[0]==400
assert append(db,M[0],K[0],mid(now,93),b"new",now)==(201,(str(BIG+4),now))
assert rows(db)[0][0]==str(BIG+4)
try:observe(db,now-1)
except Untrusted:pass
else:raise AssertionError("clock regressed")
rejects(db,"UPDATE circle_meta SET last_retention_second=last_retention_second-1")
rejects(db,"UPDATE circle_meta SET retention_floor='1'")
rejects(db,"UPDATE messages SET stored_at=stored_at+1")
db.close()

# Rollback of row deletion and floor/time update, then retry.
for fail in (1,2):
    db=connect();seed(db);old=(facts(db),rows(db))
    try:observe(db,T+R,fail=fail)
    except Fault:pass
    else:raise AssertionError("missing fault")
    assert (facts(db),rows(db))==old
    assert observe(db,T+R)==(200,(head,str(BIG+1)))
    db.close()
# Holes and disordered clock never silently repaired.
db=connect();seed(db)
with tx(db):db.execute("DELETE FROM messages WHERE sequence=?",(str(BIG+1),))
try:observe(db,T+R)
except Untrusted:pass
else:raise AssertionError("silent hole")
db.close()

# Closure does not reset message deadlines. A late prior earned receipt survives
# ordinary cutoff, and its accepted nonce is retained through signature expiry.
db=connect();seed(db)
closed=T+100;cutoff=closed+R
assert close(db,closed)==head
assert observe(db,T+R-1)==(200,(head,str(BIG)))
assert observe(db,T+R+2)==(200,(head,str(BIG+4)))
assert facts(db)[4:6]==(closed,head)
assert leave(db,1,cutoff-1)==200
assert observe(db,cutoff)==(404,None)
assert leave(db,2,cutoff)==404
assert not retire(db,cutoff)
earned_deadline=cutoff-1+A
assert receipt_retry(db,1,earned_deadline-1)==200
assert receipt_retry(db,1,earned_deadline)==404
assert not retire(db,earned_deadline)
assert not retire(db,earned_deadline+299)
assert retire(db,earned_deadline+300)
assert not facts(db)
# CDA-E04: logical retirement leaves no Circle row and no tombstone.
assert "formation_tombstone" not in {r[0] for r in db.execute("SELECT name FROM sqlite_master")}
for table, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
    count=db.execute("SELECT count(*) FROM "+table).fetchone()[0]
    assert count==0,(table,count)
# The retired CircleID is not found: no ordinary read reaches retired state.
assert db.execute("SELECT 1 FROM circle_meta WHERE circle_id=?",(PROVIDER_CIRCLE_ID,)).fetchone() is None
db.close()
# Reused FormationID after retirement: the Provider generates a FRESH CircleID
# (namespace model); the new Circle starts from fresh transport state and
# inherits nothing. The old CircleID is never reissued, so its routes stay absent.
FRESH_CIRCLE_ID="AQIDBAUGBwgJCgsMDQ4PEA"
assert FRESH_CIRCLE_ID not in (PROVIDER_CIRCLE_ID,P["formationID"])
db=connect();seed(db,FRESH_CIRCLE_ID)
assert db.execute("SELECT circle_id,formation_id FROM circle_meta").fetchone()==(FRESH_CIRCLE_ID,P["formationID"])
assert db.execute("SELECT 1 FROM circle_meta WHERE circle_id=?",(PROVIDER_CIRCLE_ID,)).fetchone() is None
assert len(rows(db))==4 # only the fresh Circle's own synthetic seed rows; nothing carried over
db.close()

# Last departure is not a storage reset or early purge.
db=connect();seed(db);close(db,T+100)
assert leave(db,1,T+101)==200 and leave(db,2,T+102)==200
assert len(rows(db))==4
assert observe(db,T+R)==(200,(head,str(BIG+1))) # internal maintenance witness, not authorized client read
assert not retire(db,T+R)
assert retire(db,T+100+R)
db.close()

# Independent connections contend for actual SQLite locks at a strict boundary.
# Both operations use the same trusted second; no expired retry may resurrect.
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
        path=str(Path(tmp)/f"expiry-{i}.sqlite")
        db=connect(path);seed(db);db.close()
        at=T+R
        a,b=race(path,[lambda db:observe(db,at,str(BIG-1)),lambda db:append(db,M[0],K[0],mid(T,1),b"opaque"+bytes([0]),at)])
        assert a==(410,(str(BIG-1),str(BIG+1),head)) and b==(410,None)
        db=connect(path);assert len(rows(db))==3 and facts(db)[2:4]==(head,str(BIG+1));db.close()
        path=str(Path(tmp)/f"fresh-{i}.sqlite")
        db=connect(path);seed(db);db.close()
        a,b=race(path,[lambda db:observe(db,at),lambda db:append(db,M[0],K[0],mid(at,55),b"fresh",at)])
        assert a in [(200,(head,str(BIG+1))),(200,(str(BIG+4),str(BIG+1)))]
        assert b==(201,(str(BIG+4),at))
        db=connect(path);assert facts(db)[2:4]==(str(BIG+4),str(BIG+1));assert len(rows(db))==4;db.close()
print("PASS CDA-RT-001 SQLite design witness: exact 90-day per-message prefix expiry, >2^53 sequence, old ID non-resurrection, fresh admission, rejected cursor cleanup, 2 injected rollback points, clock/hole negatives, closure/last departure no reset, earned receipt and nonce grace, empty-store retirement without tombstone, retired CircleID absent and reused FormationID on a fresh CircleID, 8 two-connection contention cases.")
print("NOT_RUN authenticated provider, actual alarm/clock, local MLS, backup/restore and physical deletion qualification.")
