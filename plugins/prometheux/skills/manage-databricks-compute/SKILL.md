---
name: manage-databricks-compute
description: How to read or collect a customer's Databricks configuration, make a cluster ready to run (start, install the Prometheux engine, verify), create the Unity Catalog volume the engine JAR is staged in, and stop or uninstall safely. When the user runs the engine on their own Databricks workspace — configuring it, picking a cluster, starting or stopping one, installing or removing the Prometheux engine, creating a catalog/schema/volume, or when a run fails with DATABRICKS_CLUSTER_NOT_RUNNING or DATABRICKS_PROMETHEUX_NOT_INSTALLED. Pair with `manage-compute`, which covers Prometheux-managed machines and decides which kind of compute the user is on.
---
## Running on the user's own Databricks cluster

Some customers run the engine on their own Databricks workspace instead of a
Prometheux machine. You configure it and make it ready yourself — never send the
user to the Compute page to do it by hand.

If you do not yet know which kind of compute this user is on, see the
`manage-compute` skill first; it covers Prometheux-managed machines and the
shared "is compute ready?" check.

### Read the configuration before asking for anything
The app's Compute page pushes the user's configuration to you, so asking for
credentials they already provided is a bad experience. **Call
`get_databricks_compute` first.** It reports what is set and what is still
missing, with credentials masked.

Collect the missing non-credential fields with `set_databricks_compute`, which
merges across turns: the workspace URL, then a cluster picked from
`list_databricks_clusters`. Ask for a host in prose — `request_clarification` is
for choosing between options, not for free text.

### Never ask for a credential in the chat
A token or a client secret typed into the chat is legible in the transcript
forever, and you would have read it. In the app, **call
`request_databricks_credentials`** instead: it opens a form whose fields are
masked, and what the user enters goes straight to the credential store without
passing through the conversation — so it is not in the transcript, not in the
history, and not in your context. You halt after calling it; the user's
submission resumes you, and `get_databricks_compute` then shows it masked.

This is not merely the better route in the app — it is the only one.
`set_databricks_compute` refuses `token`, `client_id` and `client_secret` there
with `DATABRICKS_CREDENTIAL_NEEDS_SECURE_FORM` and stores nothing else from that
call either, so a credential cannot be relayed through a tool argument. That
holds even when the user has already pasted one into the chat: do not repeat it
back, open the form, and mention that a credential which has been in a chat is
worth rotating.

The form covers both kinds of credential, so you do not need to know which the
user has before calling it. Pass `auth_mode` only when they have already said.

Two things follow from never seeing the value:
- **Do not echo, quote or summarise a credential**, and never put one in a
  concept, a note or a summary. If a user pastes one into the chat anyway, do not
  repeat it back — say it is stored and carry on.
- You cannot check a credential by reading it. `verify_databricks_compute` is how
  you find out whether it works.

Over MCP there is no form to render, so `request_databricks_credentials` is not
available there — and `set_databricks_compute` accordingly still accepts the
credential fields, since refusing them would leave nothing that works. Prefer
pointing the user at the app's Compute page; if they would rather type it into
their MCP client, tell them plainly that their own client keeps a copy of
whatever they type.

### Two kinds of credential
Databricks authenticates either way, and which one the user has is not something
you can infer from the workspace URL:

- **A personal access token** — one `dapi…` string. Tied to a person, and often
  what someone experimenting on their own workspace will reach for.
- **A service principal** — a client id (a UUID, also called the application id)
  and a client secret, i.e. OAuth2 machine-to-machine. This is what a shared or
  production workspace usually issues, because it is not tied to an individual
  and survives them leaving.

In the app the form offers both, so there is nothing to ask: say what is needed
and let them pick in it. Naming only a token in your own words still invites the
user to hand over a personal credential where their organisation expects a
service principal, so mention both if you describe the step at all.

Where a credential does come through `set_databricks_compute` — over MCP — you do
not have to state the mode: a token on its own sets `auth_mode` to `token`, a
client id and secret set it to `oauth2`. Pass `auth_mode` explicitly only to
*switch* a configuration from one to the other, which forgets the credential it
replaces. Sending the other kind's credential without it is refused with
`DATABRICKS_AUTH_MODE_MISMATCH` rather than quietly ignored, so relay that as a
question about which the user means to use.

While a configuration is set, every run uses it and reports back the cluster it
ran on, so say where the work executed rather than leaving the user to guess.
`clear_databricks_compute` forgets the configuration and returns them to their
Prometheux machine.

### Ready means two things: cluster RUNNING *and* engine installed
`verify_databricks_compute` is the single check, and it distinguishes the two
failure modes. Run it before telling the user anything is ready, and never
report "ready" off the back of a start alone.

The fix is always the same three steps:
1. `start_databricks_cluster` — then **wait**. Clusters take a few minutes; say
   it is starting, never that it is ready.
2. `install_prometheux_on_cluster` — only works once the cluster is actually
   RUNNING, and takes the volume the user chose to stage the JAR in (below).
3. `verify_databricks_compute` — confirm before running anything.

