---
name: bind-data-sources
description: How to wire Vadalog to external data sources with @bind — the argument shape and option syntax, which connectors can read vs write, the shared and per-family options (files, JDBC/relational, Neo4j, object store, API), SQL/Cypher pushdown, and the RDF reader/writer including the outputFormat=rdf bridge to any datasource. When you need to READ from or WRITE to an external source in Vadalog — i.e. author or fix an @bind (CSV, Parquet, Iceberg, Delta, Excel, JSON, PostgreSQL/MariaDB/other JDBC, Neo4j, MongoDB, DynamoDB, Qdrant, RDF, S3/Azure paths, REST API), choose read vs write options (saveMode, useHeaders, compression, repartition), push a SQL/Cypher query down to the source, or export a result as RDF (files or outputFormat=rdf into a table). For the Vadalog grammar itself use vadalog-syntax; to manage source connections through the app use manage-data-sources; for exhaustive per-connector option lists call search_vadalog_docs.
---
## Binding data sources (readers & writers)

A single annotation family wires a Vadalog predicate to an external source. The
**same connector** both reads and writes — direction is decided by whether the
bound predicate is an `@input` (read) or `@output` (write). For the Vadalog
grammar itself, pair this with the `vadalog-syntax` skill; for authoring the
rules around a bind, see `generate-vadalog`.

### The `@bind` shape

```prolog
@bind("predicate",
      "datasourceType option1='value1', option2='value2', …",
      "container",       % schema / database / folder / catalog.namespace
      "tableOrFile").    % table name, file name, Neo4j pattern, or RDF sub-folder
```

Syntax rules (these are the mistakes that actually break binds):
1. **Options are comma-separated**: `host='localhost', port=5432` — never space-separated.
2. **Values are quoted**: `host='localhost'`, not `host=localhost`.
3. **Use `username=` / `password=`** (not `user=`).
4. **Argument order is fixed**: predicate → `datasourceType + options` → container → table/file. Connection options belong in argument 2, never in argument 3.
5. **Ends with a dot**: `@bind(...).`

```prolog
% CORRECT
@bind("employees", "postgresql host='localhost', port=5432, username='postgres', password='mypass'", "company_db", "employees").
% WRONG — unquoted, space-separated, connection info in the wrong argument
@bind("employees", "postgresql", "host='localhost', port=5432", "employees").
```

### Credentials: reference a secret, never write the value

