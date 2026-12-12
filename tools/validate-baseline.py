#!/usr/bin/env python3
"""Bounded structural validation of the consolidated CirclePost baseline (edition draft.23): sources, schemas, fixtures, catalogue and publication. No provider execution, no conformance claim."""
import argparse, copy, hashlib, json, re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit
from jsonschema import Draft202012Validator, RefResolver

P=argparse.ArgumentParser();P.add_argument('--publication',required=True,type=Path);P.add_argument('--out',required=True,type=Path);args=P.parse_args();ROOT=Path(__file__).resolve().parent.parent;PUB=args.publication
J=lambda p:json.loads(p.read_bytes()); sha=lambda b:hashlib.sha256(b).hexdigest();r=lambda p:(ROOT/p).read_bytes();j=lambda p:J(ROOT/p)
E=j('tools/publication/edition.json');M=j('conformance/manifest.json');A=j('schemas/openapi/circlepost-v1.json');W=j('conformance/wire-contract.json');Q=j('conformance/qualification-status.json');F=j('tools/publication/requirement-families.json')['groups']
EDITION='0.1.0-draft.23'
checks=[]
def check(name,condition):
 if not condition:raise AssertionError(name)
 checks.append(name)
check('one edition everywhere, open independent gates',E['edition']==M['protocolVersion']==A['info']['version']==W['edition']==Q['edition']==j('package.json')['version']==EDITION and E['normativeFreeze'] is True and E['certification']=='NONE' and Q['status']=='CONSOLIDATED_BASELINE' and Q['independentAcceptance']=='OPEN' and all(v=='OPEN' for v in Q['gates'].values()))
profiles=sorted(str(p.relative_to(ROOT)) for p in (ROOT/'spec/profiles').glob('*.md'))
check('21 documents, 14 profiles, every profile published',len(E['documents'])==21 and len({d['id'] for d in E['documents']})==21 and sorted(d['path'] for d in E['documents'] if '/profiles/' in d['path'])==profiles and len(profiles)==14 and all((ROOT/d['path']).is_file() for d in E['documents']))
check('no historical subtrees and no implementation in the specification repository',not any((ROOT/x).exists() for x in ('spec/review','spec/decisions','providers','protocol','specification','security','scripts','conformance/traceability')))
check('235 unique case identities and 6 retired IDs',len(M['cases'])==235 and len({x['id'] for x in M['cases']})==235 and len(M['retiredIDs'])==6 and not {x['id'] for x in M['cases']}&set(M['retiredIDs']) and Counter(x['suite'] for x in M['cases'])=={'core':166,'push':40,'client-mls':29})
import subprocess,sys
check('derived registers match their sources (error codes, requirements, test-vector SHA256SUMS)',subprocess.run([sys.executable,str(ROOT/'tools/build-registers.py'),'--check'],capture_output=True).returncode==0)
check('30 design suites present',len(M['designSuites'])==30 and all((ROOT/x['path']).is_file() for x in M['designSuites']))
check('235 actual cases and 19 external probes NOT_RUN',Counter(x['id'] for x in Q['actualCaseResults'])==Counter(x['id'] for x in M['cases']) and all(x['status']=='NOT_RUN' and x['reason'] for x in Q['actualCaseResults']) and Q['externalProbes']=={'count':19,'status':'NOT_RUN'})
rows=re.findall(r'^\| (CP-[A-Z]\d{3}) \| (.*?) \| (.*?) \|\s*$',r('conformance/CATALOGUE.md').decode(),re.M)
check('exact catalogue/manifest',len(rows)==235 and {i:(t,e) for i,t,e in rows}=={x['id']:(x['title'],x['expected']) for x in M['cases']})
check('all 14 family case partitions',len(F)==14 and Counter(i for f in F for i in f['caseIDs'])==Counter(x['id'] for x in M['cases']))
check('14 open review findings in OPEN-ISSUES',re.findall(r'^\| (AC-F\d{3}) \|',r('spec/OPEN-ISSUES.md').decode(),re.M)==[f'AC-F{i:03}' for i in range(1,15)])
methods={'get','put','post','delete','patch','head','options','trace'};ops={(m.upper(),p):o for p,v in A['paths'].items() for m,o in v.items() if m in methods};wops={(o['method'],o['path']):o for o in W['operations']}
check('13 operations and 17 schemas; formation routes under /v1/formations',len(ops)==13 and set(ops)==set(wops) and len(A['components']['schemas'])==17 and {k for k in ops if '/formations/' in k[1]}=={('PUT','/v1/formations/{formationID}'),('POST','/v1/formations/{formationID}/activation'),('POST','/v1/formations/{formationID}/formation-abort')} and ('POST','/v1/admission/tokens') in ops and 'circleID' not in A['components']['schemas']['CircleProvision']['properties'])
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
errors=re.findall(r'^\| (\d{3}) \| (circlepost\.\w+) \|',r('spec/ERROR-CODES.md').decode(),re.M)
check('152 response projections and 36 error pairs (E03 adds 10 projections, 2 codes)',n==152 and len(codes)==36 and len(errors)==37 and set(errors)-codes=={('401','circlepost.authorization_key_unknown')} and codes<=set(errors))
# Full schema self-check, fixture/schema and semantic offer checks. No schema alone proves behavior.
for s in A['components']['schemas'].values():Draft202012Validator.check_schema(s)
res=RefResolver.from_schema(A);val=lambda schema,value:Draft202012Validator(A['components']['schemas'][schema],resolver=res).validate(value)
lim=A['components']['schemas']['Capabilities']['properties']['limits']['properties'];fixed={k:v['const'] for k,v in lim.items() if 'const' in v};configured=set(lim)-set(fixed);S=9007199254740991
check('11 fixed and 6 bounded configurable fields',len(fixed)==11 and configured=={'minimumRetentionSeconds','maxRetainedPayloadBytes','maxRetainedMessages','dataRequestsPerMemberPerMinute','controlRequestsPerMemberPerMinute','newAppendsPerMemberPerDay'} and all(lim[k]['type']=='integer' and lim[k]['minimum']>0 and lim[k]['maximum']<=S for k in configured))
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
 f=j('test-vectors/fixtures/capabilities-'+name+'.json');check('valid '+name+' capability example',offer(f))
