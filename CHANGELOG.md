# Changelog

## 2.1.0
Scripts
- `run_godot.py`: `push_error`, missing nodes and other errors raised inside the engine now fail the smoke run and point at the script line that caused them (they were dropped). Imports first when a `class_name` changed.
- `gd_check.py`, `shader_check.py`: a path that doesn't exist is an error, not a clean check. `gd_check.py` re-imports only when needed, so repeated checks take under a second.
- `test_run.py` picks up new `class_name`s and never reports results of an earlier run. `export.py` ignores files left by an earlier export and has `--patches`.
- `scene_edit.py`: moving a Node3D keeps its global transform, typed arrays are saved (they were silently lost), exported Node references with `{"node": "Path"}`, `class_name` Resources in `{"new": ...}`.
- `project_inspect.py` reads the input map as 4.8 writes it.
- Fewer tokens: `migrate_scan.py` groups findings by rule (**output format changed**: `findings[].at` lists the locations, `by_rule` is gone), and `api_lookup.py` shortens very big classes and lists no accessors in searches.

Installers
- `npx ... --agent a,b` and `--skills a,b` work on Windows. Unknown skill names are an error. Leftover folders without a `SKILL.md` and `__pycache__` are no longer installed.

Skills
- Security: `ConfigFile` and `str_to_var()` can run embedded scripts, so they are no longer described as safe for shared files. The mod loader reads `mod.json` instead of `mod.cfg`, and mounts dependencies first.
- Fixed examples that compiled but misbehaved: camera shakes (noise too slow), juicy button, 2D hit flash and outline (color squared, modulate lost), story conditions with unset flags, dialogue choices focus, Tween cutscene that always ran into its timeout, AnimationTree paths, graphics presets, enemies that never turned, chunk normals and shutdown, inventory icon, C# volume slider, menu focus, Stamina start value, scene manager. Saves are written atomically.
- Smaller loads: the largest references are split by topic (navigation / enemy AI, 2D levels / 3D terrain, dialogue / quests), duplicates are gone and the routing list in `godot-core` is shorter.
- CI workflow uses the current GitHub Actions versions (Node.js 24).
- `validate_skills.py` warns about references over ~3k tokens.

## 2.0.0
Godot 4.8. For Godot 4.7 projects keep using 1.1.2.
- Every skill, script and code example is updated to and tested on Godot 4.8 stable. C# uses `Godot.NET.Sdk/4.8.0` with `net10.0` (.NET 10 SDK).
- 27 skills became 23. Merged: `godot-3d-rendering` + `godot-3d-gameplay` → `godot-3d`; `godot-export-ci` + `godot-mobile-web` → `godot-export-platforms`; `godot-editor-tooling` → `godot-addons`. Removed: `godot-xr`. The installers delete the old folders on a full install.
- New 4.8 content: Trail3D, theme sounds, fit-to-box text, FuzzySearch, allocation-free physics queries, AnimationTree observers, Makima interpolation, gamepad touchpads, long press, device orientation, decals in the Compatibility renderer, contact shadows, texture streaming, resumable downloads, main-screen docks and context menu plugins, Android SDK setup, .NET 10 and `[IgnoreMember]`.
- `migrate_scan.py`: new 4.7 → 4.8 rules (removed `_enter_world`, `Image.compress` ASTC argument, old csproj SDK or framework, main-screen plugins, `SpinBox.prefix`, and more). It also scans `project.godot`.
- `cs_build.py`: reads the SDK version from the engine's own packages, writes `net10.0` projects for 4.8 and checks for it in `--doctor`.
- `godot-addons` has a dated catalog with versions checked for 4.8 and a list of addons the engine now replaces.
- Tests run GdUnit4 6.2.3 and gdUnit4Net (api 5.1.0-rc7, adapter 3.2.0).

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
