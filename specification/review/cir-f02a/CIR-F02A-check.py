#!/usr/bin/env python3
"""Review-only wire witness. Never use these deterministic keys in production."""
import base64, copy, hashlib, json, pathlib, re, sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from jsonschema import Draft202012Validator, ValidationError
from cryptography.exceptions import InvalidSignature

P = 'cda-formation-async-v1'
MAX_TIME = 253402300799
MAX_SAFE = 9007199254740991
HERE = pathlib.Path(__file__).parent

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')
def unb(s):
    if not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9_-]+',s): raise ValueError('base64url syntax')
    b=base64.urlsafe_b64decode(s+'='*((-len(s))%4))
    if b64(b)!=s: raise ValueError('noncanonical base64url')
    return b

def jcs(v):
    # Restricted JCS profile: exact safe nonnegative integers only, no floats.
    if v is None or isinstance(v,bool): return json.dumps(v)
    if type(v) is int and 0<=v<=MAX_SAFE: return str(v)
    if isinstance(v,str):
        v.encode('utf-8','strict')
        return json.dumps(v,ensure_ascii=False,separators=(',',':'))
    if isinstance(v,list): return '['+','.join(jcs(x) for x in v)+']'
    if isinstance(v,dict): return '{'+','.join(jcs(k)+':'+jcs(v[k]) for k in sorted(v,key=lambda k:k.encode('utf-16-be','strict')))+'}'
    raise ValueError('outside restricted JCS')

