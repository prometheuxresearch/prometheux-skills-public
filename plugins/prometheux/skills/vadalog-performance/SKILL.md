---
name: vadalog-performance
description: Scale-dependent optimizations for Vadalog concepts — preload only the columns you need, isolate vector/LLM calls in their own concepts so they parallelize, and split logic across many small cells. Negligible on tiny data, compounding as datapoints grow. When authoring or optimizing a `logic` (Vadalog) concept that will run over large tables, or that uses vector (`embeddings:vectorize`, `similarity:cosine_sim`) or LLM (`llm:generate`) calls — including when an existing concept is slow and needs speeding up (preload fewer columns, parallelize vector/LLM calls, split into smaller concepts). Skip for small, one-off concepts. Pair with generate-vadalog and vadalog-syntax.
---
## Vadalog performance patterns

These are scale-dependent optimizations. They add no value on tiny concepts, but
their benefit compounds as datapoints increase — default to applying them on
anything that will scale.

### Preload only the columns you need
When a rule reads from a large table, do not bind the whole row. First create a
filtered concept with an SQL `select` that pulls only the required columns, then
join against that. The engine then loads only what it needs instead of the full
row. Apply this on any table with many datapoints; skip it for small tables.

**Do not write:**
```vadalog
% the whole row is loaded just to read Id, Name and Score
record_summary(Id, Name, Score) :-
    records_view(Id, Name, _, _, _, _, _),
    metrics_view(Id, Score, _, _, _).
```

**Write instead:**
```vadalog
% preload only the columns we need
records_filtered() <- select Id, Name from records_view.
metrics_filtered() <- select Id, Score from metrics_view.

record_summary(Id, Name, Score) :-
    records_filtered(Id, Name),
    metrics_filtered(Id, Score).
```

### Keep vector and LLM calls in their own concepts
Never entangle `embeddings:vectorize`, `similarity:cosine_sim`, or `llm:generate`
calls with the logic that consumes their results in a single rule. Put each in a
dedicated concept and have downstream concepts read from it, so the engine can
parallelize the work.

**Do not write (everything entangled in one rule):**
```vadalog
similar_documents(Doc1, Doc2, Score, Summary) :-
    document(Doc1, Content1),
    document(Doc2, Content2),
    Vec1 = embeddings:vectorize(Content1),
    Vec2 = embeddings:vectorize(Content2),
    Score = similarity:cosine_sim(Vec1, Vec2),
    Score > 0.8,
    Summary = llm:generate(
        "Summarize the similarities between ${arg_1} and ${arg_2}",
        "string", Content1, Content2).
```

**Write instead (each step in its own concept):**
```vadalog
doc_vector(Doc, Vec) :-
    document(Doc, Content),
    Vec = embeddings:vectorize(Content).
```
```vadalog
doc_similarity(Doc1, Doc2, Score) :-
    doc_vector(Doc1, Vec1),
    doc_vector(Doc2, Vec2),
    Doc1 < Doc2,
    Score = similarity:cosine_sim(Vec1, Vec2),
    Score > 0.8.
```
```vadalog
doc_pair(Doc1, Doc2) :- doc_similarity(Doc1, Doc2, _).

doc_summary(Doc1, Doc2, Summary) :-
    doc_pair(Doc1, Doc2),
    Summary = llm:generate(
        "Summarize the similarities between ${arg_1} and ${arg_2}",
        "string", Doc1, Doc2).
```
```vadalog
similar_documents(Doc1, Doc2, Score, Summary) :-
    doc_similarity(Doc1, Doc2, Score),
    doc_summary(Doc1, Doc2, Summary).
```

### Favour many small cells over one monolithic cell
Split concepts across multiple cells rather than packing hundreds into one. This
narrows the rule optimizer's search space and improves its performance.
