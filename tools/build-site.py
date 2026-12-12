#!/usr/bin/env python3
"""Assemble the versioned CirclePost documentation site from edition bundles.

Layout (static, relative links, suitable for GitHub Pages):
  index.html                 list of published editions
  editions.json              machine-readable list with index.json digests
  editions/<edition>/        one complete edition bundle (tools/build-specification.py)
  latest/                    copy of the edition named "latest" in site.json
  404.html, .nojekyll

The edition of the current checkout is built from the checkout. Older editions
listed in tools/publication/site.json are built from their release tag with
that tag's own builder. Nothing is deployed here.
"""
import argparse
import hashlib
import html
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
H = html.escape

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, timeout=60).decode("utf-8").strip()

def builder_style():
    spec = importlib.util.spec_from_file_location("cp_build", ROOT / "tools/build-specification.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.STYLE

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
    style = builder_style()
    head = lambda title: (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                          f'<meta name="color-scheme" content="light"><title>{H(title)}</title><style>{style}</style></head>\n')
    rows = "".join(f'<tr><td><a href="{H(x["path"])}">{H(x["edition"])}</a>{" <strong>(latest)</strong>" if x["latest"] else ""}</td>'
                   f'<td>{H(x["freeze"] or "")}</td><td>{H(x["status"])}</td><td><a href="{H(x["index"])}">index.json</a></td></tr>' for x in listing)
    (out / "index.html").write_text(
        head(edition["title"]) +
        f'<body><div class="single"><header class="doc-head"><p class="kicker">Independent technical specification</p><h1>{H(edition["title"])}</h1>'
        f'<p class="subtitle">{H(edition["subtitle"])}</p></header><main>'
        f'<p><a href="latest/">Read the latest edition ({H(site["latest"])})</a>. Each edition has a fixed address under <code>editions/&lt;edition&gt;/</code>; '
        f'<code>latest/</code> follows the newest published edition. Machine-readable list: <a href="editions.json">editions.json</a>.</p>'
        f'<h2 id="editions">Editions</h2><table><thead><tr><th>Edition</th><th>Freeze</th><th>Status</th><th>Index</th></tr></thead><tbody>{rows}</tbody></table>'
        f'<p class="small">No edition is certified. Catalogue results are NOT_RUN until actual evidence exists.</p></main></div></body></html>\n',
        encoding="utf-8")
    (out / "404.html").write_text(head("Not found — " + edition["title"]) +
        '<body><div class="single"><main><h1>Not found</h1><p>This page does not exist. Each edition lives under <code>editions/&lt;edition&gt;/</code>, the newest under <code>latest/</code>.</p></main></div></body></html>\n',
        encoding="utf-8")
    (out / ".nojekyll").write_bytes(b"")
    print(f"PASS CirclePost site: {len(listing)} edition(s), latest {site['latest']}")

if __name__ == "__main__":
    main()