def raw(v): return jcs(v).encode('utf-8')
def digest(b): return b64(hashlib.sha256(b).digest())
def pre(label,v): return label.encode('ascii')+b'\0'+raw(v)
def h(label,v): return digest(pre(label,v))
def sigbytes(body): return pre('CIR/async/1/sign/'+body['type'],body)
def sign(body,k): return {'body':body,'signature':b64(k.sign(sigbytes(body)))}
def verify(record,k): k.public_key().verify(unb(record['signature']),sigbytes(record['body']))
def parse_exact(data):
    def pairs(xs):
        out={}
        for k,v in xs:
            if k in out: raise ValueError('duplicate decoded name')
            out[k]=v
        return out
    def integer(s):
        if not re.fullmatch(r'0|[1-9][0-9]*',s) or len(s)>16 or int(s)>MAX_SAFE: raise ValueError('integer token')
        return int(s)
    def bad(s): raise ValueError('unsupported number '+s)
    def bounds(v,d=1):
        if d>16: raise ValueError('depth')
        if isinstance(v,(dict,list)):
            if len(v)>128: raise ValueError('container size')
            for x in (v.values() if isinstance(v,dict) else v): bounds(x,d+1)
    if len(data)>262144: raise ValueError('byte ceiling')
    v=json.loads(data.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
    bounds(v)
    if raw(v)!=data: raise ValueError('not exact canonical bytes')
    return v

def ref(n): return {'$ref':'#/$defs/'+n}
def obj(**p): return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def arr(n,a,b): return {'type':'array','items':ref(n),'minItems':a,'maxItems':b}
def const(x): return {'const':x}
def nul(n): return {'anyOf':[ref(n),{'type':'null'}]}
def integer(a,b): return {'type':'integer','minimum':a,'maximum':b}
def binary(n,last):
    size=(n*8+5)//6
    return {'type':'string','minLength':size,'maxLength':size,'pattern':'^[A-Za-z0-9_-]{'+str(size-1)+'}['+last+']$'}

def make_schema():
    defs={'id':binary(16,'AQgw'),'digest':binary(32,'AEIMQUYcgkosw048'),'signature':binary(64,'AQgw'),'time':integer(0,MAX_TIME),'revision':integer(1,32),'origin':{'type':'string','maxLength':512,'pattern':'^https://[!-~]+$'},'label':{'type':'string','minLength':1,'maxLength':128},'profile':const(P)}
    R=ref; I=R('id'); D=R('digest'); T=R('time'); V=R('revision')
    def common(kind,**p): return obj(type=const(kind),formationProfile=R('profile'),circleID=I,formationID=I,signerMemberID=I,**p)
    defs['authorizationKey']=obj(keyID=I,algorithm=const('ed25519'),publicKey=D)
    defs['slot']=obj(slotID=I,displayLabel=R('label'))
    defs['manifest']=obj(formationProfile=R('profile'),circleID=I,formationID=I,providerOrigin=R('origin'),membershipPolicy=const('fixed'),creatorMemberID=I,initiatorSlotID=I,initiatorFormationSigningKey=D,initiatorRecipientKey=D,humanIssuedAt=T,humanExpiresAt=T,mlsVersion=const(1),cipherSuite=const(1),slots=arr('slot',2,8))
    defs['inviteBody']=common('invite',intendedManifestCommitment=D,slotID=I,invitationID=I,generation=V,issuedAt=T,expiresAt=T)
    defs['acceptBody']=common('accept',intendedManifestCommitment=D,slotID=I,invitationCommitment=nul('digest'),pairingTranscriptDigest=nul('digest'),acceptedAt=T,authorizationKey=R('authorizationKey'),mlsSignatureKey=D,formationSigningKey=D,recipientKey=D)
    defs['attestBody']=common('attest',intendedManifestCommitment=D,slotID=I,memberID=I,acceptanceCommitment=D,boundAt=T)
    defs['startBody']=common('start',intendedManifestCommitment=D,boundRosterCommitment=D,issuedAt=T,expiresAt=T)
    defs['offerBody']=common('offer',finalizationCommitment=D,slotID=I,revision=V,offeredAt=T,keyPackageDigest=D)
    defs['readyBody']=common('ready',intendedManifestCommitment=D,rosterCommitment=D,slotID=I,groupContextDigest=D,formationSigningKey=D,issuedAt=T,exporterWitness=D)
    for kind in ('invite','accept','attest','start','offer','ready'):
        defs[kind]=obj(body=R(kind+'Body'),signature=R('signature'))
    defs['binding']=obj(invitation=nul('invite'),acceptance=R('accept'),attestation=R('attest'))
    defs['boundRoster']=obj(intendedManifestCommitment=D,bindings=arr('binding',2,8))
    defs['member']=obj(memberID=I,authorizationKey=R('authorizationKey'))
    defs['descriptor']=obj(formationProfile=R('profile'),circleID=I,formationID=I,providerOrigin=R('origin'),creatorMemberID=I,issuedAt=T,expiresAt=T,roster=arr('member',2,8))
    defs['selection']=obj(memberID=I,offerCommitment=D)
    defs['transcript']=obj(intendedManifestCommitment=D,boundRosterCommitment=D,finalizationCommitment=D,routingCommitment=D,selectedOffers=arr('selection',1,7),mlsGroupID=I,mlsEpoch=const('1'),groupContextDigest=D,welcomeDigest=D,epochAuthenticator=D)
    defs['outerCommitment']=obj(descriptor=R('descriptor'),formationContextCommitment=D)
    defs['exporterContext']=obj(formationProfile=R('profile'),circleID=I,formationID=I,rosterCommitment=D,memberID=I)
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','$comment':'Review-only object definitions; select a $defs root. Cross-field and cryptographic rules are separate.',' $unused':False,'$defs':defs}

def schema_for(schema,n): return {'$schema':schema['$schema'],'$defs':schema['$defs'],'$ref':'#/$defs/'+n}
def valid(schema,n,v): Draft202012Validator(schema_for(schema,n)).validate(v)
def seed(role,i): return hashlib.sha256(f'CIR-F02A public test seed/{role}/{i}'.encode()).digest()
def ed(role,i): return Ed25519PrivateKey.from_private_bytes(seed(role,i))
def pub(k): return b64(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
def id_(role,i): return b64(seed(role,i)[:16])
def fake(role,i): return digest(seed('synthetic MLS '+role,i))

def graph(n,schema):
    H=1796040000; F=H+2*86400; E=F+86400
    cid=id_('circle',n); fid=id_('attempt',n); mids=[id_('member',i) for i in range(n)]; slots=[id_('slot',i) for i in range(n)]
    keys=[ed('formation-sign',i) for i in range(n)]; recipients=[X25519PrivateKey.from_private_bytes(seed('recipient',i)) for i in range(n)]
    def base(kind,i): return dict(type=kind,formationProfile=P,circleID=cid,formationID=fid,signerMemberID=mids[i])
    def checked(kind,body,i):
        record=sign(body,keys[i]);valid(schema,kind,record);verify(record,keys[i]);return record
    M=dict(formationProfile=P,circleID=cid,formationID=fid,providerOrigin='https://provider.example',membershipPolicy='fixed',creatorMemberID=mids[0],initiatorSlotID=slots[0],initiatorFormationSigningKey=pub(keys[0]),initiatorRecipientKey=pub(recipients[0]),humanIssuedAt=H,humanExpiresAt=H+604800,mlsVersion=1,cipherSuite=1,slots=sorted([dict(slotID=slots[i],displayLabel=['Anna','Pe\u0301tra','Pétra','𐀀','Claudia','Mia','Eva','Anna'][i]) for i in range(n)],key=lambda x:x['slotID']))
    valid(schema,'manifest',M); I=h('CIR/async/1/intended-manifest',M)
    bindings=[]; roster=[]
    for i in range(n):
        invite=None
        if i:
            invite=checked('invite',dict(base('invite',0),intendedManifestCommitment=I,slotID=slots[i],invitationID=id_('invite',i),generation=1,issuedAt=H,expiresAt=H+604800),0)
        ak=dict(keyID=id_('http-key',i),algorithm='ed25519',publicKey=pub(ed('http',i)))
        a=checked('accept',dict(base('accept',i),intendedManifestCommitment=I,slotID=slots[i],invitationCommitment=h('CIR/async/1/invitation',invite) if i else None,pairingTranscriptDigest=fake('pairing',i) if i else None,acceptedAt=H+i*60,authorizationKey=ak,mlsSignatureKey=pub(ed('mls',i)),formationSigningKey=pub(keys[i]),recipientKey=pub(recipients[i])),i)
        att=checked('attest',dict(base('attest',0),intendedManifestCommitment=I,slotID=slots[i],memberID=mids[i],acceptanceCommitment=h('CIR/async/1/acceptance',a),boundAt=H+i*60),0)
        bindings.append(dict(invitation=invite,acceptance=a,attestation=att));roster.append(dict(memberID=mids[i],authorizationKey=ak))
    Bobj=dict(intendedManifestCommitment=I,bindings=sorted(bindings,key=lambda x:x['acceptance']['body']['slotID']));valid(schema,'boundRoster',Bobj);B=h('CIR/async/1/bound-roster',Bobj)
    start=checked('start',dict(base('start',0),intendedManifestCommitment=I,boundRosterCommitment=B,issuedAt=F,expiresAt=E),0);F0=h('CIR/async/1/finalization-start',start['body'])
    D=dict(formationProfile=P,circleID=cid,formationID=fid,providerOrigin=M['providerOrigin'],creatorMemberID=mids[0],issuedAt=F,expiresAt=E,roster=sorted(roster,key=lambda x:x['memberID']));valid(schema,'descriptor',D);R0=h('CDA/1/routing-roster',D)
    offers=[checked('offer',dict(base('offer',i),finalizationCommitment=F0,slotID=slots[i],revision=1,offeredAt=F+60,keyPackageDigest=fake('package',i)),i) for i in range(1,n)]
    T=dict(intendedManifestCommitment=I,boundRosterCommitment=B,finalizationCommitment=F0,routingCommitment=R0,selectedOffers=sorted([dict(memberID=o['body']['signerMemberID'],offerCommitment=h('CIR/async/1/offer',o)) for o in offers],key=lambda x:x['memberID']),mlsGroupID=cid,mlsEpoch='1',groupContextDigest=fake('context',n),welcomeDigest=fake('welcome',n),epochAuthenticator=fake('authenticator',n));valid(schema,'transcript',T)
    C=h('CIR/async/1/formation-context',T);outer=dict(descriptor=D,formationContextCommitment=C);valid(schema,'outerCommitment',outer);R=h('CDA/1/roster-commitment',outer)
    ready=[];contexts=[]
    for i in range(n):
        ctx=dict(formationProfile=P,circleID=cid,formationID=fid,rosterCommitment=R,memberID=mids[i]);valid(schema,'exporterContext',ctx);contexts.append(ctx)
        ready.append(checked('ready',dict(base('ready',i),intendedManifestCommitment=I,rosterCommitment=R,slotID=slots[i],groupContextDigest=T['groupContextDigest'],formationSigningKey=pub(keys[i]),issuedAt=F+120,exporterWitness=fake('exporter',i)),i))
    records=dict(manifest=M,boundRoster=Bobj,start=start,descriptor=D,offers=offers,transcript=T,ready=ready,exporterContexts=contexts)
    checkpoints=dict(I=I,B=B,F0=F0,R0=R0,C=C,R=R,graphDigest=digest(raw(records)),ready0Signature=ready[0]['signature'],ready0PreimageDigest=digest(sigbytes(ready[0]['body'])),provisionBytes=len(raw(dict(D,formationContextCommitment=C,rosterCommitment=R))))
    # Deliberately test the real signatures only; synthetic MLS values are not proof.
    bad=copy.deepcopy(ready[0]);bad['body']['rosterCommitment']=fake('wrong roster',0)
    try: verify(bad,keys[0]);raise AssertionError('tampered ready accepted')
    except InvalidSignature: pass
    return checkpoints,records

def main():
    schema=make_schema();schema.pop(' $unused')
    Draft202012Validator.check_schema(schema)
    expected={};graphs={}
    for n in (2,3,5,8): expected[str(n)],graphs[str(n)]=graph(n,schema)
    neg=[b'{"a":1,"\\u0061":2}',b'{"a":-0}',b'{"a":1e0}',b'{"a":1.0}',b'{"a":9007199254740992}',b'{"a":"\\ud800"}',b'{"a":1, "b":2}',b'\xef\xbb\xbf{}',b'{"a":"\xff"}',b'{"b":1,"a":2}',b'{}{}',b'{"a":NaN}']
    for data in neg:
        try: parse_exact(data);raise AssertionError('admitted bad bytes '+repr(data))
        except (ValueError,UnicodeError): pass
    for n in ('2','8'):
        for typ in ('manifest','boundRoster','descriptor','transcript'): assert parse_exact(raw(graphs[n][typ]))==graphs[n][typ]
    for n in (1,9):
        x=copy.deepcopy(graphs['2']['manifest']);x['slots']=[x['slots'][0]]*n
        try: valid(schema,'manifest',x);raise AssertionError('bad cardinality')
        except ValidationError: pass
    sample={'\ue000':'BMP','\U00010000':'supplementary','a':'e\u0301','b':'é'}
    assert raw(sample)==b'{"a":"e\xcc\x81","b":"\xc3\xa9","\xf0\x90\x80\x80":"supplementary","\xee\x80\x80":"BMP"}'
    fixture={'status':'REVIEW_ONLY_SYNTHETIC_MLS','recipe':'CIR-F02A-check.py; public deterministic keys, synthetic MLS/pairing/exporter values','checkpoints':expected,'unicodeCanonicalHex':raw(sample).hex(),'rejectedRawHex':[x.hex() for x in neg]}
    if '--generate' in sys.argv:
        (HERE/'CIR-F02A-wire-schema.json').write_text(json.dumps(schema,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
        (HERE/'CIR-F02A-vectors.json').write_text(json.dumps(fixture,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (HERE/'graphs-local.json').write_text(json.dumps(graphs,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    else:
        assert json.loads((HERE/'CIR-F02A-wire-schema.json').read_text())==schema
        assert json.loads((HERE/'CIR-F02A-vectors.json').read_text())==fixture
    print('PASS: 4 graph recipes, 24 commitment checkpoints, real Ed25519 signatures, 4 tampered-ready rejections, 12 raw JSON rejections, 2 cardinality rejections, 8 canonical roundtrips and UTF-16 ordering witness; MLS/HPKE/native/provider NOT_RUN')
if __name__=='__main__': main()
