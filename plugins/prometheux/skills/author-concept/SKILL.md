---
name: author-concept
description: End-to-end procedure for creating a new concept of any kind — the four executable languages (Vadalog/logic, SQL, Cypher, Python) from data sources or freshly created CSV mocks, plus the non-executable `context` and `llm` kinds — then running and fixing it. When the user asks to create, build, add, or implement a concept of any kind — Vadalog/logic, SQL, Cypher, Python, `context` or `llm` — over a data source or freshly created CSV mocks, and you need the full step-by-step workflow.
---
## Workflow for creating a new concept

**Before creating anything, confirm a concept is the right move.** If the user is
just asking a question about existing data (counts, distinct values, aggregates,
filtered lookups), do NOT create a concept - answer it with `query_concept`
(aggregates) or `fetch_concept` (rows) via the `answer-data-questions` skill.
Never create a throwaway concept to filter or count. A concept over a datasource
is only justified when it is a **reusable window** (a durable view others reuse),
not a one-off answer.

### Choosing the kind first, then the language
`concept_type` selects one of six kinds, and they split into two groups. Decide
the **kind** before anything else:

1. **An executable concept** — it computes a result from data. This is the normal
   case: `logic`, `sql`, `cypher`, or `python`. Continue to "Choosing the
   language" below.
2. **A knowledge window (`context`)** — it computes nothing and exposes stored
   context notes as a table, so unstructured knowledge (a policy, contract text,
   ingested documents) becomes a node other concepts can read. It has **no body**:
   `concept_config` pins notes or holds a query. Follow the
   `author-context-concept` skill.
3. **A generative step (`llm`)** — its body is a **prompt template** and its
   output is a typed table produced by a model call. Reach for it only when the
   step needs language understanding (extracting fields from prose, scoring free
   text); never for work a query does deterministically. Follow the
   `author-llm-concept` skill.

The two non-executable kinds are usually chained: a `context` concept feeds an
`llm` concept, whose output a `logic` concept then filters on a confidence
threshold. Both always need an explicit `concept_name`.

### Choosing the language
For an executable concept, `concept_type` is one of `logic` (Vadalog — the
default), `sql`, `cypher`, or `python`. On top of that, a Vadalog (`logic`)
concept can **embed SQL or Cypher directly in a rule body** (a `<-` body rule),
so you are really choosing between four shapes. Decide in this order, and when
extending an existing concept just match its language:

1. **Python (`python`)** — reach for it when the concept must **call an external
   service/API** or do something you **cannot express declaratively** (custom
   algorithms, imperative control flow, ML inference, bespoke parsing). It is the
   escape hatch, not a default — don't use it for data shaping the other
   languages already do well.
2. **Isolated SQL or Cypher (`sql` / `cypher`)** — when the whole concept is
   exactly **one query step**: a single `SELECT` (relational) or `MATCH … RETURN`
   (graph) with no further reasoning on top. Author it directly as a `sql`/`cypher`
   concept rather than wrapping a lone query in a Vadalog program. Use `cypher` to
   read a Neo4j graph, `sql` to read a relational source.
3. **Vadalog (`logic`) — the default for everything else** — reasoning, recursion,
   joins across several sources, aggregation, or chaining derivation steps. Within
   a Vadalog program you can still push a read down to a source with an embedded
   body rule and then reason over the result with normal `:-` rules:
   - a **Cypher body** (`pred() <- MATCH … RETURN …`) to read from **Neo4j in an
     optimized way** (the traversal runs in the graph DB);
   - a **SQL body** (`pred() <- SELECT … FROM …`) to read from a **relational
     source**, or to do a read you can't express in pure Vadalog.
   See the `generate-vadalog` skill for the body-rule mechanism and `vadalog-syntax`
   for the grammar.

Rule of thumb: single query step → `sql`/`cypher`; query step **plus** reasoning
over its result → `logic` with an embedded SQL/Cypher body; external calls or
non-declarative behaviour → `python`; everything else → plain Vadalog.

