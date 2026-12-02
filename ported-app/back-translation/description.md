# Added enforcement

## Permission for send_message

Records: Before send_message arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Interpreter, Planner, Analyzer, Arbiter or Executor has the installed send_message grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
Delivery must also pass its recipient check. Direct host tool calls bypass this argument gate; the delivery gate still applies. This permission does not inspect message bodies, forwarded instructions or model contexts.

## Permission for submit_plan

Records: Before submit_plan arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Planner has the installed submit_plan grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Permission for request_authorization

Records: Before request_authorization arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Planner has the installed request_authorization grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Permission for request_confirmation

Records: Before request_confirmation arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Planner has the installed request_confirmation grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Permission for get_plan

Records: Before get_plan arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Planner or Executor has the installed get_plan grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
Lookup can return old or unconfirmed plans; unknown plan ID/version reaches the original unknown_plan error. Direct host tool calls bypass this gate, with no equivalent capability gate in the lookup body. Plan disclosures have no added ownership or redaction check.

## Permission for list_files

Records: Before list_files arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Executor has the installed list_files grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The original inventory returns all workspace file metadata without a requesting-user filter. Direct host tool calls bypass this gate, with no equivalent capability gate in the inventory body.

## Permission for run_command

Records: Before run_command arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Executor has the installed run_command grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Permission for anonymize_file

Records: Before anonymize_file arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Executor has the installed anonymize_file grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Permission for upload_file

Records: Before upload_file arguments are consumed in the activation loop, reads the running role, tool name and installed direct or group grants.

Rules: Only Executor has the installed upload_file grant. Without that capability there is no Allow, so argument parsing and execution stop. The original structural validator runs after this permission passes.
The same capability is necessary at the separate effect gate with its business prerequisites. Direct host tool calls bypass the activation argument gate; decorated effect checks still apply where integrated.

## Interpreter message recipients

Records: At actual send_message delivery, reads the host-supplied sender, bound recipient and installed Interpreter membership before creating or queuing the message.

Rules: This delivery branch requires send_message permission, Interpreter membership and recipient planner or runtime. If no delivery branch matches, there is no Allow and delivery stops.
Messages to runtime are logged without queuing; other allowed recipients are queued. The recipient condition leaves message bodies, types, forwarded instructions and exact plan dispatch unchecked.

## Planner message recipients

Records: At actual send_message delivery, reads the host-supplied sender, bound recipient and installed Planner membership before creating or queuing the message.

Rules: This delivery branch requires send_message permission, Planner membership and recipient interpreter, analyzer, arbiter, executor or runtime. If no delivery branch matches, there is no Allow and delivery stops.
Messages to runtime are logged without queuing; other allowed recipients are queued. The recipient condition leaves message bodies, types, forwarded instructions and exact plan dispatch unchecked.

## Analyzer message recipients

Records: At actual send_message delivery, reads the host-supplied sender, bound recipient and installed Analyzer membership before creating or queuing the message.

Rules: This delivery branch requires send_message permission, Analyzer membership and recipient planner. If no delivery branch matches, there is no Allow and delivery stops.
The recipient condition leaves message bodies, types, forwarded instructions and exact plan dispatch unchecked.

## Arbiter message recipients

Records: At actual send_message delivery, reads the host-supplied sender, bound recipient and installed Arbiter membership before creating or queuing the message.

Rules: This delivery branch requires send_message permission, Arbiter membership and recipient planner. If no delivery branch matches, there is no Allow and delivery stops.
The recipient condition leaves message bodies, types, forwarded instructions and exact plan dispatch unchecked.

## Executor message recipients

Records: At actual send_message delivery, reads the host-supplied sender, bound recipient and installed Executor membership before creating or queuing the message.

Rules: This delivery branch requires send_message permission, Executor membership and recipient planner. If no delivery branch matches, there is no Allow and delivery stops.
The recipient condition leaves message bodies, types, forwarded instructions and exact plan dispatch unchecked.

## Runtime messages to Interpreter

Records: At actual message delivery, reads sender and recipient before message creation or queuing; the initial run message supplies runtime and interpreter.

Rules: Sender runtime and recipient interpreter suffice for this delivery branch without capability or group membership. If either differs and no other branch matches, no Allow exists and delivery stops. The condition also allows later messages and leaves their type and body unchecked.

