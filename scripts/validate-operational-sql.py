#!/usr/bin/env python3
"""Independent SQLite design witness; synthetic proof/time/incident inputs.
No HTTP verification, full UInt64, native runtime fencing or deployed namespace.
One store models atomicity; it is not evidence of distributed coordination.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import base64, secrets, sqlite3, tempfile

@contextmanager
def tx(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.execute('COMMIT')
    except BaseException:
        db.execute('ROLLBACK')
        raise

# Immutable typed values stand for the exact already-admitted request inputs.
# No production wire parser or signature implementation is implied.
@dataclass(frozen=True)
class Snapshot:
    pass

@dataclass(frozen=True)
class Append:
    mid: str
    at: int
    body: bytes

def valid_operation(op):
    return type(op) is Snapshot or (
        type(op) is Append and type(op.mid) is str and bool(op.mid)
        and type(op.at) is int and op.at >= 0
        and type(op.body) is bytes and 0 < len(op.body) <= 65536)

SNAPSHOT = Snapshot()

class Lab:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS scopes(id TEXT PRIMARY KEY, circle TEXT NOT NULL UNIQUE, live INTEGER NOT NULL CHECK(live=1), r INTEGER NOT NULL, bytecap INTEGER NOT NULL, rowcap INTEGER NOT NULL, head INTEGER NOT NULL DEFAULT 0, floor INTEGER NOT NULL DEFAULT 1);
          CREATE TABLE IF NOT EXISTS nonces(scope TEXT, proof TEXT, PRIMARY KEY(scope,proof));
          CREATE TABLE IF NOT EXISTS records(scope TEXT, seq INTEGER, id TEXT, stored INTEGER, body BLOB, PRIMARY KEY(scope,seq), UNIQUE(scope,id));
        ''')
        self.volatile={};self.qualified=True
    @property
    def qualified(self):return self._qualified
    @qualified.setter
    def qualified(self,value):
        assert type(value) is bool
        if not value:self.volatile.clear()  # known loss invalidates old grants
        self._qualified=value
    def close(self): self.db.close();self.volatile.clear()
    # Draft.21 (CDA-E04): scope stands for the client FormationID; the lab
    # Provider generates the CircleID in the same cut. Only current records
    # exist and only the live ceiling (2) applies; no lifetime ledger.
    def provision(self,scope,proof,r,bytecap,rowcap,fail=False):
        if not self.qualified:return False
        assert 86460<r<=7776000 and bytecap>=65536 and rowcap>=1
        try:
            with tx(self.db):
                live,=self.db.execute('SELECT COUNT(*) FROM scopes').fetchone()
                if live>=2:return False
                circle=None
                while circle is None or self.db.execute('SELECT 1 FROM scopes WHERE circle=?',(circle,)).fetchone():
                    circle=base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip('=')
                self.db.execute('INSERT INTO scopes(id,circle,live,r,bytecap,rowcap) VALUES (?,?,1,?,?,?)',(scope,circle,r,bytecap,rowcap))
                self.db.execute('INSERT INTO nonces VALUES (?,?)',(scope,proof))
                if fail:raise RuntimeError('injected')
            return circle
        except (sqlite3.IntegrityError,RuntimeError):return False
    def circle(self,scope):
        row=self.db.execute('SELECT circle FROM scopes WHERE id=?',(scope,)).fetchone()
        return row[0] if row else None
    def circle_exists(self,circle):
        return self.db.execute('SELECT 1 FROM scopes WHERE circle=?',(circle,)).fetchone() is not None
    # Qualified retirement after the receipt/nonce contract: one cut removes
    # every current record of that Circle and releases its live slot.
    def retire(self,scope):
        with tx(self.db):
            self.db.execute('DELETE FROM records WHERE scope=?',(scope,))
            self.db.execute('DELETE FROM nonces WHERE scope=?',(scope,))
            return self.db.execute('DELETE FROM scopes WHERE id=?',(scope,)).rowcount==1
    def admit(self,scope,proof,binding,operation):
        if not valid_operation(operation) or not self.qualified or self.db.execute('SELECT live FROM scopes WHERE id=?',(scope,)).fetchone()!=(1,):return None
        try:
            with tx(self.db): self.db.execute('INSERT INTO nonces VALUES (?,?)',(scope,proof))
        except sqlite3.IntegrityError:return None
        # Copy into a lab-owned immutable value; never trust a caller-owned alias.
        admitted=SNAPSHOT if type(operation) is Snapshot else Append(operation.mid,operation.at,operation.body)
        token=object();self.volatile[token]=(scope,proof,binding,admitted);return token
    def execute(self,token,binding,now,operation,fail=False):
        grant=self.volatile.pop(token,None)
        if grant is None or grant[2]!=binding or not self.qualified:return 'denied'
        scope,proof,_,admitted=grant
        if not valid_operation(operation) or type(operation) is not type(admitted) or operation!=admitted:return 'denied'
        # Dispatch only from the admitted value, not separately supplied inputs.
        try:
            with tx(self.db):
                s=self.db.execute('SELECT live,r,bytecap,rowcap,head,floor FROM scopes WHERE id=?',(scope,)).fetchone()
                if not s or s[0]!=1:return 'denied'
                _,r,bytecap,rowcap,head,floor=s
                dead=self.db.execute('SELECT seq FROM records WHERE scope=? AND stored<=? ORDER BY seq',(scope,now-r)).fetchall()
                if dead:
                    assert dead==[(n,) for n in range(floor,floor+len(dead))]
                    self.db.execute('DELETE FROM records WHERE scope=? AND stored<=?',(scope,now-r))
                    floor+=len(dead);self.db.execute('UPDATE scopes SET floor=? WHERE id=?',(floor,scope))
                if type(admitted) is Snapshot:return (head,floor)
                mid,at,body=admitted.mid,admitted.at,admitted.body
                prior=self.db.execute('SELECT seq,body FROM records WHERE scope=? AND id=?',(scope,mid)).fetchone()
                if prior:return ('retry',prior[0]) if prior==(at+1,body) else 'conflict'
                if at!=head:return 'predecessor'
                n,b=self.db.execute('SELECT COUNT(*),COALESCE(SUM(length(body)),0) FROM records WHERE scope=?',(scope,)).fetchone()
                if n+1>rowcap or b+len(body)>bytecap:return 'capacity'
                self.db.execute('INSERT INTO records VALUES (?,?,?,?,?)',(scope,head+1,mid,now,body))
                self.db.execute('UPDATE scopes SET head=? WHERE id=?',(head+1,scope))
                if fail:raise RuntimeError('injected')
                return ('accepted',head+1)
        except RuntimeError:return 'rollback'
    def counts(self):return self.db.execute('SELECT COALESCE(SUM(live),0),COUNT(*) FROM scopes').fetchone()

with tempfile.TemporaryDirectory(prefix='cda-b3-sql-') as tmp:
    for i,r in enumerate([86461,172800,604800,2592000,7776000]):
        path=Path(tmp)/f'offer-{i}.sqlite';lab=Lab(path);T=1800000000
        assert not lab.provision('aborted','init',r,65536,2,fail=True)
        assert lab.counts()==(0,0) and lab.db.execute('SELECT COUNT(*) FROM nonces').fetchone()==(0,)
        assert lab.provision('circle','initial',r,65536,2)
        assert not lab.provision('circle','different-init',r,65536,2)
        one=Append('message-one',0,b'x'*65536)
        p=lab.admit('circle','proof1','append-one',one);assert p is not None
        assert lab.execute(p,'append-one',T,one,fail=True)=='rollback'
        assert lab.execute(p,'append-one',T,one)=='denied'
        assert lab.admit('circle','proof1','append-one',one) is None
        p=lab.admit('circle','proof2','append-one',one);assert lab.execute(p,'append-one',T,one)==('accepted',1)
        assert lab.execute(p,'append-one',T,one)=='denied'
        old=lab.admit('circle','proof3','snapshot',SNAPSHOT);lab.close();lab=Lab(path)
        assert lab.execute(old,'snapshot',T,SNAPSHOT)=='denied'
        assert lab.admit('circle','proof3','snapshot',SNAPSHOT) is None
        assert lab.execute(lab.admit('circle','proof4','append-one',one),'append-one',T+1,one)==('retry',1)
        two=Append('two',1,b'y')
        assert lab.execute(lab.admit('circle','proof5','append-two',two),'append-two',T+1,two)=='capacity'
        assert lab.execute(lab.admit('circle','proof6','snapshot',SNAPSHOT),'snapshot',T+r-1,SNAPSHOT)==(1,1)
        assert lab.execute(lab.admit('circle','proof7','snapshot',SNAPSHOT),'snapshot',T+r,SNAPSHOT)==(1,2)
        assert lab.db.execute('SELECT COUNT(*) FROM records').fetchone()==(0,)
        p=lab.admit('circle','proof8','snapshot',SNAPSHOT);lab.qualified=False
        assert lab.execute(p,'snapshot',T+r,SNAPSHOT)=='denied'
        assert lab.admit('circle','proof9','snapshot',SNAPSHOT) is None
        assert not lab.provision('other','initial',r,65536,2)
        lab.qualified=True
        assert lab.provision('other','initial',r,65536,2)
        assert not lab.provision('excess','initial',r,65536,2)
        assert lab.counts()==(2,2)
        # Retirement eligibility is supplied by the existing receipt/nonce
        # contract; witness only live-slot release, retired CircleID absence
        # and a fresh CircleID for a reused FormationID (CDA-E04).
        old=lab.circle('other');assert old and old!=lab.circle('circle')
        assert lab.retire('other') and lab.counts()==(1,1) and not lab.circle_exists(old)
        assert lab.admit('other','after-retire','snapshot',SNAPSHOT) is None
        reused=lab.provision('other','new-init',r,65536,2)
        assert reused and reused!=old and not lab.circle_exists(old) and lab.counts()==(2,2)
        assert lab.db.execute("SELECT head,floor FROM scopes WHERE id='other'").fetchone()==(0,1)
        assert not lab.provision('excess','initial',r,65536,2)
        assert lab.retire('other') and lab.provision('fresh','initial',r,65536,2) and lab.counts()==(2,2)
        assert not lab.retire('other')
        lab.close()
print('PASS B3 operational-sql: five configured R offers, atomic first proof/slot/state rollback, durable separate proof consumption, one-use volatile operation, restart and exact retry, byte capacity, expiry boundary, incident denial, live-only ceiling, retirement release, retired CircleID absent and reused FormationID on a fresh CircleID. NOT_RUN distributed runtime, actual auth, clock/cleanup and production namespace qualification.')

# R1: exercise cross-operation and exact-field substitution at every offer.
# A denial must happen before the transaction (including expiry work), burn
# the already-admitted proof, consume the token, and leave all state unchanged.
with tempfile.TemporaryDirectory(prefix='cda-b4-r1-sql-') as tmp:
    pairs=0
    for i,r in enumerate([86461,172800,604800,2592000,7776000]):
        path=Path(tmp)/f'binding-{i}.sqlite';lab=Lab(path);T=1800000000
        assert lab.provision('circle','initial',r,65536,5)
        intended=Append('intended',0,b'original')
        alternatives=[
            (SNAPSHOT,intended),
            (intended,SNAPSHOT),
            (intended,Append('different-id',0,b'original')),
            (intended,Append('intended',1,b'original')),
            (intended,Append('intended',0,b'changed')),
        ]
        for n,(admitted,actual) in enumerate(alternatives):
            proof=f'mismatch-{n}'
            token=lab.admit('circle',proof,'same-symbolic-binding',admitted)
            assert token is not None
            before=lab.db.execute('SELECT head,floor FROM scopes').fetchall()
            assert lab.execute(token,'same-symbolic-binding',T,actual)=='denied'
            assert lab.execute(token,'same-symbolic-binding',T,admitted)=='denied'
            assert lab.admit('circle',proof,'same-symbolic-binding',admitted) is None
            assert lab.db.execute('SELECT head,floor FROM scopes').fetchall()==before==[(0,1)]
            assert lab.db.execute('SELECT COUNT(*) FROM records').fetchone()==(0,)
            assert lab.db.execute('SELECT COUNT(*) FROM nonces WHERE scope=? AND proof=?',('circle',proof)).fetchone()==(1,)
            pairs+=1
        # Reject mutable payloads; a frozen dataclass alone is not sufficient.
        assert lab.admit('circle','mutable','binding',Append('id',0,bytearray(b'x'))) is None
        assert lab.db.execute("SELECT COUNT(*) FROM nonces WHERE proof='mutable'").fetchone()==(0,)
        # Caller mutation after admission cannot change the lab-owned copy.
        alias=Append('intended',0,b'original')
        token=lab.admit('circle','alias','binding',alias);assert token is not None
        object.__setattr__(alias,'body',b'changed')
        assert lab.execute(token,'binding',T,alias)=='denied'
        assert lab.execute(token,'binding',T,intended)=='denied'
        assert lab.admit('circle','alias','binding',intended) is None
        assert lab.db.execute('SELECT head,floor FROM scopes').fetchall()==[(0,1)]
        assert lab.db.execute('SELECT COUNT(*) FROM records').fetchone()==(0,)
        # Fresh proof and exact Append, followed by an exact retry after reopen.
        token=lab.admit('circle','fresh','binding',intended)
        assert lab.execute(token,'binding',T,intended)==('accepted',1)
        lab.close();lab=Lab(path)
        assert lab.admit('circle','fresh','binding',intended) is None
        retry=lab.admit('circle','retry','binding',intended)
        assert lab.execute(retry,'binding',T+1,intended)==('retry',1)
        assert lab.db.execute('SELECT head,floor FROM scopes').fetchall()==[(1,1)]
        assert lab.db.execute('SELECT id,stored,body FROM records').fetchall()==[('intended',T,b'original')]
        snap=lab.admit('circle','snapshot','binding',SNAPSHOT)
        assert lab.execute(snap,'binding',T+1,SNAPSHOT)==(1,1)
        stale=lab.admit('circle','stale','binding',SNAPSHOT);assert stale is not None
        lab.qualified=False;lab.qualified=True
        assert lab.execute(stale,'binding',T+1,SNAPSHOT)=='denied'
        assert lab.admit('circle','stale','binding',SNAPSHOT) is None
        assert lab.execute(lab.admit('circle','new-snapshot','binding',SNAPSHOT),'binding',T+1,SNAPSHOT)==(1,1)
        lab.close()
assert pairs==25
print('PASS B4-F02: 25 operation/field substitutions across five offers; immutable binding, no mutation or proof refund, exact fresh retry and snapshot, restart and known-loss invalidation. Synthetic SQLite evidence only.')
