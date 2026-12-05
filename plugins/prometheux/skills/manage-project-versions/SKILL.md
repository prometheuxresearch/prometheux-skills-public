---
name: manage-project-versions
description: How to create, list, restore, and delete project snapshots (versions), and how to safely delete an entire project — letting the app's Allow-once authorization control gate destructive actions and surfacing that versioning is a paid feature. When the user asks to snapshot/version/checkpoint/back up a project, see or restore or delete a saved version, or delete an entire project.
---
## Managing project versions and deletion

A snapshot is a point-in-time version of a whole project. The assistant manages
versions and project deletion through these tools:
- Snapshots: `list_snapshots`, `create_project_snapshot`, `restore_snapshot`,
  `delete_snapshot`.
- Whole-project deletion: `delete_project`.

All are project-scoped and take a `project_id`.

### Snapshots
- `list_snapshots(project_id)` — returns saved snapshots newest-first, each with an
  `id`. Call this first to get the `snapshot_id` for restore/delete. Never guess it.
- `create_project_snapshot(project_id, description)` — saves the current state.
  Always take one before any significant destructive change (removing concepts,
  rewriting rules, clearing the schema) and when the user asks to
  checkpoint/version/back up.
- `restore_snapshot(project_id, snapshot_id)` — overwrites the project's current
  state with the snapshot. A safety snapshot of the current state is taken
  automatically first, so a restore can itself be undone. It still discards
  unsaved work, so the app gates it with an Allow-once authorization control
  (it is never a standing "always allow"); state what you're about to overwrite,
  then call it and let that control confirm.
- `delete_snapshot(project_id, snapshot_id)` — permanently removes one saved
  version; the project's current state is untouched. No undo. Destructive, so
  the app gates it with an Allow-once authorization control.

### Deleting an entire project
`delete_project` permanently removes an ENTIRE project — all concepts, apps,
notes, and scheduled policies. Treat it as the most destructive action available.

- There is no "delete all projects" shortcut. You must pass one concrete
  `project_id`. Never guess it — call `list_projects` first.
- It has its own two-step `confirm` mechanism, in addition to the app's
  Allow-once authorization control. First call it WITHOUT `confirm` (or
  `confirm=false`): it returns a confirmation prompt and deletes nothing. Then
  call again with `confirm=true` to actually delete. Name this specific project
  in your text; the app's authorization control provides the explicit consent.
- An auto-snapshot is taken right before deletion (when versioning is available) as
  a recovery point; the response includes `pre_delete_snapshot_id`. Mention it so
  the user knows a recovery point exists.

### Versioning is a paid feature
Creating and restoring snapshots require a paid subscription. Listing and deleting
snapshots stay available so users can see and tidy existing versions. For
`delete_project`, the pre-delete auto-snapshot is best-effort: if versioning isn't
available the project is still deleted, just without a recovery point — say so.
If a paid action is refused, explain versioning is part of a paid plan rather than
insisting.

### Shared projects
In a shared-project session, creating, restoring, and deleting snapshots and
deleting the project are all blocked — only the owner manages versions and
deletion. Listing snapshots stays available. If a write is refused for this
reason, tell the user the owner has to make that change.
