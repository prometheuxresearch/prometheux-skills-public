---
name: author-context-concept
description: How to author a Prometheux `context` concept — a named, reusable window over stored notes, either static (a pinned note set) or dynamic (a semantic query re-run on every execution) — including finding note ids, the fixed note table it exposes to downstream concepts, and its determinism rules. Whenever unstructured knowledge (notes, policies, pasted emails, ingested documents) must become a node in the lineage graph that other concepts can read, or you need to WRITE or edit a `context` concept — static (a pinned set of notes) or dynamic (a semantic query re-run on every execution). Pair with author-concept for the overall create/run/fix workflow, and manage-context-notes for creating the notes themselves.
---
## Authoring a context concept

A `context` concept is the one kind that computes nothing. It is a **named window
over stored context notes**: running it resolves a set of notes and materializes
them as an ordinary table, so unstructured knowledge becomes a first-class node
other concepts can read, join, and trace lineage through.

Reach for it when knowledge that lives in notes needs to be **used**, not just
remembered: a policy an LLM concept must apply, contract text to extract terms
from, meeting minutes to score risk against. It has **no body** — no Vadalog, no
query, no script. Everything it does is in `concept_config`.

### Static or dynamic — decide first

| | `mode: "static"` | `mode: "dynamic"` |
| --- | --- | --- |
| What it holds | An explicit list of `note_ids` | A semantic `query` |
| Membership | Fixed until someone edits it | Re-resolved on **every** run |
| Determinism | Deterministic (cacheable) | Non-deterministic (never cached) |
| Use when | The exact notes matter and must not drift — a policy, a specific contract set | The *topic* matters and the corpus grows — "payment disputes and late fees" over an inbox of documents |

Choose static when an auditor should see the same rows next month. Choose dynamic
when new notes on the topic should flow in without anyone editing the concept.

### Static mode — pinning notes
1. Find the ids: `list_context_notes` for the project scope (pass `ontology_id`),
   or `search_context_notes` when you know the topic but not the notes. Never
   invent or guess an id.
2. Pass them verbatim in `concept_config.note_ids`.
3. The pins become `derived_from` edges, so each note shows as an input of the
   concept in lineage.

A pin that does not resolve is **not** a run-time error — the concept simply
exposes an empty table and every downstream concept quietly sees zero rows.
`validate_concept` catches it beforehand; use it.

### Dynamic mode — a stored query
1. Pass `concept_config.query` — the natural-language topic, phrased as the thing
   you want retrieved ("payment disputes, overdue invoice escalations, late
   fees"), not as a question.
2. Optional `top_k` (how many notes to retrieve) and `kinds` (restrict to
   `fact`, `document_chunk`, `preference`, `observation` — e.g. `["document_chunk"]`
   to search ingested documents only and ignore hand-written facts).
3. Each run snapshots the notes it retrieved as `derived_from` edges, so the
   lineage shows what the last run actually read.

### The table it exposes
Every context concept, in both modes, materializes the **same seven string
columns** — this is its declared schema, known before the first run:

```
note_id | kind | title | text | source | created_at | folder_path
```

Downstream concepts bind it like any other concept:
- an **`llm` concept** references it as `{{concept_name}}` and receives the notes
  as a readable text window (title + text per note) rather than raw rows — this is
  the most common pairing;
- a **`logic`/`sql`/`python` concept** reads the seven columns as a normal table,
  e.g. to filter by `kind` or join `note_id` against something else.

### Scope: this ontology's notes only
A context concept resolves notes scoped to **its own ontology**. Global notes
are reference material — visible in the Context page, usable by you in
conversation — but they are not resolvable by a concept, in either mode. If the
knowledge must be computable in this ontology, save it as a project-scope note
(see `manage-context-notes`) rather than pinning a global one.

### Validate and save
1. Call `validate_concept` with `concept_type` `context`, an empty `definition`, the
   `concept_config` you are about to save, and the `ontology_id`. Only with the
   `ontology_id` can it check that the pinned ids actually exist; it also rejects a
   dynamic mode with no query, a non-positive `top_k`, and unknown `kinds`.
2. Call `create_concept` with `concept_type` `context`, a `concept_name` (always
   required — there is no `@output` to derive it from), no `definition`, and the
   `concept_config`.
3. Run it with `run_concept` to confirm it returns the notes you expected. A
   static concept returning 0 rows means the pins are wrong; a dynamic one
   returning 0 rows means the query matches nothing in this ontology.
4. On `update_concept`, pass `concept_config` **only when the configuration is
   what you are changing** — omitting it keeps the stored pins or query.

### Worked examples

**Static — a policy an LLM concept will apply.**
```
create_concept(
  ontology_id="p1",
  concept_type="context",
  concept_name="vendor_contracts",
  description="Contract terms and the payment compliance policy, as pinned notes",
  concept_config={"mode": "static", "note_ids": [
      "569d12b5-7dbd-422f-9e4f-9109500c6a34", "a1c9…", "b7e2…"]},
)
```

**Dynamic — a topic over a growing document corpus.**
```
create_concept(
  ontology_id="p1",
  concept_type="context",
  concept_name="vendor_signals",
  description="Retrieves the notes about payment disputes and supply risk on every run",
  concept_config={"mode": "dynamic",
                  "query": "payment disputes, overdue invoice escalations, late fees, supply risk",
                  "top_k": 4,
                  "kinds": ["document_chunk"]},
)
```

### Checklist before saving
- `concept_name` set (required for this kind).
- `mode` chosen deliberately, and it matches whether membership should drift.
- Static: every `note_id` came from `list_context_notes`/`search_context_notes`,
  and the list is non-empty.
- Dynamic: `query` is a topic phrase; `kinds` (if used) are real note kinds.
- The notes are project-scope, not global.
- `validate_concept` passed **with** `ontology_id`.
- You know which downstream concept will consume the window — a context concept
  no one reads is a note, not a concept.
