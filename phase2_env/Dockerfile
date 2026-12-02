# Linux x86_64 workbench for PolicyWeave on Apple Silicon.
# Runs its own Docker daemon (docker-in-docker) so PolicyWeave's sandbox
# containers, temp dirs and Unix-socket mounts all live in one Linux filesystem.
FROM --platform=linux/amd64 ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip git curl ca-certificates \
      dpkg util-linux libffi8 libgomp1 libncurses6 libtinfo6 libsqlite3-0 \
      libstdc++6 libgcc-s1 zlib1g mcpp \
      docker.io iptables tini socat \
    && rm -rf /var/lib/apt/lists/*

# PolicyWeave starts its sandboxes as the calling uid and expects a non-root one
# (HOME=/ so the Codex CLI writes to its /.codex tmpfs). Run it as `ubuntu` (1000).
RUN usermod -aG docker ubuntu

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh
WORKDIR /work/cs239
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/entrypoint.sh"]
CMD ["sleep", "infinity"]
