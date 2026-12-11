# CP-02B — Blueprint: a provider behind an access envelope

**Status:** Non-normative deployment blueprint. Not part of the CirclePost specification and not a conformance statement. Related: CP-AP-001 §13, CP-CA-001; design rationale in [RATIONALE.md](../RATIONALE.md).

## 1. When to use it

The reference provider runs entirely at the edge: one Cloudflare Worker with Durable Objects on a Custom Domain, with no separate ingress gateway. It authorizes and executes on one verifier view (CP-AP-001 §13). An envelope is optional and sits in front of this edge deployment.

CirclePost itself is accountless, and every client may use an open provider. An operator who wants to restrict access by other means than the client admission profile (CP-CA-001) can put an **envelope** in front of the provider. Typical cases:
- user management or single sign-on;
- a company network;
- a closed beta;
- reuse of an existing access proxy.

The envelope authenticates at its own hop. To CirclePost it is invisible: "Proxy authentication at its own hop is not a CirclePost credential" (CP-AP-001 §13). The provider and the Circle protocol stay unchanged. CA-001 can be combined with an envelope but is not needed for one.

## 2. Rules that keep CirclePost working

1. **No `Authorization` and no `Cookie` towards the provider.** CirclePost rejects both on assigned requests with 400 (CP-AP-001 §13). The envelope credential travels in its own header (for example `X-Envelope-Token`), as a TLS client certificate, or is consumed at the edge and not forwarded.
2. **No rewriting on the CirclePost host** (CP-AP-001 §13):
   - no path or query rewrite;
   - no transform rules;
   - no header changes to CirclePost fields;
   - no cache.

   Adding unrelated request headers at the edge does not touch the signature base.
3. **No collision with CirclePost fields.** Envelope headers must not be named `CirclePost-*`, `Signature*`, `Content-*`, `Authorization` or `Cookie`.
4. **The whole origin is enveloped:** discovery (`/v1/capabilities`), all `/v1/circles/...` routes, and `/v1/admission/tokens` if CA-001 is enabled. The pinned origin stays the same with and without the envelope.
5. **The client can tell the two kinds of 401/403 apart.** A CirclePost 401 carries `WWW-Authenticate: CirclePost-Signature realm="circlepost-v1"` and a CirclePost Problem body. An envelope denial carries neither, and the SDK reports it as an envelope error, not as a CirclePost error.
6. **Push is unaffected.** The provider still contacts APNs and FCM directly.

## 3. Privacy consequence

The envelope knows a user or device identity for every request, and it sees the CircleID in the path. It can therefore link Circles to accounts. **That linkage is the operator's responsibility and lies outside the CirclePost guarantees** (CP-0001 §1.2). Operators who want admission without linkage use CA-001.

## 4. Patterns

### 4.1 Cloudflare Access (Zero Trust) in front of a Worker provider

- **App only (shared secret per app build):** an Access policy of type Service Auth with a service token. The client sends `CF-Access-Client-Id` and `CF-Access-Client-Secret` on every request. The secret is as strong as a static key in the binary.
- **Per user:** an identity provider login in the app. The app then sends the Access JWT as a header, not as a cookie: native clients must not send `CF_Authorization` cookies, and the Circle SDK switches cookies off (`URLSessionConfiguration.ephemeral`, `httpShouldSetCookies = false`).
- **Edge:** Access validates at the edge and forwards `Cf-Access-Jwt-Assertion` to the Worker. CirclePost ignores that field.
- **Configuration:** no transform rules on the CirclePost host (rule 2).

Unverified: whether Access forwards cookies or the service-token headers to the Worker. This must be checked in a real deployment before relying on it.

### 4.2 Reverse proxy with OIDC or JWT

A proxy (for example nginx with `auth_request`, Envoy `jwt_authn`, oauth2-proxy) validates a token in a custom header and forwards the request unchanged. Rules 1–3 apply. Rate limits per account can be added at the proxy.

### 4.3 mTLS with device certificates

The operator issues client certificates, for example per device at enrollment. TLS terminates at the edge, which forwards to the provider over a trusted link. The certificate binds an identity to all requests on that connection, with the same privacy consequence as §3.

## 5. Client side (Circle SDK)

The SDK offers an envelope-credential hook (CSDK-CA-001 §5). It adds headers or a client certificate to every request to the pinned origin, and refuses forbidden header names (rule 3). The hook never touches the CirclePost signature or the admission tokens.
