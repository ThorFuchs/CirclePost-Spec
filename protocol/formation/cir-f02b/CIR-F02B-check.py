#!/usr/bin/env python3
"""Design witness only. Public deterministic test seeds. No native pairing or MLS proof."""
import ctypes as C
import ctypes.util
import copy
import importlib.util
import json
import pathlib
import sys
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

HERE = pathlib.Path(__file__).resolve().parent
A = HERE.parent / 'cir-f02a'
spec = importlib.util.spec_from_file_location('f02a', A / 'CIR-F02A-check.py')
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)
P = a.P
FMT = 'circlepost-oob-v1'
L = C.CDLL(ctypes.util.find_library('crypto'))
V, S, Z = C.c_void_p, C.c_char_p, C.c_size_t
class Suite(C.Structure):
    _fields_ = [('kem', C.c_uint16), ('kdf', C.c_uint16), ('aead', C.c_uint16)]
SUITE = Suite(32, 1, 1)
def api(name, restype, *args):
    f=getattr(L,name); f.restype=restype; f.argtypes=list(args); return f
new=api('OSSL_HPKE_CTX_new',V,C.c_int,Suite,C.c_int,V,S)
free=api('OSSL_HPKE_CTX_free',None,V)
ikme=api('OSSL_HPKE_CTX_set1_ikme',C.c_int,V,S,Z)
encap=api('OSSL_HPKE_encap',C.c_int,V,V,C.POINTER(Z),S,Z,S,Z)
seal_=api('OSSL_HPKE_seal',C.c_int,V,V,C.POINTER(Z),S,Z,S,Z)
decap=api('OSSL_HPKE_decap',C.c_int,V,S,Z,V,S,Z)
open_=api('OSSL_HPKE_open',C.c_int,V,V,C.POINTER(Z),S,Z,S,Z)
key=api('EVP_PKEY_new_raw_private_key_ex',V,V,S,S,S,Z)
keyfree=api('EVP_PKEY_free',None,V)
version=api('OpenSSL_version',S,C.c_int)
def ok(x):
    if x!=1: raise ValueError('HPKE operation rejected')
def seal(pk,info,pt,seed,aad=b''):
    ctx=new(0,SUITE,0,None,None)
    if not ctx: raise RuntimeError('HPKE unavailable')
    try:
        ok(ikme(ctx,seed,len(seed))) # deterministic test only
        enc=C.create_string_buffer(32); el=Z(32)
        ok(encap(ctx,enc,C.byref(el),pk,len(pk),info,len(info)))
        ct=C.create_string_buffer(len(pt)+16); cl=Z(len(ct))
        ok(seal_(ctx,ct,C.byref(cl),aad,len(aad),pt,len(pt)))
        assert el.value==32 and cl.value==len(pt)+16
        return enc.raw[:el.value],ct.raw[:cl.value]
    finally: free(ctx)
def opn(sk,info,enc,ct,aad=b''):
    if len(enc)!=32 or len(ct)<16: raise ValueError('invalid length')
    ctx=new(0,SUITE,1,None,None); k=key(None,b'X25519',None,sk,len(sk))
    if not ctx or not k:
        if ctx: free(ctx)
        if k: keyfree(k)
        raise RuntimeError('HPKE setup unavailable')
    try:
        ok(decap(ctx,enc,len(enc),k,info,len(info)))
        pt=C.create_string_buffer(len(ct)); pl=Z(len(pt))
        ok(open_(ctx,pt,C.byref(pl),aad,len(aad),ct,len(ct)))
        return pt.raw[:pl.value]
    finally: keyfree(k); free(ctx)

def rfc_kat():
    # RFC 9180 A.1.1, sequence 0; public standard vector, not a CIR envelope.
    hx=bytes.fromhex
    pk=hx('3948cfe0ad1ddb695d780e59077195da6c56506b027329794ab02bca80815c4d')
    sk=hx('4612c550263fc8ad58375df3f557aac531d26850903e55a9f23f21d8534e8ac8')
    ikm=hx('7268600d403fce431561aef583ee1613527cff655c1343f29812e66706df3234')
    info=hx('4f6465206f6e2061204772656369616e2055726e'); aad=hx('436f756e742d30')
    pt=hx('4265617574792069732074727574682c20747275746820626561757479')
    enc,ct=seal(pk,info,pt,ikm,aad)
    assert enc.hex()=='37fda3567bdbd628e88668c3c8d7e97d1d1253b6d4ea6d44c150f741f1bf4431'
    assert ct.hex()=='f938558b5d72f1a23810b4be2ab4f84331acc02fc97babc53a52ae8218a355a96d8770ac83d07bea87e13c512a'
    assert opn(sk,info,enc,ct,aad)==pt

