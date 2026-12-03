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
                               "The T1–T5 shards are deliberately incomplete; they are source-specific candidates, not a deduplicated canonical obligation count. Semantic overlaps across profiles and all residual conditions require review; no complete requirement count or coverage percentage is claimed."]}
    ledger = {"summary": summary, "documents": per_doc, "structuredInputs": machine_inputs,
              "sourceUnits": units, "structuredUnits": machine_units, "obligations": obligations,
              "caseIndex": case_index, "requirementFamilies": families,
              "seedBaseline": seed["baseline"], "seedShards": shard_inventory}
    t5 = t5_consolidation(load(files[T5_POLICY]),ledger,files)
    summary["t5"] = t5["summary"]
    summary["negativeChecks"]["names"] += t5["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"] = len(summary["negativeChecks"]["names"])
    ledger["t5Summary"] = t5["summary"]
    scr = scr01_consolidation(load(files[SCR01_POLICY]),load(files[T5_POLICY]),t5,ledger,files)
    summary["scr01"] = scr["summary"]
    summary["negativeChecks"]["names"] += scr["summary"]["negativeChecks"]["names"]
    summary["negativeChecks"]["passed"] = len(summary["negativeChecks"]["names"])
    ledger["scr01Summary"] = scr["summary"]
    outputs = {"ledger.json": canonical(ledger), "summary.json": canonical(summary),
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
    print("PASS Q2-SCR-01 " + ("readback" if args.verify else "build") + ": " +
          str(summary["documents"]) + " documents; " + str(summary["sourceUnits"]) + " nonblank source units; " +
          str(summary["structuredLeafUnits"]) + " JSON leaf units; " + str(summary["atomicSeedCandidates"]) +
          " curated obligation candidates; " + str(summary["casesWithSeedLinks"]) +
          "/236 case IDs linked by seed; " + str(summary["t5"]["casesWithCandidateAssociations"]) + "/236 associated after audit; " + str(summary["negativeChecks"]["passed"]) +
          " negative checks; "+str(summary["scr01"]["newClarificationFindings"])+" proposed clarifications; semantic closure OPEN. AC-F014 OPEN; actual case PASS not inferred.")

if __name__ == "__main__":
    main()
