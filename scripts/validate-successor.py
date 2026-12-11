#!/usr/bin/env python3
"""Bounded draft.21 source/schema/migration validation against the draft.19 baseline; no provider execution."""
import argparse, copy, hashlib, json, re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit
from jsonschema import Draft202012Validator, RefResolver

P=argparse.ArgumentParser();P.add_argument('--baseline',required=True,type=Path);P.add_argument('--ledger',required=True,type=Path);P.add_argument('--publication',required=True,type=Path);P.add_argument('--out',required=True,type=Path);args=P.parse_args();ROOT=Path(__file__).resolve().parent.parent;B=args.baseline;PUB=args.publication
J=lambda p:json.loads(p.read_bytes()); sha=lambda b:hashlib.sha256(b).hexdigest();r=lambda p:(ROOT/p).read_bytes();j=lambda p:J(ROOT/p)
E=j('specification/publication/edition.json');M=j('protocol/conformance/manifest.json');A=j('specification/openapi/cda-v1.json');W=j('protocol/conformance/wire-contract.json');Q=j('protocol/conformance/qualification-status.json');F=j('specification/publication/requirement-families.json')['groups'];old=J(B/'protocol/conformance/manifest.json');oldE=J(B/'specification/publication/edition.json');oldA=J(B/'specification/openapi/cda-v1.json');L=J(args.ledger)
checks=[]
def check(name,condition):
 if not condition:raise AssertionError(name)
 checks.append(name)
check('exact frozen F1 edition and open independent gates',E['edition']==M['protocolVersion']==A['info']['version']==W['edition']==Q['edition']=='0.1.0-draft.21' and E['normativeFreeze'] is True and E['certification']=='NONE' and Q['normativeFreeze'] is True and Q['q5']=='FROZEN_F1' and Q['independentAcceptance']=='OPEN')
ADDED_BY_ERRATA=[{'id':'cda-pc-001','path':'specification/profiles/CDA-PC-001-direct-code-pairing.md','scope':'client','title':'Direct code pairing'},  # CDA-E02
 {'id':'cda-ca-001','path':'specification/profiles/CDA-CA-001-client-admission.md','scope':'optional-admission','title':'Client admission for Circle creation'}]  # CDA-E03
