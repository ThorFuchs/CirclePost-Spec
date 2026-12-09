# CDA-D14 — Verifier-view ingress; no mandatory raw-aware gateway

**Status:** ACCEPTED — owner decision 2026-12-09 ("D14 annehmen"); integrated in CDA-AP-001 §13, CDA-H005, THREAT-MODEL §19
**Date:** 2026-12-09
**Supersedes:** the raw-before-normalization clause of CDA-AP-001 §13 (AC-02), C03.4C-P01 (raw-aware first TLS gateway) and CDA-P1 D07 (Go gateway as a distribution component).

## 1. Question

CDA-AP-001 §13 currently requires: *"A deployment unable to observe or reject ambiguous raw targets or duplicate security field occurrences before normalization MUST NOT enable CDA service. A WHATWG URL/Fetch-normalized path alone is insufficient."*

Cloudflare cannot satisfy this inside a Worker. The edge always merges adjacent slashes, and the Workers `Headers` API combines repeated field lines. C03.4C-P01 therefore introduced a separate stateless Go TLS gateway on its own DNS-only host. It relays requests over pinned mTLS to a backend Worker. As a result, the "Cloudflare reference provider" needs:

- a second hosted component outside Cloudflare,
- its own public certificate,
- a backend mTLS identity with leaf pinning,
- WAF and CA-association changes on shared zone resources,
- separate abuse protection, monitoring, hosting cost and upgrade lifecycle.

It also rules out a single "Deploy to Cloudflare" installation.

The question is whether this rule protects any security property that CDA actually needs.

## 2. Analysis

The security goal of §13 is that **the request the Provider authorizes is exactly the request it executes, and exactly the request the Member signed**. Seeing the raw bytes is one way to reach that goal. It is not the goal itself.

Define the *verifier view* as the single request representation that the Provider observes at its verification point (for Cloudflare: the Worker's `Request`). Then consider what each permitted edge transformation can do:

| Transformation at the edge | Effect on a canonical request (the only form a conforming client sends) | Effect on a non-canonical request |
|---|---|---|
| Merge adjacent slashes | None: the canonical grammar forbids empty segments | The verifier view differs from the signed `@target-uri`, so the RFC 9421 signature fails (401). The only alternative is that the signer itself signed the merged form; then the request is the one it authorized. |
| Percent-decode or re-encode | None: the canonical grammar forbids `%` | Same as above |
| Combine repeated field lines (RFC 9110 §5.3) | None: every security field occurs exactly once | A comma appears in a value. No valid CDA security field value contains a comma, so the request is rejected (see §3). |
| HTTP/1.1 vs HTTP/2/3 framing, length and chunking | Body bytes reach the verifier unchanged | `Content-Digest` is signed and recomputed over the received bytes. Any change fails closed. |

The following properties follow:

1. **No authorization/execution differential.** Routing, syntax checks, signature base derivation and execution all use the same verifier view. There is no second parser whose interpretation could diverge.
2. **No forgery or retargeting.** An attacker without the Member's key cannot produce a valid signature for any verifier view. TLS prevents in-path modification. Replaying the original request is blocked by the atomic nonce cache, whatever the representation.
3. **What is lost:** the Provider can no longer prove that the *raw wire bytes* were canonical when the verifier view is canonical. That matters only for a signer that sends a non-canonical target while signing the canonical form. Such a request is still exactly the operation the signer authorized. The difference has no security consequence; it is at most a conformance-observability difference (CDA-H005).
4. **Residual operator obligation.** Configurable rewriting on the CDA host breaks the argument: path or query rewrite rules, transform rules, header modification, or routing by a different representation. These MUST be disabled. This is a deployment requirement that a provider can verify. No extra component is needed.

The decision packet argued that *"a successful valid signature after normalization is not evidence that the received target was canonical."* That is true, but no threat in `security/THREAT-MODEL.md` depends on raw-target canonicality once property 1 holds.

## 3. Proposed normative replacement (CDA-AP-001 §13, first paragraph)

> At the Provider's verification point, authenticate the external canonical HTTPS origin pinned in CDA-FP-001 and use one single observed request representation (the *verifier view*) for target syntax checks, routing, RFC 9421 component derivation and all subsequent processing. Scheme and authority MUST come from the Provider's trusted ingress configuration, never from caller-provided Forwarded or X-Forwarded fields. No absolute-form, authority-form, asterisk-form, userinfo, fragments or redirects. Intermediaries before the verification point MAY only merge adjacent slashes, percent-decode or re-encode, and combine repeated field lines per RFC 9110 §5.3. Any other target or header rewriting on CDA hosts MUST be disabled. The verifier view MUST satisfy the canonical grammar below; a non-conforming view is rejected, never repaired. The values of CDA-Member-ID, Signature-Input, Signature, Content-Digest, Content-Type and CDA-Message-ID MUST NOT contain a comma; a comma in any of them is treated as a duplicate occurrence (invalid proof, or generic 400 for Content-Type). Clients MUST send exactly the canonical form and MUST NOT rely on intermediary normalization. A deployment with a raw-observing ingress MAY additionally reject non-canonical raw requests before normalization.

Consequential edits if accepted:
- CDA-H005 is restated as "verifier-view ingress": the same negatives, evaluated on the verifier view, plus the comma rule.
- One sentence in `security/THREAT-MODEL.md` changes to "never trust caller-provided forwarding headers; authorize and execute on one verifier view".
- CDA-AC02 receives a note that it is narrowed by D14.

## 4. Consequences for the reference provider

- CircleCloudflare becomes **one Worker plus Durable Objects on a Custom Domain**. It needs no external host, gateway certificate, mTLS relay, leaf pin or shared-zone WAF/CA changes. "Deploy to Cloudflare" can install the complete provider.
- `providers/ingress-gateway/` and `relay-envelope.mjs` are retained as historical/optional components. They are no longer on the reference path and are not exported to CircleCloudflare.
- Required configuration: no URL rewrite or transform rules on the CDA host, zone URL normalization off. Cloudflare's baseline slash merging is then harmless.
- SDKs are unaffected. They already must send the canonical form.

## 5. Alternatives considered

- **Keep the gateway (status quo).** Highest assurance on raw-byte observability, but a second hosted component with large operational and cost overhead, for no identified threat.
- **Spectrum / inbound TCP to Worker.** Beta, paid plans only, and TLS termination requires Enterprise. Rejected.
- **Drop `@target-uri` from the signature and sign only path parameters.** Weakens origin binding and requires a larger wire change. Rejected.
