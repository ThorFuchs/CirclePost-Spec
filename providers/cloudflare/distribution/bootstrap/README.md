# CircleCloudflare

**Private engineering bootstrap, version 0.0.0-scaffold.1. Not operational, not CirclePost-conformant, not authorized for external deployment.**

CircleCloudflare is the planned Cloudflare reference provider for the CirclePost Protocol (CirclePost). This repository is a deterministic distribution projection, not the canonical development source. Make behavior changes upstream; do not develop a second provider here.

This first package contains only the unchanged fail-closed Worker/Circle class and their declaration dependencies, closed configuration, pinned Wrangler lock, and local build/tests. There is no Circle storage binding, namespace allocation, route, custom domain, secret, public capability declaration, or privileged fixture control. The actual provider engine is not part of this bootstrap. Source identities recorded in the manifest are provenance, not a wire compatibility claim.

## Build locally (macOS/Linux)

Use Node 22.16.0 and npm 10.9.2. Dependency installation uses the npm registry and exact lockfile. No access to the private canonical repository is needed.

    npm ci --no-audit --no-fund
    npm run verify
    npm test
    npm run build

The build wrapper stages only checked inputs in a fresh temporary directory, invokes installed Wrangler 4.171.0 with deploy --dry-run and an isolated credential-free environment, checks the import graph and writes local bundle evidence to a new dist/ directory. It does not upload anything. Delete or move only your own local dist directory before building again. No ordinary deploy script, Deploy to Cloudflare button, remote development or CI deployment is included.

Verify a pristine exported directory before installation with node scripts/verify.mjs --strict. The manifest and SHA256SUMS bind the payload to an exact canonical source revision; they are integrity/custody records, not a signature, certification, or authorization. Compare their identity against the independently reviewed canonical export. The Apache-2.0 license is retained from the canonical repository; dependency licenses must be reviewed before a public release.

Actual Worker/DO composition with Cloudflare edge admission, IaC, mTLS, operational readiness, SDK and portable conformance remain future qualified increments. Do not deploy this bootstrap or use it for real Circle data. No external qualification is claimed.
