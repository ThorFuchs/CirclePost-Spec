#!/usr/bin/env python3
"""W04 exact source/obligation/case delta, not independent semantic acceptance."""
import hashlib,json,pathlib,re,subprocess,sys
from collections import Counter
old,new,ledger,oldq,newq,out=map(pathlib.Path,sys.argv[1:])
old,new=old.resolve(),new.resolve()
PRE="d66c2ecfa74d67a7643973065e4044084773ba2b"
OLD="d9a0e10e742a61c95f75fd032419871bef768380"
NEW="5f152fe7ee83fd8ea792842f41aec07d5f9963ad"
def git(path,*args):return subprocess.check_output(["git",*args],cwd=path,text=True).strip()
def inv(path):
    repo=pathlib.Path(git(path,"rev-parse","--show-toplevel"))
    rel=path.relative_to(repo).as_posix()
    identity=git(path,"rev-parse","HEAD:"+rel)
    result={}
    for line in git(repo,"ls-tree","-r","HEAD:"+rel).splitlines():
        info,name=line.split("\t",1);mode,kind,digest=info.split()
        assert mode=="100644" and kind=="blob"
        b=(path/name).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==digest
        result[name]=digest
    return identity,result
old_id,oi=inv(old);new_id,ni=inv(new)
assert git(old,"rev-parse","HEAD")==PRE and old_id==OLD and new_id==NEW
expected={"specification/profiles/CDA-KL-001-authorization-key-lifecycle.md","protocol/ERROR-CODES.md","protocol/PROVIDER-CONFORMANCE.md","protocol/conformance/manifest.json","specification/openapi/cda-v1.json","specification/publication/edition.json","protocol/fixtures/rotation-w04-ordering.json"}
actual={p for p in set(oi)|set(ni) if oi.get(p)!=ni.get(p)}
assert actual==expected and set(oi)<=set(ni), {"actual":sorted(actual),"expected":sorted(expected),"oldCount":len(oi),"newCount":len(ni)}
def j(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
M="protocol/conformance/manifest.json"
om,nm=j(old/M),j(new/M)
assert {k:v for k,v in om.items() if k!="cases"}=={k:v for k,v in nm.items() if k!="cases"}
assert [x["id"] for x in om["cases"]]==[x["id"] for x in nm["cases"]]
cases=[]
for a,b in zip(om["cases"],nm["cases"]):
    if a!=b:
        assert {k:v for k,v in a.items() if k!="expected"}=={k:v for k,v in b.items() if k!="expected"}
        cases.append({"id":a["id"],"old":a["expected"],"new":b["expected"]})
assert {x["id"] for x in cases}=={"CDA-A018","CDA-A021","CDA-C006"}
assert len(nm["cases"])==236 and len(nm["retiredIDs"])==5 and len(nm["designSuites"])==30
W="protocol/conformance/wire-contract.json"
assert (old/W).read_bytes()==(new/W).read_bytes()
# Descriptions only in OpenAPI. All shapes, status pairs and operation IDs stay.
def without_descriptions(v):
    if isinstance(v,dict):return {k:without_descriptions(x) for k,x in v.items() if k!="description"}
    if isinstance(v,list):return [without_descriptions(x) for x in v]
    return v
assert without_descriptions(j(old/"specification/openapi/cda-v1.json"))==without_descriptions(j(new/"specification/openapi/cda-v1.json"))
a={r["id"]:r for r in j(oldq)["records"]};b={r["id"]:r for r in j(newq)["records"]}
L={x["obligationID"]:x["currentSource"] for x in j(ledger)["currentBindings"]}
assert set(a)==set(b)==set(L) and len(a)==949
routes=[]
for oid in sorted(a):
    prev,cur=a[oid],b[oid]
    assert all(prev[k]==cur[k] for k in ("id","path","priorSourceSHA256","priorByteRange","priorQuoteSHA256"))
    assert cur["independentReview"]=="OPEN" and cur["actualEvidence"]=="NOT_RUN"
    if prev!=cur:
        path=cur["path"];assert path in expected
        q=L[oid]["quote"].encode()
        raw=(new/path).read_bytes();assert cur["currentSourceSHA256"]==sha(raw)
        assert cur["currentExactQuoteOccurrences"]==raw.count(q)
        if cur["candidateByteRange"] is not None:
            start,end=cur["candidateByteRange"];assert raw[start:end]==q
        routes.append({"id":oid,"path":path,"prior":prev,"successor":cur,
                       "authorRouting":"W04_SOURCE_REVISION_ONLY_INDEPENDENT_SEMANTIC_REVIEW_OPEN",
                       "ownerDecision":"W04-P01/P02 only; no blanket obligation acceptance"})
    else:assert prev==cur
fixture=j(new/"protocol/fixtures/rotation-w04-ordering.json")
assert fixture["revision"]=="CR-W04-R1" and len(fixture["cases"])==11
assert len({x["id"] for x in fixture["cases"]})==11
ops={x["id"]:x for x in j(new/W)["operations"]}
for x in fixture["cases"]:
    op=ops["confirmAuthorizationKeyRotation" if x["id"]=="exact-expired-confirmation" else "registerAuthorizationKeyRotation"]
    resp=op["responses"][str(x["status"])]
    if "code" in x:assert x["code"] in resp["codes"]
    assert set(x["caseIDs"])<={"CDA-A018","CDA-A021","CDA-C006"}
status=j(new/"protocol/conformance/qualification-status.json")
assert len(status["actualCaseResults"])==236 and all(x["status"]=="NOT_RUN" for x in status["actualCaseResults"])
assert status["externalProbes"]=={"count":19,"status":"NOT_RUN"} and not status["normativeFreeze"]
report={"kind":"W04_EXACT_SOURCE_AND_ROUTING_MIGRATION","priorTree":OLD,"successorTree":NEW,"changedPaths":[{"path":p,"oldBlob":oi.get(p),"newBlob":ni[p]} for p in sorted(actual)],"caseChanges":cases,"routedHistoricalObligations":949,"unchangedRouting":949-len(routes),"changedRouting":routes,"newDispositionCounts":dict(Counter(x["disposition"] for x in b.values())),"fixtureCount":11,"independentReview":"OPEN","actualConformance":"NOT_RUN"}
out.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({"kind":report["kind"],"priorTree":OLD,"successorTree":NEW,"changedPaths":len(actual),"caseChanges":len(cases),"historicalRoutes":949,"changedRoutes":len(routes),"fixtureCount":11,"independentReview":"OPEN","actualConformance":"NOT_RUN"}))
