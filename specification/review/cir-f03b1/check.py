#!/usr/bin/env python3
"""F03B-1 review witnesses. Public seeds, synthetic MLS adapter; NOT a runtime."""
import base64
import ctypes as C
import ctypes.util
import hashlib
import json
from cryptography import __version__ as crypto_version
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import sys

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493
MAX = 253402300799
HUMAN, PAIR, FINAL, GRACE, NONCE = 604800, 1800, 86400, 300, 300
sodium = C.CDLL(ctypes.util.find_library('sodium'))
assert sodium.sodium_init() >= 0
sodium.crypto_core_ed25519_is_valid_point.argtypes = [C.c_char_p]
sodium.crypto_core_ed25519_is_valid_point.restype = C.c_int
sodium.sodium_version_string.restype = C.c_char_p

def seed(s): return hashlib.sha256(('F03B1 public test seed/' + s).encode()).digest()
def pub(k): return k.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')
def le(i): return i.to_bytes(32, 'little')
def sha(b): return b64(hashlib.sha256(b).digest())
def xcanonical(b): return len(b) == 32 and int.from_bytes(b, 'little') < P
def epoint(b): return len(b) == 32 and sodium.crypto_core_ed25519_is_valid_point(b) == 1
def xadmit_test(b, peer):
    if not xcanonical(b): return False
    try: return peer.exchange(X25519PublicKey.from_public_bytes(b)) != bytes(32)
    except ValueError: return False

def esig(pk, message, sig):
    if not epoint(pk) or len(sig) != 64 or not epoint(sig[:32]) or int.from_bytes(sig[32:], 'little') >= L: return False
    try: Ed25519PublicKey.from_public_bytes(pk).verify(sig, message); return True
    except (InvalidSignature, ValueError): return False

def time_ok(*v): return all(type(x) is int and 0 <= x <= MAX for x in v)
def first_provision(F, E, now):
    if not time_ok(F, E, now): return 'invalid-time'
    if E-F != FINAL or F > now: return 'semantic-error'
    if now >= E: return 'expired'
    if E+GRACE+NONCE+1 > MAX: return 'unavailable'
    return 'eligible'

def http_time(c, e, n): return time_ok(c,e,n) and c <= n+60 and c >= n-300 and e > n and e > c and e-c <= 300 and e-n <= 300

def formation(H, HE, F, E, bound_times):
    return time_ok(H,HE,F,E,*bound_times) and HE-H == HUMAN and H <= F < HE and E-F == FINAL and all(H <= b <= F for b in bound_times)

def fresh(issued, expires, now, lo, hi, inner=()):
    return time_ok(issued,expires,now,lo,hi,*inner) and lo <= issued <= now < expires <= hi and all(t <= issued for t in inner)

def pair(qstart, qexp, invexp, he, now, elapsed):
    return time_ok(qstart,qexp,invexp,he,now) and qstart <= now < qexp <= min(qstart+PAIR,invexp,he) and type(elapsed) is int and 0 <= elapsed < PAIR

def retry(state, now, E, exact, eligible_key):
    if not exact or not eligible_key: return 'not-eligible'
    if state == 'active': return 'active-retry'
    if state == 'pending' and now < E: return 'pending-retry'
    if state in ('pending','aborted','expired') and now <= E+GRACE: return 'terminal-only'
    return 'no-formation-retry'

def boundary(raw, expected_type, evidence):
    # Model of a reviewed engine adapter's *output contract*. No MLS parsing here.
    return len(raw) >= 1 and len(raw) <= {'keypackage':8192,'welcome':65536}[expected_type] and evidence == {'version':1,'type':expected_type,'consumed':len(raw),'verified':True}

