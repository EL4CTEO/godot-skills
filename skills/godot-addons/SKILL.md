---
name: godot-addons
description: Addons and editor tooling for Godot 4.8 - find, vet, install and maintain plugins (Asset Store, GDExtension compatibility, platform binaries, curated list), and build your own with @tool scripts, EditorScript, EditorPlugin, EditorDock docks and main screens, inspector/import/export plugins, undo/redo, GDExtension. Use when adding or fixing addons or writing editor plugins, docks or importers.
license: MIT
compatibility: Godot 4.8+ (GDScript and C#). Python 3.9+ for scripts/addon_inspect.py.
metadata:
  author: godot-agent-skills
  version: "2.0.0"
---

# Addons and editor tooling (4.8)

**Run it:** `python scripts/addon_inspect.py [DIR]` lists every `addons/<name>/` folder: kind, version, enabled state, GDExtension compatibility versus 4.8, missing native binaries for your export platforms, C# addons in non-.NET projects, Godot 3 code, and stale enabled entries. `--enable NAME`/`--disable NAME` edit `[editor_plugins]` in `project.godot` (close the editor first).

## Using addons

| Kind | Looks like | Notes |
|---|---|---|
| Editor plugin | `addons/x/plugin.cfg` + `@tool` script | must be **enabled** (Project Settings → Plugins). Often adds autoloads and custom nodes on enable |
| GDExtension | `*.gdextension` + native libraries per platform | loads by itself (restart the editor after install). Needs a binary for **every** export target. `compatibility_minimum` must be ≤ 4.8 |
| GDScript library | `.gd` files with `class_name`, no plugin.cfg | nothing to enable. Run `gd_check.py --addons` |
| C# addon | `.cs` files | needs the .NET build. Rebuild with `cs_build.py`; may need NuGet references in your `.csproj` |
| Asset pack | textures, models, sounds | check the license and the import settings |

**Install**
1. Get it from the **Asset Store** (in the editor since 4.7; the old Asset Library is read-only), GitHub releases or itch.io. Prefer a release asset over the default branch.
2. Copy **only** the `addons/<name>/` folder. Leave out the demo project, its `project.godot` and its `.godot/`.
3. `python ../godot-core/scripts/run_godot.py import`, then `addon_inspect.py`, then enable the editor plugins (`--enable NAME` or the Plugins tab).
4. Verify with `gd_check.py --addons`, `cs_build.py` for C#, and `run_godot.py smoke`. Export once to every target platform before you depend on it (`godot-export-platforms`).

**Vet before you depend on it**
- **Version:** the release names 4.8 (or 4.6+/4.7 with no breaking notes). A GDExtension built for a *newer* engine won't load. Older builds usually load forward within 4.x, but test them: 4.8 rejects extension classes that shadow a superclass member.
- **Maintenance:** recent commits, answered issues, a release in the last year.
- **Platforms:** binaries for every target, including Web and mobile. Web needs `variant/extensions_support` for GDExtensions.
- **License:** MIT, Apache, CC0 and zlib are fine for commercial games. GPL/LGPL carry obligations. Assets need their own check (CC-BY needs credits).
- **Footprint:** `git diff project.godot` after enabling shows added autoloads, settings and input actions.
- **Godot 3 code** (`tool`, `export var`, `yield`) means the wrong version. `addon_inspect.py` flags it.

**Maintain**
- Commit `addons/` (it locks the version) and record name, version and source URL in an `ADDONS.md`. CI then builds without network.
- Don't edit addon code in place. Wrap it, or fork it and note the patch.
- Upgrade one addon at a time on a branch: delete the old folder, copy the new one, import, run `addon_inspect.py` and the tests, read the changelog.
- A GDExtension upgrade that crashes the editor: close it, delete `.godot/`, reopen (or start with `--recovery-mode`).
- Keep integrations optional: test `Engine.has_singleton("Steam")` or `ClassDB.class_exists(&"LimboHSM")` first. `ClassDB.can_instantiate` only knows engine and extension classes; since 4.8 it is false for `class_name` scripts.

Addons that work on 4.8, and what is built in now: [references/catalog.md](references/catalog.md). Optional-dependency wrappers: [references/patterns.md](references/patterns.md).

## Building editor tools

Check editor APIs with `../godot-core/scripts/api_lookup.py`; it prints deprecations (`EditorPlugin.add_control_to_dock` → "Use add_dock instead").

**@tool scripts** (code that runs inside the editor)
- `@tool` (GDScript) / `[Tool]` (C#) runs the script in the editor **and** the game. Guard game logic with `if Engine.is_editor_hint(): return`, and editor code with the opposite check.
- Every class a tool script calls must also be `@tool`, or it runs as a placeholder. Errors can crash the editor, so keep tool code small and defensive.
- Nodes a tool creates need `node.owner = get_tree().edited_scene_root` to be saved with the scene.
- Warnings: `_get_configuration_warnings() -> PackedStringArray` plus `update_configuration_warnings()` when inputs change.
- Inspector buttons: `@export_tool_button("Bake", "Bake") var bake := _bake` (C#: `[ExportToolButton]`).
- Dynamic properties: `_get_property_list()`, `_get`, `_set`, `_validate_property(prop)`, then `notify_property_list_changed()`.
- Make changes undoable: `EditorInterface.get_editor_undo_redo()` → `create_action`, `add_do_property`/`add_undo_property`, `commit_action`.

**EditorScript** (one-off automation): `@tool extends EditorScript` with `func _run():`, run from the Script editor (File → Run) or the command palette. Outside the editor use `run_godot.py script` or `scene_edit.py`.

**EditorPlugin** (`addons/<name>/plugin.cfg` + a `@tool extends EditorPlugin` script)
- Pair every `_enter_tree` add with an `_exit_tree` remove. Plugins are disabled and re-enabled during development.
- **Docks:** create an `EditorDock` (experimental), set `title`, `default_slot` and an icon (`icon_name` or `dock_icon`), add your UI as a child, then `add_dock(dock)` / `remove_dock(dock)`. `add_control_to_dock` and `add_control_to_bottom_panel` are deprecated.
- **Main screens are docks in 4.8:** `default_slot = EditorDock.DOCK_SLOT_MAIN_SCREEN` puts a dock next to 2D/3D/Script. `_has_main_screen`, `_get_plugin_icon` and `EditorInterface.get_editor_main_screen()` are deprecated. Switch screens with `EditorInterface.get_dock_by_name("Script").make_visible()` instead of `set_main_screen_editor`.
- Other hooks: `add_tool_menu_item`, `add_inspector_plugin`, `add_node_3d_gizmo_plugin`, `add_import_plugin`, `add_scene_post_import_plugin`, `add_export_plugin`, `add_context_menu_plugin` (`EditorContextMenuPlugin._get_menu_options`, 4.8), `add_autoload_singleton`, and viewport input (`_handles` + `_forward_3d_gui_input`/`_forward_canvas_gui_input`).
- Custom node types: prefer `class_name` + `@icon("res://addons/x/icon.svg")` to `add_custom_type`.
- `EditorInterface` (a singleton) gives `get_edited_scene_root()`, `get_selection()`, `get_resource_filesystem().scan()`, `edit_node()`, `open_scene_from_path()`, `get_editor_settings()`, and `get_base_control()` for theme colors.

**Import and export pipeline**
- Per-asset scene tweaks: an `EditorScenePostImport` script (`_post_import(scene)`) set as "Import Script" in the Import dock. Project-wide: `EditorScenePostImportPlugin`.
- New file formats: `EditorImportPlugin` (`_get_recognized_extensions`, `_get_save_extension`, `_get_resource_type`, `_get_import_options`, `_import` → `ResourceSaver.save` to `save_path + "." + ext`).
- Export-time changes: `EditorExportPlugin` (`_export_begin`, `_export_file` → `skip()`/`add_file()`, `_get_export_features`).

**GDExtension** (native code)
- Use it for C++/Rust/Swift speed or native SDKs (Steam, platform services). Otherwise GDScript or C# is simpler.
- A `.gdextension` file sets the entry symbol, `compatibility_minimum = "4.8"` and per-platform libraries. Build against the `godot-cpp` that matches the engine (`--dump-extension-api` writes the API JSON; `--validate-extension-api` checks an older dump).
- Don't register a member with the name of a superclass member (4.8 refuses it). Loaded extensions are listed in Project Settings, and `GDExtensionManager.load_extension()` loads one at runtime.

**Distribution:** keep everything under `addons/<name>/` (LICENSE, README, `plugin.cfg`, icons), with no paths outside it. Publish on the Asset Store or as a git submodule, with semver in `plugin.cfg`.

Tool node with warnings and dynamic properties, EditorScript batch fix, plugin with a dock and a main screen, context menu, inspector plugin, post-import script, export plugin (compiled by the tests): [references/tooling.md](references/tooling.md)
