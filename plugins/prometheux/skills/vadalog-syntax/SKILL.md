---
name: vadalog-syntax
description: Core Vadalog language syntax — rules/facts, variables vs constants, data types, key annotations, arithmetic, negation, monotonic aggregation, post-processing, program structure, and the mistakes LLMs make most often. When reading, writing, validating, explaining, or debugging Vadalog code, when describing a predicate/annotation/aggregation, or when a question turns on a language detail — rules and facts, variables vs constants, data types, arithmetic, negation, monotonic aggregation, post-processing. Fetch this before reasoning in detail about Vadalog syntax. For the step-by-step procedure of authoring a program from a requirement, pair it with the generate-vadalog skill; compile-check authored code with validate_concept.
---
## Vadalog Syntax Reference

### Rules and facts
- Every statement ends with a period: `head :- body.`  or  `fact(1,"a").`
- Rule form: `head(X, Y) :- body1(X, Z), body2(Z, Y).`
- Comments: `% this is a comment`

### Query body rules — SQL / Cypher (`<-`)
Besides the logical `:-`, a rule can have a **query body** written with `<-`: the
body is a SQL `SELECT` or a Cypher `MATCH … RETURN`. The empty-parens head
predicate takes the query's returned columns **positionally**, and downstream
`:-` rules read it by position.
```vadalog
high_earners() <- SELECT name, salary FROM employees WHERE salary > 70000.
adults()       <- MATCH (p:Person) WHERE p.age >= 18 RETURN p.name AS name, p.age AS age.
senior(Name)   :- adults(Name, Age), Age > 65.   % consume a body-rule result by position
```

**A SQL body can read either a source-bound predicate OR an intermediate
(derived) predicate — not only data sources.** Its `FROM` may name:
- a **bound data source** (`@bind` placeholder) — the SQL is pushed down and runs inside that engine (relational DB), or as Spark SQL over the loaded file (csv/parquet/…); or
- **another concept / derived predicate** produced by earlier rules — the SQL then runs as **Spark SQL over that intermediate result**, so you can freely chain `<-` SQL steps on top of `:-` rules (and vice versa) in the same program.

```vadalog
% SQL directly over a bound source
raw()      <- SELECT id, region, amount FROM sales_src.        % sales_src is @bind-ed
% SQL over an INTERMEDIATE predicate produced above (no @bind on 'raw')
by_region() <- SELECT region, sum(amount) AS total FROM raw GROUP BY region.
@output("by_region").
```
Whatever the `FROM`/`MATCH` names must be a **real** dependency by its exact
predicate name (a bound source or an existing concept) — never an invented
variant. A Cypher body only pushes down against a `neo4j` source. If the concept
is only this one query step, use an isolated `sql`/`cypher` concept instead (see
`author-concept`).

### Composing languages & functions (the real power)
Everything below produces or consumes **ordinary predicates**, so you can freely
interleave them in one program — each step reads the previous step's predicate by
name. This is what makes Vadalog powerful: mix logic + SQL + Cypher + graph
algorithms + scalar functions without leaving the language.

Building blocks:
- **Logic rules (`:-`)** — recursion, negation, joins, monotonic aggregation.
- **SQL body (`<-`)** — over a bound source *or* an intermediate predicate (runs pushed-down or as Spark SQL); see above.
- **Cypher body (`<-`)** — `MATCH … RETURN` against a `neo4j` source.
- **Graph-analytics `#` functions** — `#TC`, `#PATHS`, `#ASP`, `#SSSP`, `#BFS`, `#CC`, `#WCC`, `#TRI`, `#DC`, `#BC`, `#PR` in a `<-` body over an edge predicate. See the **`graph-analytics`** skill for arity, output columns and options.
- **Scalar library functions** — used as body assignments, `library:function(...)`: `math:` (`sqrt`, `round`, `mod`, …), `collections:` (`size`, `contains`, `sort`, `explode`, …), `date:` (`to_timestamp`, `add`, `diff`, …), `hash:`, `struct:get`, `similarity:` (`levenshtein`, `levenshtein_sim`, `jaro_winkler`, `jaccard`, `cosine_sim`), and AI functions `embeddings:vectorize`/`llm:generate`. Enumerate exact signatures with `search_vadalog_docs`.

