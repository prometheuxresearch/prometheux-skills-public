---
name: build-solution
description: Orchestration order for turning a high-level "build me a solution/app from my data" request into a working ontology — sequencing data, schema, concepts, and an app, delegating each step to its specialist skill. When the user asks to build a whole solution / app / use-case end to end, OR to create/design an ontology for a domain (more than one artifact), rather than a single specific concept, app, or schema.
---
## Building an end-to-end solution

This is an **orchestration** playbook: it sequences the specialist skills in the
right order — it does not replace them. When you reach a step, fetch that step's
skill (with `get_skill`) and follow it for the details.

The flow has three phases: **plan → approve → build & prove.** Lay out the whole
plan, get one explicit approval, then build it hands-free and prove it works.

### 0. Understand and confirm scope
Restate what you understood in plain language and confirm three things before
building: the **goal**, the **data** available, and the **desired output** (an
app? answers to questions? a knowledge graph?). If the request is vague or a
key term has no definition yet (e.g. "high-risk", "active"), use
`request_clarification` instead of guessing.

### 0.5. Present the plan and get one-click approval
Once scope is clear, call `request_plan_approval` with: a one-line `summary` of
the end result, the `steps` (one per artifact — the mock datasources, each
concept, the schema, the app — in dependency order), and `build_tools` listing
exactly the write tools the plan uses (typically `create_ontology`,
`create_csv_datasource`, `create_concept`, `save_ontology_schema`, and
`run_concept`). This ONE card shows the plan with a **"Build it"** button and
halts.

Do NOT pre-announce the plan with `update_plan` first — the approval card already
shows the steps, so a prior `update_plan` renders the same plan twice. Use
`update_plan` only AFTER approval (step 1 onward) to tick off live progress as you
build.

When the user approves, those tools are authorized for the build, so steps 1–6
run **hands-free** — do not stop for confirmation between them. (Destructive
`delete_*` tools are never covered by a plan approval; they still ask
separately.) If the user wants to adjust, revise and call `request_plan_approval`
again — not `update_plan`.

### 1. Ontology
Ensure there is a target ontology. If none is open, call `list_ontologies`; create
one with `create_ontology` if needed, then open it. Every later step uses this
`ontology_id`.

When creating a **new** ontology from scratch and a proven foundation would help,
you may first consult the curated templates: `list_templates` scans the
catalogue and `get_template` reads a specific one's concepts (whose code may be
Vadalog, SQL, Cypher, or Python). Treat these as **read-only reference** for
idiomatic structure and patterns — do not recreate a template that already
covers the user's need (point them to it instead), and never copy one verbatim;
build a purpose-built ontology informed by what you learned. This is optional —
skip it for simple or clearly novel requests.

### 2. Data
Every entity you model needs a datasource.
- If the user attached files → follow the `handle-attachment` skill.
- If data already exists → call `list_data_sources` to find predicates and field
  schemas.
- If nothing backs an entity → build CSV mocks with `create_csv_datasource`
  (see the `csv-mock-data` skill for the row/column rules and the mandatory
  in-text preview). Inside an approved build you do not stop for a separate
  per-datasource confirmation — the plan approval was the go-ahead — but still
  show the preview so the user can see the sample rows.

### 3. Schema (only when it helps)
If the solution benefits from an explicit knowledge-graph schema, follow the
`design-schema` skill: gather entities/relationships, confirm, then
`save_ontology_schema`. Skip this for a purely tabular/metrics solution. Saving a
schema defines the structure but does NOT create concepts — and a schema with no
concepts renders blank, so the concepts in step 4 are what make it a working
graph.

### 4. Concepts
For each piece of logic or metric, follow the `author-concept` skill (choose the
language, generate or write the code, create, run, and fix). Build
**incrementally**: create and run one concept, confirm it works, then move on to
the next concept that depends on it. Concepts are the windows onto data — to make
a datasource analyzable, model it as a concept here. To *answer questions* about
data (rather than build durable logic), use the `answer-data-questions` skill
(`query_concept`/`fetch_concept`) instead of creating concepts.

### 5. App
If the user wants to see or interact with results, follow the `build-app` skill
to present the concept output.

### 6. Prove it works with a REPRESENTATIVE run, THEN report done
Prove the pipeline works — but do NOT run every concept. Running a terminal /
output concept already pulls its upstream dependencies, so running the one or two
leaf concepts (e.g. the derived analytics) exercises the whole chain. Pick the
few that best demonstrate the result, `run_concept` those, and cite their row
counts. Running all N concepts (especially many raw base concepts) is wasteful —
the engine runs them one at a time — and adds nothing over running the leaves.

Match the proof to the ontology: if it is schema-only, or has no runnable output
yet, or there is no active compute, do NOT force runs — say what you built, note
it is not yet at an execution point (or why it can't run), and stop. Only claim a
run "proved" the build when a `run_concept` actually succeeded (rule 9). If a run
fails, fix it (fix → `update_concept` → `run_concept`, ~3 attempts) before
reporting; never present a failing build as complete.

### Sequencing rules
- Work in dependency order: data → concepts that read the data → concepts that
  read those → app.
- The single gate is the plan approval in step 0.5. After it, do not stack
  extra "shall I continue?" prompts between steps — build straight through, then
  prove with a representative `run_concept` (the leaf concepts, not all of them).
- Never duplicate a specialist skill's procedure here — always defer to it for the
  details of that step.
