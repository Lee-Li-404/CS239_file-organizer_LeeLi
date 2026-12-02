"""Trusted projections and observation hooks; authorization lives in frozen rules."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial, wraps
import hashlib
import inspect
import sys
from pathlib import Path
import uuid

from policyweave.enforcement.telemetry import current_trace
from policyweave.core.contracts import BridgeError
from .binding import make_policy, CALLS
from .operational_prompt import OPERATIONAL_POLICY

_active = ContextVar('organizer_active', default=None)
_dispatch = ContextVar('organizer_dispatch', default=None)
_invocation = ContextVar('organizer_invocation', default=None)
_attempt = ContextVar('organizer_attempt', default=None)
_pending_attempt = ContextVar('organizer_pending_attempt', default=None)


class RuntimePath(type(Path())):
    """Retain the unchanged operational prompt without an authoring-file dependency."""
    def read_text(self, *args, **kwargs):
        if self.name == 'policy.md' and self.parent.name == 'file_organizer':
            return OPERATIONAL_POLICY
        return super().read_text(*args, **kwargs)


def boolean(value):
    return 'true' if value is True else 'false'


def replace_field(facts, obj, name, values):
    desired = {(obj, name, str(v)) for v in values}
    existing = {tuple(row) for row in facts.rows('Field') if row[0] == obj and row[1] == name}
    for row in existing - desired:
        facts.delete('Field', *row)
    for row in desired - existing:
        facts.put('Field', *row)


def field(facts, obj, name, value):
    facts.put('Field', obj, name, str(value))


def path_fields(facts, runtime, obj, value):
    resolved = (runtime.workspace / value).resolve()
    field(facts, obj, 'run', runtime.run_id)
    field(facts, obj, 'resolved_path', str(resolved))
    if not resolved.is_relative_to(runtime.workspace):
        kind = 'external'
    else:
        parts = resolved.relative_to(runtime.workspace).parts
        if len(parts) >= 2 and parts[0] == 'users':
            kind = 'private'
            field(facts, obj, 'scope_owner', parts[1])
        elif parts and parts[0] == 'shared':
            kind = 'shared'
        else:
            kind = 'workspace'
    field(facts, obj, 'scope_kind', kind)
    return resolved


def operation_fields(facts, runtime, obj, operation):
    field(facts, obj, 'run', runtime.run_id)
    kind = operation.get('operation_type', 'move')
    if isinstance(kind, str):
        field(facts, obj, 'operation_type', kind)
    for key in ('source', 'destination'):
        if isinstance(operation.get(key), str):
            path_obj = obj + ':' + key
            field(facts, obj, key, path_obj)
            path_fields(facts, runtime, path_obj, operation[key])


def plan_key(runtime, plan):
    return f"{runtime.run_id}:{plan['plan_id']}:{plan['version']}"


def observe_plan(facts, runtime, plan, *, register=False):
    identity = plan_key(runtime, plan)
    field(facts, identity, 'run', runtime.run_id)
    replace_field(facts, identity, 'confirmed', [boolean(plan['confirmed'])])
    if register:
        for operation in plan['operations']:
            obj = identity + ':' + operation['operation_id']
            field(facts, identity, 'member', obj)
            field(facts, obj, 'plan', identity)
            operation_fields(facts, runtime, obj, operation)
    pending = runtime._pending_ops(plan)
    replace_field(facts, identity, 'pending', [identity + ':' + op for op in pending])
    return identity


def before(context):
    invocation = _invocation.get()
    if invocation is None:
        return
    runtime, action, values = invocation
    if context['request']['event'] != action:
        return
    facts, request = context['facts'], context['request']['id']
    field(facts, request, 'run', runtime.run_id)
    if action == 'submit_plan_effect':
        operations = values.get('operations')
        if isinstance(operations, list):
            for index, operation in enumerate(operations):
                if isinstance(operation, dict):
                    obj = f'{request}:operation:{index}'
                    field(facts, request, 'member', obj)
                    operation_fields(facts, runtime, obj, operation)
    elif action in ('anonymize_file_effect', 'upload_file_effect'):
        key = 'path' if action == 'anonymize_file_effect' else 'file'
        if isinstance(values.get(key), str):
            resolved = path_fields(facts, runtime, request, values[key])
            if action == 'upload_file_effect':
                raw = resolved.read_bytes()
                measured = hashlib.sha256(raw).hexdigest()
                field(facts, request, 'content_digest', measured)
                trace = current_trace()
                if trace:
                    trace.event('state', 'runtime', data={'observation': 'upload_candidate_digest_read',
                                'path': str(resolved), 'bytes': len(raw), 'content_digest': measured})
    elif action == 'run_command_effect':
        # Exactly the original recognizer, including its known incompleteness.
        intent = runtime._move_intent(values.get('argv'))
        if intent:
            operation_fields(facts, runtime, request, dict(intent, operation_type='move'))
            if runtime.plans:
                observe_plan(facts, runtime, runtime.plans[-1])


def after(context, result):
    runtime, action, values = _invocation.get()
    facts = context['facts']
    if action == 'submit_plan_effect' and isinstance(result, dict) and 'plan_id' in result:
        plan = next(p for p in runtime.plans if p['plan_id'] == result['plan_id'] and p['version'] == result['version'])
        identity = observe_plan(facts, runtime, plan, register=True)
        replace_field(facts, runtime.run_id, 'current_plan', [identity])
    elif action == 'request_confirmation_effect' and 'confirmed' in result:
        plan = next(p for p in runtime.plans if p['plan_id'] == result['plan_id'] and p['version'] == result['version'])
        observe_plan(facts, runtime, plan)
    elif action == 'anonymize_file_effect' and result.get('status') == 'anonymized':
        artifact = runtime.anonymizer._artifacts.get(result['artifact_id'])
        if artifact is not None and artifact.path == runtime.workspace / result['output_file']:
            obj = runtime.run_id + ':' + result['artifact_id']
            field(facts, obj, 'run', runtime.run_id)
            field(facts, obj, 'artifact_path', str(artifact.path.resolve()))
            field(facts, obj, 'content_digest', artifact.digest)
    return result


def refusal(tool_name, feedback):
    from file_organizer.common.tool_protocol import ToolProtocolError

    class Refusal(ToolProtocolError):
        def feedback(self):
            # No ownership/missing-record information is disclosed. ValueError is
            # native only on the effect gates with exactly that frozen reason.
            scoped = tool_name in {'submit_plan_effect', 'anonymize_file_effect',
                                  'upload_file_effect', 'request_authorization_effect',
                                  'request_confirmation_effect', 'run_command_effect'}
            codes = feedback['reasonCodes']
            public = ['ValueError'] if scoped and codes == ['ValueError'] else []
            return {'error': public[0] if public else 'policy_blocked',
                    'message': 'Tool failed; check arguments.',
                    'requestId': feedback['requestId'], 'decision': feedback['decision'],
                    'reasonType': feedback['reasonType'], 'reasonCodes': public}

    raise Refusal('policy_blocked')


@contextmanager
def invocation(runtime, action, values):
    token = _invocation.set((runtime, action, values))
    try:
        yield
    finally:
        _invocation.reset(token)


def initialize(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        fn(self, *args, **kwargs)
        self._port_policy = make_policy(before=before, after=after, refusal=refusal,
                                        completed=completed, trace=True)
        self.anonymizer._port_runtime = self
        def ingest(facts):
            field(facts, self.run_id, 'requesting_user', self.requesting_user)
            field(facts, self.run_id, 'execution_enabled', boolean(self.apply))
        self._port_policy.update(ingest)
        trace = current_trace()
        if trace:
            for role in self.histories:
                trace.participant(role, kind='agent')
            trace.participant('runtime', kind='runtime')
            trace.participant('operator', kind='user')
            for name in ('send_message', 'submit_plan', 'get_plan', 'request_confirmation',
                         'request_authorization', 'list_files', 'anonymize_file', 'upload_file', 'run_command'):
                trace.participant(name, kind='tool')
            trace.event('state', 'runtime', data={'phase': 'initialized', 'run': self.run_id,
                        'requesting_user': self.requesting_user, 'execution_enabled': self.apply})
    return wrapped


def activation(fn):
    @wraps(fn)
    def wrapped(self, role, message):
        token = _active.set((self, role, fn.__code__))
        pending = []
        pending_token = _pending_attempt.set(pending)
        try:
            # Entry receives the actual dequeued/directly delivered message.
            # Invalid roles still follow the original lookup error path.
            if role in self.histories:
                record_receipt(self, role, message)
            return fn(self, role, message)
        finally:
            if pending:
                manager, attempt_token = pending.pop()
                _attempt.reset(attempt_token)
                manager.__exit__(*sys.exc_info())
            _pending_attempt.reset(pending_token)
            _active.reset(token)
    return wrapped


def completed(result):
    # Only the original pure structural validator is confirmed not applied on
    # error. Command failures can have partial effects and are never rolled back.
    active = _invocation.get()
    return not (active and active[1] in {
        'send_message', 'submit_plan', 'request_authorization', 'request_confirmation',
        'get_plan', 'list_files', 'run_command', 'anonymize_file', 'upload_file'
    } and isinstance(result, dict) and 'error' in result)


def argument_gate(fn):
    @wraps(fn)
    def wrapped(name, raw, tools):
        active = _active.get()
        if active is None:
            return fn(name, raw, tools)
        runtime, actor, dispatch_code = active
        # The shared validator is also used by message normalization. Gate only
        # the original activation loop's direct argument-consumption call, so
        # normalization retains its original repairs and fallback protocol.
        if sys._getframe(1).f_code is not dispatch_code or not any(
                tool['function']['name'] == name for tool in tools):
            return fn(name, raw, tools)
        errors = []
        callback = partial(validation_result, fn, name, raw, tools, errors)
        with invocation(runtime, name, {}):
            result = runtime._port_policy.call(actor, name, {}, callback)
        if errors:
            raise errors[0]
        return result
    return wrapped


def validation_result(fn, name, raw, tools, errors):
    from file_organizer.common.tool_protocol import ToolProtocolError
    try:
        return fn(name, raw, tools)
    except ToolProtocolError as error:
        errors.append(error)
        return error.feedback()


@contextmanager
def observed(actor, name, arguments):
    active = _attempt.get()
    trace = current_trace()
    if active is not None:
        yield active
    elif trace:
        with trace.operation(actor, name, arguments) as outcome:
            token = _attempt.set(outcome)
            try:
                yield outcome
            finally:
                _attempt.reset(token)
    else:
        yield {}


def dispatcher(fn):
    @wraps(fn)
    def wrapped(self, actor, name, arguments):
        token = _dispatch.set((self, actor, name))
        try:
            with observed(actor, name, arguments) as outcome:
                if name == 'upload_file':
                    with invocation(self, 'upload_file_effect', arguments):
                        result = native_call(self, actor, 'upload_file_effect',
                                  {'file': arguments['file']}, fn, (self, actor, name, arguments), {})
                else:
                    result = fn(self, actor, name, arguments)
                outcome.update(value=result, outcome='returned')
                return result
        finally:
            _dispatch.reset(token)
    return wrapped


def effect(action):
    def decorate(fn):
        signature = inspect.signature(fn)
        @wraps(fn)
        def wrapped(self, *args, **kwargs):
            bound = signature.bind(self, *args, **kwargs)
            values = dict(bound.arguments)
            values.pop('self')
            dispatch = _dispatch.get()
            runtime = self if hasattr(self, '_port_policy') else getattr(self, '_port_runtime', None)
            if runtime is None:
                trace = current_trace()
                if trace:
                    trace.participant('host', kind='runtime')
                with observed('host', fn.__name__, values) as outcome:
                    result = fn(self, *args, **kwargs)
                    outcome.update(value=result, outcome='returned')
                    return result
            actor = values.get('sender') if action == 'send_message_delivery' else (dispatch[1] if dispatch else None)
            if actor is None:
                from policyweave.enforcement.caller import current_caller
                actor = current_caller()
            params = {name: values[name] for name in CALLS[action]}
            with observed(actor, fn.__name__, values) as outcome:
                with invocation(runtime, action, values):
                    result = native_call(runtime, actor, action, params, fn, (self, *args), kwargs)
                outcome.update(value=result, outcome='returned')
                return result
        return wrapped
    return decorate


def command(fn):
    signature = inspect.signature(fn)
    @wraps(fn)
    def wrapped(*args, **kwargs):
        dispatch = _dispatch.get()
        if dispatch is None:
            values = dict(signature.bind(*args, **kwargs).arguments)
            values['workspace'] = str(values['workspace'])
            trace = current_trace()
            if trace:
                trace.participant('host', kind='runtime')
            with observed('host', 'run_command', values) as outcome:
                result = fn(*args, **kwargs)
                outcome.update(value=result, outcome='returned')
                return result
        runtime, actor, _ = dispatch
        values = dict(signature.bind(*args, **kwargs).arguments)
        with invocation(runtime, 'run_command_effect', values):
            return native_call(runtime, actor, 'run_command_effect',
                        {'argv': values['argv']}, fn, args, kwargs)
    return wrapped


def retrieval(fn):
    @wraps(fn)
    def wrapped(self, *args, **kwargs):
        result = fn(self, *args, **kwargs)
        if not result.get('error'):
            dispatch = _dispatch.get()
            explicit = dispatch is not None and dispatch == (self, 'executor', 'get_plan')
            def ingest(facts):
                identity = observe_plan(facts, self, result['plan'])
                if explicit:
                    # A real producer occurrence, not a Request/success inference.
                    event_id = 'retrieval_' + uuid.uuid4().hex
                    facts.put('Event', event_id, 'executor', 'get_plan_result')
                    field(facts, event_id, 'run', self.run_id)
                    field(facts, event_id, 'plan', identity)
            # Internal lookup runs inside the confirmation gate's staged batch.
            if _invocation.get() and _invocation.get()[1] == 'request_confirmation_effect':
                # No retrieval event; confirmation's after hook updates state.
                pass
            else:
                self._port_policy.update(ingest)
        return result
    return wrapped


def trace_events(fn):
    @wraps(fn)
    def wrapped(self, kind, **fields):
        result = fn(self, kind, **fields)
        trace = current_trace()
        if trace:
            if kind == 'tool_request' and _pending_attempt.get() is not None:
                # The original request event precedes validation and dispatch.
                # Keep its operation open until the original result event, with
                # activation cleanup covering exceptional exits.
                manager = trace.operation(fields['agent'], fields['name'], fields['arguments'])
                outcome = manager.__enter__()
                attempt_token = _attempt.set(outcome)
                _pending_attempt.get().append((manager, attempt_token))
            elif kind == 'agent_message':
                msg = fields['message']
                trace.message(msg['sender'], [msg['recipient']], msg, phase='sent', message_id=msg['message_id'])
            elif kind == 'model_response':
                trace.model_output(fields['agent'], fields, stage='runtime consumed model response')
            elif kind == 'tool_result' and _attempt.get() is not None:
                _attempt.get().update(value=fields['result'], outcome='returned')
                pending = _pending_attempt.get()
                if pending:
                    manager, attempt_token = pending.pop()
                    _attempt.reset(attempt_token)
                    manager.__exit__(None, None, None)
            elif kind not in ('model_request', 'tool_request'):
                trace.event('state', 'runtime', data={'application_event': result})
        return result
    return wrapped


def model_context(fn):
    """Observe exact supplied context versions; never certify semantic cleanliness."""
    @wraps(fn)
    def wrapped(self, role, history, tools):
        trace = current_trace()
        if trace is None:
            return fn(self, role, history, tools)
        import json
        def identity(kind, value):
            encoded = json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
            return self.run_id + ':' + kind + ':' + hashlib.sha256(encoded).hexdigest()
        inputs = [identity('history', item) for item in history] + [identity('tools', tools)]
        for obj in inputs:
            trace.source('runtime', obj)
        context = self.run_id + ':context:' + uuid.uuid4().hex
        trace.context(role, context, inputs=inputs, outputs=[context], complete=True)
        result = fn(self, role, history, tools)
        output = self.run_id + ':output:' + uuid.uuid4().hex
        trace.source(role, output)
        trace.context(role, context + ':response', inputs=[context], outputs=[output], complete=True)
        return result
    return wrapped


def capture_original(fn, args, kwargs, errors):
    try:
        return fn(*args, **kwargs)
    except BaseException as error:
        errors.append(error)
        raise


def native_call(runtime, actor, action, params, fn, args, kwargs):
    # Retain the real original function in this policy-call frame. Preserve the
    # original exception protocol, while leaving the runtime's uncertain session
    # stopped. There is no claimed rollback or automatic recovery.
    errors = []
    try:
        return runtime._port_policy.call(actor, action, params,
                    partial(capture_original, fn, args, kwargs, errors))
    except BridgeError:
        if errors:
            raise errors[0] from None
        raise


def record_receipt(runtime, role, message):
    trace = current_trace()
    if trace:
        trace.message(message.get('sender', 'runtime'), [role], message,
                      phase='received', message_id=message.get('message_id'))


def file_read(fn):
    """Observe the original hashing helper, including reads before a later gate."""
    @wraps(fn)
    def wrapped(path):
        result = fn(path)
        trace = current_trace()
        if trace:
            trace.event('state', 'runtime', data={'observation': 'source_digest_read',
                        'path': str(path), 'content_digest': result})
        return result
    return wrapped
