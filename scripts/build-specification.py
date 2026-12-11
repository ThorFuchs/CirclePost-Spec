#!/usr/bin/env python3
"""Build a deterministic, offline, independent CDA review edition.

No second normative text is authored here. Render the complete source files,
copy exact input bytes, assign stable section/case anchors, and hash the bundle.
Not W3C ReSpec/pubrules certification and not a Provider conformance test.
"""
import argparse
import hashlib
import html
from html.parser import HTMLParser
import importlib.metadata
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit
from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parent.parent
PUB = "specification/publication/"
H = html.escape

def read(path):
    p = ROOT / path
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(ROOT):
        raise ValueError(f"invalid source path: {path}")
    return p.read_bytes()

def js(path):
    return json.loads(read(path))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=20).decode("utf-8").strip()

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def rendered_text(fragment):
    p = Text()
    p.feed(fragment)
    return "".join(p.parts)

def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^\w -]", "", s.lower()).replace(" ", "-")).strip("-")

def section_anchor(doc_id, title, level):
    if level == 1:
        return doc_id
    numbered = re.match(r"^(\d+(?:\.\d+)*)(?:[.\s]|$)", title)
    if numbered:
        return doc_id + "--" + numbered[1].replace(".", "-")
    appendix = re.match(r"^Appendix ([A-Z])\b", title)
    if appendix:
        return doc_id + "--appendix-" + appendix[1].lower()
    return doc_id + "--" + slug(title)

def tracked_sources():
    paths = git("ls-files", "-z").split("\0")
    selected = []
    for path in paths:
        p = PurePosixPath(path)
        # Explicit publishing boundary: documentation, schema and synthetic
        # fixtures only. No operational databases, secrets or provider code.
        if (not path.startswith("specification/review/cir-f02c/edition/") and path.startswith(("specification/", "protocol/", "security/"))
                and p.suffix in (".md", ".json", ".txt")
                and not any(part.startswith(".") for part in p.parts)):
            selected.append(path)
        elif path in ("README.md", "providers/cloudflare/README.md",
                       "scripts/build-specification.py",
                       "scripts/validate-specification-publication.py",
                       "scripts/build-obligation-ledger.py",
                       "scripts/run-conformance.mjs",
                       "protocol/conformance/evidence.mjs",
                       "protocol/conformance/review-policy.mjs",
                       "protocol/conformance/wire-policy.mjs",
                       "scripts/verify-review-evidence.mjs",
                       "protocol/formation/cir-f02b/CIR-F02B-schema-check.py",
                       ".github/workflows/validate.yml", "package.json"):
            selected.append(path)
    return sorted(set(selected))

