#!/bin/sh
export FLAG="$GZCTF_FLAG"
unset GZCTF_FLAG
exec "$@"