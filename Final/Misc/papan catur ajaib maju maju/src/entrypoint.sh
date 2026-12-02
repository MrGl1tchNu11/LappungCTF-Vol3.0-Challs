#!/bin/sh
if [ -z "$GZCTF_FLAG" ]; then
  echo "GZCTF_FLAG empty" >&2
  exit 1
fi

cd /home/ctf
printf '%s\n' "$GZCTF_FLAG" > flag.txt
chown root:ctf flag.txt
chmod 440 flag.txt
unset GZCTF_FLAG    

exec setpriv --reuid=ctf --regid=ctf --init-groups \
  socat TCP-LISTEN:1337,reuseaddr,fork EXEC:./chall,stderr
