#!/usr/bin/env python3
"""Review-only primitive/arithmetic witnesses; no CIR implementation or product PASS."""
import base64
import hashlib
import json
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def seed(label):
    # Fixed public test seeds. Never production keys.
    return hashlib.sha256(label.encode('ascii')).digest()


def main():
    owner = X25519PrivateKey.from_private_bytes(seed('CIR-F03A-public-test-recipient'))
    peer = X25519PrivateKey.from_private_bytes(seed('CIR-F03A-public-test-peer'))
    k = owner.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    alias = k[:-1] + bytes([k[-1] ^ 128])
    assert k != alias and b64(k) != b64(alias)
    assert peer.exchange(X25519PublicKey.from_public_bytes(k)) == peer.exchange(X25519PublicKey.from_public_bytes(alias))
    p = 2**255 - 19
    canonical = lambda x: len(x) == 32 and int.from_bytes(x, 'little') < p
    assert canonical(k) and not canonical(alias)
    # AP-001 caps expires-now at 300 seconds, independently of future created skew.
    buckets = max(t // 60 - (t - 300) // 60 + 1 for t in range(60))
    assert buckets == 6 and 8 * (60 + 12) * buckets == 3456
    # FP-001 section 5.5 literal overlapping predicates, not an implementation trace.
    provider_contact = False
    readiness_exported = True
    discard_row = (not provider_contact) or (not readiness_exported)
    retain_row = readiness_exported or provider_contact
    assert discard_row and retain_row
    # Delivery count under the current one-record-per-recipient envelope contract.
    counts = []
    for n in (2, 3, 5, 8):
        counts.append(dict(members=n, pairings=n-1, qr=2*(n-1), pairTransfers=5*(n-1),
                           finalizationTransfers=3*(n-1), readinessTransfers=n*(n-1),
                           totalProtectedTransfers=(n+8)*(n-1)))
    assert counts[-1]['totalProtectedTransfers'] == 112
    result = dict(status='REVIEW_ONLY_NOT_PRODUCT_CONFORMANCE', x25519=dict(
        canonicalPublicKey=b64(k), aliasPublicKey=b64(alias), differentRawBytes=True,
        equalPrimitiveDHOutput=True, proposedCanonicalAdmissionRejectsAlias=True),
        nonceBound=dict(buckets=buckets, members=8, liveNonces=3456),
        overlappingAbandonmentRows=dict(providerContact=provider_contact,
                                        readinessExported=readiness_exported,
                                        literalDiscardRow=discard_row, literalRetainRow=retain_row),
        transferCounts=counts,
        limitations=['No HPKE alias exploit or full proof of key possession demonstrated.',
                     'No provider or client state machine executed.',
                     'Transfer counts are logical one-recipient deliveries, not manual user steps.'])
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
