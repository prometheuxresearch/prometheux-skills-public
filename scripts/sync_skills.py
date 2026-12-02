#!/usr/bin/env python3
"""Generate the plugin's skills from prometheux-skills.

prometheux-skills is the single source of truth: jarvispy serves the same
playbooks to its in-app assistant and over MCP. This script copies them into
plugins/prometheux/skills/ in the shape Claude Code expects:

  - `name` becomes the folder id (lowercase-hyphen), not the readable title
  - `when_to_use` is folded into `description`, which is what Claude reads to
    decide when to load a skill (dropped with a WARN if that would pass 1024
    characters)
  - skills that only make sense inside the Prometheux web app are left out

Usage: scripts/sync_skills.py [path-to-prometheux-skills]   (default ../prometheux-skills)
Exits 1 when a source skill cannot be converted.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "plugins" / "prometheux" / "skills"

# Only meaningful inside the Prometheux web app's own chat.
EXCLUDED = {
    "handle-attachment",  # reads the app's <attachment> blocks
    "connect-via-mcp",  # tells an outside client how to connect; the plugin already is connected
}

MAX_DESCRIPTION = 1024
WARNINGS: list[str] = []


def convert(source: Path) -> str:
    text = source.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("no front matter")
    _, front, body = text.split("---\n", 2)
    meta = yaml.safe_load(front)
    description = meta["description"].strip()
    when = (meta.get("when_to_use") or "").strip()
    if len(description) > MAX_DESCRIPTION:
        raise ValueError(f"description is {len(description)} chars (max {MAX_DESCRIPTION})")
    combined = f"{description.rstrip('.')}. {when}" if when else description
    if len(combined) > MAX_DESCRIPTION:
        WARNINGS.append(f"{source.parent.name}: when_to_use dropped, description + when_to_use is {len(combined)} chars")
    else:
        description = combined
    out = {"name": source.parent.name, "description": description}
    return "---\n" + yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=10_000) + "---\n" + body


def main() -> int:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "prometheux-skills") / "skills"
    if not src.is_dir():
        print(f"FAIL: {src} not found")
        return 1
    if TARGET.exists():
        shutil.rmtree(TARGET)
    written, errors = [], []
    for skill in sorted(src.glob("*/SKILL.md")):
        sid = skill.parent.name
        if sid in EXCLUDED:
            continue
        try:
            content = convert(skill)
        except Exception as exc:  # noqa: BLE001 — reported per skill
            errors.append(f"{sid}: {exc}")
            continue
        (TARGET / sid).mkdir(parents=True)
        (TARGET / sid / "SKILL.md").write_text(content, encoding="utf-8")
        written.append(sid)
    for w in WARNINGS:
        print(f"WARN {w}")
    for e in errors:
        print(f"FAIL {e}")
    print(f"{'FAIL' if errors else 'PASS'}: {len(written)} skills written, {len(EXCLUDED)} excluded, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
