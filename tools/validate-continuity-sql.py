"""AC-03 real SQLite design transactions; not authenticated HTTP, MLS, or point-validation qualification."""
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
def append(db,i,k,id,body,at_head,now,fail=False):
    with tx(db):
        state,head,floor,rows,used,last=facts(db)
        if state!="active":return 410,"circle_closed"
        if db.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[i],k)).fetchone()!=("active",):return 403,"inactive"
        purge(db,now)
        state,head,floor,rows,used,last=facts(db)
        match=db.execute("SELECT sequence,payload,stored_at FROM messages WHERE sender_member_id=? AND message_id=?",(M[i],id)).fetchone()
        if match:
            return (200,(match[0],match[2])) if match[1]==body and int(at_head)==int(match[0])-1 else (409,"message_id_conflict")
        issued=int(id.split(".")[1])
        if now>=issued+86400:return 410,"message_id_expired"
        if issued>now+60:return 400,"invalid_request"
        if int(at_head)<int(head):return 409,"head_changed"
        if int(at_head)>int(head):return 400,"invalid_request"
        u=usage(db,i);day=now//86400;daily=u[4] if day==u[3] else 0
        if rows>=N or used+len(body)>B or daily>=120:return 429,"quota"
        seq=str(int(head)+1)
        db.execute("UPDATE member_resource_windows SET day_bucket=?,new_appends=? WHERE member_id=?",(day,daily+1,M[i]))
        db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(seq,M[i],id,body,"synthetic-digest",now))
        if fail:raise Fault()
        db.execute("UPDATE circle_meta SET head_sequence=? WHERE singleton=1",(seq,))
        return 201,(seq,now)
def register(db,i,old,new,public,now,fail=False):
    with tx(db):
        if facts(db)[0]!="active":return 410,"circle_closed"
        if db.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[i],old)).fetchone()!=("active",):return 403,"inactive"
        pending=db.execute("SELECT new_key_id,old_key_id,expires_at FROM authorization_key_rotations WHERE member_id=? AND rotation_state='pending'",(M[i],)).fetchone()
        if pending and now>=int(pending[2]):
            db.execute("UPDATE authorization_key_rotations SET rotation_state='expired' WHERE member_id=? AND new_key_id=?",(M[i],pending[0]))
            db.execute("UPDATE member_authorization_keys SET key_state='expired' WHERE member_id=? AND key_id=?",(M[i],pending[0]))
            pending=None
        prior=db.execute("SELECT public_key,key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[i],new)).fetchone()
        if prior==(public,"pending") and pending and pending[:2]==(new,old):return 200,int(pending[2])
        if prior or db.execute("SELECT 1 FROM member_authorization_keys WHERE public_key=?",(public,)).fetchone():return 409,"authorization_key_rotation_conflict"
        if pending:return 409,"authorization_key_rotation_pending"
        if db.execute("SELECT count(*) FROM member_authorization_keys WHERE member_id=?",(M[i],)).fetchone()[0]>=64:return 409,"key_budget_exhausted"
        addkey(db,M[i],new,"pending",public)
        if fail:raise Fault()
        db.execute("INSERT INTO authorization_key_rotations(member_id,new_key_id,old_key_id,rotation_state,created_at,expires_at) VALUES (?,?,?,'pending',?,?)",(M[i],new,old,str(now),str(now+3600)))
        return 201,now+3600
def rejects(db,sql,args=()):
    try:
        with tx(db):db.execute(sql,args)
    except sqlite3.IntegrityError:return
    raise AssertionError("expected SQL constraint rejection")
def race(path,operations):
    barrier=threading.Barrier(len(operations))
    def run(op):
        db=connect(path)
        try:
            barrier.wait(timeout=10)
            return op(db)
        finally:db.close()
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(operations)) as pool:
        return list(pool.map(run,operations))
