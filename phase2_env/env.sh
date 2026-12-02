# Phase 2 environment for use INSIDE the PolicyWeave workbench container.
# Sourced automatically by `./phase2_env/workbench.sh shell`.
# Paths are container paths; /work/cs239 is this cs239 folder on the Mac.
export ORIGINAL_APP_DIR=/work/cs239/phase2_work/original-app
export PORTED_APP_DIR=/work/cs239/phase2_work/ported-app   # must be absent or empty before `policyweave port`
export CONNECTION_FILE=/work/cs239/phase2_env/connection.yaml
export POLICYWEAVE_DIR=/work/cs239/CS239-Phase2

# PolicyWeave venv (puts policyweave, souffle, claude and codex on PATH).
source "$POLICYWEAVE_DIR/.venv/bin/activate"
