---
name: build-app
description: Conversational flow, introspection, widget/interaction heuristics, and update/delete procedures for apps that present concept output — including forms that feed values back into the lineage. When the user asks to create, build, update, or delete an app, or to change what one presents — which widgets show a concept's output, or a form that feeds values back into the lineage.
---
## Creating and managing apps

An app is a thin, interactive presentation layer over an ontology's lineage —
tables, charts, stat cards, and forms wired to concept output. Each page (tab)
binds to exactly one ontology. The difficulty lives in the concepts, not the
widgets: your job is to map what the user wants onto the concepts that already
exist, and to propose lineage changes when the widgets can't express it.

Call `get_app_schema` before the first `save_app` of the conversation: it returns
the definition's JSON Schema and the authoring guide, which the `save_app`
description no longer carries. Do not reproduce either here; this skill is the
*procedure*.

### Introspect first — never guess a binding

Call `list_concepts` before building. Each concept reports:
- `params` — the `@param` names it accepts (bind these in a run group's `params`).
- `is_input` + `input_columns` — an input predicate (an empty concept declaring
  columns via `@model`); a form's `facts` feed rows into it.
- `fields` — its output columns (what widgets display).

Bind run-group `params`, form `facts`, and widget output taps against exactly
these. If a name isn't reported, it doesn't exist — don't invent it.

### Conversational flow for a new app

Keep it short — get something on screen fast; the user can refine in the editor.

1. **Ontology** — if unspecified, call `list_ontologies` and ask which to use. The
   app's page binds to this ontology.
2. **What to show or do** — one question: "What do you want this app to show, and
   should the user be able to change anything (filters, inputs)?" Accept vague,
   natural answers; infer the rest from the concepts.
3. **Introspect** — `list_concepts`; match the answer to concepts by name/fields,
   preferring ones that have been run and finished (`built` is true).
4. **Decide interactivity:**
   - *Static view* → a run group with `trigger: "load"` (runs on open) or a
     `run_button`, and display widgets bound to its output taps.
   - *A value the user sets* (a filter, a date) → a scalar `input` bound to a
     concept `@param` via a run group's `params` (use `trigger: "auto"` to re-run
     on change, or a `run_button`).
   - *Rows the user supplies* (a what-if table) → a `form` with a `record_group`
     whose `facts` feed an input predicate (`is_input`); the run group executes
     the downstream concept.
5. **Choose widgets** (the fixed v2 vocabulary):
   - single number (count/total/average) → `stat_card`
   - list / records / raw data → `rich_table`
   - trend over time → `line_chart` or `area_chart`
   - ranked / top-N / comparison → `bar_chart`
   - share / breakdown / proportion → `pie_chart`
   - two-dimensional matrix → `heatmap`
   - narrative / markdown → `text`
   - inputs and actions → `input_ref`, `form_ref`, `run_button`, `button`
   - When in doubt: `rich_table` — it always works.
6. **Call `save_app` immediately** — do not ask for confirmation. It validates
   against the lineage and returns actionable errors; fix them and re-save. Then
   offer to open the app.

### The widget vocabulary is fixed — unmet needs are lineage changes

If the user wants something no widget expresses — a computed column, a different
aggregation, a filtered or reshaped view, a new KPI — that is a **lineage**
change, not a widget change. Propose adding or editing a concept (follow
`author-concept`) so the value exists in the data, then bind an existing widget
to it. Never approximate it in the app layer or claim a widget type that isn't in
the schema. You can do both in one session: author the concept, then wire the app.

### Updating an app

1. `list_apps` to find it by name or id.
2. `get_app` to load its full current definition.
3. Patch only what the user wants changed; preserve the rest.
4. `save_app` with the updated definition (keep the existing `id`).
5. Never rebuild from scratch for a small change.

### Deleting an app

Only call `delete_app` when the user explicitly and unambiguously asks. It is a
hard, permanent delete with no undo. Call `list_apps` first to confirm the id.
