---
name: author-llm-concept
description: How to author a Prometheux `llm` concept — a generative node whose body is a prompt template, with `{{upstream}}` references becoming real input binds, declared output_columns turning the response into a typed table, per-concept provider/model/temperature and named connections, plus the guard pattern for using its output safely. Whenever a step in a pipeline needs a language model — extracting structured fields from text, classifying or scoring rows, summarising — or you need to WRITE or edit an `llm` concept, including its prompt template, its declared output columns, or its provider/model/temperature. Pair with author-concept for the overall create/run/fix workflow.
---
## Authoring an LLM concept

An `llm` concept is a generative step that behaves like every other concept: it
has inputs, a declared output schema, a materialized table, and a place in
lineage. Its **body is a prompt template**, stored verbatim and never parsed as
code. Running it substitutes each `{{reference}}` with that upstream's output,
makes **one** model call, and writes the result as a typed parquet table
downstream concepts read normally.

Reach for it when the transformation genuinely needs language understanding —
reading contract prose into fields, scoring free text, classifying rows by
meaning. Do **not** use it for work a query does deterministically (filtering,
joining, aggregating): that belongs in `logic`/`sql`, which is cheaper, exact, and
reproducible.

### The prompt is the body, and its references are the wiring
`{{concept_name}}` placeholders are not text substitution alone — each reference
that names a real concept becomes an **input bind and a lineage edge**, exactly
like a `use_px_concept(...)` call in a Python concept. So:

- Reference by the **exact output predicate name** of an existing concept,
  character for character (`list_concepts` shows them). Create the upstream first.
- A reference that matches nothing is **silently dropped from the inputs** and
  left in the prompt as the literal text `{{typo}}` — the model then reasons over
  a placeholder instead of your data, and the run "succeeds". This is the single
  most common way an LLM concept goes wrong; `validate_concept` with a
  `ontology_id` is what catches it.
- A `context` upstream is substituted as a readable text window (each note's
  title and text); a tabular upstream is substituted as JSON-lines records.
- **Every reference is capped at `row_limit` (100 by default)** — rows for a
  tabular upstream, notes for a `context` one. Beyond the cap the prompt carries
  an omission marker that only the model reads, so a concept over a large
  upstream is reasoning about a *sample* unless you raise
  `concept_config.row_limit`. A run reports what it actually sent per reference,
  so check that before trusting an answer that claims to cover everything.
- A reference repeated in the prompt is substituted at every site but sent
  once-per-site — the same table can reach the model twice.
- A concept cannot reference itself.

Write the prompt as an instruction to a data-processing engine: say what to
extract or decide, name the fields, and state what to do when a value is absent.

### Declared columns turn prose into a table
- **With `output_columns`** (`[{"name": …, "type": …}]`) the model is held to a
  JSON-array contract, each object is coerced to the declared types, and the
  concept's table has exactly those columns. One malformed response gets one
  corrective retry, then the run fails loudly. Types: `string` (default), `int`,
  `double`, `boolean`.
- **Without `output_columns`** the concept is a plain generation: a single
  `response` string column with one row.

Declare columns whenever the output feeds another concept. Ask for a
**confidence** column (`double`) on any extraction, so a downstream rule can
filter on it — see the guard pattern below.

### Per-concept model settings
All optional, all in `concept_config`, all overriding the user's defaults for this
concept only:

- `temperature` — use **0** for extraction and classification. Anything above 0 is
  for generation where variation is wanted.
- `provider` / `model` — pin a specific model when the task needs it (a stronger
  model for hard extraction, a cheaper one for bulk classification).
- `connection` — the name of a saved LLM connection from the user's settings
  (provider, model and credentials in one). Only name a connection the user
  already has: a concept pinned to a missing one **fails at run time** rather than
  quietly running on other credentials. If the user asks for a provider they have
  not configured, tell them to add it under Settings › Model first.
- `max_tokens` — raise it when many rows are expected (default is sized for a few
  thousand tokens of output).
- `row_limit` — how much of *each* referenced upstream the prompt carries (rows,
  or notes for a `context` upstream). Raise it when the task is "over all of X"
  rather than "over a sample of X"; leave it alone when the prompt asks for a
  judgement that a sample supports.

