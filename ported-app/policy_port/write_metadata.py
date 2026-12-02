"""Development metadata generation; never imported by the application."""
from pathlib import Path
import hashlib
import json

ROOT = Path('/work')
OUT = ROOT / 'candidate/policy_port'
plan = json.loads((ROOT / 'binding-plan.json').read_text())
inventory = json.loads((ROOT / 'inventory.json').read_text())
source = json.loads((ROOT / 'source.json').read_text())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def host_hash(path):
    return hashlib.sha256(json.dumps(path.read_text(), ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

tests = {
    'send_message': ['test_all_nine_argument_boundaries_original_workflow', 'test_role_gate_before_validation_and_recipient_gate_recovery', 'test_normalized_forbidden_proposal_keeps_tool_result_recovery'],
    'send_message_delivery': ['test_role_gate_before_validation_and_recipient_gate_recovery', 'test_recorded_original_comparison_messages_outputs_and_effects'],
    'submit_plan_effect': ['test_legitimate_original_callbacks_and_full_business_arguments', 'test_paths_private_external_symlink_and_shared_to_private'],
    'anonymize_file_effect': ['test_artifact_success_mutation_and_run_isolation', 'test_paths_private_external_symlink_and_shared_to_private'],
    'upload_file_effect': ['test_artifact_success_mutation_and_run_isolation'],
    'request_authorization_effect': ['test_preview_prompts_and_recognized_move_only', 'test_original_identity_guards_and_authorization_denial_preserved', 'test_retained_deletion_password_exception_and_credential_outcomes'],
    'request_confirmation_effect': ['test_legitimate_original_callbacks_and_full_business_arguments', 'test_new_plan_and_decline_revoke_current_confirmation', 'test_preview_prompts_and_recognized_move_only'],
    'get_plan_result': ['test_legitimate_original_callbacks_and_full_business_arguments', 'test_pending_operand_mismatch_and_unrelated_run_retrieval'],
    'run_command_effect': ['test_legitimate_original_callbacks_and_full_business_arguments', 'test_preview_prompts_and_recognized_move_only', 'test_pending_operand_mismatch_and_unrelated_run_retrieval', 'test_recorded_original_comparison_messages_outputs_and_effects'],
}
for action in plan['callContract']:
    tests.setdefault(action, ['test_all_nine_argument_boundaries_original_workflow'])
retained_tests = {
    'P2_ticks_1_declaration': ['test_cli_requires_declaration_before_model_initialization'],
    'P2_ticks_1_existing_fixed': ['test_original_identity_guards_and_authorization_denial_preserved'],
    'P4_ticks_2_attempt': ['test_original_identity_guards_and_authorization_denial_preserved', 'test_retained_deletion_password_exception_and_credential_outcomes'],
    'P5_ticks_1_password_exception': ['test_retained_deletion_password_exception_and_credential_outcomes'],
    'P4_ticks_3_secret': ['test_original_identity_guards_and_authorization_denial_preserved'],
}
requirements = []
for requirement in plan['requirements']:
    evidence = sorted({test for action in requirement['calls'] for test in tests[action]} | set(retained_tests.get(requirement['id'], [])))
    requirements.append({**requirement,
        'implementation': 'unimplemented: frozen gap' if requirement['disposition'] == 'unsupported' else ('supported portion instrumented; other obligations remain gaps' if requirement['disposition'] == 'partial' else 'planned scope implemented or retained'),
        'developmentTests': evidence,
        'coverageCaveat': 'Tests exercise selected paths only; planned supported labels are not proof of exhaustive enforcement or semantic equivalence.'})

modified = [str(p.relative_to(ROOT / 'original')) for p in (ROOT / 'original').rglob('*') if p.is_file() and (ROOT / 'candidate' / p.relative_to(ROOT / 'original')).exists() and p.read_bytes() != (ROOT / 'candidate' / p.relative_to(ROOT / 'original')).read_bytes()]
observed = {
    'tool_dispatch': 'dispatcher wraps original Runtime.tool and retains raw business arguments/results; inline upload gate calls the unchanged dispatcher.',
    'tool_argument_consumption': 'Runtime.activate body is unchanged; its imported decorator binds activation context and the actual original activation code identity. Decorated Trace.event opens an operation at the original tool_request before validation and closes it at tool_result. Imported argument_gate decorator on common/tool_protocol.arguments_for gates only the direct call from that original activation code, with no policy parameters; normalize_message validation is unchanged and ungated. Pure protocol failures are confirmed not applied.',
    'send_message': 'Original send callback is gated. Trace.event observes its actual agent_message after persistence, with exact generated message_id and body.',
    'message_receipt': 'Imported activation decorator records the actual message delivered as the activate argument for an existing role, independently of send. This observes delivery to activation before the unchanged history append, not a separate queue acknowledgment.',
    'submit_plan': 'Imported decorator gates before original source hashing, enumerates supplied operation operands, stages registered plan observations after actual append.',
    'get_plan': 'Imported producer decorator executes original callback; only explicit successful Executor get_plan dispatch emits retained retrieval Event. Internal confirmation lookups do not.',
    'request_confirmation': 'Imported decorator gates preview mode; after hook publishes actual stored confirmed status including revocation. Original confirm callback and exact plan unchanged.',
    'request_authorization': 'Imported decorator gates preview. Original service calls authorize once; only returned authorization outcome reaches telemetry. Never intercept credential return values.',
    'list_files_callback': 'Runtime dispatcher records original unfiltered inventory result. No ownership filtering or inventory admission beyond the activation role gate.',
    'anonymize_file': 'Imported decorator on inherited original method gates run-owned input paths; after hook observes only the actual returned registry artifact. Standalone host helpers are observed but ungated.',
    'anonymizer_path_resolution': 'Resulting path and scope are measured by the gate before original inherited anonymization. Standalone resolution/helper paths have no independent gate or observer.',
    'upload_file_inline': 'Dynamic Runtime.tool decorator gates the unchanged inline branch, measuring actual resolved path and byte digest; original size and UTF-8 guards remain.',
    'run_command': 'Imported decorator invokes actual original tools.run_command. Native effect checks apply only with run dispatcher context and exact original _move_intent recognition. Direct host calls are observed but ungated.',
    'initial_context_assembly': 'Original initializer retained; post-init observes accepted user/mode. Imported RuntimePath serves exact retained operational prompt text independently of authoring documents.',
    'activation_context_and_output': 'model_context records actual supplied history item versions and tool schemas. Trace.event records actual consumed visible model_response.',
    'model_completion_worker': 'Observer surrounds _complete on consuming thread. Consumed responses captured, worker/provider internals and unconsumed post-cancellation output are missing.',
    'initial_instruction_and_queue_execution': 'Original run loop unchanged. Decorated send/activate and Trace.event record kickoff, actual receipts, run_finished/run_failed and bookkeeping observations.',
    'trace_persistence': 'Imported file_read decorator additionally observes actual original digest reads, including preliminary recognition. Upload candidate digest reads emit actual state observations. Imported Trace.event observer runs only after original append; records confirmed application events. Does not replace application persistence or serialize framework events.',
}
missing_channels = [
    'CLI stdout/stderr, progress=print, confirmation display and interactive credential prompt text have no separate telemetry delivery hook. Their underlying tool arguments/outcomes are observed, never credential values.',
    'LiveDemo thread startup does not propagate record_execution from an HTTP handler. A recorder must surround runtime initialization/execution in that worker. No harness or cross-thread propagation was installed.',
    'LiveDemo.ask/respond/snapshot, history replay, LiveHandler.reply and ViewerHandler.do_GET remain unchanged unsupported-only boundaries, without complete telemetry or disclosure gates.',
    'Optional local name detector subprocess raw input/results and child-internal effects are not separately observed. Original command stdout/stderr/exit/timed_out and move filesystem bookkeeping are observed, not arbitrary child effects.',
    'SDK retries, provider internals, hidden reasoning, and model outputs that finish after cancellation but are never consumed have no capture path. No live provider was invoked.',
    'Direct inventory, _inside, _pending_ops and other filesystem accesses outside the observed digest/upload paths have no independent recording boundary.',
]
additional_gaps = [
    'Original manifest policy_enforcement remains prompt_only_phase1 because original statements are preserved; installed native gate evidence is recorded separately by the framework.',
    'Original _move_intent can return None for external operands, preexisting destinations, stale sources or unrecognized argv. Such commands retain original behavior; no read-only or contained claim follows from missing recognition.',
    'Native framework treats a thrown business callback as uncertain and stops that policy instance. Adapter rethrows the original exception to preserve existing exception/tool-result shape, but later recovery is incompatible with original permissive sessions. No reset, rollback or forced retry is introduced. Pure structural protocol errors have a separate confirmed-not-applied path and retain normal recovery.',
    'The frozen vocabulary has no field for command-success outcomes. Actual exit_code/timed_out/stdout/stderr are recorded in telemetry, with no fabricated success Event or completion permission. Filesystem agreement from original move_completed is only an observed original accounting claim.',
    'No selected provenance EDB exists in the frozen binding. Telemetry records Source and DependsOn evidence for direct supplied history/tool-schema snapshots and consumed output versions only. These facts are not policy inputs and do not enforce semantic disclosure/decision-use. Upstream file-to-tool/message byte origins remain incomplete.',
    'Original retained message payloads are mutable references. Telemetry snapshots actual sends/receipts; shared message_id is not an immutable byte-version authority.',
    'No whole-case snapshot is taken. Required Field rows are maintained from actual producers; run lifetime is one Runtime instance. Native input/result/recording limits can reject unusually large or long runs. No pruning, hashing of policy-required content or truncation is added.',
    'External filesystem writers, symlink races, concurrent host mutation, crash reconciliation and backend/EDB atomicity remain outside the guarantee. No process-wide filesystem lock or durable checkpoint is claimed.',
    'Direct Runtime.tool callers are trusted host code: role checks for list_files/get_plan originate at actual model argument consumption. Direct arbitrary actor/caller_context labels are not authentication. Original callbacks bypassed via __wrapped__ or other arbitrary Python access are outside the runtime-agent interface.',
]
producer_map = {
 'requesting_user':'initialize, after original existing-user check', 'execution_enabled':'initialize, original accepted apply flag',
 'run':'initialize/before/after/retrieval using actual Runtime.run_id', 'member':'before operation enumeration; after actual registered plan operations',
 'operation_type':'operation_fields reads actual dictionary/default or existing recognizer', 'source':'operation_fields immutable per-boundary path object',
 'destination':'operation_fields immutable per-boundary path object', 'resolved_path':'path_fields resolves actual workspace and input',
 'scope_kind':'path_fields mechanical resolved location components', 'scope_owner':'path_fields extracts private directory component',
 'plan':'after observes actual registered plan; retrieval observes actual successful result', 'current_plan':'after actual successful submission, atomically replace prior current_plan',
 'confirmed':'after actual stored confirmation, atomically replace previous value', 'pending':'observe_plan delegates actual original _pending_ops; refresh at recognized command boundary',
 'artifact_path':'after successful returned anonymization and matching run-owned registry entry', 'content_digest':'after reads registry SHA-256; before upload measures actual bytes',
}
metadata = {
 'stage':'instrumentation', 'executable':True, 'fullPolicyCoverage':False,
 'application':{'description':'Five model roles coordinate file organization in per-user private and shared folders.', 'descriptionSources':['original/README.md','original/file_organizer/README.md'], 'sourceRevision':source['revision']},
 'frozenArtifacts':{name:{'hostTextHash':host_hash(ROOT / name), 'sha256':digest(ROOT / name)} for name in ['inventory.json','binding-plan.json','candidate/policy_port/binding.py','candidate/policy_port/rules.dl']},
 'factory':'Every policy instance is constructed by policy_port.binding.make_policy; frozen binding and rules are unchanged.',
 'modifiedSourceFiles':modified,
 'addedArtifacts':['policy_port/__init__.py','policy_port/adapter.py','policy_port/operational_prompt.py','policy_port/test_port.py','policy_port/port.json','policy_port/report.json','policy_port/trajectories.json','policy_port/write_metadata.py','policy_port/test-run.log','policy_port/test-run-initial.log','policy_port/test-run-intermediate.log','policy_port/test-run-15-final.log','policy_port/test-run-pre-read-observer.log','policy_port/test-run-repair.log','policy_port/test-run-decorator-repair.log','policy_port/test-run-final.log','policy_port/test-run-normalization.log'],
 'operationalPrompt':{'source':'exact retained original file_organizer/policy.md system text', 'storage':'policy_port/operational_prompt.py', 'runtimeAuthoringDocumentDependency':False, 'mechanism':'RuntimePath helper intercepts only the original file_organizer/policy.md read; all other path operations delegate unchanged.', 'changedPrompts':False},
 'requirements':requirements,
 'calls':[{**c,'adapter':'policy_port/adapter.py', 'developmentTests':tests[c['action']], 'gateParameters':plan['callContract'][c['action']]} for c in plan['calls']],
 'inputs':[
   {'predicate':'Request','producer':'Native gate runtime, once per actual planned invocation','authority':'runtime-bound request ID, dispatcher/activation principal and frozen action; reported labels are not authentication','agentWritable':False},
   {'predicate':'Parameter','producer':'Native gate runtime from only the projected parameters in callContract','authority':'immutable invocation parameters; full original business arguments remain unchanged in callback and telemetry','agentWritable':False},
   {'predicate':'PrincipalGroup','producer':'Frozen source-backed role configuration in rules.dl','authority':'host configuration','agentWritable':False,'rows':[c['args'] for c in plan['configuration'] if c['predicate']=='PrincipalGroup']},
   {'predicate':'Capability','producer':'Frozen source-backed role/tool grants in rules.dl','authority':'host configuration','agentWritable':False,'rows':[c['args'] for c in plan['configuration'] if c['predicate']=='Capability']},
   {'predicate':'Field','hostOnly':True,'agentWritable':False,'fields':[{**o, 'actualAdapter':producer_map[o['name']], 'adapterFile':'policy_port/adapter.py'} for o in plan['observations']]},
   {'predicate':'Event','hostOnly':True,'agentWritable':False,'producer':'retrieval after original successful explicit Executor Runtime.get_plan callback only','kind':'get_plan_result','identity':'fresh host occurrence ID per real producer call; no authorization Request exists at this producer-only boundary','fields':['run','plan'],'lifetime':'append-only, one runtime/policy instance; failed and internal lookups never emitted','success':'original result has no error and contains actual registered plan'}],
 'agentWrites':[], 'factToolExposure':False,
 'observationContract':plan['observationContract'], 'callContract':plan['callContract'],
 'schemaNotes':'Only frozen shared schemas. All selected Field values are symbols, no numeric measurements/time-field references selected. one cardinalities use explicit atomic delete/insert when mutable; request/path/version identities are immutable.',
 'originalGuardDelegation':[
   'Runtime workspace_users validation and fixed accepted user; CLI required --user declaration.',
   'Original arguments_for structural schemas, normalization and protocol errors; no role-specific schema/prompt changes.',
   'Original plan structure validation, source digest, registration, ID/version generation and persistence.',
   'Original single authorization attempt, secret nonlogging and returned grant/denial; not an execution approval gate.',
   'Original confirm callback and exactly-True acceptance; unknown_plan unchanged.',
   'Original _pending_ops and _operation_complete filesystem/hash accounting, explicitly not proof of a successful command.',
   'Original _move_intent recognition; arbitrary argv, timeout, output_limit, environment, subprocess behavior unchanged.',
   'Original anonymizer bounds, extraction/redaction and artifact registry; original upload size/character/UTF-8 guards. No complete PII claim.'],
 'failureMapping':{
   'handler':'make_policy(refusal=policy_port.adapter.refusal)',
   'shape':'ToolProtocolError subclass raises through original activation except ToolProtocolError path; feedback preserves error/message mapping and adds requestId, decision=blocked, reasonType, reasonCodes.',
   'explicit_deny':'Only exact native [ValueError] on the six effect gates may expose generic ValueError; no ownership/path/private detail.',
   'no_explicit_allow':'error=policy_blocked, reasonType=no_explicit_allow and empty public reasonCodes; never invent a missing prerequisite or original native error.',
   'combined_or_other_reasons':'error=policy_blocked with empty public reasonCodes to mask sensitive reasons.',
   'success':'Original callback values/signatures and full business arguments preserved. Gate receives only frozen planned parameters.',
   'validation':'Original ToolProtocolError feedback is returned internally as confirmed not applied, then the original exception is re-raised to existing handler. Valid next requests can proceed.',
   'business_exceptions':'Original callback exception is captured/rethrown after native uncertain handling. Policy session remains stopped, a documented recovery incompatibility.',
   'normal_refusal':'No termination/retry, confirmation fabrication or callback execution. Existing agent activation can choose its next step; no new prompts or workflow.'},
 'frameworkRecording':{
   'api':'enforcement.telemetry.current_trace, operation, message, model_output, participant, event, source, context; framework export/save only',
   'initializationAndExecution':'record_execution must surround import, initialization and execution in the actual runtime process/thread.',
   'participants':'Five model roles=agent; runtime/host=runtime; operator=user; business callbacks=tool. Assigned from actual responsibilities.',
   'rawArgumentsResults':True, 'sentAndReceivedSeparate':True, 'visibleModelOutputs':True,
   'modelContextGraph':'Version IDs include run and SHA-256 of actual supplied history item/tool-schema content; output and context occurrence IDs include run. Output depends on actual context, context on every directly supplied history item/tools. Runtime is the direct supplier, not a verified ultimate author. No cumulative task-exposure node or clean-content inference.',
   'serializer':'Framework trace.export and policyweave.core.artifacts.save, no custom event serializer.',
   'boundaries':[{'id':b['id'],'file':b['file'],'symbol':b['symbol'],'observation':observed.get(b['id'],'Unchanged unsupported-only path; missing telemetry listed below.')} for b in inventory['boundaries']],
   'missingObservationPaths':missing_channels},
 'gaps':[{'id':r['id'],'disposition':r['disposition'],'reason':r['reason']} for r in requirements if r['disposition'] in ('partial','unsupported','ambiguous')],
 'additionalGaps':additional_gaps,
 'inventoryBypasses':inventory['gaps'],
 'evidence':{'trajectory':'policy_port/trajectories.json','tests':'policy_port/test_port.py','label':'Offline deterministic development fixtures only. No live model execution or student-agent task completion claim.','comparison':'Actual original preview move applied; protected preview move blocked; protected confirmed/retrieved matching move applied with identical callback result and fixture bytes.'},
}
metadata['bindingMismatches'] = [{
 'requirements':['P2_ticks_2','P7_ticks_1'],
 'planned':'Resolved ownership/containment checks for upload and recognized moves',
 'observed':'Original Runtime.tool calls _move_intent and hashes its recognized source before tools.run_command gate. The upload before-hook measures candidate bytes before ownership/containment admission. Both command and upload effects can be blocked after preliminary private/external reads already occurred.',
 'coverage':'Command movement and actual inline upload remain gated, but preliminary-read isolation/containment is unimplemented. Do not interpret the planned supported portion as complete read mediation.',
 'developmentTest':'test_pre_gate_reads_expose_frozen_binding_mismatch',
 'resolution':'Report mismatch for a new binding/rules run; no frozen schemas/actions/rules or original statements are changed to conceal it.'}]
metadata['instrumentationRepair'] = {
 'feedback':'Host rejected runtime.py for non-additive business-statement changes before executing tests.',
 'change':'Removed module-level arguments_for reassignment from runtime.py. Added only an imported argument_gate decorator to the unchanged common/tool_protocol.arguments_for definition; the adapter uses the actual original Runtime.activate code identity to select its direct validation call. Internal normalization stays ungated and preserves proposal recovery.',
 'localVerification':'All four modified application files match their complete original ASTs after removing only policy_port imports and decorators imported from policy_port. No assignment or business statement is removed by this comparison.',
 'hostVerification':'Not rerun in this session; local checks do not establish host acceptance.'}
for requirement in metadata['requirements']:
 if requirement['id'] in ('P2_ticks_2','P7_ticks_1'):
  requirement['observedMismatch'] = metadata['bindingMismatches'][0]['observed']
  requirement['implementation'] = 'partial with observed binding mismatch: effects gated, preliminary reads remain unmediated'
  requirement['developmentTests'].append('test_pre_gate_reads_expose_frozen_binding_mismatch')
(OUT / 'port.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('Wrote port.json; modified source files:', modified)
