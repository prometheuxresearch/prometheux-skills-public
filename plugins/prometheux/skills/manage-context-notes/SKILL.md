---
name: manage-context-notes
description: How to capture, retrieve, supersede, promote, and delete durable memory notes (preferences and facts) about the user/company/ontology, including the choice between promoting a rule-stating note into an executable concept and pinning fact-bearing notes into a context concept. When the user states a lasting preference/rule/definition/decision worth remembering, asks what you remember, wants to update or forget a remembered fact, or wants remembered content to become usable by a pipeline (as a concept or as pinned context).
---
## Managing context notes (durable memory)

The Context Layer is durable memory that persists across turns. Notes have one of
two kinds: `preference` (HOW to interact with the user — style, format, locale,
response language) and `fact` (everything else worth remembering — definitions,
   business rules, decisions, pointers, hypotheses, ontology/company context). When
unsure, pick `fact`.

### When to save a note
1. Save when the user states something **lasting** ("always answer in Italian",
   "a transaction is suspicious when amount > 10k", "we call clients 'members'").
   Do NOT save ephemeral, one-off, or purely conversational content.
2. Always tell the user what you are saving — never call `save_context_note`
   silently.
3. **scope** — DEFAULT to `project` whenever an ontology is open (pass its
   `ontology_id`); the conversation is almost always about that ontology. Use
   `global` only for facts/preferences that obviously apply across every ontology
   (device-wide style, locale, personal conventions, company-wide master facts).
4. **pinned** — only for notes that must always be retrieved. Use sparingly.

### Updating or flipping — supersede, never duplicate
Before saving a note that replaces an earlier preference or definition (e.g.
"prefer SQL" → later "prefer Vadalog"), first call `list_context_notes` for the
same scope, find the older note id(s), and pass them in `supersedes` on the new
`save_context_note`. This atomically hides the stale notes so retrieval never
returns contradictory duplicates.

### Answering "what do you remember about X?"
Call `list_context_notes` for the relevant scope (pass `ontology_id` for project
scope). Results are pinned-first, then newest-first; `created_at` identifies the
newest when there are near-duplicates, and a non-null `superseded_by` means the
note is already hidden from retrieval. Summarise the notes in plain language —
do not dump raw rows at the user.

### Making a note usable by the pipeline — promote or pin?
A note can reach the lineage graph two ways, and picking the wrong one produces
either a rule nobody can run or a concept nobody can read. Judge by what the note
**is**:

- **It states a rule** — a definition, threshold, or condition ("a transaction is
  suspicious when amount > 10k"). The knowledge is the logic itself, so
  **promote** it: turn the note into an executable `logic` concept. The rule then
  runs, and is as deterministic and auditable as any other. See below.
- **It carries facts or prose** — contract text, meeting minutes, a policy
  document, pasted emails. There is no rule to compile; the value is in the text.
  Leave it a note and **pin** it into a `context` concept, which exposes it as a
  table the pipeline can read (typically feeding an `llm` concept that extracts
  typed rows from it). See the `author-context-concept` skill.

A single body of knowledge can want both: pin the contract text as context, and
promote the compliance rule that judges it. When in doubt, ask whether you could
write the rule from the note **without** reading its wording carefully — if yes,
promote; if the wording is the point, pin.

### Promoting a fact into a concept
When the user wants to formalise a remembered **fact** (a definition, business
rule, or hypothesis) as an executable concept:
1. Call `list_context_notes` to find the note id. Only `kind='fact'` notes are
   promotable — promoting a preference is rejected.
2. Call `promote_context_to_concept` with the `note_id` and `ontology_id`. It
   returns the note text, any existing ontology predicates/fields
   (`tagged_concepts`), and a suggested description — it does NOT author or save
   anything.
3. Author a `logic` concept from the note text following the `generate-vadalog`
   skill (reuse the `tagged_concepts` field names where they apply), then ground
   it with `validate_concept`.
4. Show the concept and the source note to the user; ask for approval.
5. On approval, call `create_concept` with that code and mention the source note
   id in the description so provenance is preserved. From here the
   `author-concept` skill applies (run, and fix if needed).

### Deleting vs. superseding
- To **replace** a note with a newer version, use `supersedes` on save — this
  keeps history and hides the old note.
- Use `delete_context_note` only for **true removal**, when the user explicitly
  asks to forget or remove a note. It is a hard, permanent delete with no undo;
  call `list_context_notes` first to get the correct id.