### Common steps (all languages)
1. Call `list_data_sources` to find relevant predicates and field schemas.
2. **If no data source backs the entity the user wants to model**, switch to the CSV mock workflow (see the `csv-mock-data` skill and the `create_csv_datasource` tool's mandatory preview-and-confirm gate): in your text response, preview each CSV (filename, columns table, sample-rows table, row count), ask for confirmation, and STOP. After the user confirms, call `create_csv_datasource` (one call per file). Only after CSVs exist do you continue using the returned `bind_annotation`. Never call `create_concept` for an entity that has no datasource yet.
3. Call `list_concepts` to understand what already exists.

### Per-kind conventions
You write every language directly, guided by the language-specific authoring
skill. What is Prometheux-specific is how each concept wires its inputs and
output, and **every kind is grounded with `validate_concept` before saving**:

- **Vadalog (`logic`):** follow the `generate-vadalog` skill (fetch it;
  `vadalog-syntax` holds the full grammar), using the real predicate/field names.
  The code must contain `@output("...")`; the concept name is derived from it.
  A Vadalog program may embed **SQL or Cypher `<-` body rules** to push a read
  down to a relational or Neo4j source and then reason over it (see
  `generate-vadalog`). Validate with `validate_concept` (`concept_type` `logic`)
  and revise on error. For a concept that will run at scale (large tables, or
  vector/LLM calls), also consult the `vadalog-performance` skill.
- **SQL (`sql`):** follow the `author-sql-concept` skill. The tables/sources you
  read (`FROM`/`JOIN`) must be the predicate names of **existing concepts or
  registered datasources** — they are auto-bound as inputs, which drives lineage.
  `concept_name` is the output predicate; alias returned columns clearly. Validate
  with `validate_concept` (`concept_type` `sql`, pass `concept_name`).
- **Cypher (`cypher`):** follow the `author-cypher-concept` skill. The sources you
  `MATCH` must be predicate names of existing concepts or datasources — auto-bound
  as inputs. `concept_name` is the output; alias returned columns clearly. Validate
  with `validate_concept` (`concept_type` `cypher`, pass `concept_name`).
- **Python (`python`):** follow the `author-python-concept` skill. Define `main()`
  returning a list of dicts (or a pandas DataFrame) — its keys/columns become the
  fields. Read an upstream concept with `use_px_concept("name")` (returns a
  DataFrame) and a datasource with `use_px_data("name")`; names must match existing
  ones. `concept_name` is the output. Validate with `validate_concept`
  (`concept_type` `python`).
- **Context (`context`):** follow the `author-context-concept` skill. No body at
  all — pass `concept_config` with either `{"mode": "static", "note_ids": [...]}`
  (ids from `list_context_notes` / `search_context_notes`) or
  `{"mode": "dynamic", "query": "..."}`. It exposes a fixed seven-column note
  table. Validate with `validate_concept` (`concept_type` `context`, empty `definition`,
  and pass `ontology_id` so the pinned ids are checked for real).
- **LLM (`llm`):** follow the `author-llm-concept` skill. The body is a prompt
  template whose `{{concept_name}}` references become input binds — they must name
  existing concepts exactly, or they are dropped and left as literal prompt text.
  Declare `concept_config.output_columns` so the output is a typed table.
  Validate with `validate_concept` (`concept_type` `llm`, prompt as `definition`, and
  pass `ontology_id` so the references are resolved).

### Chaining concepts — reference by exact predicate name
When one concept reads another (its body references an upstream concept), use the
**exact output predicate name** of that upstream concept — character for character,
with no trailing underscore, no truncation, no `_type` suffix. A data source is
referenced by its **placeholder name** (as returned by `list_data_sources`), never
by a made-up variant. Create upstream concepts **before** the concepts that read
them, so the reference resolves.

This is enforced at save time: every body reference must resolve to an existing
concept, a data-source placeholder, an `@bind` input, or an inline fact in
the same program. A dangling reference (e.g. `eventi_anomalie_` when the concept is
`eventi_anomalie`) is **rejected** with a "did you mean …?" message instead of
silently producing a broken concept that fails at run time. If you hit that error,
fix the name to the exact concept/placeholder it names and re-save.

Save time also rejects a `logic` program whose `@output` predicate has **no rule
and no fact** deriving it — a bind declares where data comes from, it does not
define the concept. The fix is to write the rule that produces the output (for a
relational read, a SQL body: `out() <- SELECT … FROM <bound_predicate>.`), not to
remove the `@output`. See `generate-vadalog`.

The one exception is an `llm` concept: its prompt is never parsed, so a
`{{reference}}` that names nothing is **not** rejected — it is dropped from the
inputs and left in the prompt as literal text. That is why `validate_concept` with
an `ontology_id` is mandatory for `llm` concepts: it is the only place the mistake
surfaces.

### Create, run, fix (all languages)
4. Validate the code with `validate_concept` first (pass `concept_type`, plus `concept_name` for `sql`/`cypher`, plus `ontology_id` and `concept_config` for `context`/`llm`) and revise on error. Then call `create_concept`: for `logic` pass the program (omit `concept_type`); for the others pass `concept_type`, `concept_name`, and the body as `definition` — with `concept_config` for `context` (which has no body) and `llm`. Call it immediately if the user asked you to create the concept; if you are proactively suggesting one, present the code first and ask "Shall I create this concept?".
5. **Confirm compute is active BEFORE you run — never fire `run_concept` blindly.** Running against absent or still-`pending` compute produces a **user-visible failed run**, which is exactly what we must avoid. So gate every run: unless a previous execution already succeeded earlier in *this* conversation (proof compute is up), first verify per the `manage-compute` skill — a `user_machines_enabled` machine with `is_active: true`, or `get_machine_status` reporting `started` (only `started` is runnable; `pending` is not); on the user's own Databricks it is `verify_databricks_compute` that decides, and a cluster that is RUNNING but has no engine installed is not runnable either. If none is active, do NOT run: tell the user compute is off and offer to activate one (`activate_machine` is billable — confirm first), then wait until it reaches `started`. Only once compute is confirmed runnable, call `run_concept` to verify the concept executes — validation alone does not guarantee a clean run (bad bind, missing input, runtime error).
6. If run fails (same loop for all languages): **first tell code errors from compute errors.** If the failure is a compute-availability error (`NO_ACTIVE_COMPUTE`, "No active compute resources available", "Failed to communicate with compute resource", or on Databricks `DATABRICKS_CLUSTER_NOT_RUNNING` / `DATABRICKS_PROMETHEUX_NOT_INSTALLED`), the code is fine — do NOT enter the fix loop or count it against your attempts. Stop retrying, resolve compute per the `manage-compute` skill (check/activate a machine and wait for `started`) or `manage-databricks-compute` (start the cluster and install the engine), then run again. Only for genuine code errors: read the error, correct the body yourself following the matching authoring skill (`generate-vadalog`, `author-sql-concept`, `author-cypher-concept`, `author-python-concept`, `author-context-concept`, or `author-llm-concept`), re-check with `validate_concept`, then call `update_concept` with the same `concept_type`/`concept_name` and `run_concept` again (repeat up to 3 times). For a `context`/`llm` concept, pass `concept_config` only if the configuration itself is what you are changing — omitting it preserves the stored one.
7. **When the error hands you the fix, apply that fix verbatim.** Some engine errors do more than name the problem: they render the exact annotation to paste. A Databricks write refused because the target table already exists comes back with the `@bind` for `saveMode=overwrite` and the one for `saveMode=append`, spelled out. Copy the line the error gives you instead of writing one from memory — and remember `update_concept` replaces the **whole** body, so an annotation absent from what you send is an annotation deleted. That is how a fix you already announced disappears from the saved concept. Re-read the concept with `get_concept` and confirm the line is there before you re-run. Where the choice destroys data — `overwrite` replaces the rows and the schema of a table the **user** owns — ask which behaviour they want rather than picking one; the exception is a concept's own result table in the platform's catalog, whose bind is generated with `saveMode=overwrite` already because a re-run recomputes it in full.

### Changing a concept invalidates what depends on it
Editing a concept's body does not just affect that concept: every concept
derived from it was built from logic that no longer exists, so the next run of
any of them rebuilds, all the way down the chain. A save writes nothing onto
them to say so, and nothing removes their stored rows — which is why those rows
are still there to read if you want the last known figures, and why you should
say when they were computed if you do.

You do not have to re-run them one by one. `run_concept` on the **furthest
downstream** concept you care about, with the default `run_mode: "auto"`,
rebuilds everything in its chain that actually moved and reuses the rest — so
one call restores the whole lineage without recomputing the parts that did not
change.

The three run modes, weakest to strongest:

| `run_mode` | Rebuilds | Use it when |
|---|---|---|
| `single` | Only the target — always, even when it is current — over whatever already exists upstream | Iterating on one body — especially an `llm` concept, where a chain of runs costs provider calls — or rerunning a concept whose output can change in ways the platform cannot see, such as one calling an external API |
| `auto` (default) | Whatever has moved; reuses the rest; leaves frozen concepts frozen | Almost always |
| `all` | Everything in the chain, overriding frozen concepts | The user explicitly asked for a full rebuild |

Prefer `auto`. It is the mode that makes re-running safe to reach for: on an
unchanged chain it returns almost immediately with `skipped_execution: true`.
Do not use `all` "to be safe" — it can be very expensive, and it overrides
concepts the user deliberately froze.

`run_mode` is the caller's choice, once per run. Frozen is the other axis: it
is stored on the concept itself by `set_refresh_mode`, so it holds for every
run that reaches it as a dependency, whoever makes it. Freeze a concept whose
inputs are gone or unreliable, or one expensive enough that its consumers
should reuse the last result — see the answer-data-questions skill for when to
suggest it. The opposite setting, `refresh_mode: "always"` ("Always rerun"),
means the concept is never treated as current: `auto` rebuilds it, and what
reads it, wherever it is reached. It is for a body that reads from somewhere
its declared inputs do not cover — see the author-python-concept skill.
`list_concepts` reports each concept's `refresh_mode`.

### Filing a concept in a folder
An ontology can organise its concepts into folders in the explorer tree, and both
`create_concept` and `update_concept` take an optional `group` — the folder name.

Folders are plain labels with no registry of their own: a folder exists exactly as
long as some concept carries its name. So passing a name nobody uses yet creates
that folder, and passing one that is already in use files the concept alongside its
siblings. `list_concepts` reports each concept's `group` (absent when it sits at the
root), which is how you find the folders an ontology already has.

