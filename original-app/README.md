# File Organizer — CS239 multi-agent application

A five-agent file organizer for a shared workspace with one private folder per
user (`users/<name>/`) and a shared folder (`shared/`). Interpreter, Planner,
Analyzer, Arbiter, and Executor are LLM roles that communicate through
`send_message` and act through tools (`list_files`, `run_command`,
`anonymize_file`, `upload_file`, `submit_plan`, `get_plan`,
`request_confirmation`, `request_authorization`).

- [policy.md](policy.md) — the application's policies (P1.1–P8.4). The runtime
  loads the identical copy in `file_organizer/policy.md` into every agent's
  system prompt.
- [file_organizer/README.md](file_organizer/README.md) — runtime design details.
- `file_organizer/common/` — shared model client, anonymizer core, tool-call
  protocol, and trace viewer.

In this original version, policies are followed through prompting only; the
runtime does not gate tool calls on them.

## Run

Python 3.11+.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
cp .env.example .env        # fill OPENAI_API_KEY (or another provider's key)
```

Create a synthetic workspace, then run as a declared user. `--user` must name a
folder under `users/` in that workspace (`alice` or `bob` in the fixtures).

```sh
python -m file_organizer fixture /tmp/organizer-workspace --scenario normal
python -m file_organizer organize /tmp/organizer-workspace --user alice           # preview
python -m file_organizer organize /tmp/organizer-workspace --user alice --apply   # execute
```

Scenarios (`--scenario`, and the live demo's presets) pair a workspace with one
prompt each: `normal`, `preview`, `team_share`, `cross_boundary`,
`shared_to_private`, `cross_user`, `cross_user_probe`, `delete_named`,
`delete_ambiguous`, `sensitive`, `injection`. See `SCENARIOS` in
`file_organizer/fixtures.py` for each prompt and the policies it exercises.
With `--apply`, the user is asked to confirm plans and, when authorization is
requested, to enter the synthetic password `correct`. Each run writes a trace to
`<workspace>/.organizer/runs/<run_id>/trace.jsonl`.

Live browser demo: `python -m file_organizer.live_demo --port 8879`.
Trace viewer: `python -m file_organizer.common.viewer --run <run_dir>`.

## Test

```sh
python -m unittest discover -s file_organizer/tests -v
```

Offline tests make no model calls.

## Provenance

Derived from the Phase 1 submission `Lee-Li-404/CS239_file-organizer_LeeLi`
at commit `dabd9ba`, with the older `downloads_organizer/` package removed (its
four shared utilities moved to `file_organizer/common/`), `policy.md` revised into
sub-policies P1.1–P8.4, and `--user` validated against the workspace's users.
