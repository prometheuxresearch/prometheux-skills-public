---
name: generate-vadalog
description: How to author correct, minimal Vadalog code directly from a natural language requirement — variable rules, the one-output-per-task rule, worked correct/wrong examples, and the validate-and-revise loop. This is the procedure to follow whenever you write a `logic` (Vadalog) concept. Whenever you need to WRITE Vadalog code (a new `logic` concept, or editing one). Fetch this together with the `vadalog-syntax` skill, which holds the full grammar. For "show me an example" style requests, prefer `search_vadalog_docs` first.
---
## Generating Vadalog

You write Vadalog directly — there is no external generator. Author the program
here, then **always** ground it with the `validate_concept` tool (a real parser
compile; `concept_type` defaults to `logic`) and revise on error. For the full
grammar (annotations, data types, aggregation, negation, post-processing), fetch
the `vadalog-syntax` skill.

### The task
Translate a natural language requirement into correct, minimal Vadalog, using
the real predicate and field names from the ontology's data sources and concepts.

### Variable rules (the mistakes that matter most)
1. Variables are PLACEHOLDERS that bind to values from predicates.
2. Use the EXACT field names from the schema as variable names.
3. The SAME variable name in source and target predicates means "pass this value through".
4. Do NOT invent new variable names like `UniqueX`, `FilteredY`, `ResultX`.
5. Vadalog handles distinct values automatically — no explicit DISTINCT.
6. Variables are UPPERCASE / CamelCase (e.g. `Name`, `Amount`, `Location`).
7. Never put a literal in a head — bind it to a variable and assign it in the
   body (`Id = "First Id"`); use `_` for positions you don't consume.

### One output predicate per task
If the request contains MULTIPLE distinct tasks/questions, generate a SEPARATE
output predicate (with its own `@output`) for EACH task. Never merge unrelated
tasks into one output predicate.

### `@output` only on derived predicates
Always add `@output` for each final derived output predicate. NEVER put
`@output` on a base fact predicate (one defined only by ground facts / a data
source, with no rule deriving it) — that raises a PlanningException.

The save is refused before it can get that far: a program whose `@output`
predicate has no rule and no fact deriving it is rejected with "nothing derives
it". A `@bind` is not a definition, so binding a source and naming it in
`@output` — with no rule in between — derives nothing:

```vadalog
% WRONG — nothing derives high_earners
@bind("employees", "postgresql host='...', username='...', password='...'", "company_db", "employees").
@output("high_earners").
```

Add the rule that produces it. For a relational read that is a SQL body, as in
the next section.

### Reading from a relational or graph source with a body rule
A Vadalog rule body can be a **SQL** or **Cypher** query written with the `<-`
operator (instead of the logical `:-`). The query is pushed down to the bound
source engine, and its result is used like any other predicate — so you can mix
these with normal `:-` rules in the same program. Bind the source first with
`@bind` (see `vadalog-syntax`), give the body rule an empty-parens head, and
reference the result **positionally** downstream:

```vadalog
% SQL body rule — filter runs inside the relational DB
@bind("employees", "postgresql host='...', port=5432, username='...', password='...'", "company_db", "employees").
high_earners() <- SELECT name, salary FROM employees WHERE salary > 70000.

% Cypher body rule — traversal runs inside Neo4j
@bind("person_db", "neo4j username='...', password='...', host='...', port=7687", "neo4j", "(:Person)").
adults() <- MATCH (p:Person) WHERE p.age >= 18 RETURN p.name AS name, p.age AS age.

% then reason over the results with normal :- rules (columns are POSITIONAL)
senior(Name) :- adults(Name, Age), Age > 65.
@output("senior").
```

The `'...'` credentials above are placeholders. When your tools include
`list_secrets`, a real password goes in as a secret reference, never as the
value: `password='${secret:PG_PASSWORD}'` with a name from `list_secrets` (see
`bind-data-sources` → Credentials). Never ask the user to paste a password.

