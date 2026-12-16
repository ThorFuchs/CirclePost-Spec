# C03.4 ingress feasibility — documented limits, not live qualification

Review date 2026-12-05. Official Cloudflare docs:
- https://developers.cloudflare.com/rules/normalization/ (updated 2026-04-16): baseline slash merging may occur even when zone normalization is off.
- https://developers.cloudflare.com/ruleset-engine/rules-language/fields/reference/raw.http.request.uri/ : raw field may already include basic server normalization.
- https://developers.cloudflare.com/ruleset-engine/rules-language/fields/reference/http.request.headers.values/ : repeated values retained in rule arrays, truncation possible.
- https://developers.cloudflare.com/workers/runtime-apis/headers/ : ordinary Headers access coalesces repeated fields except Set-Cookie; not an original occurrence transport.
- https://developers.cloudflare.com/durable-objects/api/sqlite-storage-api/ : private per-object SQLite, synchronous transactions and output-gate/sync documentation; no cross-object atomic transaction inferred.

Conclusion: a direct Worker converting Request.url/Headers into RawIngress with true flags is not qualified. Ruleset guard is a candidate only if original raw target/occurrences/framing and authority rejection can actually be proved for every supported HTTP version before loss, all truncation denied, exact config and routing/no bypass bound. Do not assert that raw.* is necessarily pre-normalization or that WAF solves it. Otherwise a separate admitted raw-aware first TLS gateway may be required; cost/operational/identity trust assessment and owner admission before selecting it. No actual TLS tests, account/plan inspection, deployment or new configuration performed. All local tests use internal synthetic facts; user-supplied headers/flags are not trusted. Public scaffold remains disabled.
