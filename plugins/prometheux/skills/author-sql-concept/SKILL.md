---
name: author-sql-concept
description: How to author a Prometheux `sql` concept — how FROM/JOIN sources bind to existing concepts and datasources as inputs, how the output predicate and its fields are named, worked correct/wrong examples, and the validate-and-revise loop with validate_concept. Whenever you need to WRITE or edit a `sql` concept. Pair with the author-concept skill for the overall create/run/fix workflow.
---
## Authoring a SQL concept

You write the SQL yourself. A `sql` concept is a `SELECT` query that Prometheux's
parser converts into a Vadalog `<-` rule at save time — so the tables you read and
the columns you return are what wire the concept into the knowledge graph. Always
ground the query with `validate_concept` (which runs the real SQL→Vadalog
conversion) and revise on error before saving.

### The task
Translate a requirement into a minimal `SELECT` query whose `FROM`/`JOIN` sources
are **real predicate names** from the ontology (existing concepts or registered
datasources), and whose returned columns are clearly aliased.

### Prometheux-specific wiring (what matters most)
1. **Inputs come from `FROM`/`JOIN`.** Every table you reference must be the
   predicate name of an existing concept or a registered datasource — check with
   `list_concepts` and `list_data_sources` first. These references are auto-bound
   as the concept's inputs, which is what drives lineage. Never invent a table
   name that does not exist.
2. **Output name is `concept_name`.** The output predicate is the `concept_name`
   you pass to `create_concept`/`validate_concept` — it is NOT taken from the SQL.
3. **Alias every returned column.** The `SELECT` list column names/aliases become
   the concept's field names. Use explicit, snake_case-free aliases (e.g.
   `AS customerName`) so the resulting fields are named, not positional.
4. **Keep it a single `SELECT`.** No DDL, no multiple statements — one query that
   produces the concept's rows.

### Correct vs wrong examples

**1 — Projection + filter.** "High-value customers." Sources: concept `customer(name, country, revenue)`
```sql
-- CORRECT
SELECT name AS customerName, revenue AS revenue
FROM customer
WHERE revenue > 1000000
```
Wrong: `SELECT name, revenue FROM customers` — `customers` is not a real predicate
(the concept is `customer`), and unaliased columns give weakly-named fields.

**2 — Join.** "Orders with their customer's country." Sources: `orders(orderId, customerName, amount)`, `customer(name, country, revenue)`
```sql
-- CORRECT — the shared join key ties the two input predicates together
SELECT o.orderId AS orderId, o.amount AS amount, c.country AS country
FROM orders o
JOIN customer c ON o.customerName = c.name
```
Wrong: joining on a table `clients` that does not exist, or omitting aliases so the
output fields are ambiguous.

**3 — Aggregate.** "Total order amount per country." Sources: `orders(orderId, customerName, amount)`, `customer(name, country, revenue)`
```sql
-- CORRECT
SELECT c.country AS country, SUM(o.amount) AS totalAmount
FROM orders o
JOIN customer c ON o.customerName = c.name
GROUP BY c.country
```

A filtered `SELECT` that projects only the needed columns is also the
Prometheux-preferred way to preload data for a downstream `logic` concept over a
large table — see the `vadalog-performance` skill for that pattern.

### Requirements checklist before saving
- Every `FROM`/`JOIN` source is a real existing concept or datasource predicate.
- Every returned column has a clear alias → becomes a named field.
- A single `SELECT` statement, minimal and focused on the requirement.
- You know the `concept_name` you will save under (the output predicate).

### Validate and revise (mandatory)
1. Write the query following the rules above.
2. Call `validate_concept` with `concept_type` `sql`, the query as `definition`, and the
   `concept_name` (required — the parser uses it to build the Vadalog rule).
3. If it returns an error, read the message (unknown source? bad column? syntax?),
   fix the query, and validate again (up to ~3 attempts).
4. Only then save with `create_concept`/`update_concept` (`concept_type` `sql`,
   `concept_name`, body as `definition`). After saving, run `run_concept` to
   verify it executes — a query that converts can still fail at run time. If the
   run fails, revise inline and `update_concept` (repeat up to ~3 times) — the
   same loop as the other languages.
