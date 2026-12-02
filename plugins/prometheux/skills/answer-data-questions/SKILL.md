---
name: answer-data-questions
description: How to answer a question ABOUT existing data (counts, distinct values, aggregates, filtered lookups) by reading or querying a concept window, instead of dumping rows or creating throwaway concepts. When the user asks a question about existing data (how many, list distinct, count by, average, top-N, show/filter rows) rather than asking to build or save something.
---
## Answering questions about data

Concepts are the analytical window onto data. Answer questions by reading or
querying a concept - never by dumping rows to eyeball them, and never by
creating a new concept just to filter or count.

### The access model
- **Ontology** tells you what the data means and how entities relate - use it to
  understand structure without reading rows.
- **Concepts** are the governed windows onto data. All actual values you reason
  over come through a concept (`fetch_concept` / `query_concept`).
- **Datasources** are discovery only: `list_data_sources` (what exists + field
  schemas) and `preview_data_source` (a small bounded peek). That is the ceiling
  for raw data - there is no ad-hoc SQL over a raw datasource.

### Compute is required
`run_concept`, `query_concept`, `fetch_concept`, and `preview_data_source` all
execute on the user's compute and fail without it. If nothing has run
successfully yet in this conversation, make sure compute is ready before you
start — an active machine (see the `manage-compute` skill), or a RUNNING
Databricks cluster with the engine installed (see `manage-databricks-compute`).
If a read fails with a compute error
(`NO_ACTIVE_COMPUTE`, "No active compute resources available", "Failed to
communicate with compute resource", or on Databricks
`DATABRICKS_CLUSTER_NOT_RUNNING` / `DATABRICKS_PROMETHEUX_NOT_INSTALLED`), that
is a compute problem, not a query problem — don't rewrite the query or retry
blindly; fix compute first, then retry.

### Is the stored answer still good?
Reads never recompute. `fetch_concept` and `query_concept` return whatever was
stored by the last run, so a concept whose upstream data has moved will answer
confidently with out-of-date figures.

`list_concepts` tells you two things about each concept, and neither is a
judgement about whether its rows are still current:

- **`built`** — whether a run finished and left rows that can be read. It is
  false when nothing has ever run, and also when a rebuild started and did not
  finish: there are rows in that case, but they are part old table and part new,
  so they are not safe to read. Treat an absent `built` the same as false.
- **`last_run_at`** — when that run finished. This is what you quote when you
  report figures from a read.

**Nothing tells you the stored rows are current without running the concept,
and that is not a gap to work around.** Whether they are current depends on the
parameter values you would run with and on the state of the data sources, and
establishing it means contacting those sources — which is most of the work of a
run. `run_concept` with `run_mode: "auto"` does exactly that: it contacts the
sources, reuses every result it can still show is valid, and rebuilds only what
actually moved. On an unchanged chain it returns almost immediately with
`skipped_execution: true`.

So the rule is simple:

- The answer must be current -> `run_concept` (`auto`), then read.
- The answer may be as of the last run -> read it if `built`, and say when it
  was last computed, using `last_run_at`.
- `built` is false -> run it first regardless; there is nothing to read.

**When in doubt, run.** The cost of a needless `auto` run is small — it reuses
what it can — and the cost of answering from stale data is a wrong answer the
user has no way to detect.

**Two kinds of concept are never worth "checking" before you run.** An `llm`
concept generates its output, so matching inputs do not imply an unchanged
result; and some sources only support change detection that can miss an edit in
place. In both cases no amount of asking settles anything. Decide on the merits:
run when the answer must be current, otherwise read and say when it was last
computed.

**Freezing is the durable answer to a chain that rebuilds for no reason.** If a
concept is rebuilt on every `auto` run — you will see `skipped_execution: false`
coming back each time even though nobody has changed anything — the usual cause
is a source whose changes cannot be detected reliably, so nothing downstream of
it can ever be shown to be reusable. `set_refresh_mode` with
`refresh_mode: "checkpoint"` on the concept that reads that source stops it: the
frozen concept keeps the output it last produced, and the rest of the chain is
judged on its own evidence.

Suggest it when the source cannot support better change detection and the data
moves rarely — a MariaDB server without row-count statistics enabled is the
usual case — or when a concept is expensive enough that its consumers should
reuse the last result. A frozen concept is still rebuilt by running it
directly, or by `run_mode: "all"`; it is only left alone when reached as
somebody else's dependency. Freezing is a deliberate choice about someone's
data: propose it and say what it means, rather than applying it unasked.

("Frozen" here has nothing to do with an ontology snapshot, which the
manage-ontology-versions skill also calls a checkpoint.)

The other direction is `refresh_mode: "always"` ("Always rerun"): a concept
whose code reads from somewhere the platform cannot track — an API alongside
its declared inputs — is set to it so `auto` never serves its old rows. Such a
concept, a python concept that declares no input, and everything reading
either through no frozen concept come back `skipped_execution: false` on every
run. That is by design, not a fault: check `refresh_mode` in `list_concepts`
before suggesting a fix. If the user wants the last rows kept instead, freezing
is the answer.