STYLE = """
:root{color-scheme:light;--ink:#172b3b;--muted:#52636f;--accent:#125779;--line:#cbd5db;--paper:#fff;--soft:#f4f7f9}
*{box-sizing:border-box}html{scroll-padding-top:1rem}
body{margin:0 auto;padding:2.5rem 1.8rem 4rem;max-width:79rem;font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink);background:var(--paper)}
header{border-top:7px solid var(--accent);border-bottom:1px solid var(--line);padding:1.6rem 0 1.5rem}
.kicker{font-size:.88rem;text-transform:uppercase;letter-spacing:.11em;font-weight:650;color:var(--accent)}
h1{font-size:clamp(2rem,4vw,3rem);line-height:1.12;margin:.6rem 0}h2{font-size:1.65rem;line-height:1.3;border-bottom:1px solid var(--line);padding-bottom:.4rem;margin-top:3rem;color:var(--accent)}h3{font-size:1.3rem;margin-top:2rem}h4{font-size:1.1rem;margin-top:1.5rem}h5{font-size:1rem}
a{color:var(--accent);text-decoration:underline;text-underline-offset:.14em;overflow-wrap:anywhere}a:focus-visible,summary:focus-visible{outline:2px solid #135f87;outline-offset:3px}
.subtitle{font-size:1.22rem;color:var(--muted);max-width:50rem}.status{border-left:4px solid #996b23;background:#fbf8ef;padding:.8rem 1rem;margin:1.25rem 0}.meta{display:grid;grid-template-columns:max-content 1fr;gap:.2rem 1.25rem;font-size:.92rem}.meta dt{font-weight:650}.meta dd{margin:0;overflow-wrap:anywhere}
nav{background:var(--soft);padding:1.1rem 1.5rem;margin:2rem 0}nav h2{margin-top:0}nav ul{margin:.25rem 0 .45rem}summary{cursor:pointer;font-weight:600}li{margin:.2rem 0}.source-note{font-size:.86rem;color:var(--muted);margin:.3rem 0 1.3rem}.scope{font-size:.75rem;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);font-weight:650}
table{width:100%;border-collapse:collapse;font-size:.91rem;margin:1rem 0;overflow-wrap:anywhere}th,td{text-align:left;vertical-align:top;padding:.55rem .7rem;border:1px solid var(--line)}th{background:var(--soft);font-weight:650}
code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.91em}code{background:var(--soft);padding:.08em .23em;overflow-wrap:anywhere}pre{padding:1rem;background:var(--soft);overflow:auto;border:1px solid var(--line);white-space:pre-wrap;overflow-wrap:anywhere}pre code{padding:0}blockquote{margin:1rem 0;padding:.6rem 1rem;border-left:3px solid var(--line);color:var(--muted)}
.doc{margin-top:3rem}.doc>h2{margin-top:0}.families td:first-child{min-width:9rem}.refs dt{font-weight:650;margin-top:.7rem}.refs dd{margin:0 0 .5rem}.small{font-size:.88rem;color:var(--muted)}footer{border-top:1px solid var(--line);margin-top:3rem;padding-top:1rem;color:var(--muted);font-size:.85rem}
@media(max-width:600px){body{padding:1.25rem .9rem}.meta{grid-template-columns:1fr}th,td{padding:.35rem}table{font-size:.83rem}nav{padding:.7rem}h2{font-size:1.45rem}}
@media print{body{max-width:none;padding:0;font-size:10pt}nav{background:white}a{color:inherit}h2,h3,h4{break-after:avoid}tr{break-inside:avoid}pre{white-space:pre-wrap}.doc{break-before:page}.status{background:white}}
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise ValueError("publication output directory must not already exist")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("use a clean checkout for a hash-bound edition")
    commit, tree = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")
    edition = js(PUB+"edition.json")
    families = js(PUB+"requirement-families.json")["groups"]
    manifest = js("protocol/conformance/manifest.json")
    api = js("specification/openapi/cda-v1.json")
    version = edition["edition"]
    assert version == manifest["protocolVersion"] == api["info"]["version"] == js("package.json")["version"]
    assert edition["normativeFreeze"] is True and edition["certification"] == "NONE"
    for name in ("core", "push"):
        assert js("protocol/fixtures/capabilities-"+name+".json")["version"] == version
    docs = edition["documents"]
    # F1 published 21 documents with 12 profiles; erratum CDA-E02 added CDA-PC-001,
    # erratum CDA-E03 (edition draft.21) added CDA-CA-001.
    assert len(docs) == 23 and len({d["id"] for d in docs}) == len(docs)
    assert len([d for d in docs if d["path"].startswith("specification/profiles/")]) == 14
    source_paths = tracked_sources()
    source_set = set(source_paths)
    expected_profiles = {p for p in source_paths if p.startswith("specification/profiles/") and p.endswith(".md")}
    assert expected_profiles == {d["path"] for d in docs if d["path"].startswith("specification/profiles/")}
    assert all(d["path"] in source_set for d in docs)
    case_ids = [c["id"] for c in manifest["cases"]]
    assigned = [i for g in families for i in g["caseIDs"]]
    assert len(case_ids) == 236 and len(set(case_ids)) == 236
    assert len(assigned) == len(case_ids) and set(assigned) == set(case_ids)
    assert len(families) == 14 and len({g["id"] for g in families}) == 14
    md = MarkdownIt("commonmark", {"html":False,"linkify":False,"typographer":False}).enable("table")
    document_by_path = {d["path"]:d for d in docs}
    heading_map, sections, originals, tokens_by_id = {}, {}, {}, {}
    all_anchors = set()
    for doc in docs:
        source = read(doc["path"]).decode("utf-8")
        tokens = md.parse(source)
        originals[doc["id"]] = md.renderer.render(tokens, md.options, {})
        tokens_by_id[doc["id"]] = tokens
        headings = []
        for i,t in enumerate(tokens):
            if t.type != "heading_open":
                continue
            level = int(t.tag[1:])
            title = tokens[i+1].content
            anchor = section_anchor(doc["id"], title, level)
            if anchor in all_anchors:
                raise ValueError(f"duplicate heading anchor {anchor}")
            all_anchors.add(anchor)
            heading_map[(doc["path"], slug(title))] = anchor
            headings.append((level,title,anchor))
            t.attrSet("id", anchor)
            t.tag = "h"+str(min(level+1,6))
            tokens[i+2].tag = t.tag
        assert headings and headings[0][0] == 1 and headings[0][2] == doc["id"]
        sections[doc["id"]] = headings
        for i,t in enumerate(tokens):
            if t.type != "tr_open" or i+2 >= len(tokens):
                continue
            if tokens[i+1].type != "td_open" or tokens[i+2].type != "inline":
                continue
            value = tokens[i+2].content.strip()
            if re.fullmatch(r"CDA-[A-Z]\d{3}|AC-F\d{3}",value):
                anchor = value.lower()
                if anchor in all_anchors:
                    raise ValueError(f"duplicate case/finding anchor {anchor}")
                all_anchors.add(anchor)
                t.attrSet("id",anchor)
    assert {x.lower() for x in case_ids} <= all_anchors
    findings = {"ac-f"+str(i).zfill(3) for i in range(1,15)}
    assert findings <= all_anchors
    assert all(a in all_anchors for g in families for a in g["anchors"])
    assert all(x.lower() in all_anchors for g in families for x in g["findings"])
    refs = edition["references"]
    ref_items = refs["normative"] + refs["informative"]
    ref_anchors = {r["id"]:"ref-"+r["id"].lower() for r in ref_items}
    assert len(ref_anchors) == len(ref_items)
    profile_ids = {d["id"].upper():d["id"] for d in docs if d["path"].startswith("specification/profiles/")}
    reference_pattern = re.compile(r"\b(?:RFC \d{4}|CDA-[A-Z]{2,3}-\d{3})\b")
    def link_for(value):
        if value.startswith("RFC "):
            key = value.replace(" ","")
            return "#"+ref_anchors[key] if key in ref_anchors else None
        return "#"+profile_ids[value] if value in profile_ids else None
    def rewrite_href(doc, href):
        u = urlsplit(href)
        if u.scheme in ("https","http"):
            return href
        if u.scheme or u.netloc or u.query or u.path.startswith("/"):
            raise ValueError(f"unsupported local href {doc['path']}: {href}")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(doc["path"]),unquote(u.path))) if u.path else doc["path"]
        if path not in source_set:
            raise ValueError(f"missing bundled source {doc['path']}: {href} -> {path}")
        if path in document_by_path:
            if u.fragment:
                anchor = heading_map.get((path,unquote(u.fragment)))
                if not anchor:
                    raise ValueError(f"unresolved document fragment {href}")
            else:
                anchor = document_by_path[path]["id"]
            return "#"+anchor
        return "source/"+path+("#"+u.fragment if u.fragment else "")
    def rewrite_inline(doc,t):
        if not t.children:
            return
        children, depth = [],0
        for x in t.children:
            if x.type == "link_open":
                x.attrSet("href",rewrite_href(doc,x.attrGet("href")))
                depth += 1
            if x.type == "link_close":
                depth -= 1
            if x.type != "text" or depth:
                children.append(x)
                continue
            start=0
            for match in reference_pattern.finditer(x.content):
                href=link_for(match.group())
                if not href:
                    continue
                if match.start()>start:
                    part=Token("text","",0);part.content=x.content[start:match.start()];children.append(part)
                op=Token("link_open","a",1);op.attrSet("href",href)
                label=Token("text","",0);label.content=match.group()
                children.extend([op,label,Token("link_close","a",-1)])
                start=match.end()
            if start<len(x.content):
                part=Token("text","",0);part.content=x.content[start:];children.append(part)
        t.children=children
    bodies=[]
    for doc in docs:
        tokens=tokens_by_id[doc["id"]]
        for t in tokens:
            if t.type=="inline":
                rewrite_inline(doc,t)
        rendered=md.renderer.render(tokens,md.options,{})
        if rendered_text(rendered)!=rendered_text(originals[doc["id"]]):
            raise ValueError("publication text conservation failed: "+doc["path"])
        bodies.append(f'<section class="doc" data-source="{H(doc["path"])}" data-scope="{H(doc["scope"])}"><p class="scope">{H(doc["scope"])}</p><p class="source-note"><a href="source/{H(doc["path"])}">Exact source</a> · SHA-256 <code>{sha(read(doc["path"]))}</code></p>{rendered}</section>')
    # Navigation and stable requirement-family crosswalk are editorial and
    # non-normative. Every catalogue ID is mapped exactly once.
    toc=['<nav aria-label="Table of contents" id="toc"><h2>Table of contents</h2><ul><li><a href="#conformance-scope">Conformance scope</a></li><li><a href="#requirement-families">Requirement families and test crosswalk</a></li>']
    for doc in docs:
        headings=sections[doc["id"]]
        toc.append(f'<li><details{" open" if doc["id"]=="cda-0001" else ""}><summary><a href="#{doc["id"]}">{H(doc["title"])}</a></summary><ul>')
        toc.extend(f'<li><a href="#{a}">{H(title)}</a></li>' for level,title,a in headings[1:])
        toc.append("</ul></details></li>")
    toc.append('<li><a href="#normative-references">Normative references</a></li><li><a href="#informative-references">Informative references</a></li></ul></nav>')
    crosswalk=['<section id="requirement-families"><h2>Requirement families and test crosswalk</h2><p class="small">Informative coverage index. A family link is not proof of obligation-level coverage or a passed test. See AC-F014.</p><table class="families"><thead><tr><th>Family</th><th>Source clauses</th><th>Related normative case IDs</th><th>Open findings</th></tr></thead><tbody>']
    for g in families:
        anchors=" · ".join(f'<a href="#{H(a)}">{H(a)}</a>' for a in g["anchors"])
        cases=" ".join(f'<a href="#{i.lower()}">{i}</a>' for i in g["caseIDs"])
        issues=" ".join(f'<a href="#{i.lower()}">{i}</a>' for i in g["findings"])
        crosswalk.append(f'<tr id="{g["id"].lower()}"><th scope="row">{H(g["id"])}<br>{H(g["title"])}</th><td>{anchors}</td><td>{cases}</td><td>{issues}</td></tr>')
    crosswalk.append("</tbody></table></section>")
    bibliography=[]
    for kind in ("normative","informative"):
        bibliography.append(f'<section id="{kind}-references"><h2>{kind.title()} references</h2><dl class="refs">')
        for ref in refs[kind]:
            bibliography.append(f'<dt id="{ref_anchors[ref["id"]]}">[{H(ref["id"])}]</dt><dd><a href="{H(ref["url"])}">{H(ref["title"])}</a></dd>')
        bibliography.append("</dl></section>")
    ops=sum(1 for path in api["paths"].values() for op in path.values() if isinstance(op,dict) and "operationId" in op)
    assert ops==13 and len(api["components"]["schemas"])==17  # draft.21: + issueAdmissionTokens (CDA-E03)
    doc_html=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>{H(edition["title"])} — {H(version)}</title><style>{STYLE}</style></head>
<body><header><p class="kicker">CDA-0001 · Independent technical specification</p><h1>{H(edition["title"])}</h1><p class="subtitle">{H(edition["subtitle"])}</p>
<dl class="meta"><dt>Edition</dt><dd>{H(version)}</dd><dt>Date</dt><dd>{H(edition["date"])}</dd><dt>Status</dt><dd>{H(edition["status"])}</dd><dt>Source commit</dt><dd><code>{H(commit)}</code></dd><dt>Source tree</dt><dd><code>{H(tree)}</code></dd><dt>API namespace</dt><dd><code>/v1</code></dd><dt>Companion artifacts</dt><dd><a href="source/specification/openapi/cda-v1.json">OpenAPI 3.1</a> · <a href="source/protocol/conformance/manifest.json">Conformance manifest</a> · <a href="publication-evidence.json">Source and build evidence</a></dd></dl>
<section class="status" id="sotd"><strong>Status of this document.</strong> Frozen Baseline F1 (owner freeze 2026-12-09), edition draft.21 through errata E01–E04 (2026-12-11). Normative content is fixed; changes only via numbered errata. It is not a W3C document, W3C Recommendation, IETF Internet-Draft or RFC and has no standards-body endorsement. <a href="#ac-01">AC-01 findings</a> and independent security/interoperability review remain open and are resolved through errata. No Provider or native client certification. No public release or license grant is implied.</section>
<p><strong>Abstract.</strong> CDA specifies a bounded, opaque HTTPS delivery service for small fixed-roster Circles. Pull is authoritative; optional native Push carries generic hints only. Circle-local keys authorize transport and MLS protects communication end to end. Long-term information ownership remains local.</p></header>
{''.join(toc)}<main><section id="conformance-scope"><h2>Conformance scope</h2><p>The included main specification and candidate profiles define the reviewed contract at this revision. Core, optional Push, client/MLS, security and conformance scopes are identified per source; review and engine qualification materials are informative. BCP 14 applies to capitalized requirement terms. Existing examples, notes and implementation sketches do not by themselves establish conformance. The OpenAPI artifact expresses the wire shape; it does not replace behavioral/security requirements. Contradictions found after freeze F1 are resolved only by numbered errata; this publication does not resolve them by precedence.</p><p>13 API operations · 17 schemas · 236 catalogue cases (167 Core, 40 optional Push, 29 client/MLS) · 30 design suites. No design-only result establishes a normative Provider or client PASS.</p><p class="small">{H(edition["publicationReview"])}</p></section>{''.join(crosswalk)}{''.join(bodies)}{''.join(bibliography)}</main><footer>Generated from exact CDA sources at {H(commit)}. Independent specification publication; no external runtime dependencies. <a href="#toc">Table of contents</a></footer></body></html>
'''
    out.mkdir(parents=True)
    source_inventory=[]
    for path in source_paths:
        data=read(path)
        dest=out/"source"/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        source_inventory.append({"path":path,"bytes":len(data),"sha256":sha(data)})
    (out/"index.html").write_text(doc_html,encoding="utf-8")
    evidence={"schemaVersion":1,"edition":version,"gitCommit":commit,"gitTree":tree,"cleanCheckout":True,"normativeFreeze":edition["normativeFreeze"],"certification":"NONE","renderer":{"markdown-it-py":importlib.metadata.version("markdown-it-py"),"mdurl":importlib.metadata.version("mdurl")},"renderedDocuments":len(docs),"companionProfiles":len([d for d in docs if d["path"].startswith("specification/profiles/")]),"requirementFamilies":len(families),"catalogueCases":len(case_ids),"operations":ops,"schemas":len(api["components"]["schemas"]),"openReviewFindings":len(findings),"headings":sum(len(x) for x in sections.values()),"textConservation":"PASS","sources":source_inventory,"indexSHA256":sha((out/"index.html").read_bytes())}
    dump(out/"publication-evidence.json",evidence)
    print(f"PASS CDA independent publication: {len(docs)} complete documents, {evidence['headings']} headings, {len(families)} families, {len(case_ids)} case IDs, {len(source_inventory)} exact source snapshots; {len(findings)} open review findings. SHA-256 {evidence['indexSHA256']}")

if __name__=="__main__":
    main()
