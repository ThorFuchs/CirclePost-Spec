#!/usr/bin/env python3
"""Independent Draft 2020-12 shape validation; semantic and crypto gates separate."""
import base64, copy, json, pathlib, sys
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource
ROOT=pathlib.Path(__file__).resolve().parent.parent
def load(p): return json.loads((ROOT/p).read_text(encoding="utf-8"))
def fixture(p): return load("test-vectors/fixtures/"+p+".json")
api=load("schemas/openapi/circlepost-v1.json")
schemes=api["components"]["schemas"]
assert len(schemes)==17 # includes AdmissionTokenRequest/Response (CP-CA-001)
for s in schemes.values(): Draft202012Validator.check_schema(s)
registry=Registry() # No network retrieval.
def rest(name,value):
    Draft202012Validator({"$schema":"https://json-schema.org/draft/2020-12/schema","components":{"schemas":schemes},"$ref":"#/components/schemas/"+name},registry=registry).validate(value)
p=fixture("circle-provision")
reg=fixture("circle-provision-provider-regression")
page=fixture("message-page")
rot=fixture("authorization-key-rotation-pending")
rotation={k:rot[k] for k in ("memberID","oldKeyID","newKeyID","state","createdAt","expiresAt")}
assert "circleID" not in p and "circleID" not in reg # CDA-E04: provider assigns the CircleID
status=dict(circleID="AAECAwQFBgcICQoLDA0ODw",formationID=p["formationID"],rosterCommitment=p["rosterCommitment"],rosterSize=len(p["roster"]),confirmationsReceived=len(p["roster"]),expiresAt=p["expiresAt"],state="active",formationOutcome="activated")
values={
"Problem":{"type":"about:blank","title":"Synthetic","status":400,"code":"circlepost.invalid_request"},
"CursorExpiredProblem":fixture("cursor-expired"),"Capabilities":fixture("capabilities-core"),
"CircleProvision":p,"ActivationConfirmation":{"formationID":p["formationID"],"rosterCommitment":p["rosterCommitment"]},
"CircleStatus":status,"LogHead":fixture("log-head-closed"),"AppendReceipt":fixture("append-receipt"),
"LogMessage":page["messages"][0],"MessagePage":page,"PushSubscription":fixture("push-subscription-request"),
"EndpointAuthorizationKey":p["roster"][0]["authorizationKey"],
"AuthorizationKeyRotationRequest":{"algorithm":"ed25519","publicKey":p["roster"][0]["authorizationKey"]["publicKey"]},
"AuthorizationKeyRotationStatus":rotation,"LeaveReceipt":fixture("leave-receipt-first"),
"AdmissionTokenRequest":{"attester":"enrollment-token","issuedAt":p["issuedAt"],"tokenKeyID":p["rosterCommitment"],"blindedMessages":["A"*342],"evidence":{"token":p["rosterCommitment"]}},
"AdmissionTokenResponse":{"tokenKeyID":p["rosterCommitment"],"blindSignatures":["A"*342]}}
assert set(values)==set(schemes)
for k,v in values.items(): rest(k,v)
rest("CircleProvision",reg);rest("Capabilities",fixture("capabilities-push"))
def reject(fn):
    try: fn()
    except ValidationError: return
    raise AssertionError("invalid shape accepted")
for k,v in values.items():
    reject(lambda k=k,v=v:rest(k,{**v,"unexpectedField":True}))
reject(lambda:rest("CircleProvision",{**p,"circleID":"AAECAwQFBgcICQoLDA0ODw"})) # CDA-E04
adm={"profile":"circlepost-client-admission-v1","required":["provision"],"attesters":["enrollment-token"],"tokenType":2,"issuerKeys":[{"tokenKeyID":p["rosterCommitment"],"publicKey":"MIIB","notAfter":1796126700}],"issuance":{"maxTokensPerRequest":8,"tokensPerCredentialPerDay":20,"requestsPerMinute":600},"newCirclesPerHour":1000}
rest("Capabilities",{**values["Capabilities"],"clientAdmission":adm})
reject(lambda:rest("Capabilities",{**values["Capabilities"],"clientAdmission":{**adm,"required":["activation"]}}))
reject(lambda:rest("Capabilities",{**values["Capabilities"],"clientAdmission":{**adm,"issuerKeys":adm["issuerKeys"]*3}}))
reject(lambda:rest("AdmissionTokenRequest",{**values["AdmissionTokenRequest"],"blindedMessages":[]}))
for n in (1,9):
    bad=copy.deepcopy(p);bad["roster"]=[p["roster"][0]]*n
    reject(lambda:rest("CircleProvision",bad))
