#!/bin/sh
set -e

# per-team flag from GZCTF; reviewer password and review secret are fresh per instance
export FLAG="${GZCTF_FLAG:-$FLAG}"
unset GZCTF_FLAG
rand() { node -e "process.stdout.write(require('crypto').randomBytes($1).toString('hex'))"; }
export REVIEWER_PASSWORD="$(rand 24)"
# 16 hex characters, the same shape as the secret in server/.env (the intended leak reads 16)
export REVIEW_SECRET="$(rand 8)"

# reviewer bot in the background, restarted if it ever exits
(cd /app/bot && while true; do node index.js; sleep 1; done) &

cd /app
exec node dist/app.js