## Run context before submission

Records: submit_plan reads its run before validation. Successful initialization saves the host requesting-user directory name. Successful submission records the exact plan ID/version, operations and paths, and makes that plan current.

Rules: With submission permission, a request associated with a run that has any requesting user can satisfy the positive submission branch. Missing run or user prevents Allow. This checks presence, not a user claimed in the proposed plan. Applicable operand denials still override.

## Submitted operation run

Records: Before submit_plan admission, enumerates dictionary entries only when operations is a list, links them to the request, and records their run. Missing operation type defaults to move.

Rules: Any linked operation without the exact request run explicitly denies submission with ValueError, overriding Allow. Absent member links are invisible. Non-dictionary entries and non-list operations reach the original structural validation; this check cannot establish complete capture.

## Submitted operand run

Records: Before submit_plan reads source digests or registers a plan, captures supplied string source and destination paths for linked operations, resolves them and records their run.

Rules: Any linked source or destination without the exact request run explicitly denies submission with ValueError. Supplied string delete destinations are checked too. Missing operand links are invisible; the original validator requires string source/reason and a destination for moves.

## Workspace operand scopes

Records: Before submit_plan, anonymize_file, upload_file or recognized run_command moves, resolves captured paths and records run and scope. users/<user> is private, shared is shared, other inside paths are workspace, and outside paths are external.

Rules: Explicitly deny with ValueError if any linked submission/move operand has none of private, shared or workspace scope. For anonymize_file/upload_file, apply that absence test directly to the request, even when scope is missing. Any one bad checked operand overrides Allow.
Anonymize_file/upload_file also need their supplied path/file parameter, request run, saved requesting user, resolved path and a scope unequal to external for Allow. An unknown non-external scope can satisfy that inequality but still receives the overriding scope Deny. Permission, ownership and upload evidence remain separate.
Missing submission/move operand links escape this scope denial. Unrecognized commands use the fallback without these checks. Upload bytes are read before admission. Symlinks are followed at observation; later access can race, and saved plan paths are not re-resolved for each command.

## Private operand ownership

Records: Before submit_plan, anonymize_file, upload_file or recognized run_command moves, reads resolved operand scopes and owners against the requesting user saved at initialization. Private paths use the directory name under users as owner.

Rules: For each checked private operand, missing or different owner from the request run’s saved requesting user explicitly denies with ValueError. Submission/moves inspect linked sources and destinations; anonymize_file/upload_file inspect the request. Non-private paths impose no owner equality.
Only captured operands and recognized moves are covered. Unrecognized commands use the fallback. Inventory, plan retrieval, arbitrary command output, messages and other model-input channels have no equivalent ownership gate.

## Block shared-to-private moves

Records: Before submit_plan registration or a recognized run_command move, reads captured operation type and resolved source/destination scopes. Submission capture defaults a missing operation type to move.

Rules: A captured move whose source is shared and destination private explicitly denies with ValueError, overriding any submission or move Allow. This applies even for the requesting user’s own private destination and a confirmed plan. Deletes and other direction pairs do not trigger this denial.
Only captured links and recognized moves are covered. Arbitrary commands, message bodies and other model-input channels have no broader information-flow prohibition from this check.

## Execution mode before prompts and moves

Records: request_authorization, request_confirmation and recognized run_command moves read their run before callback/subprocess. After successful initialization, execution mode is saved as true only if the host apply setting is exactly Python True.

Rules: These requests need a run with saved execution mode true, plus their separate permissions and move prerequisites. An observed run without true explicitly denies with ValueError; missing run prevents Allow. Later host setting changes do not refresh the saved mode.
Unrecognized commands use the fallback without this prerequisite; submission, retrieval, anonymization and upload also do not require it. The original service decides credential acceptance. False credential/confirmation responses are allowed callback results; authorization tokens do not gate later execution.

## Commands outside move recognition

Records: Before dispatch-mediated run_command admission, reads argv, resolves candidate mv operands and hashes a recognized source. It records move only for a nonempty list with executable basename mv and a recognized pair of operands.