def need(x):
    if not x: raise ValueError('semantic witness rejected')
def fields(x,*names): need(type(x) is dict and set(x)==set(names))
def info(scope,recipient,hint,eid):
    return a.pre('CirclePost/formation/1/hpke-info',dict(format=FMT,formationProfile=P,**scope,recipientMemberID=recipient,recipientKeyDigest=hint,envelopeID=eid))
def hint(pk): return a.digest(a.unb(pk))
def wrap(body,signer,pk,scope,seed):
    record=a.sign(body,signer); pt=a.raw(record); need(len(pt)<=262144)
    hd=dict(format=FMT,recipientKeyDigest=hint(pk),envelopeID=body['envelopeID'])
    enc,ct=seal(a.unb(pk),info(scope,body['recipientMemberID'],hd['recipientKeyDigest'],hd['envelopeID']),pt,seed)
    return dict(hd,enc=a.b64(enc),ciphertext=a.b64(ct))
def unwrap(env,scope,recipient,sk,expected_signer,expected_pk,I,now):
    fields(env,'format','recipientKeyDigest','envelopeID','enc','ciphertext'); need(env['format']==FMT)
    need(len(a.raw(env))<=360448 and len(a.unb(env['envelopeID']))==16)
    pk=a.pub(X25519PrivateKey.from_private_bytes(sk));need(env['recipientKeyDigest']==hint(pk))
    ct=a.unb(env['ciphertext']);need(16<=len(ct)<=262160)
    pt=opn(sk,info(scope,recipient,env['recipientKeyDigest'],env['envelopeID']),a.unb(env['enc']),ct)
    rec=a.parse_exact(pt);fields(rec,'body','signature');b=rec['body']
    fields(b,'type','formationProfile','formationID','signerMemberID','recipientMemberID','recipientKeyDigest','envelopeID','intendedManifestCommitment','issuedAt','expiresAt','kind','payload')
    need(b['type']=='transfer' and b['formationProfile']==P and all(b[k]==v for k,v in scope.items()))
    need(b['signerMemberID']==expected_signer and b['recipientMemberID']==recipient and b['recipientKeyDigest']==env['recipientKeyDigest'] and b['envelopeID']==env['envelopeID'] and b['intendedManifestCommitment']==I)
    need(b['issuedAt']<=now<b['expiresAt'])
    Ed25519PublicKey.from_public_bytes(a.unb(expected_pk)).verify(a.unb(rec['signature']),a.sigbytes(b))
    return rec