When your tools include `list_secrets`, the user keeps passwords, tokens and keys
in a secrets vault (their own, or the ontology's) and a bind refers to one by name
as `${secret:NAME}`. Prometheux puts the value in just before the program reaches the
engine; the value never appears in the concept, the chat or the run's output.

```prolog
@bind("employees", "postgresql host='pg.example.com', port=5432, username='analyst', password='${secret:PG_PASSWORD}'", "company_db", "employees").
```

1. **Call `list_secrets`** for the names this ontology can use. It returns names
   only — you never see a value.
2. **Name missing?** Ask the user to add it in **Settings → Secrets** (theirs) or
   the ontology's **Secrets** tab (shared with whoever the ontology is shared with),
   then call `list_secrets` again. Never ask for the value in chat and never write
   it into a bind, not even "for now".
3. **A datasource is already connected?** Copy its bind from `list_data_sources`
   verbatim — it may already carry the reference, and an unchanged stored bind
   needs no approval.
4. **A new reference needs the user's say-so.** In the app, saving a concept that
   names a secret it did not name before asks the user to approve that save; tell
   them which secret goes to which host. Where there is no approval prompt (MCP),
   the save is refused: ask the user to add the reference in the concept editor.
5. **Only `@bind` lines are resolved.** A reference in a rule, a fact or a
   comment stays literal text. Names are letters, digits and `_`, not starting
   with a digit.

Without `list_secrets`, secrets are off for this user: write credentials as the
user gives them.

### Read vs write — the same bind, two directions

- **Read**: mark the bound predicate `@input` (or simply reference it in a rule body). The connector loads the source into the predicate.
- **Write**: mark the derived predicate `@output` and bind it to the target. The connector writes the result out (using the `<container>/<table>` convention for files).

```prolog
% READ a CSV, WRITE the result to Parquet
@bind("users", "csv useHeaders=true", "disk/data/input", "users.csv").
adult(Name, Age) :- users(Name, Age), Age >= 18.
@output("adult").
@bind("adult", "parquet", "disk/data/output", "adults").
```

### Querying a source — a plain `@bind` plus a SQL body rule

Declare an ordinary `@bind` and write a **SQL body rule** (`<-`) whose `FROM`
names the bound predicate — the optimizer (`ModelSQLDecorator`) automatically
rewrites it into a query bind:

- **Relational sources** (PostgreSQL, MariaDB, SQL Server, …): the SQL is pushed down and executed **inside the database** (the predicate name is swapped for the real table).
- **Datasource files** (`csv`, `parquet`, `json`, `excel`, `text`, `iceberg`, `rdf`, …): the source is loaded and the SQL runs **as Spark SQL over that view**.

```prolog
% FROM must match the bound predicate name.
@bind("employees", "postgresql host='...', username='...', password='...'", "company_db", "employees").
high_earners() <- SELECT name, salary FROM employees WHERE salary > 70000.   % runs inside Postgres

@bind("orders", "parquet", "disk/data/input", "orders.parquet").
big_orders() <- SELECT id, amount FROM orders WHERE amount > 1000.           % runs as Spark SQL
```

The empty-parens head takes the query's columns **positionally**; consume them
downstream by position (see `generate-vadalog` / `vadalog-syntax`).

A SQL body is **not limited to source-bound predicates** — its `FROM` can equally
name an **intermediate/derived predicate** produced by earlier rules, in which
case the SQL runs as Spark SQL over that intermediate result. So you can chain
`<-` SQL steps on top of `:-` rules (and other SQL steps) in the same program,
not just read a raw source.

**When the auto-rewrite applies:** the predicate must have exactly one `@bind`
that is not already a query bind and has a known header/schema. Multi-source SQL
is pushed down only when **all** referenced sources share the same database
connection; a SQL body may reference **at most one datasource file** (otherwise
it still runs, but as Spark SQL over the loaded data rather than being pushed
down).

**A bind is not a definition.** A body that binds a source and names it in
`@output`, with no rule in between, derives nothing and is **refused at save
time**. Every concept needs a rule or an inline fact — even to expose a source
unchanged, which is `copy() <- SELECT * FROM employees.` See `generate-vadalog`.

### Supported connectors (read / write)

| Connector | Read | Write | `container` / `tableOrFile` |
|-----------|:----:|:-----:|-----------------------------|
| `csv`, `json`, `excel`, `text` | ✅ | ✅ (json read-only) | folder / file name |
| `parquet` | ✅ | ✅ | folder / file name |
| `iceberg`, `delta` | ✅ | ✅ | `catalog.namespace` / table |
| `cobol`, `binary` | ✅ | — | folder / file (copybook for COBOL) |
| `postgresql`, `mariadb`, `sqlserver`, `sqlite`, `teradata`, `clickhouse` | ✅ | ✅ | database / table |
| `db2`, `oracle`, `duckdb`, `bigquery` | ✅ | — | database / table |
| `databricks`, `snowflake` | ✅ | ✅ | database / table |
| `mongodb`, `dynamodb`, `qdrant` | ✅ | ✅ | database / collection-table |
| `neo4j` | ✅ | ✅ | `"neo4j"` / node-or-rel pattern |
| `api` | ✅ | — | endpoint config |
| `rdf` | ✅ | ✅ | folder / RDF sub-folder |
| `console` | — | ✅ | — (prints the result) |

If a connector you need isn't listed, call `search_vadalog_docs` — the engine
build determines the exact enabled set, and the docs list every JDBC dialect and
option.

### Shared options

- **Files/CSV**: `useHeaders=true`, `delimiter`, `recordSeparator`, `quoteMode`, `nullString`, `multiline`, `inferSchema` (set `inferSchema=false` to read every column as string — important for zero-padded keys), `selectedColumns`.
- **Writers**: `saveMode` (`overwrite` default, `append`, `ignore`, `errorIfExists`), `compression` (e.g. `zstd`, `snappy`), `repartition=true`, `coalesce`, `bloomFilterColumns` (Parquet/Iceberg).
- **JDBC**: `url` (or `host`/`port`/`database`), `username`, `password`, `fetchSize`, `batchSize`, `indexColumnPosition`.
- **Credentials** go in as `${secret:NAME}` when secrets are on (see above). They can also live in `pmtx.properties` (e.g. `postgresql.host=…`, `s3aAccessKey=…`) instead of the bind. Object-store paths use `s3aAccessKey`/`s3aSecretKey` for `s3a://` and the `azure*` options for `abfss://`.

### Per-family quick reference

```prolog
% Files (read needs headers to name columns; write uses <folder>/<name>)
@bind("myCsv", "csv useHeaders=true", "/path/folder", "data.csv").
@bind("shipping", "parquet", "disk/data/input", "shipping.parquet").
@bind("shipping_x", "excel useHeaders=true, dataAddress=''Sheet1'!A1'", "disk/in", "shipping.xls").

% Iceberg / Delta (catalog.namespace + table; time-travel & branches on Iceberg)
@bind("orders", "iceberg", "prod_catalog.sales", "orders").
@bind("orders_old", "iceberg snapshot-id='8234678123412345678'", "prod_catalog.sales", "orders").
@bind("flagged", "iceberg saveMode=overwrite, compression='zstd'", "prod_catalog.sales", "flagged_orders").

% Relational (options in arg 2; database in arg 3; table in arg 4)
@bind("cust", "postgresql host='pg', port=5432, username='u', password='p'", "company_db", "customers").
@bind("ord", "mariadb host='mdb', port=3306, username='u', password='p'", "shop", "orders").

% Neo4j (container is literally "neo4j"; pattern selects nodes / relationships)
@bind("person", "neo4j username='neo4j', password='p', host='h', port=7687", "neo4j", "(:Person)").
@bind("rel", "neo4j username='neo4j', password='p', host='h', port=7687", "neo4j", "(:Order)-[IS_RELATED_TO]->(:Person)").

% REST API
@bind("data", "api url='https://api.example.com/v1/items', method='GET'", "", "items").
```

### Databricks — `inCluster=true` (no auth needed)

When Prometheux runs **inside** a Databricks cluster, add `inCluster=true` to the
`databricks` bind. It then uses the cluster's ambient Spark session and native
Unity Catalog access — `spark.table(...)` / `saveAsTable(...)` / `spark.sql(...)`
— instead of a JDBC connection, so **no `host`, `token`, `OAuth2*` or warehouse
path is required**. In this mode the 3rd argument is the `catalog.schema` and the
4th is the table.

```prolog
% Read (in-cluster): no credentials, catalog.schema + table
@bind("sales", "databricks inCluster=true", "main.sales", "transactions").

% Write (in-cluster): creates the schema if missing; saveAsTable into Unity Catalog
@output("sales_out").
@bind("sales_out", "databricks inCluster=true, saveMode=overwrite", "main.sales", "summary").
```

Without `inCluster=true`, the connector falls back to JDBC and needs the usual
credentials (`host`, `OAuth2ClientId`/`OAuth2Secret` or `authMode='PAT', token=…`)
with a `/sql/1.0/warehouses/<id>` warehouse path as the 3rd argument.

**Databricks is the one writer that does not default to `overwrite`.** Everywhere
else a silent `@bind` means `saveMode=overwrite`; on Databricks it means
`saveMode=errorIfExists`, so the write fails as soon as the table exists — a
deliberate safeguard for a warehouse the customer owns. Two consequences:

- A **concept's own result table** needs nothing from you. The platform generates
  that bind itself, with `saveMode=overwrite` already in it, so re-runs recompute
  the table instead of failing on it.
- A bind **you** write to a table the user owns must say which behaviour it wants.
  Ask the user for it — `overwrite` replaces both the rows and the schema — and do
  not decide on their behalf. If a run has already failed on the missing mode, the
  error hands you the two replacement `@bind` lines (`overwrite` and `append`)
  ready to paste: use them verbatim, and make sure the one you pick survives into
  the definition you save.

## RDF (reader & writer)

The `rdf` connector serializes a result to **RDF files** (N-Triples / N-Quads /
Turtle / RDF/XML / JSON-LD) for bulk import into any triple store, and reads
those files back as a triple table. It is powered by Apache Jena. The output is
standard W3C RDF (no Prometheux-specific framing), so it loads directly into any
RDF platform. Keep it **vendor-neutral** — do not name specific triple-store
products.

### Writing RDF files

Bind an `@output` like the Parquet writer; by default the output is a directory
of RDF files (one per partition), or **one** named file with `singleFile=true`.
How each row becomes triples is driven by the `@model` and the `mode` option:

- **`entity`** (default) — one subject per row: an `rdf:type` triple plus one triple per non-null column.
- **`triple`** — one relationship triple per row; auto-selected when the `@model` declares a triple `(fromClass)predicate(toClass)`.
- **column-driven (generic) triple** — activated by `predicateColumn`; each row is a full triple whose subject/predicate/object (and types) come from named columns. Ideal for a generic `(subject, subjectType, predicate, object, objectType)` table.

Key options: `format` (`ntriples` default / `nquads` / `turtle` / `rdfxml` /
`jsonld`; aliases like `nt`, `ttl`, `rdf/xml`, `json-ld` accepted), `singleFile`
(one named `<table>.<ext>` file instead of a part-file directory; default
false), `baseIri`, `mode`, `subjectColumn`, `predicateColumn`, `objectColumn`,
`subjectTypeColumn`, `objectTypeColumn`, `graphIri` (nquads), `emitOntology`
(emit TBox triples, default true), `literalTypes`.

Format guidance: `ntriples`/`nquads` are line-oriented and fastest to bulk-load
(and can be concatenated). `turtle`/`rdfxml`/`jsonld` are document formats — one
self-contained document per partition, so in the default distributed mode import
the part files **individually** (RDF/XML and JSON-LD parts must not be `cat`-ed
together). Use `singleFile=true` when a customer wants a single shareable
`.ttl` / `.rdf` / `.jsonld` (rebuilds one valid document on the driver; use for
moderate exports).

```prolog
@output("business_ontology").
@model("business_ontology", "['subject:string', 'subject_type:string', 'predicate:string', 'object:string', 'object_type:string']").
@bind("business_ontology",
      "rdf format='ntriples', baseIri='http://acme.example/',
           subjectColumn='subject', subjectTypeColumn='subject_type',
           predicateColumn='predicate',
           objectColumn='object', objectTypeColumn='object_type'",
      "rdf_out", "business_ontology").
```

### Reading RDF back with SQL

Point the `rdf` connector at the produced folder to get a plain triple table
`(subject, predicate, object[, graph])` you can query with SQL. `format`
controls parsing (`ntriples` / `nquads` / `turtle` / `rdfxml` / `jsonld`);
`subjectColumn`/`predicateColumn`/`objectColumn`/`graphColumn` just rename the
produced columns.

```prolog
@bind("triples", "rdf format='ntriples', subjectColumn='subject', predicateColumn='predicate', objectColumn='object'",
      "rdf_out", "business_ontology").
edge(S, P, O) <- SELECT subject, predicate, object FROM triples.
@output("edge").
```

### Writing RDF into a database (`outputFormat=rdf`)

Add `outputFormat=rdf` to **any** relational/warehouse bind (PostgreSQL,
MariaDB, SQL Server, SQLite, Teradata, ClickHouse, Databricks, Snowflake,
MongoDB, and even Parquet/CSV) to reuse the exact RDF mapping above but persist a
plain **triple table** `(subject, predicate, object)` (plus `graph` for
`nquads`) instead of files. All RDF options behave as for the file writer and are
consumed by the mapper — they are never forwarded to the database driver; every
other option (`host`, `port`, `saveMode`, `compression`, `repartition`, …) is
handled by the target connector as usual.

```prolog
@bind("business_ontology",
      "postgresql outputFormat=rdf, format=ntriples, baseIri='http://acme.example/',
           subjectColumn='subject', subjectTypeColumn='subject_type',
           predicateColumn='predicate', objectColumn='object', objectTypeColumn='object_type'",
      "my_database", "facts_triples").
```

Dedicated graph stores — **Neo4j** and native RDF triple stores — are
intentionally out of scope for `outputFormat=rdf`; use their native connectors
(or the file `rdf` writer plus a bulk load).

## Common mistakes to avoid

- Space-separated or unquoted options (`host=localhost port=5432`) — use `host='localhost', port=5432`.
- Connection details placed in argument 3 instead of inside argument 2.
- `user=` instead of `username=`.
- A bind plus an `@output` and no rule — the bind declares the source, it does not define the concept.
- A SQL body whose `FROM` doesn't match the bound predicate name (the rewrite keys off that name).
- Forgetting `@output` on the predicate you want to write (or putting `@output` on a base fact).
- Expecting a writer where only a reader exists (e.g. `api`, `bigquery`, `cobol`, `db2`, `oracle` are read-only) — check the table above or `search_vadalog_docs`.
- Naming a specific triple-store product in RDF docs/output — keep it vendor-neutral.
- Guessing exhaustive per-connector options — call `search_vadalog_docs` for the full list.
