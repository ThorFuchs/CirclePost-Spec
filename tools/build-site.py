#!/usr/bin/env python3
"""Assemble the versioned CirclePost documentation site from edition bundles.

Layout (static, relative links, suitable for GitHub Pages):
  index.html                 entry page: what the protocol is, where to start, list of editions
  editions.json              machine-readable list with index.json digests
  editions/<edition>/        one complete edition bundle (tools/build-specification.py)
  latest/                    copy of the edition named "latest" in site.json
  build-info.json            edition, commit and open points for the shared status page
  404.html, site.css, site.js, icon.svg, .nojekyll

The entry page uses the frame in tools/frame, which all CirclePost sites share.

The edition of the current checkout is built from the checkout. Older editions
listed in tools/publication/site.json are built from their release tag with
that tag's own builder. Nothing is deployed here.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools/frame"))
import frame  # noqa: E402
H = html.escape
BASE = "/CirclePost-Spec/"
LEAD = ("An HTTP API for encrypted messages in a small, fixed group. The members meet directly and encrypt with MLS. "
        "The server puts the sealed messages in order, keeps them for a limited time and gives them out again.")
# Reader, first documents of the latest edition (page, link text, what it answers).
READERS = [
    ("You build an app", [
        ("cp-0001.html", "CirclePost Protocol", "the whole contract, from Circle to message"),
        ("cp-fp-001.html", "Formation", "how the members meet and check each other"),
        ("cp-mls-001.html", "MLS profile", "what a client encrypts, and how")]),
    ("You run a server", [
        ("api.html", "HTTP API", "every operation, field and answer"),
        ("cp-ap-001.html", "HTTP authentication", "which request a server may accept"),
        ("cp-rt-001.html", "Retention", "how long a message stays, and what is deleted")]),
    ("You review the design", [
        ("circlepost-security.html", "Threat model", "what it protects against, and what it does not"),
        ("rationale.html", "Rationale", "why the rules are as they are"),
        ("circlepost-issues.html", "Open issues", "what is still undecided or unproven")]),
]

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=60).decode("utf-8").strip()

def build_edition(entry, current, dest):
    if entry["edition"] == current:
        subprocess.run([sys.executable, str(ROOT / "tools/build-specification.py"), "--out", str(dest)], check=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "checkout"
        git("worktree", "add", "--detach", str(wt), "refs/tags/" + entry["tag"])
        try:
            subprocess.run([sys.executable, str(wt / "tools/build-specification.py"), "--out", str(dest)], check=True, cwd=wt)
        finally:
            git("worktree", "remove", "--force", str(wt))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise ValueError("site output directory must not already exist")
    site = json.loads((ROOT / "tools/publication/site.json").read_text())
    edition = json.loads((ROOT / "tools/publication/edition.json").read_text())
    current = edition["edition"]
    entries = site["editions"]
    assert len({e["edition"] for e in entries}) == len(entries)
    assert any(e["edition"] == current for e in entries), "current edition missing from site.json"
    assert any(e["edition"] == site["latest"] for e in entries)
    out.mkdir(parents=True)
    listing = []
    for e in entries:
        dest = out / "editions" / e["edition"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        build_edition(e, current, dest)
        idx = (dest / "index.json").read_bytes()
        meta = json.loads(idx)
        assert meta["edition"] == e["edition"]
        listing.append({"edition": e["edition"], "freeze": e.get("freeze"), "tag": e.get("tag"),
                        "status": meta["status"], "path": f"editions/{e['edition']}/",
                        "index": f"editions/{e['edition']}/index.json",
                        "indexSHA256": hashlib.sha256(idx).hexdigest(),
                        "latest": e["edition"] == site["latest"]})
    shutil.copytree(out / "editions" / site["latest"], out / "latest")
    (out / "editions.json").write_text(json.dumps({"schemaVersion": 1, "name": edition["title"], "latest": site["latest"],
                                                   "latestPath": "latest/", "editions": listing},
                                                  ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    commit = git("rev-parse", "HEAD")
    latest = out / "latest"
    entry = next(x for x in listing if x["latest"])
    errata = re.findall(r"^\| \[(CP-E\d+)\]\([^)]+\) .*\| IN FORCE (\d{4}-\d\d-\d\d) \|$", (ROOT / "spec/errata/README.md").read_text(encoding="utf-8"), re.M)
    last, last_date = errata[-1]

    def page(title, description, address, root, body):
        return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
{frame.head("protocol", address, title, description)}
<link rel="icon" href="{root}icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}site.css">
<script src="{root}site.js" defer></script>
</head>
<body>
{frame.header("protocol", root)}
{frame.preview("protocol", commit)}
<main id="main">
{body}
</main>
{frame.footer("protocol", commit)}
</body>
</html>
'''

    cards = []
    for reader, documents in READERS:
        assert all((latest / name).is_file() for name, _, _ in documents)
        cards.append(f'<li class="card"><h3>{H(reader)}</h3><ol class="plain">' + "".join(
            f'<li><a href="latest/{name}">{H(text)}</a><br><span class="note">{H(answer)}</span></li>' for name, text, answer in documents) + "</ol></li>")
    assert all(x["freeze"] for x in listing)
    rows = "".join(f'<tr><td><a href="{H(x["path"])}">{H(x["edition"])}</a>{" (latest)" if x["latest"] else ""}</td><td>{H(x["freeze"] or "")}</td>'
                   f'<td>Frozen, not certified</td><td><a href="{H(x["index"])}">index.json</a></td></tr>' for x in listing)
    (out / "index.html").write_text(page(edition["title"], LEAD, "", "./", f'''<section class="hero"><div class="wrap">
  <p class="eyebrow">Open specification · {H(site["latest"])}</p>
  <h1>{H(edition["title"])}</h1>
  <p class="lead">{H(LEAD)}</p>
  <div class="actions"><a class="button primary" href="latest/">Read the latest edition</a><a class="button" href="latest/api.html">HTTP API</a></div>
</div></section>
<section class="band alt" aria-labelledby="start"><div class="wrap">
  <h2 id="start">Where to start</h2>
  <ul class="grid">{"".join(cards)}</ul>
</div></section>
<section class="band" aria-labelledby="text"><div class="wrap">
  <h2 id="text">Which text is this?</h2>
  <dl class="facts">
    <div><dt>Frozen text</dt><dd>tag <code>{H(entry["tag"])}</code>, {H(edition["freeze"]["date"])}</dd></div>
    <div><dt>Errata applied up to</dt><dd><a href="latest/errata-readme.html">{H(last)}</a>, {H(last_date)}</dd></div>
    <div><dt>Commit</dt><dd><code>{H(commit[:12])}</code></dd></div>
  </dl>
  <p>The latest edition on this site is the frozen text with all errata in force. The <a href="{H(frame.BY_ID["protocol"]["repository"])}/releases/tag/{H(entry["tag"])}">release bundle</a> holds the text at the tag and is not changed afterwards. For an implementation, name the edition and the last erratum you follow.</p>
  <p>All 235 conformance cases are NOT_RUN and the independent review is open. No edition is certified, and no standards body endorses it.</p>
</div></section>
<section class="band alt" aria-labelledby="editions"><div class="wrap">
  <h2 id="editions">Editions</h2>
  <p class="section-lead">Each edition keeps its address under <code>editions/&lt;edition&gt;/</code>. The address <code>latest/</code> follows the newest one. For programs: <a href="editions.json">editions.json</a>.</p>
  <div class="table-scroll" tabindex="0" role="region" aria-label="Editions"><table class="facts-table"><thead><tr><th scope="col">Edition</th><th scope="col">Freeze</th><th scope="col">Status</th><th scope="col">Files</th></tr></thead><tbody>{rows}</tbody></table></div>
</div></section>'''), encoding="utf-8")
    # GitHub Pages shows this page at any depth, so its addresses are absolute.
    (out / "404.html").write_text(page("Page not found: " + edition["title"], "Page not found", None, BASE, f'''<div class="wrap page"><h1>Page not found</h1>
  <p class="lead">Each edition lives under <code>editions/&lt;edition&gt;/</code>, the newest under <code>latest/</code>.</p>
  <div class="actions"><a class="button primary" href="{BASE}">Start page</a><a class="button" href="{BASE}latest/">Latest edition</a></div></div>'''), encoding="utf-8")
    (out / "build-info.json").write_text(json.dumps({"part": "protocol", "edition": current, "commit": commit, "platforms": [],
                                                     "lastErratum": last, "open": ["235 conformance cases NOT_RUN", "Independent review"]}, indent=2) + "\n", encoding="utf-8")
    for name in ("site.css", "site.js", "icon.svg"):
        shutil.copy(ROOT / "tools/frame" / name, out / name)
    (out / ".nojekyll").write_bytes(b"")
    print(f"PASS CirclePost site: {len(listing)} edition(s), latest {site['latest']}")

if __name__ == "__main__":
    main()
