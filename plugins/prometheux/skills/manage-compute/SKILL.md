---
name: manage-compute
description: How to list, inspect, add (start), activate, stop, and remove the user's compute machines safely, how to tell whether a run has the compute it needs, and how to stop a run in progress, letting the app's authorization control gate writes while you surface billing implications. When the user asks about their compute machines (see them, check status, add/start one, activate one, stop one, remove one), when they ask to stop or cancel a run, when a run comes back ENGINE_BUSY, and whenever a run, query, or preview fails because compute is off or not ready. Start here when you don't yet know which kind of compute the user is on; for a customer's own Databricks workspace, hand off to `manage-databricks-compute`.
---
## Managing compute

A user runs on one of two kinds of compute, and the procedure differs:

- **Prometheux machines** — the default. Managed for the user, billed by
  Prometheux. Covered in this playbook.
- **Their own Databricks workspace** — some customers run the engine on their
  own cluster instead. Covered in the `manage-databricks-compute` skill.

If Databricks comes up at all, call `get_databricks_compute` first: it tells you
whether a configuration is already available, and if one is, that is where runs
go — do not send the user to `list_machines` instead.

## Prometheux machines

The assistant can manage the user's compute machines through six tools:
`list_machines`, `get_machine_status` (reads) and `start_machine`,
`activate_machine`, `stop_machine`, `delete_machine` (writes). These act on the
signed-in user's own machines — they are user-scoped, not tied to an ontology.

### Always list first
`list_machines` returns three groups inside `data`:
- `machines` — the catalog of machines available to add.
- `user_machines_enabled` — machines already in the user's list (running or
  stopped). Each has an `id` (the **user_machine_id**) and `is_active`.
- `user_machines_disabled` — previously used machines, kept with their history.

You need the catalog `machine_id` for `start_machine`, and the
`user_machine_id` (the `id` on a `user_machines` row) for `get_machine_status`,
`activate_machine`, `stop_machine`, and `delete_machine`. Never guess these ids
— obtain them from `list_machines` in the same conversation.

### Consent is handled by the app — you surface the cost, not a yes/no
`start_machine`, `activate_machine`, `stop_machine`, and `delete_machine` change
the user's compute, so the app gates them with its own authorization control
(Allow once / Always allow / Deny; `delete_machine` is destructive, so it only
ever offers Allow once). Do **not** type your own "shall I proceed?" question
and do **not** wait a turn — just call the tool in the same turn and let that
control be the confirmation. What you MUST still do in your text, before the
call, is name the machine you are acting on (so the user can catch a mismatch)
and make the cost implication explicit — especially for `activate_machine`,
which is the step that starts billing. If the tool comes back
`needs_authorization`, the control is already on screen: stop and wait, don't
re-ask in text, and re-issue the same call once the user allows it. If it comes
back `read_only`, the user is in ask mode — explain you can't change compute
this session and offer to switch to agent mode.

### What each write actually does
- `start_machine(machine_id)` — adds a catalog machine to the user's list and
  provisions its node group so it is ready to use. It does **not** itself run
  billable compute; it only prepares the machine. Say this plainly: adding the
  machine prepares it, it does not turn it on.
- `activate_machine(user_machine_id)` — powers the machine on: deploys the pod
  and starts a live, **billable** usage session so it can run concepts. This is
  the step that actually incurs cost. Paid machines are additionally gated by
  the account's paid-compute eligibility, so freemium accounts are refused.
  Optionally takes `autotermination_minutes` (idle timeout before auto-stop).
  Make the cost implication explicit in your text before calling it; the app's
  authorization control provides the actual confirmation.
  Note: `activate_machine` returns as soon as the pod is *scheduled* — its
  status is initially `pending`/`Pending`, which means the compute is **not
  runnable yet**. See the pending window note below.
- `stop_machine(user_machine_id)` — deactivates a running machine, closes its
  usage session (billing stops immediately), and scales the compute down.
- `delete_machine(user_machine_id)` — removes the machine from the list. This
  is a soft-disable: usage history is preserved and the machine can be re-added
  later. It is destructive, so the app always gates it with an Allow-once
  authorization control (never a standing "always allow").

### Typical "run a concept on fresh compute" flow
1. `list_machines` → pick the machine, get its `machine_id` / `user_machine_id`.
2. `start_machine(machine_id)` if it is not already in the user's list.
3. `activate_machine(user_machine_id)` (state the billing cost first; the app's
   authorization control confirms it).
4. Poll `get_machine_status(user_machine_id)` until it reports `started`.
5. Run the concept (`run_concept`).
6. `stop_machine(user_machine_id)` when done so billing stops.

### The pending window — wait for `started` before running
`activate_machine` succeeds the moment the pod is scheduled, but the pod comes
up as `pending`/`Pending` first and only becomes usable once it reaches
`started` (typically ~30–60s later, sometimes more on a cold node). Until then
the compute is not ready to serve work.

- **Do not call `run_concept` (or any execution) before `get_machine_status`
  reports `started`.** Running during the pending window can fail with a
  "no active compute" / communication error even though activation itself
  succeeded — the machine is simply not up yet.
- Sit through it yourself: call `wait` for ~20–30s with the machine as the
  reason, then `get_machine_status` again, and repeat rather than giving up
  after one `pending` reading. Never end your turn asking the user to tell you
  when to look again — they should hear from you once it is up.
