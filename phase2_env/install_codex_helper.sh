#!/usr/bin/env bash
# PolicyWeave's installer extracts only the `codex` binary from the Codex 0.164.0
# release, but Codex also needs `codex-code-mode-host` beside it to run tools inside
# the porting sandbox ("failed to spawn code-mode host"). Install the matching
# official asset next to codex. Run as root in the workbench:
#   ./phase2_env/workbench.sh rootexec bash phase2_env/install_codex_helper.sh
set -euo pipefail
dir=/root/.cache/policyweave/coding-tools/codex/0.164.0
url=https://github.com/openai/codex/releases/download/rust-v0.164.0/codex-code-mode-host-x86_64-unknown-linux-musl.tar.gz
sha=feade7026436baa4e82e898050c7ef82a8adbd98163dc504771275b5ef224f2f
[ -x "$dir/codex-code-mode-host" ] && { echo "already installed"; exit 0; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
curl -fsSL -o "$tmp/host.tar.gz" "$url"
echo "$sha  $tmp/host.tar.gz" | sha256sum -c -
tar -xzf "$tmp/host.tar.gz" -C "$tmp"
install -m 755 "$tmp/codex-code-mode-host-x86_64-unknown-linux-musl" "$dir/codex-code-mode-host"
echo "installed $dir/codex-code-mode-host"
