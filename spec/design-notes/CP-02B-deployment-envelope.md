# CP-02B — Blueprint: a Delivery Service behind an access envelope

**Status:** Non-normative deployment blueprint. Not part of the CirclePost specification and not a conformance statement. Related: CP-AP-001 §13, CP-CA-001; design rationale in [RATIONALE.md](../RATIONALE.md).

## 1. When to use it

A Delivery Service authorizes and executes on one verifier view (CP-AP-001 §13). An envelope is optional and sits in front of the deployment, whatever platform it runs on.

CirclePost itself is accountless, and every client may use an open Delivery Service. An operator who wants to restrict access by other means than the client admission profile (CP-CA-001) can put an **envelope** in front of the Delivery Service. Typical cases:
- user management or single sign-on;
- a company network;
- a closed beta;
- reuse of an existing access proxy.

The envelope authenticates at its own hop. To CirclePost it is invisible: "Proxy authentication at its own hop is not a CirclePost credential" (CP-AP-001 §13). The Delivery Service and the Circle protocol stay unchanged. CA-001 can be combined with an envelope but is not needed for one.

## 2. Rules that keep CirclePost working

1. **No `Authorization` and no `Cookie` towards the Delivery Service.** CirclePost rejects both on assigned requests with 400 (CP-AP-001 §13). The envelope credential travels in its own header (for example `X-Envelope-Token`), as a TLS client certificate, or is consumed at the edge and not forwarded.
2. **No rewriting on the CirclePost host** (CP-AP-001 §13):
   - no path or query rewrite;
   - no transform rules;
   - no header changes to CirclePost fields;
   - no cache.

   Adding unrelated request headers at the edge does not touch the signature base.
3. **No collision with CirclePost fields.** Envelope headers must not be named `CirclePost-*`, `Signature*`, `Content-*`, `Authorization` or `Cookie`.
4. **The whole origin is enveloped:** discovery (`/v1/capabilities`), all `/v1/circles/...` routes, and `/v1/admission/tokens` if CA-001 is enabled. The pinned origin stays the same with and without the envelope.
5. **The client can tell the two kinds of 401/403 apart.** A CirclePost 401 carries `WWW-Authenticate: CirclePost-Signature realm="circlepost-v1"` and a CirclePost Problem body. An envelope denial carries neither, and the SDK reports it as an envelope error, not as a CirclePost error.
6. **Push is unaffected.** The Delivery Service still contacts APNs and FCM directly.

## 3. Privacy consequence

The envelope knows a user or device identity for every request, and it sees the CircleID in the path. It can therefore link Circles to accounts. **That linkage is the operator's responsibility and lies outside the CirclePost guarantees** (CP-0001 §1.2). Operators who want admission without linkage use CA-001.

## 4. Patterns

### 4.1 Managed access proxy

A managed zero-trust access service validates a service credential (shared per app build) or a per-user token at its own hop and forwards the request unchanged. The client sends the credential in a dedicated header, never as `Authorization` or a cookie (rule 1); native clients switch cookies off. The CirclePost host has no transform rules (rule 2). Whether the service forwards cookies or its own credential headers to the Delivery Service must be checked in the real deployment before relying on it.

### 4.2 Reverse proxy with OIDC or JWT

A proxy (for example nginx with `auth_request`, Envoy `jwt_authn`, oauth2-proxy) validates a token in a custom header and forwards the request unchanged. Rules 1–3 apply. Rate limits per account can be added at the proxy.

### 4.3 mTLS with device certificates

The operator issues client certificates, for example per device at enrollment. TLS terminates at the edge, which forwards to the Delivery Service over a trusted link. The certificate binds an identity to all requests on that connection, with the same privacy consequence as §3.

## 5. Client side (CirclePost SDK)

The SDK offers an envelope-credential hook (CSDK-CA-001 §5). It adds headers or a client certificate to every request to the pinned origin, and refuses forbidden header names (rule 3). The hook never touches the CirclePost signature or the admission tokens.
