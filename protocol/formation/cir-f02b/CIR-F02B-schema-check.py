#!/usr/bin/env python3
"""Closed-schema design witness; does not qualify crypto, state, or transport."""
import base64, copy, json, pathlib, sys
from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource
HERE=pathlib.Path(__file__).resolve().parent
A=HERE.parent/'cir-f02a'
UA='urn:circlepost:review:f02a'; UB='urn:circlepost:review:f02b'; P='circlepost-formation-async-v1'; F='circlepost-oob-v1'
def a(n):return {'$ref':UA+'#/$defs/'+n}
def b(n):return {'$ref':'#/$defs/'+n}
def const(v):return {'const':v}
def obj(**p):return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def array(n,lo,hi):return {'type':'array','items':b(n),'minItems':lo,'maxItems':hi}
def binary(lo,hi):return {'type':'string','pattern':'^[A-Za-z0-9_-]+$','minLength':(lo*8+5)//6,'maxLength':(hi*8+5)//6}
def nullable(n):return {'anyOf':[a(n),{'type':'null'}]}
def schema():
    I=a('id'); D=a('digest'); T=a('time'); scope=dict(formationProfile=const(P),formationID=I)
    q=dict(**scope,sessionID=I,slotID=I)
    defs={
      'qrInit':obj(type=const('pair-qr-init'),**q,intendedManifestCommitment=D,invitationCommitment=D,creatorMemberID=I,formationSigningKey=D,recipientKey=D,expiresAt=T),
      'qrResponse':obj(type=const('pair-qr-response'),**q,q1Commitment=D,memberID=I,formationSigningKey=D,recipientKey=D,credentialCommitment=D),
      'credentialBundle':obj(memberID=I,authorizationKey=a('authorizationKey'),mlsSignatureKey=D,formationSigningKey=D,recipientKey=D),
      'hpkeInfo':obj(format=const(F),**scope,recipientMemberID=I,recipientKeyDigest=D,envelopeID=I),
      'envelope':obj(format=const(F),recipientKeyDigest=D,envelopeID=I,enc=D,ciphertext=binary(16,262160)),
      'pairChallenge':obj(qrCommitment=D,challenge=D,manifest=a('manifest'),invitation=a('invite')),
      'pairResponse':obj(qrCommitment=D,challengeCommitment=D,echo=D,challenge=D),
      'pairConfirm':obj(qrCommitment=D,responseCommitment=D,echo=D),
      'finalizationStart':obj(boundRoster=a('boundRoster'),start=a('start')),
      'keyPackageOffer':obj(offer=a('offer'),keyPackage=binary(1,8192)),
      'initialGroup':obj(finalizationCommitment=D,selectedPackages=array('keyPackageOffer',1,7),welcome=binary(1,65536),groupContextDigest=D,formationContextCommitment=D,rosterCommitment=D),
      'abort':obj(finalizationCommitment=nullable('digest'),rosterCommitment=nullable('digest')),
    }
    kinds={'pair-challenge':b('pairChallenge'),'pair-response':b('pairResponse'),'pair-confirm':b('pairConfirm'),'acceptance':a('accept'),'attestation':a('attest'),'finalization-start':b('finalizationStart'),'keypackage-offer':b('keyPackageOffer'),'initial-group':b('initialGroup'),'readiness':a('ready'),'abort':b('abort')}
    common=dict(type=const('transfer'),**scope,signerMemberID=I,recipientMemberID=I,recipientKeyDigest=D,envelopeID=I,intendedManifestCommitment=D,issuedAt=T,expiresAt=T)
    defs['transferBody']={'oneOf':[obj(**common,kind=const(k),payload=v) for k,v in kinds.items()]}
    defs['transfer']=obj(body=b('transferBody'),signature=a('signature'))
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','$id':UB,'$comment':'Review-only closed shape library. Resolve F02A URN from exact adjacent schema; no network. Select $defs root. Decoded byte lengths, canonical encodings, cross-field and state/crypto checks are additional.',' $defs':defs}
def main():
    s=schema();s['$defs']=s.pop(' $defs');Draft202012Validator.check_schema(s)
    p=HERE/'CIR-F02B-wire-schema.json'
    if '--generate' in sys.argv:p.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    else:assert json.loads(p.read_text())==s
    aschema=json.loads((A/'CIR-F02A-wire-schema.json').read_text());reg=Registry().with_resource(UA,Resource.from_contents(aschema)).with_resource(UB,Resource.from_contents(s))
    def valid(n,x):Draft202012Validator({'$schema':s['$schema'],'$ref':UB+'#/$defs/'+n},registry=reg).validate(x)
    g=json.loads((HERE/'graphs-local.json').read_text());positives=[('qrInit',g['qr1']),('qrResponse',g['qr2'])]+[('transfer',v) for v in g['transfers']]+[('envelope',v) for v in g['envelopes']]+[('transfer',g['relay']['transfer']),('envelope',g['relay']['envelope'])]
    for i in g['infoBase64']:
        raw=base64.urlsafe_b64decode(i+'='*((-len(i))%4));prefix,body=raw.split(b'\0',1);assert prefix==b'CirclePost/formation/1/hpke-info';positives.append(('hpkeInfo',json.loads(body)))
    for n,x in positives:valid(n,x)
    t=g['transfers'][0];e=g['envelopes'][0];q=g['qr1'];bad=[]
    for n,x,edit in [('transfer',t,lambda x:x['body'].update(kind='unknown')),('transfer',t,lambda x:x['body']['payload'].update(extra=1)),('transfer',t,lambda x:x['body'].pop('recipientMemberID')),('transfer',t,lambda x:x.update(signature='A')),('envelope',e,lambda x:x.update(format='legacy')),('envelope',e,lambda x:x.update(enc='A')),('envelope',e,lambda x:x.update(ciphertext='A'*349548)),('qrInit',q,lambda x:x.update(displayLabel='leak')),('qrInit',q,lambda x:x.pop('slotID'))]:
        y=copy.deepcopy(x);edit(y);bad.append((n,y))
    for n,x in bad:
        try:valid(n,x);raise AssertionError('schema accepted mutation')
        except ValidationError:pass
    assert len(s['$defs']['transferBody']['oneOf'])==10
    print('PASS: closed JSON Schema, 10 transfer variants, '+str(len(positives))+' positive witness objects, '+str(len(bad))+' structural negatives; actual full protocol NOT_RUN')
if __name__=='__main__':main()