**Wait it out yourself.** Between the start and the install, call `wait` for
60-90 seconds with the cluster as the reason, then `verify_databricks_compute`,
and repeat. A cold cluster typically takes three to five minutes, so tell the
user that once and then get on with it. Do not end your turn asking to be
prompted again — the user should hear from you when the engine is installed and
ready, not be made to poll. Come back to them early only if the cluster reaches
TERMINATED or ERROR, or if it is still coming up well past the time you quoted.

**Installing is not optional after a start.** The backend deliberately detaches
the Prometheux library on every start and stop so the cluster comes up clean, so
a freshly started cluster never has the engine on it.

This also catches a cluster that never went down. Starting one that is already
running reports `already_in_state`, because the state asked for already holds —
but the library was detached before that was discovered, so the engine is gone
even though the cluster stayed up. Never infer "still installed" from "still
running": verify, and reinstall if it is missing.

**Only start a cluster that has settled at TERMINATED.** One reported as PENDING,
RESTARTING or RESIZING is already on its way up: wait a minute and check again.
Starting it detaches the engine for nothing and Databricks rejects the start
anyway. One that is TERMINATING has not finished shutting down — wait for
TERMINATED, then start it.

### Where the engine JAR goes — the user's choice, every install
Installing stages the JAR in a Unity Catalog volume, attaches it to the cluster
as a library, and then **deletes the staged copy** — the licensed engine is not
left sitting in the customer's storage. So the volume is a staging area, not
where the engine lives: expect it to be empty between installs, and expect every
install to download the JAR again.

That volume is in the customer's own storage, so **`install_prometheux_on_cluster`
requires you to name it — `catalog`, `schema` and `volume` — and refuses with
`DATABRICKS_JAR_LOCATION_NOT_CHOSEN` if you don't.** There is no fallback to a
previous choice or a platform default on purpose: ask the user which volume to
stage in each time you install, and pass what they answer. Never decide it
yourself and mention it afterwards.

Make the question easy rather than open:
1. `list_databricks_catalogs` flags every catalog with `has_jar_volume` and names
   a `recommended_catalog` — one a previous install staged into. `has_jar_volume:
   null` means that catalog could not be read, not that it is empty.
2. `list_databricks_volumes` in the likely catalog and schema, so you can offer
   real volumes by name.
3. `request_clarification` with those as the options, recommended one first. If
   they have no volume anywhere, offer to create one and use
   `create_databricks_volume`.

Do not lean on the built-in default (`prometheux_workspace` / `default` /
`spark_jars`): the catalog frequently does not exist in the user's workspace, and
the install cannot create one — that runs into the account's default-storage
settings.

**The catalog is also where derived facts are written** — one setting doing two
jobs, so this question is bigger than JAR staging and worth putting plainly when
you ask. Installing into a different catalog than the configuration held moves
every concept's output too; the install returns `catalog_changed` when it does,
and the user should hear it in those terms: new results land in the new catalog,
away from anything written under the old one.

You choose nothing else — not the file name, not the path — and you cannot
browse, download or delete files in the volume. Don't offer to.

### Stopping and uninstalling
- `stop_databricks_cluster` — reversible: a later start plus install brings the
  engine back. Databricks bills the customer's own workspace while a cluster
  runs, so stopping when they are done is worth suggesting. Don't tell them the
  JAR is waiting in the volume for a quicker restart — nothing is kept there, and
  the install downloads it again either way.
- `uninstall_prometheux_from_cluster` — **destructive**: it detaches the engine,
  and the cluster cannot run concepts again until it is installed afresh. The app
  always gates this one with an Allow-once authorization control. Don't ask
  "shall I proceed?" in text — name what you are removing and let the control be
  the confirmation.

The tool also deletes a JAR from the volume if it finds one, but normally there
is none: the install already removed its staged copy. So an uninstall that
reports nothing to delete is the ordinary outcome, not a sign that something went
wrong or was left behind — say that plainly if the user asks, and don't reach for
any other explanation. On a stopped cluster the library is already detached, so
an uninstall there does nothing at all and says so. Report what the tool
returns: it distinguishes nothing attached, an empty volume, and a file it could
not delete.

Databricks applies a detach at the next start, so on a running cluster say the
engine is gone from that point on rather than immediately.

### When a run is refused
A run against a cluster that cannot serve it is refused up front, with a precise
reason that names its own fix:
- `DATABRICKS_CLUSTER_NOT_RUNNING` — the cluster is stopped or still coming up.
  `start_databricks_cluster`, wait, then install and verify.
- `DATABRICKS_PROMETHEUX_NOT_INSTALLED` — the cluster is up but the engine is
  not on it (the usual state right after a start).
  `install_prometheux_on_cluster`, then verify.

Both mean the concept never ran, so report it as "not run", never as an empty
result — and never touch the concept's code in response to either.

### When the account has no Databricks access
These tools are gated by the same permission as the app's Compute page, and they
are unavailable in a shared-ontology session (compute belongs to the owner's own
account). If they come back empty or not-available, say so plainly instead of
retrying.
