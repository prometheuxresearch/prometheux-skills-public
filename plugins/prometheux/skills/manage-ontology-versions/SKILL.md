---
name: manage-ontology-versions
description: How to create, list, restore, and delete ontology snapshots (versions), and how to safely delete an entire ontology — letting the app's Allow-once authorization control gate destructive actions and surfacing that versioning is a paid feature. When the user asks to snapshot/version/checkpoint/back up an ontology, see or restore or delete a saved version, or delete an entire ontology.
---
## Managing ontology versions and deletion

A snapshot is a point-in-time version of a whole ontology. The assistant manages
versions and ontology deletion through these tools:
- Snapshots: `list_snapshots`, `create_ontology_snapshot`, `restore_snapshot`,
  `delete_snapshot`.
- Whole-ontology deletion: `delete_ontology`.

All are ontology-scoped and take an `ontology_id`.

### Snapshots
- `list_snapshots(ontology_id)` — returns saved snapshots newest-first, each with an
  `id`. Call this first to get the `snapshot_id` for restore/delete. Never guess it.
- `create_ontology_snapshot(ontology_id, description)` — saves the current state.
  Always take one before any significant destructive change (removing concepts,
  rewriting rules, clearing the schema) and when the user asks to
  checkpoint/version/back up.
- `restore_snapshot(ontology_id, snapshot_id)` — overwrites the ontology's current
  state with the snapshot. A safety snapshot of the current state is taken
  automatically first, so a restore can itself be undone. It still discards
  unsaved work, so the app gates it with an Allow-once authorization control
  (it is never a standing "always allow"); state what you're about to overwrite,
  then call it and let that control confirm.
- `delete_snapshot(ontology_id, snapshot_id)` — permanently removes one saved
  version; the ontology's current state is untouched. No undo. Destructive, so
  the app gates it with an Allow-once authorization control.

### Deleting an entire ontology
`delete_ontology` permanently removes an ENTIRE ontology — all concepts, apps,
notes, and scheduled policies. Treat it as the most destructive action available.

- There is no "delete all ontologies" shortcut. You must pass one concrete
  `ontology_id`. Never guess it — call `list_ontologies` first.
- It has its own two-step `confirm` mechanism, in addition to the app's
  Allow-once authorization control. First call it WITHOUT `confirm` (or
  `confirm=false`): it returns a confirmation prompt and deletes nothing. Then
  call again with `confirm=true` to actually delete. Name this specific ontology
  in your text; the app's authorization control provides the explicit consent.
- An auto-snapshot is taken right before deletion (when versioning is available) as
  a recovery point; the response includes `pre_delete_snapshot_id`. Mention it so
  the user knows a recovery point exists.

### Versioning is a paid feature
Creating and restoring snapshots require a paid subscription. Listing and deleting
snapshots stay available so users can see and tidy existing versions. For
`delete_ontology`, the pre-delete auto-snapshot is best-effort: if versioning isn't
available the ontology is still deleted, just without a recovery point — say so.
If a paid action is refused, explain versioning is part of a paid plan rather than
insisting.

### Shared ontologies
In a shared-ontology session, creating, restoring, and deleting snapshots and
deleting the ontology are all blocked — only the owner manages versions and
deletion. Listing snapshots stays available. If a write is refused for this
reason, tell the user the owner has to make that change.
