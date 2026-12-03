#!/usr/bin/env python3
"""Build a deterministic source/obligation/case traceability inventory from a validated CDA publication.

A source unit is NOT an atomic obligation. DIRECT/PARTIAL are candidate case-spec
relationships, not product evidence, complete semantic coverage or independent review.
"""
import argparse
from collections import Counter, defaultdict
import copy
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re

SEED = "protocol/conformance/traceability/obligations.json"
SEED_SHARDS = (
    SEED,
    "protocol/conformance/traceability/obligations-t2-auth.json",
    "protocol/conformance/traceability/obligations-t2-formation.json",
    "protocol/conformance/traceability/obligations-t3-delivery.json",
    "protocol/conformance/traceability/obligations-t3-continuity.json",
    "protocol/conformance/traceability/obligations-t4-resources-wire.json",
    "protocol/conformance/traceability/obligations-t4-push.json",
    "protocol/conformance/traceability/obligations-t4-evidence.json",
)
# T1 is a historical immutable input. The prefix is not a semantic deduplication rule.
SHARD_WAVES = ("Q2-T1", "Q2-T2-AUTH", "Q2-T2-FORMATION", "Q2-T3-DELIVERY", "Q2-T3-CONTINUITY", "Q2-T4-RESOURCES-WIRE", "Q2-T4-PUSH", "Q2-T4-EVIDENCE")
# Exact qualified T3 baseline inputs; future revisions require explicit reviewed migration.
PRIOR_SHARD_PINS = {
    SEED: "97b0dac1e383042c7915a6c7f33092aa0269ea94f4c4a54f138c7cfe475b5b44",
    "protocol/conformance/traceability/obligations-t2-auth.json": "1e9abb0df03b3c75c3f5faef168b5b90f30534d2681c1fbb4064c24afde93507",
    "protocol/conformance/traceability/obligations-t2-formation.json": "92330d1368450460b3e3a5c0d566bebb703ab77524525a97b8c7c4b7b78929c7",
    "protocol/conformance/traceability/obligations-t3-delivery.json": "84d255c9268bd81c5cf2e2b517733fa733dba34c3acd46a6c058bca32a222fc4",
    "protocol/conformance/traceability/obligations-t3-continuity.json": "496d905d2550880d140fdce46ac371e107f9eb6ce2fdf8d3890473a4cdde4d71",
}
EDITION = "specification/publication/edition.json"
MANIFEST = "protocol/conformance/manifest.json"
FAMILIES = "specification/publication/requirement-families.json"
QUALIFICATION = "protocol/conformance/qualification-status.json"
MACHINE = {
    "openapi": ("specification/openapi/cda-v1.json", "WIRE_CONTRACT"),
    "wire": ("protocol/conformance/wire-contract.json", "WIRE_PROJECTION"),
    "formation-admission": ("protocol/formation/wire-admission-contract.json", "SEMANTIC_ADMISSION_INDEX"),
    "formation-a-schema": ("protocol/formation/cir-f02a/CIR-F02A-wire-schema.json", "SCHEMA"),
    "formation-b-schema": ("protocol/formation/cir-f02b/CIR-F02B-wire-schema.json", "SCHEMA"),
    "manifest": (MANIFEST, "CASE_INVENTORY"),
    "families": (FAMILIES, "FAMILY_CROSSWALK"),
    "qualification": (QUALIFICATION, "EVIDENCE_STATUS"),
    "capabilities-core": ("protocol/fixtures/capabilities-core.json", "SYNTHETIC_PROJECTION"),
    "capabilities-push": ("protocol/fixtures/capabilities-push.json", "SYNTHETIC_PROJECTION"),
}
BCP14 = re.compile(r"\b(?:MUST NOT|MUST|REQUIRED|SHALL NOT|SHALL|SHOULD NOT|SHOULD|RECOMMENDED|NOT RECOMMENDED|MAY|OPTIONAL)\b")
IMPLICIT = re.compile(r"\b(?:must|shall|never|only|reject|require[sd]?|before|after|if|unless|at most|exact|no|cannot|fail closed|return[sd]?)\b", re.I)
OID = re.compile(r"^CDA-OBL-[A-Z]+-[0-9]{3,}$")
ROLES = {"positive", "negative", "boundary", "race", "review"}
COVERAGE = {"DIRECT", "PARTIAL", "NO_CASE_IDENTIFIED"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result

def load(b):
    return json.loads(b.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON: " + x)))

def canonical(obj):
    # Deterministic inventory serialization, not a CDA/RFC 8785 wire encoder.
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")

def bundle_read(bundle):
    source = bundle / "source"
    evidence_bytes = (bundle / "publication-evidence.json").read_bytes()
    e = load(evidence_bytes)
    require(e["normativeFreeze"] is False and e["certification"] == "NONE", "unexpected publication status")
    require(e["cleanCheckout"] is True, "publication not clean")
    require(re.fullmatch(r"[a-f0-9]{40}", e["gitCommit"]) and re.fullmatch(r"[a-f0-9]{40}", e["gitTree"]), "invalid source identity")
    require(sha((bundle / "index.html").read_bytes()) == e["indexSHA256"], "HTML digest mismatch")
    files = {}
    for item in e["sources"]:
        p = item["path"]
        rel = PurePosixPath(p)
        require(not rel.is_absolute() and ".." not in rel.parts and str(rel) == p, "unsafe source path: " + p)
        require(p not in files, "duplicate source: " + p)
        path = source / p
        require(path.resolve().is_relative_to(source.resolve()) and path.is_file() and not path.is_symlink(), "invalid source: " + p)
        b = path.read_bytes()
        require(len(b) == item["bytes"] and sha(b) == item["sha256"], "source digest mismatch: " + p)
        files[p] = b
    require(set(files) == {str(p.relative_to(source)) for p in source.rglob("*") if p.is_file()}, "source inventory mismatch")
    return e, sha(evidence_bytes), files

def doc_role(d):
    if d["scope"] == "informative":
        return "INFORMATIVE"
    if d["id"] in {"cda-tests", "cir-formation-crosswalk"}:
        return "EVIDENCE_CONTRACT_CANDIDATE"
    if d["scope"] == "security":
        return "SECURITY_REVIEW"
    return "NORMATIVE_CANDIDATE"

def inventory(docs, files):
    units, per_doc = [], []
    for doc in docs:
        b = files[doc["path"]]
        counts = Counter()
        headings = []
        offset = 0
        local = []
        # LF/CRLF-aware physical lines; byte offsets are into the exact UTF-8 file.
        for n, chunk in enumerate(b.splitlines(keepends=True), 1):
            raw = chunk.removesuffix(b"\n").removesuffix(b"\r")
            t = raw.decode("utf-8")
            start = offset
            offset += len(chunk)
            if not t.strip():
                continue
            h = re.match(r"^(#{1,6})\s+(.+)$", t)
            if h:
                level = len(h[1])
                headings = [(l, s) for l, s in headings if l < level] + [(level, h[2])]
            digest = sha(raw)
            counts[digest] += 1
            id_ = "CDA-SRC-" + doc["id"].upper() + "-" + digest[:24] + "-" + str(counts[digest]).zfill(3)
            signals = []
            if BCP14.search(t):
                signals.append("BCP14_TOKEN")
            if IMPLICIT.search(t):
                signals.append("IMPLICIT_LANGUAGE_HINT")
            if t.lstrip().startswith("|"):
                signals.append("TABLE_ROW")
            if h:
                signals.append("HEADING")
            if not signals:
                signals.append("OTHER_TEXT")
            u = {"id": id_, "document": doc["id"], "documentRole": doc_role(doc),
                 "path": doc["path"], "line": n, "byteStart": start,
                 "byteEndExclusive": start + len(raw), "lineSHA256": digest,
                 "sourceSHA256": sha(b), "headings": [s for _, s in headings],
                 "text": t, "signals": signals, "semanticState": "UNREVIEWED",
                 "obligationIDs": []}
            require(b[start:start+len(raw)] == raw, "line slice mismatch")
            local.append(u)
        require(offset == len(b), "line byte partition mismatch")
        require(len(local) == sum(bool(x.strip()) for x in b.decode("utf-8").splitlines()), "nonblank line count mismatch")
        units += local
        per_doc.append({"id": doc["id"], "path": doc["path"], "role": doc_role(doc),
                        "sha256": sha(b), "bytes": len(b), "units": len(local)})
    require(len({u["id"] for u in units}) == len(units), "source unit ID collision")
    return units, per_doc

def pointer_escape(s):
    return str(s).replace("~", "~0").replace("/", "~1")

def leaves(value, ptr=""):
    if isinstance(value, dict) and value:
        for key in sorted(value):
            yield from leaves(value[key], ptr + "/" + pointer_escape(key))
    elif isinstance(value, list) and value:
        for i, x in enumerate(value):
            yield from leaves(x, ptr + "/" + str(i))
    else:
        yield ptr, value

def machine_inventory(files):
    units, inputs = [], []
    for key, (path, role) in MACHINE.items():
        b = files[path]
        local = []
        for ptr, value in leaves(load(b)):
            ident = "CDA-JSRC-" + key.upper() + "-" + sha(ptr.encode("utf-8"))[:24]
            local.append({"id": ident, "input": key, "path": path, "role": role,
                          "jsonPointer": ptr, "sourceSHA256": sha(b),
                          "valueSHA256": sha(canonical(value)), "value": value,
                          "semanticState": "UNREVIEWED"})
        inputs.append({"id": key, "path": path, "role": role, "sha256": sha(b),
                       "bytes": len(b), "leafUnits": len(local)})
        units.extend(local)
    require(len({u["id"] for u in units}) == len(units), "machine unit ID collision")
    return units, inputs

def seed_mapping(seed, units, per_doc, cases, families):
    require(seed["schemaVersion"] == 1 and seed["status"] == "CURATED_MAPPING_CANDIDATES_NOT_INDEPENDENTLY_REVIEWED", "seed status")
    baseline = seed["baseline"]
    require(re.fullmatch(r"[a-f0-9]{40}", baseline["commit"]) and re.fullmatch(r"[a-f0-9]{40}", baseline["tree"]), "seed baseline identity")
    docs = {d["id"]: d for d in per_doc}
    source_digests = baseline["sourceSHA256"]
    for doc, digest in source_digests.items():
        require(doc in docs and docs[doc]["sha256"] == digest, "seed source drift: " + doc)
    by_doc = defaultdict(list)
    for u in units:
        by_doc[u["document"]].append(u)
    case_by_id = {c["id"]: c for c in cases}
    family_by_id = {f["id"]: f for f in families}
    case_families = defaultdict(list)
    for f in families:
        for c in f["caseIDs"]:
            case_families[c].append(f["id"])
    found, result = set(), []
    for o in seed["obligations"]:
        ident = o["id"]
        require(OID.fullmatch(ident) and ident not in found, "invalid/duplicate obligation ID: " + ident)
        found.add(ident)
        require(o["actor"] in {"provider", "client", "application", "conformance-assessor", "operator"}, "invalid actor: " + ident)
        require(all(isinstance(o[k], str) and o[k].strip() for k in ("condition", "requirement", "remaining")), "missing semantic field: " + ident)
        require(o["semanticReview"] == "PENDING_INDEPENDENT_REVIEW" and o["actualEvidence"] == "NOT_RUN", "evidence promotion forbidden: " + ident)
        require(o["coverage"] in COVERAGE, "invalid coverage state: " + ident)
        document, quote = o["source"]["document"], o["source"]["quote"]
        require(document in source_digests and isinstance(quote, str) and quote.strip(), "unbound seed source: " + ident)
        matches = [u for u in by_doc[document] if quote in u["text"]]
        require(len(matches) == 1 and matches[0]["text"].count(quote) == 1, "source excerpt missing/ambiguous: " + ident)
        u = matches[0]
        prefix = u["text"].split(quote, 1)[0].encode("utf-8")
        start = u["byteStart"] + len(prefix)
        require(o["familyIDs"] and len(set(o["familyIDs"])) == len(o["familyIDs"]) and set(o["familyIDs"]) <= set(family_by_id), "unknown/duplicate family: " + ident)
        links = []
        seen_links = set()
        for link in o["caseLinks"]:
            cid, role = link["caseID"], link["role"]
            require(cid in case_by_id and role in ROLES and (cid, role) not in seen_links, "invalid case link: " + ident + "/" + cid)
            seen_links.add((cid, role))
            case = case_by_id[cid]
            links.append({**link, "title": case["title"], "suite": case["suite"],
                          "expected": case["expected"], "evidenceRequired": case["evidenceRequired"],
                          "caseFamilyIDs": case_families[cid],
                          "crossFamily": not bool(set(o["familyIDs"]) & set(case_families[cid]))})
        require(bool(links) == (o["coverage"] != "NO_CASE_IDENTIFIED"), "coverage/link contradiction: " + ident)
        result.append({**o, "source": {**o["source"], "sourceUnitID": u["id"],
                                      "path": u["path"], "line": u["line"],
                                      "sourceSHA256": u["sourceSHA256"], "lineSHA256": u["lineSHA256"],
                                      "byteStart": start, "byteEndExclusive": start + len(quote.encode("utf-8"))},
                       "caseLinks": links})
    return result

def negative_checks(seed, units, docs, cases, families):
    tests = []
    def bad(name, mutate):
        s = copy.deepcopy(seed)
        mutate(s)
        try:
            seed_mapping(s, units, docs, cases, families)
        except ValueError:
            tests.append(name)
        else:
            raise ValueError("negative check accepted: " + name)
    bad("duplicate-obligation-id", lambda s: s["obligations"].append(copy.deepcopy(s["obligations"][0])))
    bad("source-digest-drift", lambda s: s["baseline"]["sourceSHA256"].update({s["obligations"][0]["source"]["document"]: "0"*64}))
    bad("missing-source-quote", lambda s: s["obligations"][0]["source"].update(quote="__unbound_excerpt__"))
    bad("unknown-case", lambda s: s["obligations"][0]["caseLinks"][0].update(caseID="CDA-Z999"))
    bad("retired-case", lambda s: s["obligations"][0]["caseLinks"][0].update(caseID="CDA-W001"))
    bad("unknown-family", lambda s: s["obligations"][0]["familyIDs"].append("REQ-UNBOUND"))
    bad("duplicate-case-link", lambda s: s["obligations"][0]["caseLinks"].append(copy.deepcopy(s["obligations"][0]["caseLinks"][0])))
    bad("invalid-case-role", lambda s: s["obligations"][0]["caseLinks"][0].update(role="PASS"))
    bad("product-evidence-promotion", lambda s: s["obligations"][0].update(actualEvidence="PASS"))
    bad("independent-review-promotion", lambda s: s["obligations"][0].update(semanticReview="APPROVED"))
    bad("missing-residual", lambda s: s["obligations"][0].update(remaining=""))
    bad("false-no-case-state", lambda s: s["obligations"][0].update(coverage="NO_CASE_IDENTIFIED"))
    bad("empty-direct-links", lambda s: s["obligations"][0].update(caseLinks=[]))
    return tests

def verify_prior_shards(files):
    for path, digest in PRIOR_SHARD_PINS.items():
        require(path in files and sha(files[path]) == digest, "qualified prior shard changed or missing: " + path)

def prior_pin_negative_checks(files):
    tests = []
    for path in PRIOR_SHARD_PINS:
        for mode in ("changed", "missing"):
            modified = dict(files)
            if mode == "changed":
                modified[path] = files[path] + b" "
            else:
                del modified[path]
            try:
                verify_prior_shards(modified)
            except ValueError:
                tests.append("prior-shard-" + mode + "-" + PurePosixPath(path).name)
            else:
                raise ValueError("prior shard conservation failure accepted: " + path)
    return tests

def map_shards(shards, units, docs, cases, families):
    require(tuple(path for path, _ in shards) == SEED_SHARDS, "missing, reordered or duplicate shard")
    result, seen, pinned = [], set(), {}
    for (path, seed), wave in zip(shards, SHARD_WAVES):
        require(seed.get("wave", "Q2-T1") == wave, "shard identity mismatch: " + path)
        require(not seed.get("excludedUnboundCandidates"), "unresolved source bindings in shard: " + path)
        for document, digest in seed["baseline"]["sourceSHA256"].items():
            require(document not in pinned or pinned[document] == digest, "inconsistent shard source pin: " + document)
            pinned[document] = digest
        mapped = seed_mapping(seed, units, docs, cases, families)
        require(mapped, "empty shard: " + path)
        for o in mapped:
            require(o["id"] not in seen, "duplicate cross-shard obligation: " + o["id"])
            seen.add(o["id"])
            result.append({**o, "ledgerShard": path, "mappingWave": wave})
    return result

def shard_negative_checks(shards, units, docs, cases, families):
    tests = []
    def bad(name, mutate):
        s = copy.deepcopy(list(shards))
        mutate(s)
        try:
            map_shards(s, units, docs, cases, families)
        except ValueError:
            tests.append(name)
        else:
            raise ValueError("negative shard check accepted: " + name)
    bad("missing-shard", lambda s: s.pop())
    bad("reordered-shards", lambda s: s.reverse())
    bad("duplicate-shard-path", lambda s: s.__setitem__(1, s[0]))
    def duplicate_obligation(s):
        original = copy.deepcopy(s[0][1]["obligations"][0])
        doc = original["source"]["document"]
        s[1][1]["baseline"]["sourceSHA256"][doc] = s[0][1]["baseline"]["sourceSHA256"][doc]
        s[1][1]["obligations"].append(original)
    bad("duplicate-cross-shard-obligation", duplicate_obligation)
    def conflicting_pin(s):
        doc, digest = next(iter(s[0][1]["baseline"]["sourceSHA256"].items()))
        s[1][1]["baseline"]["sourceSHA256"][doc] = "0"*64
    bad("conflicting-shard-source-pin", conflicting_pin)
    bad("unbound-candidate-in-shard", lambda s: s[2][1].update(excludedUnboundCandidates=[{"id":"unbound"}]))
    bad("wrong-shard-wave", lambda s: s[1][1].update(wave="Q2-T1"))
    return tests

def tsv(headers, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")

def build(bundle):
    e, evidence_hash, files = bundle_read(bundle)
    edition, manifest = load(files[EDITION]), load(files[MANIFEST])
    families = load(files[FAMILIES])["groups"]
    qual = load(files[QUALIFICATION])
    verify_prior_shards(files)
    shards = [(path, load(files[path])) for path in SEED_SHARDS]
    seed = shards[0][1]
    require(edition["edition"] == e["edition"] == manifest["protocolVersion"] == qual["edition"], "edition mismatch")
    require(edition["normativeFreeze"] is False and edition["certification"] == "NONE", "unexpected edition status")
    docs, cases = edition["documents"], manifest["cases"]
    require(len(docs) == 21 and len({d["id"] for d in docs}) == len({d["path"] for d in docs}) == 21, "document identity inventory")
    require(len([d for d in docs if d["path"].startswith("specification/profiles/")]) == 12, "profile count")
    ids = {c["id"] for c in cases}
    require(len(ids) == len(cases) == 236 and not ids.intersection(manifest["retiredIDs"]) and len(set(manifest["retiredIDs"])) == 5, "case identity inventory")
    require(Counter(c["suite"] for c in cases) == {"core":167,"push":40,"client-mls":29}, "case suite partition")
    require(len(families) == len({f["id"] for f in families}) == 14 and Counter(i for f in families for i in f["caseIDs"]) == Counter(c["id"] for c in cases), "family partition")
    require(Counter(c["id"] for c in qual["actualCaseResults"]) == Counter(c["id"] for c in cases) and all(c["status"] == "NOT_RUN" for c in qual["actualCaseResults"]), "actual evidence not conserved")
    require(len(manifest["designSuites"]) == len({s["id"] for s in manifest["designSuites"]}) == 30, "design identity inventory")
    units, per_doc = inventory(docs, files)
    machine_units, machine_inputs = machine_inventory(files)
    obligations = map_shards(shards, units, per_doc, cases, families)
    tests = negative_checks(seed, units, per_doc, cases, families)
    extra_tests = shard_negative_checks(shards, units, per_doc, cases, families) + prior_pin_negative_checks(files)
    shard_inventory = [{"path":path,"wave":wave,"sha256":sha(files[path]),"baseline":data["baseline"],
                        "obligationCandidates":len(data["obligations"])}
                       for (path,data),wave in zip(shards,SHARD_WAVES)]
    reverse = defaultdict(list)
    source_reverse = defaultdict(list)
    for o in obligations:
        s = o["source"]
        b = files[s["path"]]
        require(b[s["byteStart"]:s["byteEndExclusive"]].decode("utf-8") == s["quote"], "quote byte slice mismatch")
        source_reverse[s["sourceUnitID"]].append(o["id"])
        for l in o["caseLinks"]:
            reverse[l["caseID"]].append({"obligationID": o["id"], "role": l["role"]})
    for u in units:
        if u["id"] in source_reverse:
            u["semanticState"] = "SEED_PARTIALLY_DECOMPOSED"
            u["obligationIDs"] = sorted(source_reverse[u["id"]])
    for d in per_doc:
        d["seedObligations"] = sum(o["source"]["document"] == d["id"] for o in obligations)
        d["seedTouchedUnits"] = sum(u["document"] == d["id"] and bool(u["obligationIDs"]) for u in units)
        d["fullyReviewedUnits"] = 0
    case_index = [{**c, "actualEvidence": "NOT_RUN", "seedLinks": sorted(reverse.get(c["id"], []), key=lambda x:(x["obligationID"],x["role"]))} for c in cases]
    linked_cases = sum(bool(c["seedLinks"]) for c in case_index)
    expected_links = Counter((l["caseID"], o["id"], l["role"]) for o in obligations for l in o["caseLinks"])
    actual_links = Counter((c["id"], l["obligationID"], l["role"]) for c in case_index for l in c["seedLinks"])
    require(actual_links == expected_links, "reverse case-link index mismatch")
    require(linked_cases == len(reverse) == len({cid for cid, _, _ in expected_links}), "linked-case count mismatch")
    require(all(reverse.values()), "empty reverse buckets must not count as linked")
    summary = {"schemaVersion": 1, "status": "SOURCE_INVENTORY_AND_CURATED_TRACEABILITY_SEED_ONLY",
               "edition": e["edition"], "gitCommit": e["gitCommit"], "gitTree": e["gitTree"],
               "publicationEvidenceSHA256": evidence_hash, "seedSHA256": sha(files[SEED]),
               "shardInventory": shard_inventory,
               "qualifiedPriorShardPins": PRIOR_SHARD_PINS,
               "documents": len(docs), "profiles": 12, "sourceUnits": len(units),
               "sourceUnitsByDocumentRole": dict(Counter(u["documentRole"] for u in units)),
               "sourceUnitsWithBCP14Tokens": sum("BCP14_TOKEN" in u["signals"] for u in units),
               "sourceUnitsWithoutBCP14Tokens": sum("BCP14_TOKEN" not in u["signals"] for u in units),
               "sourceUnitStates": dict(Counter(u["semanticState"] for u in units)),
               "structuredInputs": len(machine_inputs), "structuredLeafUnits": len(machine_units),
               "structuredUnitsSemanticallyReviewed": 0,
               "atomicSeedCandidates": len(obligations),
               "seedByDocument": dict(Counter(o["source"]["document"] for o in obligations)),
               "seedByWave": dict(Counter(o["mappingWave"] for o in obligations)),
               "seedNoCaseIdentified": [o["id"] for o in obligations if o["coverage"]=="NO_CASE_IDENTIFIED"],
               "seedCoverageStates": dict(Counter(o["coverage"] for o in obligations)),
               "seedCaseLinks": sum(len(o["caseLinks"]) for o in obligations),
               "casesWithSeedLinks": linked_cases, "casesWithoutSeedLinks": len(cases)-linked_cases,
               "requirementFamilies": len(families), "actualCaseInventory": len(cases), "actualCaseNOT_RUN": len(cases),
               "retiredCaseIDs": manifest["retiredIDs"], "designSuiteCount": len(manifest["designSuites"]),
               "negativeChecks": {"passed": len(tests)+len(extra_tests), "names": tests+extra_tests},
               "semanticCoverageComplete": False, "independentReviewComplete": False,
               "AC-F014": "OPEN", "normativeFreeze": False, "certification": "NONE",
               "limitations": ["Source units are physical nonblank lines, not atomic obligations; all units remain open to semantic review, including headings and informative material.",
                               "JSON units are leaf/empty-container pointers, not an exhaustive semantic decomposition of schema interactions.",
                               "DIRECT/PARTIAL are candidate relationships to case specifications, not passed tests or complete coverage; a touched line may contain other obligations.",
                               "IDs of exact text lines survive line movement; changed text creates a new source ID and duplicate-identical-line ordinal changes need review. Atomic IDs are maintained explicitly and never auto-reused.",
                               "The T1–T4 shards are deliberately incomplete; they are source-specific candidates, not a deduplicated canonical obligation count. Semantic overlaps across profiles and all residual conditions require review; no complete requirement count or coverage percentage is claimed."]}
    ledger = {"summary": summary, "documents": per_doc, "structuredInputs": machine_inputs,
              "sourceUnits": units, "structuredUnits": machine_units, "obligations": obligations,
              "caseIndex": case_index, "requirementFamilies": families,
              "seedBaseline": seed["baseline"], "seedShards": shard_inventory}
    outputs = {"ledger.json": canonical(ledger), "summary.json": canonical(summary),
               "obligations.tsv": tsv(["id","document","line","actor","condition","requirement","coverage","case_links","remaining","actual_evidence","mapping_wave"],
                   ([o["id"],o["source"]["document"],o["source"]["line"],o["actor"],o["condition"],o["requirement"],o["coverage"],
                     " ".join(l["caseID"]+":"+l["role"] for l in o["caseLinks"]),o["remaining"],o["actualEvidence"],o["mappingWave"]] for o in obligations)),
               "source-units.tsv": tsv(["id","document","role","line","state","signals","obligations","text"],
                   ([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),
               "case-index.tsv": tsv(["id","suite","evidence_required","actual_evidence","seed_links","expected"],
                   ([c["id"],c["suite"],c["evidenceRequired"],c["actualEvidence"]," ".join(l["obligationID"]+":"+l["role"] for l in c["seedLinks"]),c["expected"]] for c in case_index))}
    outputs["SHA256SUMS"] = "".join(sha(b)+"  "+name+"\n" for name,b in sorted(outputs.items())).encode("ascii")
    return outputs, summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("publication", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    outputs, summary = build(args.publication.resolve())
    if args.verify:
        require(args.out.is_dir() and {p.name for p in args.out.iterdir()} == set(outputs), "traceability output inventory mismatch")
        for path, b in outputs.items():
            require((args.out/path).read_bytes() == b, "traceability output drift: " + path)
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        require(not any(args.out.iterdir()), "traceability output must be empty")
        for path, b in outputs.items():
            (args.out/path).write_bytes(b)
    print("PASS Q2-T4 " + ("readback" if args.verify else "build") + ": " +
          str(summary["documents"]) + " documents; " + str(summary["sourceUnits"]) + " nonblank source units; " +
          str(summary["structuredLeafUnits"]) + " JSON leaf units; " + str(summary["atomicSeedCandidates"]) +
          " curated obligation candidates; " + str(summary["casesWithSeedLinks"]) +
          "/236 case IDs linked by seed; " + str(summary["negativeChecks"]["passed"]) +
          " negative checks. AC-F014 OPEN; actual case PASS not inferred.")

if __name__ == "__main__":
    main()
