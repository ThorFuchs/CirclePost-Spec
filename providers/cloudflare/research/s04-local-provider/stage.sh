#!/usr/bin/env bash
# Stages the S04 local provider harness with exactly the candidate sources of
# this checkout and @noble/curves 2.4.0 (the only runtime dependency) in a new
# temporary directory, and prints that directory. Nothing is deployed.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cf="$(cd "$here/../.." && pwd)"
repo="$(cd "$cf/../.." && pwd)"
stage="$(mktemp -d "${TMPDIR:-/tmp}/cda-s04-stage.XXXXXX")"
mkdir -p "$stage/providers/cloudflare/src" "$stage/providers/cloudflare/research/s04-local-provider" "$stage/protocol/fixtures"
cp "$cf"/src/*.mjs "$stage/providers/cloudflare/src/"
cp "$here"/*.mjs "$stage/providers/cloudflare/research/s04-local-provider/"
cp "$repo/protocol/fixtures/capabilities-core.json" "$stage/protocol/fixtures/"
printf '{"private":true,"type":"module"}\n' > "$stage/package.json"
npm install --prefix "$stage" --save-exact --no-audit --no-fund --loglevel=error @noble/curves@2.4.0 >&2
for f in "$cf"/src/*.mjs; do cmp "$f" "$stage/providers/cloudflare/src/$(basename "$f")"; done
echo "$stage"
