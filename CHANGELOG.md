# Changelog

## 1.1.2
- Fixed: `godot-mobile-web` frontmatter `compatibility` is quoted so strict YAML parsers load it (#2, #3, thanks @dennev).
- `validate_skills.py` now lints unsafe plain scalars in every frontmatter field, with regression tests.

## 1.1.1
- Codex: installable via marketplace (#1, thanks @GamerDubz).

## 1.1.0
- 9 new skills: godot-navigation-ai, godot-3d-gameplay, godot-procedural, godot-migration, godot-mobile-web, godot-narrative, godot-modding-dlc, godot-game-feel, godot-addons.
- New scripts: `migrate_scan.py` (stale Godot 3 / 4.x APIs, converter wrapper), `serve_web.py` (Web export check + COOP/COEP server), `addon_inspect.py` (addon compatibility, enable/disable).
- godot-core routes to the new skills.

## 1.0.3
- README recommends the Godot .NET build with C# for AI agents.

## 1.0.2
- README states the skills are based on Godot 4.7.2.

## 1.0.1
- README banner, badges and logo credit.

## 1.0.0
- 18 Godot 4.7 skills for GDScript and C#/.NET.
- API lookup from the installed engine, with C# names, defaults and deprecation flags.
- Scene editing through Godot itself (atomic, autoload-safe).
- Compile checks for GDScript, C# and shaders. Headless smoke runs, tests and exports as JSON.
- Installers for Claude Code, Codex, OpenCode, Gemini CLI, Copilot and Cursor.
- Test suite compiles every code example on Godot 4.7.2.
