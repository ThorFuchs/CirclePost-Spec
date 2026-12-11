#!/usr/bin/env python3
"""CP-PC-001 derivation vectors: code syntax, HKDF keys, sas, transcript, tags and Q.

Design-only. The CPace shares and ISK are synthetic public test seeds, not CPace output:
the CPace computation itself is checked against the CPace test vectors of an admitted
library, not here. Q1/Q2 are the exact F02B design QR texts. Standard library only.

  python3 CP-PC-001-check.py           check CP-PC-001-vectors.json
  python3 CP-PC-001-check.py --write   regenerate it
"""
import base64, hashlib, hmac, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VECTORS = HERE / 'CP-PC-001-vectors.json'
F02B = HERE.parent / 'cir-f02b' / 'CIR-F02B-vectors.json'
ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
MAX_SAFE = 9007199254740991

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')
def unb(s):
    if not isinstance(s, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', s): raise ValueError('base64url syntax')
    b = base64.urlsafe_b64decode(s + '=' * ((-len(s)) % 4))
    if b64(b) != s: raise ValueError('noncanonical base64url')
    return b
def jcs(v):
    if v is None or isinstance(v, bool): return json.dumps(v)
    if type(v) is int and 0 <= v <= MAX_SAFE: return str(v)
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    if isinstance(v, list): return '[' + ','.join(jcs(x) for x in v) + ']'
    if isinstance(v, dict): return '{' + ','.join(jcs(k) + ':' + jcs(v[k]) for k in sorted(v, key=lambda k: k.encode('utf-16-be'))) + '}'
    raise ValueError('outside restricted JCS')
def pre(label, v): return label.encode('ascii') + b'\0' + jcs(v).encode('utf-8')
def h(label, v): return b64(hashlib.sha256(pre(label, v)).digest())
def qr_object(text):
    if not text.startswith('CP1:'): raise ValueError('QR prefix')
    obj = json.loads(unb(text[4:]))
    if jcs(obj).encode() != unb(text[4:]): raise ValueError('QR not exact JCS')
    return obj

def hkdf(ikm, salt, info, n):
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, i = b'', b'', 1
    while len(out) < n:
        t = hmac.new(prk, t + info.encode('ascii') + bytes([i]), hashlib.sha256).digest(); out += t; i += 1
    return out[:n]

def normalize(code):
    """PC-2 input rule: case-insensitive, O->0, I/L->1, hyphens and spaces ignored."""
    s = code.upper().replace('-', '').replace(' ', '').replace('O', '0').replace('I', '1').replace('L', '1')
    if len(s) != 11 or any(c not in ALPHABET for c in s): raise ValueError('code syntax')
    return s
def decode32(s):
    n = 0
    for c in s: n = n * 32 + ALPHABET.index(c)
    return n
def parse_code(code):
    s = normalize(code)
    nameplate, password = decode32(s[:3]), decode32(s[3:])
    return {'normalized': s[:3] + '-' + s[3:7] + '-' + s[7:], 'nameplate': nameplate,
            'nameplateText': s[:3], 'passwordOctets': b64(password.to_bytes(5, 'big'))}
def channel(nameplate): return b'CirclePost/code/1/channel' + nameplate.to_bytes(2, 'big')

def derive(isk, sid, nameplate_text, ya, yb, q1, q2):
    k_i = hkdf(isk, sid, 'CirclePost/code/1/confirm-initiator', 32)
    k_v = hkdf(isk, sid, 'CirclePost/code/1/confirm-invitee', 32)
    sas = '%04d' % (int.from_bytes(hkdf(isk, sid, 'CirclePost/code/1/sas', 4), 'big') % 10000)
    t = h('CirclePost/code/1/transcript', {'nameplate': nameplate_text, 'codeSessionID': b64(sid), 'ya': b64(ya), 'yb': b64(yb)})
    tag_i = b64(hmac.new(k_i, pre('CirclePost/code/1/tag-initiator', {'t': t, 'q1': q1}), hashlib.sha256).digest())
    tag_v = b64(hmac.new(k_v, pre('CirclePost/code/1/tag-invitee', {'t': t, 'q1': q1, 'q2': q2}), hashlib.sha256).digest())
    q = h('CirclePost/code/1/pair-code', {'q1': q1, 'q2': q2, 'codeTranscript': t})
    return {'kI': b64(k_i), 'kV': b64(k_v), 'sas': sas, 't': t, 'tagI': tag_i, 'tagV': tag_v, 'q': q}

def seed(name, n=32): return hashlib.sha512(f'CP-PC-001 public test seed/{name}'.encode()).digest()[:n]

def generate():
    f = json.loads(F02B.read_text())
    q1, q2 = qr_object(f['qr1Text']), qr_object(f['qr2Text'])
    code = 'K7M-4XQ2-9TBW'
    parsed = parse_code(code)
    sid, ya, yb, isk = seed('codeSessionID', 16), seed('ya'), seed('yb'), seed('isk', 64)
    d = derive(isk, sid, parsed['nameplateText'], ya, yb, q1, q2)
    return {
        'status': 'DESIGN_ONLY_SYNTHETIC_CPACE_INPUTS',
        'profile': 'circlepost-pair-code-v1',
        'note': 'ya, yb and isk are public test seeds, not CPace output. Q1/Q2 are the F02B design QR texts.',
        'codeSyntax': {
            'valid': [{'input': x, **parse_code(x)} for x in [code, 'k7m4xq29tbw', 'K7M 4XQ2 9TBW', 'k7m-4xq2-9tbw', 'O0I-LLII-1111']],
            'invalid': ['K7M-4XQ2-9TB', 'K7M-4XQ2-9TBWX', 'K7M-4XQ2-9TBU', 'K7M_4XQ2_9TBW', ''],
        },
        'channelIdentifierHex': channel(parsed['nameplate']).hex(),
        'inputs': {'code': code, 'codeSessionID': b64(sid), 'ya': b64(ya), 'yb': b64(yb), 'isk': b64(isk),
                   'qr1Text': f['qr1Text'], 'qr2Text': f['qr2Text']},
        'expected': d,
        'qrModeQ': h('CirclePost/formation/1/pair-qr', {'q1': q1, 'q2': q2}),
    }

def check(v):
    g = generate()
    assert v == g, 'vectors differ from regeneration'
    for x in v['codeSyntax']['invalid']:
        try: parse_code(x)
        except ValueError: continue
        raise AssertionError('accepted invalid code ' + repr(x))
    i0 = v['inputs']; q1, q2 = qr_object(i0['qr1Text']), qr_object(i0['qr2Text'])
    assert q2['q1Commitment'] == h('CirclePost/formation/1/qr-init', q1), 'H must match the F02A/F02B construction'
    assert v['expected']['q'] != v['qrModeQ'], 'code-mode Q must differ from QR-mode Q'
    e = v['expected']
    assert len(unb(e['kI'])) == len(unb(e['kV'])) == 32 and e['kI'] != e['kV'] and re.fullmatch(r'\d{4}', e['sas'])
    # A changed password-derived input changes every tag: flip one ISK bit.
    i = v['inputs']; isk = bytearray(unb(i['isk'])); isk[0] ^= 1
    f = derive(bytes(isk), unb(i['codeSessionID']), v['codeSyntax']['valid'][0]['nameplateText'], unb(i['ya']), unb(i['yb']), qr_object(i['qr1Text']), qr_object(i['qr2Text']))
    assert f['tagI'] != e['tagI'] and f['tagV'] != e['tagV'] and f['t'] == e['t']
    return 7 + len(v['codeSyntax']['invalid'])

if __name__ == '__main__':
    if '--write' in sys.argv:
        VECTORS.write_text(json.dumps(generate(), indent=2, ensure_ascii=False) + '\n'); print('wrote', VECTORS.name)
    else:
        n = check(json.loads(VECTORS.read_text()))
        print(f'PASS CP-PC-001 design derivation vectors ({n} checks; synthetic CPace inputs, no CPace or device evidence)')
