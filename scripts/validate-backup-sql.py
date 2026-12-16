"""CDA-BR-001 design witness using real SQLite backup copies.
This is NOT a deployed authority, cross-store commit protocol or cloud PITR.
The independent ledger is a local test double in a separate SQLite file.
"""
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import contextlib

ROOT=Path(__file__).resolve().parent.parent
P=json.loads((ROOT/"protocol/fixtures/circle-provision-provider-regression.json").read_text())
SCHEMA=(ROOT/"providers/cloudflare/schema.sql").read_text()
R=7776000
T=P["issuedAt"]+300
BIG=9007199254740993
M=[r["memberID"] for r in P["roster"]]
K=[r["authorizationKey"]["keyID"] for r in P["roster"]]
def ident(n):
    return base64.urlsafe_b64encode(n.to_bytes(16,"big")).decode().rstrip("=")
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
def clone(db,path):
    dest=connect(path);db.backup(dest);return dest
def normalized(v):
    return {"blobHex":v.hex()} if isinstance(v,bytes) else v
def cut(db):
    # All schema objects and all user table rows, not just head or timestamp.
    # Deterministic witness encoding, NOT a normative production state format.
    objects=db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()
    tables={}
    for kind,name,_,_ in objects:
        if kind=="table":
            rows=[[normalized(v) for v in row] for row in db.execute('SELECT * FROM "'+name.replace('"','""')+'"')]
            tables[name]=sorted(rows,key=lambda x:json.dumps(x,sort_keys=True,separators=(",",":")))
    return hashlib.sha256(json.dumps({"schema":objects,"tables":tables},sort_keys=True,separators=(",",":")).encode()).hexdigest()
