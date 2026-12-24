#!/usr/bin/env python3
"""Build a deterministic, offline, independent CirclePost edition bundle.

No second normative text is authored here. Render the complete source files,
copy exact input bytes, assign stable section/case anchors, and hash the bundle.

Output (one directory per edition, flat, relative links only):
  index.html          edition landing page
  <document-id>.html  one page per edition document (21)
  <note-id>.html      rationale, design notes, errata, history, repository notes
  all.html            all 21 documents on one page (print and full-text search)
  api.html            HTTP API reference rendered from the OpenAPI document
  families.html, references.html, downloads.html
  index.json          machine-readable artifact index with SHA-256
  publication-evidence.json, source/ (exact source snapshots)

Not W3C ReSpec/pubrules certification and not a Delivery Service conformance test.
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
import sys
from urllib.parse import unquote, urlsplit
from markdown_it import MarkdownIt
from markdown_it.token import Token

ROOT = Path(__file__).resolve().parent.parent
PUB = "tools/publication/"
sys.path.insert(0, str(ROOT / "tools/frame"))
import frame  # noqa: E402  header links and colours shared by all CirclePost sites
H = html.escape
SENTINEL = "@@A:"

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

# The repository README opens with a banner and badges. An edition carries no
# images, so its page shows the banner's alternative text as the heading. The
# exact source snapshot keeps the block.
BANNER = re.compile(r'\A<!-- circlepost-banner:start -->\n.*?<img alt="([^"<>]+)".*?\n<!-- circlepost-banner:end -->\n', re.S)

def markdown_source(path):
    text = read(path).decode("utf-8")
    if path != "README.md":
        return text
    text, count = BANNER.subn(lambda m: "# " + html.unescape(m[1]) + "\n", text)
    if count != 1 or "circlepost-banner" in text:
        raise ValueError("unexpected README banner block")
    return text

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

def note_id(path):
    stem = path[:-3]
    if stem.startswith("spec/"):
        stem = stem[5:]
    return slug(stem.replace("/", "-"))

def tracked_sources():
    paths = git("ls-files", "-z").split("\0")
    selected = []
    for path in paths:
        p = PurePosixPath(path)
        # Explicit publishing boundary: documentation, schema and synthetic
        # fixtures only. No operational databases, secrets or provider code.
        if path.startswith(".github/workflows/") and p.suffix == ".yml":
            # The build and release recipes travel with the bundle they produced.
            selected.append(path)
            continue
        if any(part.startswith(".") for part in p.parts):
            continue
        if path.startswith("test-vectors/"):
            # Complete vector tree, so that SHA256SUMS verifies inside the bundle.
            selected.append(path)
        elif (path.startswith(("spec/", "schemas/", "conformance/", "tools/publication/"))
                and p.suffix in (".md", ".json", ".txt")):
            selected.append(path)
        elif path.startswith("tools/frame/") and p.suffix != ".md":
            selected.append(path)
        elif path in ("README.md", "HISTORY.md", "LICENSE", "tools/DESIGN-SUITES.md",
                       "tools/build-specification.py",
                       "tools/build-site.py",
                       "tools/validate-baseline.py",
                       "tools/run-conformance.mjs",
                       "conformance/evidence.mjs",
                       "conformance/review-policy.mjs",
                       "conformance/wire-policy.mjs",
                       "tools/verify-review-evidence.mjs",
                       "package.json"):
            selected.append(path)
    return sorted(set(selected))

def palette():
    """The shared colours. An edition loads nothing, so they are written into each page."""
    colours = js("tools/frame/palette.json")["site"]
    block = lambda scheme: ":root{" + "".join(f"--{name}:{value};" for name, value in colours[scheme].items()) + "}"
    return "\n:root{color-scheme:light dark}" + block("light") + "@media screen and (prefers-color-scheme:dark){" + block("dark") + "}"

STYLE = palette() + """
*{box-sizing:border-box}html{scroll-padding-top:1rem}
body{margin:0;font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--ink);background:var(--wash)}
.single{margin:0 auto;padding:2.5rem 1.8rem 4rem;max-width:79rem}
header.doc-head{border-bottom:1px solid var(--line);padding:1.6rem 0 1.5rem}
.kicker{font-size:.88rem;text-transform:uppercase;letter-spacing:.11em;font-weight:650;color:var(--accent)}
h1{font-size:clamp(2rem,4vw,2.8rem);line-height:1.12;margin:.6rem 0}h2{font-size:1.6rem;line-height:1.3;border-bottom:1px solid var(--line);padding-bottom:.4rem;margin-top:3rem;color:var(--accent)}h3{font-size:1.3rem;margin-top:2rem}h4{font-size:1.1rem;margin-top:1.5rem}h5{font-size:1rem}
a{color:var(--accent);text-decoration:underline;text-underline-offset:.14em;overflow-wrap:anywhere}a:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.subtitle{font-size:1.2rem;color:var(--muted);max-width:50rem}.status{border-left:4px solid var(--warn-ink);background:var(--warn-bg);padding:.8rem 1rem;margin:1.25rem 0}.meta{display:grid;grid-template-columns:max-content 1fr;gap:.2rem 1.25rem;font-size:.92rem}.meta dt{font-weight:650}.meta dd{margin:0;overflow-wrap:anywhere}
nav.toc{background:var(--code-bg);padding:1.1rem 1.5rem;margin:2rem 0}nav.toc h2{margin-top:0}nav ul{margin:.25rem 0 .45rem}summary{cursor:pointer;font-weight:600}li{margin:.2rem 0}.source-note{font-size:.86rem;color:var(--muted);margin:.3rem 0 1.3rem}.scope{font-size:.75rem;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);font-weight:650;margin:0}
table{width:100%;border-collapse:collapse;font-size:.91rem;margin:1rem 0;overflow-wrap:anywhere}th,td{text-align:left;vertical-align:top;padding:.55rem .7rem;border:1px solid var(--line)}th{background:var(--code-bg);font-weight:650}
code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.91em}code{background:var(--code-bg);padding:.08em .23em;overflow-wrap:anywhere}pre{padding:1rem;background:var(--code-bg);overflow:auto;border:1px solid var(--line);white-space:pre-wrap;overflow-wrap:anywhere}pre code{padding:0}blockquote{margin:1rem 0;padding:.6rem 1rem;border-left:3px solid var(--line);color:var(--muted)}
.doc{margin-top:3rem}.doc>h2{margin-top:0}.families td:first-child{min-width:9rem}.refs dt{font-weight:650;margin-top:.7rem}.refs dd{margin:0 0 .5rem}.small{font-size:.88rem;color:var(--muted)}footer{border-top:1px solid var(--line);margin-top:3rem;padding-top:1rem;color:var(--muted);font-size:.85rem}
.skip{position:absolute;left:-999px}.skip:focus{left:1rem;top:1rem;background:var(--surface);padding:.4rem;z-index:9}
.topbar{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem 1.5rem;padding:.7rem 1.5rem;border-bottom:1px solid var(--line);background:var(--surface)}
.brand{font-weight:750;font-size:1.1rem;text-decoration:none;color:var(--ink)}.badge{font-size:.78rem;font-weight:650;background:var(--code-bg);border:1px solid var(--line);border-radius:1rem;padding:.05rem .6rem;color:var(--muted)}
.topnav{display:flex;flex-wrap:wrap;gap:.2rem 1.1rem;margin-left:auto;font-size:.93rem}.topnav a{text-decoration:none}.topnav a[aria-current]{font-weight:700;text-decoration:underline}
.layout{display:grid;grid-template-columns:17.5rem minmax(0,1fr);gap:2.5rem;max-width:88rem;margin:0 auto;padding:0 1.5rem}
.sidebar{grid-column:1;grid-row:1;position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:1.4rem 0 2rem;font-size:.9rem}
.sidebar h2{font-size:.74rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);border:0;margin:1.2rem 0 .3rem;padding:0}.sidebar ul{list-style:none;padding:0;margin:0}.sidebar li{margin:.12rem 0}.sidebar a{text-decoration:none;display:block;padding:.1rem .4rem;border-radius:.25rem}
.sidebar a[aria-current]{background:var(--code-bg);font-weight:700}.sidebar ul.sections{margin:.2rem 0 .5rem .7rem;border-left:2px solid var(--line);padding-left:.4rem;font-size:.85rem}
main,footer{overflow-wrap:break-word}main.page{grid-column:2;padding:1.6rem 0 4rem;min-width:0}.jump{display:none}main.page>section.doc{margin-top:0}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(16rem,1fr));gap:1rem;margin:1.5rem 0}.card{background:var(--surface);border:1px solid var(--line);border-radius:.85rem;padding:1rem 1.1rem}.card h3{margin:0 0 .4rem;font-size:1.08rem}.card p{margin:.2rem 0;font-size:.9rem;color:var(--muted)}
.method{display:inline-block;min-width:4.2rem;text-align:center;font:700 .8rem ui-monospace,monospace;border-radius:.25rem;padding:.1rem .4rem;color:#fff;background:#3d5a6c}.m-get{background:#1f6f43}.m-put{background:#8a5a00}.m-post{background:#9e1b5b}.m-delete{background:#8f2d2d}
.op{background:var(--surface);border:1px solid var(--line);border-radius:.85rem;padding:.2rem 1.1rem 1rem;margin:1.5rem 0}.op h3{font-family:ui-monospace,monospace;font-size:1.05rem}
.cp-strip a:focus-visible{outline-color:#fff}.preview{background:var(--warn-bg);color:var(--warn-ink);font-size:.9rem;padding:.55rem 1.5rem;border-bottom:1px solid var(--line)}.preview a{color:inherit}.preview code{background:none;padding:0}
.nw{white-space:nowrap}table.compact th{white-space:nowrap}.nw code{overflow-wrap:normal;white-space:nowrap}
@media(max-width:900px){.layout{grid-template-columns:1fr;gap:0}main.page,.sidebar{grid-column:1;grid-row:auto}.sidebar{position:static;max-height:none;border-top:1px solid var(--line)}main.page{padding-bottom:1.5rem}.jump{display:block;margin-top:0}}
@media(max-width:900px){table.compact{display:block;overflow-x:auto}}
@media(max-width:600px){.single{padding:1.25rem .9rem}.meta{grid-template-columns:1fr}th,td{padding:.35rem}table{font-size:.83rem}nav.toc{padding:.7rem}h2{font-size:1.45rem}.layout{padding:0 .9rem}}
@media print{.cp-strip{display:none!important}.topbar,.sidebar,.skip,.jump{display:none}.layout{display:block}body{font-size:10pt}nav.toc{background:white}a{color:inherit}h2,h3,h4{break-after:avoid}tr{break-inside:avoid}pre{white-space:pre-wrap}.single .doc{break-before:page}.status{background:white}}
"""

SCOPE_GROUP = {"core": "Core", "core-and-client": "Core", "client": "Client",
               "optional-admission": "Optional", "optional-push": "Optional",
               "conformance": "Conformance and registers", "security": "Security",
               "informative": "Informative"}
GROUP_ORDER = ["Protocol", "Core", "Client", "Optional", "Conformance and registers", "Security",
               "Informative", "Rationale and design notes", "Change control", "Repository notes"]
FIXED_PAGES = {"index", "all", "api", "families", "references", "downloads"}

def note_group(path):
    if path == "spec/RATIONALE.md" or path.startswith("spec/design-notes/"):
        return "Rationale and design notes"
    if path.startswith("spec/errata/") or path == "HISTORY.md":
        return "Change control"
    return "Repository notes"

def artifact_info(path, data):
    """Role, media type and status of a machine-readable artifact, or None."""
    if path == "schemas/openapi/circlepost-v1.json":
        return "openapi", "application/vnd.oai.openapi+json;version=3.1", "frozen"
    if path in ("schemas/error-codes.json", "schemas/requirements.json"):
        return "register", "application/json", "derived"
    if path in ("conformance/manifest.json", "conformance/wire-contract.json"):
        return "conformance-contract", "application/json", "frozen"
    if path == "conformance/qualification-status.json":
        return "qualification-status", "application/json", "informative"
    if path in ("tools/publication/edition.json", "tools/publication/requirement-families.json"):
        return "publication-metadata", "application/json", "informative"
    if path == "test-vectors/SHA256SUMS":
        return "checksums", "text/plain", "derived"
    if path.startswith("test-vectors/") and path.endswith(".json"):
        obj = json.loads(data)
        if isinstance(obj, dict) and "$schema" in obj:
            return "json-schema", "application/schema+json", "frozen"
        return ("fixture" if path.startswith("test-vectors/fixtures/") else "test-vector"), "application/json", "frozen"
    return None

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
    manifest = js("conformance/manifest.json")
    api = js("schemas/openapi/circlepost-v1.json")
    version = edition["edition"]
    freeze = edition["freeze"]
    assert version == manifest["protocolVersion"] == api["info"]["version"] == js("package.json")["version"]
    assert edition["normativeFreeze"] is True and edition["certification"] == "NONE"
    for name in ("core", "push"):
        assert js("test-vectors/fixtures/capabilities-"+name+".json")["version"] == version
    docs = edition["documents"]
    # Consolidated baseline draft.23: 21 documents, 14 profiles.
    assert len(docs) == 21 and len({d["id"] for d in docs}) == len(docs)
    assert len([d for d in docs if d["path"].startswith("spec/profiles/")]) == 14
    source_paths = tracked_sources()
    source_set = set(source_paths)
    assert freeze["record"] in source_set
    expected_profiles = {p for p in source_paths if p.startswith("spec/profiles/") and p.endswith(".md")}
    assert expected_profiles == {d["path"] for d in docs if d["path"].startswith("spec/profiles/")}
    assert all(d["path"] in source_set for d in docs)
    case_ids = [c["id"] for c in manifest["cases"]]
    assigned = [i for g in families for i in g["caseIDs"]]
    assert len(case_ids) == 235 and len(set(case_ids)) == 235
    assert len(assigned) == len(case_ids) and set(assigned) == set(case_ids)
    assert len(families) == 14 and len({g["id"] for g in families}) == 14
    suites = {}
    for c in manifest["cases"]:
        suites[c["suite"]] = suites.get(c["suite"], 0) + 1
    md = MarkdownIt("commonmark", {"html":False,"linkify":False,"typographer":False}).enable("table")
    document_by_path = {d["path"]:d for d in docs}
    notes = [{"id":note_id(p),"path":p,"group":note_group(p)} for p in source_paths
             if p.endswith(".md") and p not in document_by_path]
    note_by_path = {n["path"]:n for n in notes}
    page_ids = [d["id"] for d in docs] + [n["id"] for n in notes]
    assert len(set(page_ids)) == len(page_ids) and not set(page_ids) & FIXED_PAGES
    # Every anchor lives on exactly one page of the multi-page edition.
    anchor_page = {}
    heading_map, sections, originals, tokens_by_id, heading_tokens = {}, {}, {}, {}, {}
    def add_anchor(anchor, page):
        if anchor in anchor_page:
            raise ValueError(f"duplicate anchor {anchor}")
        anchor_page[anchor] = page
    for item in docs + notes:
        source = markdown_source(item["path"])
        tokens = md.parse(source)
        originals[item["id"]] = md.renderer.render(tokens, md.options, {})
        tokens_by_id[item["id"]] = tokens
        headings, htoks = [], []
        for i,t in enumerate(tokens):
            if t.type != "heading_open":
                continue
            level = int(t.tag[1:])
            title = tokens[i+1].content
            anchor = section_anchor(item["id"], title, level)
            add_anchor(anchor, item["id"]+".html")
            heading_map[(item["path"], slug(title))] = anchor
            headings.append((level,title,anchor))
            t.attrSet("id", anchor)
            htoks.append((t, tokens[i+2], level))
        assert headings and headings[0][0] == 1 and headings[0][2] == item["id"], item["path"]
        sections[item["id"]] = headings
        heading_tokens[item["id"]] = htoks
        if item["path"] not in document_by_path:
            continue
        for i,t in enumerate(tokens):
            if t.type != "tr_open" or i+2 >= len(tokens):
                continue
            if tokens[i+1].type != "td_open" or tokens[i+2].type != "inline":
                continue
            value = tokens[i+2].content.strip()
            if re.fullmatch(r"CP-[A-Z]\d{3}|AC-F\d{3}",value):
                add_anchor(value.lower(), item["id"]+".html")
                t.attrSet("id",value.lower())
    doc_anchors = {a for a,p in anchor_page.items() if p[:-5] in {d["id"] for d in docs}}
    assert {x.lower() for x in case_ids} <= doc_anchors
    findings = {"ac-f"+str(i).zfill(3) for i in range(1,15)}
    assert findings <= doc_anchors
    assert all(a in doc_anchors for g in families for a in g["anchors"])
    assert all(x.lower() in doc_anchors for g in families for x in g["findings"])
    refs = edition["references"]
    ref_items = refs["normative"] + refs["informative"]
    ref_anchors = {r["id"]:"ref-"+r["id"].lower() for r in ref_items}
    assert len(ref_anchors) == len(ref_items)
    for a in ref_anchors.values():
        add_anchor(a, "references.html")
    for a in ("normative-references", "informative-references"):
        add_anchor(a, "references.html")
    for g in families:
        add_anchor(g["id"].lower(), "families.html")
    add_anchor("requirement-families", "families.html")
    add_anchor("conformance-scope", "index.html")
    profile_ids = {d["id"].upper():d["id"] for d in docs if d["path"].startswith("spec/profiles/")}
    reference_pattern = re.compile(r"\b(?:RFC \d{4}|CP-[A-Z]{2,3}-\d{3})\b")
    def link_for(value):
        if value.startswith("RFC "):
            key = value.replace(" ","")
            return SENTINEL+ref_anchors[key] if key in ref_anchors else None
        return SENTINEL+profile_ids[value] if value in profile_ids else None
    def rewrite_href(item, href):
        u = urlsplit(href)
        if u.scheme in ("https","http"):
            return href
        if u.scheme or u.netloc or u.query or u.path.startswith("/"):
            raise ValueError(f"unsupported local href {item['path']}: {href}")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(item["path"]),unquote(u.path))) if u.path else item["path"]
        if path.endswith("/") or (ROOT/path).is_dir():
            readme = posixpath.join(path.rstrip("/"), "README.md")
            if readme in note_by_path and not u.fragment:
                return SENTINEL+note_by_path[readme]["id"]
            # A directory has no page: point at the bundled source directory index.
            path = path.rstrip("/")
            if not any(p.startswith(path+"/") for p in source_set):
                raise ValueError(f"unbundled directory link {item['path']}: {href}")
            return "downloads.html"
        if path not in source_set:
            raise ValueError(f"missing bundled source {item['path']}: {href} -> {path}")
        target = document_by_path.get(path) or note_by_path.get(path)
        if target:
            if u.fragment:
                anchor = heading_map.get((path,unquote(u.fragment)))
                if not anchor:
                    raise ValueError(f"unresolved document fragment {item['path']}: {href}")
            else:
                anchor = target["id"]
            return SENTINEL+anchor
        return "source/"+path+("#"+u.fragment if u.fragment else "")
    def rewrite_inline(item,t):
        if not t.children:
            return
        children, depth = [],0
        for x in t.children:
            if x.type == "link_open":
                x.attrSet("href",rewrite_href(item,x.attrGet("href")))
                depth += 1
            if x.type == "link_close":
                depth -= 1
            if x.type != "text" or depth:
                children.append(x)
                continue
            start=0
            for match in reference_pattern.finditer(x.content):
                href=link_for(match.group())
                if not href or href==SENTINEL+item["id"]:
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
    def render(item_id, shift):
        for open_t, close_t, level in heading_tokens[item_id]:
            open_t.tag = close_t.tag = "h"+str(min(level+shift,6))
        return md.renderer.render(tokens_by_id[item_id], md.options, {})
    single_pages = {d["id"]+".html" for d in docs} | {"families.html","references.html","index.html"}
    def resolve(fragment, current):
        """Turn anchor sentinels into links. current=None renders all.html."""
        def sub(m):
            a = m.group(1)
            page = anchor_page[a]
            if current is None:
                here = "all.html"
                if page in single_pages and page != "index.html":
                    page = "all.html"
                elif a == "conformance-scope":
                    page = "all.html"
            else:
                here = current
            return 'href="'+("" if page == here else page)+"#"+a+'"'
        return re.sub(r'href="'+re.escape(SENTINEL)+r'([^"]+)"', sub, fragment)
    single_bodies, doc_pages = [], {}
    for item in docs + notes:
        for t in tokens_by_id[item["id"]]:
            if t.type=="inline":
                rewrite_inline(item,t)
        rendered=render(item["id"], 0)
        original_text = rendered_text(originals[item["id"]])
        if rendered_text(rendered)!=original_text:
            raise ValueError("publication text conservation failed: "+item["path"])
        note=f'<p class="source-note"><a href="source/{H(item["path"])}">Exact source</a> · SHA-256 <code>{sha(read(item["path"]))}</code></p>'
        if item["path"] in document_by_path:
            scope=f'<p class="scope">{H(item["scope"])}</p>'
            doc_pages[item["id"]]=f'<section class="doc" data-source="{H(item["path"])}" data-scope="{H(item["scope"])}">{scope}{note}{rendered}</section>'
            shifted=render(item["id"], 1)
            assert rendered_text(shifted)==original_text
            single_bodies.append(f'<section class="doc" data-source="{H(item["path"])}" data-scope="{H(item["scope"])}">{scope}{note}{shifted}</section>')
        else:
            doc_pages[item["id"]]=f'<section class="doc note" data-note="{H(item["path"])}">{note}{rendered}</section>'
    # Editorial, non-normative navigation and crosswalk.
    crosswalk=['<section id="requirement-families"><h2>Requirement families and test crosswalk</h2><p class="small">Informative coverage index. A family link is not proof of obligation-level coverage or a passed test. See AC-F014.</p><table class="families"><thead><tr><th>Family</th><th>Source clauses</th><th>Related normative case IDs</th><th>Open findings</th></tr></thead><tbody>']
    for g in families:
        anchors=" · ".join(f'<a href="{SENTINEL}{H(a)}">{H(a)}</a>' for a in g["anchors"])
        cases=" ".join(f'<a href="{SENTINEL}{i.lower()}">{i}</a>' for i in g["caseIDs"])
        issues=" ".join(f'<a href="{SENTINEL}{i.lower()}">{i}</a>' for i in g["findings"])
        crosswalk.append(f'<tr id="{g["id"].lower()}"><th scope="row">{H(g["id"])}<br>{H(g["title"])}</th><td>{anchors}</td><td>{cases}</td><td>{issues}</td></tr>')
    crosswalk.append("</tbody></table></section>")
    crosswalk="".join(crosswalk)
    bibliography=[]
    for kind in ("normative","informative"):
        bibliography.append(f'<section id="{kind}-references"><h2>{kind.title()} references</h2><dl class="refs">')
        for ref in refs[kind]:
            bibliography.append(f'<dt id="{ref_anchors[ref["id"]]}">[{H(ref["id"])}]</dt><dd><a href="{H(ref["url"])}">{H(ref["title"])}</a></dd>')
        bibliography.append("</dl></section>")
    bibliography="".join(bibliography)
    ops=sum(1 for path in api["paths"].values() for op in path.values() if isinstance(op,dict) and "operationId" in op)
    assert ops==13 and len(api["components"]["schemas"])==17  # includes issueAdmissionTokens (CP-CA-001)
    freeze_text=f'frozen baseline {freeze["id"]} ({H(freeze["date"])})'
    sotd=(f'<section class="status" id="sotd"><strong>Status of this document.</strong> Edition {H(version)}, {freeze_text}. '
          f'It describes only the rules in force; history is preserved under the Git tag cda-history-draft21. Normative content is fixed; it changes only through '
          f'<a href="{SENTINEL}errata-readme">numbered errata</a>. It is not a W3C document, W3C Recommendation, IETF Internet-Draft or RFC and has no standards-body endorsement. '
          f'<a href="{SENTINEL}circlepost-issues--open-architecture-review-findings">Open architecture review findings</a> and independent security and interoperability review remain open and are resolved through errata. '
          f'All {len(case_ids)} catalogue cases are NOT_RUN. No Delivery Service or client certification. The specification is licensed under the Apache License 2.0; the license grants no certification and no right to claim conformance.</section>')
    scope_html=(f'<section id="conformance-scope"><h2>Conformance scope</h2><p>The main specification and its profiles define the contract of this edition. '
                f'Core, optional Push, optional client admission, client/MLS, security and conformance scopes are identified per document; review and engine qualification materials are informative. '
                f'BCP 14 applies to capitalized requirement terms. Examples, notes and implementation sketches do not by themselves establish conformance. The OpenAPI document expresses the wire shape; it does not replace behavioral and security requirements. '
                f'Contradictions found after freeze {freeze["id"]} are resolved only by numbered errata; this publication does not resolve them by precedence.</p>'
                f'<p>{ops} API operations · {len(api["components"]["schemas"])} schemas · {len(case_ids)} catalogue cases ({suites.get("core",0)} Core, {suites.get("push",0)} optional Push, {suites.get("client-mls",0)} client/MLS) · {len(manifest["designSuites"])} design suites. '
                f'No design-only result establishes a normative Delivery Service or client PASS.</p><p class="small">{H(edition["publicationReview"])}</p></section>')
    errata=re.findall(r"^\| \[(CP-E\d+)\]\(([^)]+)\.md\) .*\| IN FORCE (\d{4}-\d\d-\d\d) \|$",read("spec/errata/README.md").decode("utf-8"),re.M)
    last_id,last_file,last_date=errata[-1]
    tag=next(e["tag"] for e in js(PUB+"site.json")["editions"] if e["edition"]==version)
    text_state=(f'Errata up to <a href="{SENTINEL}{note_by_path["spec/errata/"+last_file+".md"]["id"]}">{last_id}</a> ({last_date}) are applied. '
                f'The tag <code>{H(tag)}</code> marks the frozen text of {H(freeze["date"])}.')
    meta=(f'<dl class="meta"><dt>Edition</dt><dd>{H(version)}</dd><dt>Edition date</dt><dd>{H(edition["date"])}</dd><dt>Freeze</dt><dd>{H(freeze["id"])}, {H(freeze["date"])} (<a href="{SENTINEL}{note_by_path[freeze["record"]]["id"]}">record</a>)</dd><dt>This text</dt><dd>{text_state}</dd>'
          f'<dt>Status</dt><dd>{H(edition["status"])}</dd><dt>Source commit</dt><dd><code>{H(commit)}</code></dd><dt>Source tree</dt><dd><code>{H(tree)}</code></dd><dt>API namespace</dt><dd><code>{H(edition["apiNamespace"])}</code></dd>'
          f'<dt>Machine-readable</dt><dd><a href="index.json">index.json</a> · <a href="source/schemas/openapi/circlepost-v1.json">OpenAPI 3.1</a> · <a href="source/conformance/manifest.json">Conformance manifest</a> · <a href="publication-evidence.json">Build evidence</a></dd></dl>')
    # --- all.html: the complete edition on one page ---
    toc=['<nav class="toc" aria-label="Table of contents" id="toc"><h2>Table of contents</h2><ul><li><a href="#conformance-scope">Conformance scope</a></li><li><a href="#requirement-families">Requirement families and test crosswalk</a></li>']
    for doc in docs:
        headings=sections[doc["id"]]
        toc.append(f'<li><details{" open" if doc["id"]=="cp-0001" else ""}><summary><a href="#{doc["id"]}">{H(doc["title"])}</a></summary><ul>')
        toc.extend(f'<li><a href="#{a}">{H(title)}</a></li>' for level,title,a in headings[1:])
        toc.append("</ul></details></li>")
    toc.append('<li><a href="#normative-references">Normative references</a></li><li><a href="#informative-references">Informative references</a></li></ul></nav>')
    # A bundle also stands on its own, so "Protocol" leads to its overview.
    family=frame.strip("protocol","index.html","")+frame.preview("protocol",commit)
    head=lambda title:f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="generator" content="CirclePost build-specification"><title>{H(title)}</title><style>{STYLE}</style></head>\n'
    all_html=(head(f'{edition["title"]} — {version} (all documents)')+
        f'<body><a class="skip" href="#content">Skip to content</a>{family}<div class="single"><header class="doc-head"><p class="kicker">CP-0001 · Independent technical specification · <a href="index.html">multi-page edition</a></p><h1>{H(edition["title"])}</h1><p class="subtitle">{H(edition["subtitle"])}</p>'
        f'{meta}{sotd}<p><strong>Abstract.</strong> {H(edition["abstract"])}</p></header>'
        f'{"".join(toc)}<main id="content">{scope_html}{crosswalk}{"".join(single_bodies)}{bibliography}</main>'
        f'<footer>Generated from exact CirclePost sources at {H(commit)}. Independent specification publication; no external runtime dependencies. <a href="#toc">Table of contents</a></footer></div></body></html>\n')
    all_html=resolve(all_html, None)
    # --- multi-page site ---
    groups={}
    for doc in docs:
        g="Protocol" if doc["id"]=="cp-0001" else SCOPE_GROUP[doc["scope"]]
        groups.setdefault(g,[]).append((doc["id"],doc["title"]))
    for n in notes:
        title=sections[n["id"]][0][1]
        groups.setdefault(n["group"],[]).append((n["id"],title))
    titles={i:t for g in groups.values() for i,t in g}
    TOP=[("index.html","Overview"),("cp-0001.html","Specification"),("api.html","API"),("errata-readme.html","Errata"),("downloads.html","Downloads"),("all.html","All on one page")]
    def page(current, title, body, kicker=""):
        top="".join(f'<a href="{h}"{" aria-current=\"page\"" if h==current else ""}>{H(t)}</a>' for h,t in TOP)
        side=[]
        for g in GROUP_ORDER:
            if g not in groups:
                continue
            side.append(f'<h2>{H(g)}</h2><ul>')
            for pid,t in groups[g]:
                href=pid+".html"
                cur=' aria-current="page"' if href==current else ""
                side.append(f'<li><a href="{href}"{cur}>{H(t)}</a>')
                if href==current and len(sections.get(pid,[]))>1:
                    side.append('<ul class="sections">'+"".join(f'<li><a href="#{a}">{H(tt)}</a></li>' for lv,tt,a in sections[pid][1:] if lv==2)+'</ul>')
                side.append('</li>')
            side.append('</ul>')
        side.append('<h2>Reference</h2><ul>'+"".join(f'<li><a href="{h}"{" aria-current=\"page\"" if h==current else ""}>{t}</a></li>' for h,t in (("api.html","HTTP API reference"),("families.html","Requirement families"),("references.html","References"),("downloads.html","Downloads and index.json")))+'</ul>')
        doc_html=(head(f'{title} — {edition["title"]} {version}')+
            f'<body><a class="skip" href="#content">Skip to content</a>{family}<header class="topbar"><a class="brand" href="index.html">{H(edition["title"])}</a><span class="badge">{H(version)} · {H(freeze["id"])}</span><nav class="topnav" aria-label="Site">{top}</nav></header>'
            f'<div class="layout"><main class="page" id="content"><p class="jump"><a href="#navigation">All documents and sections</a></p>{kicker}{body}'
            f'<footer>Edition {H(version)}, {freeze_text}. Generated from exact CirclePost sources at <code>{H(commit[:12])}</code>. Normative text is the Markdown source; this rendering adds navigation only. No certification.</footer></main><nav class="sidebar" id="navigation" aria-label="Documents">{"".join(side)}</nav></div></body></html>\n')
        return resolve(doc_html, current)
    pages={}
    for pid in page_ids:
        pages[pid+".html"]=page(pid+".html", titles[pid], doc_pages[pid])
    pages["families.html"]=page("families.html","Requirement families",crosswalk)
    pages["references.html"]=page("references.html","References",bibliography)
    pages["all.html"]=all_html
    # API reference, rendered from the OpenAPI document. Informative view of a normative artifact.
    comps=api["components"]
    def deref(node):
        if isinstance(node,dict) and "$ref" in node:
            ref=node["$ref"]; assert ref.startswith("#/components/")
            v=api
            for s in ref[2:].split("/"):
                v=v[s]
            return v
        return node
    def tdesc(s):
        if not isinstance(s,dict):
            return ""
        if "$ref" in s:
            name=s["$ref"].rsplit("/",1)[1]
            return f'<a href="#schema-{H(name.lower())}">{H(name)}</a>'
        parts=[]
        for key in ("oneOf","anyOf","allOf"):
            if key in s:
                parts.append(key+": "+" | ".join(tdesc(x) or "object" for x in s[key]))
        t=s.get("type")
        if t=="array":
            parts.append("array of "+(tdesc(s.get("items",{})) or "items"))
        elif t:
            parts.append(H(t if isinstance(t,str) else " | ".join(t)))
        if "const" in s:
            parts.append(f'const <code>{H(json.dumps(s["const"],ensure_ascii=False))}</code>')
        if "enum" in s:
            parts.append("one of "+", ".join(f'<code>{H(json.dumps(x,ensure_ascii=False))}</code>' for x in s["enum"]))
        for k in ("format","contentEncoding"):
            if k in s:
                parts.append(f'{k} <code>{H(str(s[k]))}</code>')
        for k in ("minLength","maxLength","minimum","maximum","minItems","maxItems","maxProperties"):
            if k in s:
                parts.append(f'{k} {H(str(s[k]))}')
        if "pattern" in s:
            parts.append(f'pattern <code>{H(s["pattern"])}</code>')
        return "; ".join(parts)
    def mdtext(text):
        return md.render(text) if text else ""
    def props_table(s):
        s=deref(s)
        if not isinstance(s,dict) or "properties" not in s:
            return ""
        req=set(s.get("required",[]))
        rows="".join(f'<tr><td class="nw"><code>{H(k)}</code>{"<br><strong>required</strong>" if k in req else ""}</td><td>{tdesc(v)}</td><td>{mdtext(v.get("description","")) if isinstance(v,dict) else ""}</td></tr>' for k,v in s["properties"].items())
        extra='' if s.get("additionalProperties",True) is not False else '<p class="small">No additional properties.</p>'
        return f'<table><thead><tr><th>Field</th><th>Type and constraints</th><th>Description</th></tr></thead><tbody>{rows}</tbody></table>{extra}'
    def json_details(label,obj):
        return f'<details><summary>{H(label)}</summary><pre><code>{H(json.dumps(obj,ensure_ascii=False,indent=2))}</code></pre></details>'
    methods=("get","put","post","delete","patch")
    api_ops=[]
    for p,item in api["paths"].items():
        for m in methods:
            if m in item:
                api_ops.append((p,m,item[m],item.get("parameters",[])))
    op_index="".join(f'<tr><td><span class="method m-{m}">{m.upper()}</span></td><td><a href="#op-{H(o["operationId"].lower())}"><code>{H(p)}</code></a></td><td>{H(o.get("summary",""))}</td></tr>' for p,m,o,_ in api_ops)
    op_html=[]
    for p,m,o,common in api_ops:
        params=[deref(x) for x in common+o.get("parameters",[])]
        prow="".join(f'<tr><td class="nw"><code>{H(x["name"])}</code></td><td class="nw">{H(x["in"])}</td><td class="nw">{"yes" if x.get("required") else "no"}</td><td>{tdesc(x.get("schema",{}))}</td><td>{mdtext(x.get("description",""))}</td></tr>' for x in params)
        ptable=f'<h4>Parameters</h4><table class="compact"><thead><tr><th>Name</th><th>In</th><th>Required</th><th>Schema</th><th>Description</th></tr></thead><tbody>{prow}</tbody></table>' if params else ""
        body=""
        if "requestBody" in o:
            rb=deref(o["requestBody"])
            body="<h4>Request body</h4>"+"".join(f'<p><code>{H(mt)}</code>: {tdesc(c.get("schema",{}))}</p>' for mt,c in rb.get("content",{}).items())+mdtext(rb.get("description",""))
        rrows=[]
        for status,r in o["responses"].items():
            r=deref(r)
            media="<br>".join(f'<code>{H(mt)}</code>: {tdesc(c.get("schema",{}))}' for mt,c in r.get("content",{}).items())
            rrows.append(f'<tr><td class="nw"><strong>{H(status)}</strong></td><td>{mdtext(r.get("description",""))}</td><td>{media}</td></tr>')
        ext="".join(f'<p class="small"><code>{H(k)}</code>: <code>{H(json.dumps(v,ensure_ascii=False))}</code></p>' for k,v in o.items() if k.startswith("x-"))
        sec="none (unauthenticated)" if o.get("security")==[] else ("signed request (CP-AP-001)" if o.get("security",api.get("security")) else "none")
        op_html.append(f'<section class="op" id="op-{H(o["operationId"].lower())}"><h3><span class="method m-{m}">{m.upper()}</span> {H(p)}</h3><p><strong>{H(o.get("summary",""))}</strong> · operationId <code>{H(o["operationId"])}</code> · authentication: {H(sec)}</p>{mdtext(o.get("description",""))}{ext}{ptable}{body}<h4>Responses</h4><table class="compact"><thead><tr><th>Status</th><th>Description</th><th>Content</th></tr></thead><tbody>{"".join(rrows)}</tbody></table>{json_details("OpenAPI operation object",o)}</section>')
    schema_html="".join(f'<section class="op" id="schema-{H(n.lower())}"><h3>{H(n)}</h3><p>{tdesc({k:v for k,v in s.items() if k!="properties"})}</p>{mdtext(s.get("description",""))}{props_table(s)}{json_details("JSON Schema",s)}</section>' for n,s in comps["schemas"].items())
    sec_html="".join(f'<tr><td><code>{H(n)}</code></td><td>{H(s.get("type",""))} in {H(s.get("in",""))}</td><td>{mdtext(s.get("description",""))}</td></tr>' for n,s in comps.get("securitySchemes",{}).items())
    api_body=(f'<h1 id="api">HTTP API reference</h1><p class="small">Rendered from <a href="source/schemas/openapi/circlepost-v1.json">schemas/openapi/circlepost-v1.json</a> (OpenAPI {H(api["openapi"])}, version {H(api["info"]["version"])}). '
              f'The OpenAPI document expresses the wire shape. Behavior, ordering and security rules are in <a href="{SENTINEL}cp-0001">CP-0001</a> and its profiles.</p>'
              f'{mdtext(api["info"].get("description",""))}<h2 id="api-operations">Operations</h2><table><thead><tr><th>Method</th><th>Path</th><th>Summary</th></tr></thead><tbody>{op_index}</tbody></table>'
              f'{"".join(op_html)}<h2 id="api-security">Request authentication headers</h2><table><thead><tr><th>Name</th><th>Kind</th><th>Description</th></tr></thead><tbody>{sec_html}</tbody></table>'
              f'<h2 id="api-schemas">Schemas</h2>{schema_html}')
    pages["api.html"]=page("api.html","HTTP API reference",api_body)
    # Machine-readable artifact index.
    artifacts=[]
    for path in source_paths:
        data=read(path)
        info=artifact_info(path,data)
        if not info:
            continue
        role,media,status=info
        entry={"path":"source/"+path,"sourcePath":path,"role":role,"mediaType":media,"status":status,"bytes":len(data),"sha256":sha(data)}
        if role=="json-schema":
            sid=json.loads(data).get("$id")
            if sid:
                entry["schemaId"]=sid
        artifacts.append(entry)
    documents=[{"id":d["id"],"title":d["title"],"scope":d["scope"],"html":d["id"]+".html","source":{"path":"source/"+d["path"],"sourcePath":d["path"],"mediaType":"text/markdown","sha256":sha(read(d["path"]))}} for d in docs]
    note_entries=[{"id":n["id"],"title":titles[n["id"]],"group":n["group"],"html":n["id"]+".html","source":{"path":"source/"+n["path"],"sourcePath":n["path"],"mediaType":"text/markdown","sha256":sha(read(n["path"]))}} for n in notes]
    index={"schemaVersion":1,"name":edition["title"],"edition":version,"editionDate":edition["date"],"freeze":freeze,"status":edition["status"],
           "normativeFreeze":edition["normativeFreeze"],"certification":"NONE","apiNamespace":edition["apiNamespace"],"gitCommit":commit,"gitTree":tree,
           "conformance":{"catalogueCases":len(case_ids),"actualResults":"NOT_RUN","designSuites":len(manifest["designSuites"])},
           "entryPoints":{"html":"index.html","allInOne":"all.html","apiReference":"api.html","openapi":"source/schemas/openapi/circlepost-v1.json","errorCodes":"source/schemas/error-codes.json","requirements":"source/schemas/requirements.json","conformanceManifest":"source/conformance/manifest.json","testVectorChecksums":"source/test-vectors/SHA256SUMS"},
           "documents":documents,"notes":note_entries,"artifacts":artifacts}
    index_bytes=(json.dumps(index,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
    roles={}
    for a in artifacts:
        roles.setdefault(a["role"],[]).append(a)
    dl=[f'<h1 id="downloads">Downloads and machine-readable index</h1><p>Every file of this edition is listed in <a href="index.json">index.json</a> (schema version 1) with path, role, media type, status and SHA-256. '
        f'Implementations pin the edition and verify files against these digests, and test vectors also against <a href="source/test-vectors/SHA256SUMS">test-vectors/SHA256SUMS</a>. '
        f'Status <em>frozen</em>: part of freeze {H(freeze["id"])}, changed only through errata. <em>derived</em>: generated from a frozen source. <em>informative</em>: no normative force.</p>']
    ROLE_TITLES=[("openapi","OpenAPI document"),("register","Derived registers"),("conformance-contract","Conformance contract"),("json-schema","JSON Schemas"),
                 ("test-vector","Test vectors"),("fixture","Wire fixtures"),("checksums","Test-vector checksums"),("qualification-status","Qualification status"),("publication-metadata","Publication metadata")]
    assert set(roles)<={r for r,_ in ROLE_TITLES}
    for role,role_title in ROLE_TITLES:
        if role not in roles:
            continue
        dl.append(f'<h2 id="role-{H(role)}">{H(role_title)} <code>{H(role)}</code></h2><table class="compact"><thead><tr><th>File</th><th>Media type</th><th>Status</th><th>Bytes</th><th>SHA-256</th></tr></thead><tbody>')
        dl.extend(f'<tr><td><a href="{H(a["path"])}">{H(a["sourcePath"])}</a>{"<br><code>"+H(a["schemaId"])+"</code>" if "schemaId" in a else ""}</td><td class="nw"><code>{H(a["mediaType"])}</code></td><td class="nw">{H(a["status"])}</td><td class="nw">{a["bytes"]}</td><td><code>{a["sha256"]}</code></td></tr>' for a in roles[role])
        dl.append("</tbody></table>")
    dl.append('<h2 id="role-documents">Document sources</h2><table><thead><tr><th>Document</th><th>Markdown source</th><th>SHA-256</th></tr></thead><tbody>')
    dl.extend(f'<tr><td><a href="{d["html"]}">{H(d["title"])}</a></td><td><a href="{H(d["source"]["path"])}">{H(d["source"]["sourcePath"])}</a></td><td><code>{d["source"]["sha256"]}</code></td></tr>' for d in documents)
    dl.append("</tbody></table>")
    pages["downloads.html"]=page("downloads.html","Downloads","".join(dl))
    # Landing page.
    def status_line(path):
        for line in read(path).decode("utf-8").splitlines():
            if line.startswith("**Status:**"):
                text=rendered_text(md.renderInline(line[len("**Status:**"):].strip())).strip()
                return text if len(text)<=170 else text[:167].rsplit(" ",1)[0]+" …"
        return ""
    cards=[(g,groups[g]) for g in GROUP_ORDER[:7] if g in groups]
    doc_by_id={d["id"]:d for d in docs}
    reading=[]
    for g,items in cards:
        lis="".join(f'<li><a href="{pid}.html">{H(t)}</a>'+(f'<br><span class="small">{H(status_line(doc_by_id[pid]["path"]))}</span>' if status_line(doc_by_id[pid]["path"]) else "")+'</li>' for pid,t in items)
        reading.append(f'<h3>{H(g)}</h3><ul>{lis}</ul>')
    landing=(f'<header class="doc-head"><p class="kicker">Independent technical specification</p><h1 id="overview">{H(edition["title"])}</h1><p class="subtitle">{H(edition["subtitle"])}</p>{meta}{sotd}<p><strong>Abstract.</strong> {H(edition["abstract"])}</p></header>'
             f'<div class="cards"><div class="card"><h3><a href="cp-0001.html">Read the specification</a></h3><p>CP-0001 and the 14 profiles, one page each, with stable section anchors.</p></div>'
             f'<div class="card"><h3><a href="api.html">HTTP API reference</a></h3><p>{ops} operations and {len(comps["schemas"])} schemas, rendered from the OpenAPI document.</p></div>'
             f'<div class="card"><h3><a href="errata-readme.html">Errata and freeze</a></h3><p>Numbered errata in force and the freeze record {H(freeze["id"])}.</p></div>'
             f'<div class="card"><h3><a href="downloads.html">Downloads</a></h3><p>OpenAPI, registers, conformance manifest, JSON Schemas and test vectors with SHA-256; <a href="index.json">index.json</a>.</p></div>'
             f'<div class="card"><h3><a href="all.html">All on one page</a></h3><p>All {len(docs)} documents in one file, for printing and full-text search.</p></div></div>'
             f'<h2 id="documents">Documents</h2>{"".join(reading)}{scope_html}')
    pages["index.html"]=page("index.html","Overview",landing)
    # Write the bundle.
    out.mkdir(parents=True)
    source_inventory=[]
    for path in source_paths:
        data=read(path)
        dest=out/"source"/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        source_inventory.append({"path":path,"bytes":len(data),"sha256":sha(data)})
    page_inventory=[]
    for name in sorted(pages):
        data=pages[name].encode("utf-8")
        (out/name).write_bytes(data)
        page_inventory.append({"path":name,"bytes":len(data),"sha256":sha(data)})
    (out/"index.json").write_bytes(index_bytes)
    evidence={"schemaVersion":2,"edition":version,"freeze":freeze["id"],"gitCommit":commit,"gitTree":tree,"cleanCheckout":True,"normativeFreeze":edition["normativeFreeze"],"certification":"NONE",
              "renderer":{"markdown-it-py":importlib.metadata.version("markdown-it-py"),"mdurl":importlib.metadata.version("mdurl")},
              "renderedDocuments":len(docs),"renderedNotes":len(notes),"companionProfiles":len([d for d in docs if d["path"].startswith("spec/profiles/")]),
              "requirementFamilies":len(families),"catalogueCases":len(case_ids),"operations":ops,"schemas":len(comps["schemas"]),"openReviewFindings":len(findings),
              "headings":sum(len(sections[d["id"]]) for d in docs),"textConservation":"PASS","sources":source_inventory,"pages":page_inventory,
              "indexSHA256":sha(pages["index.html"].encode("utf-8")),"allInOneSHA256":sha(pages["all.html"].encode("utf-8")),"indexJSONSHA256":sha(index_bytes)}
    dump(out/"publication-evidence.json",evidence)
    print(f"PASS CirclePost edition bundle: {len(docs)} documents, {len(notes)} notes, {len(pages)} pages, {evidence['headings']} headings, {len(families)} families, {len(case_ids)} case IDs, {len(artifacts)} indexed artifacts, {len(source_inventory)} exact source snapshots; {len(findings)} open review findings. all.html SHA-256 {evidence['allInOneSHA256']}")

if __name__=="__main__":
    main()
