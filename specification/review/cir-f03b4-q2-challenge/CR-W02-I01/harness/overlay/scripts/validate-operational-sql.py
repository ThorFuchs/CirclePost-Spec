#!/usr/bin/env python3
"""Independent SQLite design witness; synthetic proof/time/incident inputs.
No HTTP verification, full UInt64, native runtime fencing or deployed namespace.
One store models atomicity; it is not evidence of distributed coordination.
"""
from contextlib import contextmanager
from pathlib import Path
import sqlite3, tempfile

@contextmanager
def tx(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.execute('COMMIT')
    except BaseException:
        db.execute('ROLLBACK')
        raise

class Lab:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS scopes(id TEXT PRIMARY KEY, live INTEGER NOT NULL, r INTEGER NOT NULL, bytecap INTEGER NOT NULL, rowcap INTEGER NOT NULL, head INTEGER NOT NULL DEFAULT 0, floor INTEGER NOT NULL DEFAULT 1);
          CREATE TABLE IF NOT EXISTS nonces(scope TEXT, proof TEXT, PRIMARY KEY(scope,proof));
          CREATE TABLE IF NOT EXISTS records(scope TEXT, seq INTEGER, id TEXT, stored INTEGER, body BLOB, PRIMARY KEY(scope,seq), UNIQUE(scope,id));
        ''')
        self.volatile={};self.qualified=True
    def close(self): self.db.close();self.volatile.clear()
    def provision(self,scope,proof,r,bytecap,rowcap,fail=False):
        if not self.qualified:return False
        assert 86460<r<=7776000 and bytecap>=65536 and rowcap>=1
        try:
            with tx(self.db):
                live,total=self.db.execute('SELECT COALESCE(SUM(live),0),COUNT(*) FROM scopes').fetchone()
                if live>=2 or total>=3:return False
                self.db.execute('INSERT INTO scopes(id,live,r,bytecap,rowcap) VALUES (?,1,?,?,?)',(scope,r,bytecap,rowcap))
                self.db.execute('INSERT INTO nonces VALUES (?,?)',(scope,proof))
                if fail:raise RuntimeError('injected')
            return True
        except (sqlite3.IntegrityError,RuntimeError):return False
    def admit(self,scope,proof,binding):
        if not self.qualified or self.db.execute('SELECT live FROM scopes WHERE id=?',(scope,)).fetchone()!=(1,):return None
        try:
            with tx(self.db): self.db.execute('INSERT INTO nonces VALUES (?,?)',(scope,proof))
        except sqlite3.IntegrityError:return None
        token=object();self.volatile[token]=(scope,proof,binding);return token
    def execute(self,token,binding,now,record=None,fail=False):
        grant=self.volatile.pop(token,None)
        if grant is None or grant[2]!=binding or not self.qualified:return 'denied'
        scope,proof,_=grant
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
                if record is None:return (head,floor)
                mid,at,body=record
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
        p=lab.admit('circle','proof1','append-one');assert p is not None
        one=('message-one',0,b'x'*65536)
        assert lab.execute(p,'append-one',T,one,fail=True)=='rollback'
        assert lab.execute(p,'append-one',T,one)=='denied'
        assert lab.admit('circle','proof1','append-one') is None
        p=lab.admit('circle','proof2','append-one');assert lab.execute(p,'append-one',T,one)==('accepted',1)
        assert lab.execute(p,'append-one',T,one)=='denied'
        old=lab.admit('circle','proof3','snapshot');lab.close();lab=Lab(path)
        assert lab.execute(old,'snapshot',T)=='denied'
        assert lab.admit('circle','proof3','snapshot') is None
        assert lab.execute(lab.admit('circle','proof4','append-one'),'append-one',T+1,one)==('retry',1)
        assert lab.execute(lab.admit('circle','proof5','append-two'),'append-two',T+1,('two',1,b'y'))=='capacity'
        assert lab.execute(lab.admit('circle','proof6','snapshot'),'snapshot',T+r-1)==(1,1)
        assert lab.execute(lab.admit('circle','proof7','snapshot'),'snapshot',T+r)==(1,2)
        assert lab.db.execute('SELECT COUNT(*) FROM records').fetchone()==(0,)
        p=lab.admit('circle','proof8','snapshot');lab.qualified=False
        assert lab.execute(p,'snapshot',T+r)=='denied'
        assert lab.admit('circle','proof9','snapshot') is None
        assert not lab.provision('other','initial',r,65536,2)
        lab.qualified=True
        assert lab.provision('other','initial',r,65536,2)
        assert not lab.provision('excess','initial',r,65536,2)
        assert lab.counts()==(2,2)
        # Retirement eligibility is supplied by the existing receipt/nonce
        # contract; witness only live-slot accounting and permanent non-reuse.
        with tx(lab.db):lab.db.execute("UPDATE scopes SET live=0 WHERE id='other'")
        assert lab.counts()==(1,2) and not lab.provision('other','new-init',r,65536,2)
        assert lab.provision('fresh','initial',r,65536,2)
        with tx(lab.db):lab.db.execute("UPDATE scopes SET live=0 WHERE id='fresh'")
        assert lab.counts()==(1,3) and not lab.provision('excess','initial',r,65536,2)
        lab.close()
print('PASS B3 operational-sql: five configured R offers, atomic first proof/slot/state rollback, durable separate proof consumption, one-use volatile operation, restart and exact retry, byte capacity, expiry boundary, incident denial, live/lifetime non-reuse. NOT_RUN distributed runtime, actual auth, clock/cleanup and production namespace qualification.')