Use a **Cypher body** to read a Neo4j graph in an optimized way, a **SQL body**
to read a relational source (or to do a read Vadalog can't express). If the
concept is *only* that single query step, prefer an isolated `sql`/`cypher`
concept instead (see `author-concept`). For more examples, `search_vadalog_docs`;
validate as usual with `validate_concept` (`concept_type` `logic`).

Whatever the body reads in its `FROM`/`MATCH` must name a real dependency by its
**exact predicate name**: a bound data source (its `@bind` placeholder) or an
existing concept — never an invented variant with a trailing `_` or a truncated
name. Chaining onto another concept `eventi_anomalie` means writing
`... FROM eventi_anomalie` (not `eventi_anomalie_`). Dangling references are
rejected at save time with a "did you mean …?" hint, so create upstream concepts
first and copy their names verbatim.

### Correct vs wrong examples

**1 — Simple filter.** Query: "Filter locations in California." Schema: `location(Location)`
```vadalog
% CORRECT
query(Location) :- location(Location), contains(Location, "California").
@output("query").
```
Wrong: `query(UniqueLocation) :- location(Location), ...` — `UniqueLocation` is
invented; just use `Location`.

**2 — Simple projection.** Query: "List all employees with their ages." Schema: `employee(Name, Age, Department)`
```vadalog
% CORRECT
query(Name, Age) :- employee(Name, Age, _).
@output("query").
```
Wrong: introducing `EmployeeName = Name, EmployeeAge = Age` — unnecessary
renaming; use the schema names directly. (Note: use `_` for positions you don't
consume — never a named throwaway variable you never reference.)

**3 — Join.** Query: "Get employees with their salaries." Schema: `employee(Name)`, `salary(Name, Amount)`
```vadalog
% CORRECT
query(Name, Amount) :- employee(Name), salary(Name, Amount).
@output("query").
```
Wrong: `query(EmpName, SalAmount) :- ..., EmpName = Name, SalAmount = Amount.` —
don't rename; the shared `Name` is what performs the join.

**4 — Aggregation.** Query: "Total expenses per person." Schema: `expense(Person, Amount)`
```vadalog
% CORRECT
query(Person, Total) :- expense(Person, Amount), Total = msum(Amount).
@output("query").
```
Wrong: an intermediate `totalExpense` predicate plus renaming — unnecessary. The
group-by key is implicit (`Person` appears in head and body).

**5 — Finding a maximum.** Query: "Person who spent the most." Schema: `expense(Person, Amount)`
```vadalog
% CORRECT — multiple rules are fine here: compute totals, find the max, match it
totalExpense(Person, Total) :- expense(Person, Amount), Total = msum(Amount).
maxExpense(Max) :- totalExpense(_, Total), Max = mmax(Total).
query(Person, Total) :- totalExpense(Person, Total), maxExpense(Total).
@output("query").
```

**6 — Multiple tasks.** Query: "1) Find people over 30, 2) Find companies with revenue > 100M." Schema: `person(Name, Age)`, `company(Name, Revenue)`
```vadalog
% CORRECT — one output predicate per task
% Task 1: people over 30
peopleOver30(Name, Age) :- person(Name, Age), Age > 30.
@output("peopleOver30").

% Task 2: high-revenue companies
highRevenueCompanies(Name, Revenue) :- company(Name, Revenue), Revenue > 100000000.
@output("highRevenueCompanies").
```
Wrong: reusing a single `query` predicate for both tasks.

### Common patterns
```vadalog
% FILTER
query(F1, F2) :- source(F1, F2), F1 > value.
% PROJECT
query(F1) :- source(F1, F2, F3).
% JOIN
query(F1, F2, F3) :- table1(F1, F2), table2(F1, F3).
% AGGREGATE
query(GroupField, Total) :- data(GroupField, Amount), Total = msum(Amount).
% FILTER + AGGREGATE
query(Category, Total) :- data(Category, Amount), Amount > 100, Total = msum(Amount).
```

### Requirements checklist before saving
- Exact schema field names — never invented ones.
- Minimal code — a single rule when possible.
- An `@output` for each final derived predicate; none on base facts.
- Single task → name the output `query`; multiple tasks → descriptive names + a
  comment before each task's rules.

### Validate and revise (mandatory)
1. Write the program following the rules above.
2. Call `validate_concept` with the program (`concept_type` `logic`, or omit it —
   `logic` is the default). It compiles against the real parser.
3. If it returns an error, read the message, consult `vadalog-syntax` for the
   relevant syntax, revise, and validate again (up to ~3 attempts).
4. Only then save with `create_concept` (or `update_concept`). After saving, run
   `run_concept` to verify it executes — validation alone does not guarantee a
   clean run. If the run fails, revise inline and `update_concept` (repeat up to
   ~3 times) — the same loop as SQL/Cypher/Python concepts.
