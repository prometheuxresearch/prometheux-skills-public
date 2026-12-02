---
name: graph-analytics
description: The built-in graph algorithms Vadalog exposes as `#` function literals in a rule body — transitive closure, paths, weighted/unweighted shortest paths (all-pairs, single-source, BFS), connected/weakly-connected components, triangles, and degree/betweenness/PageRank centrality — their input-predicate arity, output columns and options, plus how their results (ordinary predicates) chain with `:-` reasoning, aggregates, SQL and Cypher in one program.
---
## Graph analytics — the `#` functions

Vadalog runs industrial graph algorithms **inside** the reasoning language: an
algorithm is a **function literal that starts with `#`** and lives in a `<-` rule
body over an **edge predicate**. The head variables receive the algorithm's
output columns. Execution is automatically parallel/distributed.

```prolog
tc(X,Y)     <- #TC(edge).              % transitive closure over edge/2
asp(X,Y,W)  <- #ASP(edge).             % all-shortest-paths over weighted edge/3
pr(N,Score) <- #PR(edge, "damping=0.85").   % PageRank with an options string
```

Because the result is an **ordinary predicate**, you freely chain it with normal
`:-` rules, aggregation, SQL/Cypher bodies, and further `#` calls (see
"Composing" below). Author these in a `logic` concept and ground with
`validate_concept` / `run_concept` (see `generate-vadalog` / `author-concept`).

### Catalogue

| Function | Purpose | Input (arity) | Output vars | Key options |
|----------|---------|---------------|-------------|-------------|
| `#TC(P)` | Transitive closure (reachability) | `edge/2` | `(X,Y)` | — |
| `#PATHS(P[,opts])` | All paths (enumeration) | `edge/2` | `(X,Y)` or `(X,Y,Visited)` | `visited`, `self_loops`, `all_paths`, `max_depth=N`, `source`/`target`, `sources=[…]`/`targets=[…]`, `source_target_pairs=[s:t,…]` |
| `#ASP(P[,opts])` | All-shortest-paths (weighted) | `edge/3` (U,V,W) | `(X,Y,Dist)` [`,Visited`] | `visited`, `source`/`target`, `sources`/`targets`, `source_target_pairs` |
| `#SSSP(P[,opts])` | Single-source shortest path (weighted) | `edge/3` | `(Src,Tgt,Dist)` [`,Visited`] | **`source` required**; `target`/`targets`, `visited` |
| `#BFS(P[,opts])` | Breadth-first hop level (unweighted) | `edge/2` (weights ignored) | `(X,Y,Level)` [`,Visited`] | `source`/`target`, `sources`/`targets`, `source_target_pairs`, `visited` |
| `#CC(P[,opts])` | Connected components (**undirected** — feed symmetric edges) | `edge/2` | `(X,Comp)` or `(X,ID,Comp)` | `sort_component`, `component_id` |
| `#WCC(P)` | Weakly connected components (**directed** — ignores direction) | `edge/2` | `(X,Comp)` | — |
| `#TRI(P)` | Triangle enumeration | `edge/2` | `(X,Y,Z)` | — |
| `#DC(P[,opts])` | Degree centrality (normalized) | `edge/2` | `(X,Score)` | `type=in\|out\|total` |
| `#BC(P[,opts])` | Betweenness centrality | `edge/2` | `(X,Score)` | `sample=K` (approx. for large graphs) |
| `#PR(P[,opts])` | PageRank | `edge/2` | `(X,Score)` | `damping=d` (0.85), `tolerance=t` (0.0001) |

Rules that matter:
- **Match the head arity to the output** (e.g. `#ASP` → 3 columns, or 4 with `visited=true`).
- **Weighted algorithms need `edge/3`** `(U,V,Weight)`; unweighted need `edge/2`.
- **Options are a single quoted, comma-separated string**, e.g. `#PATHS(edge, "visited=true,max_depth=5,source=A,target=D")`. `source`/`sources` are mutually exclusive (same for `target`/`targets`); neither combines with `source_target_pairs`.
- **`#CC` expects symmetric edges** (add both `edge(X,Y)` and `edge(Y,X)`); use **`#WCC`** on a directed graph to ignore direction.
- **`target`-only** (no source) is allowed for `#PATHS`/`#ASP`/`#BFS` ("distance to a target"), but it computes from all sources then filters — for a hot path, reverse the edges and query by `source`.
- **Struct nodes** are supported: make both endpoints `struct("id",Id,…)`; the first field is the node id and the full struct is preserved in the output.

### Composing with reasoning, aggregation, SQL and Cypher

The power is mixing. A `#` result is just a predicate, so build the edge relation
with any rules (including SQL/Cypher bodies), run the algorithm, then reason over
its output — all in one program:

```prolog
% 1) build a weighted edge relation from heterogeneous facts (plain :- rules)
edge(X,Y,W) <- edge_large(X,Y,W).
edge(X,Y,W) <- edge_short(X,Y,W).
edge(X,Y,1) <- unweighted_edge(X,Y).           % default weight

% 2) run a graph algorithm over it
asp(X,Y,Dist) <- #ASP(edge).

% 3) reason / aggregate over the algorithm's result
max_dist(X,Y,M) :- asp(X,Y,Dist), M = mmax(Dist).
@output("max_dist").
```

The same chaining works with a **SQL body** feeding the edges
(`edge(X,Y) <- SELECT src, dst FROM relations_src.`), a **Cypher body** reading a
Neo4j graph into the edge predicate, or scalar **library functions**
(`math:`, `collections:`, `date:`, `struct:`, `embeddings:`, `llm:`, …) applied in
downstream `:-` rules. See `vadalog-syntax` ("Composing languages & functions")
for the full picture, and `search_vadalog_docs` ("graph analytics") for every
option and worked outputs.
