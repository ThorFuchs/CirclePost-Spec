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
