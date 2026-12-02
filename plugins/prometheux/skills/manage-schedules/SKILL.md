---
name: manage-schedules
description: How to list, inspect, create, update, delete, and trigger evaluation policies — the schedules and data-change triggers that re-run a concept automatically — letting the app's authorization control gate writes and surfacing that scheduling is a paid feature. When the user asks to schedule a concept, run it on a cron/interval, re-run it when data changes, see or change existing schedules/policies, view a policy's run history, or trigger a scheduled run now.
---
## Managing evaluation policies (schedules)

An evaluation policy re-runs a concept automatically. The assistant manages the
full lifecycle through seven tools:
- Reads: `list_policies`, `get_policy`, `get_policy_runs`.
- Writes: `create_policy`, `update_policy`, `delete_policy`, `trigger_policy`.

Policies are ontology-scoped, so every tool takes an `ontology_id`.

### Always list first
Call `list_policies(ontology_id)` (optionally filtered by `concept_name`) to see
what already exists and to get the `policy_id` needed by `get_policy`,
`get_policy_runs`, `update_policy`, `delete_policy`, and `trigger_policy`. Never
guess a `policy_id` — obtain it from `list_policies` in the same conversation.

### Two trigger types
- **cron** — a time schedule. `trigger_config` is
  `{"cron_expression": "0 6 * * *"}`: a 5-field cron string
  (minute hour day-of-month month day-of-week). "0 6 * * *" = every day at 06:00.
- **data_change** — re-run when upstream data changed. `trigger_config` is
  `{"check_interval_minutes": 30}`: a positive integer polling interval.

State the resolved human-readable schedule back to the user ("every day at 6am")
before creating, so they can catch a wrong cron.

### What `data_change` can actually detect
A `data_change` policy watches the **external datasources bound to the concept**
— not upstream concepts, and not the concept itself. Two consequences worth
telling the user before you create one:

- **A concept with no external datasources will never fire.** If it derives
  purely from other concepts, watch the concept that reads the source instead,
  or use a `cron` policy.
- **How well a change can be seen depends on the source.** Each check asks the
  source for a change indicator; where one is available the detection is exact.
  Where it is not, the check falls back to comparing row counts, which catches
  inserts and deletes but **misses edits that leave the row count unchanged** —
  an in-place `UPDATE` will not trigger a run. Where neither is possible, the
  check reports no change and the policy never fires on its own.

If the user's data changes mainly by in-place updates, say that a count-based
check may miss them and offer a `cron` policy as the dependable alternative.

### Consent is handled by the app
`create_policy`, `update_policy`, `delete_policy`, and `trigger_policy` change or
run the user's automation, so the app gates them with its authorization control
(Allow once / Always allow / Deny; `delete_policy` is destructive, so it only
ever offers Allow once). Don't type your own yes/no question — say what you are
about to do, call the tool, and let that control confirm. If it returns
`needs_authorization`, stop and wait; if `read_only`, you're in ask mode, so
explain you can't change schedules this session.
- `create_policy` — needs `ontology_id`, `concept_name`, `trigger_type`,
  `trigger_config`. Confirm the concept exists (`list_concepts`) first.
- `update_policy` — change `trigger_config` and/or `enabled`. Pass at least one.
- `delete_policy` — permanent, no undo; the concept itself is untouched.
- `trigger_policy` — runs the concept immediately, in addition to its schedule.

### Scheduling is a paid feature
Creating a policy, re-enabling one, changing its schedule, or triggering a run all
require a paid subscription. Disabling a policy (`update_policy` with
`enabled=false`) is always allowed so users can turn automation off. If a write
comes back with a subscription/permission message, don't insist — explain that
scheduling is part of a paid plan and offer what you can still do (e.g. disable an
existing policy, or run the concept once manually with `run_concept`).

### Shared ontologies
In a shared-ontology session the schedule tools are read-only: you can list and
inspect policies, but creating, changing, deleting, or triggering them is blocked
because only the ontology owner manages automation. If a write is refused for this
reason, tell the user the owner has to make that change.

### Debugging a schedule
If a schedule isn't producing expected results, call `get_policy_runs(ontology_id,
policy_id)` and read the most recent runs' status and error before changing
anything.
