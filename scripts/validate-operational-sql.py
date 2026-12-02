"""AC-04: local two-store SQLite continuity witness, NOT a distributed gate.
All data synthetic. Separate files illustrate transaction failure windows;
they do not demonstrate independent Cloudflare rollback domains or fencing.
"""
from pathlib import Path
import tempfile, sqlite3, hashlib, json, concurrent.futures, threading
from contextlib import contextmanager
BIG=9007199254740993
def db(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=10)
    c.execute("PRAGMA foreign_keys=ON")
    return c
@contextmanager
def tx(c):
    c.execute("BEGIN IMMEDIATE")
    try:yield
    except BaseException:c.rollback();raise
    else:c.commit()
def cut(c):
    logical={
        "scope":c.execute("SELECT scope FROM state").fetchone()[0],
        "state":c.execute("SELECT head,nonce_count,closed FROM state").fetchone(),
        "log":c.execute("SELECT seq,payload FROM log ORDER BY length(seq),seq").fetchall(),
        "nonces":c.execute("SELECT nonce FROM nonces ORDER BY nonce").fetchall()
    }
    return hashlib.sha256(json.dumps(logical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def init(a,c):
    c.executescript("""CREATE TABLE state(scope TEXT PRIMARY KEY,head TEXT,nonce_count INTEGER,closed INTEGER);
       CREATE TABLE log(seq TEXT PRIMARY KEY,payload TEXT NOT NULL);
       CREATE TABLE nonces(nonce TEXT PRIMARY KEY);
       CREATE TABLE marker(ticket TEXT PRIMARY KEY,fence TEXT,revision TEXT,pre TEXT,post TEXT);
       INSERT INTO state VALUES ('scope','9007199254740993',0,0);""")
    a.executescript("""CREATE TABLE authority(scope TEXT PRIMARY KEY,fence TEXT,revision TEXT,digest TEXT,phase TEXT,ticket TEXT,execution TEXT);
       CREATE TABLE reservation(id TEXT PRIMARY KEY,live INTEGER);
       INSERT INTO reservation VALUES ('scope',1);
       INSERT INTO reservation VALUES ('retired',0);""")
    a.execute("INSERT INTO authority VALUES ('scope',?,?,?,'idle',NULL,NULL)",(str(BIG),str(BIG),cut(c)))
def row(a):return a.execute("SELECT fence,revision,digest,phase,ticket,execution FROM authority").fetchone()
def begin(a,fence,revision,pre,ticket,execution):
    with tx(a):
        if row(a)!=(fence,revision,pre,"idle",None,None):return False
        if a.execute("SELECT live FROM reservation WHERE id='scope'").fetchone()!=(1,):return False
        a.execute("UPDATE authority SET phase='outstanding',ticket=?,execution=?",(ticket,execution))
        return True
def local(a,c,fence,revision,pre,ticket,execution,kind,fail=False):
    # Test-only serial gate: no administrator may release an outstanding
    # ticket. This is not a claim of cross-store atomic fencing on a network.
    with tx(c):
        if row(a)!=(fence,revision,pre,"outstanding",ticket,execution) or cut(c)!=pre:return False
        if c.execute("SELECT 1 FROM marker WHERE ticket=? AND fence=? AND revision=?",(ticket,fence,revision)).fetchone():return False
        if kind=="proof":
            c.execute("INSERT INTO nonces VALUES (?)",(ticket,))
            c.execute("UPDATE state SET nonce_count=nonce_count+1")
        elif kind=="append":
            h=int(c.execute("SELECT head FROM state").fetchone()[0])+1
            c.execute("INSERT INTO log VALUES (?,?)",(str(h),"synthetic"))
            c.execute("UPDATE state SET head=?",(str(h),))
        elif kind=="close":c.execute("UPDATE state SET closed=1")
        elif kind!="snapshot":raise AssertionError(kind)
        post=cut(c)
        c.execute("DELETE FROM marker") # only current local witness, no history
        c.execute("INSERT INTO marker VALUES (?,?,?,?,?)",(ticket,fence,revision,pre,post))
        if fail:raise RuntimeError("injected local rollback")
    return post
def finalize(a,c,fence,revision,pre,ticket,execution,post):
    with tx(a):
        if row(a)!=(fence,revision,pre,"outstanding",ticket,execution):return False
        if c.execute("SELECT ticket,fence,revision,pre,post FROM marker").fetchone()!=(ticket,fence,revision,pre,post) or cut(c)!=post:return False
        a.execute("UPDATE authority SET revision=?,digest=?,phase='idle',ticket=NULL,execution=NULL",(str(int(revision)+1),post))
        return True
def resume(a,c):
    f,r,d,p,t,e=row(a)
    return p=="idle" and t is None and e is None and d==cut(c) and a.execute("SELECT live FROM reservation WHERE id='scope'").fetchone()==(1,)
def scenario(path,phase):
    ap=path/("a-"+phase+".sqlite");cp=path/("c-"+phase+".sqlite")
    a=db(ap);c=db(cp);init(a,c)
    f,r,pre,*_=row(a)
    assert resume(a,c)
    # Backup before the accepted proof; a later historical restore cannot
    # satisfy the current authority even when SQLite reports integrity OK.
    old=db(path/("old-"+phase+".sqlite"));c.backup(old)
    assert begin(a,f,r,pre,"proof","writer")
    assert not begin(a,f,r,pre,"takeover","other")
    if phase=="before-local":
        assert not resume(a,c)
        a.close();c.close();a=db(ap);c=db(cp)
        assert not resume(a,c) and not begin(a,f,r,pre,"takeover","other")
        assert c.execute("SELECT nonce_count FROM state").fetchone()==(0,)
    elif phase=="local-rollback":
        try:local(a,c,f,r,pre,"proof","writer","proof",True)
        except RuntimeError:pass
        else:raise AssertionError("fault missing")
        assert cut(c)==pre and not resume(a,c)
        assert not begin(a,f,r,pre,"takeover","other")
    else:
        post=local(a,c,f,r,pre,"proof","writer","proof")
        assert post and post!=pre and not resume(a,c)
        assert c.execute("SELECT nonce_count FROM state").fetchone()==(1,)
        if phase=="after-local":
            a.close();c.close();a=db(ap);c=db(cp)
            assert not resume(a,c) and not begin(a,f,r,pre,"takeover","other")
            assert c.execute("SELECT nonce_count FROM state").fetchone()==(1,)
        else:
            assert not finalize(a,c,f,r,pre,"proof","wrong",post)
            assert not finalize(a,c,f,r,pre,"proof","writer","0"*64)
            assert finalize(a,c,f,r,pre,"proof","writer",post)
            assert not finalize(a,c,f,r,pre,"proof","writer",post)
            # Lost finalize response: no replay/old grant; fresh verified cut
            # can continue, without refunding the committed admission.
            a.close();c.close();a=db(ap);c=db(cp)
            assert resume(a,c) and not resume(a,old)
            assert not local(a,c,f,r,pre,"proof","writer","append")
            f2,r2,d2,*_=row(a);assert int(r2)==BIG+1
            assert begin(a,f2,r2,d2,"append","new-writer")
            new=local(a,c,f2,r2,d2,"append","new-writer","append")
            assert finalize(a,c,f2,r2,d2,"append","new-writer",new)
            assert c.execute("SELECT head,nonce_count FROM state").fetchone()==(str(BIG+1),1)
            assert not resume(a,old)
    assert a.execute("SELECT count(*) FROM reservation").fetchone()==(2,)
    assert a.execute("SELECT live FROM reservation WHERE id='scope'").fetchone()==(1,)
    assert c.execute("PRAGMA integrity_check").fetchone()==("ok",)
    old.close();a.close();c.close()
with tempfile.TemporaryDirectory() as td:
    path=Path(td)
    for phase in ["before-local","local-rollback","after-local","after-finalize"]:scenario(path,phase)
    ap=path/"race-authority.sqlite";cp=path/"race-circle.sqlite";a=db(ap);c=db(cp);init(a,c)
    f,r,pre,*_=row(a);barrier=threading.Barrier(2)
    def contender(i):
        d=db(ap)
        try:
            barrier.wait(timeout=5)
            return begin(d,f,r,pre,"ticket-"+str(i),"writer-"+str(i))
        finally:d.close()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        outcomes=list(pool.map(contender,range(2)))
    assert sorted(outcomes)==[False,True]
    winner=outcomes.index(True);ticket="ticket-"+str(winner);execution="writer-"+str(winner)
    assert not local(a,c,f,r,pre,ticket,"other","close")
    post=local(a,c,f,r,pre,ticket,execution,"close")
    assert not local(a,c,f,r,pre,ticket,execution,"close")
    assert finalize(a,c,f,r,pre,ticket,execution,post)
    assert c.execute("SELECT closed FROM state").fetchone()==(1,)
    assert resume(a,c) and not local(a,c,f,r,pre,ticket,execution,"append")
    # Namespace uncertainty denies even an otherwise matching cut.
    a.execute("UPDATE reservation SET live=0 WHERE id='scope'")
    assert not resume(a,c)
    a.close();c.close()
print("PASS AC-04 two-store SQLite design: four interrupted/restart phases, actual two-connection exclusive-ticket race, exact >2^53 revision, committed nonce preservation, old image and stale execution denial, no timeout takeover.")
print("NOT_RUN actual independent authority, distributed execution fence, cross-store commit protocol, Cloudflare recovery/alarms and operational qualification.")
