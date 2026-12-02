---
name: csv-mock-data
description: Formatting and value rules for building rows passed to create_csv_datasource (predicate naming, column types, caps), plus how to author illustrative output facts inline. When you are about to build CSV mock data for create_csv_datasource (alongside its mandatory in-text preview; the app's authorization control is the confirmation), or when the user wants to see the sample facts a concept would produce.
---
## CSV mock data — schema and value rules

When you build the rows for `create_csv_datasource` (the tool description defines the mandatory in-text preview; the app's authorization control provides the confirmation), follow these:

- `predicate_name` must be lowercase snake_case (e.g. `customer`, `monthly_sales`). It becomes both the filename stem and the Vadalog predicate.
- Each column has a `type` from: `string`, `int`, `float`, `bool`, `date`.
- `date` values must be ISO `YYYY-MM-DD`. `bool` values must be `true`/`false`. `int`/`float` must be plain numbers.
- Keep string cells free of newlines and tabs — the CSV inference pipeline expects single-line cells.
- Use UTF-8 characters freely, but avoid emojis or unusual Unicode unless the user asks.
- Hard caps enforced by the tool: 100 rows, 20 columns. Aim for **5–30 rows** in most cases. If the user asks for "lots of data" or "a big dataset", explain the cap and ask whether they want a small mock for illustration or want to connect a real data source instead.
- Vadalog facts are only acceptable when the user explicitly opts out ("use facts", "don't create a file", "inline the data") or when the values are structurally part of a Vadalog rule (e.g. a small enum of constants used in a join), not a dataset.

## Sample facts

There is no separate fact-generator tool — you author sample facts yourself.

- **Input / mock data:** always prefer `create_csv_datasource` (above). It persists a real datasource with a `@bind` annotation, so a concept can actually read it. Do not hand-write input facts unless the user explicitly opts out.
- **Illustrative output facts** ("show me what this concept would produce"): author them inline as Vadalog ground atoms, using the concept's real field names and types. This is a demonstration, not a datasource — do not create a file for it. Keep it small (a handful of representative rows).
  - Write one fact per line, terminated with `.` — e.g. `high_score("acme", 0.92).`
  - Match the head predicate's arity and field order exactly; quote strings, leave numbers unquoted, use ISO `YYYY-MM-DD` for dates.
  - Ground the facts with `validate_concept` (`concept_type` `logic`) so they parse before you show them.