check('21 baseline document identities plus errata CDA-E02/E03 profiles: 23 documents, 14 profiles',[d for d in E['documents'] if d not in ADDED_BY_ERRATA]==oldE['documents'] and all(d in E['documents'] for d in ADDED_BY_ERRATA) and len(E['documents'])==23 and sum('/profiles/' in d['path'] for d in E['documents'])==14)
check('informative prior art; normative references unchanged',E['references']==oldE['references'] and {'GROOVE-2007','GROOVE-PROTOCOLS','NOTES-REPLICATION','NOTES-CONFLICTS','LOCAL-FIRST-2019'} <= {x['id'] for x in E['references']['informative']} and all(s in r('specification/CDA-0001-circle-delivery-api.md').decode() for s in ['Lotus Notes','Microsoft Office Groove','Architectural context (informative)']))
check('all 236 case identities and 5 retired IDs',len(M['cases'])==236 and [x['id'] for x in M['cases']]==[x['id'] for x in old['cases']] and M['retiredIDs']==old['retiredIDs'] and len(M['retiredIDs'])==5)
check('case scope and methods conserved',all({k:v for k,v in x.items() if k not in ('title','expected')}=={k:v for k,v in y.items() if k not in ('title','expected')} for x,y in zip(M['cases'],old['cases'])) and Counter(x['suite'] for x in M['cases'])=={'core':167,'push':40,'client-mls':29})
check('30 predecessor suite identities retained only',M['designSuites']==old['designSuites'] and len(M['designSuites'])==30 and Q['designSuiteInventory']['status']=='PREDECESSOR_ONLY_SUCCESSOR_HARNESS_MIGRATION_OPEN')
check('236 actual cases and 19 external probes NOT_RUN',Counter(x['id'] for x in Q['actualCaseResults'])==Counter(x['id'] for x in M['cases']) and all(x['status']=='NOT_RUN' and x['reason'] for x in Q['actualCaseResults']) and Q['externalProbes']=={'count':19,'status':'NOT_RUN'} and Q['cr02cfw13']=='BLOCKED')
rows=re.findall(r'^\| (CDA-[A-Z]\d{3}) \| (.*?) \| (.*?) \|\s*$',r('protocol/PROVIDER-CONFORMANCE.md').decode(),re.M)
check('exact catalogue/manifest',len(rows)==236 and {i:(t,e) for i,t,e in rows}=={x['id']:(x['title'],x['expected']) for x in M['cases']})
check('all 14 family case partitions',len(F)==14 and Counter(i for f in F for i in f['caseIDs'])==Counter(x['id'] for x in M['cases']))
check('all 14 AC findings and 28 FORM / 32 CFW IDs',re.findall(r'^\| (AC-F\d{3}) \|',r('specification/review/AC-01-architecture-review.md').decode(),re.M)==[f'AC-F{i:03}' for i in range(1,15)] and len(re.findall(r'^\| FORM-\d\d \|',r('protocol/conformance/formation-crosswalk.md').decode(),re.M))==28 and len(re.findall(r'^\| CFW\d\d \|',r('protocol/conformance/formation-crosswalk.md').decode(),re.M))==32 and 'CFW13 remains gated by CR-02' in r('protocol/conformance/formation-crosswalk.md').decode())
methods={'get','put','post','delete','patch','head','options','trace'};ops={(m.upper(),p):o for p,v in A['paths'].items() for m,o in v.items() if m in methods};wops={(o['method'],o['path']):o for o in W['operations']}
ADDED_OPS={('POST','/v1/admission/tokens')}  # CDA-E03
MOVED={('PUT','/v1/circles/{circleID}'):('PUT','/v1/formations/{formationID}'),('POST','/v1/circles/{circleID}/activation'):('POST','/v1/formations/{formationID}/activation'),('POST','/v1/circles/{circleID}/formation-abort'):('POST','/v1/formations/{formationID}/formation-abort')}  # CDA-E04
oldops={MOVED.get((m.upper(),p),(m.upper(),p)):o['operationId'] for p,v in oldA['paths'].items() for m,o in v.items() if m in methods}
check('12 baseline operations (3 formation routes moved by E04) plus 1 optional admission operation; 15 baseline schemas plus 2',len(ops)==13 and set(ops)==set(wops) and set(ops)==set(oldops)|ADDED_OPS and all(ops[k]['operationId']==v for k,v in oldops.items()) and set(A['components']['schemas'])==set(oldA['components']['schemas'])|{'AdmissionTokenRequest','AdmissionTokenResponse'} and len(A['components']['schemas'])==17)
def resolve(node):
 if '$ref' not in node:return node
 ref=node['$ref'];assert ref.startswith('#/components/');v=A
 for s in ref[2:].split('/'):v=v[s]
 return v
def content(node,c):
 media=c['media'];v=node.get('content',{});assert set(v)==({media} if media else set())
 if not media:assert c['schema'] is None;return
 s=v[media]['schema'];assert (s.get('type')=='string' and s.get('format')=='binary') if c['schema']=='opaque-bytes' else s['$ref']=='#/components/schemas/'+c['schema']
codes=set();n=0
for k,w in wops.items():
 o=ops[k];assert o['operationId']==w['id'];v=resolve(o['requestBody']) if 'requestBody' in o else {};content(v,w['request']);assert set(o['responses'])==set(w['responses'])
 for status,x in w['responses'].items():content(resolve(o['responses'][status]),x);codes.update((status,c) for c in x['codes']);n+=1