with tempfile.TemporaryDirectory() as tmp:
    path=str(Path(tmp)/"conditional.sqlite")
    db=connect(path);seed(db)
    original_head=facts(db)[1]
    # Two members stage a record for the same immutable successor slot.
    # Pre-admission survives either transaction outcome.
    ids=[mid(T,601),mid(T,602)]; bodies=[b"opaque-A",b"opaque-B"]
    for i in range(2):assert proof(db,i,K[i],"race-"+str(i),T,"data")==200
    outcomes=race(path,[lambda c,i=i:append(c,i,K[i],ids[i],bodies[i],original_head,T) for i in range(2)])
    assert sorted(x[0] for x in outcomes)==[201,409],outcomes
    winner=next(i for i,x in enumerate(outcomes) if x[0]==201);loser=1-winner
    assert outcomes[loser]==(409,"head_changed")
    assert facts(db)[1]==str(BIG) and int(facts(db)[1])>2**53
    assert usage(db,winner)[4]==1 and usage(db,loser)[4]==0
    assert usage(db,0)[1]==usage(db,1)[1]==1
    assert db.execute("SELECT count(*) FROM request_nonces").fetchone()==(2,)
    check_counts(db)
    # A later accepted record advances head; exact winner retry still returns
    # original receipt. Old loser ciphertext/ID cannot be retargeted by a
    # conforming client; provider sees opaque bytes and cannot detect that
    # client violation, so we never exercise retarget as a legitimate retry.
    assert proof(db,loser,K[loser],"fresh-2",T+1,"data")==200
    second=append(db,loser,K[loser],mid(T+1,603),b"fresh-attempt",str(BIG),T+1)
    assert second==(201,(str(BIG+1),T+1))
    assert proof(db,winner,K[winner],"retry",T+1,"data")==200
    assert append(db,winner,K[winner],ids[winner],bodies[winner],original_head,T+1)==(200,outcomes[winner][1])
    assert append(db,winner,K[winner],ids[winner],bodies[winner],str(BIG),T+1)==(409,"message_id_conflict")
    assert append(db,winner,K[winner],ids[winner],b"changed",original_head,T+1)==(409,"message_id_conflict")
    assert append(db,loser,K[loser],ids[loser],bodies[loser],original_head,T+1)==(409,"head_changed")
    assert append(db,loser,K[loser],mid(T+1,604),b"x",str(BIG+2),T+1)==(400,"invalid_request")
    head=facts(db)[1];before=facts(db);daily=usage(db,loser)[4]
    assert proof(db,loser,K[loser],"fault",T+1,"data")==200
    try:append(db,loser,K[loser],mid(T+1,605),b"rollback",head,T+1,True)
    except Fault:pass
    else:raise AssertionError("missing injection")
    assert facts(db)==before and usage(db,loser)[4]==daily
    assert db.execute("SELECT count(*) FROM request_nonces WHERE nonce='fault'").fetchone()==(1,)
    assert append(db,winner,K[winner],ids[winner],bodies[winner],original_head,T+R)==(410,"message_id_expired")
    assert facts(db)[1]==head and facts(db)[2]==str(BIG+1)
    check_counts(db)
    with tx(db):
        db.execute("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence",(T+R,))
        db.execute("UPDATE members SET member_state='departed' WHERE member_id=?",(M[loser],))
        db.execute("UPDATE member_authorization_keys SET key_state='revoked' WHERE member_id=?",(M[loser],))
    assert append(db,winner,K[winner],mid(T+R,606),b"x",head,T+R)==(410,"circle_closed")
    assert facts(db)[1]==head
    db.close()

    path=str(Path(tmp)/"key-continuity.sqlite")
    db=connect(path);seed(db)
    # Reuse of another active or one's own key bytes is a conflict.
    pubs=[db.execute("SELECT public_key FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[i],K[i])).fetchone()[0] for i in range(2)]
    for p in pubs:assert register(db,0,K[0],ident(701),p,T)==(409,"authorization_key_rotation_conflict")
    fresh=bytes([211])*32; new=[ident(702),ident(703)]
    for i in range(2):assert proof(db,i,K[i],"rotation-"+str(i),T,"control")==200
    outcomes=race(path,[lambda c,i=i:register(c,i,K[i],new[i],fresh,T) for i in range(2)])
    assert sorted(x[0] for x in outcomes)==[201,409],outcomes
    winner=next(i for i,x in enumerate(outcomes) if x[0]==201);loser=1-winner
    assert db.execute("SELECT count(*) FROM member_authorization_keys WHERE public_key=?",(fresh,)).fetchone()==(1,)
    assert register(db,winner,K[winner],new[winner],fresh,T+1)==(200,T+3600)
    assert register(db,winner,K[winner],new[winner],bytes([212])*32,T+1)==(409,"authorization_key_rotation_conflict")
    assert register(db,winner,K[winner],ident(704),bytes([212])*32,T+1)==(409,"authorization_key_rotation_pending")
    rejects(db,"UPDATE member_authorization_keys SET public_key=? WHERE member_id=? AND key_id=?",(bytes([213])*32,M[winner],new[winner]))
    rejects(db,"UPDATE member_authorization_keys SET key_id=? WHERE member_id=? AND key_id=?",(ident(705),M[winner],new[winner]))
    rejects(db,"UPDATE member_authorization_keys SET registered_at='changed' WHERE member_id=? AND key_id=?",(M[winner],new[winner]))
    rejects(db,"INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)",(M[loser],ident(706),fresh,str(T)))
    rejects(db,"INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)",(M[loser],ident(707),"x"*32,str(T)))
    assert register(db,winner,K[winner],new[winner],fresh,T+3600)==(409,"authorization_key_rotation_conflict")
    assert db.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[winner],new[winner])).fetchone()==("expired",)
    assert register(db,loser,K[loser],ident(708),fresh,T+3600)==(409,"authorization_key_rotation_conflict")
    # New key insertion and pending record must be one transaction.
    try:register(db,loser,K[loser],ident(709),bytes([214])*32,T+3600,True)
    except Fault:pass
    else:raise AssertionError("missing injection")
    assert not db.execute("SELECT 1 FROM member_authorization_keys WHERE public_key=?",(bytes([214])*32,)).fetchone()
    assert register(db,loser,K[loser],ident(709),bytes([214])*32,T+3600)==(201,T+7200)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.close()
print("PASS AC-03 SQLite: real two-connection same-slot and key-publication races, >2^53 head, retained retry precedence, proof/append quota conservation, rollback, expiry/closure, cross-Member public-key uniqueness, immutable key identity/material, expired-key reuse denial. NOT_RUN real provider, point validation or MLS.")
