---
name: author-cypher-concept
description: How to author a Prometheux `cypher` concept — how MATCH node labels/relationship types bind to existing concepts and datasources as inputs, how the output predicate and its RETURN columns are named, worked correct/wrong examples, and the validate-and-revise loop with validate_concept. Whenever you need to WRITE or edit a `cypher` concept. Pair with the author-concept skill for the overall create/run/fix workflow.
---
## Authoring a Cypher concept

You write the Cypher yourself. A `cypher` concept is a `MATCH … RETURN` query that
Prometheux's parser converts into a Vadalog `<-` rule at save time — so the node
labels / relationship types you match and the values you return are what wire the
concept into the knowledge graph. Always ground the query with `validate_concept`
(which runs the real Cypher→Vadalog conversion) and revise on error before saving.

### The task
Translate a requirement into a minimal `MATCH … RETURN` query whose matched
sources are **real predicate names** from the ontology (existing concepts or
registered datasources), returning clearly-aliased values.

### Prometheux-specific wiring (what matters most)
1. **Inputs come from what you `MATCH`.** The node labels and relationship types you
   reference must be predicate names of existing concepts or registered datasources
   — check with `list_concepts` and `list_data_sources` first. They are auto-bound
   as the concept's inputs, which drives lineage. Do not match labels that do not
   exist.
2. **Output name is `concept_name`.** The output predicate is the `concept_name`
   you pass to `create_concept`/`validate_concept`, not something in the Cypher.
3. **Alias every returned value.** Each `RETURN` item's name/alias becomes a field
   of the concept — use explicit aliases (e.g. `RETURN p.name AS personName`).
4. **Keep it read-only.** `MATCH`/`WHERE`/`RETURN` (and `WITH` for aggregation) —
   never `CREATE`/`MERGE`/`DELETE`; a concept only reads.

### Correct vs wrong examples

**1 — Node filter + projection.** "People over 30." Source: node label `person(name, age)`
```cypher
-- CORRECT
MATCH (p:person)
WHERE p.age > 30
RETURN p.name AS personName, p.age AS age
```
Wrong: `MATCH (p:People)` — the label must be the real predicate `person`; and
`RETURN p.name, p.age` without aliases yields weakly-named fields.

**2 — Relationship traversal.** "Customers and the products they bought." Sources: `customer(name)`, relationship `bought`, `product(sku, title)`
```cypher
-- CORRECT — the matched relationship type `bought` is a real input predicate
MATCH (c:customer)-[:bought]->(pr:product)
RETURN c.name AS customerName, pr.title AS productTitle
```
Wrong: matching `-[:purchased]->` when the relationship predicate is `bought`.

**3 — Aggregate.** "Number of products bought per customer." Sources as above
```cypher
-- CORRECT
MATCH (c:customer)-[:bought]->(pr:product)
RETURN c.name AS customerName, count(pr) AS productCount
```

### Requirements checklist before saving
- Every matched label / relationship type is a real existing predicate.
- Every `RETURN` item is aliased → becomes a named field.
- Read-only query, minimal and focused on the requirement.
- You know the `concept_name` you will save under (the output predicate).

### Validate and revise (mandatory)
1. Write the query following the rules above.
2. Call `validate_concept` with `concept_type` `cypher`, the query as `definition`, and
   the `concept_name` (required — the parser uses it to build the Vadalog rule).
3. If it returns an error, read the message (unknown label? bad return? syntax?),
   fix the query, and validate again (up to ~3 attempts).
4. Only then save with `create_concept`/`update_concept` (`concept_type` `cypher`,
   `concept_name`, body as `definition`). After saving, run `run_concept` to
   verify it executes — a query that converts can still fail at run time. If the
   run fails, revise inline and `update_concept` (repeat up to ~3 times) — the
   same loop as the other languages.
