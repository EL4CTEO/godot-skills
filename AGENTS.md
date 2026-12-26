# Godot Agent Skills: agent instructions

This repo contains Agent Skills (`skills/<name>/SKILL.md`, agentskills.io format) for **Godot 4.8** (standard and .NET builds, GDScript and C#). Codex, OpenCode, Gemini CLI, Copilot and Cursor read them from `.agents/skills`, and Claude Code reads `.claude/skills` (see `install/`).

## Using the skills
- Start any Godot task with `skills/godot-core/SKILL.md`. It routes to the right skill and defines the verification loop.
- **Never guess an API:** `python skills/godot-core/scripts/api_lookup.py Class.member` reads the installed engine and returns GDScript and C# signatures, defaults and deprecations.
- Run scripts; don't read them. Every `skills/*/scripts/*.py` documents its flags in its docstring and prints one compact JSON result. Set `GODOT_EXE` if the engine isn't found.
- Load a skill's `references/*.md` only when the SKILL.md points you there.
- Verify edits: `gd_check.py` (GDScript), `cs_build.py` (C#), `shader_check.py` (shaders), `run_godot.py smoke`, `test_run.py`. Project checks: `migrate_scan.py` (stale APIs), `addon_inspect.py` (addons), `serve_web.py --check` (Web exports).

| Skill | Use for |
|---|---|
| godot-core | API lookup, headless runs, scene editing, project facts, 4.5–4.8 changes (start here) |
| godot-gdscript | typed GDScript, signals and await, patterns, compile check |
| godot-csharp | .NET setup, partial classes, signals, marshaling, interop, build errors |
| godot-architecture | folders, composition, autoloads, Resources, state machines, saves |
| godot-2d | TileMapLayer, Parallax2D, Camera2D, pixel art, 2D lights |
| godot-3d | renderers, Environment, lights, GI, materials, import, decals, cameras (third-person, orbit, RTS), GridMap, CSG, interactables |
| godot-physics | Jolt, CharacterBody, RigidBody, Areas, queries, ragdolls |
| godot-ui | Controls, containers, themes, UI sounds, focus navigation, localization, accessibility |
| godot-input | actions, rebinding, gamepads, gyro, touchpads, touch, VirtualJoystick |
| godot-animation | AnimationPlayer/Tree, observers, Tween, root motion, IK framework |
| godot-shaders-vfx | shading language, stencil, particles, Trail3D, compositor, shader check |
| godot-audio | buses, 3D audio, adaptive music |
| godot-networking | multiplayer, RPC, replication, HTTP |
| godot-performance | profiling, MultiMesh, servers, threads |
| godot-export-platforms | presets, templates, signing, GitHub Actions, safe area, lifecycle, touch, IAP, Web threads/hosting, web server |
| godot-testing-debug | GdUnit4, gdUnit4Net, debugging, Logger |
| godot-navigation-ai | navmesh, agents, avoidance, AStarGrid2D, enemy AI, behavior trees |
| godot-procedural | seeded RNG, noise, caves/dungeons, heightmap meshes, chunks |
| godot-migration | Godot 3 → 4.8, 4.x → 4.8, Unity concepts, stale-API scanner |
| godot-narrative | dialogue addons vs custom, typewriter boxes, quests, cutscenes |
| godot-modding-dlc | PCK mods, manifests, load order, runtime assets, DLC, patches |
| godot-game-feel | screen shake, hit-stop, flashes, tweens, Movie Maker |
| godot-addons | Asset Store, vetting, GDExtension checks, curated 4.8 list, @tool, EditorPlugin/EditorDock, importers |

## Working on this repo
- Shared helper: edit `shared/_godotx.py` only, then run `python tools/sync_shared.py`.
- Validate: `python tools/validate_skills.py --strict` (spec, token budgets, links, script contract). `python tools/trigger_check.py` checks routing.
- Test: `python tools/run_tests.py [filter]` needs Godot 4.8 (.NET build plus the .NET 10 SDK for C# tests; set `GODOT_EXE`). Every ```gdscript, ```csharp and ```gdshader block in the skills is compiled on the real engine. Keep blocks complete and compilable.
- Keep each SKILL.md under ~2.5k tokens, each reference under ~3k (split by topic) and each description under 400 characters. Verify every API claim with `api_lookup.py` against 4.8 before writing it.
