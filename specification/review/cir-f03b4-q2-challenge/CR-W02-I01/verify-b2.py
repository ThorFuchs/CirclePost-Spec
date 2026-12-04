#!/usr/bin/env python3
"""Check B2 exact routing and source locators, not semantic acceptance."""
import hashlib, json, pathlib, re, subprocess, sys
from collections import Counter

candidate, ledger_file, queue_file = map(pathlib.Path, sys.argv[1:4])
candidate = candidate.resolve()
root = pathlib.Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
def git(*a): return subprocess.check_output(["git", *a], cwd=candidate, text=True).strip()
repo = pathlib.Path(git("rev-parse", "--show-toplevel"))
rel = candidate.relative_to(repo).as_posix()
assert git("rev-parse", "HEAD:"+rel) == "d9a0e10e742a61c95f75fd032419871bef768380"
map_bytes = (root/"B2-DISPOSITIONS.psv").read_bytes()
assert hashlib.sha256(map_bytes).hexdigest() == "150f6df9ec6fe6b854cb511449fbf18804d54bee64e5b4270e514f72c1aceeac"
queue = read(queue_file)
bindings = read(ledger_file)["currentBindings"]
assert len(queue["records"]) == len(bindings) == 949
ids = {r["obligationID"] for r in bindings}
assert len(ids) == 949 and ids == {r["id"] for r in queue["records"]}
changed = {r["id"] for r in queue["records"] if r["disposition"] == "CHANGED_OR_AMBIGUOUS_QUOTE_REQUIRES_EXPLICIT_RECONCILIATION"}
assert len(changed) == 121
before = set()
for b in bindings:
    s = b["currentSource"]
    old = subprocess.check_output(["git","show","676606b11a054bca0d12b9677bf4fc4cdb464620:"+rel+"/"+s["path"]],cwd=repo)
    if old.count(s["quote"].encode()) != 1: before.add(b["obligationID"])
assert len(before) == 119
assert changed-before == {"CDA-OBL-CORE-006","CDA-OBL-PT-057"} and before <= changed
seen=set(); counts=Counter()
for line in map_bytes.decode().splitlines():
    suffix,kind,loc,note=line.split("|",3)
    oid="CDA-OBL-"+suffix
    assert oid in changed and oid not in seen and note.strip()
    seen.add(oid);counts[kind]+=1
    for part in loc.split(";"):
        key,ns=part.split(":")
        if key=="CORE": p=candidate/"specification/CDA-0001-circle-delivery-api.md"
        else:
            paths=list((candidate/"specification/profiles").glob(f"CDA-{key}-001-*.md"))
            assert len(paths)==1
            p=paths[0]
        lines=p.read_text().splitlines()
        for n in map(int,ns.split(",")):assert 1<=n<=len(lines) and lines[n-1].strip()
assert seen==changed
assert dict(counts)=={"PARAMETERIZED":15,"PRESERVED":32,"MECHANISM_REPLACED":32,"FAULT_SCOPE_NARROWED":5,"PRESERVED_CLARIFIED":16,"DEFERRED_HISTORICAL_RECOVERY":9,"MECHANISM_REMOVED":12}
print(json.dumps({"status":"PASS_BOUNDED_B2_ROUTING_AND_LOCATORS","original":119,"additional":2,"mapped":121,"classifications":dict(counts),"independentReview":"OPEN","actualEvidence":"NOT_RUN"},indent=2))
