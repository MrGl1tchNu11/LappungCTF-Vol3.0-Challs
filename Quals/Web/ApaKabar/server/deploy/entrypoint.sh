#!/bin/bash
set -euo pipefail

docker-entrypoint.sh mysqld &
mysql_pid=$!
trap 'kill -TERM $(jobs -p) 2>/dev/null; wait' TERM INT

until mysqladmin ping --host=127.0.0.1 --protocol=tcp --silent 2>/dev/null; do
	kill -0 "$mysql_pid" 2>/dev/null || exit 1
	sleep 1
done

gosu nobody /app/server &
wait -n
