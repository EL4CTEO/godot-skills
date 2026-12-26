---
name: godot-migration
description: Upgrade or port a project to Godot 4.8 - Godot 3 to 4 (converter, GDScript 2.0, C# partial classes, shaders, TileMap, physics), 4.0-4.7 to 4.8 breaking changes, C# csproj, SDK and .NET 10 bumps, and Unity or Unreal concept mapping to Godot nodes, scenes, signals and Resources. Includes a scanner that lists every stale API in a project. Use when upgrading, porting or converting a project.
license: MIT
compatibility: Godot 4.8+ (GDScript and C#). Python 3.9+ for scripts/migrate_scan.py.
metadata:
  author: godot-agent-skills
  version: "2.1.0"
---

# Migration and Porting (to 4.8)

**Run it first:** `python scripts/migrate_scan.py [DIR]` reports the project's Godot version (`config_version=4` means Godot 3, `5` means Godot 4; `config/features` gives the 4.x minor) and every stale API, grouped by rule with one fix and the first 10 locations each. `--rule NAME --limit 500` lists them all. It's static and fast; it never edits files.

## Always
1. **Commit or copy the project first.** The converter and the editor rewrite files with no backup.
2. Upgrade one step at a time where it's cheap: the latest 3.x (3.6) before 4.x; for 4.x projects, open them directly in 4.8 (its Project Manager offers to run the upgrade tool).
3. Let the editor import once (`run_godot.py import`), then loop: `migrate_scan.py` → fix → `gd_check.py`/`cs_build.py` → `run_godot.py smoke` until all are clean (`godot-core` verification loop).
4. Re-save resources so the diffs stop: **Project → Tools → Upgrade Project Files** (rewrites `.tscn`/`.tres` in the 4.8 format: 4.6+ scenes carry `unique_id=`, and 4.8 writes Object values one property per line). Do it in one commit so later diffs stay small. Commit the `*.uid` files.
5. Delete `.godot/` if the editor shows ghost errors after the upgrade (it's a cache, and it rebuilds).

## Godot 3 → 4.8
1. Dry run: `python scripts/migrate_scan.py DIR --convert` (wraps `--validate-conversion-3to4`) lists what the converter would change. Then `--convert --apply` (wraps `--convert-3to4`). Raise `--max-kb`/`--max-lines` for huge files (defaults 4000 KB, 100000 lines).
2. The converter renames classes, properties, `export`/`onready`/`yield`, many methods, shader built-ins and `.shader` → `.gdshader`. It also renames **node names in paths** (`$Camera` → `$Camera3D`) while the scene nodes keep their old names, so check every `$`/`get_node` path.
3. Then fix by hand what it can't do (the scanner finds most of these):
| Area | What to do |
|---|---|
| `setget`, `connect("sig", obj, "m", binds)`, `funcref`, RPC keywords | property `set/get` blocks, `sig.connect(m.bind(...))`, Callables, `@rpc(...)` |
| `move_and_slide(vel, up, ...)` | the converter emits `set_velocity(); move_and_slide(); velocity = velocity`: clean it up to `velocity` + `move_and_slide()`, and retune `floor_snap_length` and `floor_max_angle` |
| `Tween` node, `interpolate_property` | `create_tween().tween_property(...)` |
| `TileMap` | TileSets need re-setup (terrains replace autotile), then extract layers to `TileMapLayer` nodes (TileMap bottom panel) |
| Physics feel | gravity, friction, snapping and the engine changed. New 4.6+ projects use Jolt; a converted project keeps GodotPhysics3D until you switch `physics/3d/physics_engine` |
| Lighting/look | GLES3 → Compatibility, GLES2 doesn't exist. GIProbe → VoxelGI/SDFGI, tonemapping and glow differ, so retune the Environment (`godot-3d`) |
| Shaders | `SCREEN_TEXTURE`/`DEPTH_TEXTURE` → `uniform sampler2D x : hint_screen_texture`/`hint_depth_texture`; `hint_color` → `source_color`; see the scanner's `shader3-*` rules |
| Particles | `Particles` → `GPUParticles3D`. Process materials convert, but retune emission and sub-emitters |
| `OS.*` window and time APIs | `DisplayServer`, `get_window()`, `Time` |
| Files | `File.new()`/`Directory` → static `FileAccess.open()`/`DirAccess.open()` (they return null on error: check `FileAccess.get_open_error()`) |
| Plugins and addons | most Godot 3 addons don't work: get the 4.x version (`godot-addons`). GDNative → GDExtension (a rebuild against godot-cpp) |
| C# | regenerate the project: **Project → Tools → C# → Create C# solution** (`Sdk="Godot.NET.Sdk/4.8.0"`, `net10.0`). Then `partial` classes, `[Signal] delegate void XEventHandler()`, `+=` signal events, `double delta`, `GodotObject`, `Instantiate<T>()`, `Godot.Collections` types (`godot-csharp`) |
| Networking | the high-level multiplayer API was rewritten. Port to `MultiplayerSpawner`/`Synchronizer` and `@rpc` (`godot-networking`) |
Stale-name tables for writing new code: `../godot-core/references/godot3-traps.md`.

## 4.0–4.7 → 4.8
- Open the project in 4.8; it upgrades `project.godot` and `config/features`. Breaking changes per version are in `../godot-core/references/whats-new.md`. The scanner flags the code-level ones (`get_rpc_config`, `get_as_text(bool)`, BlendSpace `sync`, `device == 0`, C# `Animation.Length` as `double`, `StringName` animation names).
- C#: install the **.NET 10 SDK**, set `Sdk="Godot.NET.Sdk/4.8.0"` and `<TargetFramework>net10.0</TargetFramework>` in the `.csproj` (every platform, Android included; the scanner flags older SDKs and frameworks), rebuild, and fix the source breaks.
- **4.7 → 4.8 code fixes** (scanner rules in brackets): `Node3D._enter_world`/`_exit_world` → `NOTIFICATION_ENTER_WORLD`/`EXIT_WORLD` [`world-callbacks-removed`]; `Image.compress(mode, source, astc_format)` now takes an `Image.CompressProfile` [`image-compress-astc`]; C# `AnimationNodeBlendSpace2D.Triangles` is gone [`blendspace-triangles`]; `ClassDB.can_instantiate()` is false for `class_name` scripts [`can-instantiate-global-class`]; a script can't extend its own inner class; editor plugins move main screens to docks and `_popup_menu` to `_get_menu_options` [`main-screen-plugin`, `editor-virtuals-renamed`] (`godot-addons`).
- **4.8 cleanups** (info rules): drop a hand-written Alt+Enter fullscreen toggle, `SpinBox.prefix`/`suffix` → `format`, triple-quoted strings used as comments → `#` comments. Also `@onready var x := $N as T` → `@onready var x: T = $N` (new `onready_with_cast` warning).
- `TileMap` → `TileMapLayer`, `ParallaxBackground` → `Parallax2D`, `SkeletonIK3D` → the IK modifiers: deprecated, not removed, so migrate when you touch that code.
- Behavior to retest: `Resource.duplicate(true)` (4.5), async navigation map updates (4.5), TileMapLayer physics chunking (4.5), the glow defaults (4.6), thinner antialiased lines (4.7), `AudioStreamPlayer2D/3D.area_mask` default 0 (4.7), gamepad gyro auto-calibration and compositor effects that read depth with MSAA (4.8, `access_resolved_depth`).
- Existing projects keep their renderer, physics engine and stretch settings. New defaults apply only to new projects.
- Re-export with matching 4.8 export templates (`godot-export-platforms`). Android Gradle builds: 4.8 recreates `res://android/build` after the upgrade, so re-apply custom edits at the new paths (`GodotApp.java` and `res` now live under `android/build/dataLib/src/main/`).
- Addons: update each one to a 4.8 build, GDExtensions first (`godot-addons`).

## Porting from Unity or Unreal
Think in **scenes of nodes**, not GameObjects with components. A scene is a prefab, a level and a component at once.
| Unity | Godot 4.8 |
|---|---|
| GameObject + components | node tree; one script per node; compose with child nodes (`godot-architecture`) |
| Prefab / prefab variant | `PackedScene` (`.tscn`) / inherited scene |
| ScriptableObject | `Resource` (`.tres`) with `@export` fields |
| `Awake`/`Start`/`Update`/`FixedUpdate` | `_init`/`_ready`/`_process(delta)`/`_physics_process(delta)` |
| Coroutines, `async` | `await` on signals and timers (C# `await ToSignal(...)`) |
| UnityEvent, C# events | signals |
| Tags, layers | groups (`add_to_group`), collision layers/masks, visual `layers` |
| `DontDestroyOnLoad`, singletons | autoloads |
| `Resources.Load`, Addressables | `preload`/`load`, `ResourceLoader.load_threaded_request` |
| PlayerPrefs | `ConfigFile` in `user://` |
| Rigidbody / CharacterController | `RigidBody3D` / `CharacterBody3D` |
| Animator + state machine | `AnimationTree` with a state machine |
| UGUI / UI Toolkit | `Control` nodes + containers + `Theme` |
| Input System actions | Input Map actions (`godot-input`) |
| `transform.forward` (+Z) | `-global_basis.z` (**−Z is forward**; Godot is right-handed, Y-up, 1 unit = 1 m) |
| `Debug.Log` | `print()` / `GD.Print()`; `push_warning`/`push_error` |
Unreal: Actor → Node3D scene; Blueprint → GDScript or C# script on the node; GameMode/GameInstance → autoloads; Components → child nodes; DataAsset → Resource; Level streaming → `load_threaded_request` + `add_child`.

Godot 3 → 4 C# and GDScript before/after, Unity-style component patterns in Godot, and a migration checklist (compiled by the tests): [references/porting.md](references/porting.md)
