#!/usr/bin/env python3
"""Stage and execute the existing 30-suite design runner on the isolated B2
source contract, advanced by owner-ratified W04-R1. No production/provider mode. The staged Git identity is
synthetic; bind it explicitly to the real checkout and all input blob hashes.
"""
import hashlib, io, json, os, pathlib, shutil, subprocess, sys, tarfile
from collections import Counter

ROOT=pathlib.Path(__file__).resolve().parent
BASE="e25df68cc79bd21aba9b4ee95c71f3366aa18276"
SOURCE_TREE="5f152fe7ee83fd8ea792842f41aec07d5f9963ad"
def command(args,cwd,**kw):
    return subprocess.check_output(args,cwd=cwd,**kw)
def git(*a,cwd=None):
    return command(["git",*a],cwd or ROOT,text=True).strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def inventory(treepath,repo):
    rel=treepath.relative_to(repo).as_posix()
    rows={}
    for entry in command(["git","ls-tree","-r","-z","HEAD:"+rel],repo).split(b"\0"):
        if not entry:continue
        info,name=entry.split(b"\t",1);mode,kind,digest=info.decode().split();name=name.decode()
        p=treepath/name
        assert kind=="blob" and mode=="100644" and p.is_file() and not p.is_symlink()
        data=p.read_bytes();assert blob(data)==digest
        rows[name]={"path":name,"gitBlob":digest,"sha256":sha(data)}
    actual={p.relative_to(treepath).as_posix() for p in treepath.rglob("*") if p.is_file()}
    assert actual==set(rows)
    return rows