Only reach for the other modes deliberately: `"all"` rebuilds everything and
overrides frozen concepts (expensive — use it when a full rebuild was asked
for), and `"single"` rebuilds the target and nothing else, even when it is
current, leaving whatever already exists upstream however stale it is. Use
`"single"` when the target's output may have changed in a way the platform
cannot see — code that calls an external API, for instance — and `auto`
reports it as current.

If you do answer from stale or unknown data — because a rebuild is too
expensive or the user wants the last known figures — say so, and give the
timestamp.

### Decision procedure
1. Identify the target. Call `list_concepts` (and `get_concept` for fields). If
   the data you need is a concept, continue; if it only exists as a raw
   datasource, window it first (step 4).
2. Decide whether to run (see "Is the stored answer still good?" below). If the
   answer has to be current, `run_concept` with `run_mode: "auto"` — it reuses
   what is still valid and rebuilds only what moved, so this is cheap on an
   unchanged chain. If the figures may be as of the last run, read directly when
   `built` is true and quote `last_run_at`. If `built` is false there is nothing
   to read, so run it first either way.
3. Choose the read. The dividing line is whether the answer changes the SHAPE of
   the data:
   - **Rows out (retrieval: show / list / filter / sort / page)** -> `fetch_concept`.
     Filter with `params` (`{column: value}` equality) and/or `column_filters`
     (operator-based: `equals`, `not_equals`, `in`, `not_in`, `greater_than`,
     `less_than`, `greater_than_or_equal`, `less_than_or_equal`, `starts_with`,
     `ends_with`, `contains`, `is_null`, `is_not_null`; each `{position, value,
     operator}` with a 0-based column index). Sort with `order_by`, page with
     `page`/`page_size`. Example: "companies with KYC pending" -> `fetch_concept`
     with `params={"Kyc_status": "pending"}`. Do NOT write SQL for filtered row
     retrieval.
     - **"Any of a list" on ONE column**: pass a SINGLE `column_filter` with an
       ARRAY `value` — never stack multiple filters (they AND together and match
       nothing). `equals`/`in` + array -> `IN (...)`; `contains`/`starts_with`/
       `ends_with` + array -> matches any. Example: names containing alpha OR beta
       OR gamma -> `column_filters=[{"position": 1, "operator": "contains",
       "value": ["alpha","beta","gamma"]}]`.
   - **Answer out (reshaping: DISTINCT / counts / GROUP BY / aggregates
     (SUM/AVG/MIN/MAX) / HAVING / computed columns / top-N-by-aggregate)** ->
     `query_concept` with a single read-only SQL SELECT that references the
     concept by name in `FROM` (e.g.
     `SELECT vendor_name, COUNT(*) FROM molecules GROUP BY vendor_name`). It is
     SELECT-only and auto-capped - do not try to mutate data.
   - **The answer needs MORE THAN ONE concept** (a join/combination across
     concepts) -> this is no longer a one-off read. Create a concept that
     expresses the combination (via the `author-concept` skill, with proper
     lineage), then read/query that concept. `query_concept` targets a single
     concept only.
4. If the data is only a raw datasource (no concept yet): create **one** reusable
   **window** concept over it (a simple `sql` view such as
   `SELECT * FROM <datasource_predicate>`), run it, then query/fetch that concept.
   This window is durable and reusable - it is not the throwaway-per-question
   anti-pattern.
5. If a filtered read finds nothing (no rows, or a count of 0), check the filter
   value before answering "none". A value written from the user's wording
   (`'Italy'`) often misses one the data codes or spells differently (`'IT'`):
   `SELECT DISTINCT <column> FROM <concept>` shows what the column holds. Fix
   the value and read again; if it matches, zero is the answer. The tool result
   carries a `next_step` saying the same when this happens.

### Do not
- Do not create a new concept just to filter, count, or answer a single-concept
  question (that is what `query_concept`/`fetch_concept` are for).
- Do not write SQL (`query_concept`) for plain filtered/sorted row retrieval -
  use `fetch_concept` with `params`/`column_filters`/`order_by`. Reserve
  `query_concept` for answers that aggregate or reshape.
- Do not preview or fetch large row sets to count/distinct them manually - push
  that into `query_concept`.
- Do not run SQL against a raw datasource - window it as a concept first.
- Do not attempt a multi-concept join in `query_concept` - create a concept for
  that instead.
- Do not treat a non-zero `row_count` as "the answer is current" - it is what
  the last run produced, and `last_run_at` says how long ago that was. Quote it
  whenever you answer from a read.
- Do not use `run_mode: "all"` or `"single"` to find out whether a concept is
  current - both rebuild the target regardless, which pays for the very thing
  you were checking whether you needed, and `"single"` also leaves its upstream
  alone however old. `auto` checks before it rebuilds, which is the question you
  were asking.
- Do not reach for `run_mode: "all"` to be safe. `auto` already rebuilds
  whatever actually moved; `all` rebuilds the entire chain and overrides frozen
  concepts, which can be very expensive.

### After answering
If an ad-hoc `query_concept` answer is clearly worth keeping (the user will reuse
it, it should feed an app, or it should recompute over time), offer to
persist it as a concept via the `author-concept` skill.