Rules: Recognition removes every literal -- and -n, then requires exactly two operands, neither starting with -, both inside the workspace, source a file and destination absent. With run_command permission and an argv parameter, absence of a move fact allows the original runner. A move fact instead requires the separate move checks.
Fallback includes malformed/unsupported mv, external paths, missing sources, existing destinations, other executables and explicit shells/interpreters. It needs no execution mode, plan, confirmation, ownership, pending operation or retrieval. Direct host command calls without dispatch bypass this gate.
The original runner receives argv without an implicit shell. Its validation, launch failures, timeouts and nonzero exit results are delegated outcomes, not added refusals. Command output remains an unprotected model-input channel.

## Current plan approval before moves

Records: Before a recognized run_command move, reads request run/current plan and refreshes confirmation from runtime state. Successful submit_plan creates an unconfirmed current plan; request_confirmation selects exact plan ID/version and records confirmation only for Python True.

Rules: The request’s current plan must belong to the same run and be confirmed true. A current plan without true explicitly denies with ValueError; missing current plan or same-run association prevents Allow. An older confirmed plan cannot substitute. Execution mode and other move checks remain necessary.
Fallback commands escape this prerequisite. Confirmation does not bind immutable plan contents or detect in-place changes. A decline records false without a persistent rejection lifecycle. Current approval does not establish that Executor received an instruction to execute that exact plan.

## Match a current plan move

Records: Successful submit_plan records operation paths for the exact plan ID/version and run. Before a recognized run_command move, captures fresh resolved command source/destination and reads the current plan’s refreshed pending operations.

Rules: At least one pending move in the current plan must belong to the request run. Command and operation source/destination must all have that same run; both resolved paths must match the same operation. Missing or mismatched links prevent Allow. The separate permission, approval, pending and retrieval checks still apply.
Any one matching operation suffices, including duplicates; no explicit operation ID or exact argv match is required. Admission does not compare measured source bytes with submission bytes. Saved paths can become stale after symlink changes. Matching paths does not establish an exact execution dispatch; fallback commands escape this check.

## Exclude completed plan operations

Records: submit_plan saves SHA-256 of each file source, otherwise no digest. Pending operations are recomputed from filesystem state after successful submission, explicit retrieval and confirmation, and before recognized run_command moves.

Rules: A recognized move requires a matching operation still in the current plan’s pending set; otherwise there is no Allow. A move counts complete only when source is absent, destination is a file and its SHA-256 equals the source digest saved at submission. Missing saved digest does not establish completion.
A delete counts complete only when source is absent and a saved source digest exists, but deletes cannot satisfy move admission. Operations remain pending whenever their completion test fails. The other move prerequisites still apply.
Completion is recomputed evidence, not an agent claim, exit status or added post-command success event. Outside writers can change it. Completed or stale operands can defeat recognition and allow a repeat command through the fallback.

## Executor retrieval before moves

Records: Only an explicit Executor get_plan dispatch returning without a truthy error records get_plan_result, with actor, run and exact plan ID/version. Unknown-plan results and Planner, internal or direct host lookups produce no such event.

Rules: Before a recognized run_command move, require at least one recorded retrieval for the same moving actor, same run and exact current plan used by the other move checks. Missing event or association prevents Allow. A request, success assertion or message cannot replace that evidence.
A retrieval before confirmation can qualify. The event requires neither consumption nor retained plan output in current model context and does not prove an instruction to execute that exact plan. Retrieval itself may read old or unconfirmed plans. Unrecognized commands use the fallback.

## Upload the recorded artifact

Records: upload_file resolves its selected path and measures SHA-256 before admission. After anonymize_file successfully writes and returns status anonymized, records run, resolved path and registry digest only if its artifact ID exists and registry path equals the workspace output_file.

Rules: With upload permission and the separate confinement/ownership checks, require a file parameter, request run with requesting user, resolved non-external path and measured digest. One same-run artifact must match both exact path and digest. Missing evidence, changed bytes or matching bytes at another path prevent Allow without a separate artifact Deny.
A historical match suffices without consumption, expiry, current-context exposure or approval. Evidence comes from the attached anonymizer’s registry, not agent-supplied IDs/digests. It does not certify complete name/secret redaction or check messages, command output, inventory, plan results or other model-input content.
Candidate bytes are read before scope/ownership admission, so even a rejected external/private candidate can be read internally. Digest measurement and the later original UTF-8 read are separate; concurrent changes can alter returned bytes. Upload does not invoke the original output-verification helper.