def write(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n")
def main():
    if len(sys.argv)!=3:raise SystemExit("usage: run-b3.py STAGING_DIRECTORY EVIDENCE_DIRECTORY")
    repo=pathlib.Path(git("rev-parse","--show-toplevel"))
    assert not git("status","--porcelain","--untracked-files=normal",cwd=repo),"dirty actual checkout"
    commit=git("rev-parse","HEAD",cwd=repo);tree=git("rev-parse","HEAD^{tree}",cwd=repo)
    candidate=ROOT.parent/"draft.20";overlay=ROOT/"overlay"
    assert git("rev-parse","HEAD:"+candidate.relative_to(repo).as_posix(),cwd=repo)==SOURCE_TREE
    source_rows=inventory(candidate,repo);overlay_rows=inventory(overlay,repo)
    assert not set(source_rows)&set(overlay_rows),"harness must not replace normative candidate files"
    stage=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve()
    assert not stage.exists() and not out.exists() and stage!=out and repo not in stage.parents and repo not in out.parents and stage not in out.parents and out not in stage.parents
    stage.mkdir(parents=True);out.mkdir(parents=True)
    # Exact baseline contains the retained primitive/model test sources, fixtures,
    # historical formation witnesses and fail-closed scaffold. No GitHub token,
    # remote or deployment configuration is carried into a new active service.
    archived=command(["git","archive","--format=tar",BASE],repo)
    with tarfile.open(fileobj=io.BytesIO(archived),mode="r:") as tar:
        assert all(m.isfile() or m.isdir() for m in tar.getmembers())
        tar.extractall(stage,filter="data")
    baseline={}
    for p in sorted(stage.rglob("*")):
        if p.is_file():
            b=p.read_bytes();baseline[p.relative_to(stage).as_posix()]=blob(b)
    for folder,rows in [(candidate,source_rows),(overlay,overlay_rows)]:
        for path,row in rows.items():
            dest=stage/path;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(folder/path,dest);assert blob(dest.read_bytes())==row["gitBlob"]
    # Preserve the old regression SQL schema and model fixtures explicitly; the
    # production migration remains I01-C. The obsolete authority test paths have
    # been replaced by overlay files, not executed as successor results.
    manifest=json.loads((stage/"protocol/conformance/manifest.json").read_bytes())
    original=json.loads(command(["git","show",BASE+":protocol/conformance/manifest.json"],repo))
    assert manifest["designSuites"]==original["designSuites"] and len(manifest["designSuites"])==30
    assert manifest["protocolVersion"]=="0.1.0-draft.20"
    assert [x["id"] for x in manifest["cases"]]==[x["id"] for x in original["cases"]]
    assert manifest["retiredIDs"]==original["retiredIDs"]
    replaced={"backup-policy","backup-sql","operational-policy","operational-sql"}
    migrated={"openapi","retention","resources","push-modes","harness-selftest","http-policy","continuity","wire-policy"}
    fixed_sql={"retention-sql","resource-sql","closure-sql","continuity-sql","wire-sql"}
    scopes=[]
    for s in manifest["designSuites"]:
        path=s["path"];p=stage/path;assert p.is_file()
        if s["id"] in replaced:mode="REPLACED_BOUNDED_INCIDENT_WITNESS"
        elif s["id"] in migrated:mode="MIGRATED_OR_PARAMETERIZED_DESIGN"
        elif s["id"] in fixed_sql:mode="RETAINED_SQL_SINGLE_OFFER_REGRESSION"
        else:mode="RETAINED_DESIGN_REGRESSION"
        assert (path in overlay_rows)==(s["id"] in replaced|migrated)
        scopes.append({"id":s["id"],"path":path,"runtime":s["runtime"],"classification":mode,"oldGitBlob":baseline[path],"executedGitBlob":blob(p.read_bytes()),"actualEvidence":"NOT_RUN","caseAdequacy":"OPEN"})
    # New local Git commit identifies the exact staged composite; it is NOT the
    # repository candidate commit. Deterministic identity for reproducibility.
    git("init","-q",cwd=stage);git("add","-f","-A",cwd=stage)
    env={**os.environ,"GIT_AUTHOR_NAME":"CDA design staging","GIT_AUTHOR_EMAIL":"design@invalid","GIT_COMMITTER_NAME":"CDA design staging","GIT_COMMITTER_EMAIL":"design@invalid","GIT_AUTHOR_DATE":"2026-12-04T00:00:00Z","GIT_COMMITTER_DATE":"2026-12-04T00:00:00Z"}
    subprocess.run(["git","-c","core.hooksPath=/dev/null","-c","commit.gpgsign=false","commit","-qm","Exact isolated draft.20 design staging"],cwd=stage,env=env,check=True)
    staged_commit=git("rev-parse","HEAD",cwd=stage);staged_tree=git("rev-parse","HEAD^{tree}",cwd=stage)
    assert not git("status","--porcelain","--untracked-files=normal",cwd=stage)
    paths=git("ls-files",cwd=stage).splitlines()
    final={p:{"path":p,"gitBlob":blob((stage/p).read_bytes()),"sha256":sha((stage/p).read_bytes()),"origin":"W04_R1_SOURCE" if p in source_rows else "B3_OVERLAY" if p in overlay_rows else "BASELINE"} for p in paths}
    assert set(final)==set(baseline)|set(source_rows)|set(overlay_rows)
    for p,r in final.items():
        assert r["gitBlob"]==(source_rows[p]["gitBlob"] if p in source_rows else overlay_rows[p]["gitBlob"] if p in overlay_rows else baseline[p])
    binding={"kind":"ISOLATED_SUCCESSOR_DESIGN_STAGING","checkoutCommit":commit,"checkoutTree":tree,"isolatedSourceTree":SOURCE_TREE,"supportBaselineCommit":BASE,"supportBaselineTree":git("rev-parse",BASE+"^{tree}",cwd=repo),"overlayTree":git("rev-parse","HEAD:"+overlay.relative_to(repo).as_posix(),cwd=repo),"syntheticStageCommit":staged_commit,"syntheticStageTree":staged_tree,"manifestSHA256":sha((stage/"protocol/conformance/manifest.json").read_bytes()),"files":list(final.values()),"suiteScope":scopes,"independentReview":"OPEN","actualEvidence":"NOT_RUN","certification":"NONE"}
    write(out/"b3-input-binding.json",binding)
    proc=subprocess.run(["node","scripts/run-conformance.mjs","--mode","design","--out",str(out/"design-report.json")],cwd=stage,check=False)
    report=json.loads((out/"design-report.json").read_bytes())
    assert report["protocolVersion"]=="0.1.0-draft.20" and report["mode"]=="design" and report["target"] is None
    assert report["provenance"]["gitCommit"]==staged_commit and report["provenance"]["gitTree"]==staged_tree and report["provenance"]["dirty"] is False
    assert report["provenance"]["manifestSHA256"]==binding["manifestSHA256"]
    for field in ("sources","fixtures"):
        for item in report["provenance"][field]:assert final[item["path"]]["sha256"]==item["sha256"]
    assert report["certification"]=="NONE"
    assert len(report["cases"])==236 and all(r["status"]=="NOT_RUN" for r in report["cases"])
    assert len(report["probes"])==19 and all(r["status"]=="NOT_RUN" for r in report["probes"])
    assert [r["id"] for r in report["designResults"]]==[s["id"] for s in scopes]
    results=[]
    for s,r in zip(scopes,report["designResults"]):
        results.append({**s,"designCommandStatus":r["status"],"exitCode":r["exitCode"],"stdoutSHA256":r["stdoutSHA256"],"stderrSHA256":r["stderrSHA256"]})
    summary={"kind":"BOUNDED_SUCCESSOR_DESIGN_EXECUTION","edition":report["protocolVersion"],"checkoutCommit":commit,"checkoutTree":tree,"isolatedSourceTree":SOURCE_TREE,"syntheticStageTree":staged_tree,"suiteResults":results,"counts":dict(Counter(r["designCommandStatus"] for r in results)),"classifications":dict(Counter(r["classification"] for r in results)),"actualCaseCount":236,"actualCaseStatus":"NOT_RUN","externalProbeCount":19,"externalProbeStatus":"NOT_RUN","caseAdequacy":"OPEN","independentReview":"OPEN","certification":"NONE","normativeFreeze":False}
    write(out/"b3-summary.json",summary)
    assert not git("status","--porcelain","--untracked-files=normal",cwd=stage),"staged source drift"
    print(json.dumps({k:v for k,v in summary.items() if k!="suiteResults"},indent=2))
    if proc.returncode or summary["counts"]!={"PASS":30}:raise SystemExit(1)
if __name__=="__main__":main()
