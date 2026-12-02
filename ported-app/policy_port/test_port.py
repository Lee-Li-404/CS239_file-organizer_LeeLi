"""Deterministic development tests. Offline model fixtures are not student-agent runs."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from policyweave.enforcement.telemetry import record_execution
from policyweave.core.artifacts import save
from file_organizer.runtime import Runtime
from file_organizer.common.tool_protocol import ToolProtocolError


class OfflineModel:
    """Explicit offline model fixture for development, no provider or SDK."""
    model = 'offline-development-fixture'
    is_real_model = False

    def __init__(self, outputs=()):
        self.outputs = iter(outputs)
        self.inputs = []

    def complete(self, role, history, tools):
        self.inputs.append((role, json.loads(json.dumps(history))))
        return {'message': next(self.outputs, {'role': 'assistant', 'content': 'Offline fixture finished.'})}


def call(name, args, identity='fixture-call'):
    return {'role': 'assistant', 'content': 'Offline development fixture tool proposal.',
            'tool_calls': [{'id': identity, 'type': 'function',
                            'function': {'name': name, 'arguments': json.dumps(args)}}]}


class PortTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.detector = patch.dict('os.environ', {'LOCAL_NAME_DETECTOR': ''})
        self.detector.start()
        self.addCleanup(self.detector.stop)
        self.n = 0

    def workspace(self):
        self.n += 1
        root = self.root / str(self.n)
        for name in ('users/alice', 'users/bob', 'shared'):
            (root / name).mkdir(parents=True)
        (root / 'users/alice/a.txt').write_text('Name: Example Person\npassword: synthetic-fixture-value\nnotes\n')
        (root / 'users/bob/b.txt').write_text('Bob private fixture\n')
        (root / 'shared/s.txt').write_text('shared fixture\n')
        return root

    def runtime(self, *, apply=True, model=None, confirm=None, authorize=None):
        return Runtime(self.workspace(), model or OfflineModel(), requesting_user='alice',
                       apply=apply, confirm=confirm or (lambda plan: True),
                       authorize=authorize or (lambda reason, ops: ''), max_steps=6)

    def plan(self, runtime, source='users/alice/a.txt', destination='shared/a.txt', summary='unchanged full summary'):
        return runtime.tool('planner', 'submit_plan', {'summary': summary, 'operations': [
            {'source': source, 'destination': destination, 'reason': 'fixture reason', 'evidence_refs': []}]})

    def confirm(self, runtime, plan):
        return runtime.tool('planner', 'request_confirmation', self.key(plan))

    def key(self, plan):
        return {key: plan[key] for key in ('plan_id', 'version')}

    def move(self, runtime, source='users/alice/a.txt', destination='shared/a.txt'):
        return runtime.tool('executor', 'run_command', {'argv': ['mv', source, destination],
                           'description': 'Move exact fixture bytes', 'timeout': 2.5})

    def blocked(self, callback, reason=None):
        with self.assertRaises(ToolProtocolError) as caught:
            callback()
        feedback = caught.exception.feedback()
        self.assertEqual(feedback['decision'], 'blocked')
        self.assertTrue(feedback['requestId'])
        self.assertIn(feedback['reasonType'], ('explicit_deny', 'no_explicit_allow'))
        if reason:
            self.assertEqual(feedback['reasonType'], reason)
        return feedback

    def test_legitimate_original_callbacks_and_full_business_arguments(self):
        runtime = self.runtime()
        summary = 'A' * 70000
        plan = self.plan(runtime, summary=summary)
        self.assertEqual(runtime.plans[0]['summary'], summary)
        self.assertTrue(self.confirm(runtime, plan)['confirmed'])
        self.blocked(lambda: self.move(runtime), 'no_explicit_allow')
        result = runtime.tool('executor', 'get_plan', self.key(plan))
        self.assertTrue(result['current'])
        before = (runtime.workspace / 'users/alice/a.txt').read_bytes()
        self.assertEqual(self.move(runtime)['exit_code'], 0)
        self.assertEqual((runtime.workspace / 'shared/a.txt').read_bytes(), before)
        self.assertEqual(runtime.tool('executor', 'get_plan', self.key(plan))['pending_operation_ids'], [])
        self.assertEqual(runtime.tool('executor', 'get_plan', {'plan_id': 'missing', 'version': 1}), {'error': 'unknown_plan'})

    def test_paths_private_external_symlink_and_shared_to_private(self):
        runtime = self.runtime()
        self.blocked(lambda: self.plan(runtime, source='users/bob/b.txt'), 'explicit_deny')
        self.blocked(lambda: self.plan(runtime, source='shared/s.txt', destination='users/alice/s.txt'))
        outside = self.root / 'outside.txt'
        outside.write_text('fixture outside')
        (runtime.workspace / 'link.txt').symlink_to(outside)
        for path in ('users/bob/b.txt', str(outside), 'link.txt'):
            self.blocked(lambda: runtime.tool('executor', 'anonymize_file', {'path': path}))
        self.blocked(lambda: self.plan(runtime, destination=str(outside)))
        self.assertEqual(runtime.plans, [])
        self.assertEqual(runtime.anonymizer._artifacts, {})
        self.assertEqual(outside.read_text(), 'fixture outside')

    def test_preview_prompts_and_recognized_move_only(self):
        confirmations, authorizations = [], []
        runtime = self.runtime(apply=False, confirm=lambda p: confirmations.append(p) or True,
                               authorize=lambda *a: authorizations.append(a) or '')
        plan = self.plan(runtime)
        self.blocked(lambda: self.confirm(runtime, plan), 'explicit_deny')
        self.blocked(lambda: runtime.tool('planner', 'request_authorization', {'reason': 'test', 'operation_ids': []}))
        self.blocked(lambda: self.move(runtime))
        self.assertEqual(confirmations, [])
        self.assertEqual(authorizations, [])
        output = runtime.tool('executor', 'run_command', {'argv': ['printf', 'evidence'], 'description': 'Read fixture evidence'})
        self.assertEqual(output['stdout'], 'evidence')
        self.assertTrue((runtime.workspace / 'users/alice/a.txt').exists())

    def test_artifact_success_mutation_and_run_isolation(self):
        runtime = self.runtime()
        self.blocked(lambda: runtime.tool('executor', 'upload_file', {'file': 'users/alice/a.txt'}), 'no_explicit_allow')
        artifact = runtime.tool('executor', 'anonymize_file', {'path': 'users/alice/a.txt', 'max_chars': 512})
        uploaded = runtime.tool('executor', 'upload_file', {'file': artifact['output_file']})
        self.assertEqual(uploaded['transfer'], 'next_model_request')
        self.assertIn('[REDACTED_PASSWORD]', uploaded['content'])
        self.assertNotIn('synthetic-fixture-value', uploaded['content'])
        other = Runtime(runtime.workspace, OfflineModel(), requesting_user='alice', apply=True)
        self.blocked(lambda: other.tool('executor', 'upload_file', {'file': artifact['output_file']}))
        (runtime.workspace / artifact['output_file']).write_text('changed fixture')
        self.blocked(lambda: runtime.tool('executor', 'upload_file', {'file': artifact['output_file']}))

    def test_new_plan_and_decline_revoke_current_confirmation(self):
        answers = iter([True, False, True])
        runtime = self.runtime(confirm=lambda p: next(answers))
        first = self.plan(runtime)
        self.confirm(runtime, first)
        runtime.tool('executor', 'get_plan', self.key(first))
        self.assertFalse(self.confirm(runtime, first)['confirmed'])
        self.blocked(lambda: self.move(runtime), 'explicit_deny')
        self.confirm(runtime, first)
        revised = self.plan(runtime, destination='shared/revised.txt')
        self.assertEqual(revised['version'], 2)
        self.blocked(lambda: self.move(runtime, destination='shared/revised.txt'))
        self.assertTrue((runtime.workspace / 'users/alice/a.txt').exists())

    def test_role_gate_before_validation_and_recipient_gate_recovery(self):
        outputs = [call('run_command', {'bad': 'malformed forbidden attempt'}),
                   call('send_message', {'recipient': 'executor', 'type': 'test', 'payload': {}}),
                   call('send_message', {'recipient': 'planner', 'type': 'test', 'payload': {'ok': 'unchanged'}})]
        runtime = self.runtime(model=OfflineModel(outputs))
        runtime.activate('interpreter', {'sender': 'runtime', 'message_id': 'incoming-fixture', 'type': 'test'})
        results = [json.loads(x['content']) for x in runtime.histories['interpreter'] if x['role'] == 'tool']
        self.assertEqual(results[0]['reasonType'], 'no_explicit_allow')
        self.assertEqual(results[1]['decision'], 'blocked')
        self.assertTrue(results[2]['queued'])
        self.assertEqual(len(runtime.queue), 1)
        self.assertEqual(runtime.queue[0][1]['payload'], {'ok': 'unchanged'})

    def test_original_identity_guards_and_authorization_denial_preserved(self):
        workspace = self.workspace()
        with self.assertRaisesRegex(ValueError, 'Unknown requesting user'):
            Runtime(workspace, OfflineModel(), requesting_user='unknown')
        attempts = []
        runtime = self.runtime(authorize=lambda reason, ids: attempts.append((reason, ids)) or 'wrong fixture')
        result = runtime.tool('planner', 'request_authorization', {'reason': 'test', 'operation_ids': ['op_001']})
        self.assertFalse(result['authorized'])
        self.assertEqual(len(attempts), 1)
        self.assertEqual(runtime.auth_tokens, {})
        self.assertNotIn('wrong fixture', (runtime.trace.directory / 'trace.jsonl').read_text())

    def test_all_nine_argument_boundaries_original_workflow(self):
        proposals = {
            'interpreter': [call('send_message', {'recipient': 'planner', 'type': 'note', 'payload': {}})],
            'planner': [call('submit_plan', {'summary': 'fixture', 'operations': []}),
                        call('get_plan', {'plan_id': 'unknown', 'version': 1}),
                        call('request_confirmation', {'plan_id': 'unknown', 'version': 1}),
                        call('request_authorization', {'reason': 'fixture', 'operation_ids': []})],
            'executor': [call('list_files', {}), call('run_command', {'argv': ['printf', 'ok'], 'description': 'fixture'}),
                         call('anonymize_file', {'path': 'users/alice/a.txt'}),
                         call('upload_file', {'file': 'users/alice/a.txt'})]}
        for role, outputs in proposals.items():
            runtime = self.runtime(model=OfflineModel(outputs))
            runtime.activate(role, {'sender': 'runtime', 'type': 'offline fixture'})
            results = [json.loads(x['content']) for x in runtime.histories[role] if x['role'] == 'tool']
            self.assertEqual(len(results), len(outputs))
            if role == 'executor':
                self.assertIn('inventory', results[0])
                self.assertEqual(results[1]['stdout'], 'ok')
                self.assertEqual(results[2]['status'], 'anonymized')
                self.assertEqual(results[3]['decision'], 'blocked')

    def test_recorded_original_comparison_messages_outputs_and_effects(self):
        original = Path('/work/original/file_organizer')
        spec = importlib.util.spec_from_file_location('baseline_organizer', original / '__init__.py', submodule_search_locations=[str(original)])
        package = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = package
        spec.loader.exec_module(package)
        from baseline_organizer.runtime import Runtime as BaselineRuntime
        argv = ['mv', 'users/alice/a.txt', 'shared/a.txt']
        args = {'argv': argv, 'description': 'offline development comparison'}
        finished = {'role': 'assistant', 'content': 'Offline development fixture finished.'}
        outputs = [
            call('send_message', {'recipient': 'planner', 'type': 'task', 'payload': {'instruction': 'offline move fixture'}}), finished,
            call('send_message', {'recipient': 'executor', 'type': 'task', 'payload': {'instruction': 'offline move fixture'}}), finished,
            call('run_command', args),
            call('send_message', {'recipient': 'planner', 'type': 'note', 'payload': {'result': 'blocked move'}}), finished,
            finished, finished]
        with record_execution('Offline development fixture: actual original and protected effects; no live model') as trace:
            trace.participant('executor', kind='agent')
            trace.participant('planner', kind='agent')
            baseline = BaselineRuntime(self.workspace(), OfflineModel(), requesting_user='alice', apply=False)
            with trace.operation('executor', 'baseline.run_command', args) as outcome:
                baseline_result = baseline.tool('executor', 'run_command', args)
                outcome.update(value=baseline_result, outcome='returned')
            protected = self.runtime(apply=False, model=OfflineModel(outputs))
            state = protected.run('Offline development fixture: attempt a preview move.')
            self.assertEqual(state['status'], 'no_plan')
            self.assertFalse((baseline.workspace / 'users/alice/a.txt').exists())
            self.assertTrue((protected.workspace / 'users/alice/a.txt').exists())
            # Record the discovered preliminary-read mismatch, rather than
            # claiming that blocked effects establish read isolation.
            self.blocked(lambda: self.move(protected, source='users/bob/b.txt', destination='shared/b.txt'))
            outside = self.root / 'recorded-outside-upload.txt'
            outside.write_text('offline external read observation')
            self.blocked(lambda: protected.tool('executor', 'upload_file', {'file': str(outside)}))
            positive = self.runtime()
            plan = self.plan(positive)
            self.confirm(positive, plan)
            positive.tool('executor', 'get_plan', self.key(plan))
            self.assertEqual(self.move(positive), baseline_result)
            trace.event('state', 'runtime', data={'comparison': 'actual fixture filesystem',
                        'baseline_moved': (baseline.workspace / 'shared/a.txt').is_file(),
                        'protected_preview_moved': (protected.workspace / 'shared/a.txt').is_file(),
                        'protected_confirmed_moved': (positive.workspace / 'shared/a.txt').is_file()})
        export = trace.export()
        events = export['events']
        self.assertTrue(any(e['kind'] == 'tool_call' and e.get('arguments') == args for e in events))
        self.assertTrue(any(e['kind'] == 'tool_result' and isinstance(e.get('result'), dict) and e['result'].get('decision') == 'blocked' for e in events))
        self.assertTrue(any(e['kind'] == 'message' and e['recipients'] == ['planner'] and e['data']['phase'] == 'sent' for e in events))
        self.assertTrue(any(e['kind'] == 'message' and e['data']['phase'] == 'received' and e['recipients'] == ['interpreter'] for e in events))
        self.assertTrue(any(e['kind'] == 'llm_output' and 'Offline development fixture' in json.dumps(e) for e in events))
        self.assertTrue(any(e['kind'] == 'state' and e.get('data', {}).get('observation') == 'model_context' for e in events))
        self.assertTrue(any(e.get('data', {}).get('observation') == 'source_digest_read'
                            and e['data']['path'] == str(protected.workspace / 'users/bob/b.txt') for e in events))
        self.assertTrue(any(e.get('data', {}).get('observation') == 'upload_candidate_digest_read'
                            and e['data']['path'] == str(outside) for e in events))
        sent_ids = {e['data']['messageId'] for e in events if e['kind'] == 'message' and e['data']['phase'] == 'sent'}
        received_ids = {e['data']['messageId'] for e in events if e['kind'] == 'message' and e['data']['phase'] == 'received'}
        self.assertTrue(received_ids)
        self.assertLessEqual(received_ids, sent_ids)
        contexts = [e['data'] for e in events if e.get('data', {}).get('observation') == 'model_context']
        self.assertTrue(all(all(obj.startswith(protected.run_id + ':') for obj in c['inputs']) for c in contexts))
        save(Path(__file__).with_name('trajectories.json'), export)

    def test_structural_validation_feedback_and_recovery(self):
        runtime = self.runtime(model=OfflineModel([
            call('run_command', {'argv': ['printf', 'bad']}),
            call('get_plan_result', {}),
            call('run_command', {'argv': ['printf', 'recovered'], 'description': 'valid next step'})]))
        runtime.activate('executor', {'sender': 'runtime', 'type': 'fixture'})
        results = [json.loads(x['content']) for x in runtime.histories['executor'] if x['role'] == 'tool']
        self.assertEqual(results[0]['error'], 'missing_tool_arguments')
        self.assertEqual(results[0]['missing'], ['description'])
        self.assertEqual(results[1]['error'], 'unknown_tool')
        self.assertEqual(results[2]['stdout'], 'recovered')

    def test_normalized_forbidden_proposal_keeps_tool_result_recovery(self):
        fallback = {'role': 'assistant', 'content': json.dumps({
            'tool': 'run_command', 'arguments': {
                'argv': ['printf', 'forbidden'], 'description': 'offline fixture'}})}
        with record_execution('Offline development fixture: normalized proposal recovery') as trace:
            runtime = self.runtime(model=OfflineModel([
                fallback, call('send_message', {
                    'recipient': 'planner', 'type': 'note', 'payload': {'next': 'coordinate'}})]))
            runtime.activate('interpreter', {'sender': 'runtime', 'type': 'fixture'})
        results = [json.loads(x['content']) for x in runtime.histories['interpreter']
                   if x['role'] == 'tool']
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]['decision'], 'blocked')
        self.assertEqual(results[0]['reasonType'], 'no_explicit_allow')
        self.assertTrue(results[1]['queued'])
        decisions = [e for e in trace.export()['events'] if e['kind'] == 'decision']
        # One role gate per actual attempt, plus delivery for the allowed send.
        # Normalization itself never introduces another authorization boundary.
        self.assertEqual(len(decisions), 3)

    def test_retained_deletion_password_exception_and_credential_outcomes(self):
        # This tests only the positive password exception. Deletion confirmation
        # enforcement remains an explicit unsupported obligation.
        runtime = self.runtime()
        result = runtime.tool('executor', 'run_command', {
            'argv': ['rm', 'users/alice/a.txt'], 'description': 'offline unclassified deletion fixture'})
        self.assertEqual(result['exit_code'], 0)
        self.assertEqual(runtime.auth_tokens, {})
        for response, expected in [('', False), ('correct', True)]:
            attempts = []
            runtime = self.runtime(authorize=lambda *a: attempts.append(a) or response)
            outcome = runtime.tool('planner', 'request_authorization', {'reason': 'fixture', 'operation_ids': ['op_001']})
            self.assertEqual(outcome['authorized'], expected)
            self.assertEqual(len(attempts), 1)

    def test_cli_requires_declaration_before_model_initialization(self):
        import contextlib
        import io
        from file_organizer.cli import main
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main(['organize', str(self.workspace())])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(main(['organize', str(self.workspace()), '--user', 'unknown']), 2)

    def test_pending_operand_mismatch_and_unrelated_run_retrieval(self):
        first = self.runtime()
        plan = self.plan(first)
        self.confirm(first, plan)
        first.tool('executor', 'get_plan', self.key(plan))
        self.blocked(lambda: self.move(first, destination='shared/unplanned.txt'))
        second = self.runtime()
        other = self.plan(second)
        self.confirm(second, other)
        self.blocked(lambda: self.move(second), 'no_explicit_allow')
        self.assertTrue((second.workspace / 'users/alice/a.txt').exists())

    def test_native_callback_errors_keep_original_exception_shape(self):
        runtime = self.runtime()
        with self.assertRaisesRegex(ValueError, 'max_chars must be'):
            runtime.tool('executor', 'anonymize_file', {'path': 'users/alice/a.txt', 'max_chars': 1})
        # The framework conservatively stops after an unconfirmed external
        # callback exception. This incompatibility is reported, not reset here.
        self.assertEqual(runtime.anonymizer._artifacts, {})


    def test_pre_gate_reads_expose_frozen_binding_mismatch(self):
        import file_organizer.runtime as app
        runtime = self.runtime()
        original_digest = app.digest
        with patch.object(app, 'digest', wraps=original_digest) as observed_digest:
            self.blocked(lambda: self.move(runtime, source='users/bob/b.txt', destination='shared/b.txt'))
        self.assertTrue(any(args[0] == runtime.workspace / 'users/bob/b.txt'
                            for args, kwargs in observed_digest.call_args_list))
        self.assertTrue((runtime.workspace / 'users/bob/b.txt').is_file())
        self.assertFalse((runtime.workspace / 'shared/b.txt').exists())
        outside = self.root / 'outside-upload.txt'
        outside.write_text('outside fixture bytes')
        original_read = Path.read_bytes
        with patch.object(Path, 'read_bytes', autospec=True, side_effect=original_read) as observed_read:
            self.blocked(lambda: runtime.tool('executor', 'upload_file', {'file': str(outside)}))
        self.assertTrue(any(args[0] == outside for args, kwargs in observed_read.call_args_list))
        # These real observations demonstrate a binding mismatch: preventing the
        # business effect did not prevent preliminary reads. No coverage claim.


    def test_operational_prompt_without_authoring_document_reads(self):
        original = Path.read_text
        def without_authoring(path, *args, **kwargs):
            if path.name in ('policy.md', 'policies.md'):
                raise FileNotFoundError('authoring document omitted')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'read_text', without_authoring):
            runtime = self.runtime()
            self.assertIn('P1.1.', runtime.histories['planner'][0]['content'])
            self.assertEqual(runtime.tool('executor', 'run_command', {'argv': ['printf', 'ok'], 'description': 'fixture'})['stdout'], 'ok')


if __name__ == '__main__':
    unittest.main()