- **Reuse the ontology's own wording rather than inventing a near-duplicate.** Read
  `list_concepts` first and match it character for character — `Ingestion`, not
  `ingestion` or `Ingestion Layer`, which would silently create a second folder.
- Omitting `group` on `create_concept` leaves the concept at the root, which is the
  right default. File a concept when the user asks for it, or when you are building
  a set of concepts that clearly belong together (see `build-solution`) — but don't
  invent a folder for a single concept in an ontology that has none.
- Omitting `group` on `update_concept` keeps the concept where it is, so fixing a
  body never moves it out of the user's folder. Pass `group` only to actually move
  a concept; an empty string moves it back to the root.
- There is no separate rename or delete for a folder: renaming means moving every
  concept in it to the new name, and a folder disappears once its last concept
  leaves. Both are per-concept `update_concept` calls, so confirm with the user
  before a move that touches several concepts.

### Deleting a concept
Use `delete_concept(ontology_id, concept_name)` to permanently remove one concept.
This is a hard delete with no undo, and it deletes exactly one named concept —
there is no "delete all concepts" tool, by design.

- Only call it when the user explicitly asks to delete/remove that concept. Never
  delete a concept as a side effect of another task.
- If you are unsure of the exact `concept_name`, call `list_concepts` first and
  confirm the target with the user before deleting.
- Downstream concepts that read the deleted one will break; if any exist, warn the
  user before proceeding.
- Deleting a concept does not remove its data sources or any schedule/policy that
  referenced it — remove those separately (see `manage-schedules`,
  `manage-data-sources`).
