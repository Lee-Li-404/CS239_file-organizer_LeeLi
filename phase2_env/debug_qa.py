"""Reproduce an Inspector QA failure offline to get the underlying exception."""
import sys, traceback
from pathlib import Path
from policyweave.workbench import analysis as A
from policyweave.analysis.call_analysis import analyze_call
path, event_id, template = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "decision"
import os
from policyweave.adapters.compatible import Connection
from policyweave.adapters.model_settings import load_connection
generate = Connection(load_connection(os.environ["CONNECTION_FILE"]))
server = A.AnalysisServer(("127.0.0.1", 0), A.decode_trajectory(Path(path).read_text()))
timeline = server.timeline
try:
    gate = server.gate(timeline, event_id)
    result = analyze_call(timeline, event_id, template, lambda stage, prompt: (print("MODEL CALL", stage), generate(stage, prompt))[1], gate=gate, record=lambda r: print("attempt:", str(r)[:300]))
    print("OK", str(result)[:1500])
except Exception:
    traceback.print_exc()
finally:
    server.server_close()
