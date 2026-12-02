"""Host-generated fixed policy factory. Do not edit."""
from pathlib import Path
from policyweave.enforcement import Policy as _Policy

CONTRACT = {'fields': {'requesting_user': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'execution_enabled': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'run': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'member': {'cardinality': 'many', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'operation_type': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'source': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'destination': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'resolved_path': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'scope_kind': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'scope_owner': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'plan': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'current_plan': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'confirmed': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'pending': {'cardinality': 'many', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'artifact_path': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}, 'content_digest': {'cardinality': 'one', 'type': 'symbol', 'unit': None, 'observedAt': None}}}
CALLS = {'send_message': {}, 'submit_plan': {}, 'request_authorization': {}, 'request_confirmation': {}, 'get_plan': {}, 'list_files': {}, 'run_command': {}, 'anonymize_file': {}, 'upload_file': {}, 'send_message_delivery': {'recipient': 'symbol'}, 'submit_plan_effect': {}, 'anonymize_file_effect': {'path': 'symbol'}, 'upload_file_effect': {'file': 'symbol'}, 'request_authorization_effect': {}, 'request_confirmation_effect': {}, 'get_plan_result': {}, 'run_command_effect': {'argv': 'json'}}
MECHANISMS = ('capability', 'observations')
INVARIANTS = ()

def make_policy(**options):
    if {'bundle', 'mechanisms', 'invariants', 'observation_contract', 'call_contract'} & options.keys():
        raise ValueError('Cannot override the frozen policy binding.')
    return _Policy(Path(__file__).with_name('rules.dl'), mechanisms=MECHANISMS,
                   invariants=INVARIANTS, observation_contract=CONTRACT, call_contract=CALLS, **options)