errors=re.findall(r'^\| (\d{3}) \| (cda\.\w+) \|',r('protocol/ERROR-CODES.md').decode(),re.M)
check('152 response projections and 36 error pairs (E03 adds 10 projections, 2 codes)',n==152 and len(codes)==36 and len(errors)==37 and set(errors)-codes=={('401','cda.authorization_key_unknown')} and codes<=set(errors))
# Full schema self-check, fixture/schema and semantic offer checks. No schema alone proves behavior.
for s in A['components']['schemas'].values():Draft202012Validator.check_schema(s)
res=RefResolver.from_schema(A);val=lambda schema,value:Draft202012Validator(A['components']['schemas'][schema],resolver=res).validate(value)
oldlimits=oldA['components']['schemas']['Capabilities']['properties']['limits']['properties'];lim=A['components']['schemas']['Capabilities']['properties']['limits']['properties'];fixed={k:v['const'] for k,v in lim.items() if 'const' in v};configured=set(lim)-set(fixed);S=9007199254740991
check('11 fixed and 6 bounded configurable fields',len(fixed)==11 and configured=={'minimumRetentionSeconds','maxRetainedPayloadBytes','maxRetainedMessages','dataRequestsPerMemberPerMinute','controlRequestsPerMemberPerMinute','newAppendsPerMemberPerDay'} and all(oldlimits[k]==lim[k] for k in fixed) and all(lim[k]['type']=='integer' and lim[k]['minimum']>0 and lim[k]['maximum']<=S for k in configured))
def offer(v,head=None,pinned=None):
 val('Capabilities',v);l=v['limits'];t=v['retention'];ns=v['namespaceCapacity'];R=l['minimumRetentionSeconds'];D=l['dataRequestsPerMemberPerMinute'];C=l['controlRequestsPerMemberPerMinute'];a=l['newAppendsPerMemberPerDay']
 if any(type(x) is not int for x in list(l.values())+[t['minimumSeconds'],t['maximumSeconds'],t['firstAdmissionSeconds'],t['maximumFutureIssuedSeconds'],*ns.values()]):raise ValueError('noninteger canonical values')
 if not (86460<R<=7776000 and R==t['minimumSeconds']==t['maximumSeconds'] and R>t['firstAdmissionSeconds']+t['maximumFutureIssuedSeconds'] and 48*(D+C)<=S and 8*a<=S and l['maxRetainedPayloadBytes']>=l['maxMessageBytes'] and l['maxRetainedMessages']>=1 and set(ns)=={'maxLiveCircles'}):raise ValueError('invalid offer relations')
 if head is not None:
  val('LogHead',head)
  if type(head['minimumRetentionSeconds']) is not int or head['minimumRetentionSeconds']!=R:raise ValueError('head offer mismatch')
 if pinned is not None and (l!=pinned['limits'] or t!=pinned['retention']):raise ValueError('changed pinned offer')
 return True
for name in ['core','push','core-configured-example']:
 f=j('protocol/fixtures/capabilities-'+name+'.json');check('valid '+name+' capability example',offer(f))
core=j('protocol/fixtures/capabilities-core.json');head=j('protocol/fixtures/log-head-closed.json');check('matching old example Head R',offer(core,head));large=j('protocol/fixtures/capabilities-core-configured-example.json');check('stable same offer accepted',offer(large,pinned=large))
for R in [86461,2*86400,7*86400,14*86400,30*86400,7776000]:
 f=copy.deepcopy(core);f['limits']['minimumRetentionSeconds']=R;f['retention']['minimumSeconds']=f['retention']['maximumSeconds']=R
 check('positive R='+str(R),offer(f));check('purged ID not fresh R='+str(R),all(R>=skew+86400 for skew in (-300,0,60)))
def reject(name,mut,**kw):
 f=copy.deepcopy(core);mut(f)
 try:offer(f,**kw)
 except Exception as e:
  # only intended validation errors, not programmer defects
  from jsonschema.exceptions import ValidationError
  if not isinstance(e,(ValueError,ValidationError)):raise
  checks.append(name);return
 raise AssertionError('accepted invalid input: '+name)