def main():
    result = {}
    def check(group, name, actual, expected):
        assert actual == expected, (group,name,actual,expected)
        result.setdefault(group,[]).append({'id':name,'expected':expected,'observed':actual})
    peer=X25519PrivateKey.from_private_bytes(seed('x-peer')); k=pub(X25519PrivateKey.from_private_bytes(seed('x-owner')))
    alias=k[:-1]+bytes([k[-1]|128])
    check('keys','x-valid',xadmit_test(k,peer),True)
    check('keys','x-high-bit-alias',xadmit_test(alias,peer),False)
    check('keys','x-rfc-primitive-alias',peer.exchange(X25519PublicKey.from_public_bytes(k))==peer.exchange(X25519PublicKey.from_public_bytes(alias)),True)
    for name,value in [('zero',0),('one',1),('p-minus-one',P-1),('p',P),('p-plus-one',P+1),('max255',2**255-1)]: check('keys','x-'+name,xadmit_test(le(value),peer),False)
    check('keys','x-short',xcanonical(k[:-1]),False)
    check('keys','x-long',xcanonical(k+b'\0'),False)
    check('keys','x-boundary-encoding-p-minus-one',xcanonical(le(P-1)),True)
    signer=Ed25519PrivateKey.from_private_bytes(seed('ed-sign')); pk=pub(signer); msg=b'CIR/async/1/sign/ready\0review-only'; sig=signer.sign(msg)
    check('keys','ed-valid',esig(pk,msg,sig),True)
    check('keys','ed-wrong-key',esig(pub(Ed25519PrivateKey.from_private_bytes(seed('other'))),msg,sig),False)
    for name,b in [('identity',le(1)),('zero',le(0)),('nonminimal-y',le(P)),('short',pk[:-1])]: check('keys','ed-'+name,epoint(b),False)
    for name,b in [('scalar-L',sig[:32]+le(L)),('scalar-plus-L',sig[:32]+le(int.from_bytes(sig[32:],'little')+L)),('R-identity',le(1)+sig[32:]),('R-nonminimal',le(P)+sig[32:]),('short-sig',sig[:-1])]: check('keys','ed-'+name,esig(pk,msg,b),False)
    check('keys','ed-changed-message',esig(pk,msg+b'!',sig),False)
    eds=[pub(Ed25519PrivateKey.from_private_bytes(seed(r))) for r in ('http','mls','formation')]
    check('keys','ed-three-distinct-roles',len(set(eds))==3,True)
    check('keys','ed-role-reuse',len(set([eds[0],eds[1],eds[0]]))==3,False)
    # Synthetic bytes deliberately NOT valid MLS messages or GroupContext.
    bare=b'F03B1 synthetic payload'; wrapped=b'\x00\x01\x00\x05'+bare; welcome=b'\x00\x01\x00\x03'+bare
    ev={'version':1,'type':'keypackage','consumed':len(wrapped),'verified':True}
    check('binary','whole-vs-bare-digest',sha(wrapped)!=sha(bare),True)
    check('binary','whole-vs-trailing-digest',sha(wrapped)!=sha(wrapped+b'\0'),True)
    check('binary','whole-vs-other-type-digest',sha(wrapped)!=sha(welcome),True)
    check('binary','adapter-contract-positive',boundary(wrapped,'keypackage',ev),True)
    for name,raw,change in [('trailing',wrapped+b'\0',{}),('wrong-type',wrapped,{'type':'welcome'}),('wrong-version',wrapped,{'version':2}),('unverified',wrapped,{'verified':False}),('oversized',bytes(8193),{'consumed':8193}),('empty',b'',{'consumed':0})]: check('binary',name,boundary(raw,'keypackage',dict(ev,**change)),False)
    cid=bytes(range(16)); check('binary','group-id-single-base64url',len(b64(cid))==22 and b64(cid)!=b64(b64(cid).encode()),True)
    H=1000000; HE=H+HUMAN; F=H+2000; E=F+FINAL
    for name,ff,ee,nn,expected in [('first-at-F',F,E,F,'eligible'),('before-F',F,E,F-1,'semantic-error'),('future-F-plus60',F+60,E+60,F,'semantic-error'),('last-before-E',F,E,E-1,'eligible'),('at-E',F,E,E,'expired'),('after-E',F,E,E+1,'expired'),('wrong-window',F,E+1,F,'semantic-error'),('invalid-type',True,E,F,'invalid-time'),('calendar-limit-eligible',MAX-601-FINAL,MAX-601,MAX-601-FINAL,'eligible'),('calendar-limit-unavailable',MAX-600-FINAL,MAX-600,MAX-600-FINAL,'unavailable')]: check('time',name,first_provision(ff,ee,nn),expected)
    for name,h,he,f,e,b,expected in [('H-equality',H,HE,H,H+FINAL,[H],True),('F-last-second',H,HE,HE-1,HE-1+FINAL,[H,HE-1],True),('F-at-human-expiry',H,HE,HE,HE+FINAL,[H],False),('binding-after-F',H,HE,F,E,[F+1],False),('bad-human-window',H,HE+1,F,E,[H],False),('F-before-H',H,HE,H-1,H-1+FINAL,[H],False)]: check('time',name,formation(h,he,f,e,b),expected)
    for name,issued,expires,now,lo,hi,inner,expected in [('transfer-start',F,E,F,F,E,(F,),True),('transfer-last',F,E,E-1,F,E,(F,),True),('transfer-expiry',F,E,E,F,E,(F,),False),('transfer-future-one',F+1,E,F,F,E,(),False),('inner-future',F,E,F,F,E,(F+1,),False),('inner-historical',F,E,F,F,E,(H,),True),('outer-lifetime',F,E+1,F,F,E,(),False),('outer-before-stage',F-1,E,F,F,E,(),False)]: check('time',name,fresh(issued,expires,now,lo,hi,inner),expected)
    for name,now,elapsed,expected in [('pair-start',H,0,True),('pair-last',H+1799,1799,True),('pair-wall-expiry',H+1800,1799,False),('pair-monotonic-expiry',H+1799,1800,False)]: check('time',name,pair(H,H+PAIR,HE,HE,now,elapsed),expected)
    for name,c,e,n,expected in [('http-future60',F+60,F+300,F,True),('http-future61',F+61,F+300,F,False),('http-expires-now',F-1,F,F,False),('http-expiry-distance301',F+60,F+301,F,False)]: check('time',name,http_time(c,e,n),expected)
    for name,state,n,ex,key,expected in [('pending-last','pending',E-1,True,True,'pending-retry'),('pending-at-E','pending',E,True,True,'terminal-only'),('terminal-last','aborted',E+300,True,True,'terminal-only'),('terminal-after','expired',E+301,True,True,'no-formation-retry'),('active-after-E','active',E+601,True,True,'active-retry'),('active-retired-key','active',E+601,True,False,'not-eligible'),('wrong-commitment','active',E+601,False,True,'not-eligible'),('closed-active','closed',E+1,True,True,'no-formation-retry')]: check('time',name,retry(state,n,E,ex,key),expected)
    out={'status':'REVIEW_ONLY_NOT_PRODUCT_CONFORMANCE','runtime':{'python':sys.version.split()[0],'cryptography':crypto_version,'libsodium':sodium.sodium_version_string().decode()},'counts':{k:len(v) for k,v in result.items()},'cases':result,'publicVector':{'xCanonical':b64(k),'xAlias':b64(alias),'edPublic':b64(pk),'edSignature':b64(sig),'messageHex':msg.hex(),'syntheticWrappedDigest':sha(wrapped),'syntheticBareDigest':sha(bare)},'limitations':['Synthetic binary adapter evidence only; no real MLS parse or group context.','Actual library X25519 and Ed25519 checks on public test seeds; not HPKE or native qualification.','Time and retry eligibility model only; no live provider transaction or durable client state.']}
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__': main()
