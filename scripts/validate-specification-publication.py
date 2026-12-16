#!/usr/bin/env python3
"""Check exact source custody, links, structure and draft status."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parent.parent
out=Path(sys.argv[1]).resolve()
e=json.loads((out/"publication-evidence.json").read_text(encoding="utf-8"))
edition=json.loads((out/"source/specification/publication/edition.json").read_text(encoding="utf-8"))
manifest=json.loads((out/"source/protocol/conformance/manifest.json").read_text(encoding="utf-8"))
families=json.loads((out/"source/specification/publication/requirement-families.json").read_text(encoding="utf-8"))["groups"]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert e["gitCommit"]==subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
assert e["gitTree"]==subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip()
assert e["cleanCheckout"] is True and e["certification"]=="NONE" and e["normativeFreeze"] is False
assert e["edition"]==edition["edition"]==manifest["protocolVersion"]
assert e["renderer"]=={"markdown-it-py":"4.3.0","mdurl":"0.1.2"}
assert e["indexSHA256"]==sha(out/"index.html") and e["textConservation"]=="PASS"
paths=[x["path"] for x in e["sources"]]
assert paths==sorted(set(paths))
assert set(paths)=={str(p.relative_to(out/"source")) for p in (out/"source").rglob("*") if p.is_file()}
for x in e["sources"]:
    p=out/"source"/x["path"]
    assert p.resolve().is_relative_to(out/"source") and p.is_file() and not p.is_symlink()
    assert p.stat().st_size==x["bytes"] and sha(p)==x["sha256"]
    assert p.read_bytes()==(ROOT/x["path"]).read_bytes()
class Inspect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=[];self.hrefs=[];self.docs=[];self.h1=0;self.headings=0
    def handle_starttag(self,tag,attributes):
        a=dict(attributes)
        assert tag not in ("script","iframe","object","embed","img","link"),tag
        assert not any(k.startswith("on") for k in a)
        if "id" in a:self.ids.append(a["id"])
        if tag=="h1":self.h1+=1
        if tag in ("h2","h3","h4","h5","h6") and a.get("id","").startswith(("cda-","ac-01","cir-")):self.headings+=1
        if "href" in a:self.hrefs.append(a["href"])
        if tag=="section" and "data-source" in a:self.docs.append(a["data-source"])
p=Inspect();text=(out/"index.html").read_text(encoding="utf-8");p.feed(text)
assert p.h1==1 and p.headings==e["headings"]
ids=set(p.ids);assert len(ids)==len(p.ids)
assert p.docs==[d["path"] for d in edition["documents"]]
assert e["renderedDocuments"]==len(p.docs)==21
assert e["companionProfiles"]==12 and e["requirementFamilies"]==len(families)==14
assert {x["id"].lower() for x in manifest["cases"]}<=ids and e["catalogueCases"]==236
assert {x["id"].lower() for x in families}<=ids
assert {"ac-f"+str(i).zfill(3) for i in range(1,15)}<=ids
assert e["openReviewFindings"]==14 and e["operations"]==12 and e["schemas"]==15
for href in p.hrefs:
    u=urlsplit(href)
    if u.scheme:
        assert u.scheme in ("https","http"),href
    elif u.path:
        q=(out/unquote(u.path)).resolve()
        assert q.is_relative_to(out) and q.is_file(),href
    else:
        assert unquote(u.fragment) in ids,href
assert "Independent internal review draft" in text
assert "No Provider or native client certification" in text
assert "not a W3C document" in text
print(f"PASS publication custody: {len(paths)} exact source files, {len(ids)} unique IDs, {len(p.hrefs)} resolved links; draft status and all catalogue/finding anchors preserved.")

# Q2 structural cross-profile witness: projections and traceability, not product conformance.
source=out/"source"
def js(rel):
    return json.loads((source/rel).read_text(encoding="utf-8"))
def md(rel):
    return (source/rel).read_text(encoding="utf-8")
from collections import Counter
api=js("specification/openapi/cda-v1.json")
wire=js("protocol/conformance/wire-contract.json")
qual=js("protocol/conformance/qualification-status.json")
assert wire["edition"]==api["info"]["version"]==qual["edition"]==e["edition"]
assert len(api["components"]["schemas"])==15
http_methods={"get","put","post","delete","patch","head","options","trace"}
api_operations={(m.upper(),path):o for path,entry in api["paths"].items() for m,o in entry.items() if m in http_methods}
wire_operations={(o["method"],o["path"]):o for o in wire["operations"]}
assert len(api_operations)==len(wire_operations)==len(wire["operations"])==12
assert set(api_operations)==set(wire_operations)
def resolve(node):
    if "$ref" not in node:
        return node
    ref=node["$ref"]
    assert ref.startswith("#/components/")
    value=api
    for segment in ref[2:].split("/"):
        value=value[segment]
    return value
def check_content(node, contract):
    media=contract["media"]
    content=node.get("content",{})
    assert set(content)==({media} if media else set())
    if not media:
        assert contract["schema"] is None
        return
    schema=content[media]["schema"]
    if contract["schema"]=="opaque-bytes":
        assert schema["type"]=="string" and schema["format"]=="binary"
    else:
        assert schema["$ref"]=="#/components/schemas/"+contract["schema"]
codes=set()
response_count=0
for key,w in wire_operations.items():
    a=api_operations[key]
    assert a["operationId"]==w["id"]
    request=resolve(a["requestBody"]) if "requestBody" in a else {}
    if w["request"]["media"]:
        assert request.get("required") is True
    else:
        assert "requestBody" not in a
    check_content(request,w["request"])
    assert set(a["responses"])==set(w["responses"])
    for status,r in w["responses"].items():
        check_content(resolve(a["responses"][status]),r)
        response_count+=1
        codes.update((status,c) for c in r["codes"])
assert response_count==142
error_md=md("protocol/ERROR-CODES.md")
assert "Draft "+e["edition"] in error_md
error_rows=re.findall(r"^\| (\d{3}) \| (cda\.\w+) \|",error_md,re.M)
assert len(error_rows)==len(set(error_rows))==35
assert len(codes)==34 and set(error_rows)-codes=={("401","cda.authorization_key_unknown")} and codes<=set(error_rows)
case_rows=re.findall(r"^\| (CDA-[A-Z]\d{3}) \| (.*?) \| (.*?) \|\s*$",md("protocol/PROVIDER-CONFORMANCE.md"),re.M)
assert len(case_rows)==236 and len({r[0] for r in case_rows})==236
assert {r[0]:(r[1],r[2]) for r in case_rows}=={c["id"]:(c["title"],c["expected"]) for c in manifest["cases"]}
case_ids=Counter(c["id"] for c in manifest["cases"])
assert case_ids==Counter(i for f in families for i in f["caseIDs"])
assert case_ids==Counter(c["id"] for c in qual["actualCaseResults"])
assert all(c["status"]=="NOT_RUN" for c in qual["actualCaseResults"])
assert Counter(c["suite"] for c in manifest["cases"])=={"core":167,"push":40,"client-mls":29}
assert len(manifest["retiredIDs"])==5 and len(manifest["designSuites"])==30
assert set(manifest["retiredIDs"])==set(qual["retiredIDs"])
family_anchors=[a for f in families for a in f["anchors"]]
assert len(family_anchors)==41 and set(family_anchors)<=ids
crosswalk=md("protocol/conformance/formation-crosswalk.md")
assert set(re.findall(r"^\| (FORM-\d\d) \|",crosswalk,re.M))=={f"FORM-{i:02}" for i in range(1,29)}
assert set(re.findall(r"^\| (CFW\d\d) \|",crosswalk,re.M))=={f"CFW{i:02}" for i in range(1,33)}
assert "current CDA limit blocks" not in crosswalk and "CFW13 remains gated by CR-02" in crosswalk
resource_limits={k:int(v) for k,v in re.findall(r"^\| (\w+) \| (\d+) \|",md("specification/profiles/CDA-RL-001-resource-limits.md"),re.M)}
assert len(resource_limits)==17
for name in ("core","push"):
    cap=js("protocol/fixtures/capabilities-"+name+".json")
    assert resource_limits==cap["limits"] and cap["limits"]["maxMembers"]==8
    assert cap["version"]==e["edition"] and cap["formationProfiles"]==["cda-formation-async-v1"]
    assert set(cap["supportedCoreFeatures"])==set(wire["requiredCoreFeatures"])
    assert cap["retention"]=={"policy":"time-based","minimumSeconds":7776000,"maximumSeconds":7776000,"firstAdmissionSeconds":86400,"maximumFutureIssuedSeconds":60}
assert qual["q1"]["status"]=="OWNER_RATIFIED_TECHNICAL_INTEGRATION_AND_EVIDENCE_CUSTODY"
owner=js(qual["q1"]["record"])
assert owner["ratifiedCommit"]==qual["q1"]["commit"] and owner["ratifiedTree"]==qual["q1"]["tree"]
assert owner["ci"]["design"]["suites"]==30 and qual["q1"]["actualCaseStatus"]=="NOT_RUN"
assert qual["q2"]["normativeFreeze"] is False
print("PASS Q2 structural crosswalk: 12 operations, 142 responses, 34 admitted error pairs plus one reserved diagnostic, 17 resource limits, 236 exact catalogue cases, 14 families/41 anchors, 28 FORM/32 CFW; obligation-level and actual conformance gates remain open.")