def seed(db):
    db.executescript(SCHEMA)
    d={k:v for k,v in P.items() if k not in ("rosterCommitment","formationContextCommitment")}
    with tx(db):
        db.execute("""INSERT INTO circle_meta(singleton,circle_state,circle_id,formation_id,formation_profile,provider_origin,creator_member_id,formation_issued_at,formation_expires_at,formation_outcome,formation_context_commitment,formation_descriptor_jcs,roster_commitment,created_at)
          VALUES(1,'pending',?,?,?,?,?,?,?,'pending',?,?,?,?)""",
          (P["circleID"],P["formationID"],P["formationProfile"],P["providerOrigin"],P["creatorMemberID"],P["issuedAt"],P["expiresAt"],P["formationContextCommitment"],json.dumps(d,sort_keys=True,separators=(",",":")).encode(),P["rosterCommitment"],str(P["issuedAt"])))
        db.execute("INSERT INTO formation_tombstone VALUES (?)",(P["circleID"],))
        for i,r in enumerate(P["roster"]):
            db.execute("INSERT INTO members VALUES (?,?,'pending')",(M[i],K[i]))
            db.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'pending',?)",(M[i],K[i],base64.urlsafe_b64decode(r["authorizationKey"]["publicKey"]+"="),str(T)))
            db.execute("INSERT INTO formation_confirmations VALUES (?,?,?,?,?)",(M[i],K[i],P["formationID"],P["rosterCommitment"],T))
            db.execute("INSERT INTO member_resource_windows VALUES (?,?,0,0,?,0)",(M[i],T//60,T//86400))
        db.execute("UPDATE members SET member_state='active'")
        db.execute("UPDATE member_authorization_keys SET key_state='active'")
        db.execute("UPDATE circle_meta SET circle_state='active',formation_outcome='activated',head_sequence=?,retention_floor=?,last_retention_second=?",(str(BIG-1),str(BIG),T))
        for i,stored in enumerate([T,T+1]):
            payload=b"synthetic-"+bytes([i])
            db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?)",(str(BIG+i),M[0],"m1."+str(stored)+"."+ident(i+1),payload,hashlib.sha256(payload).hexdigest(),stored))
            db.execute("UPDATE circle_meta SET head_sequence=?,last_retention_second=?",(str(BIG+i),stored))
        db.execute("INSERT INTO push_subscriptions VALUES (?,?, 'apns', ?, 'generic-alert', ?,?,1,?)",(ident(51),M[0],b"\x01"+bytes(4158),str(T),ident(52),ident(53)))
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
def meta(db):
    return db.execute("SELECT circle_state,head_sequence,retention_floor,closed_at,final_head,last_retention_second,retained_message_count,retained_payload_bytes FROM circle_meta").fetchone()
def mark_uncertain(authority):
    with tx(authority):authority.execute("UPDATE witness SET unresolved=1,phase='quarantined'")
def publish(authority,db,revision):
    # Test-only explicit two-store handoff. A failed/interrupted handoff leaves
    # unresolved=1 and denies admission. No real atomic cross-store claim.
    with tx(authority):
        authority.execute("UPDATE witness SET digest=?,revision=?,clock=?,unresolved=0",(cut(db),revision,meta(db)[5]))
def fence(authority):
    with tx(authority):
        n=int(authority.execute("SELECT fence FROM witness").fetchone()[0])+1
        authority.execute("UPDATE witness SET fence=?,phase='quarantined'",(str(n),))
        return str(n)
def candidate(authority,db,session,now):
    row=authority.execute("SELECT fence,phase,unresolved,digest,clock,ledger_certain FROM witness").fetchone()
    if row is None:return False
    f,p,u,d,clock,certain=row
    reserved=authority.execute("SELECT live FROM reservations WHERE circle_id=?",(P["circleID"],)).fetchone()
    return (p=="quarantined" and u==0 and certain==1 and f==session and reserved==(1,) and now>=clock
            and meta(db) is not None and meta(db)[5]==clock and cut(db)==d
            and db.execute("PRAGMA integrity_check").fetchone()==("ok",) and not db.execute("PRAGMA foreign_key_check").fetchall())
class Fault(Exception):pass
def clean(db,now,fail=False):
    with tx(db):
        state,h,f,closed,final,last,_,_=meta(db)
        assert now>=last
        expired=db.execute("SELECT sequence FROM messages WHERE stored_at<=? ORDER BY length(sequence),sequence",(now-R,)).fetchall()
        for i,(seq,) in enumerate(expired):assert int(seq)==int(f)+i
        db.execute("DELETE FROM messages WHERE stored_at<=?",(now-R,))
        db.execute("UPDATE circle_meta SET retention_floor=?,last_retention_second=?",(str(int(f)+len(expired)),now))
        db.execute("DELETE FROM push_subscriptions")
        # Existing proof/receipt deadlines retained exactly. This witness
        # prunes expired nonces only; actual terminal retirement is prior suite.
        for member,key,nonce,expiry in db.execute("SELECT member_id,key_id,nonce,expires_at FROM request_nonces").fetchall():
            if now>int(expiry):db.execute("DELETE FROM request_nonces WHERE member_id=? AND key_id=? AND nonce=?",(member,key,nonce))
        if fail:raise Fault()
    assert db.execute("SELECT count(*),coalesce(sum(length(payload)),0) FROM messages").fetchone()==meta(db)[6:8]
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
def resume(authority,db,session,now,fail=False):
    if not candidate(authority,db,session,now):return False
    # Fence is still held by the test. Mark the cross-store interval uncertain
    # before cleanup; no release during a fault. A real protocol is NOT_RUN.
    mark_uncertain(authority)
    try:clean(db,now,fail)
    except Fault:return False
    with tx(authority):
        f,revision=authority.execute("SELECT fence,revision FROM witness").fetchone()
        if f!=session:return False
        authority.execute("UPDATE witness SET digest=?,revision=?,clock=?,unresolved=0,phase='serving' WHERE fence=?",(cut(db),str(int(revision)+1),now,session))
    return True
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    live=connect(path/"live.sqlite");seed(live)
    auth=connect(path/"separate-authority.sqlite")
    auth.executescript("""CREATE TABLE witness(fence TEXT NOT NULL,revision TEXT NOT NULL,phase TEXT NOT NULL,unresolved INTEGER NOT NULL,digest TEXT NOT NULL,clock INTEGER NOT NULL,ledger_certain INTEGER NOT NULL);
       CREATE TABLE reservations(circle_id TEXT PRIMARY KEY,live INTEGER NOT NULL);""")
    auth.execute("INSERT INTO witness VALUES (?,?, 'serving',0,?,?,1)",(str(BIG),str(BIG),cut(live),meta(live)[5]))
    auth.execute("INSERT INTO reservations VALUES (?,1)",(P["circleID"],))
    auth.execute("INSERT INTO reservations VALUES ('previous-retired-id',0)")
    old=clone(live,path/"old-active.sqlite")
    # Later accepted nonce, budget, key rotation and closure are committed
    # even if response was lost. All must be reflected in current authority.
    mark_uncertain(auth)
    newkey=ident(61)
    with tx(live):
        live.execute("INSERT INTO request_nonces VALUES (?,?,?,?,?)",(M[0],K[0],ident(62),str(T+300),str(T+2)))
        live.execute("UPDATE member_resource_windows SET data_count=1,new_appends=2 WHERE member_id=?",(M[0],))
        live.execute("UPDATE member_authorization_keys SET key_state='retired' WHERE member_id=? AND key_id=?",(M[1],K[1]))
        live.execute("INSERT INTO member_authorization_keys(member_id,key_id,algorithm,public_key,key_state,registered_at) VALUES (?,?,'ed25519',?,'active',?)",(M[1],newkey,bytes([7])*32,str(T+2)))
        live.execute("UPDATE circle_meta SET circle_state='closed',closed_at=?,final_head=head_sequence,last_retention_second=?",(T+2,T+2))
        live.execute("UPDATE members SET member_state='departed' WHERE member_id=?",(M[0],))
        live.execute("UPDATE member_authorization_keys SET key_state='revoked' WHERE member_id=?",(M[0],))
        live.execute("INSERT INTO leave_receipts VALUES (?,?,?,?)",(M[0],K[0],T+2,T+2+86400))
        live.execute("DELETE FROM push_subscriptions")
    g=fence(auth)
    assert not candidate(auth,live,g,T+3) # uncertain cut despite committed data
    publish(auth,live,str(BIG+1))
    latest=clone(live,path/"latest-closed.sqlite")
    assert candidate(auth,latest,g,T+3)
    assert not candidate(auth,old,g,T+3)
    assert not candidate(auth,latest,str(BIG),T+3)
    assert not candidate(auth,latest,g,T+1)
    # A same-head altered cut, even with SQL integrity intact, is denied.
    tampered=clone(latest,path/"tampered.sqlite")
    with tx(tampered):tampered.execute("DELETE FROM request_nonces")
    assert meta(tampered)==meta(latest)
    assert not candidate(auth,tampered,g,T+3)
    tampered.close()
    with tx(auth):auth.execute("UPDATE witness SET ledger_certain=0")
    assert not candidate(auth,latest,g,T+3)
    with tx(auth):auth.execute("UPDATE witness SET ledger_certain=1")
    # Replacing a permanent tombstone with an empty ledger is not permission
    # to provision: missing reservation prevents the candidate's admission.
    with tx(auth):auth.execute("UPDATE reservations SET live=0 WHERE circle_id=?",(P["circleID"],))
    assert not candidate(auth,latest,g,T+3)
    with tx(auth):auth.execute("UPDATE reservations SET live=1 WHERE circle_id=?",(P["circleID"],))
    # Interrupted recovery rolls back local cleanup and preserves quarantine.
    pre=cut(latest)
    assert not resume(auth,latest,g,T+R,fail=True)
    assert cut(latest)==pre
    assert auth.execute("SELECT phase,unresolved FROM witness").fetchone()==("quarantined",1)
    assert not candidate(auth,latest,g,T+R)
    # Independently re-established exact latest cut under a newer fence.
    g2=fence(auth);publish(auth,latest,str(BIG+1))
    assert not candidate(auth,latest,g,T+R)
    assert resume(auth,latest,g2,T+R)
    assert meta(latest)[:6]==("closed",str(BIG+1),str(BIG+1),T+2,str(BIG+1),T+R)
    assert latest.execute("SELECT sequence,stored_at FROM messages").fetchall()==[(str(BIG+1),T+1)]
    assert latest.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[0],K[0])).fetchone()==("revoked",)
    assert latest.execute("SELECT key_state FROM member_authorization_keys WHERE member_id=? AND key_id=?",(M[1],K[1])).fetchone()==("retired",)
    assert latest.execute("SELECT receipt_expires_at FROM leave_receipts").fetchone()==(T+2+86400,)
    assert latest.execute("SELECT count(*) FROM push_subscriptions").fetchone()==(0,)
    assert auth.execute("SELECT count(*) FROM reservations").fetchone()==(2,)
    assert auth.execute("SELECT phase,unresolved FROM witness").fetchone()==("serving",0)
    # An additional stale historical restore cannot release a new fence.
    g3=fence(auth)
    assert not candidate(auth,old,g3,T+R)
    assert not candidate(auth,live,g3,T+R) # pre-expiry closed image
    assert candidate(auth,latest,g3,T+R)
    assert resume(auth,latest,g3,T+R+1)
    assert meta(latest)[:6]==("closed",str(BIG+1),str(BIG+2),T+2,str(BIG+1),T+R+1)
    assert latest.execute("SELECT count(*) FROM messages").fetchone()==(0,)
    for db in [latest,old,live,auth]:db.close()
print("PASS CDA-BR-001 SQLite design witness: real historical backup copies, separate authority file, uncertain commit/restore denial, same-head nonce tamper, stale fence/time/namespace denial, injected cleanup rollback, strict >2^53 expiry/head/closure conservation and no key/Push resurrection.")
print("NOT_RUN actual independent authority and atomic fencing, Cloudflare PITR and permissions, production cleanup/deletion/restore and security review.")