reject('reject old edition',lambda f:f.update(version='0.1.0-draft.19'))
reject('reject unsafe R boundary',lambda f:(f['limits'].update(minimumRetentionSeconds=86460),f['retention'].update(minimumSeconds=86460,maximumSeconds=86460)))
reject('reject R above ceiling',lambda f:(f['limits'].update(minimumRetentionSeconds=7776001),f['retention'].update(minimumSeconds=7776001,maximumSeconds=7776001)))
reject('reject mismatched R',lambda f:f['retention'].update(maximumSeconds=2592000))
reject('reject fixed record bound change',lambda f:f['limits'].update(maxMessageBytes=131072))
reject('reject impossible payload cap',lambda f:f['limits'].update(maxRetainedPayloadBytes=65535))
reject('reject zero row cap',lambda f:f['limits'].update(maxRetainedMessages=0))
reject('reject zero control rate',lambda f:f['limits'].update(controlRequestsPerMemberPerMinute=0))
reject('reject aggregate nonce bound overflow',lambda f:f['limits'].update(dataRequestsPerMemberPerMinute=S//48-1,controlRequestsPerMemberPerMinute=S//48-1))
reject('reject aggregate daily bound overflow',lambda f:f['limits'].update(newAppendsPerMemberPerDay=S//8+1))
reject('reject unsafe integer',lambda f:f['limits'].update(maxRetainedMessages=S+1))
reject('reject decoded float',lambda f:f['limits'].update(maxRetainedMessages=10000.0))
reject('reject unknown offer field',lambda f:f['limits'].update(tier='paid'))
reject('reject reintroduced lifetime CircleID ceiling (E04)',lambda f:f['namespaceCapacity'].update(maxLifetimeCircleIDs=10000))
reject('reject zero live ceiling',lambda f:f['namespaceCapacity'].update(maxLiveCircles=0))
reject('reject changed pinned offer',lambda f:f['limits'].update(maxRetainedPayloadBytes=20000000),pinned=core)
reject('reject Head mismatch',lambda f:None,head={**head,'minimumRetentionSeconds':2592000})
# JSON wire fixture validation for applicable synthetic wire examples.
fixtures={'append-receipt.json':'AppendReceipt','circle-provision.json':'CircleProvision','circle-provision.jcs.json':'CircleProvision','circle-provision-provider-regression.json':'CircleProvision','cursor-expired.json':'CursorExpiredProblem','leave-receipt-first.json':'LeaveReceipt','leave-receipt-later.json':'LeaveReceipt','log-head-closed.json':'LogHead','message-page-closed.json':'MessagePage','message-page.json':'MessagePage','push-subscription-request.json':'PushSubscription'}
# Rotation lifecycle fixtures are synthetic state-model records, not wire instances. Preserve, do not misclassify.
for fn,s in fixtures.items():val(s,j('protocol/fixtures/'+fn));checks.append('schema fixture '+fn)
# Publication exact custody and internal link/anchor consistency.
pe=J(PUB/'publication-evidence.json');html=(PUB/'index.html').read_text();check('publication text conservation and hash',pe['edition']==E['edition'] and pe['textConservation']=='PASS' and pe['indexSHA256']==sha(html.encode()) and pe['renderedDocuments']==23 and pe['openReviewFindings']==14 and pe['normativeFreeze'] is True and pe['certification']=='NONE')
for x in pe['sources']:
 b=r(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and (PUB/'source'/x['path']).read_bytes()==b
checks.append('all published source snapshots exact')
class Inspect(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.hrefs=[];self.docs=[]
 def handle_starttag(self,t,a):
  a=dict(a);assert t not in ('script','iframe','object','embed','img','link') and not any(k.startswith('on') for k in a)
  if 'id' in a:self.ids.append(a['id'])
  if 'href' in a:self.hrefs.append(a['href'])
  if t=='section' and 'data-source' in a:self.docs.append(a['data-source'])
p=Inspect();p.feed(html);ids=set(p.ids);check('all publication anchors unique and current documents exact',len(ids)==len(p.ids) and p.docs==[d['path'] for d in E['documents']] and {a for f in F for a in f['anchors']}<=ids)
for href in p.hrefs:
 u=urlsplit(href)
 if u.scheme:assert u.scheme in ('http','https')
 elif u.path:q=(PUB/unquote(u.path)).resolve();assert q.is_relative_to(PUB.resolve()) and q.is_file(),href
 else:assert unquote(u.fragment) in ids,href
checks.append('all internal publication links resolved')
# Exact predecessor binding and candidate routing; no automatic semantic acceptance.
queue=[]
for x in L['currentBindings']:
 s=x['currentSource'];path=s['path'];b=(B/path).read_bytes();n=r(path);q=s['quote'].encode();assert sha(b)==s['sourceSHA256'] and b[s['byteStart']:s['byteEndExclusive']]==q
 k=n.count(q);row={'id':x['obligationID'],'path':path,'priorSourceSHA256':sha(b),'priorByteRange':[s['byteStart'],s['byteEndExclusive']],'priorQuoteSHA256':sha(q),'currentSourceSHA256':sha(n),'currentExactQuoteOccurrences':k,'independentReview':'OPEN','actualEvidence':'NOT_RUN'}
 if n==b:row.update(disposition='BYTE_IDENTICAL_SOURCE_NOT_REQUALIFIED',candidateByteRange=[s['byteStart'],s['byteEndExclusive']])
 elif k==1:i=n.find(q);row.update(disposition='EXACT_QUOTE_RELOCATED_SEMANTIC_REVIEW_OPEN',candidateByteRange=[i,i+len(q)])
 else:row.update(disposition='CHANGED_OR_AMBIGUOUS_QUOTE_REQUIRES_EXPLICIT_RECONCILIATION',candidateByteRange=None)
 queue.append(row)
check('949 exact historical candidate identities routed',len(queue)==len({x['id'] for x in queue})==949)
changes=[{'id':x['id'],'old':{k:y[k] for k in ('title','expected')},'new':{k:x[k] for k in ('title','expected')}} for x,y in zip(M['cases'],old['cases']) if x!=y]
metrics=[{'path':d['path'],'oldWords':len((B/d['path']).read_text().split()) if (B/d['path']).exists() else 0,'newWords':len(r(d['path']).decode().split()),'oldSHA256':sha((B/d['path']).read_bytes()) if (B/d['path']).exists() else None,'newSHA256':sha(r(d['path']))} for d in E['documents']]
args.out.mkdir(parents=True,exist_ok=False)
def out(name,obj):(args.out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
out('obligation-migration-queue.json',{'records':queue,'summary':dict(Counter(x['disposition'] for x in queue)),'semanticAcceptance':'OPEN'})
out('case-migrations.json',{'changed':changes,'unchangedCount':236-len(changes),'actualEvidence':'NOT_RUN'})
out('source-comparison.json',{'documents':metrics,'oldWords':sum(x['oldWords'] for x in metrics),'newWords':sum(x['newWords'] for x in metrics)})
out('validation-report.json',{'edition':E['edition'],'status':'PASS_BOUNDED_SOURCE_SCHEMA_MIGRATION_CHECKS','checks':checks,'checkCount':len(checks),'changedCaseExpectations':len(changes),'obligationRouting':dict(Counter(x['disposition'] for x in queue)),'actualConformance':'NOT_RUN','independentReview':'OPEN','designSuiteMigration':'OPEN','normativeFreeze':True,'historicalRotationFixtures':'PRESERVED_MODEL_INPUTS_NOT_WIRE_SCHEMA_INSTANCES','publicationIndexSHA256':pe['indexSHA256']})
print(json.dumps({'checks':len(checks),'changedCases':len(changes),'obligationRouting':dict(Counter(x['disposition'] for x in queue)),'sourceWords':[sum(x['oldWords'] for x in metrics),sum(x['newWords'] for x in metrics)]},indent=2))