Both token budgets are clamped server-side (`max_tokens` and `row_limit`), so ask
for what the task needs rather than a large round number: a request over the
ceiling is silently reduced to it, and one that is unusable (zero, negative,
non-numeric) falls back to the default. If a concept genuinely needs more than the
ceiling allows, that is a sign to split the work across rows or concepts.

### Always non-deterministic
An `llm` concept never serves from cache and re-runs on every execution, by
design: matching inputs do not imply an unchanged output when the output is
generated, so nothing can vouch for the stored rows. A run therefore rebuilds
it even when nothing upstream has moved, and never comes back
`skipped_execution: true`. That is expected for an `llm` concept, not a problem
to fix — read its stored rows when the last generation is good enough, re-run
when it is not.

Downstream deterministic concepts are what make its output usable — which is
the guard pattern:

> `vendor_contracts` (context) → `contract_terms` (llm, confidence column) →
> `late_payment_violations` (logic: `DaysToPay > MaxDays, Confidence >= 0.8`)

The model proposes; a Vadalog rule decides. Prefer this over trusting the model's
own judgement inside the prompt.

Re-running always costs a provider call, which is why running the whole ontology to
test one prompt is the wrong move: call `run_concept` on the concept itself with
`run_mode: "single"`, which rebuilds only this concept over the upstream results
that already exist and cannot fan out into a chain of provider calls. On
a free plan, runs charged to Prometheux credentials are capped per month; a run
that reports the cap has been reached is not a bug to work around — the user
either waits for the reset or configures their own LLM connection, which is
uncapped because it is their own key.

### Validate and save
1. Call `validate_concept` with `concept_type` `llm`, the prompt as `definition`, the
   `concept_config`, **and** the `ontology_id` — without the ontology it cannot
   resolve `{{references}}` and will not tell you about a typo. It also rejects a
   nameless or duplicated output column and a non-numeric `temperature`.
2. Call `create_concept` with `concept_type` `llm`, a `concept_name` (always
   required), the prompt as `definition`, and the `concept_config`.
3. `run_concept` to verify. If the response breaks the contract twice the run
   fails with the response head in the message — usually the prompt needs to be
   firmer about returning only the JSON array, or a column name in the prompt
   disagrees with `output_columns`.
4. On `update_concept`, omit `concept_config` when you are only editing the
   prompt: the stored columns, provider and connection are then preserved.

### Worked examples

**Extraction from a context concept, into typed columns.**
```
create_concept(
  ontology_id="p1",
  concept_type="llm",
  concept_name="contract_terms",
  definition=(
    "From the vendor contract notes below, extract one row per vendor.\n\n"
    "{{vendor_contracts}}\n\n"
    "For each vendor give: vendor (the company name exactly as written), "
    "max_days (the agreed payment window in days, as an integer), "
    "penalty_rate (the late-payment penalty as a decimal, 0 if none), "
    "confidence (0-1, how certain you are of max_days). "
    "Use null for anything the text does not state."),
  concept_config={
    "output_columns": [
      {"name": "vendor", "type": "string"},
      {"name": "max_days", "type": "int"},
      {"name": "penalty_rate", "type": "double"},
      {"name": "confidence", "type": "double"}],
    "temperature": 0},
)
```

**Scoring a dynamic window with a specific provider.**
```
create_concept(
  ontology_id="p1",
  concept_type="llm",
  concept_name="vendor_risk",
  definition=(
    "Score each vendor's payment risk from these retrieved notes.\n\n"
    "{{vendor_signals}}\n\n"
    "Return one row per vendor mentioned: vendor, risk_score (1-5 integer, "
    "5 = severe), reason (one sentence), risk_confidence (0-1)."),
  concept_config={
    "output_columns": [
      {"name": "vendor", "type": "string"},
      {"name": "risk_score", "type": "int"},
      {"name": "reason", "type": "string"},
      {"name": "risk_confidence", "type": "double"}],
    "connection": "openai-demo",
    "temperature": 0},
)
```

### Checklist before saving
- `concept_name` set (required for this kind).
- Every `{{reference}}` is the exact name of a concept that already exists.
- The prompt names the same fields as `output_columns`, in the same words.
- `output_columns` declared if anything downstream reads this, with a confidence
  column on extractions.
- `temperature: 0` unless variation is genuinely wanted.
- `connection` only if the user has that connection saved.
- `validate_concept` passed **with** `ontology_id`.
- An LLM step is really warranted — a query would not have done it deterministically.