```vadalog
% SQL body builds the edge relation from a bound table…
edge(Src,Dst) <- SELECT src, dst FROM relations_src.
% …a graph algorithm runs over it…
pr(Node,Score) <- #PR(edge, "damping=0.85").
% …then logic + a scalar function + aggregation reason over the result.
important(Node,Score,Bucket) :-
    pr(Node,Score), Score > 0.01,
    Bucket = math:round(Score, 3).
@output("important").
```

Rule of thumb: pick the paradigm that expresses each step most naturally (set
math/joins → SQL; graph traversal patterns on Neo4j → Cypher; reachability /
paths / components / centrality → `#` functions; recursion & business logic →
`:-` rules), and let them chain through shared predicate names.

### Variables vs constants
- **Variables** are UPPERCASE or CamelCase and MUST start with an uppercase letter: `X`, `Y`, `MyVar`, `Order_id`.
  Never copy lowercase column names as variables (`order_id`) — they won't bind, giving null-filled columns and wrong column names.
- **String constants** are double-quoted: `"hello"`, `"2024-01-01"`
- **Numeric constants** are unquoted: `42`, `3.14`
- **Boolean constants**: `#T` (true), `#F` (false)
- **Unknown / labelled null**: `/`

### Data types
| Type    | Examples                        |
|---------|---------------------------------|
| string  | `"abc"`, `""`                   |
| integer | `1`, `-5`, `0`                  |
| double  | `1.0`, `-2.3`                   |
| date    | `2024-01-20`                    |
| boolean | `#T`, `#F`                      |
| list    | `[1,2,3]`, `["a","b"]`, `[]`    |
| set     | `{1,2}`, `{"a"}`, `{}`          |

### Key annotations (always end with a period)
```
@output("predicateName").                              % mark predicate for output
@input("predicateName").                               % mark predicate as input
@bind("predicate","sourceType","container","table").   % bind to data source
@model("predicate","['field:type','field:type']").     % define schema
@post("predicate","orderby(1,-2)").                    % post-processing
@param("name", value).                                 % parameter
```

### Arithmetic and comparisons in rule bodies
```
Result = X + Y,          % assignment
X > 5,                   % comparison (>, <, >=, <=, =, !=)
Z = X * 2 + 1,
```

### Negation
```
result(X) :- candidate(X), ~excluded(X).   % ~ is negation-as-failure
```

### Aggregation — monotonic aggregate functions
Aggregate functions are ALWAYS used as assignments in the rule **body**.
They MUST NOT appear in the rule head.

Available functions: `msum`, `mprod`, `mcount`, `mmin`, `mmax`, `munion`, `mavg`, `mmedian`

```vadalog
% WRONG – aggregation in rule head:
count(Group, mcount(X)) :- data(Group, X).

% CORRECT – aggregation as body assignment:
count(Group, Count)  :- data(Group, X), Count = mcount(X).
total(Group, Total)  :- data(Group, X), Total = msum(X).
best(Group, Best)    :- data(Group, X), Best  = mmax(X).
worst(Group, Worst)  :- data(Group, X), Worst = mmin(X).
avg(Group, Avg)      :- data(Group, X), Avg   = mavg(X).
```

Group-by is implicit: any variable present in both the head and body (other
than the aggregate result) acts as a group-by key.

```vadalog
% Count diseases per pathway (PathwayId is the group-by key):
pathway_disease_count(PathwayId, PathwayName, Count) :-
    disease_pathway(DiseaseId, PathwayId, PathwayName),
    Count = mcount(DiseaseId).
@output("pathway_disease_count").
```

### Post-processing annotations
```
@post("out","orderby(1,-2)"). % asc on pos 1, desc on pos 2
@post("out","unique").        % deduplicate
@post("out","min(2)").        % keep row with min value at position 2
@post("out","max(2)").
```

