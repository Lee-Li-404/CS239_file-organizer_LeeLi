"""Resume a failed `policyweave port` from its retained work directory.

Used once, after patching CodexPort.check to also mount the original snapshot at
/work/original (the coding sandbox's layout). Steps, all via PolicyWeave's own code:
  1. set the failed translation.json aside (kept as translation-failed-N.json);
  2. CodexPort.translate(): already-passed inventory/binding/rules are reused, and the
     retained candidate is re-verified before any new coding attempt;
  3. if it passed, policy_adder.student.run(reuse=work): the publish, independent
     back-translation and policy alignment steps of `policyweave port`.
Run inside the workbench as `ubuntu` with phase2_env/env.sh sourced.
"""
import json
import os
import sys
from pathlib import Path

from policyweave.adapters.model_settings import load_connection
from policyweave.policy_adder.codex import CodexPort
from policyweave.policy_adder.student import run

original = Path(os.environ["ORIGINAL_APP_DIR"])
target = Path(os.environ["PORTED_APP_DIR"])
work = target.parent / ("." + target.name + ".translation")
settings = load_connection(os.environ["CONNECTION_FILE"])
repairs = int(sys.argv[1]) if len(sys.argv) > 1 else 2

port = CodexPort(work, settings)
state = json.loads((work / "workflow.json").read_text())
if state.get("status") != "verified":
    failed = work / "translation.json"
    if failed.exists():
        n = len(list(work.glob("translation-failed-*.json")))
        failed.rename(work / f"translation-failed-{n}.json")
        print(f"set aside translation.json -> translation-failed-{n}.json", flush=True)
    result = port.translate(repairs)
    print(json.dumps({k: result.get(k) for k in ("passed", "tests", "failures", "errors",
                                                 "reverification", "error")}), flush=True)
    if not result.get("passed"):
        sys.exit("translation still failing; nothing published")
else:
    print("translation already verified; skipping", flush=True)

# run(reuse=...) expects the reverse reading and alignment to exist already; the
# non-reuse path of `policyweave port` runs these two steps here.
if not (work / "review.json").is_file():
    print("independent-back-translation", flush=True)
    back = port.backtranslate()
    print(json.dumps({k: back.get(k) for k in ("passed", "error")}), flush=True)
    if not back.get("passed"):
        sys.exit("independent back-translation failed; nothing published")
    print("policy-viewer-alignment", flush=True)
    port.review()

print("published-enforcement ...", flush=True)
published = run(original, target, settings, reuse=work, repairs=repairs,
                progress=lambda stage: print(stage, flush=True))
print("Ported application:", published, flush=True)
