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
    "protocol/conformance/traceability/obligations-t5-residual.json",
)
# T1 is a historical immutable input. The prefix is not a semantic deduplication rule.
SHARD_WAVES = ("Q2-T1", "Q2-T2-AUTH", "Q2-T2-FORMATION", "Q2-T3-DELIVERY", "Q2-T3-CONTINUITY", "Q2-T4-RESOURCES-WIRE", "Q2-T4-PUSH", "Q2-T4-EVIDENCE", "Q2-T5-RESIDUAL")
# Exact qualified T5 baseline inputs; future revisions require explicit reviewed migration.
PRIOR_SHARD_PINS = {
    SEED: "97b0dac1e383042c7915a6c7f33092aa0269ea94f4c4a54f138c7cfe475b5b44",
    "protocol/conformance/traceability/obligations-t2-auth.json": "1e9abb0df03b3c75c3f5faef168b5b90f30534d2681c1fbb4064c24afde93507",
    "protocol/conformance/traceability/obligations-t2-formation.json": "92330d1368450460b3e3a5c0d566bebb703ab77524525a97b8c7c4b7b78929c7",
    "protocol/conformance/traceability/obligations-t3-delivery.json": "84d255c9268bd81c5cf2e2b517733fa733dba34c3acd46a6c058bca32a222fc4",
    "protocol/conformance/traceability/obligations-t3-continuity.json": "496d905d2550880d140fdce46ac371e107f9eb6ce2fdf8d3890473a4cdde4d71",
    "protocol/conformance/traceability/obligations-t4-resources-wire.json": "9453a57fdce69d129d6cbb85d6eeba7570304d2b2a35bfe37ea6487a3f0c3652",
    "protocol/conformance/traceability/obligations-t4-push.json": "04e0b4e9a803cb8e8dc2e5c309b7e41a4addcee56b60d0737d5225fc283e8e60",
    "protocol/conformance/traceability/obligations-t4-evidence.json": "f500b4c1238934e6b2dbd9fc62265b4336f509691bf336bf561012a4f5dc9221",
    "protocol/conformance/traceability/obligations-t5-residual.json": "65871e5defd751bd90e62bd6457d1f6ad7bde4afc89bce25528c3746a2fb31c5",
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

T5_POLICY = "protocol/conformance/traceability/t5-consolidation.json"
T5_BASE_COMMIT = "da76dd18ff12ee973bb3be4155ae237caad8416c"
T5_BASE_TREE = "fcc47ca9554f01231b1df076dd28521f9d6b6f14"

def validate_t5(policy, obligations, case_index):
    require(policy["schemaVersion"] == 1 and policy["status"] == "CONSOLIDATION_REVIEW_CANDIDATE_NOT_CLOSURE", "invalid T5 policy state")
    require(policy["baseline"] == {"commit":T5_BASE_COMMIT,"tree":T5_BASE_TREE,"priorCandidateCount":934,
        "priorCaseLinkCount":1694,"priorLinkedCaseCount":215,"priorActualCaseCount":236}, "T5 predecessor identity")
    require(policy["globalGate"] == {"semanticCoverageComplete":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"}, "T5 gate promotion")
    by_id = {o["id"]:o for o in obligations}
    by_case = {c["id"]:c for c in case_index}
    require(len(by_id) == len(obligations) == 949 and len(by_case) == len(case_index) == 236, "T5 inventory")
    require(all(o["semanticReview"]=="PENDING_INDEPENDENT_REVIEW" and o["actualEvidence"]=="NOT_RUN" for o in obligations), "semantic or product promotion")
    require(all(c["actualEvidence"]=="NOT_RUN" for c in case_index), "actual case promotion")
    prior = [o for o in obligations if o["mappingWave"] != "Q2-T5-RESIDUAL"]
    old_cases = {l["caseID"] for o in prior for l in o["caseLinks"]}
    require(len(prior)==934 and sum(len(o["caseLinks"]) for o in prior)==1694 and len(old_cases)==215, "predecessor inventory changed")
    old_unlinked = set(by_case)-old_cases
    group_ids, members, representative = set(), set(), {}
    for g in policy["groups"]:
        m = g["members"]
        require(g["id"] not in group_ids and g["disposition"]=="EQUIVALENCE_CANDIDATE_SHARED_NUCLEUS" and
                g["review"]=="PENDING_INDEPENDENT_REVIEW", "invalid group disposition")
        require(len(m)>=2 and len(m)==len(set(m)) and set(m)<=set(by_id) and not (set(m)&members), "duplicate/unknown group member")
        require(g["representative"] in m and len({by_id[x]["actor"] for x in m})==1, "invalid representative/cross-actor grouping")
        require(g["reason"].strip() and g["residual"].strip(), "missing group rationale or residual")
        group_ids.add(g["id"])
        members.update(m)
        for x in m: representative[x] = g["representative"]
    relation_ids, pairs = set(),set()
    kinds = {"COMPLEMENT","SPECIALIZATION","CROSS_ACTOR","ALTERNATIVE_BRANCH","MAPPING_CORRECTION"}
    for r in policy["relations"]:
        a,b = r["from"],r["to"]
        require(r["id"] not in relation_ids and a!=b and a in by_id and b in by_id and (a,b,r["kind"]) not in pairs, "invalid/duplicate relation")
        require(r["kind"] in kinds and r["review"]=="PENDING_INDEPENDENT_REVIEW" and r["rationale"].strip(), "invalid relation disposition")
        if r["kind"]=="CROSS_ACTOR": require(by_id[a]["actor"]!=by_id[b]["actor"], "cross-actor relation has same actor")
        relation_ids.add(r["id"]); pairs.add((a,b,r["kind"]))
    seen_cases, audit_edges = set(),set()
    for c in policy["priorUnlinkedCases"]:
        cid, oids = c["caseID"],c["obligationIDs"]
        require(cid in old_unlinked and cid not in seen_cases, "not a unique predecessor-unlinked case")
        require(oids and len(oids)==len(set(oids)) and set(oids)<=set(by_id), "unbound case audit")
        require(c["disposition"]=="CANDIDATE_CASE_REVIEW_LINK" and c["semanticReview"]=="PENDING_INDEPENDENT_REVIEW" and
                c["actualEvidence"]=="NOT_RUN" and c["rationale"].strip() and c["remaining"].strip(), "case audit promotes evidence or omits residual")
        seen_cases.add(cid); audit_edges.update((oid,cid) for oid in oids)
    require(seen_cases==old_unlinked and len(seen_cases)==21, "incomplete predecessor-unlinked case audit")
    gap_ids = {o["id"] for o in obligations if o["coverage"]=="NO_CASE_IDENTIFIED"}
    seen_gaps = set()
    for g in policy["gaps"]:
        oid = g["obligationID"]
        require(oid in gap_ids and oid not in seen_gaps and g["newCaseID"] is None and
                g["actualEvidence"]=="NOT_RUN" and g["disposition"]=="PROPOSED_WITNESS_REQUIRES_REVIEW", "invalid gap or unauthorized case allocation")
        require(all(g[x].strip() for x in ("track","title","positive","negative","evidence")), "missing gap witness")
        seen_gaps.add(oid)
    require(seen_gaps==gap_ids and len(seen_gaps)==4, "incomplete gap disposition")
    correction_ids = set()
    for c in policy["corrections"]:
        oid = c["obligationID"]
        require(oid in by_id and oid not in correction_ids and c["finding"].strip() and c["disposition"].strip(), "invalid correction")
        if "replacementCandidate" in c:
            require(c["replacementCandidate"] in by_id and c["replacementCandidate"]!=oid, "invalid correction target")
        correction_ids.add(oid)
    original_edges = {(o["id"],l["caseID"]) for o in obligations for l in o["caseLinks"]}
    edges = original_edges | audit_edges
    require({cid for _,cid in edges}==set(by_case), "case inventory not fully associated")
    return by_id,by_case,representative,edges,original_edges,audit_edges

def t5_negative_checks(policy, obligations, cases):
    tests=[]
    def bad(name, mutate):
        p=copy.deepcopy(policy)
        mutate(p)
        try:
            validate_t5(p,obligations,cases)
        except ValueError:
            tests.append(name)
        else:
            raise ValueError("invalid T5 overlay accepted: "+name)
    bad("t5-predecessor-drift",lambda p:p["baseline"].update(tree="0"*40))
    bad("t5-gate-promotion",lambda p:p["globalGate"].update(semanticCoverageComplete=True))
    bad("t5-unknown-group-member",lambda p:p["groups"][0]["members"].append("CDA-OBL-UNKNOWN-999"))
    bad("t5-duplicate-group-membership",lambda p:p["groups"][1]["members"].append(p["groups"][0]["members"][0]))
    bad("t5-representative-outside-group",lambda p:p["groups"][0].update(representative="CDA-OBL-FP-027"))
    bad("t5-group-review-promotion",lambda p:p["groups"][0].update(review="APPROVED"))
    bad("t5-cross-actor-group",lambda p:p["groups"][0]["members"].append("CDA-OBL-FP-027"))
    bad("t5-unknown-relation-target",lambda p:p["relations"][0].update(to="CDA-OBL-UNKNOWN-999"))
    bad("t5-self-relation",lambda p:p["relations"][0].update(to=p["relations"][0]["from"]))
    bad("t5-missing-orphan-case",lambda p:p["priorUnlinkedCases"].pop())
    bad("t5-unknown-audit-obligation",lambda p:p["priorUnlinkedCases"][0]["obligationIDs"].append("CDA-OBL-UNKNOWN-999"))
    bad("t5-audit-product-promotion",lambda p:p["priorUnlinkedCases"][0].update(actualEvidence="PASS"))
    bad("t5-missing-gap",lambda p:p["gaps"].pop())
    bad("t5-unapproved-new-case",lambda p:p["gaps"][0].update(newCaseID="CDA-Z999"))
    bad("t5-gap-evidence-promotion",lambda p:p["gaps"][0].update(actualEvidence="PASS"))
    bad("t5-unbound-correction",lambda p:p["corrections"][0].update(replacementCandidate="CDA-OBL-UNKNOWN-999"))
    return tests

def t5_consolidation(policy, ledger, files):
    obligations, cases = ledger["obligations"],ledger["caseIndex"]
    by_id,by_case,reps,edges,original_edges,audit_edges = validate_t5(policy,obligations,cases)
    tests=t5_negative_checks(policy,obligations,cases)
    # The representative is a navigation aid for a proposed shared nucleus, not an accepted
    # semantic alias, rewrite or evidence union. All original obligations remain separate.
    identity_rows=[]
    forward=defaultdict(set); reverse=defaultdict(set)
    for oid,cid in sorted(edges):
        forward[oid].add(cid); reverse[cid].add(oid)
    group_by_member={m:g["id"] for g in policy["groups"] for m in g["members"]}
    corrections={c["obligationID"]:c["disposition"] for c in policy["corrections"]}
    for o in obligations:
        oid=o["id"]
        identity_rows.append({"obligationID":oid,"proposedRepresentative":reps.get(oid,oid),
            "candidateGroup":group_by_member.get(oid),"identityDisposition":"GROUPED_NUCLEUS_PENDING_REVIEW" if oid in reps else "STANDALONE_PENDING_REVIEW",
            "sourceUnitID":o["source"]["sourceUnitID"],"actor":o["actor"],"coverage":o["coverage"],
            "correctionDisposition":corrections.get(oid),"caseIDs":sorted(forward[oid]),
            "remaining":o["remaining"],"semanticReview":"PENDING_INDEPENDENT_REVIEW","actualEvidence":"NOT_RUN"})
    case_rows=[]
    audited={c["caseID"]:c for c in policy["priorUnlinkedCases"]}
    for c in cases:
        cid=c["id"]
        case_rows.append({"caseID":cid,"title":c["title"],"expected":c["expected"],"suite":c["suite"],
            "obligationIDs":sorted(reverse[cid]),"seedObligationIDs":sorted({l["obligationID"] for l in c["seedLinks"]}),
            "additionalAuditObligationIDs":sorted({oid for oid,x in audit_edges if x==cid}-
                {l["obligationID"] for l in c["seedLinks"]}),
            "disposition":"PRIOR_UNLINKED_CASE_REVIEW_CANDIDATE" if cid in audited else "EXISTING_LINKS_PENDING_CASE_SCOPE_REVIEW",
            "audit":audited.get(cid),"semanticReview":"PENDING_INDEPENDENT_REVIEW","actualEvidence":"NOT_RUN"})
    require({(o["obligationID"],cid) for o in identity_rows for cid in o["caseIDs"]}==
            {(oid,c["caseID"]) for c in case_rows for oid in c["obligationIDs"]}==edges,"T5 bidirectional pair conservation")
    # Total routing of physical text and JSON leaves to review work packages. It is not
    # normative classification or semantic disposition acceptance; even headings can carry rules.
    work=defaultdict(list); source_rows=[]; structured_rows=[]
    for u in ledger["sourceUnits"]:
        t=u["text"].strip()
        match=re.match(r"^\|\s*(CDA-[A-Z][0-9]{3})\s*\|",t)
        cid=match.group(1) if match and match.group(1) in by_case and u["document"]=="cda-tests" else None
        if u["obligationIDs"]:
            cat="MAPPED_SOURCE_RESIDUAL_REVIEW"
        elif cid:
            cat="CATALOGUE_CASE_SCOPE_REVIEW"
        elif u["documentRole"]=="INFORMATIVE":
            cat="INFORMATIVE_AUTHORITY_REFERENCE_REVIEW"
        elif u["documentRole"]=="SECURITY_REVIEW":
            cat="SECURITY_ASSERTION_REVIEW"
        elif u["documentRole"]=="EVIDENCE_CONTRACT_CANDIDATE":
            cat="EVIDENCE_CONTRACT_REVIEW"
        elif "HEADING" in u["signals"] or re.fullmatch(r"\|\s*[-:| ]+\|?",t) or re.fullmatch(r"[-*_]{3,}",t):
            cat="STRUCTURE_AND_CONTEXT_REVIEW"
        else:
            cat="NORMATIVE_DECOMPOSITION_REVIEW"
        key=("TEXT",u["document"]," / ".join(u["headings"]) or "(document preamble)")
        work[key].append(u["id"])
        source_rows.append({"id":u["id"],"document":u["document"],"line":u["line"],"lineSHA256":u["lineSHA256"],
            "sourceSHA256":u["sourceSHA256"],"reviewRoute":cat,"obligationIDs":u["obligationIDs"],
            "caseID":cid,"workKey":list(key),"semanticReview":"PENDING"})
    for u in ledger["structuredUnits"]:
        parts=u["jsonPointer"].split("/")[1:]
        n=1
        if u["input"]=="openapi" and parts:
            n=3 if parts[0] in ("components","paths") else 1
        elif parts and parts[0] in ("operations","cases","groups","actualCaseResults","designSuites","$defs"):
            n=2
        key=("JSON",u["input"],"/"+"/".join(parts[:n]))
        work[key].append(u["id"])
        structured_rows.append({"id":u["id"],"input":u["input"],"pointer":u["jsonPointer"],
            "sourceSHA256":u["sourceSHA256"],"valueSHA256":u["valueSHA256"],"reviewRoute":"STRUCTURED_"+u["role"]+"_REVIEW",
            "workKey":list(key),"semanticReview":"PENDING"})
    all_units=[u["id"] for u in ledger["sourceUnits"]]+[u["id"] for u in ledger["structuredUnits"]]
    require(len(all_units)==len(set(all_units)) and Counter(x for v in work.values() for x in v)==Counter(all_units),"review queue unit conservation")
    queues=[]
    for key,ids in sorted(work.items()):
        queues.append({"id":"T5-WP-"+sha(canonical(key))[:24],"kind":key[0],"source":key[1],
            "scope":key[2],"unitIDs":ids,"count":len(ids),"status":"PENDING_SEMANTIC_REVIEW"})
    require(len({q["id"] for q in queues})==len(queues),"review work package collision")
    work_ids={tuple([q["kind"],q["source"],q["scope"]]):q["id"] for q in queues}
    for r in source_rows+structured_rows: r["workPackageID"]=work_ids[tuple(r.pop("workKey"))]
    summary={"status":"T5_CONSOLIDATION_CANDIDATE_OPEN","policySHA256":sha(files[T5_POLICY]),
        "sourceCandidateCount":len(obligations),"previousCandidateCount":934,"additionalResidualCandidates":15,
        "candidateGroups":len(policy["groups"]),"groupedCandidates":len(reps),"ungroupedCandidates":len(obligations)-len(reps),
        "nonEquivalenceRelations":len(policy["relations"]),"canonicalSemanticCount":None,
        "uniqueObligationCasePairs":len(edges),"seedUniquePairs":len(original_edges),
        "additionalAuditPairs":len(edges-original_edges),"priorUnlinkedCaseReviews":len(audited),
        "casesWithCandidateAssociations":len(reverse),"casesWithoutCandidateAssociations":len(cases)-len(reverse),
        "sourceUnitsRouted":len(source_rows),"structuredUnitsRouted":len(structured_rows),
        "sourceRoutes":dict(Counter(r["reviewRoute"] for r in source_rows)),
        "structuredRoutes":dict(Counter(r["reviewRoute"] for r in structured_rows)),
        "reviewWorkPackages":len(queues),"openWorkPackages":len(queues),"semanticReviewsAccepted":0,
        "knownGapWitnessPlans":len(policy["gaps"]),"mappingCorrectionsOrQualifications":len(policy["corrections"]),
        "actualCaseNOT_RUN":len(cases),"semanticCoverageComplete":False,"independentReviewComplete":False,
        "AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"identityIndex":identity_rows,"candidateGroups":policy["groups"],
        "relations":policy["relations"],"caseAudit":case_rows,"knownGaps":policy["gaps"],"corrections":policy["corrections"],
        "sourceReviewRouting":source_rows,"structuredReviewRouting":structured_rows,"workPackages":queues}

SCR01_POLICY = "protocol/conformance/traceability/scr01-dispositions.json"
SCR01_BASE_COMMIT = "e51f78e43cf72ef207cdc236338216ddfec6edcc"
SCR01_BASE_TREE = "b8f55308c1e482ec5f46b0c05efe538bb83f7194"
SCR01_T5_PIN = "4b4178be51c25e6224f727832e91c3d3a92944be413adfdec852a3c84b5d2537"

def scr01_refs(refs, files):
    bound=[]
    for ref in refs:
        path,excerpt=ref["path"],ref["excerpt"]
        require(path in files and isinstance(excerpt,str) and excerpt.strip(), "unbound SCR source reference")
        b=files[path]; raw=excerpt.encode("utf-8")
        require(b.count(raw)==1,"missing/ambiguous SCR excerpt: "+path)
        start=b.index(raw); end=start+len(raw)
        line=b[:start].count(b"\n")+1
        require(b"\n" not in raw,"SCR excerpt crosses source line")
        bound.append({**ref,"sourceSHA256":sha(b),"line":line,"byteStart":start,"byteEndExclusive":end})
    return bound

def validate_scr01(policy, t5_policy, t5, ledger, files):
    require(sha(files[T5_POLICY])==SCR01_T5_PIN,"qualified T5 overlay drift")
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-01" and
            policy["status"]=="FOCUSED_AUTHOR_REVIEW_CANDIDATE","invalid SCR01 state")
    require(policy["baseline"]=={"commit":SCR01_BASE_COMMIT,"tree":SCR01_BASE_TREE,
        "t5PolicySHA256":SCR01_T5_PIN,"residualShardSHA256":PRIOR_SHARD_PINS[SEED_SHARDS[-1]],
        "sourceCandidates":949,"casePairs":1768},"SCR01 predecessor identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR01 gate promotion")
    require(len(ledger["obligations"])==949 and t5["summary"]["uniqueObligationCasePairs"]==1768 and
            t5["summary"]["casesWithCandidateAssociations"]==236,"SCR01 baseline inventory")
    oids={o["id"] for o in ledger["obligations"]}
    def exact_set(rows, key, expected, label):
        ids=[r[key] for r in rows]
        require(len(ids)==len(set(ids)) and set(ids)==set(expected),"SCR01 incomplete/duplicate "+label)
    def rationale(row):
        require(isinstance(row["rationale"],str) and row["rationale"].strip() and
                row["independentReview"]=="PENDING","SCR01 missing rationale or review promotion")
    groups={g["id"]:g for g in t5_policy["groups"]}
    exact_set(policy["groupReviews"],"id",groups,"group review")
    for g in policy["groupReviews"]:
        rationale(g)
        require(g["reviewedMemberIDs"]==groups[g["id"]]["members"] and
                g["disposition"] in {"SUPPORTED_NUCLEUS","RESTRICT_NUCLEUS"},"SCR01 invalid group decision")
    relations={r["id"]:r for r in t5_policy["relations"]}
    exact_set(policy["relationReviews"],"id",relations,"relation review")
    for r in policy["relationReviews"]:
        rationale(r); original=relations[r["id"]]
        require((r["reviewedFrom"],r["reviewedTo"])==(original["from"],original["to"]) and
                r["disposition"] in {"KEEP","REFINE"},"SCR01 relation binding")
        if r["disposition"]=="REFINE":
            require(("proposedDirection" in r) != ("proposedKind" in r),"SCR01 refinement must be explicit")
            if "proposedDirection" in r:
                d=r["proposedDirection"]
                require(set(d)=={"narrower","broader"} and {d["narrower"],d["broader"]}=={original["from"],original["to"]},"SCR01 direction not bound")
            if "proposedKind" in r: require(r["proposedKind"]=="EXCLUSION_BRANCH","SCR01 unknown proposed relation kind")
        else: require("proposedDirection" not in r and "proposedKind" not in r,"SCR01 silent refinement")
    old_cases={c["caseID"]:c for c in t5_policy["priorUnlinkedCases"]}
    exact_set(policy["caseReviews"],"caseID",old_cases,"case review")
    reviewed_cases=[]
    for c in policy["caseReviews"]:
        rationale(c)
        require(c["reviewedObligationIDs"]==old_cases[c["caseID"]]["obligationIDs"] and
                c["actualEvidence"]=="NOT_RUN" and c["disposition"] in {"SUPPORTED_ASSOCIATION","ADDITIONAL_SOURCE_BINDING"},"SCR01 case binding/promotion")
        additional=c.get("proposedAdditionalObligationIDs",[])
        require(len(additional)==len(set(additional)) and set(additional)<=oids and
                not (set(additional)&set(c["reviewedObligationIDs"])),"SCR01 invalid additional case link")
        bound=scr01_refs(c.get("sourceRefs",[]),files)
        if c["disposition"]=="ADDITIONAL_SOURCE_BINDING": require(additional or bound,"SCR01 case refinement missing source")
        else: require(not additional,"SCR01 silent case refinement")
        reviewed_cases.append({**c,"sourceRefs":bound})
    static={}
    for r in policy["staticCodeScope"]:
        p=r["path"]; require(p in files and p not in static,"SCR01 missing/duplicate static review source")
        b=files[p]
        git_blob=hashlib.sha1(b"blob "+str(len(b)).encode("ascii")+b"\0"+b).hexdigest()
        require(git_blob==r["gitBlob"],"SCR01 static code drift: "+p)
        static[p]={**r,"sourceSHA256":sha(b),"inspectionOnly":True}
    require(set(static)=={"scripts/run-conformance.mjs","protocol/formation/cir-f02b/CIR-F02B-schema-check.py",".github/workflows/validate.yml"},"SCR01 static source scope")
    gaps={g["obligationID"] for g in t5_policy["gaps"]}
    exact_set(policy["gapDispositions"],"obligationID",gaps,"gap review")
    for g in policy["gapDispositions"]:
        rationale(g)
        require(g["actualEvidence"]=="NOT_RUN" and g["newCaseID"] is None and
                g["disposition"] in {"SOURCE_INSPECTED_WITNESS_OPEN","DEPLOYMENT_WITNESS_OPEN"},"SCR01 gap promotion")
        paths=g["inspectedCodePaths"]
        require(len(paths)==len(set(paths)) and set(paths)<=set(static) and
                bool(paths)==(g["disposition"]=="SOURCE_INSPECTED_WITNESS_OPEN"),"SCR01 gap static scope")
    exact_set(policy["corrections"],"obligationID",[c["obligationID"] for c in t5_policy["corrections"]],"mapping correction")
    for c in policy["corrections"]:
        rationale(c); require(c["disposition"]=="SOURCE_INTERPRETATION_SUPPORTED","SCR01 correction disposition")
    exact_set(policy["findings"],"id",{"SCR-F001","SCR-F002","SCR-F003"},"finding")
    reviewed_findings=[]
    for f in policy["findings"]:
        require(f["classification"] in {"CROSS_PROFILE_WORDING_CONFLICT","EXCEPTION_SCOPE_AMBIGUITY","CROSS_SECTION_RESULT_ALPHABET_AMBIGUITY"} and
                f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED","SCR01 finding status")
        require(f["finding"].strip() and f["proposedText"].strip() and len(f["witnesses"])>=2 and all(w.strip() for w in f["witnesses"]),"SCR01 finding missing reasoning/witness")
        require(f["obligationIDs"] and set(f["obligationIDs"])<=oids and len(set(f["obligationIDs"]))==len(f["obligationIDs"]),"SCR01 finding obligation binding")
        refs=scr01_refs(f["sourceRefs"],files)
        require(len(refs)>=2,"SCR01 missing cross-contract source")
        reviewed_findings.append({**f,"sourceRefs":refs})
    return reviewed_cases,reviewed_findings,list(static.values())

def scr01_negative_checks(policy,t5_policy,t5,ledger,files):
    tests=[]
    def bad(name,mutate):
        q=copy.deepcopy(policy); mutate(q)
        try:
            validate_scr01(q,t5_policy,t5,ledger,files)
        except (ValueError, KeyError):
            tests.append(name)
        else:
            raise ValueError("invalid SCR01 review accepted: "+name)
    bad("scr-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr-gate-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr-missing-group-review",lambda q:q["groupReviews"].pop())
    bad("scr-group-membership-drift",lambda q:q["groupReviews"][0]["reviewedMemberIDs"].reverse())
    bad("scr-independent-review-promotion",lambda q:q["groupReviews"][0].update(independentReview="APPROVED"))
    bad("scr-missing-relation-review",lambda q:q["relationReviews"].pop())
    bad("scr-relation-endpoint-drift",lambda q:q["relationReviews"][0].update(reviewedTo="CDA-OBL-FP-027"))
    bad("scr-case-evidence-promotion",lambda q:q["caseReviews"][0].update(actualEvidence="PASS"))
    bad("scr-invalid-additional-link",lambda q:q["caseReviews"][0].update(proposedAdditionalObligationIDs=["CDA-OBL-UNKNOWN-999"]))
    bad("scr-unbound-gap-case",lambda q:q["gapDispositions"][0].update(newCaseID="CDA-Z999"))
    bad("scr-static-source-drift",lambda q:q["staticCodeScope"][0].update(gitBlob="0"*40))
    bad("scr-missing-correction",lambda q:q["corrections"].pop())
    bad("scr-missing-finding",lambda q:q["findings"].pop())
    bad("scr-finding-excerpt-drift",lambda q:q["findings"][0]["sourceRefs"][0].update(excerpt="__unbound__"))
    bad("scr-finding-ratification-promotion",lambda q:q["findings"][0].update(decision="RATIFIED"))
    altered=dict(files); altered[T5_POLICY]=files[T5_POLICY]+b" "
    try: validate_scr01(policy,t5_policy,t5,ledger,altered)
    except ValueError: tests.append("scr-t5-overlay-pin-drift")
    else: raise ValueError("qualified T5 overlay drift accepted")
    return tests

def scr01_consolidation(policy,t5_policy,t5,ledger,files):
    cases,findings,static=validate_scr01(policy,t5_policy,t5,ledger,files)
    tests=scr01_negative_checks(policy,t5_policy,t5,ledger,files)
    summary={"status":"FOCUSED_AUTHOR_REVIEW_CANDIDATE_OPEN","policySHA256":sha(files[SCR01_POLICY]),
        "t5PolicySHA256":SCR01_T5_PIN,"reviewedGroupProposals":len(policy["groupReviews"]),
        "groupDispositions":dict(Counter(g["disposition"] for g in policy["groupReviews"])),
        "reviewedRelationProposals":len(policy["relationReviews"]),
        "relationDispositions":dict(Counter(r["disposition"] for r in policy["relationReviews"])),
        "reviewedPreviouslyUnlinkedCases":len(cases),"caseDispositions":dict(Counter(c["disposition"] for c in cases)),
        "reviewedGapPlans":len(policy["gapDispositions"]),"reviewedMappingCorrections":len(policy["corrections"]),
        "newClarificationFindings":len(findings),"ownerRatifiedFindings":0,
        "sourceOrStructuredUnitsAccepted":0,"independentReviewsAccepted":0,
        "remainingGlobalWorkPackages":t5["summary"]["openWorkPackages"],
        "semanticClosure":False,"actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"baseline":policy["baseline"],"groupReviews":policy["groupReviews"],
        "relationReviews":policy["relationReviews"],"caseReviews":cases,"gapDispositions":policy["gapDispositions"],
        "corrections":policy["corrections"],"findings":findings,"staticCodeScope":static,
        "gate":policy["gate"]}

SCR02_POLICY = "protocol/conformance/traceability/scr02-dispositions.json"
SCR01_RATIFICATION = "specification/review/cir-f03b4-q2-scr01/OWNER-RATIFICATION.json"
SCR01_RATIFICATION_BLOB = "62af662f110b1aa8594aae7ad9cbada80da79def"
SCR02_BASE_COMMIT = "88c426c0b82aca6892f168c93cc062433663d7fb"
SCR02_BASE_TREE = "68dbe2bb724dcb760f37e3cc5096a1a69893fc20"
SCR01_POLICY_PIN = "897d7620ec45330a995328b8a718ac875d95753762386b179c9c3804d072de70"

def git_blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode("ascii")+b"\0"+b).hexdigest()

def reconstruct_ratified_baseline(files, ratification, scr01, docs):
    # The historic view is uniquely reconstructed from the exact owner-approved
    # replacement, not from a relaxed source digest or a second normative edition.
    require(sha(files[SCR01_POLICY])==SCR01_POLICY_PIN,"SCR01 policy drift")
    require(git_blob(files[SCR01_RATIFICATION])==SCR01_RATIFICATION_BLOB and
            ratification==load(files[SCR01_RATIFICATION]),"owner ratification object drift")
    require(ratification["ratifiedCommit"]==SCR02_BASE_COMMIT and ratification["ratifiedTree"]==SCR02_BASE_TREE and
            ratification["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN" and
            ratification["reviewPolicySHA256"]==SCR01_POLICY_PIN,"ratification scope")
    expected={f["id"]:f for f in scr01["findings"]}
    require(len(ratification["acceptedFindings"])==3 and
            {f["id"]:f["acceptedText"] for f in ratification["acceptedFindings"]}==
            {k:v["proposedText"] for k,v in expected.items()},"ratified text differs from review")
    targets={"SCR-F001":("cda-cl-001","CDA-OBL-CL-038"),
             "SCR-F002":("cda-kl-001","CDA-OBL-KL-022"),
             "SCR-F003":("cda-pt-001","CDA-OBL-PT-073")}
    by_doc={d["id"]:d["path"] for d in docs}
    historic=dict(files); seen=set()
    for m in ratification["migration"]:
        fid=m["findingID"]; p=m["path"]
        require(fid in targets and fid not in seen and (m["document"],m["replacementObligationID"])==targets[fid] and
                by_doc[m["document"]]==p==expected[fid]["sourceRefs"][0]["path"],"unexpected migration target")
        seen.add(fid)
        old=m["oldText"].encode("utf-8"); new=m["newText"].encode("utf-8"); current=files[p]
        require(m["newText"]==expected[fid]["proposedText"] and expected[fid]["sourceRefs"][0]["excerpt"] in m["oldText"],
                "migration not exact ratified edit")
        require(b"\n" not in old and b"\n" not in new and old!=new and current.count(new)==1 and
                sha(current)==m["newSHA256"],"unexpected current source or replacement")
        original=current.replace(new,old)
        require(original.count(old)==1 and sha(original)==m["oldSHA256"] and
                original.replace(old,new)==current,"historic source not exactly reconstructible")
        historic[p]=original
    require(seen==set(targets),"incomplete ratified migration")
    return historic

def canonical_owner_bytes(record):
    # Exact tracked serialization, including original insertion order and UTF-8.
    # This is not a wire canonicalizer.
    return (json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")

def current_obligation_bindings(obligations, units, files, ratification):
    by_doc=defaultdict(list)
    for u in units: by_doc[u["document"]].append(u)
    changes={m["document"]:m for m in ratification["migration"]}
    replacements={m["replacementObligationID"]:m for m in ratification["migration"]}
    result=[]
    for o in obligations:
        oid=o["id"]; old=o["source"]; m=changes.get(old["document"]); correction=replacements.get(oid)
        quote=correction["newText"] if correction else old["quote"]
        matches=[u for u in by_doc[old["document"]] if quote in u["text"]]
        require(len(matches)==1 and matches[0]["text"].count(quote)==1,"current quote missing/ambiguous: "+oid)
        u=matches[0]
        require(u["line"]==old["line"] and u["path"]==old["path"],"unexpected line/path migration: "+oid)
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode("utf-8")); end=start+len(quote.encode("utf-8"))
        require(files[u["path"]][start:end].decode("utf-8")==quote,"current byte slice mismatch")
        if m:
            require(old["sourceSHA256"]==m["oldSHA256"] and u["sourceSHA256"]==m["newSHA256"],"migration digest mismatch")
            if correction:
                # The KL historical quote includes its Markdown bullet prefix,
                # outside the exact ratified replacement. Admit only that known
                # exact prefix for that one immutable source-candidate ID.
                require(old["quote"] in correction["oldText"] or
                        (oid=="CDA-OBL-KL-022" and old["quote"]=="- "+correction["oldText"]),
                        "replacement not tied to original quote")
            disposition="RATIFIED_REPLACEMENT_QUOTE" if correction else "REBOUND_UNCHANGED_QUOTE"
        else:
            require(old["sourceSHA256"]==u["sourceSHA256"] and old["sourceUnitID"]==u["id"] and
                    old["byteStart"]==start and old["byteEndExclusive"]==end,"unapproved source drift")
            disposition="UNCHANGED_SOURCE"
        result.append({"obligationID":oid,"historicalSource":old,"currentSource":{
            "document":u["document"],"path":u["path"],"quote":quote,"line":u["line"],
            "sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],
            "byteStart":start,"byteEndExclusive":end},"disposition":disposition,
            "ratifiedFindingID":m["findingID"] if m else None,
            "currentRequirement":correction["currentRequirement"] if correction else o["requirement"],
            "semanticReview":"PENDING_INDEPENDENT_REVIEW","actualEvidence":"NOT_RUN"})
    require(len(result)==949 and Counter(r["disposition"] for r in result)=={
        "UNCHANGED_SOURCE":759,"REBOUND_UNCHANGED_QUOTE":187,"RATIFIED_REPLACEMENT_QUOTE":3},
        "migration cardinality")
    return result

def validate_scr02(policy, files, cases):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-02" and
            policy["status"]=="FOCUSED_AUTHOR_REVIEW_CANDIDATE" and policy["baseline"]=={
                "commit":SCR02_BASE_COMMIT,"tree":SCR02_BASE_TREE,"priorReviewPolicySHA256":SCR01_POLICY_PIN},
            "SCR02 identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR02 gate promotion")
    cids={c["id"] for c in cases}
    wire=load(files["protocol/conformance/wire-contract.json"])
    operations={o["id"]:o for o in wire["operations"]}
    def case_links(row):
        ids=row["caseIDs"]
        require(ids and len(ids)==len(set(ids)) and set(ids)<=cids,"SCR02 unbound case")
    areas={"PROOF","PROVISION","FORMATION","ROTATION","CLOSURE","TERMINAL","ADAPTER"}
    require(len(policy["scope"])==len(areas) and {r["area"] for r in policy["scope"]}==areas,"SCR02 scope inventory")
    scope=[]
    for row in policy["scope"]:
        require(row["status"]=="AUTHOR_REVIEW_CANDIDATE" and row["independentReview"]=="PENDING","scope review promotion")
        scope.append({**row,"sourceRefs":scr01_refs(row["sourceRefs"],files)})
    ap_path="specification/profiles/CDA-AP-001-http-authentication.md"
    ap_rows=[l for l in files[ap_path].decode("utf-8").splitlines() if re.match(r"^\| (Never reserved|Pending /|Active /|Closed/)",l)]
    require(len(ap_rows)==17 and [r["source"]["excerpt"] for r in policy["matrix"]]==ap_rows and
            [r["id"] for r in policy["matrix"]]==[f"AP16-{i:02}" for i in range(1,18)],"AP16 row conservation")
    matrix=[]
    for row in policy["matrix"]:
        case_links(row)
        require(row["status"]=="SOURCE_REVIEWED_CANDIDATE" and row["actualEvidence"]=="NOT_RUN" and
                row["independentReview"]=="PENDING" and row["rationale"].strip() and row["source"]["path"]==ap_path,
                "SCR02 matrix promotion or binding")
        matrix.append({**row,"source":scr01_refs([row["source"]],files)[0]})
    fp_path="specification/profiles/CDA-FP-001-circle-formation.md"
    fp_lines=files[fp_path].decode("utf-8").splitlines()
    # Fixed exact published FP table sections in the unchanged formation profile.
    fp_sections=(("TEMPORAL",102,117),("TRANSFER_AUTHORITY",242,248),
                 ("ADVISORY_STOP",262,267),("REPLAY",287,292),
                 ("LOCAL_CUSTODY",322,330),("RENDEZVOUS",370,377))
    expected_fp=[(f"FP-{section}-{i-a+1:02}",section,fp_lines[i-1])
                 for section,a,b in fp_sections for i in range(a,b+1)]
    require(len(expected_fp)==52 and
            [(r["id"],r["section"],r["source"]["excerpt"]) for r in policy["formationMatrix"]]==expected_fp,
            "FP source table row conservation")
    formation_matrix=[]
    for row in policy["formationMatrix"]:
        case_links(row)
        require(row["status"]=="SOURCE_REVIEWED_CANDIDATE" and row["actualEvidence"]=="NOT_RUN" and
                row["independentReview"]=="PENDING" and row["rationale"].strip() and
                row["source"]["path"]==fp_path and row["source"]["excerpt"].startswith("| "),
                "SCR02 FP matrix promotion or binding")
        formation_matrix.append({**row,"source":scr01_refs([row["source"]],files)[0]})
    require(len(policy["scenarios"])==46 and len({s["id"] for s in policy["scenarios"]})==46,"SCR02 witness inventory")
    for row in policy["scenarios"]:
        case_links(row)
        require(row["area"] in areas and row["status"]=="DESIGN_WITNESS_PLAN" and row["actualEvidence"]=="NOT_RUN" and
                row["proofAdmission"] in {"NONE","DATA","CONTROL"} and row["condition"].strip() and row["effect"].strip(),
                "invalid or promoted SCR02 witness")
        op=operations.get(row["operation"],{}); response=op.get("responses",{}).get(str(row["expectedStatus"]))
        require(response is not None and ((row["expectedCode"] in response["codes"]) if row["expectedCode"] else
                200<=row["expectedStatus"]<300 and not response["codes"]),"SCR02 outcome outside exact wire contract")
        if row["proofAdmission"]!="NONE":
            expected_lane="DATA" if row["operation"] in {"getCircleHead","fetchMessages","appendMessage","registerPushSubscription","unregisterPushSubscription"} else "CONTROL"
            require(row["proofAdmission"]==expected_lane,"SCR02 wrong admitted lane")
    require({f["id"] for f in policy["findings"]}=={"SCR-F004","SCR-F005","SCR-F006","SCR-F007"} and len(policy["findings"])==4,
            "SCR02 finding inventory")
    findings=[]
    for f in policy["findings"]:
        case_links(f); decision=f["id"] in {"SCR-F006","SCR-F007"}
        require(f["ownerDecisionRequired"] is decision and f["finding"].strip() and
                (f["disposition"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" if decision else
                 f["disposition"] in {"SOURCE_CONSISTENT_COMPOSITION_EXECUTION_OPEN","SOURCE_CONSISTENT_BOUNDARIES_EXECUTION_OPEN"}),
                "SCR02 unauthorized finding decision")
        require(("proposedText" in f)==decision,"SCR02 proposal scope")
        findings.append({**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)})
    return scope,matrix,formation_matrix,findings

def scr02_negative_checks(policy,files,cases,ratification,scr01,docs,obligations,units):
    tests=[]
    def bad(name,mutate):
        q=copy.deepcopy(policy); mutate(q)
        try: validate_scr02(q,files,cases)
        except (ValueError, KeyError): tests.append(name)
        else: raise ValueError("invalid SCR02 review accepted: "+name)
    bad("scr02-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr02-gate-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr02-missing-ap-row",lambda q:q["matrix"].pop())
    bad("scr02-ap-row-reordered",lambda q:q["matrix"].reverse())
    bad("scr02-missing-fp-row",lambda q:q["formationMatrix"].pop())
    bad("scr02-fp-row-reordered",lambda q:q["formationMatrix"].reverse())
    bad("scr02-fp-row-promotion",lambda q:q["formationMatrix"][0].update(actualEvidence="PASS"))
    bad("scr02-source-drift",lambda q:q["scope"][0]["sourceRefs"][0].update(excerpt="__unbound__"))
    bad("scr02-unbound-case",lambda q:q["scenarios"][0]["caseIDs"].append("CDA-Z999"))
    bad("scr02-wrong-wire-code",lambda q:q["scenarios"][0].update(expectedCode="cda.formation_expired"))
    bad("scr02-invalid-success-status",lambda q:q["scenarios"][0].update(expectedStatus=299,expectedCode=None))
    bad("scr02-wrong-admission-lane",lambda q:q["scenarios"][6].update(proofAdmission="DATA"))
    bad("scr02-witness-promotion",lambda q:q["scenarios"][0].update(actualEvidence="PASS"))
    bad("scr02-owner-decision-promotion",lambda q:q["findings"][2].update(ownerDecisionRequired=False))
    bad("scr02-missing-finding",lambda q:q["findings"].pop())
    for name,change in [("ratified-text-drift",lambda r:r["migration"][0].update(newText="other")),
                        ("ratification-missing-finding",lambda r:r["acceptedFindings"].pop())]:
        r=copy.deepcopy(ratification); change(r)
        try: reconstruct_ratified_baseline(files,r,scr01,docs)
        except ValueError: tests.append(name)
        else: raise ValueError("invalid ratification accepted: "+name)
    for m in ratification["migration"]:
        f=dict(files); f[m["path"]]+=b" "
        try: reconstruct_ratified_baseline(f,ratification,scr01,docs)
        except ValueError: tests.append("unapproved-source-drift-"+m["findingID"])
        else: raise ValueError("unapproved source mutation accepted")
    mutated=copy.deepcopy(units)
    target=next(u for u in mutated if u["document"]=="cda-cl-001" and ratification["migration"][0]["newText"] in u["text"])
    target["text"]=target["text"].replace(ratification["migration"][0]["newText"],"__missing__")
    try: current_obligation_bindings(obligations,mutated,files,ratification)
    except ValueError: tests.append("current-quote-missing")
    else: raise ValueError("missing current quote accepted")
    return tests

def scr02_boundary_model():
    # Synthetic arithmetic/decision witnesses only. No provider, real clock,
    # crypto, persistence, native or platform qualification is performed.
    rows=[]
    def check(name,actual,expected):
        require(actual==expected,"SCR02 design boundary mismatch: "+name)
        rows.append({"id":name,"actual":actual,"expected":expected,"status":"PASS_DESIGN_MODEL_ONLY"})
    F=100000; E=F+86400; C=E+7776000
    def fresh(now): return F<=now<E
    def historical(now): return now<=E+300
    def retain_nonce(now,expires): return now<=expires
    def receipt(now,expires): return now<expires
    for d,want in [(-1,False),(0,True),(1,True)]: check("formation-start-"+str(d),fresh(F+d),want)
    for d,want in [(-1,True),(0,False),(1,False)]: check("formation-end-"+str(d),fresh(E+d),want)
    for d,want in [(299,True),(300,True),(301,False)]: check("terminal-proof-E+"+str(d),historical(E+d),want)
    for d,want in [(599,True),(600,True),(601,False)]: check("terminal-nonce-E+"+str(d),retain_nonce(E+d,E+600),want)
    max_time=253402300799
    for d,want in [(600,False),(601,True),(602,True)]: check("representable-E-margin-"+str(d),max_time-d+601<=max_time,want)
    for d,want in [(-1,True),(0,False),(1,False)]: check("ordinary-closed-C"+str(d),C+d<C,want)
    dep=C-1; deadline=dep+86400
    for now,want in [(C-1,True),(C,True),(deadline-1,True),(deadline,False)]: check("earned-receipt-"+str(now),receipt(now,deadline),want)
    # First-provision and admission/operation composition: committed proof remains
    # spent; uncertain combined admission does not permit release or replay.
    for state,expect in [("REJECTED_BEFORE_ADMISSION","NO_NEW_ADMISSION"),("COMMITTED","CONSERVE_ADMISSION"),
                         ("UNKNOWN","QUARANTINE_NO_RELEASE")]:
        decision={"REJECTED_BEFORE_ADMISSION":"NO_NEW_ADMISSION","COMMITTED":"CONSERVE_ADMISSION","UNKNOWN":"QUARANTINE_NO_RELEASE"}[state]
        check("first-provision-cut-"+state,decision,expect)
    def admit(eligible,replayed,full):
        if not eligible:return (403,0)
        if replayed:return (401,0)
        if full:return (429,0)
        return (200,1)
    for name,args,expected in [("historical-retry",(True,False,False),(200,1)),("replay-before-rate",(True,True,True),(401,0)),
                               ("rate-denied",(True,False,True),(429,0)),("verified-ineligible-role",(False,False,False),(403,0))]:
        check(name,list(admit(*args)),list(expected))
    # Adapter outcome must never make uncertain post-send result a non-send or permit replay.
    for name,sent,result,want in [("presend-skip",False,"skipped",True),("postsend-skip",True,"skipped",False),
                                  ("postsend-transient",True,"transient",True),("typed-invalid",True,"invalid",True)]:
        check(name,(result!="skipped" or not sent),want)
    return rows

def scr02_consolidation(policy,files,ledger,ratification,scr01,docs,bindings):
    scope,matrix,formation_matrix,findings=validate_scr02(policy,files,ledger["caseIndex"])
    tests=scr02_negative_checks(policy,files,ledger["caseIndex"],ratification,scr01,docs,ledger["obligations"],ledger["sourceUnits"])
    model=scr02_boundary_model()
    summary={"status":"SCR02_FOCUSED_AUTHOR_REVIEW_OPEN","ownerRatifiedFindings":3,
        "exactIntegratedSourceEdits":3,"historicalObligationsPreserved":949,
        "currentBindingStates":dict(Counter(r["disposition"] for r in bindings)),
        "AP16RowsReviewed":len(matrix),"formationTableRowsReviewed":len(formation_matrix),
        "formationRowsBySection":dict(Counter(r["section"] for r in formation_matrix)),
        "scenarioPlans":len(policy["scenarios"]),
        "linkedCaseIDs":len({cid for r in matrix+formation_matrix+policy["scenarios"]+findings for cid in r["caseIDs"]}),
        "sourceConsistentFindings":2,"newOwnerReviewFindings":2,
        "modelWitnesses":len(model),"modelWitnessStatus":"DESIGN_ONLY",
        "sourceOrStructuredUnitsAccepted":0,"independentReviewsAccepted":0,
        "semanticClosure":False,"actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"ownerRatification":ratification,"scope":scope,"matrix":matrix,"formationMatrix":formation_matrix,
        "scenarios":policy["scenarios"],"findings":findings,"currentBindings":bindings,"designModelWitnesses":model,"gate":policy["gate"]}

SCR03_POLICY = "protocol/conformance/traceability/scr03-dispositions.json"
SCR02_RATIFICATION = "specification/review/cir-f03b4-q2-scr02/OWNER-RATIFICATION.json"
SCR02_RATIFICATION_BLOB = "b10aef092533ef752ab7d75bf83c4a4675c624ec"
SCR03_BASE_COMMIT = "236ee8874c87f76983a3513fe5c88090e1b89b95"
SCR03_BASE_TREE = "7935362b726035e01e1bfcc853e68b03e8b89736"
SCR02_POLICY_PIN = "67c1f2e6740ec05ab9459213fdf7003cf9d880bf4849bbc865986bd7e0d4631e"

def reconstruct_scr02_view(files, record, policy, docs):
    require(sha(files[SCR02_POLICY])==SCR02_POLICY_PIN,"SCR02 policy drift")
    require(git_blob(files[SCR02_RATIFICATION])==SCR02_RATIFICATION_BLOB and
            record==load(files[SCR02_RATIFICATION]),"SCR02 owner record drift")
    require(record["ratifiedCommit"]==SCR03_BASE_COMMIT and record["ratifiedTree"]==SCR03_BASE_TREE and
            record["reviewPolicySHA256"]==SCR02_POLICY_PIN and
            record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR02 ratification scope")
    approved={f["id"]:f for f in policy["findings"] if f["ownerDecisionRequired"]}
    require(set(approved)=={"SCR-F006","SCR-F007"} and len(record["acceptedFindings"])==2 and
            {f["id"]:f["acceptedText"] for f in record["acceptedFindings"]}==
            {k:v["proposedText"] for k,v in approved.items()},"SCR02 approved wording mismatch")
    by_doc={d["id"]:d["path"] for d in docs}
    expected_docs={"SCR-F006":"cda-cl-001","SCR-F007":"cda-fp-001"}
    seen=set(); prior=dict(files)
    for m in record["migration"]:
        fid,p=m["findingID"],m["path"]; require(fid in expected_docs and fid not in seen and
            m["document"]==expected_docs[fid] and p==by_doc[m["document"]]==approved[fid]["sourceRefs"][0]["path"],
            "SCR02 migration scope")
        seen.add(fid); f=approved[fid]
        if fid=="SCR-F006":
            edits=[{"oldText":f["sourceRefs"][0]["excerpt"],"newText":f["proposedText"]}]
            require(len(m["replacementBindings"])==1 and m["replacementBindings"][0]["id"]=="CDA-OBL-CL-018" and
                    m["replacementBindings"][0]["oldQuote"]==edits[0]["oldText"] and
                    m["replacementBindings"][0]["newQuote"]==edits[0]["newText"],"SCR02 replacement binding scope")
        else:
            edits=[{"oldText":f["sourceRefs"][0]["excerpt"]+" and ","newText":f["proposedText"]+" On eligible first provisioning, "},
                   {"oldText":f["sourceRefs"][1]["excerpt"],"newText":"apply the proof and role/key denials specified above under CDA-AP-001 §§15–16."}]
            require(m["replacementBindings"]==[],"unexpected FP quote replacement")
        require(m["edits"]==edits,"SCR02 source edits differ from ratification")
        b=files[p];require(sha(b)==m["newSHA256"],"SCR03 current source drift: "+p)
        for e in reversed(edits):
            old,new=e["oldText"].encode("utf-8"),e["newText"].encode("utf-8")
            require(b"\n" not in old and b"\n" not in new and old!=new and b.count(new)==1,"SCR02 edit span")
            b=b.replace(new,old)
        require(sha(b)==m["oldSHA256"],"SCR02 prior source not exactly reconstructible")
        forward=b
        for e in edits:
            old,new=e["oldText"].encode("utf-8"),e["newText"].encode("utf-8")
            require(forward.count(old)==1,"SCR02 original edit span"); forward=forward.replace(old,new)
        require(forward==files[p],"SCR02 forward migration mismatch")
        prior[p]=b
    require(seen==set(approved),"incomplete SCR02 migration")
    return prior

def advance_current_bindings(previous,units,files,record):
    by_doc=defaultdict(list)
    for u in units: by_doc[u["document"]].append(u)
    changes={m["document"]:m for m in record["migration"]}
    replacements={r["id"]:r for m in record["migration"] for r in m["replacementBindings"]}
    result=[]
    for b in previous:
        oid=b["obligationID"]; old=b["currentSource"]; m=changes.get(old["document"]); r=replacements.get(oid)
        quote=r["newQuote"] if r else old["quote"]
        matches=[u for u in by_doc[old["document"]] if quote in u["text"]]
        require(len(matches)==1 and matches[0]["text"].count(quote)==1,"SCR03 current quote missing/ambiguous: "+oid)
        u=matches[0]
        require(u["line"]==old["line"] and u["path"]==old["path"],"SCR03 unexpected line/path migration")
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode("utf-8"));end=start+len(quote.encode("utf-8"))
        require(files[u["path"]][start:end].decode("utf-8")==quote,"SCR03 current byte slice mismatch")
        current={**old,"quote":quote,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],
            "lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if m:
            require(old["sourceSHA256"]==m["oldSHA256"] and u["sourceSHA256"]==m["newSHA256"],"SCR03 digest migration mismatch")
            if r:require(old["quote"]==r["oldQuote"],"SCR03 replacement quote not historical")
            delta="RATIFIED_REPLACEMENT_QUOTE" if r else "REBOUND_UNCHANGED_QUOTE"
        else:
            require(current==old,"SCR03 unapproved source drift");delta="UNCHANGED_SOURCE"
        state="RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else (
            "REBOUND_UNCHANGED_QUOTE" if current["sourceSHA256"]!=b["historicalSource"]["sourceSHA256"] else "UNCHANGED_SOURCE")
        ids=[x for x in (b["ratifiedFindingID"],m["findingID"] if m else None) if x]
        result.append({**b,"previousSource":old,"previousDisposition":b["disposition"],"currentSource":current,
            "disposition":state,"scr03MigrationDisposition":delta,"ratifiedFindingIDs":ids,
            "ratifiedFindingID":m["findingID"] if m else b["ratifiedFindingID"],
            "currentRequirement":r["currentRequirement"] if r else b["currentRequirement"]})
    require(len(result)==949 and Counter(b["scr03MigrationDisposition"] for b in result)=={
        "UNCHANGED_SOURCE":784,"REBOUND_UNCHANGED_QUOTE":164,"RATIFIED_REPLACEMENT_QUOTE":1},"SCR03 migration cardinality")
    require(Counter(b["disposition"] for b in result)=={
        "UNCHANGED_SOURCE":643,"REBOUND_UNCHANGED_QUOTE":302,"RATIFIED_REPLACEMENT_QUOTE":4},"cumulative migration cardinality")
    return result

def validate_scr03(policy,files,cases):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-03" and
        policy["status"]=="FOCUSED_AUTHOR_REVIEW_CANDIDATE" and policy["baseline"]=={
            "commit":SCR03_BASE_COMMIT,"tree":SCR03_BASE_TREE,"scr02PolicySHA256":SCR02_POLICY_PIN},"SCR03 identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR03 gate promotion")
    cids={c["id"] for c in cases}
    wire=load(files["protocol/conformance/wire-contract.json"]);operations={o["id"]:o for o in wire["operations"]}
    def links(r):
        require(r["caseIDs"] and len(r["caseIDs"])==len(set(r["caseIDs"])) and set(r["caseIDs"])<=cids,"SCR03 unbound case")
    require([r["id"] for r in policy["reviewRows"]]==[f"SCR03-R{i:03}" for i in range(1,36)],"SCR03 review inventory")
    rows=[]
    for r in policy["reviewRows"]:
        links(r)
        require(r["area"] in {"DELIVERY","RETENTION","MLS","RECOVERY","RESOURCES","PUSH","EVIDENCE","WIRE"} and
                r["status"]=="SOURCE_REVIEWED_CANDIDATE" and r["actualEvidence"]=="NOT_RUN" and
                r["independentReview"]=="PENDING" and r["rationale"].strip() and len(r["sourceRefs"])==2,"SCR03 review row")
        rows.append({**r,"sourceRefs":scr01_refs(r["sourceRefs"],files)})
    expected={"sequenceMax":"18446744073709551614","floorCursorMax":"18446744073709551615","maxUTCSecond":253402300799,
        "maxPageResponseBytes":1048576,"maxOtherResponseBytes":16384,"maxResponseHeaderBytes":16384,
        "maxJSONDepth":16,"maxObjectMembers":128,"maxArrayItems":128}
    structured=[]
    require(len(policy["structuredChecks"])==len(expected),"SCR03 structured inventory")
    seen=set()
    for r in policy["structuredChecks"]:
        k=r["pointer"][1:]
        require(r["path"]=="protocol/conformance/wire-contract.json" and r["pointer"]=="/"+k and
                k in expected and k not in seen and type(r["expected"]) is type(expected[k]) and
                r["expected"]==expected[k]==wire[k] and r["disposition"]=="STRUCTURAL_VALUE_CONFIRMED_SEMANTIC_EXECUTION_OPEN","SCR03 structured value drift")
        seen.add(k);structured.append({**r,"sourceSHA256":sha(files[r["path"]])})
    require(seen==set(expected),"SCR03 incomplete structured inventory")
    require([r["id"] for r in policy["outcomes"]]==[f"SCR03-W{i:03}" for i in range(1,23)],"SCR03 outcome inventory")
    for r in policy["outcomes"]:
        links(r)
        require(r["status"]=="DESIGN_WITNESS_PLAN" and r["actualEvidence"]=="NOT_RUN" and r["condition"].strip(),"SCR03 witness promotion")
        response=operations.get(r["operation"],{}).get("responses",{}).get(str(r["expectedStatus"]))
        require(response is not None and (r["expectedCode"] in response["codes"] if r["expectedCode"] else
            200<=r["expectedStatus"]<300 and not response["codes"]),"SCR03 outcome outside exact wire contract")
    require([f["id"] for f in policy["findings"]]==["SCR-F008","SCR-F009","SCR-F010"],"SCR03 finding inventory")
    findings=[]
    for f in policy["findings"]:
        links(f)
        require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and
            f["independentReview"]=="PENDING" and f["finding"].strip() and f["proposedText"].strip() and
            len(f["witnesses"])>=2 and len(f["sourceRefs"])>=2,"SCR03 finding promotion")
        findings.append({**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)})
    return rows,structured,findings

def scr03_negative_checks(policy,files,cases,record,prior_policy,docs,previous,units):
    tests=[]
    def bad(name,mutate):
        q=copy.deepcopy(policy);mutate(q)
        try:validate_scr03(q,files,cases)
        except (ValueError,KeyError):tests.append(name)
        else:raise ValueError("invalid SCR03 review accepted: "+name)
    bad("scr03-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr03-gate-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr03-missing-row",lambda q:q["reviewRows"].pop())
    bad("scr03-unbound-excerpt",lambda q:q["reviewRows"][0]["sourceRefs"][0].update(excerpt="__unbound__"))
    bad("scr03-review-promotion",lambda q:q["reviewRows"][0].update(independentReview="APPROVED"))
    bad("scr03-unknown-case",lambda q:q["reviewRows"][0]["caseIDs"].append("CDA-Z999"))
    bad("scr03-missing-structured-check",lambda q:q["structuredChecks"].pop())
    bad("scr03-structured-drift",lambda q:q["structuredChecks"][0].update(expected="0"))
    bad("scr03-missing-outcome",lambda q:q["outcomes"].pop())
    bad("scr03-wire-code-drift",lambda q:q["outcomes"][1].update(expectedCode="cda.formation_expired"))
    bad("scr03-witness-promotion",lambda q:q["outcomes"][0].update(actualEvidence="PASS"))
    bad("scr03-missing-finding",lambda q:q["findings"].pop())
    bad("scr03-unapproved-finding",lambda q:q["findings"][0].update(decision="RATIFIED"))
    for m in record["migration"]:
        f=dict(files); f[m["path"]]+=b" "
        try:reconstruct_scr02_view(f,record,prior_policy,docs)
        except ValueError:tests.append("scr03-unapproved-source-drift-"+m["findingID"])
        else:raise ValueError("unapproved SCR03 source change accepted")
    f=dict(files);f[SCR02_POLICY]+=b" "
    try:reconstruct_scr02_view(f,record,prior_policy,docs)
    except ValueError:tests.append("scr03-prior-policy-drift")
    else:raise ValueError("SCR02 policy drift accepted")
    altered=copy.deepcopy(record);altered["acceptedFindings"].pop()
    try:reconstruct_scr02_view(files,altered,prior_policy,docs)
    except ValueError:tests.append("scr03-owner-record-drift")
    else:raise ValueError("SCR02 owner record mutation accepted")
    corrupted=copy.deepcopy(previous); target=next(b for b in corrupted if b["obligationID"]=="CDA-OBL-CL-018")
    target["currentSource"]["quote"]="__unbound__"
    try:advance_current_bindings(corrupted,units,files,record)
    except ValueError:tests.append("scr03-old-quote-drift")
    else:raise ValueError("SCR03 old quote mutation accepted")
    return tests

def scr03_model():
    # Selected synthetic boundary calculations, not a deployed protocol, native
    # adapter, MLS engine, actual evidence verifier or independent review.
    rows=[]
    def check(name,actual,expected):
        require(actual==expected,"SCR03 design boundary mismatch: "+name)
        rows.append({"id":name,"actual":actual,"expected":expected,"status":"PASS_DESIGN_MODEL_ONLY"})
    maxhead=18446744073709551614;maxfloor=maxhead+1
    def cursor(after,head,floor):
        if after>head:return "AHEAD"
        if after+1<floor:return "EXPIRED"
        if after==head:return "EMPTY"
        return "READ"
    check("reserved-floor-value",maxhead+1,18446744073709551615)
    for name,args,want in [("full-domain-ahead",(maxfloor,maxhead,maxfloor),"AHEAD"),("empty-at-max-head",(maxhead,maxhead,maxfloor),"EMPTY"),
                           ("floor-minus-one",(9,20,10),"READ"),("gap",(8,20,10),"EXPIRED"),("head-ahead",(21,20,10),"AHEAD")]:
        check(name,cursor(*args),want)
    def page(sizes,limit):
        n=0;total=0
        for size in sizes[:min(limit,100)]:
            if total+size>524288:break
            n+=1;total+=size
        return [n,total]
    check("page-exact-byte-limit",page([65536]*8+[1],100),[8,524288])
    check("page-no-skip",page([65536]*7+[65535,2,1],100),[8,524287])
    check("page-row-limit",page([1]*101,101),[100,100])
    check("page-explicit-limit",page([7,9,10],2),[2,16])
    check("compact-page-bound",(4*524288)//3+100+100*256+512,725262)
    check("compact-page-fits",725262<1048576,True)
    check("max-minute-buckets",max(n//60-(n-300)//60+1 for n in range(300,360)),6)
    check("live-nonce-envelope",8*(60+12)*6,3456)
    for n,want in [(7775999,True),(7776000,False),(7776001,False)]:
        check("logical-retention-"+str(n),n<7776000,want)
    def capacity_delay(now,prefix,rows_needed,bytes_needed):
        rows=0;size=0
        for expiry,count,byte_count in prefix:
            rows+=count;size+=byte_count
            if rows>=rows_needed and size>=bytes_needed:return expiry-now
        return None
    check("capacity-sufficient-prefix",capacity_delay(100,[(105,1,1),(107,1,65536)],1,2),7)
    check("combined-daily-capacity-max",max(86400-86395,7),7)
    def apns_delete(active,current,valid,uncertainty,updated,invalidated):
        return active and current and valid and uncertainty is not None and invalidated>=(updated+1)*1000+uncertainty
    for name,args,want in [("apns-before-threshold",(True,True,True,25,100,101024),False),
        ("apns-at-threshold",(True,True,True,25,100,101025),True),("apns-unknown-clock",(True,True,True,None,100,101025),False),
        ("apns-stale-generation",(True,False,True,0,100,999999),False),("apns-closed",(False,True,True,0,100,999999),False)]:
        check(name,apns_delete(*args),want)
    # Counts of required selected applicable cells only; excludes separately
    # recorded nonselected cells in an actual evidence package.
    check("selected-four-pair-push-cells",40*2*2,160)
    check("selected-product-applicable-cells",167+40*2*2+29,356)
    return rows

def scr03_consolidation(policy,files,ledger,record,prior_policy,docs,previous,bindings):
    rows,structured,findings=validate_scr03(policy,files,ledger["caseIndex"])
    tests=scr03_negative_checks(policy,files,ledger["caseIndex"],record,prior_policy,docs,previous,ledger["sourceUnits"])
    model=scr03_model()
    summary={"status":"SCR03_FOCUSED_AUTHOR_REVIEW_OPEN","ownerRatifiedFindingsThisWave":2,
        "ownerRatifiedFindingsCumulative":5,"historicalObligationsPreserved":949,
        "currentBindingStates":dict(Counter(b["disposition"] for b in bindings)),
        "migrationStatesThisWave":dict(Counter(b["scr03MigrationDisposition"] for b in bindings)),
        "compositionRows":len(rows),"compositionByArea":dict(Counter(r["area"] for r in rows)),
        "structuredValueChecks":len(structured),"outcomePlans":len(policy["outcomes"]),
        "linkedCaseIDs":len({cid for r in rows+findings+policy["outcomes"] for cid in r["caseIDs"]}),
        "newOwnerReviewFindings":len(findings),"modelWitnesses":len(model),"modelWitnessStatus":"DESIGN_ONLY",
        "sourceOrStructuredUnitsAccepted":0,"independentReviewsAccepted":0,"semanticClosure":False,
        "actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"ownerRatification":record,"reviewRows":rows,"structuredChecks":structured,
        "outcomes":policy["outcomes"],"findings":findings,"currentBindings":bindings,"designModelWitnesses":model,"gate":policy["gate"]}

SCR04_POLICY = "protocol/conformance/traceability/scr04-dispositions.json"
SCR03_RATIFICATION = "specification/review/cir-f03b4-q2-scr03/OWNER-RATIFICATION.json"
SCR03_RATIFICATION_BLOB = "c1c90b74f037c7f9525759dbd512905995969aa6"
SCR04_BASE_COMMIT = "87ec64c81f591cb67d93826932f7acbef2d67e27"
SCR04_BASE_TREE = "72d96dbe318243ef9dc3a25ed81e29b308a8ec36"
SCR03_POLICY_PIN = "c76e1989603f79c58ae18c98196b0051f9acdfa4f12b41032b5d26c5522907b1"

def reconstruct_scr03_view(files, record, policy, docs):
    require(sha(files[SCR03_POLICY])==SCR03_POLICY_PIN,"SCR03 policy drift")
    require(git_blob(files[SCR03_RATIFICATION])==SCR03_RATIFICATION_BLOB and
            record==load(files[SCR03_RATIFICATION]),"SCR03 owner record drift")
    require(record["ratifiedCommit"]==SCR04_BASE_COMMIT and record["ratifiedTree"]==SCR04_BASE_TREE and
            record["reviewPolicySHA256"]==SCR03_POLICY_PIN and
            record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR03 ratification scope")
    approved={f["id"]:f for f in policy["findings"]}
    require(set(approved)=={"SCR-F008","SCR-F009","SCR-F010"} and len(record["acceptedFindings"])==3 and
            {f["id"]:f["acceptedText"] for f in record["acceptedFindings"]}==
            {k:v["proposedText"] for k,v in approved.items()},"SCR03 approved wording mismatch")
    by_doc={d["id"]:d["path"] for d in docs}
    targets={"SCR-F008":("cda-0001","CDA-OBL-CORE-060"),
             "SCR-F009":("cda-pt-001",None),
             "SCR-F010":("cda-cf-001","CDA-OBL-CF-003")}
    seen=set(); prior=dict(files)
    for m in record["migration"]:
        fid,p=m["findingID"],m["path"]
        require(fid in targets and fid not in seen and m["document"]==targets[fid][0] and
            p==by_doc[m["document"]]==approved[fid]["sourceRefs"][0]["path"],"SCR04 migration scope")
        seen.add(fid); f=approved[fid]
        edits=[{"oldText":f["sourceRefs"][0]["excerpt"],"newText":f["proposedText"]}]
        require(m["edits"]==edits,"SCR03 exact approved edit differs")
        reps=m["replacementBindings"]; oid=targets[fid][1]
        if oid is None:
            require(reps==[],"unexpected replacement quote")
        else:
            require(len(reps)==1 and reps[0]["id"]==oid and reps[0]["oldQuote"]==edits[0]["oldText"] and
                reps[0]["newQuote"]==edits[0]["newText"] and reps[0]["currentRequirement"].strip(),"replacement quote scope")
        old,new=edits[0]["oldText"].encode("utf-8"),edits[0]["newText"].encode("utf-8")
        current=files[p]
        require(b"\n" not in old and b"\n" not in new and old!=new and current.count(new)==1 and
                sha(current)==m["newSHA256"],"SCR04 current source drift: "+p)
        original=current.replace(new,old)
        require(original.count(old)==1 and sha(original)==m["oldSHA256"] and original.replace(old,new)==current,
                "SCR03 prior source not exactly reconstructible")
        prior[p]=original
    require(seen==set(targets),"incomplete SCR03 migration")
    return prior

def advance_scr04_bindings(previous,units,files,record):
    by_doc=defaultdict(list)
    for u in units:by_doc[u["document"]].append(u)
    changes={m["document"]:m for m in record["migration"]}
    replacements={r["id"]:r for m in record["migration"] for r in m["replacementBindings"]}
    result=[]
    for b in previous:
        oid=b["obligationID"]; old=b["currentSource"];m=changes.get(old["document"]);r=replacements.get(oid)
        quote=r["newQuote"] if r else old["quote"]
        matches=[u for u in by_doc[old["document"]] if quote in u["text"]]
        require(len(matches)==1 and matches[0]["text"].count(quote)==1,"SCR04 current quote missing/ambiguous: "+oid)
        u=matches[0]
        require(u["line"]==old["line"] and u["path"]==old["path"],"SCR04 unexpected line/path migration")
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode("utf-8"));end=start+len(quote.encode("utf-8"))
        require(files[u["path"]][start:end].decode("utf-8")==quote,"SCR04 current byte slice mismatch")
        current={**old,"quote":quote,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],
            "lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if m:
            require(old["sourceSHA256"]==m["oldSHA256"] and u["sourceSHA256"]==m["newSHA256"],"SCR04 digest migration mismatch")
            if r:require(old["quote"]==r["oldQuote"],"SCR04 replacement quote not historical")
            delta="RATIFIED_REPLACEMENT_QUOTE" if r else "REBOUND_UNCHANGED_QUOTE"
        else:
            require(current==old,"SCR04 unapproved source drift");delta="UNCHANGED_SOURCE"
        state="RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else (
            "REBOUND_UNCHANGED_QUOTE" if current["sourceSHA256"]!=b["historicalSource"]["sourceSHA256"] else "UNCHANGED_SOURCE")
        ids=list(dict.fromkeys(b["ratifiedFindingIDs"]+([m["findingID"]] if m else [])))
        result.append({**b,"scr04PreviousSource":old,"scr04PreviousDisposition":b["disposition"],
            "currentSource":current,"disposition":state,"scr04MigrationDisposition":delta,"ratifiedFindingIDs":ids,
            "ratifiedFindingID":m["findingID"] if m else b["ratifiedFindingID"],
            "currentRequirement":r["currentRequirement"] if r else b["currentRequirement"]})
    require(len(result)==949 and Counter(b["scr04MigrationDisposition"] for b in result)=={
        "UNCHANGED_SOURCE":688,"REBOUND_UNCHANGED_QUOTE":259,"RATIFIED_REPLACEMENT_QUOTE":2},"SCR04 migration cardinality")
    require(Counter(b["disposition"] for b in result)=={
        "UNCHANGED_SOURCE":490,"REBOUND_UNCHANGED_QUOTE":453,"RATIFIED_REPLACEMENT_QUOTE":6},"cumulative SCR04 migration cardinality")
    return result

def validate_scr04(policy,files,ledger):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-04" and
            policy["status"]=="BOUNDED_AUTHOR_SEMANTIC_DISPOSITION_CANDIDATE" and policy["baseline"]=={
            "commit":SCR04_BASE_COMMIT,"tree":SCR04_BASE_TREE,"scr03PolicySHA256":SCR03_POLICY_PIN},"SCR04 identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR04 gate promotion")
    profile=policy["profile"];p=profile["path"]
    require(profile["id"]=="cda-dr-001" and p=="specification/profiles/CDA-DR-001-delivery-receipts-boundary.md" and
            sha(files[p])==profile["sha256"]=="efa9b28c61738460c03494827c1c32abc9452e14b7404c145fb3dfde5eb7187b","SCR04 DR authority")
    units=[u for u in ledger["sourceUnits"] if u["document"]=="cda-dr-001"]
    by_line={u["line"]:u for u in units}
    originals={o["id"]:o for o in ledger["obligations"] if o["source"]["document"]=="cda-dr-001"}
    all_ids={o["id"] for o in ledger["obligations"]};case_index={c["id"]:c for c in ledger["caseIndex"]}
    require(len(originals)==16 and len(units)==13 and len(by_line)==13,"SCR04 DR scope inventory")
    def pending(row):
        require(row["independentReview"]=="PENDING" and row.get("actualEvidence","NOT_RUN")=="NOT_RUN","SCR04 evidence promotion")
    def links(row):
        ids=row["caseIDs"]
        require(len(ids)==len(set(ids)) and set(ids)<=set(case_index),"SCR04 unbound or duplicate case")
    require(len(policy["candidateReviews"])==16 and {r["id"] for r in policy["candidateReviews"]}==set(originals),"SCR04 candidate review inventory")
    for r in policy["candidateReviews"]:
        pending(r); require(r["sourceQuote"]==originals[r["id"]]["source"]["quote"] and
            r["authorReview"]=="COMPLETE_FOR_CANDIDATE_SCOPE" and r["disposition"] in {"RETAIN","REFINE"} and
            r["rationale"].strip(),"SCR04 original candidate review")
    residual=[]
    require([r["id"] for r in policy["residualCandidates"]]==[f"CDA-OBL-DR-{i:03}" for i in range(17,35)],"SCR04 residual inventory")
    for r in policy["residualCandidates"]:
        pending(r);links(r)
        require(r["id"] not in all_ids and r["source"]["path"]==p and r["line"] in by_line and
            r["source"]["excerpt"] in by_line[r["line"]]["text"] and
            r["actor"] in {"provider","client","application","operator","conformance-assessor"} and
            r["authorReview"]=="PROPOSED_ATOMIC_CANDIDATE" and all(r[k].strip() for k in ("condition","requirement","remaining")) and
            r["coverage"]==("CANDIDATE_PARTIAL" if r["caseIDs"] else "NO_EXPLICIT_CASE_IDENTIFIED"),"SCR04 residual binding")
        src=scr01_refs([r["source"]],files)[0]
        require(src["line"]==r["line"],"SCR04 residual line")
        residual.append({**r,"source":src,"sourceUnitID":by_line[r["line"]]["id"]})
    residual_ids={r["id"] for r in residual}
    source_rows=[]
    require([r["line"] for r in policy["sourceDispositions"]]==list(by_line),"SCR04 source line inventory")
    for r in policy["sourceDispositions"]:
        pending(r);u=by_line[r["line"]]
        require(r["source"]["path"]==p and r["source"]["excerpt"]==u["text"] and
            r["authorReview"]=="COMPLETE_FOR_LINE_IN_PROFILE_SCOPE" and r["rationale"].strip() and
            r["disposition"] in {"STRUCTURAL_CONTEXT","STATUS_METADATA","VERSION_METADATA","DATE_METADATA","AUTHOR_DECOMPOSED_CANDIDATE"},
            "SCR04 source disposition")
        original_ids={o["id"] for o in originals.values() if o["source"]["line"]==u["line"]}
        new_ids={o["id"] for o in residual if o["line"]==u["line"]}
        require(set(r["originalIDs"])==original_ids and set(r["residualIDs"])==new_ids and
            len(r["originalIDs"])==len(original_ids) and len(r["residualIDs"])==len(new_ids) and
            bool(original_ids or new_ids)==(r["disposition"]=="AUTHOR_DECOMPOSED_CANDIDATE"),"SCR04 line obligations")
        source_rows.append({**r,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],
            "byteStart":u["byteStart"],"byteEndExclusive":u["byteEndExclusive"],"dispositionAcceptance":"PENDING_INDEPENDENT_REVIEW"})
    require(Counter(i for r in source_rows for i in r["originalIDs"])==Counter(originals.keys()) and
            Counter(i for r in source_rows for i in r["residualIDs"])==Counter(residual_ids),"SCR04 disposition conservation")
    cases=[]
    require([r["caseID"] for r in policy["caseReviews"]]==[f"CDA-E{i:03}" for i in range(1,7)],"SCR04 case review inventory")
    for r in policy["caseReviews"]:
        pending(r);c=case_index[r["caseID"]]
        require(r["disposition"]=="PARTIAL_SCOPE" and r["authorReview"]=="CANDIDATE_CASE_ADEQUACY_REVIEWED" and
            r["rationale"].strip() and r["remaining"].strip(),"SCR04 case review")
        cases.append({**r,"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],
            "seedLinks":c["seedLinks"],"additionalCandidateIDs":[o["id"] for o in residual if r["caseID"] in o["caseIDs"]]})
    actors={o["id"]:o["actor"] for o in ledger["obligations"]+residual}
    require([r["id"] for r in policy["relations"]]==[f"SCR04-REL-{i:02}" for i in range(1,13)],"SCR04 relation inventory")
    for r in policy["relations"]:
        pending(r)
        require(r["from"]!=r["to"] and {r["from"],r["to"]}<=set(actors) and r["rationale"].strip() and
            r["kind"] in {"SPECIALIZATION","COMPLEMENT","CROSS_ACTOR","DISTINCT_EVENTS"},"SCR04 relation binding")
        if r["kind"]=="CROSS_ACTOR":require(actors[r["from"]]!=actors[r["to"]],"SCR04 cross actor")
    # Selected fixture leaves reviewed as synthetic projections, not deployed capability.
    op=load(files["specification/openapi/cda-v1.json"])
    schemas=op["components"]["schemas"]; cap=schemas["Capabilities"]
    require(len(schemas)==15 and len([m for v in op["paths"].values() for m in v if m in {"get","post","put","delete","patch","head","options","trace"}])==12,"SCR04 operation/schema inventory")
    forbidden={"delivery-receipts","delivery-receipt","read-receipts","read-receipt","endpoint-receipts","acknowledgements","cursors"}
    forbidden_segments={"receipts","delivery-receipts","read-receipts","endpoint-receipts","acknowledgements","acks","cursors","read-markers"}
    require(all(not forbidden_segments.intersection(p.split("/")) for p in op["paths"]),"SCR04 reserved receipt route present")
    require(cap["additionalProperties"] is False and "deliveryReceipts" not in cap["properties"] and
            cap["allOf"]==[{"not":{"required":["deliveryReceipts"]}}],"SCR04 closed discovery marker exclusion")
    for key in ("supportedCoreFeatures","supportedOptionalFeatures"):
        items=cap["properties"][key]["items"]
        require(set(items["allOf"][0]["not"]["enum"])==forbidden and items["not"]=={"const":"welcome-delivery"},"SCR04 reserved feature schema")
    require(schemas["AppendReceipt"]["additionalProperties"] is False and
            set(schemas["AppendReceipt"]["properties"])=={"messageID","sequence","payloadDigest","storedAt"} and
            set(schemas["AppendReceipt"]["required"])==set(schemas["AppendReceipt"]["properties"]),"SCR04 append receipt shape")
    require(schemas["LeaveReceipt"]["additionalProperties"] is False and
            set(schemas["LeaveReceipt"]["properties"])=={"circleID","memberID","state","closedAt","finalHead","departedAt","receiptExpiresAt"} and
            set(schemas["LeaveReceipt"]["required"])==set(schemas["LeaveReceipt"]["properties"]),"SCR04 leave receipt shape")
    rules={r["field"]:r for r in policy["fixtureRules"]}
    require(len(rules)==len(policy["fixtureRules"])==10,"SCR04 fixture rule inventory")
    for r in rules.values():
        pending(r);require(r["disposition"]=="AUTHOR_REVIEWED_SYNTHETIC_PROJECTION" and r["rationale"].strip(),"SCR04 projection disposition")
    fixture_rows=[]
    require([f["input"] for f in policy["fixtures"]]==["capabilities-core","capabilities-push"],"SCR04 fixture inventory")
    for f in policy["fixtures"]:
        key=f["input"]; path=f["path"];expected=f["expected"]
        require(path==MACHINE[key][0] and sha(files[path])==f["sha256"] and canonical(load(files[path]))==canonical(expected),
                "SCR04 exact fixture mismatch")
        require(set(expected)==set(rules),"SCR04 unreviewed fixture field")
        props=cap["properties"]
        require(expected["protocol"]==props["protocol"]["const"] and expected["version"]==props["version"]["const"] and
                expected["limits"]=={k:v["const"] for k,v in props["limits"]["properties"].items()} and
                expected["retention"]=={k:v["const"] for k,v in props["retention"]["properties"].items()} and
                expected["welcomeDelivery"]=={"supported":False} and expected["formationProfiles"]==["cda-formation-async-v1"],
                "SCR04 fixed discovery projection")
        core=expected["supportedCoreFeatures"];optional=expected["supportedOptionalFeatures"]
        require(len(core)==len(set(core))==10 and set(core)==set(props["supportedCoreFeatures"]["items"]["enum"]) and
                len(optional)==len(set(optional)) and not (set(core)|set(optional))&(forbidden|{"welcome-delivery"}) and
                not set(core)&set(optional),"SCR04 feature projection")
        push=expected["push"]
        if key=="capabilities-core":
            require(push=={"supported":False} and optional==[],"SCR04 negative Push fixture")
        else:
            require(push=={"supported":True,"platforms":["apns","fcm"],"modes":["generic-alert","background-wakeup"],
                "tokenProtectionProfile":props["push"]["properties"]["tokenProtectionProfile"]["const"],
                "targetProfile":props["push"]["properties"]["targetProfile"]["const"]} and optional==["push"],"SCR04 positive Push fixture")
        ns=expected["namespaceCapacity"]
        require(set(ns)=={"maxLiveCircles","maxLifetimeCircleIDs"} and all(type(v) is int and 0<v<=9007199254740991 for v in ns.values()) and
                ns["maxLiveCircles"]<=ns["maxLifetimeCircleIDs"],"SCR04 synthetic namespace limits")
        us=[u for u in ledger["structuredUnits"] if u["input"]==key]
        expected_leaves=dict(leaves(expected))
        require(len(us)==len(expected_leaves)==f["leafCount"] and
                {u["jsonPointer"]:u["valueSHA256"] for u in us}=={ptr:sha(canonical(value)) for ptr,value in expected_leaves.items()},
                "SCR04 fixture leaf conservation")
        for u in us:
            field=u["jsonPointer"].split("/")[1];rule=rules[field]
            fixture_rows.append({"id":u["id"],"input":key,"path":path,"jsonPointer":u["jsonPointer"],
                "sourceSHA256":u["sourceSHA256"],"valueSHA256":u["valueSHA256"],"value":u["value"],
                "disposition":rule["disposition"],"rationale":rule["rationale"],"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(fixture_rows)==86 and len({r["id"] for r in fixture_rows})==86,"SCR04 projection scope")
    static={"operationCount":12,"schemaCount":15,"forbiddenFeatureNames":sorted(forbidden),
        "forbiddenDescendantSegments":sorted(forbidden_segments),"closedDiscoveryMarkerExcluded":True,
        "originalReceiptFieldInventoriesPreserved":True,"status":"STATIC_CONTRACT_INSPECTION_ONLY"}
    return source_rows,residual,cases,fixture_rows,static

def scr04_negative_checks(policy,files,ledger,record,prior_policy,docs,previous,units):
    tests=[]
    def bad(name,mutate):
        q=copy.deepcopy(policy);mutate(q)
        try:validate_scr04(q,files,ledger)
        except (ValueError,KeyError):tests.append(name)
        else:raise ValueError("invalid SCR04 review accepted: "+name)
    bad("scr04-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr04-gate-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr04-missing-source-line",lambda q:q["sourceDispositions"].pop())
    bad("scr04-source-line-drift",lambda q:q["sourceDispositions"][0]["source"].update(excerpt="__unbound__"))
    bad("scr04-omitted-original-review",lambda q:q["candidateReviews"].pop())
    bad("scr04-unknown-original-id",lambda q:q["candidateReviews"][0].update(id="CDA-OBL-DR-999"))
    bad("scr04-promoted-original-review",lambda q:q["candidateReviews"][0].update(independentReview="APPROVED"))
    bad("scr04-omitted-residual",lambda q:q["residualCandidates"].pop())
    bad("scr04-residual-case-drift",lambda q:q["residualCandidates"][0]["caseIDs"].append("CDA-Z999"))
    bad("scr04-omitted-case-review",lambda q:q["caseReviews"].pop())
    bad("scr04-case-evidence-promotion",lambda q:q["caseReviews"][0].update(actualEvidence="PASS"))
    bad("scr04-unbound-relation",lambda q:q["relations"][0].update(to="CDA-OBL-UNKNOWN-999"))
    bad("scr04-projection-value-drift",lambda q:q["fixtures"][0]["expected"]["limits"].update(maxMembers=9))
    bad("scr04-projection-evidence-promotion",lambda q:q["fixtureRules"][0].update(actualEvidence="PASS"))
    for m in record["migration"]:
        f=dict(files);f[m["path"]]+=b" "
        try:reconstruct_scr03_view(f,record,prior_policy,docs)
        except ValueError:tests.append("scr04-unapproved-source-drift-"+m["findingID"])
        else:raise ValueError("unapproved SCR04 source change accepted")
    f=dict(files);f[SCR03_POLICY]+=b" "
    try:reconstruct_scr03_view(f,record,prior_policy,docs)
    except ValueError:tests.append("scr04-prior-policy-drift")
    else:raise ValueError("SCR03 policy drift accepted")
    changed=copy.deepcopy(record);changed["acceptedFindings"].pop()
    try:reconstruct_scr03_view(files,changed,prior_policy,docs)
    except ValueError:tests.append("scr04-owner-record-drift")
    else:raise ValueError("SCR03 owner record mutation accepted")
    corrupted=copy.deepcopy(previous);next(b for b in corrupted if b["obligationID"]=="CDA-OBL-CORE-060")["currentSource"]["quote"]="__unbound__"
    try:advance_scr04_bindings(corrupted,units,files,record)
    except ValueError:tests.append("scr04-old-quote-drift")
    else:raise ValueError("SCR04 old quote mutation accepted")
    return tests

def scr04_consolidation(policy,files,ledger,record,prior_policy,docs,previous,bindings,t5):
    rows,residual,cases,structured,static=validate_scr04(policy,files,ledger)
    tests=scr04_negative_checks(policy,files,ledger,record,prior_policy,docs,previous,ledger["sourceUnits"])
    # Actual source/structured-unit dispositions in a bounded author review.
    # Never set independent acceptance or infer full canonical coverage.
    reviewed={r["sourceUnitID"] for r in rows}|{r["id"] for r in structured}
    units={u["id"] for u in ledger["sourceUnits"]+ledger["structuredUnits"]}
    require(reviewed<=units and len(reviewed)==99,"SCR04 reviewed unit conservation")
    packages=[]
    for q in t5["workPackages"]:
        count=sum(i in reviewed for i in q["unitIDs"])
        status="AUTHOR_DISPOSITION_COMPLETE_IN_PACKAGE_PENDING_INDEPENDENT" if count==q["count"] else (
            "AUTHOR_DISPOSITION_PARTIAL" if count else "AUTHOR_DISPOSITION_PENDING")
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],
            "authorDispositionCount":count,"remainingAuthorUnitCount":q["count"]-count,"status":status,
            "independentReview":"PENDING"})
    require(sum(q["authorDispositionCount"] for q in packages)==99 and sum(q["unitCount"] for q in packages)==len(units),
            "SCR04 work-package routing conservation")
    ratified_spans=scr01_refs([{"path":m["path"],"excerpt":m["edits"][0]["newText"]} for m in record["migration"]],files)
    summary={"status":"SCR04_BOUNDED_AUTHOR_DISPOSITION_OPEN","ownerRatifiedFindingsThisWave":3,"ownerRatifiedFindingsCumulative":8,
        "historicalObligationsPreserved":949,"currentBindingStates":dict(Counter(b["disposition"] for b in bindings)),
        "migrationStatesThisWave":dict(Counter(b["scr04MigrationDisposition"] for b in bindings)),
        "profile":"cda-dr-001","profileTextUnitsAuthorDisposed":len(rows),"profileOriginalCandidateReviews":len(policy["candidateReviews"]),
        "additionalAtomicReviewCandidates":len(residual),"residualNoExplicitCase":[r["id"] for r in residual if not r["caseIDs"]],
        "caseAdequacyReviews":len(cases),"relationReviews":len(policy["relations"]),
        "fixtureLeafUnitsAuthorDisposed":len(structured),"authorDispositionUnits":len(reviewed),"remainingAuthorUnits":len(units-reviewed),
        "authorDispositionCompleteWorkPackages":sum(q["remainingAuthorUnitCount"]==0 for q in packages),
        "workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,
        "sourceOrStructuredUnitsIndependentlyAccepted":0,"independentReviewsAccepted":0,
        "semanticClosure":False,"actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"ownerRatification":record,"ratifiedCurrentSpans":ratified_spans,
        "sourceDispositions":rows,"candidateReviews":policy["candidateReviews"],"residualCandidates":residual,
        "caseReviews":cases,"relations":policy["relations"],"structuredDispositions":structured,
        "staticContractInspection":static,"workPackageDispositionOverlay":packages,"gate":policy["gate"]}

SCR05_POLICY = "protocol/conformance/traceability/scr05-dispositions.json"
SCR05_BASE_COMMIT = "ac6b53525bc6ce845072cead8ad79e991666a5c5"
SCR05_BASE_TREE = "f1a10f3cdede106d36335d15cc37ca7b528d136c"
SCR04_POLICY_PIN = "053e9ccf5d57b670bbf4fee65c2809104db6d41e6efebbe9cea3372c9800f515"
SCR05_QUAL_PIN = "bddcf07926801ba598da0e267f1bb1a92d97c357b60b6d7d18cb1b1949a9d9a1"
SCR05_TEXT = {
    "CF":("cda-cf-001","specification/profiles/CDA-CF-001-provider-conformance.md","a08e62bf391edfc52560b94f55b7f0379e49020e8c46714eeab8138a97198119"),
    "CORE":("cda-0001","specification/CDA-0001-circle-delivery-api.md","9f21ad8ae76ae036bbfb664964b9b5cee1cf818e1b835f35639e9e0f96b728ea"),
    "EVID":("cda-review-evidence","protocol/conformance/review-evidence.md","8fbe55a8cd4044d2a8887607f3f7c9b4a2440c71a5c9c968ce606ffe4f086290")
}
SCR05_STATIC = {
    "protocol/conformance/evidence.mjs":"cc6f174f6e9a2aaa62610a90a3bca39bbaad8dff",
    "protocol/conformance/review-policy.mjs":"1011f885451fbee01fff1d5c7868ea7ac3b2a9dd",
    "scripts/verify-review-evidence.mjs":"b161e56c926413e49d430969d89fbc1cfdd2b551",
    "protocol/conformance/wire-policy.mjs":"89906720f84aa3a7ebe82dcb80452483606d5385",
    "scripts/run-conformance.mjs":"464e28525422f9382b02f80df7d234f63387183e"
}
SCR05_PROJECTION_PINS = {
    "manifest":"392735390d5f106d0083295f9833865f3a41ead8eba06037c186c23324014276",
    "families":"e624dab534758516463519fd550d9ba7c716f2625eb1d26d43e2d5ddf1e7b5a6",
    "catalogue":"cb1f858f8ec578f9ea98529da76d2dc2d44453a608839cb8e42b872e6542f7bb"
}

def scr05_manifest_projection(m, catalogue):
    require(set(m)=={"schemaVersion","protocolVersion","harnessVersion","catalogue","retiredIDs","designSuites","cases"} and
        m["schemaVersion"]==1 and m["protocolVersion"]=="0.1.0-draft.19" and m["harnessVersion"]=="0.1.7" and
        m["catalogue"]=="protocol/PROVIDER-CONFORMANCE.md","SCR05 manifest authority")
    rows=[]
    for l in catalogue.splitlines():
        if re.match(r"^\| CDA-[A-Z]\d{3} \|",l):
            parts=[p.strip() for p in l[1:-1].split(" | ")]
            require(len(parts)==3,"SCR05 catalogue row")
            rows.append(dict(zip(("id","title","expected"),parts)))
    cases=m["cases"];ids=[c["id"] for c in cases]
    require(len(rows)==len(cases)==len(set(ids))==236 and
        [{k:c[k] for k in ("id","title","expected")} for c in cases]==rows,"SCR05 exact catalogue projection")
    require(m["retiredIDs"]==[f"CDA-W{i:03}" for i in range(1,6)] and not set(ids)&set(m["retiredIDs"]),"SCR05 retired case reuse")
    suites=m["designSuites"];sids={r["id"] for r in suites}
    require(len(suites)==len(sids)==30 and len({r["path"] for r in suites})==30,"SCR05 design identities")
    for r in suites:
        require(set(r)=={"id","runtime","path"} and r["runtime"] in {"node","python3"} and
            re.fullmatch(r"scripts/validate-[a-z0-9-]+\.(mjs|py)",r["path"]) and
            (r["runtime"]=="node")==r["path"].endswith(".mjs"),"SCR05 design invocation projection")
    probes={"missing-auth","replay-nonce","append-receipt","append-retry","append-conflict","initial-fetch",
        "exclusive-fetch","repeat-fetch","empty-log","cursor-ahead","append-after-leave","departed-fetch"}
    for c in cases:
        fields={"id","title","expected","suite","evidenceRequired","relatedDesignSuites"}
        if "automatedProbe" in c: fields.add("automatedProbe")
        require(set(c)==fields and re.fullmatch(r"CDA-[A-Z][0-9]{3}",c["id"]) and c["title"].strip() and c["expected"].strip(),"SCR05 case fields")
        group=("client-mls" if c["id"].startswith(("CDA-F1","CDA-M")) else
               "push" if c["id"].startswith(("CDA-P","CDA-T")) else "core")
        require(c["suite"]==group and c["evidenceRequired"] in {"provider-http","instrumented-provider","client-integration",
            "independent-review","native-integration"},"SCR05 suite/method projection")
        require(len(c["relatedDesignSuites"])==len(set(c["relatedDesignSuites"])) and set(c["relatedDesignSuites"])<=sids,
            "SCR05 unknown/duplicate suite pointer")
        if "automatedProbe" in c:require(c["suite"]=="core" and c["evidenceRequired"]=="provider-http" and c["automatedProbe"] in probes,
            "SCR05 probe scope")
    require(Counter(c["suite"] for c in cases)=={"core":167,"push":40,"client-mls":29} and
        Counter(c["evidenceRequired"] for c in cases)=={"provider-http":79,"instrumented-provider":66,"client-integration":36,
            "independent-review":30,"native-integration":25} and sum("automatedProbe" in c for c in cases)==13,
        "SCR05 scope/method/observation inventory")
    return cases

def scr05_family_projection(f, cases, ac_text, doc_ids):
    def valid_anchor(a):
        if not isinstance(a,str):return False
        doc,sep,section=a.partition("--")
        # Whole-document anchors and section anchors are both assigned by the
        # publication inventory. Exact section resolution remains its own gate.
        return doc in doc_ids and (not sep or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",section) is not None)
    require(set(f)=={"schemaVersion","scope","groups"} and f["schemaVersion"]==1 and
        "not individual normative obligation coverage or passed evidence" in f["scope"],"SCR05 family scope")
    groups=f["groups"]
    require(len(groups)==len({g["id"] for g in groups})==14 and
        Counter(i for g in groups for i in g["caseIDs"])==Counter(c["id"] for c in cases),"SCR05 family exact case partition")
    require(sum(len(g["anchors"]) for g in groups)==41,"SCR05 anchor references")
    for g in groups:
        require(set(g)=={"id","title","anchors","caseIDs","findings"} and re.fullmatch(r"REQ-[A-Z-]+",g["id"]) and
            g["title"].strip() and g["anchors"] and len(g["anchors"])==len(set(g["anchors"])) and
            all(valid_anchor(a) for a in g["anchors"]),"SCR05 family fields/anchors")
        require(len(g["findings"])==len(set(g["findings"])) and
            all(re.fullmatch(r"AC-F0[0-9]{2}",v) and ("| "+v+" |") in ac_text for v in g["findings"]),"SCR05 unbound finding")
    return groups

def scr05_status_projection(q,cases,manifest):
    rows=q["actualCaseResults"]
    require(q["status"]=="INTEGRATED_REVIEW_ONLY" and q["edition"]==manifest["protocolVersion"] and
        q["profile"]=="cda-formation-async-v1" and q["retiredIDs"]==manifest["retiredIDs"],"SCR05 qualification authority")
    require([r["id"] for r in rows]==[c["id"] for c in cases] and len(rows)==236,"SCR05 status inventory/order")
    require(all(set(r)=={"id","status","reason"} and r["status"]=="NOT_RUN" and isinstance(r["reason"],str) and r["reason"].strip() for r in rows),
        "SCR05 actual case promotion or missing reason")
    return rows

def scr05_discovery_projection(op, wire, core_fixture, push_fixture):
    cap=op["components"]["schemas"]["Capabilities"];props=cap["properties"]
    require(cap["type"]=="object" and cap["additionalProperties"] is False and
        set(props)=={"protocol","version","limits","retention","welcomeDelivery","push","supportedCoreFeatures","supportedOptionalFeatures","formationProfiles","namespaceCapacity"} and
        set(cap["required"])==set(props)-{"push"} and len(cap["required"])==9,"SCR05 discovery closed field set")
    require(props["protocol"]=={"const":"CDA"} and props["version"]["const"]=="0.1.0-draft.19" and props["version"]["maxLength"]==32,
        "SCR05 edition projection")
    for k in ("limits","retention"):
        p=props[k]
        require(p["additionalProperties"] is False and set(p["required"])==set(p["properties"]) and
            {n:v["const"] for n,v in p["properties"].items()}==core_fixture[k]==push_fixture[k],"SCR05 fixed discovery values")
    require(props["welcomeDelivery"]["required"]==["supported"] and props["welcomeDelivery"]["properties"]=={"supported":{"const":False}} and
        props["welcomeDelivery"]["additionalProperties"] is False,"SCR05 Welcome marker")
    forbidden={"delivery-receipts","delivery-receipt","read-receipts","read-receipt","endpoint-receipts","acknowledgements","cursors"}
    for k,lim in (("supportedCoreFeatures",10),("supportedOptionalFeatures",32),("formationProfiles",1)):
        p=props[k]
        require(p["type"]=="array" and p["uniqueItems"] is True and p["maxItems"]==lim and
            p["items"]["pattern"]=="^[a-z][a-z0-9-]{0,63}$" and p["items"]["maxLength"]==64,"SCR05 feature/profile lexical bounds")
        if k!="formationProfiles":require(p["items"]["not"]=={"const":"welcome-delivery"} and
            set(p["items"]["allOf"][0]["not"]["enum"])==forbidden,"SCR05 forbidden feature projection")
    require(props["supportedCoreFeatures"]["minItems"]==10 and
        set(props["supportedCoreFeatures"]["items"]["enum"])==set(core_fixture["supportedCoreFeatures"]) and
        props["supportedCoreFeatures"]["contains"]=={"const":"conditional-append"} and
        props["formationProfiles"]["contains"]=={"const":"cda-formation-async-v1"},"SCR05 exact required feature projection")
    push=props["push"]; pp=push["properties"]; fields=["platforms","modes","tokenProtectionProfile","targetProfile"]
    require(push["type"]=="object" and push["required"]==["supported"] and push["additionalProperties"] is False and
        set(pp)==set(fields)|{"supported"} and pp["supported"]=={"type":"boolean"} and
        push["allOf"]==[{"if":{"properties":{"supported":{"const":True}},"required":["supported"]},
            "then":{"required":fields},"else":{"not":{"anyOf":[{"required":[k]} for k in fields]}}}],"SCR05 positive/negative Push shape")
    for k,values in (("platforms",{"apns","fcm"}),("modes",{"generic-alert","background-wakeup"})):
        require(pp[k]["type"]=="array" and pp[k]["minItems"]==1 and pp[k]["maxItems"]==2 and pp[k]["uniqueItems"] is True and
            set(pp[k]["items"]["enum"])==values,"SCR05 Push Cartesian scope shape")
    for k in fields[2:]:require(pp[k]["const"]==push_fixture["push"][k],"SCR05 Push profile identity")
    ns=props["namespaceCapacity"]
    require(ns["additionalProperties"] is False and set(ns["required"])==set(ns["properties"])=={"maxLiveCircles","maxLifetimeCircleIDs"} and
        all(v=={"type":"integer","minimum":1,"maximum":9007199254740991} for v in ns["properties"].values()),"SCR05 namespace scalar projection")
    route=op["paths"]["/v1/capabilities"]
    require(set(route)=={"get"},"SCR05 public route projection")
    get=route["get"]; w=next(x for x in wire["operations"] if x["id"]=="getCapabilities")
    require(get["operationId"]==w["id"]=="getCapabilities" and get["security"]==[] and "requestBody" not in get and
        w["method"]=="GET" and w["path"]=="/v1/capabilities" and w["request"]=={"media":None,"schema":None} and
        set(get["responses"])==set(w["responses"])=={"200","400","414","429","431","503"},"SCR05 discovery wire crosswalk")
    p=get["parameters"]
    require(len(p)==1 and p[0]["name"]=="Cache-Control" and p[0]["in"]=="header" and p[0]["required"] is True and
        p[0]["schema"]=={"type":"string","const":"no-store, no-cache"},"SCR05 discovery request cache bypass")
    for status,response in get["responses"].items():
        if "$ref" in response:
            ref=response["$ref"];require(ref.startswith("#/components/responses/"),"SCR05 response reference")
            response=op["components"]["responses"][ref.rsplit("/",1)[1]]
        target=w["responses"][status]; media=target["media"]
        require(set(response["content"])=={media} and
            response["content"][media]["schema"]=={"$ref":"#/components/schemas/"+target["schema"]} and
            response["headers"]["Cache-Control"]=={"required":True,"schema":{"type":"string","const":"no-store"}},"SCR05 discovery response media/cache")
    return {"schemaLeafScope":161,"operationLeafScope":31,"publicRoute":"GET /v1/capabilities",
        "responseStatuses":sorted(get["responses"]),"status":"STATIC_PROJECTION_ONLY",
        "residuals":["Exact raw JSON/HTTP and native compatibility behavior remain independent gates.",
            "Namespace inequality, cross-list overlap and coherent Push feature name/marker are semantic checks beyond scalar schema.",
            "No schema or fixture proves actual qualified feature advertisement, TLS or device support."]}

def scr05_validate(policy,files,ledger):
    require(sha(files[SCR04_POLICY])==SCR04_POLICY_PIN,"SCR05 predecessor policy drift")
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-05" and
        policy["status"]=="BOUNDED_AUTHOR_AND_PROJECTION_REVIEW_CANDIDATE" and policy["baseline"]=={
            "commit":SCR05_BASE_COMMIT,"tree":SCR05_BASE_TREE,"scr04PolicySHA256":SCR04_POLICY_PIN,
            "priorQualificationSHA256":SCR05_QUAL_PIN},"SCR05 baseline identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,
        "actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR05 gate promotion")
    require(policy["sourcePins"]=={k:v[2] for k,v in SCR05_TEXT.items()} and
        all(sha(files[p])==h for _,p,h in SCR05_TEXT.values()),"SCR05 source pins")
    require(len(policy["staticCodeScope"])==len(SCR05_STATIC) and {r["path"]:r["gitBlob"] for r in policy["staticCodeScope"]}==SCR05_STATIC and
        all(git_blob(files[p])==h for p,h in SCR05_STATIC.items()),"SCR05 inspected code custody")
    require(policy["projectionPins"]==SCR05_PROJECTION_PINS,"SCR05 projection pins")
    for k,p in (("manifest",MANIFEST),("families",FAMILIES),("catalogue","protocol/PROVIDER-CONFORMANCE.md")):
        require(sha(files[p])==SCR05_PROJECTION_PINS[k],"SCR05 projection drift: "+k)
    require(sha(files[MACHINE["openapi"][0]])=="46375637cfefa59b26f4e22767c43a4e1073e9988f6f36aa1104a587a5efd127","SCR05 OpenAPI pin")
    m=load(files[MANIFEST]); f=load(files[FAMILIES]); q=load(files[QUALIFICATION])
    prior_q=copy.deepcopy(q);added=prior_q.pop("q2scr05")
    require(sha(canonical_owner_bytes(prior_q))==SCR05_QUAL_PIN,"SCR05 predecessor qualification metadata not conserved")
    require(added=={"status":"BOUNDED_AUTHOR_AND_PROJECTION_REVIEW_CANDIDATE","inputCommit":SCR05_BASE_COMMIT,"inputTree":SCR05_BASE_TREE,
        "review":"protocol/conformance/traceability/SCR05-REVIEW.md","policy":SCR05_POLICY,
        "publishedTextUnitsAuthorReviewed":53,"supplementalEvidenceTextUnitsAuthorReviewed":17,
        "originalCandidateReviews":76,"additionalReviewCandidates":47,"caseAdequacyReviews":6,"relationReviews":12,
        "projectionLeafUnits":2981,"newOwnerReviewFindings":["SCR-F011","SCR-F012"],
        "semanticClosure":False,"independentReviewComplete":False,"actualCaseStatus":"NOT_RUN","ACF014":"OPEN",
        "normativeFreeze":False,"certification":"NONE"},"SCR05 status record")
    catalogue=files[m["catalogue"]].decode("utf-8")
    ac_text=files["specification/review/AC-01-architecture-review.md"].decode("utf-8")
    cases=scr05_manifest_projection(m,catalogue)
    groups=scr05_family_projection(f,cases,ac_text,{d["id"] for d in load(files[EDITION])["documents"]}); status_rows=scr05_status_projection(q,cases,m)
    op=load(files[MACHINE["openapi"][0]]);wire=load(files[MACHINE["wire"][0]])
    discovery=scr05_discovery_projection(op,wire,load(files[MACHINE["capabilities-core"][0]]),load(files[MACHINE["capabilities-push"][0]]))
    supplement,_=inventory([{"id":SCR05_TEXT["EVID"][0],"path":SCR05_TEXT["EVID"][1],"scope":"conformance"}],files)
    for u in supplement:u["documentRole"]="EVIDENCE_CONTRACT_CANDIDATE"
    selected=[u for u in ledger["sourceUnits"] if u["document"]=="cda-cf-001" or
        (u["document"]=="cda-0001" and (103<=u["line"]<=133 or 511<=u["line"]<=517 or 633<=u["line"]<=635))]
    require(len(selected)==53 and len(supplement)==17,"SCR05 exact source selection")
    area_by_doc={v[0]:k for k,v in SCR05_TEXT.items()}
    by_line={(area_by_doc[u["document"]],u["line"]):u for u in selected+supplement}
    case_index={c["id"]:c for c in ledger["caseIndex"]}; originals={o["id"]:o for o in ledger["obligations"]}
    bindings={b["obligationID"]:b for b in ledger["currentBindings"]}
    scoped={oid for oid,b in bindings.items() if b["currentSource"]["sourceUnitID"] in {u["id"] for u in selected}}
    require(len(scoped)==76 and len(policy["candidateReviews"])==76 and {r["id"] for r in policy["candidateReviews"]}==scoped,"SCR05 original review scope")
    def pending(r):require(r["independentReview"]=="PENDING" and r.get("actualEvidence","NOT_RUN")=="NOT_RUN","SCR05 evidence promotion")
    candidate_reviews=[]
    for r in policy["candidateReviews"]:
        pending(r); require(r["sourceQuote"]==originals[r["id"]]["source"]["quote"] and r["rationale"].strip() and
            r["disposition"]=="AUTHOR_REVIEWED_CANDIDATE_SCOPE","SCR05 candidate binding")
        candidate_reviews.append({**r,"currentSource":bindings[r["id"]]["currentSource"]})
    def links(r):
        ids=r["caseIDs"];require(len(ids)==len(set(ids)) and set(ids)<=set(case_index),"SCR05 case reference")
    residual=[]
    require([r["id"] for r in policy["residualCandidates"]]==[f"CDA-OBL-SCRFIVE-{i:03}" for i in range(1,48)],"SCR05 residual inventory")
    for r in policy["residualCandidates"]:
        pending(r);links(r);u=by_line[(r["area"],r["line"])]
        require(r["id"] not in originals and r["source"]["path"]==u["path"] and r["source"]["excerpt"]==u["text"] and
            r["actor"] in {"provider","client","application","operator","conformance-assessor"} and
            all(r[k].strip() for k in ("condition","requirement","remaining")) and
            r["coverage"]==("CANDIDATE_PARTIAL" if r["caseIDs"] else "NO_EXPLICIT_CASE_IDENTIFIED"),"SCR05 residual scope")
        residual.append({**r,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],
            "byteStart":u["byteStart"],"byteEndExclusive":u["byteEndExclusive"]})
    source_rows=[]
    require(len(policy["sourceDispositions"])==70 and {(r["area"],r["line"]) for r in policy["sourceDispositions"]}==set(by_line),
        "SCR05 line disposition conservation")
    for r in policy["sourceDispositions"]:
        pending(r);u=by_line[(r["area"],r["line"])]
        require(r["source"]=={"path":u["path"],"excerpt":u["text"]} and r["rationale"].strip() and
            r["disposition"] in {"CONTEXT_OR_METADATA","AUTHOR_REVIEWED_CONTRACT_CANDIDATE"},"SCR05 line disposition")
        orig=sorted(oid for oid in scoped if bindings[oid]["currentSource"]["sourceUnitID"]==u["id"])
        extra=[x["id"] for x in residual if x["sourceUnitID"]==u["id"]]
        source_rows.append({**r,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],
            "byteStart":u["byteStart"],"byteEndExclusive":u["byteEndExclusive"],"originalIDs":orig,"residualIDs":extra,
            "supportingContractOutsideEditionInventory":r["area"]=="EVID","dispositionAcceptance":"PENDING_INDEPENDENT_REVIEW"})
    require(Counter(x for r in source_rows for x in r["originalIDs"])==Counter(scoped) and
        Counter(x for r in source_rows for x in r["residualIDs"])==Counter(x["id"] for x in residual),"SCR05 row/candidate conservation")
    reviews=[]
    require([r["caseID"] for r in policy["caseReviews"]]==["CDA-G001","CDA-G002","CDA-V006","CDA-V007","CDA-V009","CDA-V010"],
        "SCR05 discovery/evidence case review inventory")
    for r in policy["caseReviews"]:
        pending(r);c=case_index[r["caseID"]]
        require(r["disposition"]=="PARTIAL_SCOPE" and r["rationale"].strip() and r["remaining"].strip(),"SCR05 case review")
        reviews.append({**r,"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],
            "additionalCandidateIDs":[o["id"] for o in residual if r["caseID"] in o["caseIDs"]]})
    require([r["id"] for r in policy["relations"]]==[f"SCR05-REL-{i:02}" for i in range(1,13)],"SCR05 relation inventory")
    for r in policy["relations"]:
        pending(r);require(r["from"]!=r["to"] and {r["from"],r["to"]}<=set(originals) and r["rationale"].strip() and
            r["kind"] in {"COMPLEMENT","SHARED_NUCLEUS_ONLY","DISTINCT_EVIDENCE_FORMATS","CROSS_ACTOR","SPECIALIZATION"},"SCR05 relation")
        if r["kind"]=="CROSS_ACTOR":require(originals[r["from"]]["actor"]!=originals[r["to"]]["actor"],"SCR05 cross actor")
    require([r["id"] for r in policy["findings"]]==["SCR-F011","SCR-F012"],"SCR05 finding inventory")
    findings=[]
    for r in policy["findings"]:
        pending(r);require(r["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and r["finding"].strip() and
            r["proposedText"].strip() and len(r["sourceRefs"])>=3 and len(r["witnesses"])>=2,"SCR05 finding decision")
        findings.append({**r,"sourceRefs":scr01_refs(r["sourceRefs"],files)})
    # A complete leaf projection checks identity, value and rule ownership; it
    # never marks the actual adequacy of the underlying case or schema accepted.
    expected_inputs={"manifest":m,"families":f,"qualification":q,"openapi":op}
    all_leaves={k:dict(leaves(v)) for k,v in expected_inputs.items()}
    projection=[]
    for u in ledger["structuredUnits"]:
        k,ptr=u["input"],u["jsonPointer"]
        if k not in expected_inputs:continue
        if k=="qualification" and not ptr.startswith("/actualCaseResults/"):continue
        if k=="openapi" and not ptr.startswith(("/components/schemas/Capabilities/","/paths/~1v1~1capabilities/")):continue
        require(ptr in all_leaves[k] and canonical(u["value"])==canonical(all_leaves[k][ptr]) and
            u["valueSHA256"]==sha(canonical(all_leaves[k][ptr])) and u["sourceSHA256"]==sha(files[u["path"]]),"SCR05 projection byte/value binding")
        parts=ptr.split("/")[1:]; cid=None
        if k=="manifest":
            field=parts[0]
            if field=="cases":
                cid=cases[int(parts[1])]["id"];leaf=parts[2]
                rules={"id":"stable case identity","title":"exact catalogue title","expected":"exact catalogue expectation; semantic adequacy remains open",
                    "suite":"disjoint required scope assignment","evidenceRequired":"primary method inventory, not adequate joint evidence",
                    "relatedDesignSuites":"known design pointer, not coverage","automatedProbe":"bounded partial observation pointer, never verdict"}
                rule=rules[leaf]
            elif field=="designSuites":rule="pinned design invocation identity/runtime/path; effective process isolation not established"
            else:rule="exact edition/catalogue/retired identity metadata"
        elif k=="families":
            rule=("family case partition, not semantic adequacy" if "caseIDs" in parts else
                "pinned publication anchor/finding reference; publication validator checks resolution" if "anchors" in parts or "findings" in parts else
                "family identity/title or crosswalk scope metadata, not atomic equivalence")
        elif k=="qualification":
            cid=status_rows[int(parts[1])]["id"];rule="exact explicit NOT_RUN case status/identity/reason; no actual verdict or release admission"
        else:
            rule=("public method, operation and exact status/media/schema/no-store projection" if parts[0]=="paths" else
                "closed discovery field/value/shape projection; cross-field and actual native/target behavior remain open")
        projection.append({"id":u["id"],"input":k,"path":u["path"],"pointer":ptr,"valueSHA256":u["valueSHA256"],
            "sourceSHA256":u["sourceSHA256"],"caseID":cid,"rule":rule,"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION",
            "semanticAdequacyAccepted":False,"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    expected_counts={"manifest":1738,"families":343,"qualification":708,"openapi":192}
    require(Counter(r["input"] for r in projection)==expected_counts and len({r["id"] for r in projection})==2981,"SCR05 projection inventory")
    for k,values in all_leaves.items():
        required={p for p in values if (k not in {"qualification","openapi"} or
            (k=="qualification" and p.startswith("/actualCaseResults/")) or
            (k=="openapi" and p.startswith(("/components/schemas/Capabilities/","/paths/~1v1~1capabilities/"))))}
        require({r["pointer"] for r in projection if r["input"]==k}==required,"SCR05 omitted projection leaf")
    return source_rows,candidate_reviews,residual,reviews,findings,projection,discovery

def scr05_scope_model(cases):
    # Synthetic enumeration only; not accepted executor/reviewer evidence.
    platforms=[[],["apns"],["fcm"],["apns","fcm"]]
    modes=[[],["background-wakeup"],["generic-alert"],["background-wakeup","generic-alert"]]
    results=[]
    for target in ("provider","product"):
        for ps in platforms:
            for ms in modes:
                if bool(ps)!=bool(ms):continue
                cells=[]
                for c in cases:
                    if c["suite"]=="core":cells.append((c["id"],"core",True))
                    elif c["suite"]=="client-mls":cells.append((c["id"],"client-mls",target=="product"))
                    elif not ps:cells.append((c["id"],"push:not-selected",False))
                    else:cells.extend((c["id"],"push:"+p+":"+m,True) for p in ps for m in ms)
                pairs=len(ps)*len(ms);selected=sum(x[2] for x in cells)
                require(len(cells)==len({(a,b) for a,b,_ in cells})==196+40*max(1,pairs) and
                    selected==167+29*(target=="product")+40*pairs and
                    len(cells)-selected==(29 if target=="provider" else 0)+(40 if not pairs else 0),"SCR05 model scope arithmetic")
                results.append({"target":target,"platforms":ps,"modes":ms,"cells":len(cells),"selected":selected,
                    "notSelected":len(cells)-selected,"orderedCellSHA256":sha(canonical(cells)),"status":"PASS_DESIGN_MODEL_ONLY"})
    require(len(results)==20,"SCR05 scope model inventory")
    return results

def scr05_negative_checks(policy,files,ledger):
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR05 candidate accepted: "+name)
    def bad(name,mutation):
        q=copy.deepcopy(policy);mutation(q);reject(name,lambda:scr05_validate(q,files,ledger))
    bad("scr05-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr05-closure-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr05-source-omission",lambda q:q["sourceDispositions"].pop())
    bad("scr05-source-drift",lambda q:q["sourceDispositions"][0]["source"].update(excerpt="__unbound__"))
    bad("scr05-original-omission",lambda q:q["candidateReviews"].pop())
    bad("scr05-original-promotion",lambda q:q["candidateReviews"][0].update(independentReview="APPROVED"))
    bad("scr05-residual-unbound-case",lambda q:q["residualCandidates"][0]["caseIDs"].append("CDA-Z999"))
    bad("scr05-case-review-omission",lambda q:q["caseReviews"].pop())
    bad("scr05-case-promotion",lambda q:q["caseReviews"][0].update(actualEvidence="PASS"))
    bad("scr05-finding-omission",lambda q:q["findings"].pop())
    bad("scr05-owner-promotion",lambda q:q["findings"][0].update(decision="RATIFIED"))
    bad("scr05-static-source-drift",lambda q:q["staticCodeScope"][0].update(gitBlob="0"*40))
    altered=dict(files);altered[SCR04_POLICY]+=b" ";reject("scr05-scr04-policy-drift",lambda:scr05_validate(policy,altered,ledger))
    # Exercise actual projection predicates without relying on SHA pins alone.
    m=load(files[MANIFEST]);f=load(files[FAMILIES]);q=load(files[QUALIFICATION])
    catalogue=files[m["catalogue"]].decode("utf-8");ac=files["specification/review/AC-01-architecture-review.md"].decode("utf-8")
    def mutate_m(name,fn):
        v=copy.deepcopy(m);fn(v);reject(name,lambda:scr05_manifest_projection(v,catalogue))
    mutate_m("scr05-catalogue-expectation-drift",lambda v:v["cases"][0].update(expected="changed"))
    mutate_m("scr05-duplicate-case",lambda v:v["cases"].append(v["cases"][0]))
    mutate_m("scr05-retired-case-id",lambda v:v["retiredIDs"].pop())
    mutate_m("scr05-unbound-suite-pointer",lambda v:v["cases"][0]["relatedDesignSuites"].append("unknown"))
    mutate_m("scr05-wrong-scope",lambda v:v["cases"][0].update(suite="push"))
    mutate_m("scr05-invalid-primary-method",lambda v:v["cases"][0].update(evidenceRequired="design-model"))
    mutate_m("scr05-unbound-probe",lambda v:v["cases"][0].update(automatedProbe="unknown"))
    doc_ids={d["id"] for d in load(files[EDITION])["documents"]}
    vf=copy.deepcopy(f);vf["groups"][0]["caseIDs"].pop();reject("scr05-family-missing-case",lambda:scr05_family_projection(vf,m["cases"],ac,doc_ids))
    vf=copy.deepcopy(f);vf["groups"][0]["anchors"][0]="unknown-document";reject("scr05-family-unknown-root-anchor",lambda:scr05_family_projection(vf,m["cases"],ac,doc_ids))
    vf=copy.deepcopy(f);vf["groups"][0]["anchors"][0]="cda-0001--";reject("scr05-family-invalid-section-anchor",lambda:scr05_family_projection(vf,m["cases"],ac,doc_ids))
    vq=copy.deepcopy(q);vq["actualCaseResults"][0]["status"]="PASS";reject("scr05-status-product-promotion",lambda:scr05_status_projection(vq,m["cases"],m))
    vq=copy.deepcopy(q);vq["actualCaseResults"][0]["reason"]="";reject("scr05-status-missing-reason",lambda:scr05_status_projection(vq,m["cases"],m))
    op=load(files[MACHINE["openapi"][0]]);wire=load(files[MACHINE["wire"][0]])
    a=load(files[MACHINE["capabilities-core"][0]]);b=load(files[MACHINE["capabilities-push"][0]])
    def bad_op(name,fn):
        v=copy.deepcopy(op);fn(v);reject(name,lambda:scr05_discovery_projection(v,wire,a,b))
    bad_op("scr05-discovery-required-push",lambda v:v["components"]["schemas"]["Capabilities"]["required"].append("push"))
    bad_op("scr05-discovery-required-member-proof",lambda v:v["paths"]["/v1/capabilities"]["get"].update(security=[{"signature":[]}]))
    bad_op("scr05-discovery-cache-drift",lambda v:v["paths"]["/v1/capabilities"]["get"]["responses"]["200"]["headers"]["Cache-Control"]["schema"].update(const="public"))
    bad_op("scr05-discovery-profile-drift",lambda v:v["components"]["schemas"]["Capabilities"]["properties"]["formationProfiles"]["contains"].update(const="legacy"))
    return tests

def scr05_consolidation(policy,files,ledger,scr04,t5):
    rows,candidates,residual,cases,findings,projection,discovery=scr05_validate(policy,files,ledger)
    tests=scr05_negative_checks(policy,files,ledger)
    scope_model=scr05_scope_model(load(files[MANIFEST])["cases"])
    # Preserve the older metric of completed bounded author dispositions.
    # Projection reviews are a separate status, not semantic-case acceptance.
    old_reviewed={r["sourceUnitID"] for r in scr04["sourceDispositions"]}|{r["id"] for r in scr04["structuredDispositions"]}
    primary={r["sourceUnitID"] for r in rows if not r["supportingContractOutsideEditionInventory"]}
    author=old_reviewed|primary; projected={r["id"] for r in projection}
    units={u["id"] for u in ledger["sourceUnits"]+ledger["structuredUnits"]}
    require(len(old_reviewed)==99 and len(primary)==53 and len(author)==152 and len(projected)==2981 and
        author<=units and projected<=units and not author&projected,"SCR05 distinct progress measures")
    packages=[]
    for q in t5["workPackages"]:
        count=sum(i in author for i in q["unitIDs"]);proj=sum(i in projected for i in q["unitIDs"])
        remaining=q["count"]-count-proj
        packages.append({"id":q["id"],"kind":q["kind"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],
            "authorDispositionCount":count,"ruleCheckedProjectionCount":proj,"remainingWithoutEitherReview":remaining,
            "status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if count==q["count"] else
                "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not remaining and proj else "PARTIAL_OR_PENDING",
            "independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(units) and sum(q["authorDispositionCount"] for q in packages)==152 and
        sum(q["ruleCheckedProjectionCount"] for q in packages)==2981,"SCR05 progress conservation")
    summary={"status":"SCR05_BOUNDED_AUTHOR_AND_PROJECTION_REVIEW_OPEN","ownerRatifiedFindingsCumulative":8,
        "historicalObligationsPreserved":949,"publishedTextUnitsAuthorReviewedThisWave":53,"supportingEvidenceTextUnitsAuthorReviewed":17,
        "CFProfileTextUnitsReviewed":27,"originalCandidateReviews":76,"additionalReviewCandidates":len(residual),
        "priorResidualReviewCandidates":len(scr04["residualCandidates"]),"caseAdequacyReviews":len(cases),
        "relationReviews":len(policy["relations"]),"newOwnerReviewFindings":len(findings),
        "authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnits":len(projected),
        "projectionByInput":dict(Counter(r["input"] for r in projection)),
        "inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(units-author-projected),
        "inventoryUnits":len(units),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),
        "projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),
        "workPackagesAwaitingIndependentReview":len(packages),"scopeModelWitnesses":len(scope_model),
        "acceptedCanonicalSemanticCount":None,"sourceOrStructuredUnitsIndependentlyAccepted":0,"independentReviewsAccepted":0,
        "semanticClosure":False,"actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"sourceDispositions":rows,"candidateReviews":candidates,"residualCandidates":residual,
        "caseReviews":cases,"relations":policy["relations"],"findings":findings,"projectionDispositions":projection,
        "discoveryProjection":discovery,"scopeModelWitnesses":scope_model,"workPackageProgress":packages,
        "staticCodeScope":[{"path":p,"gitBlob":h,"sourceSHA256":sha(files[p]),"inspectionOnly":True} for p,h in SCR05_STATIC.items()],
        "gate":policy["gate"]}

SCR06_POLICY="protocol/conformance/traceability/scr06-dispositions.json"
SCR05_RATIFICATION="specification/review/cir-f03b4-q2-scr05/OWNER-RATIFICATION.json"
SCR06_BASE_COMMIT="ec888e75965745922799eaf65b9926b70b989fd6"
SCR06_BASE_TREE="439f9c5d76eb0d36d33665caed5761c17719198d"
SCR05_POLICY_PIN="42e57906312571c11d2a880e26f91533655e3341db560d5c7fcb2f36d94f5de6"
SCR06_PRIOR_QUAL="58cf008c609d969973ccc232db6e6a812379d28465170367fd131354dcab6aa8"
SCR06_PRIOR_GATES="465c8731e6b05d6b1a3353a0b842f0eac3de411e01e54af0461e8c138a6db7e3"
SCR06_EVID="protocol/conformance/review-evidence.md"
SCR06_TEXT={
    "RL":("cda-rl-001","specification/profiles/CDA-RL-001-resource-limits.md","f02a1a343839255dd8b56fb50f9547116ce83b0582efbf11f199d98126df2ed5"),
    "RT":("cda-rt-001","specification/profiles/CDA-RT-001-retention-and-local-ownership.md","829d5bf1f31240980559102544e0b81e59c8281d54a2d3cece2b4c34a933d956")}
SCR06_PROJECTION={"wireSHA256":"58b673e92a2eeb238b0383967f0bedd7245f96ce1a5ecce468d24becf6b1b383",
    "openapiSHA256":"46375637cfefa59b26f4e22767c43a4e1073e9988f6f36aa1104a587a5efd127",
    "schemas":["LogHead","LogMessage","AppendReceipt","MessagePage","CursorExpiredProblem"],
    "operations":["getCircleHead","appendMessage","fetchMessages"],"leafCount":445}

def reconstruct_scr05_view(files, record, policy):
    require(sha(files[SCR05_POLICY])==SCR05_POLICY_PIN and git_blob(files[SCR05_RATIFICATION])=="0542bc3ba406d5bb9e3f2d10d3c0cfb155a929c2" and
        record==load(files[SCR05_RATIFICATION]),"SCR06 predecessor decision/policy")
    require(record["ratifiedCommit"]==SCR06_BASE_COMMIT and record["ratifiedTree"]==SCR06_BASE_TREE and
        record["reviewPolicySHA256"]==SCR05_POLICY_PIN and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR06 owner scope")
    approved={f["id"]:f["proposedText"] for f in policy["findings"]}
    require(set(approved)=={"SCR-F011","SCR-F012"} and len(record["acceptedFindings"])==2 and
        {f["id"]:f["acceptedText"] for f in record["acceptedFindings"]}==approved,"SCR06 approved texts")
    edits=[
        {"findingID":"SCR-F011","oldText":"scope (core, client-mls, or push:platform:mode)","newText":"scope (core, client-mls, push:platform:mode, or push:not-selected)"},
        {"findingID":"SCR-F011","oldText":"Each required cell occurs exactly once in canonical order, including NOT_RUN and nonselected.","newText":approved["SCR-F011"]},
        {"findingID":"SCR-F011","oldText":"one explicit decision per applicable case (accepted or rejected), and a scope decision.","newText":"the exact required cell decisions (accepted or rejected) specified above, and a scope decision."},
        {"findingID":"SCR-F012","oldText":"A verifier reads regular files and verifies exact byte count and hash; total archive content limit 64 MiB, each artifact <=8 MiB, max 2048 artifacts, statement <=2 MiB. The caller must handle unpacking safely, not trust arbitrary archive extraction.","newText":approved["SCR-F012"]}]
    m=record["migration"];current=files[SCR06_EVID]
    require(m=={"path":SCR06_EVID,"oldSHA256":SCR05_TEXT["EVID"][2],"newGitBlob":"3aa0f5a03e58b1372893807a9bc888802e74694a","edits":edits} and
        git_blob(current)==m["newGitBlob"],"SCR06 exact migration")
    old=current
    for e in reversed(edits):
        a,b=e["oldText"].encode("utf-8"),e["newText"].encode("utf-8")
        require(old.count(b)==1 and b"\n" not in a+b,"SCR06 exact replacement span");old=old.replace(b,a)
    require(sha(old)==m["oldSHA256"],"SCR06 old evidence digest")
    forward=old
    for e in edits:
        a,b=e["oldText"].encode("utf-8"),e["newText"].encode("utf-8")
        require(forward.count(a)==1,"SCR06 old edit span");forward=forward.replace(a,b)
    require(forward==current,"SCR06 evidence forward conservation")
    prior=dict(files);prior[SCR06_EVID]=old
    q=load(files[QUALIFICATION]);new=q.pop("q2scr06")
    require(new=={"status":"BOUNDED_RESOURCE_RETENTION_REVIEW_CANDIDATE","inputCommit":SCR06_BASE_COMMIT,"inputTree":SCR06_BASE_TREE,
        "review":"protocol/conformance/traceability/SCR06-REVIEW.md","policy":SCR06_POLICY,"ownerRatification":SCR05_RATIFICATION,
        "ratifiedFindings":["SCR-F011","SCR-F012"],"ratifiedClarificationsCumulative":10,
        "profileTextUnitsReviewed":74,"originalCandidateReviews":141,"additionalReviewCandidates":24,
        "caseAdequacyReviews":23,"relationReviews":12,"projectionLeafUnits":445,"newOwnerReviewFindings":["SCR-F013"],
        "semanticClosure":False,"independentReviewComplete":False,"actualCaseStatus":"NOT_RUN","ACF014":"OPEN",
        "normativeFreeze":False,"certification":"NONE"},"SCR06 status scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q)
    require(sha(prior[QUALIFICATION])==SCR06_PRIOR_QUAL,"SCR06 predecessor status bytes")
    gp="specification/REVIEW-GATES.md";marker=b"\n## Q2-SCR-05 owner ratification and SCR-06 resource/retention review\n"
    require(files[gp].count(marker)==1,"SCR06 gates append boundary")
    prior[gp]=files[gp].split(marker)[0]
    require(sha(prior[gp])==SCR06_PRIOR_GATES,"SCR06 predecessor gates bytes")
    return prior

def scr06_resource_projection(files):
    rl=files[SCR06_TEXT["RL"][1]].decode("utf-8")
    limits={}
    for line in rl.splitlines():
        m=re.fullmatch(r"\| ([A-Za-z][A-Za-z0-9]*) \| ([0-9]+) \| .+ \|",line)
        if m:
            require(m[1] not in limits,"SCR06 duplicate limit");limits[m[1]]=int(m[2])
    expected={"maxMembers":8,"maxMessageBytes":65536,"maxControlBodyBytes":16384,"maxRequestTargetBytes":4096,
        "maxRequestHeaderBytes":16384,"maxPageSize":100,"maxPagePayloadBytes":524288,"maxRetainedMessages":10000,
        "maxRetainedPayloadBytes":16777216,"dataRequestsPerMemberPerMinute":60,"controlRequestsPerMemberPerMinute":12,
        "newAppendsPerMemberPerDay":120,"maxLifetimeKeysPerMember":64,"maxPushSubscriptionsPerMember":1,
        "maxPushTokenBytes":4096,"pendingFormationSeconds":86400,"minimumRetentionSeconds":7776000}
    require(limits==expected,"SCR06 exact RL table")
    op=load(files[MACHINE["openapi"][0]]);wire=load(files[MACHINE["wire"][0]])
    schemas=op["components"]["schemas"];cap=schemas["Capabilities"]["properties"]
    require({k:v["const"] for k,v in cap["limits"]["properties"].items()}==limits,"SCR06 resource schema")
    ret={"policy":"time-based","minimumSeconds":7776000,"maximumSeconds":7776000,"firstAdmissionSeconds":86400,"maximumFutureIssuedSeconds":60}
    require({k:v["const"] for k,v in cap["retention"]["properties"].items()}==ret,"SCR06 retention schema")
    for k in ("capabilities-core","capabilities-push"):
        f=load(files[MACHINE[k][0]])
        require(f["limits"]==limits and f["retention"]==ret,"SCR06 fixture limits")
    numeric={"sequenceMax":"18446744073709551614","floorCursorMax":"18446744073709551615","maxUTCSecond":253402300799,
        "maxPageResponseBytes":1048576,"maxOtherResponseBytes":16384,"maxResponseHeaderBytes":16384,
        "maxJSONDepth":16,"maxObjectMembers":128,"maxArrayItems":128}
    require(all(type(wire[k]) is type(v) and wire[k]==v for k,v in numeric.items()) and
        wire["edition"]=="0.1.0-draft.19" and wire["schemaVersion"]==1 and
        wire["requiredCoreFeatures"]==load(files[MACHINE["capabilities-core"][0]])["supportedCoreFeatures"],"SCR06 wire domains")
    nonneg={"type":"string","pattern":"^(0|[1-9][0-9]*)$","maxLength":20}
    positive={"type":"string","pattern":"^[1-9][0-9]*$","maxLength":20}
    def closed(name,fields,optional=()):
        p=schemas[name]
        require(p["type"]=="object" and p["additionalProperties"] is False and set(p["properties"])==set(fields)|set(optional) and
            set(p["required"])==set(fields),"SCR06 closed schema "+name)
        return p["properties"]
    h=closed("LogHead",["state","head","retentionFloor","minimumRetentionSeconds"],["closedAt"])
    page=closed("MessagePage",["messages","nextCursor","headAtRead","retentionFloorAtRead","hasMore","stateAtRead"],["closedAt"])
    msg=closed("LogMessage",["messageID","senderMemberID","sequence","storedAt","payload"])
    receipt=closed("AppendReceipt",["messageID","sequence","payloadDigest","storedAt"])
    for p,state,head,floor in ((h,"state","head","retentionFloor"),(page,"stateAtRead","headAtRead","retentionFloorAtRead")):
        require(p[state]=={"enum":["active","closed"]} and p[head]==nonneg and p[floor]==positive and
            {k:p["closedAt"][k] for k in ("type","minimum","maximum")}=={"type":"integer","minimum":0,"maximum":numeric["maxUTCSecond"]},"SCR06 snapshot scalar fields")
        name="LogHead" if state=="state" else "MessagePage"
        require(schemas[name]["allOf"]==[{"if":{"properties":{state:{"const":"closed"}},"required":[state]},
            "then":{"required":["closedAt"]},"else":{"not":{"required":["closedAt"]}}}],"SCR06 exact closedAt presence")
    require(h["minimumRetentionSeconds"]=={"const":limits["minimumRetentionSeconds"]} and page["nextCursor"]==nonneg and page["hasMore"]=={"type":"boolean"} and
        page["messages"]["type"]=="array" and page["messages"]["maxItems"]==limits["maxPageSize"] and
        page["messages"]["items"]=={"$ref":"#/components/schemas/LogMessage"},"SCR06 page projection")
    mid={"type":"string","pattern":r"^m1\.(0|[1-9][0-9]{0,11})\.[A-Za-z0-9_-]{21}[AQgw]$","maxLength":38}
    for p in (msg,receipt):
        require({k:v for k,v in p["messageID"].items() if k!="description"}==mid and p["sequence"]==positive and
            {k:v for k,v in p["storedAt"].items() if k!="description"}=={"type":"string","format":"date-time",
            "pattern":"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$","minLength":20,"maxLength":20},
            "SCR06 record identity/time shape")
    require(msg["senderMemberID"]=={"type":"string","pattern":"^[A-Za-z0-9_-]{21}[AQgw]$","minLength":22,"maxLength":22} and
        {k:v for k,v in msg["payload"].items() if k!="description"}=={"type":"string","contentEncoding":"base64url",
        "minLength":2,"maxLength":(4*limits["maxMessageBytes"]+2)//3,"pattern":"^[A-Za-z0-9_-]+$"},"SCR06 exact message encoding projection")
    d=receipt["payloadDigest"]
    require(d=={"type":"object","required":["algorithm","value"],"properties":{"algorithm":{"const":"sha-256"},
        "value":{"type":"string","contentEncoding":"base64url","pattern":"^[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$","minLength":43,"maxLength":43}},
        "additionalProperties":False},"SCR06 digest projection")
    cursor_fields={"requestedCursor":nonneg,"retentionFloor":positive,"head":nonneg}
    require(schemas["CursorExpiredProblem"]["allOf"]==[{"$ref":"#/components/schemas/Problem"},
        {"type":"object","required":["requestedCursor","retentionFloor","head"],"properties":{"code":{"const":"cda.cursor_expired"},**cursor_fields}}],
        "SCR06 gap problem projection")
    prob=schemas["Problem"]
    require(prob["additionalProperties"] is False and prob["allOf"]==[{"if":{"properties":{"code":{"const":"cda.cursor_expired"}},"required":["code"]},
        "then":{"required":["requestedCursor","retentionFloor","head"]},"else":{"not":{"anyOf":[{"required":[k]} for k in cursor_fields]}}}],
        "SCR06 gap fields conditional")
    selected={x["id"]:x for x in wire["operations"] if x["id"] in SCR06_PROJECTION["operations"]}
    require(set(selected)==set(SCR06_PROJECTION["operations"]),"SCR06 operation selection")
    expected_responses={
        "getCircleHead":{"200","400","401","403","404","414","429","431","503"},
        "fetchMessages":{"200","400","401","403","404","410","414","429","431","503"},
        "appendMessage":{"200","201","400","401","403","404","409","410","413","414","415","429","431","503"}}
    for name,w in selected.items():
        get=op["paths"][w["path"]][w["method"].lower()]
        require(get["operationId"]==name and set(get["responses"])==set(w["responses"])==expected_responses[name],
            "SCR06 operation/status matrix")
        params={p["name"]:p for p in get["parameters"] if "name" in p}
        require(params["Cache-Control"]["required"] is True and params["Cache-Control"]["schema"]=={"type":"string","const":"no-store, no-cache"},
            "SCR06 request cache bypass")
        if name=="appendMessage":
            require(w["request"]=={"media":"application/octet-stream","schema":"opaque-bytes"} and
                get["requestBody"]["required"] is True and set(get["requestBody"]["content"])=={"application/octet-stream"} and
                get["requestBody"]["content"]["application/octet-stream"]["schema"]["format"]=="binary" and
                params["atHead"]["required"] is True and params["atHead"]["schema"]==nonneg and
                {k:v for k,v in params["CDA-Message-ID"]["schema"].items() if k!="description"}==mid and params["CDA-Message-ID"]["required"] is True,
                "SCR06 Append query and raw body projection")
            require(w["responses"]["409"]["codes"]==["cda.message_id_conflict","cda.head_changed"] and
                w["responses"]["410"]["codes"]==["cda.message_id_expired","cda.circle_closed"] and
                w["responses"]["429"]["codes"]==["cda.rate_limited","cda.circle_capacity"],"SCR06 Append errors")
        else:
            require(w["request"]=={"media":None,"schema":None} and "requestBody" not in get,"SCR06 bodyless operation")
            if name=="fetchMessages":
                require(params["after"]["required"] is True and params["after"]["schema"]==nonneg and
                    params["limit"]["required"] is False and params["limit"]["schema"]=={"type":"string","pattern":"^[1-9][0-9]*$","default":"100","maxLength":4096} and
                    w["responses"]["410"]["codes"]==["cda.cursor_expired"] and w["responses"]["400"]["codes"]==["cda.invalid_request","cda.cursor_ahead"],
                    "SCR06 Fetch query/gap errors")
        for status,r in get["responses"].items():
            if "$ref" in r:r=op["components"]["responses"][r["$ref"].rsplit("/",1)[1]]
            v=w["responses"][status]
            require(set(r["content"])=={v["media"]} and r["content"][v["media"]]["schema"]=={"$ref":"#/components/schemas/"+v["schema"]} and
                r["headers"]["Cache-Control"]=={"required":True,"schema":{"type":"string","const":"no-store"}},"SCR06 response media/schema/cache")
            if status=="429":
                require(r["headers"]["Retry-After"]["required"] is True,"SCR06 mandatory 429 delay")
    return {"limits":limits,"retention":ret,"wireDomains":numeric,"operationCount":len(selected),
        "status":"STATIC_PROJECTION_ONLY","residuals":["Exact integer range, actual streamed octets, logical retention and semantic page fields require actual parser/runtime witnesses.",
        "Physical storage capacity and current-cut authority are not established by logical envelope or schema checks.",
        "F013 simultaneous known fail-closed condition/normal quota precedence is a proposed clarification."]}

def scr06_models(limits):
    # Independent synthetic arithmetic and branch witnesses, not actual storage or wire execution.
    rows=[]
    def check(name,actual,expected):
        require(actual==expected,"SCR06 model witness "+name)
        rows.append({"id":name,"actual":actual,"expected":expected,"status":"PASS_DESIGN_MODEL_ONLY"})
    R=limits["minimumRetentionSeconds"]; maxseq=(1<<64)-2; maxutc=253402300799
    check("keys-envelope",limits["maxMembers"]*limits["maxLifetimeKeysPerMember"],512)
    check("subscription-envelope",limits["maxMembers"]*limits["maxPushSubscriptionsPerMember"],8)
    check("daily-envelope",limits["maxMembers"]*limits["newAppendsPerMemberPerDay"],960)
    check("nonce-overlapping-buckets",max(n//60-(n-300)//60+1 for n in range(300,360)),6)
    check("nonce-envelope",8*(60+12)*6,3456)
    check("token-envelope",1+32+12+2+4096+16,4159)
    check("max-raw-payload-encoded", (4*65536+2)//3,87382)
    check("fixed-retention",R,90*86400)
    check("nonresurrection-margin", R-(86400+60),7689540)
    for d,w in [(-1,True),(0,False),(1,False)]:check("expiry-"+str(d),100+R+d<100+R,w)
    for d,w in [(-1,True),(0,False),(1,False)]:check("receipt-"+str(d),100+86400+d<100+86400,w)
    for d,w in [(299,True),(300,True),(301,False)]:check("terminal-proof-"+str(d),d<=300,w)
    for d,w in [(599,True),(600,True),(601,False)]:check("terminal-nonce-"+str(d),d<=600,w)
    for now,w in [(maxutc-R,True),(maxutc-R+1,False)]:check("deadline-representability-"+str(now),now+R<=maxutc,w)
    def fresh(now,issued):return issued<=now+60 and now<issued+86400
    for name,issued,w in [("future-60",100000+60,True),("future-61",100000+61,False),
        ("age-86399",100000-86399,True),("age-86400",100000-86400,False)]:
        check("id-"+name,fresh(100000,issued),w)
    # The latest accepted issuedAt is acceptance+60. At expiry every such ID is stale.
    check("purged-max-future-id",fresh(100000+R,100060),False)
    def cursor(after,head,floor):
        if after>head:return "AHEAD"
        if after+1<floor:return "EXPIRED"
        if after==head:return "EMPTY"
        return "READ"
    for name,a,h,f,w in [("reserved-floor-ahead",maxseq+1,maxseq,maxseq+1,"AHEAD"),
        ("max-empty",maxseq,maxseq,maxseq+1,"EMPTY"),("never-written",0,0,1,"EMPTY"),
        ("floor-minus-one",8,10,9,"READ"),("gap",7,10,9,"EXPIRED")]:check("cursor-"+name,cursor(a,h,f),w)
    def page(sizes,limit):
        n=b=0
        for size in sizes[:min(limit,100)]:
            if b+size>524288:break
            n+=1;b+=size
        return [n,b]
    check("page-bound",page([65536]*8+[1],100),[8,524288])
    check("page-no-skip",page([65536]*7+[65535,2,1],100),[8,524287])
    check("page-row-cap",page([1]*101,101),[100,100])
    check("page-first-valid-max",page([65536],1),[1,65536])
    for n,w in [(59,True),(60,False)]:check("data-before-admit-"+str(n),n<60,w)
    for n,w in [(11,True),(12,False)]:check("control-before-admit-"+str(n),n<12,w)
    for n,w in [(119,True),(120,False)]:check("daily-before-commit-"+str(n),n<120,w)
    for n,w in [(9999,True),(10000,False)]:check("row-cap-"+str(n),n+1<=10000,w)
    check("byte-cap-exact",16777215+1<=16777216,True)
    check("byte-cap-over",16777215+2<=16777216,False)
    for t,w in [(0,60),(59,1),(60,60)]:check("minute-delay-"+str(t),60-t%60,w)
    for t,w in [(0,86400),(86399,1),(86400,86400)]:check("day-delay-"+str(t),86400-t%86400,w)
    def capacity_delay(now,prefix,rows_needed,bytes_needed):
        rows=octets=0
        for expiry,size in prefix:
            rows+=1;octets+=size
            if rows>=rows_needed and octets>=bytes_needed:return expiry-now
        return None
    check("sufficient-prefix-both",capacity_delay(100,[(105,1),(107,65536)],1,2),7)
    check("same-expiry-prefix",capacity_delay(100,[(105,1),(105,2)],2,3),5)
    check("combined-delays",max(86400-86395,7),7)
    def append(closed,retained,exact,fresh_id,head,predecessor,daily,capacity):
        if closed:return "CLOSED"
        if retained:return "RETRY" if exact else "ID_CONFLICT"
        if not fresh_id:return "ID_EXPIRED"
        if predecessor<head:return "HEAD_CHANGED"
        if predecessor>head:return "AHEAD"
        if head==maxseq:return "UNAVAILABLE"
        if not capacity:return "CAPACITY"
        if not daily:return "RATE"
        return "NEW"
    for name,args,w in [
        ("max-retained",(False,True,True,False,maxseq,1,False,False),"RETRY"),
        ("max-new",(False,False,False,True,maxseq,maxseq,False,False),"UNAVAILABLE"),
        ("max-stale-predecessor",(False,False,False,True,maxseq,maxseq-1,False,False),"HEAD_CHANGED"),
        ("max-expired-absent",(False,False,False,False,maxseq,maxseq,False,False),"ID_EXPIRED"),
        ("closed-retry",(True,True,True,True,maxseq,1,True,True),"CLOSED"),
        ("quota-both",(False,False,False,True,1,1,False,False),"CAPACITY"),
        ("daily-only",(False,False,False,True,1,1,False,True),"RATE"),
        ("eligible-new",(False,False,False,True,1,1,True,True),"NEW")]:
        check("append-"+name,append(*args),w)
    return rows

def scr06_validate(policy,files,ledger,scr05,scr04):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-06" and
        policy["status"]=="BOUNDED_RESOURCE_RETENTION_REVIEW_CANDIDATE" and policy["baseline"]=={
            "commit":SCR06_BASE_COMMIT,"tree":SCR06_BASE_TREE,"scr05PolicySHA256":SCR05_POLICY_PIN,
            "priorQualificationSHA256":SCR06_PRIOR_QUAL,"priorReviewGatesSHA256":SCR06_PRIOR_GATES},"SCR06 policy identity")
    require(policy["gate"]=={"semanticClosure":False,"independentReviewComplete":False,"actualCaseStatus":"NOT_RUN",
        "ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"},"SCR06 gate promotion")
    require(policy["sourcePins"]=={k:v[2] for k,v in SCR06_TEXT.items()} and all(sha(files[p])==h for _,p,h in SCR06_TEXT.values()),
        "SCR06 exact profile pins")
    require(policy["projection"]==SCR06_PROJECTION and sha(files[MACHINE["wire"][0]])==SCR06_PROJECTION["wireSHA256"] and
        sha(files[MACHINE["openapi"][0]])==SCR06_PROJECTION["openapiSHA256"],"SCR06 projection source pins")
    projection_summary=scr06_resource_projection(files)
    area={v[0]:k for k,v in SCR06_TEXT.items()}
    us=[u for u in ledger["sourceUnits"] if u["document"] in area]
    byline={(area[u["document"]],u["line"]):u for u in us}
    require(Counter(area[u["document"]] for u in us)=={"RL":51,"RT":23} and len(byline)==74,"SCR06 profile line inventory")
    originals={o["id"]:o for o in ledger["obligations"]}
    bindings={b["obligationID"]:b for b in ledger["currentBindings"]}
    unit_ids={u["id"] for u in us}; scoped={i for i,b in bindings.items() if b["currentSource"]["sourceUnitID"] in unit_ids}
    require(len(scoped)==141 and len(policy["candidateReviews"])==141 and {r["id"] for r in policy["candidateReviews"]}==scoped,"SCR06 candidate scope")
    case_index={c["id"]:c for c in ledger["caseIndex"]}
    def pending(r):require(r["independentReview"]=="PENDING" and r.get("actualEvidence","NOT_RUN")=="NOT_RUN","SCR06 evidence promotion")
    def links(r):
        ids=r["caseIDs"];require(len(ids)==len(set(ids)) and set(ids)<=set(case_index),"SCR06 case reference")
    candidates=[]
    for r in policy["candidateReviews"]:
        pending(r);b=bindings[r["id"]]["currentSource"];u=byline[(r["area"],r["line"])]
        require(b["sourceUnitID"]==u["id"] and r["sourceQuote"]==originals[r["id"]]["source"]["quote"] and
            r["reviewedRequirement"]==originals[r["id"]]["requirement"] and r["rationale"].strip() and
            r["disposition"] in {"RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","REFINE_OR_QUALIFY_PARAPHRASE"},"SCR06 candidate review")
        candidates.append({**r,"currentSource":b})
    residual=[]
    existing_ids=set(originals)|{r["id"] for r in scr04["residualCandidates"]+scr05["residualCandidates"]}
    require([r["id"] for r in policy["residualCandidates"]]==[f"CDA-OBL-SCRSIX-{i:03}" for i in range(1,25)],"SCR06 residual inventory")
    for r in policy["residualCandidates"]:
        pending(r);links(r);u=byline[(r["area"],r["line"])]
        require(r["id"] not in existing_ids and r["source"]["path"]==u["path"] and
            r["source"]["excerpt"] in u["text"] and r["actor"] in {"provider","client","operator","application","conformance-assessor"} and
            all(r[k].strip() for k in ("condition","requirement","remaining")) and
            r["coverage"]==("CANDIDATE_PARTIAL" if r["caseIDs"] else "NO_EXPLICIT_CASE_IDENTIFIED"),"SCR06 residual binding")
        src=scr01_refs([r["source"]],files)[0];require(src["line"]==r["line"],"SCR06 residual line")
        residual.append({**r,"source":src,"sourceUnitID":u["id"]})
    rows=[]
    require(len(policy["sourceDispositions"])==74 and {(r["area"],r["line"]) for r in policy["sourceDispositions"]}==set(byline),"SCR06 source conservation")
    for r in policy["sourceDispositions"]:
        pending(r);u=byline[(r["area"],r["line"])]
        require(r["source"]=={"path":u["path"],"excerpt":u["text"]} and r["rationale"].strip() and
            r["disposition"] in {"CONTEXT_OR_METADATA","AUTHOR_REVIEWED_CONTRACT_CANDIDATE"},"SCR06 line disposition")
        orig=sorted(i for i in scoped if bindings[i]["currentSource"]["sourceUnitID"]==u["id"])
        extra=[x["id"] for x in residual if x["sourceUnitID"]==u["id"]]
        rows.append({**r,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],
            "byteStart":u["byteStart"],"byteEndExclusive":u["byteEndExclusive"],"originalIDs":orig,"residualIDs":extra,
            "dispositionAcceptance":"PENDING_INDEPENDENT_REVIEW"})
    require(Counter(i for r in rows for i in r["originalIDs"])==Counter(scoped) and
        Counter(i for r in rows for i in r["residualIDs"])==Counter(r["id"] for r in residual),"SCR06 row/obligation conservation")
    reviews=[]
    require([r["caseID"] for r in policy["caseReviews"]]==[f"CDA-Q{i:03}" for i in range(1,13)]+[f"CDA-R{i:03}" for i in range(1,12)],"SCR06 case review scope")
    for r in policy["caseReviews"]:
        pending(r);c=case_index[r["caseID"]]
        require(r["disposition"]=="PARTIAL_SCOPE" and r["rationale"].strip() and r["remaining"].strip(),"SCR06 case review")
        reviews.append({**r,"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],
            "additionalCandidateIDs":[o["id"] for o in residual if r["caseID"] in o["caseIDs"]]})
    require([r["id"] for r in policy["relations"]]==[f"SCR06-REL-{i:02}" for i in range(1,13)],"SCR06 relation inventory")
    for r in policy["relations"]:
        pending(r);require(r["from"]!=r["to"] and {r["from"],r["to"]}<=existing_ids and r["rationale"].strip() and
            r["kind"] in {"MAPPING_CORRECTION","SHARED_NUCLEUS_ONLY","COMPLEMENT","SPECIALIZATION","DISTINCT_BRANCHES","DISTINCT_EVENTS"},"SCR06 relation")
    require([r["id"] for r in policy["findings"]]==["SCR-F013"],"SCR06 finding inventory")
    findings=[]
    for r in policy["findings"]:
        pending(r);links(r);require(r["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and r["finding"].strip() and
            r["proposedText"].strip() and len(r["sourceRefs"])>=4 and len(r["witnesses"])>=3,"SCR06 finding scope")
        findings.append({**r,"sourceRefs":scr01_refs(r["sourceRefs"],files)})
    w=load(files[MACHINE["wire"][0]]);op=load(files[MACHINE["openapi"][0]])
    indexes={i for i,x in enumerate(w["operations"]) if x["id"] in SCR06_PROJECTION["operations"]}
    paths={pointer_escape(x["path"]) for x in w["operations"] if x["id"] in SCR06_PROJECTION["operations"]}
    def selected(k,p):
        parts=p.split("/")
        if k=="wire":return not p.startswith("/operations/") or int(parts[2]) in indexes
        return k=="openapi" and ((p.startswith("/components/schemas/") and parts[3] in SCR06_PROJECTION["schemas"]) or
            (p.startswith("/paths/") and parts[2] in paths))
    vals={"wire":dict(leaves(w)),"openapi":dict(leaves(op))}
    projection=[]
    for u in ledger["structuredUnits"]:
        k,ptr=u["input"],u["jsonPointer"]
        if not selected(k,ptr):continue
        require(ptr in vals[k] and canonical(vals[k][ptr])==canonical(u["value"]) and u["valueSHA256"]==sha(canonical(vals[k][ptr])) and
            u["sourceSHA256"]==sha(files[u["path"]]),"SCR06 value binding")
        if k=="wire":rule="Exact domain/edition/feature and selected operation wire projection; behavioral precedence remains separate."
        elif ptr.startswith("/paths/"):rule="Pinned operation/query/body/status/media/cache projection; descriptive text and actual semantics need contract/runtime review."
        else:rule="Closed record/snapshot schema and lexical/scalar projections; cross-field, exact byte, timestamp and transaction semantics remain open."
        projection.append({"id":u["id"],"input":k,"path":u["path"],"pointer":ptr,"valueSHA256":u["valueSHA256"],
            "sourceSHA256":u["sourceSHA256"],"rule":rule,"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION",
            "semanticAdequacyAccepted":False,"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(r["input"] for r in projection)=={"openapi":294,"wire":151} and len({r["id"] for r in projection})==445,"SCR06 projection inventory")
    for k,v in vals.items():require({r["pointer"] for r in projection if r["input"]==k}=={p for p in v if selected(k,p)},"SCR06 projection completeness")
    return rows,candidates,residual,reviews,findings,projection,projection_summary

def scr06_consolidation(policy,files,ledger,scr05,scr04,t5,record,prior_policy,prior_files):
    rows,candidates,residual,cases,findings,projection,ps=scr06_validate(policy,files,ledger,scr05,scr04)
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR06 input accepted: "+name)
    def bad(name,mutation):
        q=copy.deepcopy(policy);mutation(q);reject(name,lambda:scr06_validate(q,files,ledger,scr05,scr04))
    bad("scr06-baseline-drift",lambda q:q["baseline"].update(tree="0"*40))
    bad("scr06-closure-promotion",lambda q:q["gate"].update(semanticClosure=True))
    bad("scr06-source-omission",lambda q:q["sourceDispositions"].pop())
    bad("scr06-source-drift",lambda q:q["sourceDispositions"][0]["source"].update(excerpt="__unbound__"))
    bad("scr06-candidate-omission",lambda q:q["candidateReviews"].pop())
    bad("scr06-candidate-promotion",lambda q:q["candidateReviews"][0].update(independentReview="APPROVED"))
    bad("scr06-residual-case-drift",lambda q:q["residualCandidates"][0]["caseIDs"].append("CDA-Z999"))
    bad("scr06-case-omission",lambda q:q["caseReviews"].pop())
    bad("scr06-case-promotion",lambda q:q["caseReviews"][0].update(actualEvidence="PASS"))
    bad("scr06-relation-drift",lambda q:q["relations"][0].update(to="CDA-OBL-UNKNOWN-999"))
    bad("scr06-finding-promotion",lambda q:q["findings"][0].update(decision="RATIFIED"))
    bad("scr06-projection-scope-drift",lambda q:q["projection"]["schemas"].pop())
    f=dict(files);f[SCR06_EVID]+=b" ";reject("scr06-unapproved-evidence-edit",lambda:reconstruct_scr05_view(f,record,prior_policy))
    f=dict(files);f[SCR05_POLICY]+=b" ";reject("scr06-prior-policy-drift",lambda:reconstruct_scr05_view(f,record,prior_policy))
    f=dict(files);f[SCR05_RATIFICATION]+=b" ";reject("scr06-owner-record-drift",lambda:reconstruct_scr05_view(f,record,prior_policy))
    # Exercise numerical and schema predicates independent of source hash checks.
    def mutate_projection(name,path,fn):
        f=dict(files);q=load(f[path]);fn(q);f[path]=canonical_owner_bytes(q);reject(name,lambda:scr06_resource_projection(f))
    path=MACHINE["openapi"][0]
    mutate_projection("scr06-row-limit-drift",path,lambda q:q["components"]["schemas"]["MessagePage"]["properties"]["messages"].update(maxItems=101))
    mutate_projection("scr06-head-floor-shape-drift",path,lambda q:q["components"]["schemas"]["LogHead"]["properties"]["retentionFloor"].update(maxLength=19))
    mutate_projection("scr06-raw-payload-bound-drift",path,lambda q:q["components"]["schemas"]["LogMessage"]["properties"]["payload"].update(maxLength=87383))
    mutate_projection("scr06-closedAt-condition-drift",path,lambda q:q["components"]["schemas"]["LogHead"]["allOf"].clear())
    mutate_projection("scr06-retention-constant-drift",path,lambda q:q["components"]["schemas"]["LogHead"]["properties"]["minimumRetentionSeconds"].update(const=1))
    mutate_projection("scr06-wire-max-sequence-drift",MACHINE["wire"][0],lambda q:q.update(sequenceMax="18446744073709551615"))
    mutate_projection("scr06-fetch-limit-drift",path,lambda q:next(p for p in q["paths"]["/v1/circles/{circleID}/messages"]["get"]["parameters"] if p.get("name")=="limit")["schema"].update(default="99"))
    mutate_projection("scr06-fixture-limit-drift",MACHINE["capabilities-core"][0],lambda q:q["limits"].update(maxMembers=9))
    model=scr06_models(ps["limits"])
    # Preserve the exact old supplementary evidence review; bind its current
    # source lines separately. The approved text doesn't change the 949 main ledger candidates.
    doc={"id":SCR05_TEXT["EVID"][0],"path":SCR06_EVID,"scope":"conformance"}
    oldunits,_=inventory([doc],prior_files);newunits,_=inventory([doc],files)
    old_by_line={u["line"]:u for u in oldunits};new_by_line={u["line"]:u for u in newunits}
    require(len(oldunits)==len(newunits)==17 and set(old_by_line)==set(new_by_line),"SCR06 evidence line conservation")
    evidence_bindings=[]
    for line,u in old_by_line.items():
        v=new_by_line[line];r=next(r for r in scr05["sourceDispositions"] if r["area"]=="EVID" and r["line"]==line)
        require(r["sourceUnitID"]==u["id"],"SCR06 old evidence binding")
        evidence_bindings.append({"line":line,"historicalSource":u,"currentSource":v,
            "disposition":"OWNER_RATIFIED_LINE_REPLACEMENT" if line in {14,16} else "REBOUND_UNCHANGED_LINE",
            "priorReviewDisposition":r["disposition"],"independentReview":"PENDING"})
    require({b["line"] for b in evidence_bindings if b["historicalSource"]["text"]!=b["currentSource"]["text"]}=={14,16},"SCR06 changed evidence line scope")
    current_spans=scr01_refs([{"path":SCR06_EVID,"excerpt":f["acceptedText"]} for f in record["acceptedFindings"]],files)
    # Rebind prior structural review units by pointer and unchanged value. Only
    # current qualification file hash changes; no previous projection counts twice.
    curr={u["id"]:u for u in ledger["sourceUnits"]+ledger["structuredUnits"]}
    prior_author={r["sourceUnitID"] for r in scr04["sourceDispositions"]}|{r["id"] for r in scr04["structuredDispositions"]}|{
        r["sourceUnitID"] for r in scr05["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}
    prior_proj=[]
    for r in scr05["projectionDispositions"]:
        u=curr[r["id"]]
        require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR06 prior projection value drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],
            "historicalSourceSHA256":r["sourceSHA256"],"currentSourceSHA256":u["sourceSHA256"],"disposition":r["disposition"],
            "independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    author=prior_author|{r["sourceUnitID"] for r in rows};projected={r["id"] for r in prior_proj+projection}
    require(len(prior_author)==152 and len(author)==226 and len(prior_proj)==2981 and len(projected)==3426 and
        not author&projected and author|projected<=set(curr),"SCR06 progress distinct review types")
    packages=[]
    for q in t5["workPackages"]:
        count=sum(i in author for i in q["unitIDs"]);proj=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-count-proj
        packages.append({"id":q["id"],"kind":q["kind"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],
            "authorDispositionCount":count,"ruleCheckedProjectionCount":proj,"remainingWithoutEitherReview":rem,
            "status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if count==q["count"] else
            "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and proj else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(curr) and sum(q["authorDispositionCount"] for q in packages)==226 and
        sum(q["ruleCheckedProjectionCount"] for q in packages)==3426,"SCR06 package conservation")
    summary={"status":"SCR06_BOUNDED_RESOURCE_RETENTION_REVIEW_OPEN","ownerRatifiedFindingsCumulative":10,
        "ownerRatifiedFindingsThisWave":2,"profileTextUnitsReviewed":len(rows),"originalCandidateReviews":len(candidates),
        "additionalReviewCandidates":len(residual),"caseAdequacyReviews":len(cases),"relationReviews":len(policy["relations"]),
        "newOwnerReviewFindings":len(findings),"projectionLeafUnitsThisWave":len(projection),"projectionByInput":dict(Counter(r["input"] for r in projection)),
        "modelWitnesses":len(model),"modelWitnessStatus":"DESIGN_ONLY","authorDispositionUnitsCumulative":len(author),
        "ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),
        "inventoryUnitsWithoutEitherReview":len(curr)-len(author|projected),"inventoryUnits":len(curr),
        "authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),
        "projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),
        "workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,
        "independentReviewsAccepted":0,"semanticClosure":False,"actualCaseNOT_RUN":236,"AC-F014":"OPEN","normativeFreeze":False,"certification":"NONE",
        "negativeChecks":{"passed":len(tests),"names":tests}}
    return {"summary":summary,"ownerRatification":record,"ratifiedCurrentSpans":current_spans,
        "supplementalEvidenceBindings":evidence_bindings,"sourceDispositions":rows,"candidateReviews":candidates,
        "residualCandidates":residual,"caseReviews":cases,"relations":policy["relations"],"findings":findings,
        "projectionDispositions":projection,"resourceProjection":ps,"priorProjectionBindings":prior_proj,
        "designModelWitnesses":model,"workPackageProgress":packages,"gate":policy["gate"]}

def build_scr06(e, evidence_hash, files):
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
    ratification=load(files[SCR01_RATIFICATION])
    scr01_policy=load(files[SCR01_POLICY])
    scr02_policy=load(files[SCR02_POLICY])
    scr02_ratification=load(files[SCR02_RATIFICATION])
    scr03_policy=load(files[SCR03_POLICY])
    scr03_ratification=load(files[SCR03_RATIFICATION])
    scr05_policy=load(files[SCR05_POLICY])
    scr05_ratification=load(files[SCR05_RATIFICATION])
    scr05_files=reconstruct_scr05_view(files,scr05_ratification,scr05_policy)
    # SCR03 also cited the pre-ratification supporting Evidence contract.
    # Preserve its original source bytes in every earlier normative view.
    earlier_files={**files,SCR06_EVID:scr05_files[SCR06_EVID]}
    scr03_files=reconstruct_scr03_view(earlier_files,scr03_ratification,scr03_policy,docs)
    prior_files=reconstruct_scr02_view(scr03_files,scr02_ratification,scr02_policy,docs)
    historic_files=reconstruct_ratified_baseline(prior_files,ratification,scr01_policy,docs)
    historic_units,historic_docs=inventory(docs,historic_files)
    prior_units,_=inventory(docs,prior_files)
    scr03_units,_=inventory(docs,scr03_files)
    units, per_doc = inventory(docs, files)
    machine_units, machine_inputs = machine_inventory(files)
    obligations = map_shards(shards, historic_units, historic_docs, cases, families)
    previous_bindings=current_obligation_bindings(obligations,prior_units,prior_files,ratification)
    scr03_bindings=advance_current_bindings(previous_bindings,scr03_units,scr03_files,scr02_ratification)
    bindings=advance_scr04_bindings(scr03_bindings,units,files,scr03_ratification)
    current_by_id={r["obligationID"]:r["currentSource"] for r in bindings}
    tests = negative_checks(seed, historic_units, historic_docs, cases, families)
    extra_tests = shard_negative_checks(shards, historic_units, historic_docs, cases, families) + prior_pin_negative_checks(files)
    shard_inventory = [{"path":path,"wave":wave,"sha256":sha(files[path]),"baseline":data["baseline"],
                        "obligationCandidates":len(data["obligations"])}
                       for (path,data),wave in zip(shards,SHARD_WAVES)]
    reverse = defaultdict(list)
    source_reverse = defaultdict(list)
    for o in obligations:
        s = o["source"]
        b = historic_files[s["path"]]
        require(b[s["byteStart"]:s["byteEndExclusive"]].decode("utf-8") == s["quote"], "historical quote byte slice mismatch")
        source_reverse[current_by_id[o["id"]]["sourceUnitID"]].append(o["id"])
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
                               "The T1–T5 shards are deliberately incomplete; they are source-specific candidates, not a deduplicated canonical obligation count. Semantic overlaps across profiles and all residual conditions require review; no complete requirement count or coverage percentage is claimed."]}
    ledger = {"summary": summary, "documents": per_doc, "structuredInputs": machine_inputs,
              "sourceUnits": units, "structuredUnits": machine_units, "obligations": obligations,
              "caseIndex": case_index, "requirementFamilies": families,
              "seedBaseline": seed["baseline"], "seedShards": shard_inventory,
              "obligationSourceView":"HISTORICAL_IMMUTABLE; use currentBindings for effective source references",
              "historicalMigratedSourceUnits":[u for u in historic_units if u["document"] in {m["document"] for m in ratification["migration"]+scr02_ratification["migration"]+scr03_ratification["migration"]}],
              "scr02Bindings":previous_bindings,"scr03Bindings":scr03_bindings,"currentBindings":bindings}
    t5 = t5_consolidation(load(files[T5_POLICY]),ledger,files)
    summary["t5"] = t5["summary"]
    summary["negativeChecks"]["names"] += t5["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"] = len(summary["negativeChecks"]["names"])
    ledger["t5Summary"] = t5["summary"]
    scr = scr01_consolidation(scr01_policy,load(files[T5_POLICY]),t5,ledger,historic_files)
    summary["scr01"] = scr["summary"]
    summary["negativeChecks"]["names"] += scr["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"] = len(summary["negativeChecks"]["names"])
    ledger["scr01Summary"] = scr["summary"]
    prior_ledger={**ledger,"sourceUnits":prior_units}
    scr02=scr02_consolidation(scr02_policy,prior_files,prior_ledger,ratification,scr01_policy,docs,previous_bindings)
    summary["scr02"]=scr02["summary"]
    summary["negativeChecks"]["names"]+=scr02["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger["scr02Summary"]=scr02["summary"]
    scr03_ledger={**ledger,"sourceUnits":scr03_units}
    scr03=scr03_consolidation(scr03_policy,scr03_files,scr03_ledger,scr02_ratification,scr02_policy,docs,previous_bindings,scr03_bindings)
    summary["scr03"]=scr03["summary"]
    summary["negativeChecks"]["names"]+=scr03["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger["scr03Summary"]=scr03["summary"]
    scr04=scr04_consolidation(load(files[SCR04_POLICY]),files,ledger,scr03_ratification,scr03_policy,docs,scr03_bindings,bindings,t5)
    summary["scr04"]=scr04["summary"]
    summary["negativeChecks"]["names"]+=scr04["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger["scr04Summary"]=scr04["summary"]
    # Reconstruct the exact SCR05 inventory (including the old status and gates)
    # to retain its historical report, rather than relabel prior proposals.
    old_gates_units,_=inventory([d for d in docs if d["path"]=="specification/REVIEW-GATES.md"],scr05_files)
    old_gates_by_line={u["line"]:u for u in old_gates_units}
    scr05_units=[old_gates_by_line[u["line"]] if u["path"]=="specification/REVIEW-GATES.md" else u for u in units
        if u["path"]!="specification/REVIEW-GATES.md" or u["line"] in old_gates_by_line]
    scr05_machine,_=machine_inventory(scr05_files)
    scr05_ledger={**ledger,"sourceUnits":scr05_units,"structuredUnits":scr05_machine}
    t5_scr05=t5_consolidation(load(files[T5_POLICY]),scr05_ledger,scr05_files)
    scr05=scr05_consolidation(scr05_policy,scr05_files,scr05_ledger,scr04,t5_scr05)
    summary["scr05"]=scr05["summary"]
    summary["negativeChecks"]["names"]+=scr05["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger["scr05Summary"]=scr05["summary"]
    scr06=scr06_consolidation(load(files[SCR06_POLICY]),files,ledger,scr05,scr04,t5,scr05_ratification,scr05_policy,scr05_files)
    summary["scr06"]=scr06["summary"]
    summary["negativeChecks"]["names"]+=scr06["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger["scr06Summary"]=scr06["summary"]
    outputs = {"ledger.json": canonical(ledger), "summary.json": canonical(summary),
               "scr06-review.json":canonical(scr06),
               "scr06-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","residualIDs","rationale","independentReview"],
                   ([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"])," ".join(r["residualIDs"]),r["rationale"],r["independentReview"]] for r in scr06["sourceDispositions"])),
               "scr06-projection-dispositions.tsv":tsv(["id","input","pointer","valueSHA256","disposition","rule","independentReview"],
                   ([r["id"],r["input"],r["pointer"],r["valueSHA256"],r["disposition"],r["rule"],r["independentReview"]] for r in scr06["projectionDispositions"])),
               "scr06-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],
                   ([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in scr06["workPackageProgress"])),
               "scr06-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],
                   ([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in scr06["findings"])),
               "scr05-review.json":canonical(scr05),
               "scr05-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","residualIDs","rationale","independentReview"],
                   ([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"])," ".join(r["residualIDs"]),r["rationale"],r["independentReview"]] for r in scr05["sourceDispositions"])),
               "scr05-projection-dispositions.tsv":tsv(["id","input","pointer","caseID","valueSHA256","disposition","rule","independentReview"],
                   ([r["id"],r["input"],r["pointer"],r["caseID"],r["valueSHA256"],r["disposition"],r["rule"],r["independentReview"]] for r in scr05["projectionDispositions"])),
               "scr05-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],
                   ([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in scr05["workPackageProgress"])),
               "scr05-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],
                   ([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in scr05["findings"])),
               "scr04-review.json":canonical(scr04),
               "scr04-current-bindings.tsv":tsv(["obligationID","cumulativeDisposition","migrationDisposition","findingIDs","path","line","currentQuote","currentSHA256"],
                   ([r["obligationID"],r["disposition"],r["scr04MigrationDisposition"]," ".join(r["ratifiedFindingIDs"]),r["currentSource"]["path"],r["currentSource"]["line"],
                     r["currentSource"]["quote"],r["currentSource"]["sourceSHA256"]] for r in bindings)),
               "scr04-source-dispositions.tsv":tsv(["sourceUnitID","line","disposition","originalIDs","residualIDs","rationale","independentReview"],
                   ([r["sourceUnitID"],r["line"],r["disposition"]," ".join(r["originalIDs"])," ".join(r["residualIDs"]),r["rationale"],r["independentReview"]] for r in scr04["sourceDispositions"])),
               "scr04-structured-dispositions.tsv":tsv(["id","input","pointer","disposition","rationale","independentReview"],
                   ([r["id"],r["input"],r["jsonPointer"],r["disposition"],r["rationale"],r["independentReview"]] for r in scr04["structuredDispositions"])),
               "scr04-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposed","remaining","status","independentReview"],
                   ([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["remainingAuthorUnitCount"],r["status"],r["independentReview"]] for r in scr04["workPackageDispositionOverlay"])),
               "scr03-review.json":canonical(scr03),
               "scr03-current-bindings.tsv":tsv(["obligationID","cumulativeDisposition","migrationDisposition","findingIDs","path","line","currentQuote","currentSHA256"],
                   ([r["obligationID"],r["disposition"],r["scr03MigrationDisposition"]," ".join(r["ratifiedFindingIDs"]),r["currentSource"]["path"],r["currentSource"]["line"],
                     r["currentSource"]["quote"],r["currentSource"]["sourceSHA256"]] for r in scr03_bindings)),
               "scr03-outcome-witnesses.tsv":tsv(["id","operation","condition","status","code","caseIDs"],
                   ([r["id"],r["operation"],r["condition"],r["expectedStatus"],r["expectedCode"]," ".join(r["caseIDs"])] for r in scr03["outcomes"])),
               "scr03-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],
                   ([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in scr03["findings"])),
               "scr02-review.json":canonical(scr02),
               "scr02-current-bindings.tsv":tsv(["obligationID","disposition","finding","path","line","currentQuote","currentSHA256"],
                   ([r["obligationID"],r["disposition"],r["ratifiedFindingID"],r["currentSource"]["path"],r["currentSource"]["line"],
                     r["currentSource"]["quote"],r["currentSource"]["sourceSHA256"]] for r in previous_bindings)),
               "scr02-decision-witnesses.tsv":tsv(["id","area","operation","condition","status","code","admission","effect","caseIDs"],
                   ([r["id"],r["area"],r["operation"],r["condition"],r["expectedStatus"],r["expectedCode"],r["proofAdmission"],r["effect"]," ".join(r["caseIDs"])] for r in scr02["scenarios"])),
               "scr01-review.json":canonical(scr),
               "scr01-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],
                    ([f["id"],f["classification"],f["finding"],f["proposedText"],f["decision"]] for f in scr["findings"])),
               "t5-consolidation.json":canonical(t5),
               "t5-case-audit.tsv":tsv(["caseID","suite","disposition","obligationIDs","additionalAuditIDs","actualEvidence"],
                    ([c["caseID"],c["suite"],c["disposition"]," ".join(c["obligationIDs"])," ".join(c["additionalAuditObligationIDs"]),c["actualEvidence"]] for c in t5["caseAudit"])),
               "t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],
                    ([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),
               "obligations.tsv": tsv(["id","document","line","actor","condition","requirement","coverage","case_links","remaining","actual_evidence","mapping_wave"],
                   ([o["id"],o["source"]["document"],o["source"]["line"],o["actor"],o["condition"],o["requirement"],o["coverage"],
                     " ".join(l["caseID"]+":"+l["role"] for l in o["caseLinks"]),o["remaining"],o["actualEvidence"],o["mappingWave"]] for o in obligations)),
               "source-units.tsv": tsv(["id","document","role","line","state","signals","obligations","text"],
                   ([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),
               "case-index.tsv": tsv(["id","suite","evidence_required","actual_evidence","seed_links","expected"],
                   ([c["id"],c["suite"],c["evidenceRequired"],c["actualEvidence"]," ".join(l["obligationID"]+":"+l["role"] for l in c["seedLinks"]),c["expected"]] for c in case_index))}
    outputs["SHA256SUMS"] = "".join(sha(b)+"  "+name+"\n" for name,b in sorted(outputs.items())).encode("ascii")
    return outputs, summary

# SCR07 is a successor overlay. The SCR06 builder is preserved, executing only
# against exact reconstructed predecessor bytes; its reports stay historical.
SCR07_POLICY="protocol/conformance/traceability/scr07-dispositions.json"
SCR06_RATIFICATION="specification/review/cir-f03b4-q2-scr06/OWNER-RATIFICATION.json"
SCR07_BASE="7917a83029087f02bf7924f8a88414a30320eddd"
SCR07_TREE="4808c85247cc493f5641c27a224fe960e95076ef"
SCR07_GATES="specification/REVIEW-GATES.md"
SCR07_GATE_MARKER=b"\n## Q2-SCR-06 owner ratification and SCR-07 authorization/terminal lifecycle review\n"
SCR07_PRIOR_PINS={"scr06PolicySHA256":"1c14b41635ccc2b779b869c0829fe2dbeacc1eb6d8f47ee4b061a1d98f0b292e","priorQualificationSHA256":"0fb74b14505c61530a03d415d7e317563ada9fa0923cd6cc08e395bfb10732fa","priorReviewGatesSHA256":"06ad06321177351a21e8f435f2ad8320a29086420a4cf2ea977f0b52c8a0a6a8"}
SCR07_PROFILE_PINS={"AP":("cda-ap-001","specification/profiles/CDA-AP-001-http-authentication.md","497c57a531f9a589683e9e326113f05269bc97cd1ef0af277437fb40e3d63a5f"),"KL":("cda-kl-001","specification/profiles/CDA-KL-001-authorization-key-lifecycle.md","e6a3a325c7fc704ecf88d18adc7c4be0f3fc0e6e49075f1128f591c6f6b00fb8"),"CL":("cda-cl-001","specification/profiles/CDA-CL-001-circle-closure.md","4739bd63c50934d780494dcf3fb2459bc8f71df8495645e6b52864fab7a0ef4f")}
SCR07_GATE={"semanticClosure":False,"independentReviewComplete":False,"actualCaseStatus":"NOT_RUN","ACF014":"OPEN","normativeFreeze":False,"certification":"NONE"}
SCR07_STATUS="BOUNDED_AUTHORIZATION_TERMINAL_LIFECYCLE_REVIEW_CANDIDATE"

def scr07_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR07_BASE,"tree":SCR07_TREE,**SCR07_PRIOR_PINS},"SCR07 baseline identity")
    require(sha(files[SCR06_POLICY])==SCR07_PRIOR_PINS["scr06PolicySHA256"],"SCR07 prior policy drift")
    require(sha(files[SCR06_RATIFICATION])=="d2cc232b2db1ea2c5e52b36eb13d1fc01dd18abfd267dc84b08386da38ff2386" and record==load(files[SCR06_RATIFICATION]),"SCR07 owner record digest")
    require(record["ratifiedCommit"]==SCR07_BASE and record["ratifiedTree"]==SCR07_TREE and record["reviewPolicySHA256"]==SCR07_PRIOR_PINS["scr06PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN" and record["ownerStatement"]=="Lass uns das exakt so machen mein lieber Freund","SCR07 owner decision scope")
    f=load(files[SCR06_POLICY])["findings"][0];p=f["sourceRefs"][0]["path"]
    a=f["sourceRefs"][0]["excerpt"];approved=f["proposedText"];b=a+" "+approved
    require(f["id"]=="SCR-F013" and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":approved,"witnesses":f["witnesses"]}],"SCR07 exact owner wording")
    m=record["migration"];cur=files[p]
    require(m=={"path":p,"oldSHA256":SCR06_TEXT["RL"][2],"newSHA256":sha(cur),"edits":[{"findingID":"SCR-F013","oldText":a,"newText":b}]} and cur.count(b.encode())==1,"SCR07 exact RL migration")
    old=cur.replace(b.encode(),a.encode());require(sha(old)==m["oldSHA256"] and old.count(a.encode())==1 and old.replace(a.encode(),b.encode())==cur,"SCR07 reversible RL bytes")
    prior={**files,p:old};q=load(files[QUALIFICATION]);new=q.pop("q2scr07")
    require(new=={"status":SCR07_STATUS,"inputCommit":SCR07_BASE,"inputTree":SCR07_TREE,"review":"protocol/conformance/traceability/SCR07-REVIEW.md","policy":SCR07_POLICY,"ownerRatification":SCR06_RATIFICATION,"ratifiedFindings":["SCR-F013"],"ratifiedClarificationsCumulative":11,"profileTextUnitsReviewed":241,"originalCandidateReviews":150,"caseAdequacyReviews":62,"newOwnerReviewFindings":["SCR-F014"],**SCR07_GATE},"SCR07 status scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR07_PRIOR_PINS["priorQualificationSHA256"],"SCR07 historic qualification bytes")
    require(files[SCR07_GATES].count(SCR07_GATE_MARKER)==1,"SCR07 gate boundary");prior[SCR07_GATES]=files[SCR07_GATES].split(SCR07_GATE_MARKER)[0]
    require(sha(prior[SCR07_GATES])==SCR07_PRIOR_PINS["priorReviewGatesSHA256"],"SCR07 historic gate bytes")
    return prior

def scr07_projection(policy,files,machine,previous):
    w=load(files[MACHINE["wire"][0]]);a=load(files[MACHINE["openapi"][0]])
    expected={"operations":["leaveCircle","registerAuthorizationKeyRotation","confirmAuthorizationKeyRotation"],"schemas":["Problem","EndpointAuthorizationKey","AuthorizationKeyRotationRequest","AuthorizationKeyRotationStatus","LeaveReceipt"],"responseComponents":["Unauthorized","Forbidden","NotFound","RateLimited","Unavailable"]}
    require(policy["projection"]==expected,"SCR07 projection scope")
    def resolve(x):
        if "$ref" not in x:return x
        ref=x["$ref"];require(ref.startswith("#/components/"),"SCR07 nonlocal reference")
        obj=a
        for k in ref[2:].split("/"):obj=obj[k]
        return obj
    def content(node,contract):
        media=contract["media"];v=node.get("content",{});require(set(v)==({media} if media else set()),"SCR07 media shape")
        if media:require(v[media]["schema"]["$ref"]=="#/components/schemas/"+contract["schema"],"SCR07 schema binding")
    idx=set();paths=set();status_sets={"leaveCircle":"200 400 401 403 404 414 429 431 503","registerAuthorizationKeyRotation":"200 201 400 401 403 404 409 410 413 414 415 422 429 431 503","confirmAuthorizationKeyRotation":"200 400 401 403 404 410 414 429 431 503"}
    for i,x in enumerate(w["operations"]):
        if x["id"] not in expected["operations"]:continue
        idx.add(i);paths.add(pointer_escape(x["path"]));o=a["paths"][x["path"]][x["method"].lower()]
        require(o["operationId"]==x["id"] and set(o["responses"])==set(x["responses"])==set(status_sets[x["id"]].split()),"SCR07 status crosswalk")
        require(("requestBody" in o)==(x["id"]=="registerAuthorizationKeyRotation"),"SCR07 bodyless operation")
        r=resolve(o.get("requestBody",{}));content(r,x["request"])
        if r:require(r["required"] is True,"SCR07 required body")
        params=[resolve(p) for p in o["parameters"]];require(not any(p["in"]=="query" for p in params),"SCR07 no query")
        require(len([p for p in params if p["name"]=="Cache-Control" and p["required"] and p["schema"]["const"]=="no-store, no-cache"])==1,"SCR07 request cache")
        for status,c in x["responses"].items():
            v=resolve(o["responses"][status]);content(v,c);h=v["headers"]
            require(h["Cache-Control"]["required"] and h["Cache-Control"]["schema"]["const"]=="no-store","SCR07 response cache")
            require(("WWW-Authenticate" in h)==(status=="401"),"SCR07 challenge class")
            if status=="401":require(h["WWW-Authenticate"]["required"] and h["WWW-Authenticate"]["schema"]["const"]=='CDA-Signature realm="cda-v1"' and c["codes"]==["cda.authentication_required","cda.authentication_failed","cda.signature_expired","cda.nonce_replayed"],"SCR07 challenge/401 codes")
        if "409" in x["responses"]:require(x["responses"]["409"]["codes"]==["cda.authorization_key_rotation_conflict","cda.authorization_key_rotation_pending","cda.key_budget_exhausted"],"SCR07 rotation conflict inventory")
        if x["id"]=="confirmAuthorizationKeyRotation":require(x["responses"]["410"]["codes"]==["cda.circle_closed","cda.authorization_key_rotation_expired"],"SCR07 confirmation error inventory")
    require(len(idx)==len(paths)==3,"SCR07 selected operations")
    schemas=a["components"]["schemas"];fields={"Problem":"type title status code detail instance requestID requestedCursor retentionFloor head","EndpointAuthorizationKey":"keyID algorithm publicKey","AuthorizationKeyRotationRequest":"algorithm publicKey","AuthorizationKeyRotationStatus":"memberID oldKeyID newKeyID state createdAt expiresAt confirmedAt","LeaveReceipt":"circleID memberID state closedAt finalHead departedAt receiptExpiresAt"}
    for k,names in fields.items():require(schemas[k]["additionalProperties"] is False and set(schemas[k]["properties"])==set(names.split()),"SCR07 closed schema "+k)
    for k in ("EndpointAuthorizationKey","AuthorizationKeyRotationRequest"):
        v=schemas[k];p=v["properties"];require(set(v["required"])==set(p) and p["algorithm"]["const"]=="ed25519" and p["publicKey"]["minLength"]==p["publicKey"]["maxLength"]==43 and p["publicKey"]["pattern"]=="^[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$","SCR07 public key projection")
    r=schemas["AuthorizationKeyRotationStatus"];require(set(r["required"])==set(r["properties"])-{"confirmedAt"} and r["properties"]["state"]["enum"]==["pending","confirmed","expired"] and r["allOf"]==[{"if":{"properties":{"state":{"const":"confirmed"}},"required":["state"]},"then":{"required":["confirmedAt"]},"else":{"not":{"required":["confirmedAt"]}}}],"SCR07 confirmation field condition")
    r=schemas["LeaveReceipt"];require(set(r["required"])==set(r["properties"]) and r["properties"]["state"]["const"]=="closed","SCR07 receipt field projection")
    for k in ("closedAt","departedAt","receiptExpiresAt"):require(r["properties"][k]["minimum"]==0 and r["properties"][k]["maximum"]==w["maxUTCSecond"],"SCR07 receipt time domain")
    require(r["properties"]["finalHead"]["maxLength"]==20,"SCR07 receipt head lexical bound")
    r=schemas["Problem"];require(set(r["required"])=={"type","title","status","code"} and r["allOf"]==[{"if":{"properties":{"code":{"const":"cda.cursor_expired"}},"required":["code"]},"then":{"required":["requestedCursor","retentionFloor","head"]},"else":{"not":{"anyOf":[{"required":["requestedCursor"]},{"required":["retentionFloor"]},{"required":["head"]}]}}}],"SCR07 Problem gap disclosure condition")
    prior_ids={x["id"] for x in previous};rows=[]
    for u in machine:
        p=u["jsonPointer"].split("/");k=u["input"]
        selected=(k=="wire" and len(p)>2 and p[1]=="operations" and int(p[2]) in idx) or (k=="openapi" and ((len(p)>2 and p[1]=="paths" and p[2] in paths) or (len(p)>3 and p[1]=="components" and ((p[2]=="schemas" and p[3] in expected["schemas"]) or (p[2]=="responses" and p[3] in expected["responseComponents"])))))
        if not selected:continue
        require(u["id"] not in prior_ids,"SCR07 duplicate projection")
        require(u["sourceSHA256"]==sha(files[u["path"]]) and u["valueSHA256"]==sha(canonical(u["value"])),"SCR07 exact projection source/value digest")
        rows.append({"id":u["id"],"input":k,"path":u["path"],"pointer":u["jsonPointer"],"valueSHA256":u["valueSHA256"],"sourceSHA256":u["sourceSHA256"],"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION","rule":"Pinned operation/status/media/cache or selected closed field/condition projection; descriptions and actual behavior remain open.","semanticAdequacyAccepted":False,"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(r["input"] for r in rows)=={"openapi":319,"wire":132} and len({r["id"] for r in rows})==451,"SCR07 projection identity")
    return rows

def scr07_review(policy,files,ledger):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-07" and policy["status"]==SCR07_STATUS and policy["gate"]==SCR07_GATE,"SCR07 review gate")
    require(policy["profiles"]=={k:{"path":p,"sha256":h} for k,(_,p,h) in SCR07_PROFILE_PINS.items()} and all(sha(files[p])==h for _,p,h in SCR07_PROFILE_PINS.values()),"SCR07 exact profile pins")
    area={v[0]:k for k,v in SCR07_PROFILE_PINS.items()};units=[u for u in ledger["sourceUnits"] if u["document"] in area];byid={u["id"]:u for u in units}
    require(Counter(area[u["document"]] for u in units)=={"AP":116,"KL":87,"CL":38},"SCR07 line inventory")
    bindings=[b for b in ledger["currentBindings"] if b["currentSource"]["sourceUnitID"] in byid];require(len(bindings)==150,"SCR07 candidate inventory")
    originals={o["id"]:o for o in ledger["obligations"]};refs=policy["candidateRefinements"];require(set(refs)<={b["obligationID"] for b in bindings},"SCR07 refinement scope")
    rows=[];candidate=[];ranges=policy["substantiveLineRanges"]
    require(set(ranges)==set(SCR07_PROFILE_PINS),"SCR07 review areas")
    for u in units:
        k=area[u["document"]];reasons=[r for a,b,r in ranges[k] if a<=u["line"]<=b]
        require(len(reasons)<=1,"SCR07 overlapping review ranges")
        context=u["text"].startswith(("#","**Status:","**Version:","**Applies to:","**Date:","- RFC ","- CDA-AP-001 —","References:","| Circle / credential","|---"))
        require(bool(reasons) or context,"SCR07 undisposed substantive line")
        rationale=reasons[0] if reasons else "Context, scope, heading, table structure or reference; not independently accepted normative semantics."
        ids=sorted(b["obligationID"] for b in bindings if b["currentSource"]["sourceUnitID"]==u["id"])
        rows.append({"sourceUnitID":u["id"],"area":k,"line":u["line"],"source":{"path":u["path"],"excerpt":u["text"],"sha256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":u["byteStart"],"byteEndExclusive":u["byteEndExclusive"]},"disposition":"AUTHOR_REVIEWED_CONTRACT_CANDIDATE" if reasons else "CONTEXT_OR_METADATA","rationale":rationale,"originalIDs":ids,"independentReview":"PENDING"})
        for oid in ids:
            o=originals[oid];b=next(b for b in bindings if b["obligationID"]==oid)
            candidate.append({"id":oid,"area":k,"line":u["line"],"sourceQuote":o["source"]["quote"],"currentSource":b["currentSource"],"reviewedRequirement":o["requirement"],"disposition":"REFINE_OR_QUALIFY_PARAPHRASE" if oid in refs else "RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","rationale":refs.get(oid,rationale),"remaining":o["remaining"],"actualEvidence":"NOT_RUN","independentReview":"PENDING"})
    require(Counter(c["id"] for c in candidate)==Counter(b["obligationID"] for b in bindings),"SCR07 candidate conservation")
    scoped={i for g in ledger["requirementFamilies"] if g["id"] in {"REQ-AUTH","REQ-CLOSURE"} for i in g["caseIDs"]};witnesses=policy["caseWitnesses"]
    require(len(scoped)==62 and set(witnesses)==scoped and all(x.strip() for x in witnesses.values()),"SCR07 case scope")
    cases=[{"caseID":c["id"],"disposition":"PARTIAL_SCOPE","expected":c["expected"],"remaining":witnesses[c["id"]],"seedLinks":c["seedLinks"],"actualEvidence":"NOT_RUN","independentReview":"PENDING"} for c in ledger["caseIndex"] if c["id"] in scoped]
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F014"],"SCR07 finding inventory")
    for f in findings:
        require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=scoped and len(f["witnesses"])>=3,"SCR07 finding scope")
    return rows,candidate,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings]

def build_scr07(e,eh,files):
    policy=load(files[SCR07_POLICY]);record=load(files[SCR06_RATIFICATION])
    prior=scr07_prior(files,record,policy);out,summary=build_scr06(e,eh,prior)
    ledger=load(out["ledger.json"]);old=load(out["scr06-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files)
    byline={(u["document"],u["line"]):u for u in units};old_units={u["id"]:u for u in ledger["sourceUnits"]}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={}
    for b in previous:
        src=b["currentSource"];u=byline[(src["document"],src["line"])];quote=src["quote"]
        require(u["path"]==src["path"] and u["text"].count(quote)==1,"SCR07 conserved quote")
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode("utf-8"));end=start+len(quote.encode("utf-8"));require(files[u["path"]][start:end].decode("utf-8")==quote,"SCR07 byte slice")
        cur={**src,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if src["path"]==record["migration"]["path"]:
            require(src["sourceSHA256"]==record["migration"]["oldSHA256"] and cur["sourceSHA256"]==record["migration"]["newSHA256"],"SCR07 binding migration pins")
            rebound.append(b["obligationID"]);ids=list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F013"]));b={**b,"scr07PreviousSource":src,"scr07MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":ids,"ratifiedFindingID":"SCR-F013","currentSource":cur}
        else:require(cur==src,"SCR07 unrelated source drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==85,"SCR07 obligation conservation")
    rl_old=[u for u in old_units.values() if u["path"]==record["migration"]["path"]];rl_bindings=[]
    for u in rl_old:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        rl_bindings.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_APPEND" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
    require(len(rl_bindings)==51 and [x["historicalSource"]["line"] for x in rl_bindings if x["disposition"]=="OWNER_RATIFIED_LINE_APPEND"]==[62],"SCR07 RL line conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr07PreviousBindings=previous)
    rows,candidates,cases,findings=scr07_review(policy,files,ledger)
    prior_projection=old["priorProjectionBindings"]+old["projectionDispositions"];projection=scr07_projection(policy,files,machine,prior_projection)
    # Previous author and projection review identities conserved; RL line IDs
    # advance explicitly, not by accepting a new paraphrase or semantic alias.
    s4=load(out["scr04-review.json"]);s5=load(out["scr05-review.json"])
    author0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{r["sourceUnitID"] for r in old["sourceDispositions"]}
    require(len(author0)==226,"SCR07 historical author count");author0={id_map.get(i,i) for i in author0};author=author0|{r["sourceUnitID"] for r in rows}
    current={u["id"]:u for u in units+machine};prior_proj=[]
    for r in prior_projection:
        u=current[r["id"]];require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR07 prior projection drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    projected={r["id"] for r in prior_proj+projection};require(len(author)==467 and len(prior_proj)==3426 and len(projected)==3426+len(projection) and not author&projected and author|projected<=set(current),"SCR07 disjoint cumulative progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR07 current queue conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR07 input accepted: "+name)
    f=dict(files);f[record["migration"]["path"]]+=b" ";reject("scr07-unapproved-RL-edit",lambda:scr07_prior(f,record,policy))
    f=dict(files);f[SCR06_POLICY]+=b" ";reject("scr07-prior-policy-drift",lambda:scr07_prior(f,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr07-owner-wording-drift",lambda:scr07_prior(files,r,policy))
    f=dict(files);f[SCR07_GATES]=f[SCR07_GATES].replace(b"SCR-05",b"SCR-XX",1);reject("scr07-historic-gates-drift",lambda:scr07_prior(f,record,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-A023")),("source-omission",lambda p:p["substantiveLineRanges"]["AP"].pop(0)),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED"))]:
        p=copy.deepcopy(policy);change(p);reject("scr07-"+name,lambda:scr07_review(p,files,ledger))
    p=copy.deepcopy(policy);p["projection"]["schemas"].pop();reject("scr07-projection-scope-drift",lambda:scr07_projection(p,files,machine,prior_projection))
    for name,mutation in [("challenge-drift",lambda a:a["components"]["responses"]["Unauthorized"]["headers"]["WWW-Authenticate"]["schema"].update(const="Bearer")),("receipt-field-drift",lambda a:a["components"]["schemas"]["LeaveReceipt"]["properties"].update(extra={})),("confirm-condition-drift",lambda a:a["components"]["schemas"]["AuthorizationKeyRotationStatus"]["allOf"].clear())]:
        f=dict(files);p=MACHINE["openapi"][0];a=load(f[p]);mutation(a);f[p]=canonical_owner_bytes(a);reject("scr07-"+name,lambda:scr07_projection(policy,f,machine,prior_projection))
    def f013_after_prior_gates(qualified,mandatory_failure,quota):
        if not qualified or mandatory_failure:return (503,"cda.provider_unavailable",False)
        if quota:return (429,"cda.circle_capacity" if quota in {"capacity","both"} else "cda.rate_limited",True)
        return (None,None,False)  # admission continues; no acceptance implied
    models=[]
    for qualified,mandatory,quota,expected in [(True,False,"daily",(429,"cda.rate_limited",True)),(True,False,"capacity",(429,"cda.circle_capacity",True)),(True,False,"both",(429,"cda.circle_capacity",True)),(False,False,"daily",(503,"cda.provider_unavailable",False)),(True,True,"both",(503,"cda.provider_unavailable",False)),(True,False,None,(None,None,False))]:
        actual=f013_after_prior_gates(qualified,mandatory,quota);require(actual==expected,"SCR07 F013 design decision")
        models.append({"qualifiedCurrentStateAndTime":qualified,"knownMandatoryFailure":mandatory,"logicalQuotaFull":quota is not None,"quotaClass":quota,"status":actual[0],"code":actual[1],"normalQuotaRetryAfter":actual[2],"scope":"AFTER_EXISTING_PRIOR_GATES","evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    summary7={"modelWitnessesThisWave":len(models),"status":"SCR07_BOUNDED_AUTHORIZATION_TERMINAL_LIFECYCLE_REVIEW_OPEN","ownerRatifiedFindingsCumulative":11,"ownerRatifiedFindingsThisWave":1,"profileTextUnitsReviewed":len(rows),"originalCandidateReviews":len(candidates),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"projectionLeafUnitsThisWave":len(projection),"projectionByInput":dict(Counter(r["input"] for r in projection)),"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":summary7,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":record["migration"]["path"],"excerpt":record["acceptedFindings"][0]["acceptedText"]}],files),"rlSourceBindings":rl_bindings,"reboundObligationIDs":rebound,"designModelWitnesses":models,"sourceDispositions":rows,"candidateReviews":candidates,"caseReviews":cases,"findings":findings,"priorProjectionBindings":prior_proj,"projectionDispositions":projection,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr07=summary7)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"])
    ledger.update(summary=summary,t5Summary=t5["summary"],scr07Summary=summary7)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr07-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr07-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","rationale","independentReview"],([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"]),r["rationale"],r["independentReview"]] for r in rows)),"scr07-projection-dispositions.tsv":tsv(["id","input","pointer","valueSHA256","disposition","independentReview"],([r["id"],r["input"],r["pointer"],r["valueSHA256"],r["disposition"],r["independentReview"]] for r in projection)),"scr07-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr07-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary

# SCR08: preserve the entire predecessor review view; migrate only owner-approved
# source and case-expectation spans, then compute a separate current overlay.
SCR08_POLICY="protocol/conformance/traceability/scr08-dispositions.json"
SCR07_RATIFICATION="specification/review/cir-f03b4-q2-scr07/OWNER-RATIFICATION.json"
SCR08_BASE="b13d14a8537b5c5ae47819fb050ad0d15db67e17"
SCR08_TREE="9190839c7a22227cbba60b0075e13ef0338fe87c"
SCR08_PINS={"scr07PolicySHA256":"be912a96389f9b27afb860db20bdc7d24ffc1713af8cf6a4296d295add60701e","priorQualificationSHA256":"8850ef4be405aa23b5ee6065fef4763a43af38905ae815aa2be95890a24fe566","priorReviewGatesSHA256":"1e6b4d17cfb4d0add2cc61698688a86359df822d4967e4985e1b77a6c94464e4"}
SCR08_STATUS="BOUNDED_RECOVERY_MONOTONIC_AUTHORITY_REVIEW_CANDIDATE"
SCR08_BR="specification/profiles/CDA-BR-001-backup-and-recovery.md"
SCR08_BR_PIN="d753d4f3692b46675cf2fe0d42fb26e478511e118a42316077eb37e887330302"
SCR08_MARKER=b"\n## Q2-SCR-07 owner ratification and SCR-08 recovery/monotonic authority review\n"
SCR08_PATHS={"specification/profiles/CDA-KL-001-authorization-key-lifecycle.md","specification/CDA-0001-circle-delivery-api.md","specification/decisions/CDA-D01-http-endpoint-authentication.md","specification/OPEN-ISSUES.md","protocol/PROVIDER-CONFORMANCE.md",MANIFEST}

def scr08_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR08_BASE,"tree":SCR08_TREE,**SCR08_PINS},"SCR08 predecessor identity")
    require(sha(files[SCR07_POLICY])==SCR08_PINS["scr07PolicySHA256"],"SCR08 predecessor policy drift")
    require(sha(files[SCR07_RATIFICATION])==policy["ownerRatificationSHA256"]=="064b23fab87206479b2d84ef4248d1ba6df6e1ea24eb6b4787a2b2f30a367d59" and record==load(files[SCR07_RATIFICATION]),"SCR08 owner record digest")
    f=load(files[SCR07_POLICY])["findings"][0]
    require(f["id"]=="SCR-F014" and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":f["proposedText"],"witnesses":f["witnesses"]}],"SCR08 owner wording")
    require(record["ratifiedCommit"]==SCR08_BASE and record["ratifiedTree"]==SCR08_TREE and record["reviewPolicySHA256"]==SCR08_PINS["scr07PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR08 owner scope")
    require(len(record["migration"])==6 and {m["path"] for m in record["migration"]}==SCR08_PATHS,"SCR08 migration scope")
    prior=dict(files)
    for m in record["migration"]:
        p=m["path"];cur=files[p];old=cur
        require(sha(cur)==m["newSHA256"],"SCR08 current file drift: "+p)
        for edit in reversed(m["edits"]):
            a,b=edit["oldText"].encode(),edit["newText"].encode();require(a!=b and b"\n" not in a+b and old.count(b)==1,"SCR08 exact replacement")
            old=old.replace(b,a)
        require(sha(old)==m["oldSHA256"] and len(old.splitlines())==len(cur.splitlines()),"SCR08 predecessor bytes: "+p)
        forward=old
        for edit in m["edits"]:
            a,b=edit["oldText"].encode(),edit["newText"].encode();require(forward.count(a)==1,"SCR08 forward span");forward=forward.replace(a,b)
        require(forward==cur,"SCR08 reversible migration");prior[p]=old
    kl="specification/profiles/CDA-KL-001-authorization-key-lifecycle.md"
    require(files[kl].count(f["proposedText"].encode())==1,"SCR08 exact accepted KL span")
    q=load(files[QUALIFICATION]);new=q.pop("q2scr08")
    require(new=={"status":SCR08_STATUS,"inputCommit":SCR08_BASE,"inputTree":SCR08_TREE,"review":"protocol/conformance/traceability/SCR08-REVIEW.md","policy":SCR08_POLICY,"ownerRatification":SCR07_RATIFICATION,"ratifiedFindings":["SCR-F014"],"ratifiedClarificationsCumulative":12,"profileTextUnitsReviewed":36,"originalCandidateReviews":86,"caseAdequacyReviews":17,"newOwnerReviewFindings":["SCR-F015"],**SCR07_GATE},"SCR08 qualification scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR08_PINS["priorQualificationSHA256"],"SCR08 previous qualification bytes")
    require(files[SCR07_GATES].count(SCR08_MARKER)==1,"SCR08 gate marker");prior[SCR07_GATES]=files[SCR07_GATES].split(SCR08_MARKER)[0]
    require(sha(prior[SCR07_GATES])==SCR08_PINS["priorReviewGatesSHA256"],"SCR08 previous gate bytes")
    old,new=load(prior[MANIFEST]),load(files[MANIFEST]);o,n=old["cases"][31],new["cases"][31]
    require(o["id"]==n["id"]=="CDA-A023" and o["expected"]!=n["expected"] and n["expected"].encode() in files["protocol/PROVIDER-CONFORMANCE.md"],"SCR08 coordinated case expectation")
    test=copy.deepcopy(new);test["cases"][31]["expected"]=o["expected"]
    require(test==old,"SCR08 unrelated case or manifest drift")
    return prior

def scr08_review(policy,files,ledger):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-08" and policy["status"]==SCR08_STATUS and policy["gate"]==SCR07_GATE,"SCR08 review gate")
    require(policy["profile"]=={"path":SCR08_BR,"sha256":SCR08_BR_PIN} and sha(files[SCR08_BR])==SCR08_BR_PIN,"SCR08 exact BR pin")
    us=[u for u in ledger["sourceUnits"] if u["document"]=="cda-br-001"];require(len(us)==36,"SCR08 BR inventory")
    rationale=policy["substantiveLineRationale"];sub={str(u["line"]) for u in us if not u["text"].startswith(("#","**Status:","**Version:","**Date:"))}
    require(set(rationale)==sub and all(v.strip() for v in rationale.values()),"SCR08 complete substantive lines")
    ids={u["id"] for u in us};bindings=[b for b in ledger["currentBindings"] if b["currentSource"]["sourceUnitID"] in ids];require(len(bindings)==86,"SCR08 original candidate scope")
    originals={o["id"]:o for o in ledger["obligations"]};rows=[];candidates=[]
    for u in us:
        reason=rationale.get(str(u["line"]));bs=[b for b in bindings if b["currentSource"]["sourceUnitID"]==u["id"]]
        rows.append({"sourceUnitID":u["id"],"line":u["line"],"source":u,"originalIDs":sorted(b["obligationID"] for b in bs),"disposition":"AUTHOR_REVIEWED_CONTRACT_CANDIDATE" if reason else "CONTEXT_OR_METADATA","rationale":reason or "Heading or metadata; no independent normative acceptance.","independentReview":"PENDING"})
        for b in bs:
            o=originals[b["obligationID"]];candidates.append({"id":o["id"],"currentSource":b["currentSource"],"reviewedRequirement":o["requirement"],"sourceQuote":o["source"]["quote"],"rationale":reason or "Context; residual semantic review pending.","remaining":o["remaining"],"disposition":"RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(c["id"] for c in candidates)==Counter(b["obligationID"] for b in bindings),"SCR08 candidate conservation")
    scoped={i for g in ledger["requirementFamilies"] if g["id"]=="REQ-RECOVERY" for i in g["caseIDs"]};w=policy["caseWitnesses"]
    require(scoped=={f"CDA-B{i:03}" for i in range(1,18)}==set(w) and all(v.strip() for v in w.values()),"SCR08 case scope")
    cases=[{"caseID":c["id"],"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],"remaining":w[c["id"]],"disposition":"PARTIAL_SCOPE","independentReview":"PENDING","actualEvidence":"NOT_RUN"} for c in ledger["caseIndex"] if c["id"] in scoped]
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F015"],"SCR08 finding scope")
    for f in findings:
        require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=scoped and len(f["witnesses"])>=3,"SCR08 finding promotion")
    return rows,candidates,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings]

def build_scr08(e,eh,files):
    policy=load(files[SCR08_POLICY]);record=load(files[SCR07_RATIFICATION]);prior=scr08_prior(files,record,policy)
    out,summary=build_scr07(e,eh,prior);ledger=load(out["ledger.json"]);old=load(out["scr07-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u["document"],u["line"]):u for u in units}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={};source_migrations=[]
    for u in ledger["sourceUnits"]:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        if u["path"] in SCR08_PATHS:
            source_migrations.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_REPLACEMENT" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
        elif u["path"]!=SCR07_GATES:require(u["text"]==v["text"] and u["sourceSHA256"]==v["sourceSHA256"],"SCR08 unrelated source drift")
    for b in previous:
        s=b["currentSource"];u=byline[(s["document"],s["line"])];quote=s["quote"]
        require(u["path"]==s["path"] and u["text"].count(quote)==1,"SCR08 conserved quote: "+b["obligationID"])
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode());end=start+len(quote.encode());require(files[u["path"]][start:end].decode()==quote,"SCR08 exact byte span")
        cur={**s,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if s["path"] in SCR08_PATHS:
            rebound.append(b["obligationID"]);b={**b,"scr08PreviousSource":s,"scr08MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else "REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F014"])),"ratifiedFindingID":"SCR-F014","currentSource":cur}
        else:require(cur==s,"SCR08 unrelated binding drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==131,"SCR08 binding conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    old_case=next(c for c in ledger["caseIndex"] if c["id"]=="CDA-A023");new_case={**old_case,"expected":load(files[MANIFEST])["cases"][31]["expected"]};ledger["caseIndex"]=[new_case if c["id"]=="CDA-A023" else c for c in ledger["caseIndex"]]
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr08PreviousBindings=previous)
    rows,candidates,cases,findings=scr08_review(policy,files,ledger)
    current={u["id"]:u for u in units+machine};prior_projected=old["priorProjectionBindings"]+old["projectionDispositions"];projection=[];changed=[]
    for r in prior_projected:
        u=current[r["id"]];require((u["input"],u["jsonPointer"])==(r["input"],r["pointer"]),"SCR08 projection pointer drift")
        if u["valueSHA256"]!=r["valueSHA256"]:
            require(u["input"]=="manifest" and u["jsonPointer"]=="/cases/31/expected" and u["value"]==new_case["expected"] and r["valueSHA256"]==sha(canonical(old_case["expected"])),"SCR08 unauthorized projection change");changed.append(r["id"])
        projection.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"historicalValueSHA256":r["valueSHA256"],"valueSHA256":u["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"independentReview":"PENDING","actualEvidence":"NOT_RUN","disposition":"OWNER_RATIFIED_EXPECTATION_MIGRATION" if r["id"] in changed else "REBOUND_PRIOR_PROJECTION"})
    require(len(changed)==1 and len(projection)==3877,"SCR08 previous projection conservation")
    s4=load(out["scr04-review.json"]);s5=load(out["scr05-review.json"]);s6=load(out["scr06-review.json"])
    rlmap={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in old["rlSourceBindings"]}
    a0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{rlmap.get(r["sourceUnitID"],r["sourceUnitID"]) for r in s6["sourceDispositions"]}|{r["sourceUnitID"] for r in old["sourceDispositions"]}
    author={id_map.get(i,i) for i in a0}|{r["sourceUnitID"] for r in rows};projected={r["id"] for r in projection}
    require(len(a0)==467 and len(author)==503 and len(projected)==3877 and not author&projected and author|projected<=set(current),"SCR08 disjoint progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR08 package conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR08 input accepted: "+name)
    for path in sorted(SCR08_PATHS):
        fs=dict(files);fs[path]+=b" ";reject("scr08-migration-drift:"+path,lambda:scr08_prior(fs,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr08-owner-wording-drift",lambda:scr08_prior(files,r,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("line-omission",lambda p:p["substantiveLineRationale"].pop("19")),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-B014")),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED"))]:
        p=copy.deepcopy(policy);change(p);reject("scr08-"+name,lambda:scr08_review(p,files,ledger))
    # Design-only eligibility model, not an actual HTTP/crypto/native witness.
    def eligible(active,committed,exact,unexpired,retained,transferred):return active and committed and exact and unexpired and retained and not transferred
    models=[]
    for args,expected in [((True,True,True,True,True,False),True),((True,False,True,True,True,False),False),((True,True,False,True,True,False),False),((True,True,True,False,True,False),False),((False,True,True,True,True,False),False),((True,True,True,True,False,False),False),((True,True,True,True,True,True),False)]:
        require(eligible(*args)==expected,"SCR08 F014 design predicate");models.append({"active":args[0],"phase1Committed":args[1],"exactPendingProof":args[2],"beforeExpiry":args[3],"securelyRetained":args[4],"transferred":args[5],"existingConfirmationEligible":expected,"evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    s={"status":"SCR08_BOUNDED_RECOVERY_MONOTONIC_AUTHORITY_REVIEW_OPEN","ownerRatifiedFindingsCumulative":12,"profileTextUnitsReviewed":len(rows),"originalCandidateReviews":len(candidates),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"modelWitnessesThisWave":len(models),"projectionLeafUnitsThisWave":0,"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":s,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":"specification/profiles/CDA-KL-001-authorization-key-lifecycle.md","excerpt":record["acceptedFindings"][0]["acceptedText"]}],files),"sourceMigrations":source_migrations,"reboundObligationIDs":rebound,"caseMigration":{"historical":old_case,"current":new_case,"independentReview":"PENDING"},"priorProjectionBindings":projection,"designModelWitnesses":models,"sourceDispositions":rows,"candidateReviews":candidates,"caseReviews":cases,"findings":findings,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr08=s)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"]);ledger.update(summary=summary,t5Summary=t5["summary"],scr08Summary=s)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr08-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"t5-case-audit.tsv":tsv(["caseID","suite","disposition","obligationIDs","additionalAuditIDs","actualEvidence"],([c["caseID"],c["suite"],c["disposition"]," ".join(c["obligationIDs"])," ".join(c["additionalAuditObligationIDs"]),c["actualEvidence"]] for c in t5["caseAudit"])),"case-index.tsv":tsv(["id","suite","evidence_required","actual_evidence","seed_links","expected"],([c["id"],c["suite"],c["evidenceRequired"],c["actualEvidence"]," ".join(l["obligationID"]+":"+l["role"] for l in c["seedLinks"]),c["expected"]] for c in ledger["caseIndex"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr08-source-dispositions.tsv":tsv(["sourceUnitID","line","disposition","originalIDs","rationale","independentReview"],([r["sourceUnitID"],r["line"],r["disposition"]," ".join(r["originalIDs"]),r["rationale"],r["independentReview"]] for r in rows)),"scr08-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr08-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary


# SCR09: maintain the exact prior review view; advance only BR source bindings.
SCR09_POLICY="protocol/conformance/traceability/scr09-dispositions.json"
SCR08_RATIFICATION="specification/review/cir-f03b4-q2-scr08/OWNER-RATIFICATION.json"
SCR09_BASE="bcc00e276a09f12148e550b5b813a736b47a0a78"
SCR09_TREE="41080ae6fd4e1a8fd3f75b1b44d9be527301d84b"
SCR09_STATUS="BOUNDED_PUSH_TOKEN_NATIVE_MODES_REVIEW_CANDIDATE"
SCR09_MARKER=b"\n## Q2-SCR-08 owner ratification and SCR-09 Push token/native modes review\n"
SCR09_PINS={"scr08PolicySHA256":"0d8be709767ff473cf47d334248d2dd474f231297fdccbfab1453a4ea3cd9ccf","priorQualificationSHA256":"c7c7f4e6a791413cf4b49261364aa080ab422ebc367a7743b8fa7cbd0e712977","priorReviewGatesSHA256":"dd61571aa146e11f3d80d745484fe061af6babeba38c4924002b7dea7177ab77"}
SCR09_PROFILES={"PT":("cda-pt-001","specification/profiles/CDA-PT-001-push-token-protection.md","d474c028669e0a784bfd2d2166e500907c9fd636eebf16030802b8f12aa9715a"),"PM":("cda-pm-001","specification/profiles/CDA-PM-001-push-modes.md","359c28ea46b6127c9b81b37ce2bf0cd20e901ccea0989ae8ca912537f5309de8")}
SCR09_PROJECTION={"operations":["registerPushSubscription","unregisterPushSubscription"],"schemas":["PushSubscription"],"leafCount":223}

def scr09_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR09_BASE,"tree":SCR09_TREE,**SCR09_PINS},"SCR09 predecessor identity")
    require(sha(files[SCR08_POLICY])==SCR09_PINS["scr08PolicySHA256"],"SCR09 predecessor policy drift")
    require(git_blob(files[SCR08_RATIFICATION])=="82794189853dbd8d627d7dee71bfff11142aa5b9" and record==load(files[SCR08_RATIFICATION]),"SCR09 owner record drift")
    f=load(files[SCR08_POLICY])["findings"][0]
    require(f["id"]=="SCR-F015" and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":f["proposedText"],"witnesses":f["witnesses"]}],"SCR09 exact owner wording")
    require(record["ratifiedCommit"]==SCR09_BASE and record["ratifiedTree"]==SCR09_TREE and record["reviewPolicySHA256"]==SCR09_PINS["scr08PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR09 owner scope")
    m=record["migration"];cur=files[SCR08_BR]
    require(m["path"]==SCR08_BR and m["oldSHA256"]==SCR08_BR_PIN and sha(cur)==m["newSHA256"]=="d154aaa3eed76d7f44559f7d736a8e882569d97a1e43614f7de6c737c92e7fd5" and len(m["edits"])==3,"SCR09 migration scope")
    require(cur.count(f["proposedText"].encode())==1,"SCR09 verbatim ratified span")
    prior=dict(files);old=cur
    for ed in reversed(m["edits"]):
        a,b=ed["oldText"].encode(),ed["newText"].encode()
        require(ed["findingID"]=="SCR-F015" and a!=b and b"\n" not in a+b and old.count(b)==1,"SCR09 reverse span")
        old=old.replace(b,a)
    require(sha(old)==SCR08_BR_PIN and len(old.splitlines())==len(cur.splitlines()),"SCR09 previous source bytes")
    forward=old
    for ed in m["edits"]:
        a,b=ed["oldText"].encode(),ed["newText"].encode();require(forward.count(a)==1,"SCR09 forward span");forward=forward.replace(a,b)
    require(forward==cur and [i for i,(a,b) in enumerate(zip(old.splitlines(),cur.splitlines()),1) if a!=b]==[19,37,51],"SCR09 exact changed lines")
    prior[SCR08_BR]=old
    q=load(files[QUALIFICATION]);new=q.pop("q2scr09")
    require(new=={"status":SCR09_STATUS,"inputCommit":SCR09_BASE,"inputTree":SCR09_TREE,"review":"protocol/conformance/traceability/SCR09-REVIEW.md","policy":SCR09_POLICY,"ownerRatification":SCR08_RATIFICATION,"ratifiedFindings":["SCR-F015"],"ratifiedClarificationsCumulative":13,"profileTextUnitsReviewed":86,"originalCandidateReviews":186,"caseAdequacyReviews":40,"projectionLeafUnits":223,"newOwnerReviewFindings":["SCR-F016"],**SCR07_GATE},"SCR09 qualification scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR09_PINS["priorQualificationSHA256"],"SCR09 historic qualification bytes")
    require(git_blob(files[SCR07_GATES])=="f3d9ca4b4f79657ad29c748a31abd998b3c69f5b" and files[SCR07_GATES].count(SCR09_MARKER)==1,"SCR09 exact current gate boundary");prior[SCR07_GATES]=files[SCR07_GATES].split(SCR09_MARKER)[0]
    require(sha(prior[SCR07_GATES])==SCR09_PINS["priorReviewGatesSHA256"],"SCR09 historic gates bytes")
    return prior

def scr09_review(policy,files,ledger):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-09" and policy["status"]==SCR09_STATUS and policy["gate"]==SCR07_GATE,"SCR09 review gate")
    require(policy["profiles"]=={k:{"path":p,"sha256":h} for k,(_,p,h) in SCR09_PROFILES.items()} and all(sha(files[p])==h for _,p,h in SCR09_PROFILES.values()),"SCR09 exact profile pins")
    area={v[0]:k for k,v in SCR09_PROFILES.items()};us=[u for u in ledger["sourceUnits"] if u["document"] in area];byid={u["id"]:u for u in us}
    require(Counter(area[u["document"]] for u in us)=={"PT":29,"PM":57},"SCR09 source inventory")
    rationale=policy["substantiveLineRationale"];require(set(rationale)==set(SCR09_PROFILES),"SCR09 area inventory")
    for k in rationale:
        sub={str(u["line"]) for u in us if area[u["document"]]==k and not u["text"].startswith(("#","**Status:","**Version:","**Date:"))}
        require(set(rationale[k])==sub and all(v.strip() for v in rationale[k].values()),"SCR09 complete substantive lines")
    bindings=[b for b in ledger["currentBindings"] if b["currentSource"]["sourceUnitID"] in byid];require(len(bindings)==186,"SCR09 candidate scope")
    originals={o["id"]:o for o in ledger["obligations"]};rows=[];candidates=[]
    for u in us:
        k=area[u["document"]];reason=rationale[k].get(str(u["line"]));bs=[b for b in bindings if b["currentSource"]["sourceUnitID"]==u["id"]]
        rows.append({"sourceUnitID":u["id"],"area":k,"line":u["line"],"source":u,"originalIDs":sorted(b["obligationID"] for b in bs),"disposition":"AUTHOR_REVIEWED_CONTRACT_CANDIDATE" if reason else "CONTEXT_OR_METADATA","rationale":reason or "Heading or metadata; no independent normative acceptance.","independentReview":"PENDING"})
        for b in bs:
            o=originals[b["obligationID"]];candidates.append({"id":o["id"],"currentSource":b["currentSource"],"reviewedRequirement":o["requirement"],"sourceQuote":o["source"]["quote"],"rationale":reason or "Context; residual semantic review pending.","remaining":o["remaining"],"disposition":"RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(c["id"] for c in candidates)==Counter(b["obligationID"] for b in bindings),"SCR09 candidate conservation")
    scoped={i for g in ledger["requirementFamilies"] if g["id"] in {"REQ-PUSH","REQ-PUSH-MODES"} for i in g["caseIDs"]};w=policy["caseWitnesses"]
    require(scoped==({f"CDA-P{i:03}" for i in range(1,31)}|{f"CDA-T{i:03}" for i in range(1,11)})==set(w) and all(v.strip() for v in w.values()),"SCR09 case scope")
    cases=[{"caseID":c["id"],"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],"remaining":w[c["id"]],"disposition":"PARTIAL_SCOPE","independentReview":"PENDING","actualEvidence":"NOT_RUN"} for c in ledger["caseIndex"] if c["id"] in scoped]
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F016"],"SCR09 finding scope")
    for f in findings:
        require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=scoped and len(f["witnesses"])>=3,"SCR09 finding promotion")
    return rows,candidates,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings]

def scr09_projection(policy,files,machine,previous):
    require(policy["projection"]==SCR09_PROJECTION,"SCR09 projection scope")
    w=load(files[MACHINE["wire"][0]]);a=load(files[MACHINE["openapi"][0]])
    def resolve(x):
        if "$ref" not in x:return x
        ref=x["$ref"];require(ref.startswith("#/components/"),"SCR09 nonlocal ref");v=a
        for k in ref[2:].split("/"):v=v[k]
        return v
    def content(node,c):
        media=c["media"];v=node.get("content",{});require(set(v)==({media} if media else set()),"SCR09 media")
        if media:require(v[media]["schema"]["$ref"]=="#/components/schemas/"+c["schema"],"SCR09 schema ref")
    selected={};paths=set()
    expected={"registerPushSubscription":"200 201 400 401 403 404 409 410 413 414 415 422 429 431 501 503","unregisterPushSubscription":"204 400 401 403 404 410 414 429 431 501 503"}
    for i,x in enumerate(w["operations"]):
        if x["id"] not in expected:continue
        selected[i]=x["id"];paths.add(pointer_escape(x["path"]));o=a["paths"][x["path"]][x["method"].lower()]
        require(o["operationId"]==x["id"] and o["x-cda-optional-capability"]=="push" and set(o["responses"])==set(x["responses"])==set(expected[x["id"]].split()),"SCR09 status crosswalk")
        require(("requestBody" in o)==(x["method"]=="PUT"),"SCR09 bodyless DELETE")
        r=resolve(o.get("requestBody",{}));content(r,x["request"])
        if r:require(r["required"] is True,"SCR09 required PUT body")
        params=[resolve(p) for p in o["parameters"]]
        require(not any(p["in"]=="query" for p in params) and len([p for p in params if p["name"]=="subscriptionID" and p["schema"]["pattern"]=="^[A-Za-z0-9_-]{21}[AQgw]$" and p["required"]])==1,"SCR09 path ID")
        require(len([p for p in params if p["name"]=="Cache-Control" and p["required"] and p["schema"]["const"]=="no-store, no-cache"])==1,"SCR09 request cache")
        for code,c in x["responses"].items():
            v=resolve(o["responses"][code]);content(v,c);h=v["headers"]
            require(h["Cache-Control"]["required"] and h["Cache-Control"]["schema"]["const"]=="no-store","SCR09 response cache")
            require(("WWW-Authenticate" in h)==(code=="401"),"SCR09 challenge class")
            if code=="401":require(h["WWW-Authenticate"]["schema"]["const"]=='CDA-Signature realm="cda-v1"',"SCR09 challenge value")
        require(x["responses"]["410"]["codes"]==["cda.circle_closed"] and x["responses"]["501"]["codes"]==["cda.feature_unavailable"] and x["responses"]["503"]["codes"]==["cda.provider_unavailable"],"SCR09 closure/feature/unavailable projection")
    require(set(selected.values())==set(expected) and len(paths)==1,"SCR09 selected operations")
    p=a["components"]["schemas"]["PushSubscription"];v=p["properties"]
    require(p["additionalProperties"] is False and set(p["required"])==set(v)=={"platform","token","mode"} and v["platform"]["enum"]==["apns","fcm"] and v["mode"]["enum"]==["generic-alert","background-wakeup"] and v["token"]["minLength"]==1 and v["token"]["maxLength"]==4096,"SCR09 closed subscription schema")
    old={r["id"] for r in previous};rows=[]
    for u in machine:
        p=u["jsonPointer"].split("/");k=u["input"]
        take=(k=="wire" and len(p)>2 and p[1]=="operations" and int(p[2]) in selected) or (k=="openapi" and len(p)>2 and ((p[1]=="paths" and p[2] in paths) or p[1:4]==["components","schemas","PushSubscription"]))
        if not take:continue
        require(u["id"] not in old and u["sourceSHA256"]==sha(files[u["path"]]) and u["valueSHA256"]==sha(canonical(u["value"])),"SCR09 unique projection source/value")
        rows.append({"id":u["id"],"input":k,"path":u["path"],"pointer":u["jsonPointer"],"valueSHA256":u["valueSHA256"],"sourceSHA256":u["sourceSHA256"],"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION","rule":"Pinned optional route/status/media/cache or closed subscription shape; decoded bytes, native provenance, authority, actual behavior remain open.","semanticAdequacyAccepted":False,"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(rows)==223 and len({r["id"] for r in rows})==223,"SCR09 projection inventory")
    return rows

def scr09_fixtures(files):
    def f(name):return load(files["protocol/fixtures/"+name+".json"])
    event={"event":"circle.activity"};title="CDA_ACTIVITY_TITLE";body="CDA_ACTIVITY_BODY"
    for mode in ("generic-alert","background-wakeup"):
        alert=mode=="generic-alert";ap=f("push-apns-"+mode);fc=f("push-fcm-"+mode)
        require(set(ap)=={"mode","environment","deviceToken","headers","payload"} and ap["mode"]==mode and ap["environment"]=="production" and bool(re.fullmatch(r"(?:[0-9a-f]{2})+",ap["deviceToken"])),"SCR09 synthetic APNs target")
        require(ap["headers"]=={"apns-topic":"com.example.cda","apns-push-type":"alert" if alert else "background","apns-priority":"5","apns-expiration":"1796145600","apns-collapse-id":"cda-alert" if alert else "cda-wakeup"},"SCR09 synthetic APNs headers")
        require(ap["payload"]=={"aps":{"alert":{"title-loc-key":title,"loc-key":body}} if alert else {"content-available":1},**event},"SCR09 synthetic APNs payload")
        require(set(fc)=={"mode","projectID","message"} and fc["mode"]==mode and fc["projectID"]=="cda-synthetic-project","SCR09 synthetic FCM project")
        android={"priority":"normal","ttl":"3600s","restricted_package_name":"com.example.cda"}
        if alert:android["notification"]={"title_loc_key":title,"body_loc_key":body,"tag":"cda-alert","channel_id":"cda_activity","notification_priority":"PRIORITY_LOW","visibility":"PRIVATE"}
        else:android["collapse_key"]="cda-wakeup"
        require(fc["message"]=={"fid":"SYNTHETIC_FCM_FID_DO_NOT_USE","data":event,"android":android},"SCR09 synthetic FCM payload")
    require(f("push-wakeup")==event and f("push-mode-localization")["keys"]=={title:"New activity",body:"Open the app to check."},"SCR09 fixed event/localization")
    v=f("push-token-protection-vector")
    require(v["status"]=="synthetic-crypto-vector-never-deploy" and v["expectedEnvelopeBytes"]==1+32+12+4098+16==4159 and len(bytes.fromhex(v["testRootHex"]))==32 and len(bytes.fromhex(v["saltHex"]))==32 and len(bytes.fromhex(v["ivHex"]))==12 and bool(re.fullmatch(r"[a-f0-9]{64}",v["expectedEnvelopeSHA256"])),"SCR09 envelope fixture dimensions")
    return {"scope":"SYNTHETIC_FIXTURE_SHAPE_ONLY","nativeMappings":4,"eventAndLocalization":True,"envelopeDimensions":4159,"actualEvidence":"NOT_RUN"}

def build_scr09(e,eh,files):
    policy=load(files[SCR09_POLICY]);record=load(files[SCR08_RATIFICATION]);prior=scr09_prior(files,record,policy)
    out,summary=build_scr08(e,eh,prior);ledger=load(out["ledger.json"]);old=load(out["scr08-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u["document"],u["line"]):u for u in units}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={};source_migrations=[]
    for u in ledger["sourceUnits"]:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        if u["path"]==SCR08_BR:source_migrations.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_REPLACEMENT" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
        elif u["path"]!=SCR07_GATES:require(u["text"]==v["text"] and u["sourceSHA256"]==v["sourceSHA256"],"SCR09 unrelated source drift")
    require(len(source_migrations)==36 and [x["historicalSource"]["line"] for x in source_migrations if x["disposition"]=="OWNER_RATIFIED_LINE_REPLACEMENT"]==[19,37,51],"SCR09 migration line conservation")
    for b in previous:
        s=b["currentSource"];u=byline[(s["document"],s["line"])];quote=s["quote"]
        require(u["path"]==s["path"] and u["text"].count(quote)==1,"SCR09 conserved quote: "+b["obligationID"])
        start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode());end=start+len(quote.encode());require(files[u["path"]][start:end].decode()==quote,"SCR09 exact byte span")
        cur={**s,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if s["path"]==SCR08_BR:
            rebound.append(b["obligationID"]);b={**b,"scr09PreviousSource":s,"scr09MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else "REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F015"])),"ratifiedFindingID":"SCR-F015","currentSource":cur}
        else:require(cur==s,"SCR09 unrelated binding drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==86,"SCR09 binding conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr09PreviousBindings=previous)
    rows,candidates,cases,findings=scr09_review(policy,files,ledger)
    current={u["id"]:u for u in units+machine};previous_proj=old["priorProjectionBindings"];prior_proj=[]
    for r in previous_proj:
        u=current[r["id"]];require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR09 prior projection drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"disposition":"REBOUND_PRIOR_PROJECTION","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(prior_proj)==3877,"SCR09 historical projection conservation")
    projection=scr09_projection(policy,files,machine,prior_proj);fixture=scr09_fixtures(files)
    s4=load(out["scr04-review.json"]);s5=load(out["scr05-review.json"]);s6=load(out["scr06-review.json"]);s7=load(out["scr07-review.json"])
    rlmap={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in s7["rlSourceBindings"]};map8={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in old["sourceMigrations"]}
    a0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{rlmap.get(r["sourceUnitID"],r["sourceUnitID"]) for r in s6["sourceDispositions"]}|{r["sourceUnitID"] for r in s7["sourceDispositions"]}
    a0={map8.get(i,i) for i in a0}|{r["sourceUnitID"] for r in old["sourceDispositions"]};author={id_map.get(i,i) for i in a0}|{r["sourceUnitID"] for r in rows};projected={r["id"] for r in prior_proj+projection}
    require(len(a0)==503 and len(author)==589 and len(projected)==4100 and not author&projected and author|projected<=set(current),"SCR09 disjoint cumulative progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR09 package conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR09 input accepted: "+name)
    for p in (SCR08_BR,SCR08_POLICY,SCR08_RATIFICATION,SCR07_GATES):
        fs=dict(files);fs[p]+=b" ";reject("scr09-drift:"+p,lambda:scr09_prior(fs,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr09-owner-wording-drift",lambda:scr09_prior(files,r,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("line-omission",lambda p:p["substantiveLineRationale"]["PT"].pop("11")),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-T001")),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED"))]:
        p=copy.deepcopy(policy);change(p);reject("scr09-"+name,lambda:scr09_review(p,files,ledger))
    for name,mutation in [("schema-drift",lambda a:a["components"]["schemas"]["PushSubscription"]["properties"]["mode"]["enum"].append("urgent")),("status-drift",lambda a:a["paths"]["/v1/circles/{circleID}/push-subscriptions/{subscriptionID}"]["delete"]["responses"].pop("410"))]:
        fs=dict(files);p=MACHINE["openapi"][0];a=load(fs[p]);mutation(a);fs[p]=canonical_owner_bytes(a);reject("scr09-"+name,lambda:scr09_projection(policy,fs,machine,prior_proj))
    for name,p,mut in [("native-target-fallback","push-fcm-generic-alert",lambda f:f["message"].update(token="legacy")),("silent-visible","push-apns-background-wakeup",lambda f:f["payload"]["aps"].update(alert="bad")),("envelope-drift","push-token-protection-vector",lambda f:f.update(expectedEnvelopeBytes=4158))]:
        fs=dict(files);p="protocol/fixtures/"+p+".json";v=load(fs[p]);mut(v);fs[p]=canonical_owner_bytes(v);reject("scr09-"+name,lambda:scr09_fixtures(fs))
    # F015 design predicates: administrative eligibility does not itself reopen service.
    models=[]
    for inputs,expected in [((True,True,True,True,True,True,True),True),((False,True,True,True,True,True,True),False),((True,False,True,True,True,True,True),False),((True,True,False,True,True,True,True),False),((True,True,True,False,True,True,True),False),((True,True,True,True,False,True,True),False),((True,True,True,True,True,False,True),False),((True,True,True,True,True,True,False),False)]:
        require(all(inputs)==expected,"SCR09 F015 eligibility model")
        models.append({"qualifiedRecoveryFence":inputs[0],"verifiedLatestCut":inputs[1],"trustedTime":inputs[2],"finalizationContract":inputs[3],"terminalFactsAndDeadlinesConserved":inputs[4],"proofAndReservationCustody":inputs[5],"nonReuseConserved":inputs[6],"adminCleanupEligible":expected,"serviceReopened":False,"evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    s={"status":"SCR09_BOUNDED_PUSH_TOKEN_NATIVE_MODES_REVIEW_OPEN","ownerRatifiedFindingsCumulative":13,"profileTextUnitsReviewed":len(rows),"originalCandidateReviews":len(candidates),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"modelWitnessesThisWave":len(models),"projectionLeafUnitsThisWave":len(projection),"projectionByInput":dict(Counter(r["input"] for r in projection)),"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":s,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":SCR08_BR,"excerpt":record["acceptedFindings"][0]["acceptedText"]}],files),"sourceMigrations":source_migrations,"reboundObligationIDs":rebound,"priorProjectionBindings":prior_proj,"projectionDispositions":projection,"fixtureChecks":fixture,"designModelWitnesses":models,"sourceDispositions":rows,"candidateReviews":candidates,"caseReviews":cases,"findings":findings,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr09=s)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"]);ledger.update(summary=summary,t5Summary=t5["summary"],scr09Summary=s)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr09-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr09-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","rationale","independentReview"],([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"]),r["rationale"],r["independentReview"]] for r in rows)),"scr09-projection-dispositions.tsv":tsv(["id","input","pointer","valueSHA256","disposition","independentReview"],([r["id"],r["input"],r["pointer"],r["valueSHA256"],r["disposition"],r["independentReview"]] for r in projection)),"scr09-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr09-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary


# SCR10: reconstruct the exact predecessor inputs before the immutable SCR09 builder.
SCR10_POLICY="protocol/conformance/traceability/scr10-dispositions.json"
SCR09_RATIFICATION="specification/review/cir-f03b4-q2-scr09/OWNER-RATIFICATION.json"
SCR10_BASE="e0f6f02cc430f38fc81a5c31cfdaee9a7584e09e"
SCR10_TREE="b5d6c83d475c67e8530910602482d86b3da86b0b"
SCR10_STATUS="BOUNDED_FORMATION_TRUST_MLS_REVIEW_CANDIDATE"
SCR10_PT="specification/profiles/CDA-PT-001-push-token-protection.md"
SCR10_MARKER=b"\n## Q2-SCR-09 owner ratification and SCR-10 formation/trust/MLS review\n"
SCR10_PINS={'scr09PolicySHA256': 'f60f03adf2fb84138e3d6625d46a6a4d5fa3f8384c944815885d01002c10df7d', 'priorQualificationSHA256': 'e18859e578a595a31850729af3f12b479b741604844de644fb4ed6d29b2b6e00', 'priorReviewGatesSHA256': '8be8924f985d91abfbe90c0e371772767e74d0949631810877e1dac893ed3c2d'}
SCR10_PROFILES={'FP': ('cda-fp-001', 'specification/profiles/CDA-FP-001-circle-formation.md', 'ee81ba3b385716debe42c22147978056b85d1b3ac8402ff2bf547c94726b6e93'), 'MLS': ('cda-mls-001', 'specification/profiles/CDA-MLS-001-circle-mls-profile.md', 'a3aa687710de037fa7877f9f06725583e5e1a1b421598ef1647c0c351f530769')}
SCR10_PROJECTION={"operations":["provisionCircle","confirmCircleActivation","abortCircleFormation"],"schemas":["CircleProvision","ActivationConfirmation","CircleStatus"],"leafCount":444}

def scr10_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR10_BASE,"tree":SCR10_TREE,**SCR10_PINS},"SCR10 predecessor identity")
    require(sha(files[SCR09_POLICY])==SCR10_PINS["scr09PolicySHA256"],"SCR10 previous policy drift")
    require(sha(files[SCR09_RATIFICATION])=="c302b7745c116cb90947e64a8e362ec3c1f757966c5222dd382891aa6c51a657" and record==load(files[SCR09_RATIFICATION]),"SCR10 owner bytes")
    f=load(files[SCR09_POLICY])["findings"][0]
    require(f["id"]=="SCR-F016" and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":f["proposedText"],"witnesses":f["witnesses"]}],"SCR10 exact approved wording")
    require(record["ratifiedCommit"]==SCR10_BASE and record["ratifiedTree"]==SCR10_TREE and record["reviewPolicySHA256"]==SCR10_PINS["scr09PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR10 owner scope")
    a=f["sourceRefs"][0]["excerpt"];b=a+" "+f["proposedText"];cur=files[SCR10_PT];m=record["migration"]
    require(m=={"path":SCR10_PT,"oldSHA256":SCR09_PROFILES["PT"][2],"newSHA256":sha(cur),"edits":[{"findingID":"SCR-F016","oldText":a,"newText":b}]} and cur.count(b.encode())==1,"SCR10 exact PT migration")
    old=cur.replace(b.encode(),a.encode());require(sha(old)==m["oldSHA256"] and old.count(a.encode())==1 and old.replace(a.encode(),b.encode())==cur,"SCR10 reversible source bytes")
    require(len(old.splitlines())==len(cur.splitlines()) and [i for i,(x,y) in enumerate(zip(old.splitlines(),cur.splitlines()),1) if x!=y]==[11],"SCR10 exact changed source line")
    prior={**files,SCR10_PT:old};q=load(files[QUALIFICATION]);new=q.pop("q2scr10")
    require(new=={"status":SCR10_STATUS,"inputCommit":SCR10_BASE,"inputTree":SCR10_TREE,"review":"protocol/conformance/traceability/SCR10-REVIEW.md","policy":SCR10_POLICY,"ownerRatification":SCR09_RATIFICATION,"ratifiedFindings":["SCR-F016"],"ratifiedClarificationsCumulative":14,"profileTextUnitsReviewed":305,"originalCandidateReviews":217,"caseAdequacyReviews":52,"projectionLeafUnits":444,"newOwnerReviewFindings":["SCR-F017"],**SCR07_GATE},"SCR10 qualification scope")
    require(sha(files[QUALIFICATION])=="fb27e794006d3bd12c58fef98130cffea7c8dea21d531720af5b55f872c8eaa5","SCR10 exact current qualification bytes")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR10_PINS["priorQualificationSHA256"],"SCR10 historic qualification bytes")
    require(sha(files[SCR07_GATES])=="3d0287f2cef4a03368d6d9c4b303c628c7507f6f6e42e98772f8f8f167147f69" and files[SCR07_GATES].count(SCR10_MARKER)==1,"SCR10 exact current gate bytes")
    prior[SCR07_GATES]=files[SCR07_GATES].split(SCR10_MARKER)[0];require(sha(prior[SCR07_GATES])==SCR10_PINS["priorReviewGatesSHA256"],"SCR10 historic gate bytes")
    return prior

def scr10_review(policy,files,ledger):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-10" and policy["status"]==SCR10_STATUS and policy["gate"]==SCR07_GATE,"SCR10 review gate")
    require(policy["profiles"]=={k:{"path":p,"sha256":h} for k,(_,p,h) in SCR10_PROFILES.items()} and all(sha(files[p])==h for _,p,h in SCR10_PROFILES.values()),"SCR10 profile pins")
    area={v[0]:k for k,v in SCR10_PROFILES.items()};us=[u for u in ledger["sourceUnits"] if u["document"] in area];byid={u["id"]:u for u in us}
    require(Counter(area[u["document"]] for u in us)=={"FP":261,"MLS":44},"SCR10 source inventory")
    rationale=policy["substantiveLineRationale"];require(set(rationale)==set(SCR10_PROFILES),"SCR10 review areas")
    for k in rationale:
        sub={str(u["line"]) for u in us if area[u["document"]]==k};require(set(rationale[k])<=sub and all(v.strip() for v in rationale[k].values()),"SCR10 invalid review line")
        for u in us:
            if area[u["document"]]==k and str(u["line"]) not in rationale[k]:require(u["text"].startswith(("#","**Status:","**Version:","**Profile ID:","**Date:","**Edition:","**Source lineage:","RFC 9420")),"SCR10 undisposed line")
    bindings=[b for b in ledger["currentBindings"] if b["currentSource"]["sourceUnitID"] in byid];require(len(bindings)==217,"SCR10 candidate scope")
    originals={o["id"]:o for o in ledger["obligations"]};rows=[];candidates=[]
    for u in us:
        k=area[u["document"]];reason=rationale[k].get(str(u["line"]));bs=[b for b in bindings if b["currentSource"]["sourceUnitID"]==u["id"]]
        rows.append({"sourceUnitID":u["id"],"area":k,"line":u["line"],"source":u,"originalIDs":sorted(b["obligationID"] for b in bs),"disposition":"AUTHOR_REVIEWED_CONTRACT_CANDIDATE" if reason else "CONTEXT_OR_METADATA","rationale":reason or "Heading, metadata or reference; no independent normative acceptance.","independentReview":"PENDING"})
        for b in bs:
            o=originals[b["obligationID"]];candidates.append({"id":o["id"],"currentSource":b["currentSource"],"reviewedRequirement":o["requirement"],"sourceQuote":o["source"]["quote"],"rationale":reason or "Context; residual semantic review pending.","remaining":o["remaining"],"disposition":"RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(c["id"] for c in candidates)==Counter(b["obligationID"] for b in bindings),"SCR10 candidate conservation")
    scoped={i for g in ledger["requirementFamilies"] if g["id"] in {"REQ-FORMATION","REQ-BOOTSTRAP","REQ-MLS"} for i in g["caseIDs"]};w=policy["caseWitnesses"]
    require(len(scoped)==52 and scoped==set(w) and all(v.strip() for v in w.values()),"SCR10 case scope")
    cases=[{"caseID":c["id"],"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],"remaining":w[c["id"]],"disposition":"PARTIAL_SCOPE","independentReview":"PENDING","actualEvidence":"NOT_RUN"} for c in ledger["caseIndex"] if c["id"] in scoped]
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F017"],"SCR10 finding scope")
    for f in findings:require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=scoped and len(f["witnesses"])>=3,"SCR10 finding promotion")
    return rows,candidates,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings]

def scr10_projection(policy,files,machine,previous):
    require(policy["projection"]==SCR10_PROJECTION,"SCR10 projection scope")
    w=load(files[MACHINE["wire"][0]]);a=load(files[MACHINE["openapi"][0]])
    def resolve(x):
        if "$ref" not in x:return x
        ref=x["$ref"];require(ref.startswith("#/components/"),"SCR10 nonlocal ref");v=a
        for k in ref[2:].split("/"):v=v[k]
        return v
    def content(node,c):
        media=c["media"];v=node.get("content",{});require(set(v)==({media} if media else set()),"SCR10 media")
        if media:require(v[media]["schema"]["$ref"]=="#/components/schemas/"+c["schema"],"SCR10 schema ref")
    selected={};paths=set();expected={"provisionCircle":"200 201 400 401 403 404 409 410 413 414 415 422 429 431 503","confirmCircleActivation":"200 202 400 401 403 404 409 410 413 414 415 429 431 503","abortCircleFormation":"200 400 401 403 404 409 410 413 414 415 429 431 503"}
    for i,x in enumerate(w["operations"]):
        if x["id"] not in expected:continue
        selected[i]=x["id"];paths.add(pointer_escape(x["path"]));o=a["paths"][x["path"]][x["method"].lower()]
        require(o["operationId"]==x["id"] and set(o["responses"])==set(x["responses"])==set(expected[x["id"]].split()),"SCR10 status crosswalk")
        r=resolve(o["requestBody"]);content(r,x["request"]);require(r["required"] is True and x["request"]["schema"]==("CircleProvision" if x["id"]=="provisionCircle" else "ActivationConfirmation"),"SCR10 formation body")
        params=[resolve(p) for p in o["parameters"]];require(not any(p["in"]=="query" for p in params) and len([p for p in params if p["name"]=="circleID" and p["required"] and p["schema"]["pattern"]=="^[A-Za-z0-9_-]{21}[AQgw]$"])==1,"SCR10 path/query")
        require(len([p for p in params if p["name"]=="Cache-Control" and p["required"] and p["schema"]["const"]=="no-store, no-cache"])==1,"SCR10 request cache")
        for code,c in x["responses"].items():
            v=resolve(o["responses"][code]);content(v,c);h=v["headers"]
            require(h["Cache-Control"]["required"] and h["Cache-Control"]["schema"]["const"]=="no-store","SCR10 response cache")
            require(("WWW-Authenticate" in h)==(code=="401"),"SCR10 challenge class")
            if code=="401":require(h["WWW-Authenticate"]["schema"]["const"]=='CDA-Signature realm="cda-v1"' and h["WWW-Authenticate"]["required"],"SCR10 challenge value")
        require(x["responses"]["410"]["codes"]==["cda.formation_aborted","cda.formation_expired","cda.circle_closed"] and x["responses"]["503"]["codes"]==["cda.provider_unavailable"],"SCR10 terminal status projection")
        conflict={"provisionCircle":["cda.circle_conflict"],"confirmCircleActivation":["cda.roster_commitment_conflict"],"abortCircleFormation":["cda.formation_already_active","cda.roster_commitment_conflict"]}
        require(x["responses"]["409"]["codes"]==conflict[x["id"]],"SCR10 conflict projection")
    require(set(selected.values())==set(expected) and len(paths)==3,"SCR10 selected operations")
    schemas=a["components"]["schemas"];fields={"CircleProvision":"formationProfile circleID formationID providerOrigin creatorMemberID issuedAt expiresAt roster formationContextCommitment rosterCommitment","ActivationConfirmation":"formationID rosterCommitment","CircleStatus":"circleID state rosterCommitment rosterSize confirmationsReceived formationID expiresAt formationOutcome"}
    for k,names in fields.items():
        v=schemas[k];require(v["additionalProperties"] is False and set(v["required"])==set(v["properties"])==set(names.split()),"SCR10 exact fields "+k)
        for p in v["properties"]:
            if p in {"circleID","formationID","creatorMemberID"}:require(v["properties"][p]["pattern"]=="^[A-Za-z0-9_-]{21}[AQgw]$","SCR10 ID shape")
            if p in {"rosterCommitment","formationContextCommitment"}:require(v["properties"][p]["pattern"]=="^[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$","SCR10 digest shape")
            if p in {"issuedAt","expiresAt"}:require(v["properties"][p]["minimum"]==0 and v["properties"][p]["maximum"]==253402300799,"SCR10 UTC bound")
    p=schemas["CircleProvision"]["properties"];require(p["formationProfile"]["const"]=="cda-formation-async-v1" and p["roster"]["minItems"]==2 and p["roster"]["maxItems"]==8,"SCR10 profile/roster bounds")
    st=schemas["CircleStatus"];p=st["properties"];require(p["state"]["enum"]==["pending","active","closed"] and p["formationOutcome"]["enum"]==["pending","activated","aborted","expired"] and (p["rosterSize"]["minimum"],p["rosterSize"]["maximum"],p["confirmationsReceived"]["minimum"],p["confirmationsReceived"]["maximum"])==(2,8,0,8),"SCR10 status scalar projection")
    require(st["allOf"]==[{"if":{"properties":{"state":{"const":s}}},"then":{"properties":{"formationOutcome":o}}} for s,o in [("pending",{"const":"pending"}),("active",{"const":"activated"}),("closed",{"enum":["activated","aborted","expired"]})]],"SCR10 status outcome condition")
    old={r["id"] for r in previous};rows=[]
    for u in machine:
        p=u["jsonPointer"].split("/");k=u["input"]
        take=(k=="wire" and len(p)>2 and p[1]=="operations" and int(p[2]) in selected) or (k=="openapi" and len(p)>2 and ((p[1]=="paths" and p[2] in paths) or (p[1:3]==["components","schemas"] and p[3] in fields)))
        if not take:continue
        require(u["id"] not in old and u["sourceSHA256"]==sha(files[u["path"]]) and u["valueSHA256"]==sha(canonical(u["value"])),"SCR10 exact projection identity")
        rows.append({"id":u["id"],"input":k,"path":u["path"],"pointer":u["jsonPointer"],"valueSHA256":u["valueSHA256"],"sourceSHA256":u["sourceSHA256"],"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION","rule":"Pinned formation route/status/media/cache or closed record and lexical/time/status projection; actual parser, authority, cross-field temporal/state and native/MLS behavior open.","semanticAdequacyAccepted":False,"independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(rows)==444 and Counter(r["input"] for r in rows)=={"openapi":284,"wire":160} and len({r["id"] for r in rows})==444,"SCR10 projection inventory")
    return rows

def scr10_index(policy,files):
    p=MACHINE["formation-admission"][0];v=load(files[p]);require(policy["admissionIndexSHA256"]=="d43e53bc18dffcc9c00350a0e62deb8662a68d5a6f3706c29d693a9de71671e5" and sha(files[p])==policy["admissionIndexSHA256"],"SCR10 admission index identity")
    for k,m in v["shapeLibraries"].items():require(git_blob(files["protocol/formation/"+m["path"]])==m["blob"],"SCR10 exact F02 library "+k)
    t=v["time"];require((t["humanSeconds"],t["pairMonotonicSeconds"],t["finalizationSeconds"],t["futureToleranceFormationSeconds"],t["terminalProofGraceSeconds"],t["terminalMaxNonceExpiryOffsetFromE"],t["requiredCleanupRepresentabilityOffsetFromE"],t["maxUTCSecond"])==(604800,1800,86400,0,300,600,601,253402300799),"SCR10 time domains")
    b=v["binary"];require((b["keyPackage"]["wireFormat"],b["keyPackage"]["maxBytes"],b["welcome"]["wireFormat"],b["welcome"]["maxBytes"])==(5,8192,3,65536) and b["keyPackage"]["wholeMLSMessage"] and b["welcome"]["wholeMLSMessage"] and b["welcome"]["commonExactBytes"] and b["epochAuthenticator"]["privateLocalOnly"] and b["epochAuthenticator"]["hashAgain"] is False and b["mlsEpoch"]["const"]=="1","SCR10 binary boundaries")
    s=v["state"];require(s["keyPackage"]["offerRevision"]==1 and s["keyPackage"]["renewalWithinAttempt"] is False and s["keyPackage"]["durableConsumeIntent"] and s["localStopSticky"] and s["terminalFactsSticky"] and s["automaticCredentialDiscardAtEPlusGrace"] is False and s["exposureFlags"]==["RExp","PExp","AExp","U"] and s["replay"]["maxAcceptedIDs"]==1024,"SCR10 one-use/custody gates")
    r=s["activationRendezvous"];require((r["preEAttemptBudget"],r["maxAttemptsPerForegroundEpisode"],r["afterEMaxAttemptsPerEpisode"])==(64,12,8) and r["afterEUserRequestedOnly"] and r["automaticLeave"] is False and r["automaticAfterStop"] is False,"SCR10 rendezvous bounds")
    x=v["assurance"]["exporter"];require(x["label"]=="CIR/async/1/readiness" and x["length"]==32 and x["fromActualVerifiedEpoch"]==1 and x["groupWideDerivation"] and x["exclusivePerMemberProof"] is False and x["registryStatus"]=="OPEN","SCR10 exporter scope")
    p=v["product"];require(p["batchWireAuthorized"] is False and p["newRestOperations"]==0 and p["recovery"]["lostPhoneSameCircle"]=="BLOCKED_CR02" and p["recovery"]["cfw13"]=="NOT_RUN_BLOCKED_BY_CR02" and p["maxExampleAt8"]=={"QR":14,"humanPairs":7,"protectedEnvelopes":112},"SCR10 native product boundary")
    require(v["qualification"]["actualMLS"]==v["qualification"]["actualNativeAndProvider"]=="NOT_RUN" and v["qualification"]["independentCrypto"]=="OPEN","SCR10 no qualification promotion")
    return {"scope":"SELECTED_FORMATION_ADMISSION_INDEX_PREDICATES_ONLY","actualEvidence":"NOT_RUN","indexSHA256":sha(files[MACHINE["formation-admission"][0]]),"shapeLibraryBlobsVerified":2,"independentReview":"PENDING"}

def build_scr10(e,eh,files):
    policy=load(files[SCR10_POLICY]);record=load(files[SCR09_RATIFICATION]);prior=scr10_prior(files,record,policy)
    out,summary=build_scr09(e,eh,prior);ledger=load(out["ledger.json"]);old=load(out["scr09-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u["document"],u["line"]):u for u in units}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={};source_migrations=[]
    oldbyid={u["id"]:u for u in ledger["sourceUnits"]}
    for u in ledger["sourceUnits"]:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        if u["path"]==SCR10_PT:source_migrations.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_APPEND" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
        elif u["path"]!=SCR07_GATES:require(u["text"]==v["text"] and u["sourceSHA256"]==v["sourceSHA256"],"SCR10 unrelated source drift")
    require(len(source_migrations)==29 and [x["historicalSource"]["line"] for x in source_migrations if x["disposition"]=="OWNER_RATIFIED_LINE_APPEND"]==[11],"SCR10 migration line conservation")
    for b in previous:
        s=b["currentSource"];u=byline[(s["document"],s["line"])];quote=s["quote"];ou=oldbyid[s["sourceUnitID"]]
        require(u["path"]==s["path"] and u["text"].startswith(ou["text"]),"SCR10 old line not preserved: "+b["obligationID"])
        # Preserve the old offset within the identical prefix, even if the approved append repeats a quote.
        start=u["byteStart"]+s["byteStart"]-ou["byteStart"];end=start+len(quote.encode());require(files[u["path"]][start:end].decode()==quote,"SCR10 exact prior quote span")
        cur={**s,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if s["path"]==SCR10_PT:
            rebound.append(b["obligationID"]);b={**b,"scr10PreviousSource":s,"scr10MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else "REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F016"])),"ratifiedFindingID":"SCR-F016","currentSource":cur}
        else:require(cur==s,"SCR10 unrelated binding drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==108,"SCR10 binding conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr10PreviousBindings=previous)
    rows,candidates,cases,findings=scr10_review(policy,files,ledger)
    current={u["id"]:u for u in units+machine};previous_proj=old["priorProjectionBindings"]+old["projectionDispositions"];prior_proj=[]
    for r in previous_proj:
        u=current[r["id"]];require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR10 prior projection drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"disposition":"REBOUND_PRIOR_PROJECTION","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(prior_proj)==4100,"SCR10 historical projection conservation")
    projection=scr10_projection(policy,files,machine,prior_proj);index=scr10_index(policy,files)
    s4=load(out["scr04-review.json"]);s5=load(out["scr05-review.json"]);s6=load(out["scr06-review.json"]);s7=load(out["scr07-review.json"]);s8=load(out["scr08-review.json"])
    rlmap={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in s7["rlSourceBindings"]};map8={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in s8["sourceMigrations"]};map9={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in old["sourceMigrations"]}
    a0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{rlmap.get(r["sourceUnitID"],r["sourceUnitID"]) for r in s6["sourceDispositions"]}|{r["sourceUnitID"] for r in s7["sourceDispositions"]}
    a0={map8.get(i,i) for i in a0}|{r["sourceUnitID"] for r in s8["sourceDispositions"]};a0={map9.get(i,i) for i in a0}|{r["sourceUnitID"] for r in old["sourceDispositions"]};author={id_map.get(i,i) for i in a0}|{r["sourceUnitID"] for r in rows};projected={r["id"] for r in prior_proj+projection}
    require(len(a0)==589 and len(author)==894 and len(projected)==4544 and not author&projected and author|projected<=set(current),"SCR10 disjoint cumulative progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR10 package conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR10 input accepted: "+name)
    for p in (SCR10_PT,SCR09_POLICY,SCR09_RATIFICATION,QUALIFICATION,SCR07_GATES):
        fs=dict(files);fs[p]+=b" ";reject("scr10-drift:"+p,lambda:scr10_prior(fs,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr10-owner-wording-drift",lambda:scr10_prior(files,r,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("line-omission",lambda p:p["substantiveLineRationale"]["FP"].pop("9")),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-M016")),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED"))]:
        p=copy.deepcopy(policy);change(p);reject("scr10-"+name,lambda:scr10_review(p,files,ledger))
    for name,mutation in [("roster-bound-drift",lambda a:a["components"]["schemas"]["CircleProvision"]["properties"]["roster"].update(maxItems=9)),("outcome-drift",lambda a:a["components"]["schemas"]["CircleStatus"]["allOf"].clear()),("status-drift",lambda a:a["paths"]["/v1/circles/{circleID}/activation"]["post"]["responses"].pop("202"))]:
        fs=dict(files);p=MACHINE["openapi"][0];a=load(fs[p]);mutation(a);fs[p]=canonical_owner_bytes(a);reject("scr10-"+name,lambda:scr10_projection(policy,fs,machine,prior_proj))
    fs=dict(files);p=MACHINE["formation-admission"][0];a=load(fs[p]);a["state"]["keyPackage"]["renewalWithinAttempt"]=True;fs[p]=canonical_owner_bytes(a);reject("scr10-index-drift",lambda:scr10_index(policy,fs))
    # F016 representation-only decision after the pre-existing gates. No native registration probe or provider execution.
    models=[]
    def apns_ok(t):return 1<=len(t.encode())<=4096 and re.fullmatch(r"(?:[0-9a-f]{2})+",t) is not None
    for token,expected in [("00",True),("ab09",True),("a",False),("AB",False),("zz",False),("",False),("ab"*2048,True),("ab"*2049,False),("00\n",False)]:
        require(apns_ok(token)==expected,"SCR10 F016 syntax model");models.append({"tokenClass":"synthetic-only","utf8Bytes":len(token.encode()),"canonicalAPNs":expected,"representationDigest":sha(token.encode()),"scope":"SYNTAX_ONLY_EXISTING_GATES_SEPARATE","nativeProvenanceEstablished":False,"evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    s={"status":"SCR10_BOUNDED_FORMATION_TRUST_MLS_REVIEW_OPEN","ownerRatifiedFindingsCumulative":14,"profileTextUnitsReviewed":len(rows),"originalCandidateReviews":len(candidates),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"modelWitnessesThisWave":len(models),"projectionLeafUnitsThisWave":len(projection),"projectionByInput":dict(Counter(r["input"] for r in projection)),"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":s,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":SCR10_PT,"excerpt":record["acceptedFindings"][0]["acceptedText"]}],files),"sourceMigrations":source_migrations,"reboundObligationIDs":rebound,"priorProjectionBindings":prior_proj,"projectionDispositions":projection,"admissionIndexChecks":index,"designModelWitnesses":models,"sourceDispositions":rows,"candidateReviews":candidates,"caseReviews":cases,"findings":findings,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr10=s)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"]);ledger.update(summary=summary,t5Summary=t5["summary"],scr10Summary=s)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr10-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr10-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","rationale","independentReview"],([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"]),r["rationale"],r["independentReview"]] for r in rows)),"scr10-projection-dispositions.tsv":tsv(["id","input","pointer","valueSHA256","disposition","independentReview"],([r["id"],r["input"],r["pointer"],r["valueSHA256"],r["disposition"],r["independentReview"]] for r in projection)),"scr10-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr10-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary


# SCR11 preserves the qualified SCR10 report and advances only explicitly ratified MLS source bytes.
SCR11_POLICY="protocol/conformance/traceability/scr11-dispositions.json"
SCR10_RATIFICATION="specification/review/cir-f03b4-q2-scr10/OWNER-RATIFICATION.json"
SCR11_BASE="7f9aaeb31cc8e36e950095f4d18d276f1f9e687b"
SCR11_TREE="ba03470dca495023570855c6c059fcb8993058d9"
SCR11_STATUS="BOUNDED_CORE_CROSS_PROFILE_REVIEW_CANDIDATE"
SCR11_MLS=SCR10_PROFILES["MLS"][1]
SCR11_CORE="specification/CDA-0001-circle-delivery-api.md"
SCR11_INDEX=MACHINE["formation-admission"][0]
SCR11_MARKER=b"\n## Q2-SCR-10 owner ratification and SCR-11 Core/cross-profile review\n"
SCR11_PINS={'scr10PolicySHA256': '19fc5c4972150b0232fb06c09cca81992e74473fe60b1db84b94afcc2b1f403a', 'priorQualificationSHA256': 'fb27e794006d3bd12c58fef98130cffea7c8dea21d531720af5b55f872c8eaa5', 'priorReviewGatesSHA256': '3d0287f2cef4a03368d6d9c4b303c628c7507f6f6e42e98772f8f8f167147f69'}
SCR11_CURRENT_PINS={'protocol/conformance/qualification-status.json': 'a4987a1301b55e5510379de01a20b3d0add6240afe8487dc2919bb26b853c90d', 'specification/REVIEW-GATES.md': 'eee63e46a76de758d2dc2a3e240b21ec5df378ea5f6c6d3f486e8db0bff7bf35', 'specification/profiles/CDA-MLS-001-circle-mls-profile.md': '36f923169667ccef95e8951f7e9f8a9843c4601a1c253d79cb133a083e0b14d5', 'specification/review/cir-f03b4-q2-scr10/OWNER-RATIFICATION.json': '341fc354516d4b6194c54e8081b2550a34f3d7bdac452801d36ca25dc1505a13'}
SCR11_CORE_PIN="5eccf92b5618c067ed1f6b57653a6027823e9e23b1c96ba1da07b4c6264cf9ee"
SCR11_INDEX_PIN="d43e53bc18dffcc9c00350a0e62deb8662a68d5a6f3706c29d693a9de71671e5"


def scr11_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR11_BASE,"tree":SCR11_TREE,**SCR11_PINS},"SCR11 predecessor identity")
    require(sha(files[SCR10_POLICY])==SCR11_PINS["scr10PolicySHA256"],"SCR11 prior policy drift")
    for p,h in SCR11_CURRENT_PINS.items():require(sha(files[p])==h,"SCR11 exact current source drift: "+p)
    f=load(files[SCR10_POLICY])["findings"][0]
    require(record==load(files[SCR10_RATIFICATION]) and f["id"]=="SCR-F017" and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":f["proposedText"],"witnesses":f["witnesses"]}],"SCR11 exact owner wording")
    require(record["ratifiedCommit"]==SCR11_BASE and record["ratifiedTree"]==SCR11_TREE and record["reviewPolicySHA256"]==SCR11_PINS["scr10PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR11 owner scope")
    m=record["migration"];cur=files[SCR11_MLS];old=cur
    require(m["path"]==SCR11_MLS and m["oldSHA256"]==SCR10_PROFILES["MLS"][2] and m["newSHA256"]==sha(cur) and len(m["edits"])==3 and cur.count(f["proposedText"].encode())==1,"SCR11 migration scope")
    for ed in reversed(m["edits"]):
        a,b=ed["oldText"].encode(),ed["newText"].encode();require(ed["findingID"]=="SCR-F017" and a!=b and b"\n" not in a+b and old.count(b)==1,"SCR11 reverse span");old=old.replace(b,a)
    require(sha(old)==m["oldSHA256"],"SCR11 original MLS bytes")
    forward=old
    for ed in m["edits"]:
        a,b=ed["oldText"].encode(),ed["newText"].encode();require(forward.count(a)==1,"SCR11 forward span");forward=forward.replace(a,b)
    require(forward==cur and len(old.splitlines())==len(cur.splitlines()) and [i for i,(a,b) in enumerate(zip(old.splitlines(),cur.splitlines()),1) if a!=b]==[36,52,70],"SCR11 exact changed lines")
    prior={**files,SCR11_MLS:old};q=load(files[QUALIFICATION]);new=q.pop("q2scr11")
    require(new=={"status":SCR11_STATUS,"inputCommit":SCR11_BASE,"inputTree":SCR11_TREE,"review":"protocol/conformance/traceability/SCR11-REVIEW.md","policy":SCR11_POLICY,"ownerRatification":SCR10_RATIFICATION,"ratifiedFindings":["SCR-F017"],"ratifiedClarificationsCumulative":15,"coreTextUnitsReviewed":374,"structuredIndexUnitsReviewed":224,"originalCandidateReviews":77,"caseAdequacyReviews":22,"newOwnerReviewFindings":["SCR-F018","SCR-F019"],**SCR07_GATE},"SCR11 qualification scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR11_PINS["priorQualificationSHA256"],"SCR11 prior qualification bytes")
    require(files[SCR07_GATES].count(SCR11_MARKER)==1,"SCR11 gates boundary");prior[SCR07_GATES]=files[SCR07_GATES].split(SCR11_MARKER)[0]
    require(sha(prior[SCR07_GATES])==SCR11_PINS["priorReviewGatesSHA256"],"SCR11 prior review gates bytes")
    return prior


def scr11_index_checks(v):
    k=v["keyAdmission"];x=k["X25519"];ed=k["Ed25519"];sig=ed["formationSignature"]
    require(x["decodedBytes"]==32 and int(x["canonicalUnsignedLittleEndianLessThan"])==2**255-19 and x["highBitZero"] is True and x["rejectNonminimalBeforePinOrHash"] is True and x["qualifiedLowOrderAndAllZeroDHRejection"] is True and len(set(x["fields"]))==6,"SCR11 X25519 outer admission")
    require(ed["publicBytes"]==32 and ed["signatureBytes"]==64 and ed["uniqueAcrossAllMembersAndRoles"] is True and ed["initialSigningRoles"]==["CDA","MLS","formation"] and sig["mode"]=="PureEd25519" and int(sig["L"])==2**252+27742317777372353535851937790883648493 and sig["unchangedPreimage"]=="CIR/async/1/sign/<type> ASCII || NUL || JCS_UTF8(body)" and len(set(sig["fields"]))==7,"SCR11 Ed25519 outer admission")
    t=v["time"];p=t["firstProvision"]
    require(p=={"predicates":["E-F=86400","F<=trusted now<E","E+601<=maxUTCSecond"],"semanticError":422,"validElapsedInterval":410,"unavailableHorizonOrAuthority":503,"afterApplicableProofBeforeReservation":True} and t["terminalMaxNonceExpiryOffsetFromE"]==t["terminalProofGraceSeconds"]+t["httpSignatureMaxExpiresMinusNow"] and t["requiredCleanupRepresentabilityOffsetFromE"]==t["terminalMaxNonceExpiryOffsetFromE"]+1,"SCR11 formation horizon")
    s=v["state"];r=s["replay"];q=s["activationRendezvous"]
    require(s["safeDiscard"]=="!RExp && !PExp && !AExp && !U" and s["retainOnStop"]=="RExp || PExp || AExp || U" and s["automaticCredentialDiscardAtEPlusGrace"] is False and s["localStopSticky"] is True and s["terminalFactsSticky"] is True,"SCR11 exposure retention")
    require(r["exactEligibleDuplicateNoCharge"] is True and r["exactCachedResponseAfterPhaseAdvance"] is True and r["nonReadyRewrap"] is False and r["readyRelayPreservesOriginalStatement"] is True and r["untrustedOrOutOfOrderNoAllocation"] is True and r["conflictingAuthenticatedBytes"]=="sticky halt" and r["postStopOnlyPreviouslyPreparedAuthorizedAdvisory"] is True,"SCR11 replay gate")
    require(q["noncreatorAfterG03BeforeKnownProvision"] is True and q["creatorFirstValidatedProvisionRequired"] is True and q["freshHTTPProofEachRetry"] is True and q["genericUnknownProofIsNotNonexistence"] is True and q["lateOnlyPreviouslyExposedExactRequest"] is True and q["automaticAfterStop"] is False and q["automaticLeave"] is False and q["persistNextNotBeforeAcrossEpisodes"] is True,"SCR11 activation gate")
    a=v["assurance"];require(a["signer"]==dict.fromkeys(["exactReadyBody","pinnedFormationEd25519Signature","oneUniqueSignerPerMemberID","completeInitialRoster","localNonrollbackLock"],True) and a["localActivation"]==["G01 full intended binding","G02 verified real epoch1 MLS","G03 complete distinct signed readiness","own CDA confirmation exposed","matching authenticated CDA Active","not stopped, conflicting or closed"] and a["exporter"]["groupWideDerivation"] is True and a["exporter"]["exclusivePerMemberProof"] is False and a["qualification"]=="INDEPENDENT_CRYPTO_AND_ACTUAL_ENGINE_NOT_RUN","SCR11 assurance gate")
    p=v["product"];n=8;require(p["maxExampleAt8"]=={"humanPairs":n-1,"QR":2*(n-1),"protectedEnvelopes":(n+8)*(n-1)} and p["batchWireAuthorized"] is False and p["newRestOperations"]==0 and p["recovery"]["cloudDocumentRestoreNotMembership"] is True and p["recovery"]["lostPhoneSameCircle"]=="BLOCKED_CR02" and p["recovery"]["cfw13"]=="NOT_RUN_BLOCKED_BY_CR02","SCR11 product scope")
    return {"scope":"SELECTED_ADMISSION_INDEX_CROSSCHECKS_ONLY","actualEvidence":"NOT_RUN","independentReview":"PENDING","checks":["X25519 outer encoding arithmetic","Ed25519 scalar/order/role separation","first provision and terminal horizon","exposure retention","replay restrictions","activation rendezvous","readiness nonexclusive proof","product counts and recovery exclusion"]}


def scr11_review(policy,files,ledger,skip):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-11" and policy["status"]==SCR11_STATUS and policy["gate"]==SCR07_GATE,"SCR11 review gate")
    require(policy["core"]=={"path":SCR11_CORE,"sha256":SCR11_CORE_PIN,"priorReviewedLines":26,"newLines":374} and sha(files[SCR11_CORE])==SCR11_CORE_PIN,"SCR11 Core source pin")
    us=[u for u in ledger["sourceUnits"] if u["document"]=="cda-0001" and u["id"] not in skip];require(len(us)==374 and len(skip)==26,"SCR11 Core line scope")
    byid={u["id"]:u for u in us};bindings=[b for b in ledger["currentBindings"] if b["currentSource"]["sourceUnitID"] in byid];require(len(bindings)==77,"SCR11 candidate scope")
    original={o["id"]:o for o in ledger["obligations"]};rows=[];candidates=[];ranges=policy["coreLineRanges"]
    require(all(type(a) is int and type(b) is int and 1<=a<=b and r.strip() for a,b,r in ranges),"SCR11 review range shape")
    for u in us:
        rs=[r for a,b,r in ranges if a<=u["line"]<=b];require(len(rs)==1,"SCR11 missing/overlapping line review: "+str(u["line"]))
        reason=rs[0];bs=[b for b in bindings if b["currentSource"]["sourceUnitID"]==u["id"]];ids=sorted(b["obligationID"] for b in bs)
        context=u["text"].startswith(("#","|---")) or u["line"]<=14 or 548<=u["line"]<=563 or 601<=u["line"]<=603
        rows.append({"sourceUnitID":u["id"],"area":"CORE","line":u["line"],"source":u,"originalIDs":ids,"disposition":"CONTEXT_OR_METADATA" if context else "AUTHOR_REVIEWED_CONTRACT_CANDIDATE","rationale":reason,"independentReview":"PENDING"})
        for b in bs:
            o=original[b["obligationID"]];candidates.append({"id":o["id"],"currentSource":b["currentSource"],"reviewedRequirement":o["requirement"],"sourceQuote":o["source"]["quote"],"rationale":reason,"remaining":o["remaining"],"disposition":"RETAIN_CANDIDATE_WITH_LINE_RESIDUALS","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(Counter(c["id"] for c in candidates)==Counter(b["obligationID"] for b in bindings),"SCR11 candidate conservation")
    cfg=policy["formationIndex"];idx=load(files[SCR11_INDEX]);require(cfg["path"]==SCR11_INDEX and cfg["sha256"]==SCR11_INDEX_PIN==sha(files[SCR11_INDEX]) and cfg["leafCount"]==224 and set(cfg["groupRationale"])==set(idx),"SCR11 formation index scope")
    structured=[];values=dict(leaves(idx))
    for u in ledger["structuredUnits"]:
        if u["input"]!="formation-admission":continue
        ptr=u["jsonPointer"];group=ptr.split("/")[1];reason=cfg["groupRationale"][group]
        require(reason.strip() and u["valueSHA256"]==sha(canonical(values[ptr])) and u["sourceSHA256"]==SCR11_INDEX_PIN,"SCR11 structured binding")
        structured.append({"id":u["id"],"input":u["input"],"path":u["path"],"jsonPointer":ptr,"valueSHA256":u["valueSHA256"],"sourceSHA256":u["sourceSHA256"],"rationale":reason,"disposition":"AUTHOR_REVIEWED_INDEX_CANDIDATE","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    require(len(structured)==len(values)==224 and {r["jsonPointer"] for r in structured}==set(values),"SCR11 index leaf conservation")
    scoped={i for g in ledger["requirementFamilies"] if g["id"]=="REQ-APPEND" for i in g["caseIDs"]}|{"CDA-A010","CDA-H004","CDA-H008","CDA-H009","CDA-H012","CDA-L005","CDA-P001","CDA-P002","CDA-P013"};w=policy["caseWitnesses"]
    require(len(scoped)==22 and set(w)==scoped and all(x.strip() for x in w.values()),"SCR11 case scope")
    cases=[{"caseID":c["id"],"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],"remaining":w[c["id"]],"disposition":"PARTIAL_SCOPE","independentReview":"PENDING","actualEvidence":"NOT_RUN"} for c in ledger["caseIndex"] if c["id"] in scoped]
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F018","SCR-F019"],"SCR11 finding scope")
    for f in findings:require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=scoped and len(f["witnesses"])>=3,"SCR11 finding promotion")
    return rows,candidates,structured,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings]


def build_scr11(e,eh,files):
    policy=load(files[SCR11_POLICY]);record=load(files[SCR10_RATIFICATION]);prior=scr11_prior(files,record,policy)
    out,summary=build_scr10(e,eh,prior);ledger=load(out["ledger.json"]);old=load(out["scr10-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u["document"],u["line"]):u for u in units};oldbyid={u["id"]:u for u in ledger["sourceUnits"]}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={};source_migrations=[]
    for u in ledger["sourceUnits"]:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        if u["path"]==SCR11_MLS:source_migrations.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_REPLACEMENT" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
        elif u["path"]!=SCR07_GATES:require(u["text"]==v["text"] and u["sourceSHA256"]==v["sourceSHA256"],"SCR11 unrelated source drift")
    require(len(source_migrations)==44 and [x["historicalSource"]["line"] for x in source_migrations if x["disposition"]=="OWNER_RATIFIED_LINE_REPLACEMENT"]==[36,52,70],"SCR11 source migration inventory")
    for b in previous:
        s=b["currentSource"];u=byline[(s["document"],s["line"])];quote=s["quote"];ou=oldbyid[s["sourceUnitID"]]
        require(u["path"]==s["path"],"SCR11 path conservation")
        if s["path"]==SCR11_MLS:
            require(u["text"].count(quote)==1,"SCR11 conserved MLS quote: "+b["obligationID"]);start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode())
        else:start=u["byteStart"]+s["byteStart"]-ou["byteStart"]
        end=start+len(quote.encode());require(files[u["path"]][start:end].decode()==quote,"SCR11 exact quote byte span")
        cur={**s,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if s["path"]==SCR11_MLS:
            rebound.append(b["obligationID"]);b={**b,"scr11PreviousSource":s,"scr11MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else "REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F017"])),"ratifiedFindingID":"SCR-F017","currentSource":cur}
        else:require(cur==s,"SCR11 unrelated binding drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==101,"SCR11 obligation conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr11PreviousBindings=previous)
    s4=load(out["scr04-review.json"]);s5=load(out["scr05-review.json"]);s6=load(out["scr06-review.json"]);s7=load(out["scr07-review.json"]);s8=load(out["scr08-review.json"]);s9=load(out["scr09-review.json"])
    skip={r["sourceUnitID"] for r in s5["sourceDispositions"] if r["area"]=="CORE"}
    rows,candidates,structured,cases,findings=scr11_review(policy,files,ledger,skip);index=scr11_index_checks(load(files[SCR11_INDEX]))
    current={u["id"]:u for u in units+machine};previous_proj=old["priorProjectionBindings"]+old["projectionDispositions"];prior_proj=[]
    for r in previous_proj:
        u=current[r["id"]];require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR11 prior projection drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"disposition":"REBOUND_PRIOR_PROJECTION","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    rlmap={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in s7["rlSourceBindings"]}
    a0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{rlmap.get(r["sourceUnitID"],r["sourceUnitID"]) for r in s6["sourceDispositions"]}|{r["sourceUnitID"] for r in s7["sourceDispositions"]}
    for report in (s8,s9,old):
        mp={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in report["sourceMigrations"]};a0={mp.get(i,i) for i in a0}|{r["sourceUnitID"] for r in report["sourceDispositions"]}
    a0={id_map.get(i,i) for i in a0};new={r["sourceUnitID"] for r in rows}|{r["id"] for r in structured};author=a0|new;projected={r["id"] for r in prior_proj}
    require(len(a0)==894 and len(new)==598 and not a0&new and len(author)==1492 and len(prior_proj)==len(projected)==4544 and not author&projected and author|projected<=set(current),"SCR11 disjoint cumulative progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR11 package conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR11 input accepted: "+name)
    for p in (SCR11_MLS,SCR10_POLICY,SCR10_RATIFICATION,QUALIFICATION,SCR07_GATES):
        fs=dict(files);fs[p]+=b" ";reject("scr11-drift:"+p,lambda:scr11_prior(fs,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr11-owner-wording-drift",lambda:scr11_prior(files,r,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("line-omission",lambda p:p["coreLineRanges"].pop(0)),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-G022")),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED")),("index-group-omission",lambda p:p["formationIndex"]["groupRationale"].pop("state"))]:
        p=copy.deepcopy(policy);change(p);reject("scr11-"+name,lambda:scr11_review(p,files,ledger,skip))
    for name,mutation in [("x25519-domain",lambda v:v["keyAdmission"]["X25519"].update(highBitZero=False)),("ed25519-scalar",lambda v:v["keyAdmission"]["Ed25519"]["formationSignature"].update(L="1")),("horizon",lambda v:v["time"].update(requiredCleanupRepresentabilityOffsetFromE=600)),("exposure",lambda v:v["state"].update(automaticCredentialDiscardAtEPlusGrace=True)),("replay",lambda v:v["state"]["replay"].update(nonReadyRewrap=True)),("activation",lambda v:v["state"]["activationRendezvous"].update(automaticAfterStop=True)),("assurance",lambda v:v["assurance"]["exporter"].update(exclusivePerMemberProof=True)),("product",lambda v:v["product"].update(batchWireAuthorized=True))]:
        v=load(files[SCR11_INDEX]);mutation(v);reject("scr11-index-"+name,lambda:scr11_index_checks(v))
    # Design-only decision model for the ratified F017 predicate. No MLS engine execution.
    models=[]
    def resolve(slot,member,authenticated,admissible,durable,conflict,exact_own,cancelled):
        if conflict or not slot or not authenticated or not admissible or not durable:return "BLOCK_PRESERVE",False
        if member=="own" and exact_own:return "ACCEPTANCE",False
        if member=="peer":return "NONACCEPTANCE",not cancelled  # eligible only after separate catch-up/current-state gates
        return "BLOCK_PRESERVE",False
    inputs=[((True,"peer",True,True,True,False,False,False),("NONACCEPTANCE",True)),((True,"peer",True,True,True,False,False,True),("NONACCEPTANCE",False)),((True,"own",True,True,True,False,True,True),("ACCEPTANCE",False)),((True,"own",True,True,True,False,False,False),("BLOCK_PRESERVE",False)),((True,"peer",True,True,True,True,False,False),("BLOCK_PRESERVE",False)),((False,"peer",True,True,True,False,False,False),("BLOCK_PRESERVE",False)),((True,"peer",False,True,True,False,False,False),("BLOCK_PRESERVE",False)),((True,"peer",True,False,True,False,False,False),("BLOCK_PRESERVE",False)),((True,"peer",True,True,False,False,False,False),("BLOCK_PRESERVE",False))]
    for args,expected in inputs:
        actual=resolve(*args);require(actual==expected,"SCR11 F017 predicate")
        models.append({"inputs":list(args),"decision":actual[0],"replacementCandidateAfterSeparateCatchupGates":actual[1],"generationRollback":False,"evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    # Once a loss was resolved, a contradictory receipt makes the safety conflict sticky.
    # It never restores the old staged branch or rolls back integrated history.
    def late_receipt(prior_loss,contradiction,already_blocked):
        blocked=already_blocked or (prior_loss and contradiction)
        return blocked,False,False,not blocked
    for args,expected in [((True,True,False),(True,False,False,False)),((True,False,True),(True,False,False,False)),((True,False,False),(False,False,False,True))]:
        actual=late_receipt(*args);require(actual==expected,"SCR11 F017 sticky late contradiction model")
        models.append({"lateReceiptInputs":list(args),"stickySafetyConflict":actual[0],"oldBranchRestored":actual[1],"generationOrHistoryRollback":actual[2],"notBlockedByThisConflict":actual[3],"evidence":"DESIGN_ONLY","actualEvidence":"NOT_RUN"})
    s={"status":"SCR11_BOUNDED_CORE_CROSS_PROFILE_REVIEW_OPEN","ownerRatifiedFindingsCumulative":15,"coreTextUnitsReviewed":len(rows),"structuredIndexUnitsReviewed":len(structured),"originalCandidateReviews":len(candidates),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"modelWitnessesThisWave":len(models),"projectionLeafUnitsThisWave":0,"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":s,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":SCR11_MLS,"excerpt":record["acceptedFindings"][0]["acceptedText"]}],files),"sourceMigrations":source_migrations,"reboundObligationIDs":rebound,"priorProjectionBindings":prior_proj,"projectionDispositions":[],"structuredDispositions":structured,"admissionIndexChecks":index,"designModelWitnesses":models,"sourceDispositions":rows,"candidateReviews":candidates,"caseReviews":cases,"findings":findings,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr11=s)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"]);ledger.update(summary=summary,t5Summary=t5["summary"],scr11Summary=s)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr11-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr11-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","originalIDs","rationale","independentReview"],([r["sourceUnitID"],r["area"],r["line"],r["disposition"]," ".join(r["originalIDs"]),r["rationale"],r["independentReview"]] for r in rows)),"scr11-structured-dispositions.tsv":tsv(["id","input","jsonPointer","valueSHA256","disposition","rationale","independentReview"],([r["id"],r["input"],r["jsonPointer"],r["valueSHA256"],r["disposition"],r["rationale"],r["independentReview"]] for r in structured)),"scr11-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr11-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary


# SCR12 reconstructs the exact prior Core view; independent shape comparisons
# check schema structure only, never cryptographic or stateful admission.
SCR12_POLICY="protocol/conformance/traceability/scr12-dispositions.json"
SCR11_RATIFICATION="specification/review/cir-f03b4-q2-scr11/OWNER-RATIFICATION.json"
SCR12_BASE="3feb9034d0d1bfc1a88ff064b8ee14c81baff61e"
SCR12_TREE="d4c3dce67d239cacd265e92e2c4e6bb2ed48c0ff"
SCR12_STATUS="BOUNDED_FORMATION_SCHEMA_SUPPORTING_CONTRACT_REVIEW_CANDIDATE"
SCR12_MARKER=b"\n## Q2-SCR-11 owner ratification and SCR-12 formation schema/supporting contract review\n"
SCR12_PINS={'scr11PolicySHA256': 'f3b6bd3ec721eca8866e126b470bdb41436964d18d99850e0fba61b378101fe0', 'priorQualificationSHA256': 'a4987a1301b55e5510379de01a20b3d0add6240afe8487dc2919bb26b853c90d', 'priorReviewGatesSHA256': 'eee63e46a76de758d2dc2a3e240b21ec5df378ea5f6c6d3f486e8db0bff7bf35'}
SCR12_CURRENT_PINS={'protocol/conformance/qualification-status.json': '7857f149ba2598898471345d032452c31834942f983b404199553c2bd5402700', 'specification/REVIEW-GATES.md': '73f439e1db9ec89d83836035cc066519323535ab73160d2997cf331b17598c3f', 'specification/CDA-0001-circle-delivery-api.md': 'ec31abd2662af76cb8aa9195c3392d85c0b2e536142d18b1a225a17b33628341', 'specification/review/cir-f03b4-q2-scr11/OWNER-RATIFICATION.json': '1a83e67c153b4e089878dc285febfb9595cfcfa25d42e68b126e7acda822837e'}
SCR12_DOCS={'SEC': {'path': 'security/THREAT-MODEL.md', 'sha256': '04a471a20d17ae3f399074e3ad85c82d1a38a14c2f10658a4bbfe24563788d3d', 'lines': 115}, 'ERR': {'path': 'protocol/ERROR-CODES.md', 'sha256': '3b90c5895b7e2bd34b6f50f45b4e5f4252180950d3e407db8545d82a0b458f07', 'lines': 47}, 'TEST': {'path': 'protocol/PROVIDER-CONFORMANCE.md', 'sha256': '4c405a36cd6120c724935d72964f576cf4699815126d6d0a0699b0ddf674ddeb', 'lines': 330}}
SCR12_SCHEMA_PINS={'formation-a-schema': {'sha256': '759f5bf7fe1bf155cea374de8b61f51628239f0cde680ed613ca9f07b7111995', 'leaves': 350}, 'formation-b-schema': {'sha256': '2159f9b05692d22216c27b91391c175f4b95892b8478716c5de9e6fd46468a1f', 'leaves': 453}}


def scr12_prior(files,record,policy):
    require(policy["baseline"]=={"commit":SCR12_BASE,"tree":SCR12_TREE,**SCR12_PINS},"SCR12 predecessor identity")
    require(sha(files[SCR11_POLICY])==SCR12_PINS["scr11PolicySHA256"],"SCR12 prior policy drift")
    for p,h in SCR12_CURRENT_PINS.items():require(sha(files[p])==h,"SCR12 exact current source drift: "+p)
    findings=load(files[SCR11_POLICY])["findings"]
    require([f["id"] for f in findings]==["SCR-F018","SCR-F019"] and record==load(files[SCR11_RATIFICATION]) and record["acceptedFindings"]==[{"id":f["id"],"acceptedText":f["proposedText"],"witnesses":f["witnesses"]} for f in findings],"SCR12 exact owner wording")
    require(record["ratifiedCommit"]==SCR12_BASE and record["ratifiedTree"]==SCR12_TREE and record["reviewPolicySHA256"]==SCR12_PINS["scr11PolicySHA256"] and record["status"]=="OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN","SCR12 owner scope")
    m=record["migration"];cur=files[SCR11_CORE];old=cur
    edits=[{"findingID":f["id"],"oldText":f["sourceRefs"][0]["excerpt"],"newText":f["proposedText"]} for f in findings]
    require(m=={"path":SCR11_CORE,"oldSHA256":SCR11_CORE_PIN,"newSHA256":sha(cur),"edits":edits},"SCR12 exact migration")
    for ed in reversed(edits):
        a,b=ed["oldText"].encode(),ed["newText"].encode();require(a!=b and b"\n" not in a+b and old.count(b)==1,"SCR12 reverse span");old=old.replace(b,a)
    require(sha(old)==SCR11_CORE_PIN,"SCR12 original Core bytes")
    forward=old
    for ed in edits:
        a,b=ed["oldText"].encode(),ed["newText"].encode();require(forward.count(a)==1,"SCR12 forward span");forward=forward.replace(a,b)
    require(forward==cur and len(old.splitlines())==len(cur.splitlines()) and [i for i,(a,b) in enumerate(zip(old.splitlines(),cur.splitlines()),1) if a!=b]==[226,463],"SCR12 exact two changed lines")
    prior={**files,SCR11_CORE:old};q=load(files[QUALIFICATION]);new=q.pop("q2scr12")
    require(new=={"status":SCR12_STATUS,"inputCommit":SCR12_BASE,"inputTree":SCR12_TREE,"review":"protocol/conformance/traceability/SCR12-REVIEW.md","policy":SCR12_POLICY,"ownerRatification":SCR11_RATIFICATION,"ratifiedFindings":["SCR-F018","SCR-F019"],"ratifiedClarificationsCumulative":17,"supportingTextUnitsReviewed":492,"caseAdequacyReviews":17,"schemaProjectionLeafUnits":803,"newOwnerReviewFindings":["SCR-F020","SCR-F021","SCR-F022"],**SCR07_GATE},"SCR12 qualification scope")
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR12_PINS["priorQualificationSHA256"],"SCR12 prior qualification bytes")
    require(files[SCR07_GATES].count(SCR12_MARKER)==1,"SCR12 gates boundary");prior[SCR07_GATES]=files[SCR07_GATES].split(SCR12_MARKER)[0]
    require(sha(prior[SCR07_GATES])==SCR12_PINS["priorReviewGatesSHA256"],"SCR12 prior gates bytes")
    return prior


def scr12_expected_shapes():
    # Compact independent field inventory from CDA-FP-001 and admission index.
    # These are shape predicates, deliberately not an admission-state machine.
    P="cda-formation-async-v1"; F="cir-oob-v1"; UA="urn:cir:review:f02a"; UB="urn:cir:review:f02b"
    def ref(n):return {"$ref":"#/$defs/"+n}
    def ar(n):return {"$ref":UA+"#/$defs/"+n}
    def c(v):return {"const":v}
    def obj(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
    def arr(r,lo,hi):return {"type":"array","items":r,"minItems":lo,"maxItems":hi}
    def nullable(r):return {"anyOf":[r,{"type":"null"}]}
    def lex(n,tail):return {"type":"string","minLength":n,"maxLength":n,"pattern":f"^[A-Za-z0-9_-]{{{n-1}}}[{tail}]$"}
    def num(lo,hi):return {"type":"integer","minimum":lo,"maximum":hi}
    def binary(lo,hi):return {"type":"string","pattern":"^[A-Za-z0-9_-]+$","minLength":(lo*8+5)//6,"maxLength":(hi*8+5)//6}
    def fields(spec,r=ref):return {k:r(v) for k,v in (s.split(":") for s in spec.split())}
    def record(spec,r=ref,**extras):return obj({**fields(spec,r),**extras})
    def body(kind,spec,**extra):return obj({"type":c(kind),**fields("formationProfile:profile circleID:id formationID:id signerMemberID:id"),**fields(spec),**extra})
    A={"id":lex(22,"AQgw"),"digest":lex(43,"AEIMQUYcgkosw048"),"signature":lex(86,"AQgw"),"time":num(0,253402300799),"revision":num(1,32),"origin":{"type":"string","maxLength":512,"pattern":"^https://[!-~]+$"},"label":{"type":"string","minLength":1,"maxLength":128},"profile":c(P)}
    A.update(authorizationKey=obj({"keyID":ref("id"),"algorithm":c("ed25519"),"publicKey":ref("digest")}),slot=record("slotID:id displayLabel:label"))
    A["manifest"]=obj({**fields("formationProfile:profile circleID:id formationID:id providerOrigin:origin"),"membershipPolicy":c("fixed"),**fields("creatorMemberID:id initiatorSlotID:id initiatorFormationSigningKey:digest initiatorRecipientKey:digest humanIssuedAt:time humanExpiresAt:time"),"mlsVersion":c(1),"cipherSuite":c(1),"slots":arr(ref("slot"),2,8)})
    A["inviteBody"]=body("invite","intendedManifestCommitment:digest slotID:id invitationID:id generation:revision issuedAt:time expiresAt:time")
    A["acceptBody"]=obj({"type":c("accept"),**fields("formationProfile:profile circleID:id formationID:id signerMemberID:id intendedManifestCommitment:digest slotID:id"),"invitationCommitment":nullable(ref("digest")),"pairingTranscriptDigest":nullable(ref("digest")),**fields("acceptedAt:time authorizationKey:authorizationKey mlsSignatureKey:digest formationSigningKey:digest recipientKey:digest")})
    A["attestBody"]=body("attest","intendedManifestCommitment:digest slotID:id memberID:id acceptanceCommitment:digest boundAt:time")
    A["startBody"]=body("start","intendedManifestCommitment:digest boundRosterCommitment:digest issuedAt:time expiresAt:time")
    A["offerBody"]=body("offer","finalizationCommitment:digest slotID:id revision:revision offeredAt:time keyPackageDigest:digest")
    A["readyBody"]=body("ready","intendedManifestCommitment:digest rosterCommitment:digest slotID:id groupContextDigest:digest formationSigningKey:digest issuedAt:time exporterWitness:digest")
    for n in ("invite","accept","attest","start","offer","ready"):A[n]=record("body:"+n+"Body signature:signature")
    A["binding"]=obj({"invitation":nullable(ref("invite")),**fields("acceptance:accept attestation:attest")})
    A["boundRoster"]=record("intendedManifestCommitment:digest",bindings=arr(ref("binding"),2,8))
    A["member"]=record("memberID:id authorizationKey:authorizationKey")
    A["descriptor"]=record("formationProfile:profile circleID:id formationID:id providerOrigin:origin creatorMemberID:id issuedAt:time expiresAt:time",roster=arr(ref("member"),2,8))
    A["selection"]=record("memberID:id offerCommitment:digest")
    A["transcript"]=obj({**fields("intendedManifestCommitment:digest boundRosterCommitment:digest finalizationCommitment:digest routingCommitment:digest"),"selectedOffers":arr(ref("selection"),1,7),"mlsGroupID":ref("id"),"mlsEpoch":c("1"),**fields("groupContextDigest:digest welcomeDigest:digest epochAuthenticator:digest")})
    A["outerCommitment"]=record("descriptor:descriptor formationContextCommitment:digest")
    A["exporterContext"]=record("formationProfile:profile circleID:id formationID:id rosterCommitment:digest memberID:id")
    scope={"formationProfile":c(P),**fields("circleID:id formationID:id",ar)};qr={**scope,**fields("sessionID:id slotID:id",ar)}
    B={"qrInit":obj({"type":c("pair-qr-init"),**qr,**fields("intendedManifestCommitment:digest invitationCommitment:digest creatorMemberID:id formationSigningKey:digest recipientKey:digest expiresAt:time",ar)}),"qrResponse":obj({"type":c("pair-qr-response"),**qr,**fields("q1Commitment:digest memberID:id formationSigningKey:digest recipientKey:digest credentialCommitment:digest",ar)}),"credentialBundle":record("memberID:id authorizationKey:authorizationKey mlsSignatureKey:digest formationSigningKey:digest recipientKey:digest",ar),"hpkeInfo":obj({"format":c(F),**scope,**fields("recipientMemberID:id recipientKeyDigest:digest envelopeID:id",ar)}),"envelope":obj({"format":c(F),**fields("recipientKeyDigest:digest envelopeID:id enc:digest",ar),"ciphertext":binary(16,262160)}),"pairChallenge":record("qrCommitment:digest challenge:digest manifest:manifest invitation:invite",ar),"pairResponse":record("qrCommitment:digest challengeCommitment:digest echo:digest challenge:digest",ar),"pairConfirm":record("qrCommitment:digest responseCommitment:digest echo:digest",ar),"finalizationStart":record("boundRoster:boundRoster start:start",ar),"keyPackageOffer":record("offer:offer",ar,keyPackage=binary(1,8192)),"initialGroup":obj({"finalizationCommitment":ar("digest"),"selectedPackages":arr(ref("keyPackageOffer"),1,7),"welcome":binary(1,65536),**fields("groupContextDigest:digest formationContextCommitment:digest rosterCommitment:digest",ar)}),"abort":obj({k:nullable(ar("digest")) for k in ("finalizationCommitment","rosterCommitment")})}
    kinds={"pair-challenge":ref("pairChallenge"),"pair-response":ref("pairResponse"),"pair-confirm":ref("pairConfirm"),"acceptance":ar("accept"),"attestation":ar("attest"),"finalization-start":ref("finalizationStart"),"keypackage-offer":ref("keyPackageOffer"),"initial-group":ref("initialGroup"),"readiness":ar("ready"),"abort":ref("abort")}
    common={"type":c("transfer"),**scope,**fields("signerMemberID:id recipientMemberID:id recipientKeyDigest:digest envelopeID:id intendedManifestCommitment:digest issuedAt:time expiresAt:time",ar)}
    B["transferBody"]={"oneOf":[obj({**common,"kind":c(k),"payload":v}) for k,v in kinds.items()]};B["transfer"]=obj({"body":ref("transferBody"),"signature":ar("signature")})
    return {"formation-a-schema":{"$schema":"https://json-schema.org/draft/2020-12/schema","$comment":"Review-only object definitions; select a $defs root. Cross-field and cryptographic rules are separate.","$defs":A},"formation-b-schema":{"$schema":"https://json-schema.org/draft/2020-12/schema","$id":UB,"$comment":"Review-only closed shape library. Resolve F02A URN from exact adjacent schema; no network. Select $defs root. Decoded byte lengths, canonical encodings, cross-field and state/crypto checks are additional.","$defs":B}}


def scr12_schema_checks(actual,index):
    expected=scr12_expected_shapes()
    require(set(actual)==set(expected),"SCR12 schema inventory")
    for k in expected:require(actual[k]==expected[k],"SCR12 independent shape reconstruction: "+k)
    A=actual["formation-a-schema"]["$defs"];B=actual["formation-b-schema"]["$defs"]
    require(len(A)==31 and len(B)==14,"SCR12 definition scope")
    for k,schema in actual.items():
        for p,v in leaves(schema):
            if p.endswith("/$ref"):
                match=re.fullmatch(r"(urn:cir:review:f02a)?#/\$defs/([A-Za-z]+)",v)
                require(match is not None,"SCR12 nonoffline ref")
                target=A if match[1] or k=="formation-a-schema" else B
                require(match[2] in target,"SCR12 dangling ref")
    for group in ("X25519","Ed25519"):
        for field in index["keyAdmission"][group]["fields"]:
            definition,key=field.split(".");s=A.get(definition) or B[definition];r=s["properties"][key]["$ref"]
            require(r.endswith("#/$defs/digest") and A["digest"]["minLength"]==43,"SCR12 key lexical crosswalk")
    for field in index["keyAdmission"]["Ed25519"]["formationSignature"]["fields"]:
        definition,key=field.split(".");s=A.get(definition) or B[definition];require(s["properties"][key]["$ref"].endswith("#/$defs/signature"),"SCR12 signature lexical crosswalk")
    for name,field in [("keyPackage","keyPackageOffer"),("welcome","initialGroup")]:
        x=index["binary"][name];s=B[field]["properties"][name];require(s["minLength"]==(8*x["minBytes"]+5)//6 and s["maxLength"]==(8*x["maxBytes"]+5)//6,"SCR12 decoded-length lexical projection")
    require(A["time"]["maximum"]==index["time"]["maxUTCSecond"] and A["transcript"]["properties"]["mlsEpoch"]["const"]==index["binary"]["mlsEpoch"]["const"] and index["state"]["keyPackage"]["offerRevision"]==1,"SCR12 temporal/state distinction")
    return {"scope":"EXACT_SHAPE_RECONSTRUCTION_AND_SELECTED_INDEX_CROSSCHECKS_ONLY","definitionCounts":{"F02A":len(A),"F02B":len(B)},"transferVariants":len(B["transferBody"]["oneOf"]),"semanticAdmissionProven":False,"actualEvidence":"NOT_RUN","independentReview":"PENDING"}


def scr12_review(policy,files,ledger,previous_reports):
    require(policy["schemaVersion"]==1 and policy["review"]=="Q2-SCR-12" and policy["status"]==SCR12_STATUS and policy["gate"]==SCR07_GATE,"SCR12 review scope")
    require(policy["documents"]==SCR12_DOCS and policy["schemaPins"]==SCR12_SCHEMA_PINS,"SCR12 review pins")
    for d in SCR12_DOCS.values():require(sha(files[d["path"]])==d["sha256"],"SCR12 supporting source pin")
    schemas={k:load(files[MACHINE[k][0]]) for k in SCR12_SCHEMA_PINS}
    for k,s in SCR12_SCHEMA_PINS.items():require(sha(files[MACHINE[k][0]])==s["sha256"],"SCR12 shape pin")
    shape=scr12_schema_checks(schemas,load(files[SCR11_INDEX]));rationale=policy["schemaRationale"]
    require(set(rationale)==set(schemas) and all(set(rationale[k])==set(schemas[k]["$defs"]) and all(v.strip() for v in rationale[k].values()) for k in schemas),"SCR12 shape rationale scope")
    projection=[]
    for u in ledger["structuredUnits"]:
        k=u["input"];ptr=u["jsonPointer"]
        if k not in schemas:continue
        parts=ptr.split("/");reason=rationale[k][parts[2]] if len(parts)>2 and parts[1]=="$defs" else "Offline review-only JSON Schema metadata; no remote resolution or executable admission claim."
        require(u["valueSHA256"]==sha(canonical(dict(leaves(schemas[k]))[ptr])) and u["sourceSHA256"]==SCR12_SCHEMA_PINS[k]["sha256"],"SCR12 exact schema leaf")
        projection.append({"id":u["id"],"input":k,"path":u["path"],"pointer":ptr,"valueSHA256":u["valueSHA256"],"sourceSHA256":u["sourceSHA256"],"disposition":"RULE_CHECKED_STRUCTURAL_PROJECTION","rationale":reason,"semanticAdequacyAccepted":False,"actualEvidence":"NOT_RUN","independentReview":"PENDING"})
    require(Counter(r["input"] for r in projection)=={k:v["leaves"] for k,v in SCR12_SCHEMA_PINS.items()} and len(projection)==803,"SCR12 projection scope")
    case_index={c["id"]:c for c in ledger["caseIndex"]};family={i:g["id"] for g in ledger["requirementFamilies"] for i in g["caseIDs"]};seen={r["caseID"] for report in previous_reports for r in report.get("caseReviews",[])}
    w=policy["caseWitnesses"];require(len(seen)==219 and len(w)==17 and set(w)==set(case_index)-seen and all(x.strip() for x in w.values()),"SCR12 previously unreviewed case inventory")
    cases=[{"caseID":c["id"],"expected":c["expected"],"evidenceRequired":c["evidenceRequired"],"seedLinks":c["seedLinks"],"remaining":w[c["id"]],"disposition":"PARTIAL_SCOPE","independentReview":"PENDING","actualEvidence":"NOT_RUN"} for c in ledger["caseIndex"] if c["id"] in w]
    cat=scr05_manifest_projection(load(files[MANIFEST]),files[SCR12_DOCS["TEST"]["path"]].decode());require(len(cat)==236,"SCR12 catalogue projection")
    wire=load(files[MACHINE["wire"][0]]);pairs={status+":"+code for o in wire["operations"] for status,r in o["responses"].items() for code in r["codes"]};pairs.add("401:cda.authorization_key_unknown")
    sr=policy["securityLineRationale"];er=policy["errorCodeRationale"];ep=policy["errorParagraphRationale"];cr=policy["conformanceLineRationale"]
    area={v["path"]:k for k,v in SCR12_DOCS.items()};rows=[];er_seen=set();epara=set();s_seen=set();c_seen=set();cat_seen=set()
    for u in ledger["sourceUnits"]:
        k=area.get(u["path"])
        if not k:continue
        t=u["text"];n=str(u["line"]);d="AUTHOR_REVIEWED_CONTRACT_CANDIDATE"
        if t.startswith(("#","**Draft","**Integrated review","| ID |","| HTTP |","|---")):
            reason="Heading, table structure or draft metadata; no independent normative acceptance.";d="CONTEXT_OR_METADATA"
        elif k=="SEC":
            if n in sr:reason=sr[n];s_seen.add(n)
            elif u["line"] in range(7,15):reason="Asset inventory; preserve the distinction between local custody, provider metadata and actual protected secrets. "+t[2:]
            elif u["line"] in range(18,23):reason="Trust boundary inventory; independent actual boundary qualification required. "+t[3:]
            elif u["line"] in range(28,37):reason="Threat/failure class; not a claim that mitigation is complete. "+t[2:]
            elif u["line"] in range(40,50):reason="Security objective, not an actual or absolute guarantee; qualify under owning profile. "+t[2:]
            elif u["line"] in range(91,100):reason="Explicit non-goal; do not convert into a product or security promise. "+t[2:]
            else:raise ValueError("SCR12 missing security rationale "+n)
        elif k=="ERR":
            if re.match(r"^\| \d{3} \| cda\.",t):
                status,code,meaning,behavior=[x.strip() for x in t[1:-1].split(" | ")];key=status+":"+code
                require(key not in er_seen and key in er and key in pairs,"SCR12 error pair inventory");er_seen.add(key);reason=er[key]
            else:require(n in ep,"SCR12 missing error paragraph "+n);epara.add(n);reason=ep[n]
        else:
            if re.match(r"^\| CDA-[A-Z]\d{3} \|",t):
                cid,title,expected=[x.strip() for x in t[1:-1].split(" | ")];c=case_index[cid]
                require(cid not in cat_seen and (title,expected)==(c["title"],c["expected"]),"SCR12 exact case row");cat_seen.add(cid)
                reason="Catalogue/manifest identity and expectation aligned; "+family[cid]+"; required evidence "+c["evidenceRequired"]+"; "+(w[cid] if cid in w else "earlier bounded case review retained; actual adequacy/independent acceptance still pending.")
                d="AUTHOR_REVIEWED_CATALOGUE_ALIGNMENT_CANDIDATE"
            else:require(n in cr,"SCR12 missing conformance rationale "+n);c_seen.add(n);reason=cr[n]
        require(reason.strip(),"SCR12 empty source rationale")
        rows.append({"sourceUnitID":u["id"],"area":k,"line":u["line"],"source":u,"originalIDs":u["obligationIDs"],"disposition":d,"rationale":reason,"independentReview":"PENDING"})
    require(Counter(r["area"] for r in rows)=={k:v["lines"] for k,v in SCR12_DOCS.items()} and s_seen==set(sr) and er_seen==set(er)==pairs and epara==set(ep) and c_seen==set(cr) and cat_seen==set(case_index),"SCR12 complete supporting inventory")
    findings=policy["findings"];require([f["id"] for f in findings]==["SCR-F020","SCR-F021","SCR-F022"],"SCR12 finding scope")
    for f in findings:require(f["decision"]=="PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED" and f["actualEvidence"]=="NOT_RUN" and f["independentReview"]=="PENDING" and set(f["caseIDs"])<=set(case_index) and len(f["witnesses"])>=3,"SCR12 finding promotion")
    return rows,projection,cases,[{**f,"sourceRefs":scr01_refs(f["sourceRefs"],files)} for f in findings],shape


def build_scr12(e,eh,files):
    policy=load(files[SCR12_POLICY]);record=load(files[SCR11_RATIFICATION]);prior=scr12_prior(files,record,policy)
    out,summary=build_scr11(e,eh,prior);ledger=load(out["ledger.json"]);old=load(out["scr11-review.json"]);docs=load(files[EDITION])["documents"]
    units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u["document"],u["line"]):u for u in units};oldbyid={u["id"]:u for u in ledger["sourceUnits"]}
    previous=ledger["currentBindings"];bindings=[];rebound=[];id_map={};source_migrations=[]
    for u in ledger["sourceUnits"]:
        v=byline[(u["document"],u["line"])];id_map[u["id"]]=v["id"]
        if u["path"]==SCR11_CORE:source_migrations.append({"historicalSource":u,"currentSource":v,"disposition":"OWNER_RATIFIED_LINE_REPLACEMENT" if u["text"]!=v["text"] else "REBOUND_UNCHANGED_LINE","independentReview":"PENDING"})
        elif u["path"]!=SCR07_GATES:require(u["text"]==v["text"] and u["sourceSHA256"]==v["sourceSHA256"],"SCR12 unrelated source drift")
    require(len(source_migrations)==400 and [x["historicalSource"]["line"] for x in source_migrations if x["disposition"]=="OWNER_RATIFIED_LINE_REPLACEMENT"]==[226,463],"SCR12 Core line conservation")
    for b in previous:
        s=b["currentSource"];u=byline[(s["document"],s["line"])];quote=s["quote"];ou=oldbyid[s["sourceUnitID"]]
        require(u["path"]==s["path"],"SCR12 path conservation")
        if s["path"]==SCR11_CORE:
            require(u["text"].count(quote)==1,"SCR12 conserved Core quote: "+b["obligationID"]);start=u["byteStart"]+len(u["text"].split(quote,1)[0].encode())
        else:start=u["byteStart"]+s["byteStart"]-ou["byteStart"]
        end=start+len(quote.encode());require(files[u["path"]][start:end].decode()==quote,"SCR12 exact quote byte span")
        cur={**s,"sourceUnitID":u["id"],"sourceSHA256":u["sourceSHA256"],"lineSHA256":u["lineSHA256"],"byteStart":start,"byteEndExclusive":end}
        if s["path"]==SCR11_CORE:
            rebound.append(b["obligationID"]);b={**b,"scr12PreviousSource":s,"scr12MigrationDisposition":"REBOUND_UNCHANGED_QUOTE","disposition":"RATIFIED_REPLACEMENT_QUOTE" if quote!=b["historicalSource"]["quote"] else "REBOUND_UNCHANGED_QUOTE","ratifiedFindingIDs":list(dict.fromkeys(b["ratifiedFindingIDs"]+["SCR-F018","SCR-F019"])),"ratifiedFindingID":"SCR-F019","currentSource":cur}
        else:require(cur==s,"SCR12 unrelated binding drift")
        bindings.append(b);u["obligationIDs"].append(b["obligationID"]);u["semanticState"]="SEED_PARTIALLY_DECOMPOSED"
    require(len(bindings)==949 and len(rebound)==98,"SCR12 obligation conservation")
    for u in units:u["obligationIDs"].sort()
    for d in per_doc:
        d["seedObligations"]=sum(b["currentSource"]["document"]==d["id"] for b in bindings);d["seedTouchedUnits"]=sum(u["document"]==d["id"] and bool(u["obligationIDs"]) for u in units);d["fullyReviewedUnits"]=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=bindings,scr12PreviousBindings=previous)
    reports=[load(out[f"scr{i:02}-review.json"]) for i in range(1,12)]
    rows,projection,cases,findings,shape=scr12_review(policy,files,ledger,reports)
    current={u["id"]:u for u in units+machine};prior_proj=[]
    for r in old["priorProjectionBindings"]:
        u=current[r["id"]];require((u["input"],u["jsonPointer"],u["valueSHA256"])==(r["input"],r["pointer"],r["valueSHA256"]),"SCR12 prior projection drift")
        prior_proj.append({"id":r["id"],"input":r["input"],"pointer":r["pointer"],"valueSHA256":r["valueSHA256"],"currentSourceSHA256":u["sourceSHA256"],"disposition":"REBOUND_PRIOR_PROJECTION","independentReview":"PENDING","actualEvidence":"NOT_RUN"})
    s4,s5,s6,s7,s8,s9,s10,s11=reports[3:];rlmap={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in s7["rlSourceBindings"]}
    a0={r["sourceUnitID"] for r in s4["sourceDispositions"]}|{r["id"] for r in s4["structuredDispositions"]}|{r["sourceUnitID"] for r in s5["sourceDispositions"] if not r["supportingContractOutsideEditionInventory"]}|{rlmap.get(r["sourceUnitID"],r["sourceUnitID"]) for r in s6["sourceDispositions"]}|{r["sourceUnitID"] for r in s7["sourceDispositions"]}
    for report in (s8,s9,s10,s11):
        mp={r["historicalSource"]["id"]:r["currentSource"]["id"] for r in report["sourceMigrations"]};a0={mp.get(i,i) for i in a0}|{r["sourceUnitID"] for r in report["sourceDispositions"]}
    a0|={r["id"] for r in s11["structuredDispositions"]};a0={id_map.get(i,i) for i in a0};new={r["sourceUnitID"] for r in rows};author=a0|new;projected={r["id"] for r in prior_proj+projection}
    require(len(a0)==1492 and len(new)==492 and not a0&new and len(author)==1984 and len(prior_proj)==4544 and len(projected)==5347 and not author&projected and author|projected<=set(current),"SCR12 disjoint cumulative progress")
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5["workPackages"]:
        a=sum(i in author for i in q["unitIDs"]);p=sum(i in projected for i in q["unitIDs"]);rem=q["count"]-a-p
        packages.append({"id":q["id"],"source":q["source"],"scope":q["scope"],"unitCount":q["count"],"authorDispositionCount":a,"ruleCheckedProjectionCount":p,"remainingWithoutEitherReview":rem,"status":"AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" if a==q["count"] else "PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" if not rem and p else "PARTIAL_OR_PENDING","independentReview":"PENDING"})
    require(sum(q["unitCount"] for q in packages)==len(current) and sum(q["authorDispositionCount"] for q in packages)==len(author) and sum(q["ruleCheckedProjectionCount"] for q in packages)==len(projected),"SCR12 package conservation")
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError("invalid SCR12 input accepted: "+name)
    for p in (SCR11_CORE,SCR11_POLICY,SCR11_RATIFICATION,QUALIFICATION,SCR07_GATES):
        fs=dict(files);fs[p]+=b" ";reject("scr12-drift:"+p,lambda:scr12_prior(fs,record,policy))
    r=copy.deepcopy(record);r["acceptedFindings"][0]["acceptedText"]+=" ";reject("scr12-owner-wording-drift",lambda:scr12_prior(files,r,policy))
    for name,change in [("closure-promotion",lambda p:p["gate"].update(semanticClosure=True)),("security-line-omission",lambda p:p["securityLineRationale"].pop("135")),("error-pair-omission",lambda p:p["errorCodeRationale"].pop("401:cda.signature_expired")),("case-omission",lambda p:p["caseWitnesses"].pop("CDA-G024")),("schema-rationale-omission",lambda p:p["schemaRationale"]["formation-b-schema"].pop("transferBody")),("finding-promotion",lambda p:p["findings"][0].update(decision="RATIFIED"))]:
        p=copy.deepcopy(policy);change(p);reject("scr12-"+name,lambda:scr12_review(p,files,ledger,reports))
    for name,change in [("open-object",lambda s:s["formation-a-schema"]["$defs"]["manifest"].update(additionalProperties=True)),("id-padbits",lambda s:s["formation-a-schema"]["$defs"]["id"].update(pattern="^[A-Za-z0-9_-]+$")),("roster-cap",lambda s:s["formation-a-schema"]["$defs"]["descriptor"]["properties"]["roster"].update(maxItems=9)),("missing-transfer-kind",lambda s:s["formation-b-schema"]["$defs"]["transferBody"]["oneOf"].pop()),("wrong-payload",lambda s:s["formation-b-schema"]["$defs"]["transferBody"]["oneOf"][0]["properties"].update(payload={"$ref":"#/$defs/pairResponse"})),("external-reference",lambda s:s["formation-b-schema"]["$defs"]["transfer"]["properties"]["signature"].update({"$ref":"https://example.invalid/schema"})),("welcome-length",lambda s:s["formation-b-schema"]["$defs"]["initialGroup"]["properties"]["welcome"].update(maxLength=87383)),("missing-abort-null",lambda s:s["formation-b-schema"]["$defs"]["abort"]["properties"]["rosterCommitment"]["anyOf"].pop())]:
        sc={k:load(files[MACHINE[k][0]]) for k in SCR12_SCHEMA_PINS};change(sc);reject("scr12-shape-"+name,lambda:scr12_schema_checks(sc,load(files[SCR11_INDEX])))
    # Model diagnostic order at the protected operation boundary only; no provider execution.
    def decide(proof,authority,time,eligible,admitted,feature,combination):
        if proof=="missing":return (401,"cda.authentication_required",False)
        if proof=="invalid":return (401,"cda.authentication_failed",False)
        if not authority:return (503,"cda.provider_unavailable",admitted)
        if not time:return (401,"cda.signature_expired",admitted)
        if eligible=="closed":return (410,"cda.circle_closed",admitted)
        if eligible=="cutoff":return (404,"cda.resource_not_found",admitted)
        if not eligible:return (403,"cda.member_not_authorized",admitted)
        if not admitted:return (None,None,False) # proof admission still required; no feature outcome
        if not feature:return (501,"cda.feature_unavailable",True)
        if not combination:return (422,"cda.push_configuration_unsupported",True)
        return (None,None,True)
    models=[]
    for args,expected in [(('missing',True,False,True,False,False,False),(401,'cda.authentication_required',False)),(('invalid',True,False,True,False,False,False),(401,'cda.authentication_failed',False)),(('verified',False,False,True,False,False,False),(503,'cda.provider_unavailable',False)),(('verified',True,False,True,False,False,False),(401,'cda.signature_expired',False)),(('verified',True,False,True,True,False,False),(401,'cda.signature_expired',True)),(('verified',True,True,'closed',False,False,False),(410,'cda.circle_closed',False)),(('verified',True,True,'cutoff',False,False,False),(404,'cda.resource_not_found',False)),(('verified',True,True,False,False,False,False),(403,'cda.member_not_authorized',False)),(('verified',True,True,True,False,False,False),(None,None,False)),(('verified',True,True,True,True,False,False),(501,'cda.feature_unavailable',True)),(('verified',True,True,True,True,True,False),(422,'cda.push_configuration_unsupported',True)),(('verified',True,True,True,True,True,True),(None,None,True))]:
        actual=decide(*args);require(actual==expected,"SCR12 F018/F019 precedence model");models.append({"inputs":list(args),"status":actual[0],"code":actual[1],"proofRemainsSpent":actual[2],"scope":"ORDERED_GATE_DESIGN_MODEL_ONLY","actualEvidence":"NOT_RUN"})
    s={"status":"SCR12_BOUNDED_FORMATION_SCHEMA_SUPPORTING_CONTRACT_REVIEW_OPEN","ownerRatifiedFindingsCumulative":17,"supportingTextUnitsReviewed":len(rows),"caseAdequacyReviews":len(cases),"newOwnerReviewFindings":len(findings),"modelWitnessesThisWave":len(models),"projectionLeafUnitsThisWave":len(projection),"projectionByInput":dict(Counter(r["input"] for r in projection)),"authorDispositionUnitsCumulative":len(author),"ruleCheckedProjectionUnitsCumulative":len(projected),"inventoryUnitsWithEitherReview":len(author|projected),"inventoryUnitsWithoutEitherReview":len(current)-len(author|projected),"inventoryUnits":len(current),"authorDispositionCompleteWorkPackages":sum(q["status"]=="AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT" for q in packages),"projectionCompleteWorkPackages":sum(q["status"]=="PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN" for q in packages),"workPackagesAwaitingIndependentReview":len(packages),"acceptedCanonicalSemanticCount":None,"independentReviewsAccepted":0,"actualCaseNOT_RUN":236,"negativeChecks":{"passed":len(tests),"names":tests},**SCR07_GATE}
    review={"summary":s,"ownerRatification":record,"ratifiedCurrentSpans":scr01_refs([{"path":SCR11_CORE,"excerpt":f["acceptedText"]} for f in record["acceptedFindings"]],files),"sourceMigrations":source_migrations,"reboundObligationIDs":rebound,"priorProjectionBindings":prior_proj,"projectionDispositions":projection,"shapeChecks":shape,"designModelWitnesses":models,"sourceDispositions":rows,"caseReviews":cases,"findings":findings,"workPackageProgress":packages,"gate":policy["gate"]}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u["documentRole"] for u in units)),sourceUnitsWithBCP14Tokens=sum("BCP14_TOKEN" in u["signals"] for u in units),sourceUnitsWithoutBCP14Tokens=sum("BCP14_TOKEN" not in u["signals"] for u in units),sourceUnitStates=dict(Counter(u["semanticState"] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5["summary"],scr12=s)
    summary["negativeChecks"]["names"]+=tests;summary["negativeChecks"]["passed"]=len(summary["negativeChecks"]["names"]);ledger.update(summary=summary,t5Summary=t5["summary"],scr12Summary=s)
    out.update({"ledger.json":canonical(ledger),"summary.json":canonical(summary),"scr12-review.json":canonical(review),"t5-consolidation.json":canonical(t5),"t5-review-queue.tsv":tsv(["kind","source","scope","id","count","status"],([q["kind"],q["source"],q["scope"],q["id"],q["count"],q["status"]] for q in t5["workPackages"])),"source-units.tsv":tsv(["id","document","role","line","state","signals","obligations","text"],([u["id"],u["document"],u["documentRole"],u["line"],u["semanticState"]," ".join(u["signals"])," ".join(u["obligationIDs"]),u["text"]] for u in units)),"scr12-source-dispositions.tsv":tsv(["sourceUnitID","area","line","disposition","rationale","independentReview"],([r["sourceUnitID"],r["area"],r["line"],r["disposition"],r["rationale"],r["independentReview"]] for r in rows)),"scr12-projection-dispositions.tsv":tsv(["id","input","pointer","valueSHA256","disposition","rationale","independentReview"],([r["id"],r["input"],r["pointer"],r["valueSHA256"],r["disposition"],r["rationale"],r["independentReview"]] for r in projection)),"scr12-findings.tsv":tsv(["id","classification","finding","proposedText","decision"],([r["id"],r["classification"],r["finding"],r["proposedText"],r["decision"]] for r in findings)),"scr12-work-package-progress.tsv":tsv(["id","source","scope","units","authorDisposition","projection","remaining","status","independentReview"],([r["id"],r["source"],r["scope"],r["unitCount"],r["authorDispositionCount"],r["ruleCheckedProjectionCount"],r["remainingWithoutEitherReview"],r["status"],r["independentReview"]] for r in packages))})
    out.pop("SHA256SUMS");out["SHA256SUMS"]="".join(sha(b)+"  "+name+"\n" for name,b in sorted(out.items())).encode("ascii")
    return out,summary


SCR13_PINS={'commit': 'f2b73d38090840af09d705abfde9bc3305c87a3e', 'tree': 'f3526715ed96539798675c544d6fd4d3ae361d18', 'priorPolicySHA256': '000635443868f3ad0061b65ce6836c8b16c15301e06e7db6e27412a53a2c576a', 'priorQualificationSHA256': '7857f149ba2598898471345d032452c31834942f983b404199553c2bd5402700', 'priorReviewGatesSHA256': '73f439e1db9ec89d83836035cc066519323535ab73160d2997cf331b17598c3f'}
SCR13_CURRENT={'specification/review/cir-f03b4-q2-scr12/OWNER-RATIFICATION.json': '1730e578567697bcc93ee51f87eb53f9b3253478232022c57a44e6955dfc5765', 'protocol/conformance/qualification-status.json': 'd6d70d2ffe7b7eda866c93a7be1561615417fc1cfb7c093f721933ebf96ec410', 'specification/REVIEW-GATES.md': '00f6c3c18a198a87eba4be1cd41f931f912d2c9692f9f5af8269bea1d97b60de', 'protocol/ERROR-CODES.md': 'bd56434efdf2e749f7a0cfe2c7e07e85b1eddc677b78ad8e136b16e7c31380da', 'security/THREAT-MODEL.md': '00c7c22df5aa21cd836b259c8508bb6c184b33a22cc570e868ade0ce8a7e507d', 'protocol/PROVIDER-CONFORMANCE.md': 'b68f48723a5ae4ed71680da7ede30a5fabb7d0b7d5e870c646f761d1437c712d'}
SCR13_POLICY_PIN='b061a567d4fd1dc1c6aa59935a3604774c45b8ae639bed331b9e62f00cd8868e'
# SCR13 preserves historical build views and completes bounded residual inventory routing.
SCR13_POLICY="protocol/conformance/traceability/scr13-dispositions.json"
SCR12_RATIFICATION="specification/review/cir-f03b4-q2-scr12/OWNER-RATIFICATION.json"
SCR13_BASE="f2b73d38090840af09d705abfde9bc3305c87a3e"
SCR13_TREE="f3526715ed96539798675c544d6fd4d3ae361d18"
SCR13_MARKER=b"\n## Q2-SCR-12 owner ratification and SCR-13 residual inventory/governance review\n"
SCR13_STATUS="BOUNDED_RESIDUAL_INVENTORY_GOVERNANCE_REVIEW_CANDIDATE"


def scr13_prior(files,record,policy):
    require(policy['baseline']==SCR13_PINS and sha(files[SCR12_POLICY])==SCR13_PINS['priorPolicySHA256'], 'SCR13 predecessor identity')
    require(policy['currentPins']==SCR13_CURRENT and all(sha(files[p])==h for p,h in SCR13_CURRENT.items()),'SCR13 exact current source pins')
    fs=load(files[SCR12_POLICY])['findings'];ids=['SCR-F020','SCR-F021','SCR-F022']
    require([f['id'] for f in fs]==ids and record==load(files[SCR12_RATIFICATION]) and record['acceptedFindings']==[{'id':f['id'],'acceptedText':f['proposedText'],'witnesses':f['witnesses']} for f in fs],'SCR13 exact owner wording')
    require(record['ratifiedCommit']==SCR13_BASE and record['ratifiedTree']==SCR13_TREE and record['reviewPolicySHA256']==SCR13_PINS['priorPolicySHA256'] and record['status']=='OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN','SCR13 ratification scope')
    prior=dict(files); migrations=record['migrations'];require(len(migrations)==3,'SCR13 three migrations')
    for f,m in zip(fs,migrations):
        p=f['sourceRefs'][0]['path'];a=f['sourceRefs'][0]['excerpt'];b=f['proposedText']
        if f['id']=='SCR-F020':a+=' | Generate a new 128-bit keyID';b='Used membership keyID or previously recorded Circle-local authorization public key | '+b
        elif f['id']=='SCR-F021':b+=' No native mode/credential/restore qualification or production claim follows from design witnesses.'
        cur=files[p];require(m=={'path':p,'oldSHA256':next(v['sha256'] for v in SCR12_DOCS.values() if v['path']==p),'newSHA256':sha(cur),'edits':[{'findingID':f['id'],'oldText':a,'newText':b}]} and cur.count(b.encode())==1,'SCR13 exact migration')
        old=cur.replace(b.encode(),a.encode());require(sha(old)==m['oldSHA256'] and old.count(a.encode())==1 and old.replace(a.encode(),b.encode())==cur and len(old.splitlines())==len(cur.splitlines()),'SCR13 reversible bytes');prior[p]=old
    q=load(files[QUALIFICATION]);new=q.pop('q2scr13');require(new=={'status':SCR13_STATUS,'inputCommit':SCR13_BASE,'inputTree':SCR13_TREE,'review':'protocol/conformance/traceability/SCR13-REVIEW.md','policy':SCR13_POLICY,'ownerRatification':SCR12_RATIFICATION,'ratifiedFindings':ids,'ratifiedClarificationsCumulative':20,'predecessorResidualUnits':830,'inventoryDispositionTarget':'ALL_CURRENT_UNITS_ROUTED_AND_BOUNDED_REVIEWED','newOwnerReviewFindings':['SCR-F023','SCR-F024'],**SCR07_GATE},'SCR13 status scope')
    prior[QUALIFICATION]=canonical_owner_bytes(q);require(sha(prior[QUALIFICATION])==SCR13_PINS['priorQualificationSHA256'],'SCR13 qualification predecessor')
    require(files[SCR07_GATES].count(SCR13_MARKER)==1,'SCR13 gate marker');prior[SCR07_GATES]=files[SCR07_GATES].split(SCR13_MARKER)[0];require(sha(prior[SCR07_GATES])==SCR13_PINS['priorReviewGatesSHA256'],'SCR13 gate predecessor')
    return prior


def scr13_wire_checks(files):
    a=load(files[MACHINE['openapi'][0]]);w=load(files[MACHINE['wire'][0]]);p=a['components']['parameters'];c=a['components'];pat='^[A-Za-z0-9_-]{21}[AQgw]$'
    for key,name in [('CircleID','circleID'),('MemberID','memberID'),('NewKeyID','newKeyID')]:
        x=p[key];s=x['schema'];require(x['in']=='path' and x['name']==name and x['required'] is True and s['type']=='string' and s['minLength']==s['maxLength']==22 and s['pattern']==pat,'SCR13 canonical path ID '+key)
    x=p['ContentDigest'];s=x['schema'];require(x['in']=='header' and x['name']=='Content-Digest' and x['required'] is True and s['type']=='string' and s['minLength']==s['maxLength']==54 and s['pattern']=='^sha-256=:[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=:$','SCR13 digest lexical shape')
    for k in ('Conflict','FeatureUnavailable','Gone','PayloadTooLarge'):
        x=c['responses'][k];require(x['content']=={'application/problem+json':{'schema':{'$ref':'#/components/schemas/Problem'}}} and x['headers']=={'Cache-Control':{'required':True,'schema':{'type':'string','const':'no-store'}}},'SCR13 problem response '+k)
    headers={'CDA-Member-ID','Signature','Signature-Input'};require(set(c['securitySchemes'])==headers and a['security']==[{k:[] for k in headers}],'SCR13 joint proof declaration')
    for k in headers:
        x=c['securitySchemes'][k];require(x['in']=='header' and x['type']=='apiKey' and x['name']==k,'SCR13 header identity')
    require(a['openapi']=='3.1.0' and a['info']['title']=='Circle Delivery API' and a['info']['version']==load(files[EDITION])['edition']==load(files[MANIFEST])['protocolVersion'] and a['servers']==[{'url':'https://provider.example','description':'Example only; configure the selected provider origin.'}],'SCR13 edition/example metadata')
    o=a['paths']['/v1/capabilities']['get'];x=w['operations'][0];expected={'200':[],'400':['cda.invalid_request'],'414':['cda.invalid_request'],'429':['cda.rate_limited'],'431':['cda.invalid_request'],'503':['cda.provider_unavailable']}
    require(x['id']==o['operationId']=='getCapabilities' and x['method']=='GET' and x['path']=='/v1/capabilities' and x['request']=={'media':None,'schema':None} and o['security']==[] and 'requestBody' not in o and set(x['responses'])==set(o['responses'])==set(expected),'SCR13 public discovery operation')
    for status,codes in expected.items():
        z=x['responses'][status];r=o['responses'][status];r=c['responses'][r['$ref'].split('/')[-1]] if '$ref' in r else r
        media,schema=('application/json','Capabilities') if status=='200' else ('application/problem+json','Problem')
        require(z=={'media':media,'schema':schema,'codes':codes} and r['content']=={media:{'schema':{'$ref':'#/components/schemas/'+schema}}} and r['headers']['Cache-Control']=={'required':True,'schema':{'type':'string','const':'no-store'}} and 'WWW-Authenticate' not in r['headers'],'SCR13 discovery response '+status)
    return {'scope':'SELECTED_STRUCTURAL_PREDICATES_AND_PINNED_DESCRIPTIONS','semanticAdequacyAccepted':False,'actualEvidence':'NOT_RUN'}


def scr13_governance_checks(files):
    q=load(files[QUALIFICATION]);m=load(files[MANIFEST]);e=load(files[EDITION]);ids={x['id'] for x in m['cases']};ret=set(m['retiredIDs'])
    require(q['status']=='INTEGRATED_REVIEW_ONLY' and q['edition']==m['protocolVersion']==e['edition'] and not e['normativeFreeze'] and e['certification']=='NONE','SCR13 current governance gates')
    require(len(ids)==236 and len(ret)==5 and not ids&ret and set(q['retiredIDs'])==ret and len(q['revisedCases'])==len(set(q['revisedCases']))==31 and set(q['revisedCases'])<=ids,'SCR13 active/retired/historical case identities')
    require(Counter(x['id'] for x in q['actualCaseResults'])==Counter(x['id'] for x in m['cases']) and all(x['status']=='NOT_RUN' and x['reason'].strip() for x in q['actualCaseResults']),'SCR13 no case promotion')
    require(len(m['designSuites'])==q['designSuiteInventory']['count']==30 and q['designSuiteInventory']['evidenceCommit']==q['q1']['commit'] and q['designSuiteInventory']['evidenceTree']==q['q1']['tree'] and q['designSuiteInventory']['run']==q['q1']['run'] and q['q1']['actualCaseStatus']=='NOT_RUN','SCR13 Q1 design custody')
    for k,v in q.items():
        if not isinstance(v,dict):continue
        for key,value in SCR07_GATE.items():
            if key in v:require(v[key]==value,'SCR13 historical/current gate promotion '+k+':'+key)
    cross=files['protocol/conformance/formation-crosswalk.md'].decode();form=re.findall(r'^\| (FORM-\d\d) \|',cross,re.M);cfw=re.findall(r'^\| (CFW\d\d) \|.*\| (NOT_RUN) \|$',cross,re.M)
    require(form==[f'FORM-{i:02}' for i in range(1,29)] and [x[0] for x in cfw]==[f'CFW{i:02}' for i in range(1,33)] and all(x[1]=='NOT_RUN' for x in cfw) and 'CFW13 remains gated by CR-02.' in cross,'SCR13 FORM/CFW custody')
    ac=files['specification/review/AC-01-architecture-review.md'].decode();require(re.findall(r'^\| (AC-F\d{3}) \|',ac,re.M)==[f'AC-F{i:03}' for i in range(1,15)],'SCR13 AC finding inventory')
    fam=load(files[FAMILIES])['groups'];require([g['caseIDs'] for g in fam if g['id']=='REQ-MLS']==[[f'CDA-F{i:03}' for i in range(101,108)]+[f'CDA-M{i:03}' for i in range(1,23)]],'SCR13 current MLS case scope')
    cat=scr05_manifest_projection(m,files['protocol/PROVIDER-CONFORMANCE.md'].decode());require(len(cat)==236,'SCR13 current catalogue conservation')
    return {'activeCases':236,'retiredCases':5,'historicalRevisedCases':31,'designSuites':30,'FORM':28,'CFW':32,'ACFindings':14,'clientMLS':29,'independentReview':'PENDING','actualEvidence':'NOT_RUN'}


def scr13_review(policy,files,ledger,residual,previous_residual):
    require(policy['schemaVersion']==1 and policy['review']=='Q2-SCR-13' and policy['status']==SCR13_STATUS and policy['gate']==SCR07_GATE,'SCR13 review gate')
    require(sha(files[SCR13_POLICY])==SCR13_POLICY_PIN and policy==load(files[SCR13_POLICY]),'SCR13 reviewed policy identity')
    docs=policy['residualTextDocuments'];qual=policy['qualificationRationale'];scope=policy['projectionScope'];require(set(docs)=={'ac-01','cda-issues','cda-engine-qualification','cir-formation-crosswalk','cir-f02c-gates'},'SCR13 residual documents')
    require(all(sha(files[d['path']])==d['sha256'] for d in docs.values()),'SCR13 residual source pins')
    require(Counter(u['document'] for u in previous_residual if 'document' in u)=={'ac-01':61,'cda-issues':64,'cda-engine-qualification':24,'cir-formation-crosswalk':69,'cir-f02c-gates':77} and Counter(u['input'] for u in previous_residual if 'input' in u)=={'qualification':439,'openapi':73,'wire':23},'SCR13 exact predecessor residual')
    rows=[];structured=[];projection=[]
    for u in residual:
        if 'document' in u:
            k=u['document'];t=u['text'];section=u['headings'][-1] if u['headings'] else '';d=docs[k];require(u['path']==d['path'],'SCR13 source identity')
            if 'HEADING' in u['signals'] or re.fullmatch(r'\|\s*[-:| ]+\|?',t):reason='Structure and review navigation; not an independent normative acceptance.'
            elif section in d['sections']:reason=d['sections'][section]
            elif k=='cir-formation-crosswalk':reason='FORM requirement or CFW witness mapping to the integrated profile; actual witness remains NOT_RUN and CR-02 excluded. This mapping is not a CDA case or semantic equivalence proof.'
            elif k=='cir-f02c-gates' and section.startswith(('Q2-T','Q2-SCR-')):reason='Exact historical review-wave scope or current SCR13 bounded review record; do not promote author/design evidence or admit freeze.'
            elif k=='cda-issues' and (u['line']<=20 or t.startswith('**')):reason='Issue inventory/current candidate or resolution metadata; preserve explicit decision authority, actual qualification and later profile precedence; only OI-01 design resolved.'
            elif k in ('ac-01','cda-engine-qualification','cir-f02c-gates') and (t.startswith('**') or len(u['headings'])==1):reason='Document purpose/baseline and scope; historical references and prospective evidence only, not current product PASS.'
            else:raise ValueError('SCR13 missing text disposition '+k+':'+str(u['line'])+' '+section)
            rows.append({'sourceUnitID':u['id'],'area':k,'line':u['line'],'source':u,'originalIDs':u['obligationIDs'],'rationale':reason,'disposition':'BOUNDED_GOVERNANCE_AUTHOR_DISPOSITION','independentReview':'PENDING'})
        elif u['input']=='qualification':
            k=u['jsonPointer'].split('/')[1];require(k in qual and qual[k].strip(),'SCR13 qualification rationale '+k)
            structured.append({'id':u['id'],'input':u['input'],'pointer':u['jsonPointer'],'valueSHA256':u['valueSHA256'],'sourceSHA256':u['sourceSHA256'],'rationale':qual[k],'disposition':'BOUNDED_GOVERNANCE_AUTHOR_DISPOSITION','independentReview':'PENDING','actualEvidence':'NOT_RUN'})
        else:
            k=u['input'];p=u['jsonPointer'];match=[s for s in scope.get(k,[]) if p==s or p.startswith(s+'/')];require(len(match)==1,'SCR13 projection scope')
            projection.append({'id':u['id'],'input':k,'path':u['path'],'pointer':p,'valueSHA256':u['valueSHA256'],'sourceSHA256':u['sourceSHA256'],'rationale':'Selected structural predicates and exact source-pinned component/discovery metadata; no actual parser, authority or execution acceptance.','disposition':'RULE_CHECKED_STRUCTURAL_PROJECTION','semanticAdequacyAccepted':False,'independentReview':'PENDING','actualEvidence':'NOT_RUN'})
    require(Counter(r['input'] for r in projection)=={'openapi':73,'wire':23} and len(projection)==96,'SCR13 projection count')
    require({u['jsonPointer'].split('/')[1] for u in residual if u.get('input')=='qualification'}==set(qual),'SCR13 qualification disposition completeness')
    findings=policy['findings'];require([f['id'] for f in findings]==['SCR-F023','SCR-F024'] and all(f['decision']=='PROPOSED_CLARIFICATION_OWNER_REVIEW_REQUIRED' and f['actualEvidence']=='NOT_RUN' and f['independentReview']=='PENDING' and set(f['caseIDs'])<={c['id'] for c in ledger['caseIndex']} for f in findings),'SCR13 finding scope')
    return rows,structured,projection,[{**f,'sourceRefs':scr01_refs(f['sourceRefs'],files)} for f in findings]


def build_scr13(e,eh,files):
    policy=load(files[SCR13_POLICY]);record=load(files[SCR12_RATIFICATION]);prior=scr13_prior(files,record,policy)
    out,summary=build_scr12(e,eh,prior);ledger=load(out['ledger.json']);old=load(out['scr12-review.json']);old_t5=load(out['t5-consolidation.json']);docs=load(files[EDITION])['documents']
    oldunits={u['id']:u for u in ledger['sourceUnits']+ledger['structuredUnits']};units,per_doc=inventory(docs,files);machine,machine_inputs=machine_inventory(files);byline={(u['document'],u['line']):u for u in units};current={u['id']:u for u in units+machine};idmap={};migrations=[];migrated_paths={m['path'] for m in record['migrations']}
    for u in ledger['sourceUnits']:
        v=byline[(u['document'],u['line'])];idmap[u['id']]=v['id'];require(v['path']==u['path'],'SCR13 source path conservation')
        if u['path'] in migrated_paths:migrations.append({'historicalSource':u,'currentSource':v,'disposition':'OWNER_RATIFIED_LINE_REPLACEMENT' if u['text']!=v['text'] else 'REBOUND_UNCHANGED_LINE','independentReview':'PENDING'})
        elif u['path']==SCR07_GATES:require(u['text']==v['text'],'SCR13 historical gate line drift')
        else:require(u['text']==v['text'] and u['sourceSHA256']==v['sourceSHA256'],'SCR13 unrelated source drift')
    require(len(migrations)==492 and Counter(x['historicalSource']['path'] for x in migrations if x['disposition']=='OWNER_RATIFIED_LINE_REPLACEMENT')==Counter(migrated_paths),'SCR13 exact three supporting line edits')
    for u in ledger['structuredUnits']:
        v=current[u['id']];idmap[u['id']]=v['id'];require((u['input'],u['jsonPointer'],u['valueSHA256'])==(v['input'],v['jsonPointer'],v['valueSHA256']),'SCR13 prior structured value drift')
    require(len(idmap)==8161 and len(set(idmap.values()))==8161,'SCR13 predecessor unit conservation')
    previous=ledger['currentBindings']
    for b in previous:
        s=b['currentSource'];u=byline[(s['document'],s['line'])];require(s['path']==u['path'] and s['sourceUnitID']==u['id'] and s['sourceSHA256']==u['sourceSHA256'] and files[u['path']][s['byteStart']:s['byteEndExclusive']].decode()==s['quote'],'SCR13 unchanged obligation binding')
        u['obligationIDs'].append(b['obligationID']);u['semanticState']='SEED_PARTIALLY_DECOMPOSED'
    require(len(previous)==949,'SCR13 binding inventory')
    for u in units:u['obligationIDs'].sort()
    for d in per_doc:
        d['seedObligations']=sum(b['currentSource']['document']==d['id'] for b in previous);d['seedTouchedUnits']=sum(u['document']==d['id'] and bool(u['obligationIDs']) for u in units);d['fullyReviewedUnits']=0
    ledger.update(documents=per_doc,sourceUnits=units,structuredUnits=machine,structuredInputs=machine_inputs,currentBindings=previous)
    wps={x['id']:x for x in old_t5['workPackages']};pending=set()
    for x in old['workPackageProgress']:
        if x['remainingWithoutEitherReview']:
            require(x['remainingWithoutEitherReview']==x['unitCount']==wps[x['id']]['count'],'SCR13 predecessor partially reviewed work package');pending.update(wps[x['id']]['unitIDs'])
    require(len(pending)==830 and pending<=set(oldunits),'SCR13 predecessor residual unit IDs')
    oldproj=old['priorProjectionBindings']+old['projectionDispositions'];proj0={r['id'] for r in oldproj};require(len(proj0)==5347 and not pending&proj0,'SCR13 prior projections')
    a0=set(oldunits)-pending-proj0;require(len(a0)==1984,'SCR13 predecessor author inventory')
    new=set(current)-set(idmap.values());require(all((current[i].get('document')=='cir-f02c-gates' or (current[i].get('input')=='qualification' and current[i]['jsonPointer'].startswith('/q2scr13/'))) for i in new),'SCR13 additions scope')
    residual_ids={idmap[i] for i in pending}|new;residual=[u for u in units+machine if u['id'] in residual_ids]
    rows,structured,projection,findings=scr13_review(policy,files,ledger,residual,[oldunits[i] for i in pending]);wire=scr13_wire_checks(files);gov=scr13_governance_checks(files)
    prior_proj=[]
    for r in oldproj:
        u=current[r['id']];require((u['input'],u['jsonPointer'],u['valueSHA256'])==(r['input'],r['pointer'],r['valueSHA256']),'SCR13 exact prior projection');prior_proj.append({'id':r['id'],'input':r['input'],'pointer':r['pointer'],'valueSHA256':r['valueSHA256'],'currentSourceSHA256':u['sourceSHA256'],'disposition':'REBOUND_PRIOR_PROJECTION','independentReview':'PENDING','actualEvidence':'NOT_RUN'})
    reviewed={r['sourceUnitID'] for r in rows}|{r['id'] for r in structured};pnew={r['id'] for r in projection};require(not reviewed&pnew and reviewed|pnew==residual_ids,'SCR13 residual dispositions partition')
    author={idmap[i] for i in a0}|reviewed;projected=proj0|pnew;require(not author&projected and author|projected==set(current),'SCR13 complete bounded inventory disposition')
    t5=t5_consolidation(load(files[T5_POLICY]),ledger,files);packages=[]
    for q in t5['workPackages']:
        a=sum(i in author for i in q['unitIDs']);p=sum(i in projected for i in q['unitIDs']);require(a+p==q['count'],'SCR13 package coverage');packages.append({'id':q['id'],'source':q['source'],'scope':q['scope'],'unitCount':q['count'],'authorDispositionCount':a,'ruleCheckedProjectionCount':p,'remainingWithoutEitherReview':0,'status':'AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT' if a==q['count'] else 'PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN' if p==q['count'] else 'MIXED_DISPOSITION_COMPLETE_PENDING_INDEPENDENT','independentReview':'PENDING'})
    require(sum(q['unitCount'] for q in packages)==len(current) and sum(q['authorDispositionCount'] for q in packages)==len(author) and sum(q['ruleCheckedProjectionCount'] for q in packages)==len(projected),'SCR13 queue conservation')
    tests=[]
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,IndexError,TypeError):tests.append(name)
        else:raise ValueError('invalid SCR13 input accepted: '+name)
    for p in SCR13_CURRENT:
        f=dict(files);f[p]+=b' ';reject('scr13-current-drift:'+p,lambda:scr13_prior(f,record,policy))
    p=copy.deepcopy(policy);p['gate']['semanticClosure']=True;reject('scr13-closure-promotion',lambda:scr13_review(p,files,ledger,residual,[oldunits[i] for i in pending]))
    reject('scr13-residual-omission',lambda:scr13_review(policy,files,ledger,residual,[oldunits[i] for i in list(pending)[1:]]))
    for name,p,mut in [('path-id',MACHINE['openapi'][0],lambda a:a['components']['parameters']['CircleID']['schema'].update(maxLength=23)),('digest',MACHINE['openapi'][0],lambda a:a['components']['parameters']['ContentDigest']['schema'].update(minLength=53)),('joint-proof',MACHINE['openapi'][0],lambda a:a['security'][0].pop('Signature')),('problem-cache',MACHINE['openapi'][0],lambda a:a['components']['responses']['Gone']['headers'].clear()),('discovery-auth',MACHINE['openapi'][0],lambda a:a['paths']['/v1/capabilities']['get'].update(security=[{}])),('discovery-code',MACHINE['wire'][0],lambda a:a['operations'][0]['responses']['503']['codes'].clear())]:
        f=dict(files);a=load(f[p]);mut(a);f[p]=canonical_owner_bytes(a);reject('scr13-'+name,lambda:scr13_wire_checks(f))
    for name,mut in [('actual-promotion',lambda q:q['actualCaseResults'][0].update(status='PASS')),('retired-identity',lambda q:q['retiredIDs'].pop()),('historical-promotion',lambda q:q['q2scr12'].update(semanticClosure=True)),('q1-custody',lambda q:q['q1'].update(tree='0'*40))]:
        f=dict(files);q=load(f[QUALIFICATION]);mut(q);f[QUALIFICATION]=canonical_owner_bytes(q);reject('scr13-'+name,lambda:scr13_governance_checks(f))
    f=dict(files);p='protocol/conformance/formation-crosswalk.md';f[p]=f[p].replace(b'CFW13 | 1, 5.5 (CR-02) | M/P/N/D recovery; CR-02 BLOCKED | NOT_RUN',b'CFW13 | 1, 5.5 (CR-02) | M/P/N/D recovery; CR-02 BLOCKED | PASS');reject('scr13-cfw13-promotion',lambda:scr13_governance_checks(f))
    s={'status':'SCR13_BOUNDED_RESIDUAL_INVENTORY_GOVERNANCE_REVIEW_OPEN','ownerRatifiedFindingsCumulative':20,'predecessorResidualUnits':830,'newGovernanceInventoryUnits':len(new),'textUnitsReviewed':len(rows),'structuredAuthorUnitsReviewed':len(structured),'projectionLeafUnitsThisWave':len(projection),'projectionByInput':dict(Counter(r['input'] for r in projection)),'newOwnerReviewFindings':len(findings),'modelWitnessesThisWave':0,'authorDispositionUnitsCumulative':len(author),'ruleCheckedProjectionUnitsCumulative':len(projected),'inventoryUnitsWithEitherReview':len(author|projected),'inventoryUnitsWithoutEitherReview':0,'inventoryUnits':len(current),'authorDispositionCompleteWorkPackages':sum(q['status']=='AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT' for q in packages),'projectionCompleteWorkPackages':sum(q['status']=='PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN' for q in packages),'mixedDispositionCompleteWorkPackages':sum(q['status']=='MIXED_DISPOSITION_COMPLETE_PENDING_INDEPENDENT' for q in packages),'workPackagesAwaitingIndependentReview':len(packages),'acceptedCanonicalSemanticCount':None,'independentReviewsAccepted':0,'actualCaseNOT_RUN':236,'negativeChecks':{'passed':len(tests),'names':tests},**SCR07_GATE}
    review={'summary':s,'ownerRatification':record,'ratifiedCurrentSpans':scr01_refs([{'path':m['path'],'excerpt':f['acceptedText']} for m,f in zip(record['migrations'],record['acceptedFindings'])],files),'sourceMigrations':migrations,'priorProjectionBindings':prior_proj,'sourceDispositions':rows,'structuredDispositions':structured,'projectionDispositions':projection,'wireChecks':wire,'governanceChecks':gov,'findings':findings,'workPackageProgress':packages,'gate':policy['gate']}
    summary.update(sourceUnits=len(units),sourceUnitsByDocumentRole=dict(Counter(u['documentRole'] for u in units)),sourceUnitsWithBCP14Tokens=sum('BCP14_TOKEN' in u['signals'] for u in units),sourceUnitsWithoutBCP14Tokens=sum('BCP14_TOKEN' not in u['signals'] for u in units),sourceUnitStates=dict(Counter(u['semanticState'] for u in units)),structuredInputs=len(machine_inputs),structuredLeafUnits=len(machine),t5=t5['summary'],scr13=s)
    summary['negativeChecks']['names']+=tests;summary['negativeChecks']['passed']=len(summary['negativeChecks']['names']);ledger.update(summary=summary,t5Summary=t5['summary'],scr13Summary=s)
    out.update({'ledger.json':canonical(ledger),'summary.json':canonical(summary),'scr13-review.json':canonical(review),'t5-consolidation.json':canonical(t5),'t5-review-queue.tsv':tsv(['kind','source','scope','id','count','status'],([q['kind'],q['source'],q['scope'],q['id'],q['count'],q['status']] for q in t5['workPackages'])),'source-units.tsv':tsv(['id','document','role','line','state','signals','obligations','text'],([u['id'],u['document'],u['documentRole'],u['line'],u['semanticState'],' '.join(u['signals']),' '.join(u['obligationIDs']),u['text']] for u in units)),'scr13-source-dispositions.tsv':tsv(['sourceUnitID','area','line','disposition','rationale','independentReview'],([r['sourceUnitID'],r['area'],r['line'],r['disposition'],r['rationale'],r['independentReview']] for r in rows)),'scr13-structured-dispositions.tsv':tsv(['id','input','pointer','valueSHA256','disposition','rationale','independentReview'],([r['id'],r['input'],r['pointer'],r['valueSHA256'],r['disposition'],r['rationale'],r['independentReview']] for r in structured+projection)),'scr13-findings.tsv':tsv(['id','classification','finding','proposedText','decision'],([r['id'],r['classification'],r['finding'],r['proposedText'],r['decision']] for r in findings)),'scr13-work-package-progress.tsv':tsv(['id','source','scope','units','authorDisposition','projection','remaining','status','independentReview'],([r['id'],r['source'],r['scope'],r['unitCount'],r['authorDispositionCount'],r['ruleCheckedProjectionCount'],r['remainingWithoutEitherReview'],r['status'],r['independentReview']] for r in packages))})
    out.pop('SHA256SUMS');out['SHA256SUMS']=''.join(sha(b)+'  '+name+'\n' for name,b in sorted(out.items())).encode('ascii')
    return out,summary


# SCR14 integrates the final approved clarifications and prepares static review work packets.
# It does not create an AC-05 actual review-evidence bundle or independent decisions.
SCR14_PINS = {'commit': '2a4be19384bece7ee0beb8298cb50093c1fb984a', 'tree': '3d7eab3e1f9cdead7c25c7db44da36bdc29ef856', 'priorPolicySHA256': 'b061a567d4fd1dc1c6aa59935a3604774c45b8ae639bed331b9e62f00cd8868e', 'priorQualificationSHA256': 'd6d70d2ffe7b7eda866c93a7be1561615417fc1cfb7c093f721933ebf96ec410', 'priorReviewGatesSHA256': '00f6c3c18a198a87eba4be1cd41f931f912d2c9692f9f5af8269bea1d97b60de'}
SCR14_CURRENT = {'specification/review/cir-f03b4-q2-scr13/OWNER-RATIFICATION.json': 'b84321222897797d217afd40468c40973311ea1f61d2626373890b4abd79a2d1', 'protocol/conformance/qualification-status.json': '569d9edb9774bb2c2913a2d747a427c3a9a939c7ebe90bfad0935921d2317b44', 'specification/REVIEW-GATES.md': 'caebb5a2841e57652b612ab75cbb364794e909a22981581617e5252fa8838684', 'protocol/MLS-ENGINE-QUALIFICATION.md': '5143b06469fbe859ca82a7bc9e2144410606deb274cb2e535843097b74e387c1', 'specification/OPEN-ISSUES.md': 'e0dec8b18ed59bd09ec4fbb968c6bacbf5fc602fcfb4db339f9520466f79cc17', 'protocol/conformance/traceability/SCR14-REVIEW.md': 'f305bd08afe3f59e71bb8fbbd16690caf7afa02b0ab37603c1e30739cbf30ca0', 'protocol/conformance/traceability/SCR14-INDEPENDENT-REVIEW.md': '220c64e68903a90bfa56a5bba83d8e48bba737711baf9b363159f104717048d1'}
SCR14_POLICY_PIN = 'd3dc6e9d07aa1244401846886b104f22ae9693b1307dae7333ea9de48211a1d6'
SCR14_STATUS = 'FINAL_INTEGRATION_INDEPENDENT_REVIEW_PREPARATION_CANDIDATE'
SCR14_MARKER = b'\n## Q2-SCR-13 owner ratification and SCR-14 final integration/review preparation\n'
SCR14_POLICY = "protocol/conformance/traceability/scr14-dispositions.json"
SCR13_RATIFICATION = "specification/review/cir-f03b4-q2-scr13/OWNER-RATIFICATION.json"
SCR14_PACKET_KIND = "STATIC_SOURCE_SEMANTIC_REVIEW_WORK_PACKETS"
SCR14_PACKET_STATUS = "PREPARED_NOT_SUBMITTED_PENDING_INDEPENDENT_ACCEPTANCE"
SCR14_EDIT = "The initial thirteen client/MLS gates and seven formation gates are historical subsets; the current case inventory is stated under OI-09."


def scr14_prior(files, record, policy):
    require(policy['baseline'] == SCR14_PINS and sha(files[SCR13_POLICY]) == SCR14_PINS['priorPolicySHA256'], 'SCR14 predecessor identity')
    require(policy['currentPins'] == SCR14_CURRENT and all(sha(files[p]) == h for p, h in SCR14_CURRENT.items()), 'SCR14 current source pins')
    fs = load(files[SCR13_POLICY])['findings']
    require([f['id'] for f in fs] == ['SCR-F023', 'SCR-F024'], 'SCR14 prior finding inventory')
    require(record == load(files[SCR13_RATIFICATION]) and record['acceptedFindings'] == [{'id': f['id'], 'acceptedText': f['proposedText'], 'witnesses': f['witnesses']} for f in fs], 'SCR14 exact owner wording')
    require(record['ratifiedCommit'] == SCR14_PINS['commit'] and record['ratifiedTree'] == SCR14_PINS['tree'] and record['reviewPolicySHA256'] == SCR14_PINS['priorPolicySHA256'] and record['status'] == 'OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN', 'SCR14 ratification authority scope')
    prior = dict(files)
    old_docs = load(files[SCR13_POLICY])['residualTextDocuments']
    expected = []
    for f in fs:
        p = f['sourceRefs'][0]['path']
        edits = [{'findingID': f['id'], 'oldText': f['sourceRefs'][0]['excerpt'], 'newText': f['proposedText']}]
        if f['id'] == 'SCR-F024':
            edits.append({'findingID': f['id'], 'oldText': f['sourceRefs'][1]['excerpt'], 'newText': SCR14_EDIT})
        expected.append({'path': p, 'oldSHA256': next(d['sha256'] for d in old_docs.values() if d['path'] == p), 'newSHA256': sha(files[p]), 'edits': edits})
    require(record['migrations'] == expected, 'SCR14 exact two-document three-edit migration')
    for migration in expected:
        p = migration['path']; cur = files[p]; old = cur
        for edit in reversed(migration['edits']):
            a, b = edit['oldText'].encode(), edit['newText'].encode()
            require(old.count(b) == 1, 'SCR14 approved text occurrence')
            old = old.replace(b, a)
        require(sha(old) == migration['oldSHA256'] and len(old.splitlines()) == len(cur.splitlines()), 'SCR14 predecessor source reconstruction')
        restored = old
        for edit in migration['edits']:
            a, b = edit['oldText'].encode(), edit['newText'].encode()
            require(restored.count(a) == 1, 'SCR14 original text occurrence')
            restored = restored.replace(a, b)
        require(restored == cur, 'SCR14 reversible migration bytes')
        prior[p] = old
    q = load(files[QUALIFICATION]); status = q.pop('q2scr14')
    require(status == policy['qualificationStatus'] and status['status'] == SCR14_STATUS and status['inputCommit'] == SCR14_PINS['commit'] and status['inputTree'] == SCR14_PINS['tree'] and status['ratifiedFindings'] == ['SCR-F023', 'SCR-F024'] and status['ratifiedClarificationsCumulative'] == 22 and status['newOwnerReviewFindings'] == [], 'SCR14 qualification scope')
    require(all(status[k] == v for k, v in SCR07_GATE.items()), 'SCR14 no qualification promotion')
    prior[QUALIFICATION] = canonical_owner_bytes(q)
    require(sha(prior[QUALIFICATION]) == SCR14_PINS['priorQualificationSHA256'], 'SCR14 prior qualification bytes')
    marker = SCR14_MARKER.encode() if isinstance(SCR14_MARKER, str) else SCR14_MARKER
    require(files[SCR07_GATES].count(marker) == 1, 'SCR14 gates boundary')
    prior[SCR07_GATES] = files[SCR07_GATES].split(marker)[0]
    require(sha(prior[SCR07_GATES]) == SCR14_PINS['priorReviewGatesSHA256'], 'SCR14 prior gates bytes')
    return prior


def scr14_findings_register(files):
    findings = {}; decisions = {}
    for wave in range(1, 14):
        p = f'protocol/conformance/traceability/scr{wave:02}-dispositions.json'
        for f in load(files[p]).get('findings', []):
            require(f['id'] not in findings, 'SCR14 duplicate historical finding')
            findings[f['id']] = (p, f)
        r = f'specification/review/cir-f03b4-q2-scr{wave:02}/OWNER-RATIFICATION.json'
        if r not in files:
            require(wave == 4, 'SCR14 missing prior ratification')
            continue
        record = load(files[r])
        require(record['status'] == 'OWNER_RATIFIED_CLARIFICATIONS_INDEPENDENT_QUALIFICATION_OPEN' and record['reviewPolicySHA256'] == sha(files[p]), 'SCR14 ratification provenance')
        for a in record['acceptedFindings']:
            require(a['id'] not in decisions, 'SCR14 duplicate owner decision')
            decisions[a['id']] = (r, record, a)
    require(set(findings) == {f'SCR-F{i:03}' for i in range(1, 25)} and set(decisions) == set(findings) - {'SCR-F004', 'SCR-F005'}, 'SCR14 complete finding and decision register')
    rows = []
    for key in sorted(findings):
        p, f = findings[key]
        row = {'id': key, 'originalPolicy': p, 'originalPolicySHA256': sha(files[p]), 'historicalFinding': f, 'independentReview': 'PENDING', 'actualEvidence': 'NOT_RUN'}
        if key in decisions:
            r, record, a = decisions[key]
            require(a['acceptedText'] == f['proposedText'], 'SCR14 ratified text conservation')
            paths = sorted({x['path'] for x in f['sourceRefs']})
            matches = [path for path in paths if a['acceptedText'].encode() in files[path]]
            require(len(matches) == 1 and files[matches[0]].count(a['acceptedText'].encode()) == 1, 'SCR14 integrated clarification occurrence: ' + key)
            row.update(status='OWNER_RATIFIED_CLARIFICATION', acceptedText=a['acceptedText'], acceptedTextSHA256=sha(a['acceptedText'].encode()), ownerRatification=r, ownerRatificationSHA256=sha(files[r]), ratifiedCommit=record['ratifiedCommit'], ratifiedTree=record['ratifiedTree'], currentAcceptedSpans=scr01_refs([{'path': matches[0], 'excerpt': a['acceptedText']}], files))
        else:
            expected = 'SOURCE_CONSISTENT_COMPOSITION_EXECUTION_OPEN' if key == 'SCR-F004' else 'SOURCE_CONSISTENT_BOUNDARIES_EXECUTION_OPEN'
            require(f['disposition'] == expected and f['ownerDecisionRequired'] is False, 'SCR14 source-consistent finding status')
            row.update(status=expected, ownerRatification=None, currentSupportingSpans=scr01_refs(f['sourceRefs'], files))
        rows.append(row)
    return {'schemaVersion': 1, 'review': 'Q2-SCR-14', 'status': 'OWNER_DECISIONS_INTEGRATED_INDEPENDENT_REVIEW_OPEN', 'ownerRatifiedClarifications': 22, 'sourceConsistentExecutionOpen': 2, 'newOwnerDecisionFindings': [], 'findings': rows, 'gate': dict(SCR07_GATE)}


def scr14_packet_context(ledger, t5, policy):
    units = {u['id']: u for u in ledger['sourceUnits'] + ledger['structuredUnits']}
    packages = {q['id']: q for q in t5['workPackages']}
    scopes = policy['reviewScopes']; source_owner = {}
    require(len(scopes) == 8 and len({s['id'] for s in scopes}) == len(scopes), 'SCR14 review scope identity')
    for scope in scopes:
        require(scope['title'].strip() and scope['sourceIDs'] and len(scope['sourceIDs']) == len(set(scope['sourceIDs'])) and scope['acceptanceChecklist'] and all(x.strip() for x in scope['acceptanceChecklist']) and scope['reviewerExpertise'] and all(x.strip() for x in scope['reviewerExpertise']), 'SCR14 review scope substance')
        require(set(scope['dependencies']) <= {s['id'] for s in scopes} and scope['id'] not in scope['dependencies'], 'SCR14 coordination dependencies')
        require(set(scope.get('caseFamilyIDs', [])) <= {g['id'] for g in ledger['requirementFamilies']} and set(scope.get('gapPlanObligationIDs', [])) <= {g['obligationID'] for g in t5['knownGaps']}, 'SCR14 family and gap-plan references')
        for source in scope['sourceIDs']:
            require(source not in source_owner, 'SCR14 duplicate source assignment')
            source_owner[source] = scope['id']
    require(set(source_owner) == {q['source'] for q in packages.values()}, 'SCR14 complete source assignment')
    candidate_owner = {b['obligationID']: source_owner[b['currentSource']['document']] for b in ledger['currentBindings']}
    require(len(candidate_owner) == len(ledger['obligations']) == 949, 'SCR14 original candidate ownership')
    require(policy['globalAcceptanceChecklist'] and all(x.strip() for x in policy['globalAcceptanceChecklist']), 'SCR14 global acceptance questions')
    return units, packages, source_owner, candidate_owner


def scr14_scope_members(scope, ledger, t5, context):
    units, packages, source_owner, candidate_owner = context
    package_ids = sorted(q['id'] for q in packages.values() if source_owner[q['source']] == scope['id'])
    unit_ids = sorted(i for k in package_ids for i in packages[k]['unitIDs'])
    candidate_ids = sorted(i for i, owner in candidate_owner.items() if owner == scope['id'])
    candidate_set = set(candidate_ids)
    case_ids = {row['caseID'] for row in t5['caseAudit'] if candidate_set & set(row['obligationIDs'])}
    for family in ledger['requirementFamilies']:
        if family['id'] in scope.get('caseFamilyIDs', []):
            case_ids.update(family['caseIDs'])
    # Catalogue/evidence review explicitly includes all cases, including the seven
    # without original seed links. Other case lists overlap by design.
    if set(scope['sourceIDs']) & {'cda-tests', 'manifest', 'families'}:
        case_ids.update(c['id'] for c in ledger['caseIndex'])
    groups = [g for g in t5['candidateGroups'] if candidate_set & set(g['members'])]
    relations = [r for r in t5['relations'] if r['from'] in candidate_set or r['to'] in candidate_set]
    gaps = [g for g in t5['knownGaps'] if g['obligationID'] in candidate_set]
    require({g['obligationID'] for g in gaps} == set(scope.get('gapPlanObligationIDs', [])), 'SCR14 planned gap ownership')
    return package_ids, unit_ids, candidate_ids, sorted(case_ids), groups, relations, gaps


def scr14_prepare_packets(ledger, t5, files, policy, e, eh):
    context = scr14_packet_context(ledger, t5, policy)
    units, work, source_owner, candidate_owner = context
    scopes = []
    for scope in policy['reviewScopes']:
        wp, ids, candidates, cases, groups, relations, gaps = scr14_scope_members(scope, ledger, t5, context)
        source_rows = []
        for source in sorted(scope['sourceIDs']):
            own = [units[i] for i in ids if units[i].get('document', units[i].get('input')) == source]
            paths = {u['path'] for u in own}; require(len(paths) == 1, 'SCR14 unique source path')
            path = next(iter(paths))
            source_rows.append({'id': source, 'path': path, 'sha256': sha(files[path]), 'unitCount': len(own)})
        scopes.append({'id': scope['id'], 'title': scope['title'], 'status': SCR14_PACKET_STATUS, 'sourceIDs': sorted(scope['sourceIDs']), 'sources': source_rows, 'workPackageIDs': wp, 'unitIDs': ids, 'workPackages': [work[k] for k in wp], 'candidateIDs': candidates, 'candidateBindings': sorted((b for b in ledger['currentBindings'] if b['obligationID'] in candidates), key=lambda b: b['obligationID']), 'caseIDs': cases, 'caseExpectations': [c for c in ledger['caseIndex'] if c['id'] in cases], 'caseScope': 'OVERLAPPING_EXPECTATION_REVIEW_NOT_ACTUAL_EXECUTION', 'identityGroups': [{'group': g, 'scopeIDs': sorted({candidate_owner[i] for i in g['members']})} for g in groups], 'relationDependencies': [{'relation': r, 'fromScope': candidate_owner[r['from']], 'toScope': candidate_owner[r['to']]} for r in relations], 'gapWitnessPlans': gaps, 'reviewerExpertise': scope['reviewerExpertise'], 'acceptanceChecklist': scope['acceptanceChecklist'], 'coordinationDependencies': scope['dependencies'], 'reviewerAssignment': 'UNASSIGNED', 'independentDecision': None, 'semanticAdequacyAccepted': False, 'actualEvidence': 'NOT_RUN'})
        scopes[-1]['caseFamilyIDs'] = sorted(scope.get('caseFamilyIDs', []))
        scopes[-1]['gapPlanObligationIDs'] = sorted(scope.get('gapPlanObligationIDs', []))
    return {'schemaVersion': 1, 'review': 'Q2-SCR-14', 'kind': SCR14_PACKET_KIND, 'status': SCR14_PACKET_STATUS, 'inputIdentity': {'publicationGitCommit': e['gitCommit'], 'publicationGitTree': e['gitTree'], 'publicationEvidenceSHA256': eh, 'policySHA256': sha(files[SCR14_POLICY]), 'manifestSHA256': sha(files[MANIFEST]), 'familiesSHA256': sha(files[FAMILIES])}, 'baseline': dict(SCR14_PINS), 'scopeMeaning': 'Work packages, inventory units and original candidates are partitioned exactly once. Case expectations and cross-scope semantic dependencies intentionally overlap. These are preparation packets, not signed AC-05 actual review-evidence packages or reviewer decisions.', 'globalAcceptanceChecklist': policy['globalAcceptanceChecklist'], 'openSemanticWork': {'canonicalSemanticCount': None, 'identityGroups': t5['candidateGroups'], 'relations': t5['relations'], 'gapWitnessPlans': t5['knownGaps'], 'mappingCorrections': t5['corrections'], 'ACFindingIDs': [f'AC-F{i:03}' for i in range(1, 15)], 'ACFindingsStatus': 'OPEN', 'publicationRights': 'OPEN', 'CR02': 'BLOCKED', 'CFW13': 'NOT_RUN_BLOCKED_BY_CR02', 'independentReview': 'PENDING'}, 'packages': scopes, 'gate': dict(SCR07_GATE)}


def scr14_validate_packets(packet, ledger, t5, files, policy, e, eh):
    require(packet['schemaVersion'] == 1 and packet['review'] == 'Q2-SCR-14' and packet['kind'] == SCR14_PACKET_KIND and packet['status'] == SCR14_PACKET_STATUS and packet['gate'] == SCR07_GATE, 'SCR14 packet nonacceptance boundary')
    identity = packet['inputIdentity']
    require(identity == {'publicationGitCommit': e['gitCommit'], 'publicationGitTree': e['gitTree'], 'publicationEvidenceSHA256': eh, 'policySHA256': sha(files[SCR14_POLICY]), 'manifestSHA256': sha(files[MANIFEST]), 'familiesSHA256': sha(files[FAMILIES])}, 'SCR14 packet exact publication identity')
    require(packet['baseline'] == SCR14_PINS and packet['globalAcceptanceChecklist'] == policy['globalAcceptanceChecklist'], 'SCR14 packet review policy')
    context = scr14_packet_context(ledger, t5, policy)
    units, work, source_owner, candidate_owner = context
    require([p['id'] for p in packet['packages']] == [s['id'] for s in policy['reviewScopes']], 'SCR14 packet scope inventory')
    all_wp = []; all_units = []; all_candidates = []; all_cases = set()
    for p, scope in zip(packet['packages'], policy['reviewScopes']):
        wp, ids, candidates, cases, groups, relations, gaps = scr14_scope_members(scope, ledger, t5, context)
        require(p['title'] == scope['title'] and p['sourceIDs'] == sorted(scope['sourceIDs']) and p['workPackageIDs'] == wp and p['unitIDs'] == ids and p['workPackages'] == [work[k] for k in wp], 'SCR14 exact work-package and unit membership')
        require(p['candidateIDs'] == candidates and p['candidateBindings'] == sorted((b for b in ledger['currentBindings'] if b['obligationID'] in candidates), key=lambda b: b['obligationID']), 'SCR14 exact original candidate membership')
        require(p['caseIDs'] == cases and p['caseExpectations'] == [c for c in ledger['caseIndex'] if c['id'] in cases] and p['caseScope'] == 'OVERLAPPING_EXPECTATION_REVIEW_NOT_ACTUAL_EXECUTION', 'SCR14 case audit scope conservation')
        require(p['caseFamilyIDs'] == sorted(scope.get('caseFamilyIDs', [])) and p['gapPlanObligationIDs'] == sorted(scope.get('gapPlanObligationIDs', [])), 'SCR14 case-family and gap-plan scope')
        require(len(p['sources']) == len(scope['sourceIDs']) and [r['id'] for r in p['sources']] == sorted(scope['sourceIDs']), 'SCR14 source inventory')
        for row in p['sources']:
            own = [units[i] for i in ids if units[i].get('document', units[i].get('input')) == row['id']]
            require(row['unitCount'] == len(own) and {u['path'] for u in own} == {row['path']} and row['sha256'] == sha(files[row['path']]) and all(u['sourceSHA256'] == row['sha256'] for u in own), 'SCR14 current source hash binding')
        require(p['identityGroups'] == [{'group': g, 'scopeIDs': sorted({candidate_owner[i] for i in g['members']})} for g in groups] and p['relationDependencies'] == [{'relation': r, 'fromScope': candidate_owner[r['from']], 'toScope': candidate_owner[r['to']]} for r in relations] and p['gapWitnessPlans'] == gaps, 'SCR14 semantic dependency conservation')
        require(p['reviewerExpertise'] == scope['reviewerExpertise'] and p['acceptanceChecklist'] == scope['acceptanceChecklist'] and p['coordinationDependencies'] == scope['dependencies'], 'SCR14 scope-specific acceptance requirements')
        require(p['status'] == SCR14_PACKET_STATUS and p['reviewerAssignment'] == 'UNASSIGNED' and p['independentDecision'] is None and p['semanticAdequacyAccepted'] is False and p['actualEvidence'] == 'NOT_RUN', 'SCR14 no reviewer or actual evidence fabrication')
        all_wp += p['workPackageIDs']; all_units += p['unitIDs']; all_candidates += p['candidateIDs']; all_cases.update(p['caseIDs'])
    require(len(all_wp) == len(set(all_wp)) == len(work) and set(all_wp) == set(work), 'SCR14 work-package partition')
    require(len(all_units) == len(set(all_units)) == len(units) and set(all_units) == set(units), 'SCR14 inventory-unit partition')
    require(len(all_candidates) == len(set(all_candidates)) == 949 and set(all_candidates) == set(candidate_owner), 'SCR14 candidate partition')
    require(all_cases == {c['id'] for c in ledger['caseIndex']} and len(all_cases) == 236, 'SCR14 all current cases auditable')
    o = packet['openSemanticWork']
    require(o['canonicalSemanticCount'] is None and o['identityGroups'] == t5['candidateGroups'] and o['relations'] == t5['relations'] and o['gapWitnessPlans'] == t5['knownGaps'] and o['mappingCorrections'] == t5['corrections'], 'SCR14 outstanding semantic decisions conserved')
    require(o['ACFindingIDs'] == [f'AC-F{i:03}' for i in range(1, 15)] and o['ACFindingsStatus'] == o['publicationRights'] == 'OPEN' and o['CR02'] == 'BLOCKED' and o['CFW13'] == 'NOT_RUN_BLOCKED_BY_CR02' and o['independentReview'] == 'PENDING', 'SCR14 broader closure gates')


def build(bundle):
    e, eh, files = bundle_read(bundle)
    policy = load(files[SCR14_POLICY]); record = load(files[SCR13_RATIFICATION])
    require(policy['schemaVersion'] == 1 and policy['review'] == 'Q2-SCR-14' and policy['status'] == SCR14_STATUS and policy['gate'] == SCR07_GATE and policy['findings'] == [], 'SCR14 review scope')
    require(sha(files[SCR14_POLICY]) == SCR14_POLICY_PIN, 'SCR14 exact reviewed policy')
    prior = scr14_prior(files, record, policy)
    out, summary = build_scr13(e, eh, prior)
    preserved_reports = {p: sha(b) for p, b in out.items() if p.startswith('scr')}
    ledger = load(out['ledger.json']); old = load(out['scr13-review.json']); old_t5 = load(out['t5-consolidation.json'])
    require(old['summary']['inventoryUnits'] == old['summary']['inventoryUnitsWithEitherReview'] == 8183 and old['summary']['inventoryUnitsWithoutEitherReview'] == 0, 'SCR14 complete predecessor disposition baseline')
    oldunits = {u['id']: u for u in ledger['sourceUnits'] + ledger['structuredUnits']}
    units, per_doc = inventory(load(files[EDITION])['documents'], files)
    machine, machine_inputs = machine_inventory(files)
    current = {u['id']: u for u in units + machine}; byline = {(u['document'], u['line']): u for u in units}
    idmap = {}; migrations = []; paths = {m['path'] for m in record['migrations']}
    for u in ledger['sourceUnits']:
        v = byline[u['document'], u['line']]; idmap[u['id']] = v['id']
        require(v['path'] == u['path'], 'SCR14 source path conservation')
        if u['path'] in paths:
            migrations.append({'historicalSource': u, 'currentSource': v, 'disposition': 'OWNER_RATIFIED_LINE_REPLACEMENT' if u['text'] != v['text'] else 'REBOUND_UNCHANGED_LINE', 'independentReview': 'PENDING'})
        elif u['path'] == SCR07_GATES:
            require(u['text'] == v['text'], 'SCR14 historical gate line drift')
        else:
            require(u['text'] == v['text'] and u['sourceSHA256'] == v['sourceSHA256'], 'SCR14 unrelated source drift')
    require(len(migrations) == 88 and Counter(m['currentSource']['path'] for m in migrations if m['disposition'] == 'OWNER_RATIFIED_LINE_REPLACEMENT') == {'protocol/MLS-ENGINE-QUALIFICATION.md': 1, 'specification/OPEN-ISSUES.md': 2}, 'SCR14 exact integration line scope')
    for u in ledger['structuredUnits']:
        v = current[u['id']]; idmap[u['id']] = v['id']
        require((u['input'], u['jsonPointer'], u['valueSHA256']) == (v['input'], v['jsonPointer'], v['valueSHA256']), 'SCR14 prior structured value drift')
    require(len(idmap) == len(set(idmap.values())) == 8183, 'SCR14 predecessor inventory identity conservation')
    previous = ledger['currentBindings']
    for binding in previous:
        s = binding['currentSource']; u = byline[s['document'], s['line']]
        require(s['path'] == u['path'] and s['sourceUnitID'] == u['id'] and s['sourceSHA256'] == u['sourceSHA256'] and files[u['path']][s['byteStart']:s['byteEndExclusive']].decode() == s['quote'], 'SCR14 unchanged candidate source binding')
        u['obligationIDs'].append(binding['obligationID']); u['semanticState'] = 'SEED_PARTIALLY_DECOMPOSED'
    require(len(previous) == 949, 'SCR14 candidate inventory conservation')
    for u in units: u['obligationIDs'].sort()
    for d in per_doc:
        d['seedObligations'] = sum(b['currentSource']['document'] == d['id'] for b in previous)
        d['seedTouchedUnits'] = sum(u['document'] == d['id'] and bool(u['obligationIDs']) for u in units)
        d['fullyReviewedUnits'] = 0
    ledger.update(documents=per_doc, sourceUnits=units, structuredUnits=machine, structuredInputs=machine_inputs, currentBindings=previous)
    prior_proj = old['priorProjectionBindings'] + old['projectionDispositions']
    projected = {r['id'] for r in prior_proj}
    require(len(projected) == 5443 and len(projected) == len(prior_proj), 'SCR14 predecessor projection inventory')
    author_prior = set(oldunits) - projected
    require(len(author_prior) == 2740, 'SCR14 predecessor author inventory')
    additions = set(current) - set(idmap.values())
    require(all(current[i].get('document') == 'cir-f02c-gates' or (current[i].get('input') == 'qualification' and current[i]['jsonPointer'].startswith('/q2scr14/')) for i in additions), 'SCR14 new governance inventory scope')
    dispositions = []
    for u in units + machine:
        if u['id'] in additions:
            dispositions.append({'id': u['id'], 'source': u, 'rationale': 'Current SCR14 owner integration and static independent-review preparation record; all semantic, independent and actual gates stay open. This inventory disposition does not accept a review.', 'disposition': 'BOUNDED_GOVERNANCE_AUTHOR_DISPOSITION', 'independentReview': 'PENDING', 'actualEvidence': 'NOT_RUN'})
    author = {idmap[i] for i in author_prior} | additions
    require(not author & projected and author | projected == set(current), 'SCR14 complete inventory disposition conservation')
    projections = []
    for row in prior_proj:
        u = current[row['id']]
        require((u['input'], u['jsonPointer'], u['valueSHA256']) == (row['input'], row['pointer'], row['valueSHA256']), 'SCR14 prior projection conservation')
        projections.append({'id': u['id'], 'input': u['input'], 'pointer': u['jsonPointer'], 'valueSHA256': u['valueSHA256'], 'currentSourceSHA256': u['sourceSHA256'], 'disposition': 'REBOUND_PRIOR_PROJECTION', 'independentReview': 'PENDING', 'actualEvidence': 'NOT_RUN'})
    t5 = t5_consolidation(load(files[T5_POLICY]), ledger, files)
    for key in ('candidateGroups', 'caseAudit', 'corrections', 'identityIndex', 'knownGaps', 'relations'):
        require(t5[key] == old_t5[key], 'SCR14 semantic candidate conservation: ' + key)
    packages = []
    for q in t5['workPackages']:
        a = sum(i in author for i in q['unitIDs']); p = sum(i in projected for i in q['unitIDs'])
        require(a + p == q['count'], 'SCR14 work-package disposition coverage')
        packages.append({'id': q['id'], 'source': q['source'], 'scope': q['scope'], 'unitCount': q['count'], 'authorDispositionCount': a, 'ruleCheckedProjectionCount': p, 'remainingWithoutEitherReview': 0, 'status': 'AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT' if a == q['count'] else 'PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN' if p == q['count'] else 'MIXED_DISPOSITION_COMPLETE_PENDING_INDEPENDENT', 'independentReview': 'PENDING'})
    require(sum(p['unitCount'] for p in packages) == len(current) and sum(p['authorDispositionCount'] for p in packages) == len(author) and sum(p['ruleCheckedProjectionCount'] for p in packages) == len(projected), 'SCR14 work-package conservation')
    registry = scr14_findings_register(files)
    packet = scr14_prepare_packets(ledger, t5, files, policy, e, eh)
    scr14_validate_packets(packet, ledger, t5, files, policy, e, eh)
    governance = scr13_governance_checks(files)
    tests = []
    def reject(name, fn):
        try: fn()
        except (ValueError, KeyError, IndexError, TypeError): tests.append(name)
        else: raise ValueError('invalid SCR14 input accepted: ' + name)
    for p in SCR14_CURRENT:
        f = dict(files); f[p] += b' '
        reject('scr14-current-drift:' + p, lambda: scr14_prior(f, record, policy))
    bad_record = copy.deepcopy(record); bad_record['acceptedFindings'][0]['acceptedText'] += ' changed'
    reject('scr14-approved-text-substitution', lambda: scr14_prior(files, bad_record, policy))
    bad_policy = copy.deepcopy(policy); bad_policy['reviewScopes'][1]['sourceIDs'].append(bad_policy['reviewScopes'][0]['sourceIDs'][0])
    reject('scr14-duplicate-source-assignment', lambda: scr14_packet_context(ledger, t5, bad_policy))
    bad_policy = copy.deepcopy(policy); bad_policy['reviewScopes'][0]['sourceIDs'].pop()
    reject('scr14-unassigned-source', lambda: scr14_packet_context(ledger, t5, bad_policy))
    mutations = [
        ('publication-tree-substitution', lambda p: p['inputIdentity'].update(publicationGitTree='0' * 40)),
        ('work-package-omission', lambda p: p['packages'][0]['workPackageIDs'].pop()),
        ('unit-omission', lambda p: p['packages'][0]['unitIDs'].pop()),
        ('candidate-omission', lambda p: next(x for x in p['packages'] if x['candidateIDs'])['candidateIDs'].pop()),
        ('case-expectation-substitution', lambda p: next(x for x in p['packages'] if x['caseExpectations'])['caseExpectations'][0].update(expected='Unreviewed replacement')),
        ('source-hash-substitution', lambda p: p['packages'][0]['sources'][0].update(sha256='0' * 64)),
        ('independent-decision-fabrication', lambda p: p['packages'][0].update(independentDecision='ACCEPTED')),
        ('actual-evidence-promotion', lambda p: p['packages'][0].update(actualEvidence='PASS')),
        ('canonical-equivalence-promotion', lambda p: p['openSemanticWork'].update(canonicalSemanticCount=934)),
        ('relation-omission', lambda p: p['openSemanticWork']['relations'].pop()),
        ('gap-plan-omission', lambda p: p['openSemanticWork']['gapWitnessPlans'].pop()),
        ('ac-finding-closure', lambda p: p['openSemanticWork'].update(ACFindingsStatus='CLOSED')),
        ('publication-rights-promotion', lambda p: p['openSemanticWork'].update(publicationRights='ACCEPTED')),
        ('cr02-scope-expansion', lambda p: p['openSemanticWork'].update(CR02='ADMITTED')),
        ('semantic-closure-promotion', lambda p: p['gate'].update(semanticClosure=True)),
    ]
    for name, mutation in mutations:
        p = copy.deepcopy(packet); mutation(p)
        reject('scr14-' + name, lambda: scr14_validate_packets(p, ledger, t5, files, policy, e, eh))
    f = dict(files); q = load(f[QUALIFICATION]); q['actualCaseResults'][0]['status'] = 'PASS'; f[QUALIFICATION] = canonical_owner_bytes(q)
    reject('scr14-current-case-promotion', lambda: scr13_governance_checks(f))
    f = dict(files); r = load(f[SCR13_RATIFICATION]); r['acceptedFindings'][0]['acceptedText'] += ' substituted'; f[SCR13_RATIFICATION] = canonical_owner_bytes(r)
    reject('scr14-finding-owner-text-substitution', lambda: scr14_findings_register(f))
    f = dict(files); p = 'protocol/conformance/traceability/scr02-dispositions.json'; d = load(f[p]); d['findings'][0]['disposition'] = 'OWNER_RATIFIED_CLARIFICATION'; f[p] = canonical_owner_bytes(d)
    # Keep the mutant's provenance link internally consistent so this check
    # reaches the source-consistent status boundary instead of only a hash guard.
    rp = 'specification/review/cir-f03b4-q2-scr02/OWNER-RATIFICATION.json'; rd = load(f[rp]); rd['reviewPolicySHA256'] = sha(f[p]); f[rp] = canonical_owner_bytes(rd)
    reject('scr14-source-consistent-ratification-promotion', lambda: scr14_findings_register(f))
    s = {'status': 'SCR14_FINAL_INTEGRATION_STATIC_REVIEW_PREPARATION_OPEN', 'ownerRatifiedFindingsCumulative': 22, 'sourceConsistentExecutionOpenFindings': 2, 'newOwnerReviewFindings': 0, 'modelWitnessesThisWave': 0, 'predecessorInventoryUnits': 8183, 'newGovernanceInventoryUnits': len(additions), 'integratedSourceLines': 3, 'reboundSupportingSourceLines': len(migrations), 'authorDispositionUnitsCumulative': len(author), 'ruleCheckedProjectionUnitsCumulative': len(projected), 'inventoryUnitsWithEitherReview': len(current), 'inventoryUnitsWithoutEitherReview': 0, 'inventoryUnits': len(current), 'reviewPreparationPackages': len(packet['packages']), 'workPackagesAwaitingIndependentReview': len(packages), 'authorDispositionCompleteWorkPackages': sum(p['status'] == 'AUTHOR_DISPOSITION_COMPLETE_PENDING_INDEPENDENT' for p in packages), 'projectionCompleteWorkPackages': sum(p['status'] == 'PROJECTION_COMPLETE_SEMANTIC_ADEQUACY_OPEN' for p in packages), 'originalCandidatesPreparedForReview': 949, 'currentCasesPreparedForReview': 236, 'identityGroupsAwaitingIndependentReview': len(t5['candidateGroups']), 'relationsAwaitingIndependentReview': len(t5['relations']), 'gapWitnessPlansAwaitingIndependentReview': len(t5['knownGaps']), 'acceptedCanonicalSemanticCount': None, 'independentReviewsAccepted': 0, 'actualCaseNOT_RUN': 236, 'negativeChecks': {'passed': len(tests), 'names': tests}, **SCR07_GATE}
    summary.update(sourceUnits=len(units), sourceUnitsByDocumentRole=dict(Counter(u['documentRole'] for u in units)), sourceUnitsWithBCP14Tokens=sum('BCP14_TOKEN' in u['signals'] for u in units), sourceUnitsWithoutBCP14Tokens=sum('BCP14_TOKEN' not in u['signals'] for u in units), sourceUnitStates=dict(Counter(u['semanticState'] for u in units)), structuredInputs=len(machine_inputs), structuredLeafUnits=len(machine), t5=t5['summary'], scr14=s)
    summary['negativeChecks']['names'] += tests; summary['negativeChecks']['passed'] = len(summary['negativeChecks']['names'])
    ledger.update(summary=summary, t5Summary=t5['summary'], scr14Summary=s)
    ledger_bytes = canonical(ledger); t5_bytes = canonical(t5); registry_bytes = canonical(registry)
    packet['artifactBindings'] = {'ledger.json': sha(ledger_bytes), 't5-consolidation.json': sha(t5_bytes), 'scr14-findings-register.json': sha(registry_bytes), 'historicalReports': preserved_reports}
    packet_bytes = canonical(packet)
    review = {'summary': s, 'ownerRatification': record, 'sourceMigrations': migrations, 'newGovernanceDispositions': dispositions, 'priorProjectionBindings': projections, 'findingsRegisterSHA256': sha(registry_bytes), 'independentReviewPackagesSHA256': sha(packet_bytes), 'independentReviewPreparationKind': SCR14_PACKET_KIND, 'workPackageProgress': packages, 'governanceChecks': governance, 'preservedHistoricalReports': preserved_reports, 'findings': [], 'gate': dict(SCR07_GATE)}
    out.update({'ledger.json': ledger_bytes, 'summary.json': canonical(summary), 't5-consolidation.json': t5_bytes, 't5-review-queue.tsv': tsv(['kind', 'source', 'scope', 'id', 'count', 'status'], ([q['kind'], q['source'], q['scope'], q['id'], q['count'], q['status']] for q in t5['workPackages'])), 'source-units.tsv': tsv(['id', 'document', 'role', 'line', 'state', 'signals', 'obligations', 'text'], ([u['id'], u['document'], u['documentRole'], u['line'], u['semanticState'], ' '.join(u['signals']), ' '.join(u['obligationIDs']), u['text']] for u in units)), 'scr14-review.json': canonical(review), 'scr14-findings-register.json': registry_bytes, 'scr14-independent-review-packages.json': packet_bytes, 'scr14-work-package-progress.tsv': tsv(['id', 'source', 'scope', 'units', 'authorDisposition', 'projection', 'remaining', 'status', 'independentReview'], ([r['id'], r['source'], r['scope'], r['unitCount'], r['authorDispositionCount'], r['ruleCheckedProjectionCount'], r['remainingWithoutEitherReview'], r['status'], r['independentReview']] for r in packages)), 'scr14-review-package-index.tsv': tsv(['id', 'title', 'workPackages', 'units', 'candidates', 'cases', 'status'], ([r['id'], r['title'], len(r['workPackageIDs']), len(r['unitIDs']), len(r['candidateIDs']), len(r['caseIDs']), r['status']] for r in packet['packages']))})
    require(all(sha(out[p]) == h for p, h in preserved_reports.items()), 'SCR14 historical report byte conservation')
    out.pop('SHA256SUMS'); out['SHA256SUMS'] = ''.join(sha(b) + '  ' + name + '\n' for name, b in sorted(out.items())).encode('ascii')
    return out, summary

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
    print("PASS Q2-SCR-14 " + ("readback" if args.verify else "build") + ": " +
          str(summary["documents"]) + " documents; " + str(summary["sourceUnits"]) + " nonblank source units; " +
          str(summary["structuredLeafUnits"]) + " JSON leaf units; " + str(summary["atomicSeedCandidates"]) +
          " curated obligation candidates; " + str(summary["casesWithSeedLinks"]) +
          "/236 case IDs linked by seed; " + str(summary["t5"]["casesWithCandidateAssociations"]) + "/236 associated after audit; " + str(summary["negativeChecks"]["passed"]) +
          " negative checks; "+str(summary["scr14"]["authorDispositionUnitsCumulative"])+" bounded author-disposed inventory units; "+str(summary["scr14"]["ruleCheckedProjectionUnitsCumulative"])+" cumulative rule-checked leaves; "+str(summary["scr06"]["modelWitnesses"]+summary["scr07"]["modelWitnessesThisWave"]+summary["scr08"]["modelWitnessesThisWave"]+summary["scr09"]["modelWitnessesThisWave"]+summary["scr10"]["modelWitnessesThisWave"]+summary["scr11"]["modelWitnessesThisWave"]+summary["scr12"]["modelWitnessesThisWave"])+" design-only observations; "+str(summary["scr14"]["newOwnerReviewFindings"])+" proposed clarifications; semantic closure OPEN. AC-F014 OPEN; actual case PASS not inferred.")

if __name__ == "__main__":
    main()