### Parameters (`@param`) — and backward propagation
Parameters pass input into a concept through the API. Declare one with `@param`
and substitute its value in the body with `${name}`.

```vadalog
@param("min_score", "0.8").

high_score(Id, Name, Score) :-
    record_summary(Id, Name, Score),
    Score > ${min_score}.
```

A parameter propagates **backwards** through the dependency chain: a parameter
handed to concept B is also available when the engine runs the concepts B depends
on. If B reads A, the same parameter reaches A. Choose which concept to
parameterise with this in mind — the value flows to everything upstream that the
target relies on.

### Dates and timestamps
- There is **no `to_date()`** function — never call it.
- A date string cannot be converted directly to a `date`. First parse it to a
  timestamp with `date:to_timestamp(String, "<format>")`, then wrap it in
  `as_date(...)`.

```vadalog
% "13MAR2026:00:00:00" -> 2026-03-13
id_dates(Id, Date) :-
    id_stringdates(Id, StringTimestamp),
    Date = as_date(date:to_timestamp(StringTimestamp, "ddMMMyyyy:HH:mm:ss")).

% "2026-03-05 00:00:00.0" -> 2026-03-05
id_dates(Id, Date) :-
    id_stringdates(Id, StringTimestamp),
    Date = as_date(date:to_timestamp(StringTimestamp, "yyyy-MM-dd HH:mm:ss.S")).
```

Aggregate dates with `mmax` (latest) / `mmin` (earliest); grouping keys go in the
head. To group by month-year, convert the date to a string with `as_string(...)`
and take the year-month substring for the head, keeping the `date` value for the
aggregate.

```vadalog
% latest date overall (no group-by key in the head)
absolute_latest_date(LatestDate) :- id_dates(_, Date), LatestDate = mmax(Date).

% latest date per Id (Id groups the aggregation)
latest_date_per_id(Id, LatestDate) :- id_dates(Id, Date), LatestDate = mmax(Date).

% latest date of each month per Id
latest_date_of_each_month_per_id(Id, YearMonth, LatestDate) :-
    id_dates(Id, Date),
    YearMonth = substring(as_string(Date), 0, 7),
    LatestDate = mmax(Date).
```

### Fixing wrong column names with `@model`
If output column names come out wrong (this can happen when a `sql`/`cypher`
concept is converted to Vadalog), pin them explicitly with `@model` to hardcode
the schema and resolve the mismatch.

```vadalog
@model("department","['dept_id:string','emp_id:int']").
```

### Typical program structure
```vadalog
% 1. Bind input sources
@bind("employee","csv","data/","employees.csv").

% 2. Write rules
department(Y, X) :- employee(X).

% 3. Declare output
@output("department").

% 4. Optionally define schema
@model("department","['dept_id:string','emp_id:int']").
```

### Ignoring / discarding positional arguments
Use `_` for any position you do not consume. It is the wildcard: one `_` per
unused position, and each is independent (they do not join to each other). This
is preferred over naming a throwaway variable — a named variable you never use
clutters wide predicates and, if the same name is reused, risks an unintended
join. Only introduce a named uppercase variable when you actually reference it.

```vadalog
% CORRECT – _ discards positions you don't need:
foo(X) :- bar(X, _, _).

% WRONG – naming throwaways you never use (clutter; reuse risks a bad join):
foo(X) :- bar(X, V1, V2).
```

### No literals in predicate heads
Never put a string or number literal in a predicate head. Bind it to an
uppercase variable and assign the literal in the body instead.

```vadalog
% WRONG – literal in the head:
labelled("First Id", Name) :- name_data(Name).

% CORRECT – assign the constant in the body:
labelled(Id, Name) :- Id = "First Id", name_data(Name).
```

### Common mistakes to avoid
- Naming throwaway variables you never use (use `_` for unused positions)
- Putting a string/number literal in the head (assign it in the body)
- Missing period at end of any statement
- Lowercase variable names (use uppercase)
- Forgetting `@output` for any predicate you want to see
- Mixing up `@bind` argument order: predicate → source type → container → table/file
- Using single quotes instead of double quotes for strings
