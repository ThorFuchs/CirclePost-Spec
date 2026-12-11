"""CDA-RL-001 independent SQLite resource witness; not a deployed provider or cost proof."""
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
B=16777216
N=10000
T=P["issuedAt"]+300
M=[r["memberID"] for r in P["roster"]]
K=[r["authorizationKey"]["keyID"] for r in P["roster"]]
BIG=9007199254740991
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
          (PROVIDER_CIRCLE_ID,P["formationID"],P["formationProfile"],P["providerOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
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
def append(db,i,id,body,now,fail=0):
    # Model assumes admitted fresh proof; transaction independently verifies
    # state, purges expired prefix, then classifies retry before new budget.
    with tx(db):
        purge(db,now)
        state,head,floor,rows,used,last=facts(db)
        if state!="active":return 410,None
        if not 1<=len(body)<=65536:return (400 if not body else 413),None
        match=db.execute("SELECT sequence,payload,stored_at FROM messages WHERE sender_member_id=? AND message_id=?",(M[i],id)).fetchone()
        if match:return (200,(match[0],match[2])) if match[1]==body else (409,None)
        issued=int(id.split(".")[1])
        if now>=issued+86400:return 410,None
        if issued>now+60:return 400,None
        u=usage(db,i);day=now//86400
        assert day>=u[3]
        daily=u[4] if day==u[3] else 0
        if rows>=N or used+len(body)>B:return 429,"capacity"
        if daily>=120:return 429,"daily"
        seq=str(int(head)+1)
        db.execute("UPDATE member_resource_windows SET day_bucket=?,new_appends=? WHERE member_id=?",(day,daily+1,M[i]))
        if fail==1:raise Fault()
        db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(seq,M[i],id,body,"synthetic-digest",now))
        if fail==2:raise Fault()
        db.execute("UPDATE circle_meta SET head_sequence=?",(seq,))
        if fail==3:raise Fault()
        return 201,(seq,now)
def rejects(db,statement,args=()):
    try:
        with tx(db):db.execute(statement,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected structural rejection: "+statement)

db=connect();seed(db)
# Admission rollback consumes neither nonce nor lane. Once admitted, a later
# protected-operation failure retains its independently committed admission.
try:proof(db,0,K[0],"atomic",T,"data",True)
except Fault:pass
else:raise AssertionError("missing admission rollback")
assert usage(db,0)[1:3]==(0,0)
assert db.execute("SELECT count(*) FROM request_nonces").fetchone()==(0,)
for i in range(60):assert proof(db,0,K[0],str(i),T,"data")==200
assert proof(db,0,K[0],"0",T,"data")==401
assert proof(db,0,K[0],"full",T,"data")==429
assert not db.execute("SELECT 1 FROM request_nonces WHERE nonce='full'").fetchone()
for i in range(12):assert proof(db,0,K[0],"control"+str(i),T,"control")==200
assert proof(db,0,K[0],"more",T,"control")==429
assert proof(db,1,K[1],"independent",T,"data")==200
# Replacement key is eligible in this synthetic model after rotation; same
# Member counter, not a key-local counter, and no new budget.
with tx(db):
    db.execute("UPDATE member_authorization_keys SET key_state='retired' WHERE member_id=?",(M[0],))
    addkey(db,M[0],ident(100001),"active",b"z"*32)
assert proof(db,0,ident(100001),"rotated",T,"data")==429
assert proof(db,0,ident(100001),"next-minute",T+60,"data")==200
assert usage(db,0)[1:3]==(1,0)
assert db.execute("SELECT count(*) FROM request_nonces WHERE member_id=?",(M[0],)).fetchone()==(73,)
rejects(db,"UPDATE member_resource_windows SET data_count=0 WHERE member_id=?",(M[0],))
rejects(db,"UPDATE member_resource_windows SET data_count=61 WHERE member_id=?",(M[0],))
rejects(db,"UPDATE member_resource_windows SET minute_bucket=minute_bucket-1 WHERE member_id=?",(M[0],))
db.close()

db=connect();seed(db,1,3)
# Same ID exact retry consumes no daily budget/storage even at quota.
with tx(db):db.execute("UPDATE member_resource_windows SET new_appends=120 WHERE member_id=?",(M[0],))
assert append(db,0,mid(T-1,1),b"xxx",T)==(200,(str(BIG),T-1))
assert append(db,0,mid(T-1,1),b"yyy",T)[0]==409
assert append(db,0,mid(T,9),b"x",T)==(429,"daily")
assert facts(db)[3:5]==(1,3)
assert append(db,1,mid(T,9),b"x",T)[0]==201
assert usage(db,0)[4]==120 and usage(db,1)[4]==1
tomorrow=(T//86400+1)*86400
assert append(db,0,mid(tomorrow,9),b"x",tomorrow)[0]==201
assert usage(db,0)[4]==1
check_counts(db);db.close()

# New append rollback leaves daily charge, message, counters and head unchanged;
# a previously admitted proof remains spent.
for fail in (1,2,3):
    db=connect();seed(db,1,3)
    assert proof(db,0,K[0],"prior-proof",T,"data")==200
    before=facts(db),usage(db,0)
    try:append(db,0,mid(T,9),b"new",T,fail)
    except Fault:pass
    else:raise AssertionError("missing append rollback")
    assert (facts(db),usage(db,0))==before
    assert proof(db,0,K[0],"prior-proof",T,"data")==401
    assert append(db,0,mid(T,9),b"new",T)[0]==201
    assert usage(db,0)[4]==1
    check_counts(db);db.close()

# Structural metadata and payload caps, independent of application model.
db=connect();seed(db)
with tx(db):
    for i in range(5):
        db.execute("INSERT INTO members VALUES (?,?,'active')",(ident(100003+i*2),ident(100004+i*2)))
assert db.execute("SELECT count(*) FROM members").fetchone()==(8,)
rejects(db,"INSERT INTO members VALUES (?,?,'active')",(ident(100013),ident(100014)))
with tx(db):
    for i in range(63):addkey(db,M[0],ident(200000+i),"retired",bytes([i])*32)
rejects(db,"INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)",(M[0],ident(300000),b"z"*32,str(T)))
assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE member_id=?",(M[0],)).fetchone()==(64,)
assert db.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[0],K[0])).fetchone()==("active",)
with tx(db):db.execute("INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,1,?)",(ident(400001),M[0],b"\x01"+bytes(4158),str(T),ident(400010),ident(400020)))
rejects(db,"INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,1,?)",(ident(400002),M[0],b"\x01"+bytes(4158),str(T),ident(400011),ident(400020)))
with tx(db):db.execute("UPDATE push_subscriptions SET token_protected=?,generation=? WHERE subscription_id=?",(b"\x01"+bytes([2])*4158,ident(400012),ident(400001)))
for data in [b"",b"x"*65537]:rejects(db,"INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(BIG),M[0],mid(T,99),data,"x",T))
check_counts(db);db.close()

# Two real SQLite connections contend at each last slot. Historical fixtures
# seed a synthetic retained log; no claim that those rows were live admissions.
def race(path,ops):
    barrier=threading.Barrier(2)
    def run(op):
        db=connect(path)
        try:
            barrier.wait(timeout=15)
            return op(db)
        finally:db.close()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        a,b=[pool.submit(run,op) for op in ops]
        return a.result(timeout=30),b.result(timeout=30)
with tempfile.TemporaryDirectory() as tmp:
    path=str(Path(tmp)/"proof.sqlite")
    db=connect(path);seed(db)
    with tx(db):db.execute("UPDATE member_resource_windows SET data_count=59 WHERE member_id=?",(M[0],))
    db.close()
    a,b=race(path,[lambda db:proof(db,0,K[0],"a",T,"data"),lambda db:proof(db,0,K[0],"b",T,"data")])
    assert sorted([a,b])==[200,429]
    db=connect(path);assert usage(db,0)[1]==60;assert db.execute("SELECT count(*) FROM request_nonces").fetchone()==(1,);db.close()
    path=str(Path(tmp)/"day.sqlite")
    db=connect(path);seed(db)
    with tx(db):db.execute("UPDATE member_resource_windows SET new_appends=119 WHERE member_id=?",(M[0],))
    db.close()
    a,b=race(path,[lambda db:append(db,0,mid(T,20001),b"a",T),lambda db:append(db,0,mid(T,20002),b"b",T)])
    assert sorted([a[0],b[0]])==[201,429]
    db=connect(path);assert usage(db,0)[4]==120 and facts(db)[3]==1;check_counts(db);db.close()
    for name,n,size in [("bytes",255,65536),("rows",9999,1)]:
        path=str(Path(tmp)/(name+".sqlite"))
        db=connect(path);seed(db,n,size);db.close()
        a,b=race(path,[lambda db:append(db,1,mid(T,20001),b"a"*size,T),lambda db:append(db,2,mid(T,20002),b"b"*size,T)])
        assert sorted([a[0],b[0]])==[201,429]
        db=connect(path);assert facts(db)[3:5]==(n+1,(n+1)*size)
        assert usage(db,1)[4]+usage(db,2)[4]==1
        check_counts(db)
        # Direct bypass is rejected by counter backstop; old rows untouched.
        before=facts(db)
        rejects(db,"INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(BIG+n+1),M[0],mid(T,20003),b"c"*size,"x",T))
        assert facts(db)==before
        # The old prefix may be reclaimed only at its exact natural expiry.
        assert append(db,0,mid(T+R-2,20004),b"n"*size,T+R-2)==(429,"capacity")
        assert facts(db)[3]==n+1
        assert append(db,0,mid(T+R-1,20005),b"n"*size,T+R-1)[0]==201
        assert facts(db)[3:5]==(2,2*size)
        check_counts(db);db.close()
print("PASS CDA-RL-001 SQLite design witness: independent lanes and nonce atomicity, rotation does not reset quota, daily/retry accounting, 3 injected append rollbacks plus proof rollback, payload/roster/key/Push constraints, exact retained row/byte counters, 4 real two-connection last-slot contention cases, expiry reclaims capacity without early eviction.")
print("NOT_RUN actual authenticated provider, namespace reservation coordinator, physical storage/cost, ingress/abuse and deployment qualification.")