core=j('test-vectors/fixtures/capabilities-core.json');head=j('test-vectors/fixtures/log-head-closed.json');check('matching old example Head R',offer(core,head));large=j('test-vectors/fixtures/capabilities-core-configured-example.json');check('stable same offer accepted',offer(large,pinned=large))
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
reject('reject other edition',lambda f:f.update(version='0.1.0-draft.21'))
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
for fn,s in fixtures.items():val(s,j('test-vectors/fixtures/'+fn));checks.append('schema fixture '+fn)
# Publication exact custody, page inventory, artifact index and internal link/anchor consistency.
pe=J(PUB/'publication-evidence.json')
check('publication evidence: edition, freeze, text conservation',pe['schemaVersion']==2 and pe['edition']==E['edition'] and pe['freeze']==E['freeze']['id'] and pe['textConservation']=='PASS' and pe['renderedDocuments']==21 and pe['openReviewFindings']==14 and pe['normativeFreeze'] is True and pe['certification']=='NONE')
for x in pe['sources']:
 b=r(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'] and (PUB/'source'/x['path']).read_bytes()==b
checks.append('all published source snapshots exact')
pages={x['path']:x for x in pe['pages']}
html_files=sorted(str(p.relative_to(PUB)) for p in PUB.glob('*.html'))
check('page inventory exact and hashed',sorted(pages)==html_files and all(sha((PUB/n).read_bytes())==x['sha256'] for n,x in pages.items()) and pe['indexSHA256']==pages['index.html']['sha256'] and pe['allInOneSHA256']==pages['all.html']['sha256'])
check('one page per edition document plus overview, API, downloads, families, references, all-in-one',{d['id']+'.html' for d in E['documents']}|{'index.html','all.html','api.html','downloads.html','families.html','references.html'}<=set(pages))
idx_bytes=(PUB/'index.json').read_bytes();idx=json.loads(idx_bytes)
check('index.json hashed and consistent with the edition',sha(idx_bytes)==pe['indexJSONSHA256'] and idx['schemaVersion']==1 and idx['edition']==E['edition'] and idx['freeze']==E['freeze'] and idx['certification']=='NONE' and [d['id'] for d in idx['documents']]==[d['id'] for d in E['documents']])
for a in idx['artifacts']+[d['source'] for d in idx['documents']+idx['notes']]:
 b=(PUB/a['path']).read_bytes();assert sha(b)==a['sha256'] and b==r(a['sourcePath']),a['path']
for d in idx['documents']+idx['notes']:assert d['html'] in pages,d['html']
check('index.json artifacts and document sources exact',{a['sourcePath'] for a in idx['artifacts']}>={'schemas/openapi/circlepost-v1.json','schemas/error-codes.json','schemas/requirements.json','conformance/manifest.json','conformance/wire-contract.json','test-vectors/SHA256SUMS'})
sums=[l.split('  ',1) for l in (PUB/'source/test-vectors/SHA256SUMS').read_text().splitlines() if l.strip()]
check('test-vector checksums verify inside the bundle',sums and all(sha((PUB/'source/test-vectors'/f).read_bytes())==h for h,f in sums))
class Inspect(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ids=[];self.hrefs=[];self.docs=[];self.notes=[]
 def handle_starttag(self,t,a):
  a=dict(a);assert t not in ('script','iframe','object','embed','img','link','form','base') and not any(k.startswith('on') for k in a)
  if 'id' in a:self.ids.append(a['id'])
  if 'href' in a:self.hrefs.append(a['href'])
  if t=='section' and 'data-source' in a:self.docs.append(a['data-source'])
  if t=='section' and 'data-note' in a:self.notes.append(a['data-note'])
parsed={}
for n in pages:
 p=Inspect();p.feed((PUB/n).read_text());parsed[n]=p
 assert len(set(p.ids))==len(p.ids),n
checks.append(f'anchors unique on each of {len(parsed)} pages')
allp=parsed['all.html']
check('all.html: every document in edition order, family anchors present',allp.docs==[d['path'] for d in E['documents']] and {a for f in F for a in f['anchors']}<=set(allp.ids))
check('each document page carries exactly its document',all(parsed[d['id']+'.html'].docs==[d['path']] for d in E['documents']))
n_links=0
for n,p in parsed.items():
 for href in p.hrefs:
  u=urlsplit(href);n_links+=1
  assert not u.path.startswith('@@'),(n,href)
  if u.scheme:assert u.scheme in ('http','https'),(n,href);continue
  target=n if not u.path else unquote(u.path)
  q=(PUB/target).resolve();assert q.is_relative_to(PUB.resolve()) and q.is_file(),(n,href)
  if u.path.startswith('source/') and u.path.endswith('.md'):
   src=u.path[len('source/'):]
   assert n=='downloads.html' or src in p.docs+p.notes or src not in {d['source']['sourcePath'] for d in idx['documents']+idx['notes']},('rendered page exists for',n,href)
  if u.fragment and target.endswith('.html'):assert unquote(u.fragment) in set(parsed[target].ids),(n,href)
checks.append(f'all {n_links} links on {len(parsed)} pages resolve; Markdown sources with a rendered page are linked as pages')
args.out.mkdir(parents=True,exist_ok=False)
out={'edition':E['edition'],'status':'PASS_BOUNDED_BASELINE_STRUCTURE_CHECKS','checks':checks,'checkCount':len(checks),'actualConformance':'NOT_RUN','independentReview':'OPEN','certification':'NONE','publicationIndexSHA256':pe['indexSHA256'],'publicationAllInOneSHA256':pe['allInOneSHA256'],'indexJSONSHA256':pe['indexJSONSHA256']}
(args.out/'validation-report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'edition':E['edition'],'checks':len(checks)},indent=2))
