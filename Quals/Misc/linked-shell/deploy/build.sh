#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

IMAGE="${IMAGE:-linked-shell:latest}"

if ! command -v docker >/dev/null 2>&1; then
    echo "docker not found" >&2
    exit 1
fi

echo "building ${IMAGE}"
docker build --pull -t "${IMAGE}" .

docker image inspect "${IMAGE}" --format 'built {{.RepoTags}} ({{.Size}} bytes)'