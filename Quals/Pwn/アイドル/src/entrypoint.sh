#!/bin/sh
if [ -z "$GZCTF_FLAG" ]; then
  echo "GZCTF_FLAG empty" >&2
  exit 1
fi

printf '%s\n' "$GZCTF_FLAG" > /flag.txt
chown root:ctf /flag.txt
chmod 440 /flag.txt
unset GZCTF_FLAG

cd /home/ctf
exec setpriv --reuid=ctf --regid=ctf --init-groups \
  socat -T60 TCP-LISTEN:9999,reuseaddr,fork EXEC:/home/ctf/chall,stderr
