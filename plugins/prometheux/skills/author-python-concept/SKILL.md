---
name: author-python-concept
description: How to author a Prometheux `python` concept — declaring inputs in-code with use_px_concept/use_px_data, defining main() so its return shape becomes the concept's fields, worked correct/wrong examples, and the validate-and-revise loop with validate_concept. Whenever you need to WRITE or edit a `python` concept. Pair with the author-concept skill for the overall create/run/fix workflow.
---
## Authoring a Python concept

You write the script yourself. A `python` concept runs a Python body that reads
its inputs through Prometheux helpers and returns rows from `main()`. Unlike SQL
and Cypher there is no query-to-Vadalog conversion — the script IS the concept —
so its dependencies are declared **in-code** and its output schema comes from what
`main()` returns. Always ground the script with `validate_concept` (a syntax
check) and revise on error before saving.

### The task
Write a self-contained script that declares its inputs via `use_px_concept` /
`use_px_data`, computes a result in `main()`, and returns rows whose keys/columns
become the concept's fields.

### Prometheux-specific wiring (what matters most)
1. **Declare inputs in-code — that is what binds them.** Read an upstream concept
   with `use_px_concept("name")` and an external datasource with
   `use_px_data("name")` (both return a pandas DataFrame). Only string-literal
   names are detected; the referenced names must match existing concepts/datasources
   (`list_concepts`, `list_data_sources`). These references become the concept's
   input lineage. A datasource read via `use_px_data` must be **connected first**
   (e.g. `connect_file_as_datasource` / `create_csv_datasource`) or bound inline —
   otherwise the run fails with "`'name'` is not a resolved datasource input". File
   datasources (CSV/parquet/JSON) resolve even without a pre-declared schema.
2. **`main()` defines the output.** Define a `main()` that returns either a list of
   dicts or a pandas DataFrame. The dict keys / DataFrame columns become the
   concept's field names — name them explicitly and consistently.
3. **Output name is `concept_name`.** The output predicate is the `concept_name`
   you pass to `create_concept`/`validate_concept`.
4. **Self-contained.** Import what you use; don't rely on globals beyond the
   `use_px_*` helpers. Keep it deterministic, unless it is deliberately a source
   (next point).
5. **A script that reads nothing through the helpers is a source the platform
   cannot see.** If `main()` gets its rows from an API, a file, the clock or
   anything else outside `use_px_concept`/`use_px_data`, the platform has no way
   to tell whether they are current. Such a concept is never reported fresh:
   every run reaching it reruns it, and everything that reads it, so a workflow
   built on it always gets current data and pays for the pull each time.
   - If the pull is slow or expensive, **propose** freezing it
     (`set_refresh_mode` with `checkpoint`) and say what that means: its rows,
     and the workflow below it, are kept until someone runs it directly or a
     policy does. Do not freeze it unasked — that is a choice about how current
     the user's data is.
   - **A script that uses the helpers *and* calls out must be set to "Always
     rerun".** A body that reads through `use_px_concept`/`use_px_data` *and*
     calls an API looks like an ordinary transform: the platform tracks only the
     declared inputs, so `auto` reuses it while they have not moved and the API's
     new data is silently missed. After saving it, call `set_refresh_mode` with
     `refresh_mode: "always"` and tell the user: it, and everything reading it,
     reruns on every `auto` run that reaches it. (`single` on it still runs it;
     as somebody else's input under `single` it is reused.) Splitting it into a
     pure pull plus a transform also works and keeps the transform's freshness,
     but is not required.

6. **Credentials come from `use_px_secret("NAME")`** — when your tools include
   `list_secrets`. A script that calls an API or a database with a key reads it
   from the vault: call `use_px_secret("NAME")` **inside `main()`** (at import
   time it raises) with the name written literally, taken from `list_secrets`.
   A missing name: ask the user to add it in **Settings → Secrets** or the
   ontology's **Secrets** tab. Never ask for the value in chat and never put it in
   the code. A script that names a secret is one the user approves before it is
   saved (in MCP it is refused; the user adds the call in the concept editor).
   Never print, return or log the value — it is the user's credential, and
   whatever the script sends it to receives it.

### Correct vs wrong examples

**1 — Transform one concept.** "Flag high-value orders." Input: concept `orders(orderId, amount)`
```python
# CORRECT
def main():
    df = use_px_concept("orders")
    df["isHighValue"] = df["amount"] > 1000
    return df[["orderId", "amount", "isHighValue"]]
```
Wrong: `df = use_px_concept(concept_name_var)` — a non-literal argument is not
detected, so the input never binds; and returning `df` with unintended columns
leaks fields.

**2 — Join a concept and a datasource, return list of dicts.** Inputs: concept `customer(name, country)`, datasource `sales(customerName, amount)`
```python
# CORRECT
def main():
    customers = use_px_concept("customer")
    sales = use_px_data("sales")
    merged = sales.merge(customers, left_on="customerName", right_on="name")
    return [
        {"customerName": r["customerName"], "country": r["country"], "amount": r["amount"]}
        for _, r in merged.iterrows()
    ]
```
Wrong: reading `use_px_data("sales_table")` when the datasource is `sales`.

**3 — Call an API with a key from the vault.** Secret `WEATHER_API_KEY` is listed by `list_secrets`.
```python
# CORRECT
import requests

def main():
    key = use_px_secret("WEATHER_API_KEY")
    r = requests.get("https://api.example.com/v1/forecast",
                     headers={"Authorization": f"Bearer {key}"}, timeout=30)
    r.raise_for_status()
    return [{"city": d["city"], "tempC": d["temp"]} for d in r.json()["items"]]
```
Wrong: `KEY = use_px_secret("WEATHER_API_KEY")` at module level (raises: values
exist only while `main()` runs); `use_px_secret(name)` with a variable (not
detected); `key = "sk-…"` pasted from chat. It pulls from outside, so point 5 applies
(`use_px_secret` is not an input the platform tracks).

### Requirements checklist before saving
- Every input read via `use_px_concept`/`use_px_data` uses a string literal that
  matches a real concept/datasource.
- `main()` is defined and returns a list of dicts or a DataFrame with named columns.
- No credential is written in the code; each is `use_px_secret("NAME")` inside
  `main()`, with a name `list_secrets` returned.
- Script is self-contained and deterministic — or, if it pulls from outside,
  you have told the user it reruns on every run unless frozen, and if it also
  uses the helpers you have set it to `always` after saving.
- You know the `concept_name` you will save under (the output predicate).

### Validate and revise (mandatory)
1. Write the script following the rules above.
2. Call `validate_concept` with `concept_type` `python` and the script as `definition`.
   It checks for Python syntax errors.
3. If it returns a syntax error, read the message, fix the script, and validate
   again (up to ~3 attempts).
4. Only then save with `create_concept`/`update_concept` (`concept_type` `python`,
   `concept_name`, body as `definition`). After saving, run `run_concept` to
   verify it executes — a syntactically valid script can still fail at run time
   (e.g. a missing input or runtime error). If the run fails, revise inline and
   `update_concept` (repeat up to ~3 times) — the same loop as the other languages.
