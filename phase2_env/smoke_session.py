"""Pre-flight check: run one tiny real PolicyWeave coding session in its sandbox.

Uses PolicyWeave's own CodexPort.session (same sandbox, mounts, limits, model relay
and coding CLI as the port's rule/instrumentation stages). Writes only under the
temporary directory given as argv[1]. Run inside the workbench as the ubuntu user.
"""
import json
import os
import sys
from pathlib import Path

from policyweave.adapters.model_settings import load_connection
from policyweave.policy_adder.codex import CodexPort

work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
(work / "candidate").mkdir()
(work / "candidate" / "README.txt").write_text("smoke test workspace\n")

port = CodexPort(work / "port", load_connection(os.environ["CONNECTION_FILE"]))
(work / "port").mkdir()
print("coder:", port.coder.name, "| model:", port.settings["modelId"], "| uid:", os.getuid(), flush=True)

prompt = ("Create the file /work/candidate/hello.txt containing exactly the text OK "
          "followed by a newline. Then run: python -c \"import sys; print(sys.version)\" "
          "and stop. Do nothing else.")
code = port.session(work, prompt, "smoke")
hello = work / "candidate" / "hello.txt"
print("exit code:", code)
print("hello.txt:", repr(hello.read_text()) if hello.exists() else "MISSING")
stderr = (work / "smoke.stderr").read_text()
print("stderr tail:", stderr[-600:] if stderr.strip() else "(empty)")
usage = [json.loads(l) for l in (work / "smoke.jsonl").read_text().splitlines() if l.strip()]
print("events:", len(usage), "| last:", json.dumps(usage[-1])[:300] if usage else "none")
