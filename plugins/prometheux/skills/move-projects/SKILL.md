---
name: move-projects
description: How to start a project from a catalogue template, duplicate a project, export one to a file, and import a project file — and what each leaves behind for the user to fix. When the user asks to use, install or start from a template; to copy, duplicate, clone or fork a project; to export, download or back up a project to a file; to import or upload a project file (.zip); or to move a project between workspaces.
---
## Moving projects around

Four tools, all taking real ids — never guess one: call `list_templates` or
`list_projects` first.

| The user wants to… | Tool |
|---|---|
| start from a catalogue template | `import_template(template_id, name?)` |
| duplicate a project in this workspace | `copy_project(project_id, name?)` |
| get a project out as a file | `export_project(project_id, destination_dir?)` |
| bring a project file in | `import_project(file_path, confirm?)` |

### Templates
- `list_templates` shows the catalogue; name the template you picked to the user.
- `import_template` installs it as a new project, as-is. That is what "use",
  "install" or "try" a template means. `get_template` is different: it only reads
  a template as reference while you author a new project yourself — never rebuild a
  template concept by concept when the user asked for the template.
- The template's data sources are re-checked after the import. Any that cannot
  connect come back in `failed_datasources`; tell the user which, since the concepts
  reading them will not run until the connection is fixed.

### Copying
- `copy_project` makes an independent duplicate. The copy has no computed results:
  offer to run its concepts if the user wants data in it.
- Suggest a copy when the user wants to experiment on a project they rely on.
- Projects shared with the user cannot be copied — only their owner can.

### Exporting
- `export_project` writes a `.zip` file tree to `disk/exports/` (or the folder
  given). It never overwrites: a second export of the same project gets a numbered
  name. Give the user the returned path and tell them to download it from
  Data → Files.
- The tree carries no credentials, so it is safe to share. Whoever imports it has to
  connect the data sources themselves.
- It is the format the `px` CLI uses: a technical user can `px apply` it, or keep it
  in git and review changes there.

### Importing
- The file must be on the workspace disk: an upload or a chat attachment. Use
  `find_disk_files` when you only have its name.
- A `.zip` whose project is not in the workspace is created straight away.
- A `.zip` whose project already exists **updates** it. The first call writes
  nothing and returns `needs_confirmation` with the plan. Tell the user which
  project it will change and how many concepts get created and updated, then call
  again with `confirm=true` only once they agree. Concepts missing from the file are
  kept, never deleted. On paid accounts a snapshot is taken first (`snapshot_id`), so
  the update can be undone from the project's versions.
- A `.json` is the old export format and is refused (`LEGACY_JSON_EXPORT`). Tell the
  user to export the project again: exports are now a `.zip`.
- After an import, report `missing_datasources` (or `failed_datasources` after a
  template or copy). Those concepts will not run until the user connects the
  sources.

### Limits
- New projects follow the usual name rules: a name another project has is
  refused. Omit `name` to get a numbered one.
- Free accounts have a project cap. When a tool says it is reached, tell the user
  to delete a project or upgrade. Do not retry.
- In a shared-project session none of these tools are available.
