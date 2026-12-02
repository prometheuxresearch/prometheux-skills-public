---
name: manage-data-sources
description: How to list, preview, connect, edit, refresh, and delete the user's data sources safely, identifying each source by its id, saving credentials as named secrets, and letting the app's authorization control gate each delete. When the user asks to see, preview, connect, change the connection of, refresh, or delete a data source, database connection, or uploaded file.
---
## Managing data sources

Data sources are the databases, files, and tables wired into the user's
workspace. They are workspace-scoped (not tied to a single ontology). The
assistant manages them through:
- Reads: `list_data_sources`, `preview_data_source`, `list_secrets`.
- Writes: `create_csv_datasource`, `connect_file_as_datasource`,
  `connect_data_source`, `update_data_source_connection`, `refresh_data_source`,
  `delete_data_source`.

### Always list first
`list_data_sources` returns every source with its `id`, `name`, `predicate`,
`bind_annotation`, field schema, and row count. `preview_data_source`,
`update_data_source_connection`, `refresh_data_source` and `delete_data_source`
take the source's `id` exactly as listed — never guess it, obtain it from
`list_data_sources` in the same conversation. Talk to the user about the source by
its name and where it is, not by its id.

Pass the `id`, not the `name`: a name is not unique (the same table on two
servers, or a file in two folders, share one). A call by a shared name answers
`AMBIGUOUS_DATA_SOURCE`, does nothing, and lists the `candidates` with each one's
`id` and where it is. Ask the user which one they mean if it is not clear.

### Previewing
`preview_data_source(id, limit)` shows the first rows so the user can
verify contents or that a connection works. Use it before deleting if the user is
unsure which source is which.

### Connecting
- `create_csv_datasource` — materialise small inline mock data as a CSV source
  (see the `csv-mock-data` skill; show the mandatory in-text preview and let the
  app's authorization control confirm it).
- `connect_file_as_datasource(file_path)` — wire an already-uploaded tabular file
  (CSV, Excel, Parquet, JSON, TSV) under `disk/` as a real source.
- `connect_data_source` — connect a database or warehouse. Every table it finds
  becomes a source; pass `tables` to take only some.

### Credentials are stored as secrets, never as values
A database password, token or key is stored only as a `${secret:NAME}` reference,
in the source and in every concept that reads it. Never ask the user to paste a
credential in the chat.
1. Call `list_secrets` to see which secrets the user has (names only). If one fits,
   pass it as `password: "${secret:NAME}"` (or in the option that carries it).
2. If you do not have the value, let the user type it into Prometheux, not the chat:
   - In the app, call `request_data_connection` with what you know (type, host,
     port, database, username). It opens the connect form filled in; you halt, and
     the user's submission resumes you with the host and how many sources were
     connected. Then call `list_data_sources`.
   - Over MCP there is no form to open. The `CREDENTIAL_NEEDS_SECRET` refusal ends
     with a link to the app's connect form, filled in and without the credential:
     give it to the user, or ask them for a secret name.
3. If the user has already given you the value, save it as a new secret with
   `save_as`, a map from the field to the new name:
   `password: "<value>", save_as: {"password": "PG_SALES"}`. For an option, the
   field is `options.<key>`, e.g. `{"options.gcpAccessToken": "BQ_TOKEN"}`.
   - Propose the name from the connector and host (`PG_SALES`, `SNOWFLAKE_ACME`),
     say it to the user in the same reply, and use the name they prefer. Never
     pick one silently.
   - The secret is saved only if the connection works, and the result lists it in
     `saved_secrets`. Tell the user it is now in **Settings → Secrets** under that
     name, and refer to it by name from then on, never by value.
   - `SECRET_EXISTS` means the name is taken and nothing was connected. Propose
     another name; never reuse a taken one. If the user says that secret already
     holds this credential, pass `${secret:NAME}` instead.
4. A value without `save_as` is refused with `CREDENTIAL_NEEDS_SECRET`. When the
   refusal does not mention `save_as`, the account cannot save secrets this way:
   ask the user to save the credential in **Settings → Secrets** and tell you its
   name, or to connect from the Data page.

A secret goes only to a host that already receives it from a connected source,
unless the user approves the call. When a tool answers `SECRET_NEEDS_APPROVAL`,
nothing was changed: tell the user which secret would go to which host, and that
they can do it from the Data page or approve it in the app's assistant. Do not
retry with another secret to get around it.

If the answer is `DATASOURCE_LIMIT_REACHED`, the plan's connection cap is reached:
the user can upgrade or delete a connection first.

### Changing a connection
When a host, port, user, password, database or schema changes, use
`update_data_source_connection(id, …)` with only the fields that change.
It applies to the whole connection, tests the new details first, and rewrites every
concept that reads through it. Never delete and reconnect instead: that leaves those
concepts on the old details. Report the `updated_concepts` it returns. A failed edit
changes nothing; relay the error, which says which field to check. A change of
host, port, database or schema gives the connection's sources new ids: list them
again before the next call.

### Refreshing
`refresh_data_source(id)` re-syncs the source's whole connection with
what exists now. Use it when tables or columns were added or changed at the source.
Report what came back in `added`, `removed`, `changed` and `failed`, naming each
`failed` source with its error. One whose connection could not be reached was
removed; one whose secret could not be used was kept until the user fixes the secret.

### Deleting — one source at a time, gated by the app
`delete_data_source(id)` permanently disconnects one data source from
the workspace. Hard delete, no undo. It only removes the connection registered in
Prometheux plus any auto-seeded observation notes — the underlying external
database or file is not touched. Because it is destructive, the app gates each
call with an Allow-once authorization control (never a standing "always allow"),
so don't type your own yes/no question — call the tool and let that control
confirm. Your job is to name the exact source and warn about breakage first.

- There is no "delete all data sources" tool, by design. To remove several, delete
  each explicitly by its `id` — each one surfaces its own Allow-once
  authorization control.
- Only delete when the user explicitly asks to delete/disconnect/remove that
  source. Identify it precisely by `id` (from `list_data_sources`).
- Concepts that read the deleted source will break. If any exist, warn the user
  before proceeding.

### When permission is missing
If the account cannot see or edit data sources, the tools return
empty/not-available results. Don't insist — acknowledge it's outside what you can
do for their account and suggest what you can help with instead.