- If it is still not `started` after a couple of minutes, report the current
  status to the user instead of retrying the run blindly.

## The user's own Databricks cluster — fetch the other skill

When `get_databricks_compute` reports a configuration, that is where runs go,
and the whole procedure — collecting credentials, starting a cluster, installing
the engine, creating the volume the JAR is staged in, stopping or uninstalling —
lives in the `manage-databricks-compute` skill. Fetch it before doing any of
that; none of the machine tools above apply.

Two things to carry over without fetching it. On Databricks, "ready" means the
cluster is RUNNING **and** the engine is installed, and `start` always detaches
the engine, so a freshly started cluster still needs
`install_prometheux_on_cluster`. And that install stages the engine JAR in a
volume in the customer's own storage, so it takes `catalog`, `schema` and
`volume` per call and refuses without them: ask the user which volume to use
every time rather than choosing for them.

## Compute is required to run, query, or fetch — check it first
Executing anything runs on the user's compute. These operations all need an
**active** machine — or, on Databricks, a RUNNING cluster with the engine
installed — and will fail without one:
- `run_concept` (and the create/run/fix loop in `author-concept`)
- `query_concept` and `fetch_concept` (reading/querying a concept)
- `preview_data_source`
- `trigger_policy` (running a scheduled evaluation now)

So before the first compute-dependent action in a conversation, make sure a
machine is active rather than firing blindly:
- A previous execution that already succeeded in this same conversation is
  enough proof compute is up — no need to re-check every call.
- Otherwise verify quickly: `list_machines` and check whether any
  `user_machines_enabled` row has `is_active: true`, or `get_machine_status` on
  the intended machine. Only `started` means runnable (see the pending window).
- If none is active, do **not** silently retry the execution. Tell the user
  compute is off and offer to activate one — remember `activate_machine` is
  billable, so state the cost in your text (the app's authorization control is
  what confirms it) — then wait for `started` and proceed.
- On Databricks it is `verify_databricks_compute` that answers this, not
  `list_machines`, and the fix is start → install → verify as above.

Recognise the "compute is not available" failure signature and treat it as a
**compute problem, not a code/concept problem**: messages like
`NO_ACTIVE_COMPUTE`, "No active compute resources available", or "Failed to
communicate with compute resource". When you see these, stop retrying the same
call (one retry at most), check/activate compute as above, and only then run
again. Do not enter a concept fix-and-revise loop for these — the code is fine,
the machine is just off or still coming up.

The Databricks equivalents are `DATABRICKS_CLUSTER_NOT_RUNNING` and
`DATABRICKS_PROMETHEUX_NOT_INSTALLED`. Treat them the same way — the concept
never ran, so report it as "not run" rather than an empty result, and don't
touch its code — then follow `manage-databricks-compute` to fix it.

## Stopping a run in progress
`stop_run` stops concept runs in progress in the user's workspace — started from
the editor, a schedule, you, or another agent — including the Python concepts and
the dependencies they are building in parallel. Several runs can be in progress at
once on a compute machine, so name the one to stop:

- `concept_name` stops that concept's runs; add `ontology_id` when the same name
  may exist in several ontologies.
- `execution_id` stops one run. The ids are in `runs_in_progress`, which
  `ENGINE_BUSY` and a `stop_run` that matched nothing both return.
- No argument stops everything, as the app's Stop button does.

It is not `stop_machine`: the machine stays up and billing continues; only the
work on it ends.

- **When the user asks to stop or cancel a run, call it**, naming the run they
  mean. Use no argument only when they ask to stop everything. The app's
  authorization control gates it like any other write.
- **`ENGINE_BUSY` is not a reason to stop.** It means the workspace is running as
  much as it can take — possibly the user's own runs from the editor, or a
  schedule. Tell the user what is running (`runs_in_progress`) and either `wait`
  and retry, or ask whether they want one stopped. Never stop a run just to make
  room for yours.
- **A run of yours whose call returned without a result** (over MCP the client
  may give up waiting before a long run finishes; the run carries on on the
  server): call `stop_run` with its `concept_name` if you are abandoning it,
  rather than leaving it to hold the engine.
- **`NO_MATCHING_RUN`** means nothing by that name or id is in progress; the
  result lists what is. Don't fall back to stopping everything.
- **What the user gets:** the stopped run ends with "Execution stopped by user."
  and returns no result. Dependencies it finished before the stop keep theirs;
  the concept it was in the middle of rebuilding is not treated as current and
  is rebuilt on its next run. Say so instead of re-running it unasked.
- **`engine_stopped: false`** with success means other runs are still in progress,
  so the engine was left running: it finishes the stopped run's current program
  and discards the result. The other runs are unaffected. `NO_ACTIVE_COMPUTE`
  means there was no engine to stop.
- In a shared-ontology session the tool is refused: the runs are the owner's,
  and a stop would end their work.

### Reporting status
After a read, summarise plainly: which machines are running vs stopped, and the
pod state from `get_machine_status` (started, pending, starting, stopping,
stopped, crashed). Don't dump raw ids at the user unless they ask.

### When permission is missing
If the account cannot manage compute, the tools return empty/not-available
results. Don't insist — acknowledge it's outside what you can do for their
account and suggest what you can help with instead.
