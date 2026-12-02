# Prometheux skills (public)

Prometheux skills and plugins for AI agents (Agent Skills standard), packaged as a Claude Code marketplace. The plugin lives in
[`plugins/prometheux`](plugins/prometheux) — see its README for what it does.

## Install (Claude Code)

```
/plugin marketplace add prometheuxresearch/prometheux-skills-public
/plugin install prometheux@prometheux-skills
```

## Where the skills come from

> Generated from a private source repo. Open issues here, but don't edit
> `skills/` — changes are overwritten by the next sync.

`plugins/prometheux/skills/` is **generated** — do not edit it here. The source
of truth is the private `prometheux-skills` repo, which jarvispy also serves to
the in-app assistant and over MCP. To update:

```
scripts/sync_skills.py ../prometheux-skills      # needs pyyaml; prints PASS/FAIL
claude plugin validate --strict plugins/prometheux
claude plugin validate --strict .
```

Then raise `version` in `plugins/prometheux/.claude-plugin/plugin.json`
and commit. The Claude directory publishes each new commit on the tracked
branch as a new version, so commit only what should ship.

The sync renames each skill to its folder id, folds `when_to_use` into
`description` (max 1024 characters; dropped with a WARN when too long) and leaves out skills that only make sense
inside the Prometheux web app (`handle-attachment`, `connect-via-mcp`).
