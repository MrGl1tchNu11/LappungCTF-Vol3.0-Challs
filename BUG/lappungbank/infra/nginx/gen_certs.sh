#!/usr/bin/env bash
set -euo pipefail
out="${1:-infra/nginx/certs}"
mkdir -p "$out"
openssl req -x509 -newkey rsa:2048 -nodes -days 120 \
  -keyout "$out/lappungbank.key" -out "$out/lappungbank.crt" \
  -subj "/C=ID/O=LappungBank/CN=lappungbank.my.id" \
  -addext "subjectAltName=DNS:lappungbank.my.id,DNS:www.lappungbank.my.id,DNS:ib.lappungbank.my.id,DNS:api.lappungbank.my.id,DNS:partner.lappungbank.my.id,DNS:staff.lappungbank.my.id,DNS:legacy.lappungbank.my.id"
echo "wrote $out/lappungbank.{crt,key}"
