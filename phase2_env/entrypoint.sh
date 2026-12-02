#!/usr/bin/env bash
# Start an inner Docker daemon, wait for it, then run the given command.
set -euo pipefail
# cgroup v2 nesting (same approach as moby's dind script): move this container's
# processes out of the root cgroup, then delegate every controller so inner
# containers can apply --memory/--cpus/--pids-limit.
if [ -f /sys/fs/cgroup/cgroup.controllers ]; then
  mkdir -p /sys/fs/cgroup/init
  xargs -rn1 < /sys/fs/cgroup/cgroup.procs > /sys/fs/cgroup/init/cgroup.procs 2>/dev/null || :
  sed -e 's/ / +/g' -e 's/^/+/' < /sys/fs/cgroup/cgroup.controllers \
    > /sys/fs/cgroup/cgroup.subtree_control
fi
dockerd --host=unix:///var/run/docker.sock >/var/log/dockerd.log 2>&1 &
for _ in $(seq 1 60); do
  docker info >/dev/null 2>&1 && break
  sleep 1
done
docker info >/dev/null 2>&1 || { echo "inner dockerd failed; see /var/log/dockerd.log" >&2; tail -20 /var/log/dockerd.log >&2; exit 1; }
# Tools installed by root (souffle, codex, claude) live under /root/.cache; let the
# non-root `ubuntu` user that runs PolicyWeave read them.
chmod 755 /root 2>/dev/null || :
chmod -R a+rX /root/.cache 2>/dev/null || :
# Relay published ports to the web tools, which listen only on 127.0.0.1.
# Host 127.0.0.1:519N -> container :1519N -> container 127.0.0.1:519N
for port in 5190 5191 5192 5193; do
  socat TCP-LISTEN:1${port},fork,reuseaddr TCP:127.0.0.1:${port} &
done
exec "$@"