def pair_check(q1,q2,recs,accept,attest,M,invite,Aid,Bid,I,H):
    scope={k:M[k] for k in ('formationProfile','formationID')}
    need(all(q1[k]==v and q2[k]==v for k,v in scope.items()))
    need(q1['type']=='pair-qr-init' and q2['type']=='pair-qr-response' and q1['creatorMemberID']==Aid and q2['memberID']==Bid and Aid!=Bid)
    need(q1['formationSigningKey']==M['initiatorFormationSigningKey'] and q1['recipientKey']==M['initiatorRecipientKey'])
    need(q1['slotID']==q2['slotID']==invite['body']['slotID'] and q1['expiresAt']<=min(invite['body']['expiresAt'],M['humanExpiresAt']))
    need(q1['intendedManifestCommitment']==I and a.h('CirclePost/formation/1/intended-manifest',M)==I)
    need(q1['invitationCommitment']==a.h('CirclePost/formation/1/invitation',invite))
    need(q2['q1Commitment']==a.h('CirclePost/formation/1/qr-init',q1) and q2['sessionID']==q1['sessionID'])
    q=a.h('CirclePost/formation/1/pair-qr',dict(q1=q1,q2=q2));p=[x['body']['payload'] for x in recs]
    need([x['body']['kind'] for x in recs]==['pair-challenge','pair-response','pair-confirm'])
    need([(x['body']['signerMemberID'],x['body']['recipientMemberID']) for x in recs]==[(Aid,Bid),(Bid,Aid),(Aid,Bid)])
    need(all(x['qrCommitment']==q for x in p))
    need(p[0]['manifest']==M and p[0]['invitation']==invite)
    need(p[1]['challengeCommitment']==a.h('CirclePost/formation/1/transfer',recs[0]) and p[1]['echo']==p[0]['challenge'])
    need(p[2]['responseCommitment']==a.h('CirclePost/formation/1/transfer',recs[1]) and p[2]['echo']==p[1]['challenge'])
    t=a.h('CirclePost/formation/1/pair-transcript',dict(qrCommitment=q,challengeCommitment=a.h('CirclePost/formation/1/transfer',recs[0]),responseCommitment=a.h('CirclePost/formation/1/transfer',recs[1]),confirmCommitment=a.h('CirclePost/formation/1/transfer',recs[2])))
    b=accept['body']; bundle={k:b[k] for k in ('authorizationKey','mlsSignatureKey','formationSigningKey','recipientKey')};bundle['memberID']=b['signerMemberID']
    need(q2['formationSigningKey']==b['formationSigningKey'] and q2['recipientKey']==b['recipientKey'])
    need(q2['credentialCommitment']==a.h('CirclePost/formation/1/pair-credentials',bundle))
    need(b['slotID']==q1['slotID'] and b['signerMemberID']==Bid and b['intendedManifestCommitment']==I and b['invitationCommitment']==q1['invitationCommitment'] and b['pairingTranscriptDigest']==t)
    need(H<=b['acceptedAt']<q1['expiresAt'] and attest['body']['boundAt']>=b['acceptedAt'] and attest['body']['boundAt']<q1['expiresAt'])
    at=attest['body'];need(at['signerMemberID']==Aid and at['memberID']==Bid and at['slotID']==b['slotID'] and at['intendedManifestCommitment']==I)
    need(at['acceptanceCommitment']==a.h('CirclePost/formation/1/acceptance',accept))
    return t

def reject(fn):
    try: fn()
    except (ValueError,InvalidSignature): return
    raise AssertionError('negative accepted')

