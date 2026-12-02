#!/usr/bin/env bash
# Manage the PolicyWeave workbench container.
#   ./phase2_env/workbench.sh up      build image and start container
#   ./phase2_env/workbench.sh shell   open a shell inside (phase2_env/env.sh sourced)
#   ./phase2_env/workbench.sh exec CMD...   (run one command; env.sh sourced)
#   ./phase2_env/workbench.sh rootexec CMD...   (as root, e.g. ./CS239-Phase2/install.sh)
#   ./phase2_env/workbench.sh down
#   ./phase2_env/workbench.sh recreate   (rebuild; keeps installed tools and images)
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project=$(dirname "$here")
name=policyweave-workbench
image=policyweave-workbench:latest

case "${1:-}" in
  up)
    docker build --platform linux/amd64 -t "$image" "$here"
    if ! docker ps -a --format '{{.Names}}' | grep -qx "$name"; then
      docker run -d --name "$name" --platform linux/amd64 --privileged \
        -v "$project":/work/cs239 \
        -p 127.0.0.1:5190:15190 -p 127.0.0.1:5191:15191 \
        -p 127.0.0.1:5192:15192 -p 127.0.0.1:5193:15193 \
        -v policyweave-docker:/var/lib/docker \
        -v policyweave-home:/root \
        -e XDG_CACHE_HOME=/root/.cache \
        "$image"
    else
      docker start "$name" >/dev/null
    fi
    for _ in $(seq 1 60); do
      docker exec "$name" docker info >/dev/null 2>&1 && break
      sleep 2
    done
    docker exec "$name" docker info --format 'inner docker {{.ServerVersion}} {{.Architecture}}'
    ;;
  shell)
    docker exec -it -u ubuntu -w /work/cs239 "$name" bash -c \
      'exec bash --rcfile <(cat ~/.bashrc 2>/dev/null; echo "source /work/cs239/phase2_env/env.sh")'
    ;;
  exec)
    shift
    docker exec -u ubuntu -w /work/cs239 "$name" bash -c 'source /work/cs239/phase2_env/env.sh && exec "$@"' _ "$@"
    ;;
  rootexec)
    shift
    docker exec -w /work/cs239 "$name" "$@"
    ;;
  down)
    docker stop "$name"
    ;;
  recreate)
    docker rm -f "$name" >/dev/null 2>&1 || true
    exec "$0" up
    ;;
  *)
    sed -n 2,8p "$0"; exit 2 ;;
esac
