#!/usr/bin/env python3
"""Historical B3 counterexamples: observations only, never qualification PASS."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent / 'harness/overlay'
JS = ROOT / 'protocol/conformance/incident-policy.mjs'
SQL = ROOT / 'scripts/validate-operational-sql.py'

def git_blob(path):
    data = path.read_bytes()
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()

assert git_blob(JS) == '5219280fb02f753fe904fcaaf6f4464d178ddf50'
assert git_blob(SQL) == '51ae52f167292a887260b64fe9a10ec84f0301ff'

source = r'''
import { pathToFileURL } from 'node:url';
const {requestFlow} = await import(pathToFileURL(process.argv[1]).href);
const results = [];
for (const stage of ['before-begin','before-finish','before-publish']) {
  for (const epochBound of [false,true]) {
    let qualified = true, epoch = 0;
    const spent = new Set();
    const req = {scope:'circle',execution:'live',proof:'first',
                 operation:'operation',requestBinding:'bytes/id/predecessor'};
    const flow = requestFlow(r => {
      if (spent.has(r.proof)) return false;
      spent.add(r.proof); return true;
    }, () => qualified && (!epochBound || epoch === 0));
    const token = flow.admit(req);
    const interrupt = () => { qualified = false; epoch++; qualified = true; };
    if (stage === 'before-begin') interrupt();
    const begin = flow.beginOperation(token, req);
    if (stage === 'before-finish') interrupt();
    const finish = flow.finishOperation(token, {qualified:true,durable:true});
    if (stage === 'before-publish') interrupt();
    const publish = flow.publish(token);
    results.push({stage,epochBound,begin,finish,publish});
  }
}
console.log(JSON.stringify(results));
'''
results = json.loads(subprocess.check_output(
    ['node', '--input-type=module', '-e', source, str(JS)], text=True))
assert all(x['publish'] == (not x['epochBound']) for x in results)
print('B4-F01 OBSERVED_GAP', json.dumps(results))

# The historical file executes its five baseline offer witnesses on import.
Lab = runpy.run_path(str(SQL))['Lab']
with tempfile.TemporaryDirectory(prefix='cda-b4-') as tmp:
    lab = Lab(Path(tmp) / 'witness.sqlite')
    assert lab.provision('circle','initial',86461,65536,5)
    token = lab.admit('circle','proof','snapshot')
    assert token is not None
    outcome = lab.execute(token,'snapshot',1800000000,('unexpected',0,b'different body'))
    rows = lab.db.execute('SELECT id,body FROM records').fetchall()
    head = lab.db.execute('SELECT head FROM scopes').fetchone()[0]
    assert outcome == ('accepted',1) and head == 1 and rows == [('unexpected',b'different body')]
    print('B4-F02 OBSERVED_GAP', outcome, 'head=', head, 'rows=', rows)
    lab.close()

print('Historical observations reproduced; no new conformance or qualification PASS.')