reject(lambda:rest("CircleProvision",{**p,"formationProfile":"circlepost-formation-v1"}))
reject(lambda:rest("Capabilities",{**values["Capabilities"],"formationProfiles":["circlepost-formation-v1"]}))
root="test-vectors/formation/"
A=load(root+"cir-f02a/CIR-F02A-wire-schema.json")
B=load(root+"cir-f02b/CIR-F02B-wire-schema.json")
Draft202012Validator.check_schema(A);Draft202012Validator.check_schema(B)
UA="urn:circlepost:review:f02a"; UB="urn:circlepost:review:f02b"
reg2=Registry().with_resource(UA,Resource.from_contents(A)).with_resource(UB,Resource.from_contents(B))
def local(uri,n,v):
    Draft202012Validator({"$schema":A["$schema"],"$ref":uri+"#/$defs/"+n},registry=reg2).validate(v)
graphs=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert set(graphs)=={"2","3","5","8"}
assert len(A["$defs"])==31 and len(B["$defs"])==14
for g in graphs.values():
    for name in ("manifest","boundRoster","descriptor","transcript"):local(UA,name,g[name])
    local(UA,"start",g["start"])
    for row in g["offers"]:local(UA,"offer",row)
    for row in g["ready"]:local(UA,"ready",row)
    for row in g["exporterContexts"]:local(UA,"exporterContext",row)
    for b in g["boundRoster"]["bindings"]:local(UA,"binding",b)
g=graphs["2"]; v=load(root+"cir-f02b/CIR-F02B-vectors.json")
def dec(s):return base64.urlsafe_b64decode(s+"="*((-len(s))%4))
for key,name in (("qr1Text","qrInit"),("qr2Text","qrResponse")):
    assert v[key].startswith("CP1:")
    local(UB,name,json.loads(dec(v[key][4:])))
known=v["knownAnswer"]; local(UB,"envelope",known["envelope"])
transfer=json.loads(dec(known["signedPlaintextBase64"]));local(UB,"transfer",transfer)
prefix,info=dec(known["infoBase64"]).split(b"\0",1)
assert prefix==b"CirclePost/formation/1/hpke-info";local(UB,"hpkeInfo",json.loads(info))
# Shape-only all-ten-kind probes. The altered wrappers below intentionally
# DO NOT have valid signatures/HPKE/MLS bytes; cryptographic admission is separate.
binding=next(x for x in g["boundRoster"]["bindings"] if x["invitation"] is not None)
d=g["transcript"]["intendedManifestCommitment"]
pkg={"offer":g["offers"][0],"keyPackage":"AA"}
payloads={
"pair-challenge":{"qrCommitment":d,"challenge":d,"manifest":g["manifest"],"invitation":binding["invitation"]},
"pair-response":{"qrCommitment":d,"challengeCommitment":d,"echo":d,"challenge":d},
"pair-confirm":{"qrCommitment":d,"responseCommitment":d,"echo":d},
"acceptance":binding["acceptance"],"attestation":binding["attestation"],
"finalization-start":{"boundRoster":g["boundRoster"],"start":g["start"]},
"keypackage-offer":pkg,
"initial-group":{"finalizationCommitment":g["transcript"]["finalizationCommitment"],"selectedPackages":[pkg],"welcome":"AA","groupContextDigest":g["transcript"]["groupContextDigest"],"formationContextCommitment":d,"rosterCommitment":p["rosterCommitment"]},
"readiness":g["ready"][0],"abort":{"finalizationCommitment":None,"rosterCommitment":None}}
assert set(payloads)=={s["properties"]["kind"]["const"] for s in B["$defs"]["transferBody"]["oneOf"]}
for kind,payload in payloads.items():
    body={**transfer["body"],"kind":kind,"payload":payload}
    x={"body":body,"signature":transfer["signature"]}
    local(UB,"transfer",x)
    reject(lambda x=x:local(UB,"transfer",{**x,"extra":1}))
    reject(lambda x=x:local(UB,"transfer",{**x,"body":{**x["body"],"kind":"unsupported"}}))
print("PASS Draft 2020-12: all 17 named REST schema roots, 2/3/5/8 local formation graph shapes and all ten transfer variant shapes; bounded negative cases. Shape only, not full OpenAPI meta-schema, cryptography, MLS or product conformance.")