def main():
    rfc_kat()
    schema=a.make_schema();schema.pop(' $unused',None)
    _,g=a.graph(2,schema);M=g['manifest'];I=g['boundRoster']['intendedManifestCommitment'];scope={k:M[k] for k in ('formationID',)};H=M['humanIssuedAt']
    A0=M['creatorMemberID'];bb=next(b for b in g['boundRoster']['bindings'] if b['invitation'] is not None);inv=bb['invitation'];old=bb['acceptance']['body'];B0=old['signerMemberID']
    ka,kb=a.ed('formation-sign',0),a.ed('formation-sign',1);ska,skb=a.seed('recipient',0),a.seed('recipient',1);pka,pkb=M['initiatorRecipientKey'],old['recipientKey']
    q1=dict(type='pair-qr-init',formationProfile=P,**scope,sessionID=a.id_('test-pair-session',0),slotID=old['slotID'],intendedManifestCommitment=I,invitationCommitment=a.h('CirclePost/formation/1/invitation',inv),creatorMemberID=A0,formationSigningKey=M['initiatorFormationSigningKey'],recipientKey=pka,expiresAt=H+1800)
    bundle={k:old[k] for k in ('authorizationKey','mlsSignatureKey','formationSigningKey','recipientKey')};bundle['memberID']=B0
    q2=dict(type='pair-qr-response',formationProfile=P,**scope,sessionID=q1['sessionID'],slotID=q1['slotID'],q1Commitment=a.h('CirclePost/formation/1/qr-init',q1),memberID=B0,formationSigningKey=old['formationSigningKey'],recipientKey=pkb,credentialCommitment=a.h('CirclePost/formation/1/pair-credentials',bundle))
    q=a.h('CirclePost/formation/1/pair-qr',dict(q1=q1,q2=q2));chA=a.b64(a.seed('public-challenge',0));chB=a.b64(a.seed('public-challenge',1));envs=[];recs=[];infos=[]
    def message(i,kind,payload,fromA):
        src,dst,k,pk,sk,spk=(A0,B0,ka,pkb,skb,a.pub(ka)) if fromA else (B0,A0,kb,pka,ska,a.pub(kb))
        body=dict(type='transfer',formationProfile=P,**scope,signerMemberID=src,recipientMemberID=dst,recipientKeyDigest=hint(pk),envelopeID=a.id_('test-envelope',i),intendedManifestCommitment=I,issuedAt=H+i,expiresAt=q1['expiresAt'],kind=kind,payload=payload)
        env=wrap(body,k,pk,scope,a.seed('public-hpke-ephemeral',i));rec=unwrap(env,scope,dst,sk,src,spk,I,H+i)
        assert rec==a.sign(body,k);envs.append(env);recs.append(rec);infos.append(a.b64(info(scope,dst,env['recipientKeyDigest'],env['envelopeID'])));return rec
    x=message(1,'pair-challenge',dict(qrCommitment=q,challenge=chA,manifest=M,invitation=inv),True)
    y=message(2,'pair-response',dict(qrCommitment=q,challengeCommitment=a.h('CirclePost/formation/1/transfer',x),echo=chA,challenge=chB),False)
    z=message(3,'pair-confirm',dict(qrCommitment=q,responseCommitment=a.h('CirclePost/formation/1/transfer',y),echo=chB),True)
    t=a.h('CirclePost/formation/1/pair-transcript',dict(qrCommitment=q,challengeCommitment=a.h('CirclePost/formation/1/transfer',x),responseCommitment=a.h('CirclePost/formation/1/transfer',y),confirmCommitment=a.h('CirclePost/formation/1/transfer',z)))
    accept=a.sign(dict(old,pairingTranscriptDigest=t,acceptedAt=H+4),kb);attest=a.sign(dict(bb['attestation']['body'],acceptanceCommitment=a.h('CirclePost/formation/1/acceptance',accept),boundAt=H+5),ka)
    a.valid(schema,'accept',accept);a.valid(schema,'attest',attest);a.verify(accept,kb);a.verify(attest,ka)
    message(4,'acceptance',accept,False);message(5,'attestation',attest,True)
    assert pair_check(q1,q2,recs[:3],accept,attest,M,inv,A0,B0,I,H)==t
    # 3-member graph: peer 0 rewraps peer 1's unchanged signed ready for peer 2.
    _,g3=a.graph(3,schema);m3=g3['manifest'];i3=g3['boundRoster']['intendedManifestCommitment'];scope3={k:m3[k] for k in scope};r1=g3['ready'][1];r2=g3['ready'][2];dst=r2['body']['signerMemberID'];pk2=a.pub(X25519PrivateKey.from_private_bytes(a.seed('recipient',2)));now=g3['start']['body']['issuedAt']+120
    body3=dict(type='transfer',formationProfile=P,**scope3,signerMemberID=m3['creatorMemberID'],recipientMemberID=dst,recipientKeyDigest=hint(pk2),envelopeID=a.id_('relay-envelope',0),intendedManifestCommitment=i3,issuedAt=now,expiresAt=g3['start']['body']['expiresAt'],kind='readiness',payload=r1)
    relay=wrap(body3,ka,pk2,scope3,a.seed('relay-ephemeral',0));rr=unwrap(relay,scope3,dst,a.seed('recipient',2),m3['creatorMemberID'],a.pub(ka),i3,now);assert rr['body']['payload']==r1;a.verify(rr['body']['payload'],kb)
    e=envs[0];b=recs[0]['body'];good=lambda env,sc=scope,recipient=B0,sk=skb,signer=A0,pk=a.pub(ka),i=I,now=H+1:unwrap(env,sc,recipient,sk,signer,pk,i,now)
    negatives={
      'wrong-hpke-private-key':lambda:opn(ska,a.unb(infos[0]),a.unb(e['enc']),a.unb(e['ciphertext'])),
      'wrong-recipient-key':lambda:good(e,sk=ska), 'wrong-formation-info':lambda:good(e,sc=dict(scope,formationID=a.id_('wrong-formation',0))), 'wrong-recipient-member':lambda:good(e,recipient=A0),
      'wrong-envelope-id':lambda:good(dict(e,envelopeID=a.id_('wrong-envelope',0))), 'wrong-recipient-hint':lambda:good(dict(e,recipientKeyDigest=hint(pka))),
      'ciphertext-bitflip':lambda:good(dict(e,ciphertext=a.b64(bytes([a.unb(e['ciphertext'])[0]^1])+a.unb(e['ciphertext'])[1:]))),
      'enc-bitflip':lambda:good(dict(e,enc=a.b64(bytes([a.unb(e['enc'])[0]^1])+a.unb(e['enc'])[1:]))),
      'truncated-ciphertext':lambda:good(dict(e,ciphertext=a.b64(a.unb(e['ciphertext'])[:-1]))),
      'wrong-expected-signer':lambda:good(e,signer=B0), 'wrong-signature-key':lambda:good(e,pk=a.pub(kb)), 'wrong-I':lambda:good(e,i=a.digest(b'wrong-I')), 'expiry-equality':lambda:good(e,now=q1['expiresAt']),
      'outsider-valid-hpke':lambda:good(wrap(b,a.ed('outsider',0),pkb,scope,a.seed('negative-ephemeral',0))),
    }
    for name,fn in negatives.items(): reject(fn)
    mutations=[('wrong-qr-link',lambda q1,q2,r,ac,at:q2.update(q1Commitment=a.digest(b'bad'))),('wrong-challenge-echo',lambda q1,q2,r,ac,at:r[1]['body']['payload'].update(echo=a.digest(b'bad'))),('wrong-confirm-echo',lambda q1,q2,r,ac,at:r[2]['body']['payload'].update(echo=a.digest(b'bad'))),('wrong-credential-bundle',lambda q1,q2,r,ac,at:q2.update(credentialCommitment=a.digest(b'bad'))),('qr-key-substitution',lambda q1,q2,r,ac,at:q2.update(formationSigningKey=q1['formationSigningKey'])),('wrong-transcript-in-acceptance',lambda q1,q2,r,ac,at:ac['body'].update(pairingTranscriptDigest=a.digest(b'bad'))),('late-binding',lambda q1,q2,r,ac,at:at['body'].update(boundAt=q1['expiresAt']))]
    for name,mut in mutations:
        v=copy.deepcopy([q1,q2,recs[:3],accept,attest]);mut(*v);reject(lambda:pair_check(*v,M,inv,A0,B0,I,H))
    fixture=dict(status='REVIEW_ONLY_PUBLIC_TEST_KEYS_SYNTHETIC_MLS',rfc9180='A.1.1 sequence 0',qr1=q1,qr2=q2,qr1Text='CP1:'+a.b64(a.raw(q1)),qr2Text='CP1:'+a.b64(a.raw(q2)),transcriptCommitment=t,transfers=recs,envelopes=envs,infoBase64=infos,relay=dict(transfer=rr,envelope=relay,originalReady=r1),negativeIDs=list(negatives)+[x[0] for x in mutations])
    # Same-ID replay gate model: accept only after successful authenticated unwrap.
    seen={}
    def admit(env):
        rec=good(env);eid=rec['body']['envelopeID'];dig=a.digest(a.raw(env))
        if eid in seen:need(seen[eid]==dig);return 'duplicate'
        seen[eid]=dig;return 'new'
    assert admit(e)=='new' and admit(e)=='duplicate' and len(seen)==1
    # Authenticated same ID but different bytes: fail closed, do not overwrite.
    changed=wrap(b,ka,pkb,scope,a.seed('same-id-new-ephemeral',0));reject(lambda:admit(changed));assert len(seen)==1
    compact=dict(status=fixture['status'],rfc9180=fixture['rfc9180'],fullFixtureDigest=a.digest(a.raw(fixture)),qr1Text=fixture['qr1Text'],qr2Text=fixture['qr2Text'],transcriptCommitment=t,transferDigests=[a.digest(a.raw(v)) for v in recs],envelopeDigests=[a.digest(a.raw(v)) for v in envs],relayDigest=a.digest(a.raw(fixture['relay'])),knownAnswer=dict(infoBase64=infos[2],recipientPrivateKeyHex=skb.hex(),ephemeralIKMHex=a.seed('public-hpke-ephemeral',3).hex(),signedPlaintextBase64=a.b64(a.raw(recs[2])),envelope=envs[2]),negativeIDs=fixture['negativeIDs'])
    p=HERE/'CIR-F02B-vectors.json'
    if '--generate' in sys.argv:
        p.write_text(json.dumps(compact,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
        (HERE/'graphs-local.json').write_text(json.dumps(fixture,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    else: assert json.loads(p.read_text(encoding='utf-8'))==compact
    print(version(0).decode());print('PASS: RFC 9180 A.1.1 sequence-0 enc/ciphertext/open; 5 pairing transfers and 1 relay; 14 envelope negatives + 7 graph mutations; same-ID replay model; exact fixture comparison/generation')
    print('QR text bytes:',len(fixture['qr1Text']),len(fixture['qr2Text']),'transcript:',t)
    print('NOT_RUN: physical QR/clock/storage, real MLS exporter, native/independent HPKE, provider')
if __name__=='__main__':main()
