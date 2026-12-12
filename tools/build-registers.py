#!/usr/bin/env python3
"""Derive the machine-readable registers from their normative sources (CP-E01 §6).

schemas/error-codes.json   <- spec/ERROR-CODES.md (status/code table)
schemas/requirements.json  <- conformance/manifest.json + tools/publication/requirement-families.json
test-vectors/SHA256SUMS    <- every file under test-vectors/

The derived files are never edited by hand. With --check the script fails when a
committed register differs from what the sources produce; without it the registers
are rewritten. Design artefacts only: no conformance claim.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def j(p):
    return json.loads((ROOT / p).read_bytes())


def dump(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def error_codes():
    text = (ROOT / "spec/ERROR-CODES.md").read_text()
    rows = re.findall(r"^\| (\d{3}) \| (circlepost\.[a-z_]+) \| (.*?) \| (.*?) \|\s*$", text, re.M)
    assert rows, "no error rows in spec/ERROR-CODES.md"
    codes = {}
    for status, code, meaning, behavior in rows:
        e = codes.setdefault(code, {"code": code, "httpStatus": [], "meaning": [], "clientBehavior": []})
        e["httpStatus"].append(int(status))
        if meaning not in e["meaning"]:
            e["meaning"].append(meaning)
        if behavior not in e["clientBehavior"]:
            e["clientBehavior"].append(behavior)
    return {
        "schemaVersion": 1,
        "edition": j("tools/publication/edition.json")["edition"],
        "source": "spec/ERROR-CODES.md",
        "note": "Derived register; spec/ERROR-CODES.md is normative.",
        "codes": [codes[k] for k in sorted(codes)],
    }


def requirements():
    m = j("conformance/manifest.json")
    fam = j("tools/publication/requirement-families.json")["groups"]
    family_of = {i: g["id"] for g in fam for i in g["caseIDs"]}
    return {
        "schemaVersion": 1,
        "edition": m["protocolVersion"],
        "source": ["conformance/manifest.json", "tools/publication/requirement-families.json"],
        "note": "Derived register of conformance cases; not a statement of passed evidence.",
        "retiredIDs": m["retiredIDs"],
        "families": [{"id": g["id"], "title": g["title"], "anchors": g["anchors"]} for g in fam],
        "cases": [
            {"id": c["id"], "suite": c["suite"], "family": family_of[c["id"]], "title": c["title"],
             "evidenceRequired": c["evidenceRequired"]}
            for c in m["cases"]
        ],
    }


def sums():
    base = ROOT / "test-vectors"
    files = sorted(p for p in base.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(base).as_posix()}\n" for p in files).encode()


TARGETS = {
    "schemas/error-codes.json": lambda: dump(error_codes()),
    "schemas/requirements.json": lambda: dump(requirements()),
    "test-vectors/SHA256SUMS": sums,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    bad = []
    for rel, make in TARGETS.items():
        want = make()
        path = ROOT / rel
        if a.check:
            if not path.is_file() or path.read_bytes() != want:
                bad.append(rel)
        else:
            path.write_bytes(want)
    if bad:
        sys.exit("FAIL registers out of date (run tools/build-registers.py): " + ", ".join(bad))
    print(("PASS" if a.check else "WROTE") + " registers: " + ", ".join(TARGETS))


if __name__ == "__main__":
    main()
