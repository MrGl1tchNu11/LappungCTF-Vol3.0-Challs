#!/bin/sh
set -eu

if [ -n "${GZCTF_FLAG:-}" ]; then
    export FLAG="$GZCTF_FLAG"
    unset GZCTF_FLAG
fi

exec socat \
    "TCP-LISTEN:${PORT:-1337},reuseaddr,fork" \
    "EXEC:java -jar /app/hunter.jar,pty,stderr,setsid,sigint,sane"