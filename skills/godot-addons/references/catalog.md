# Addon catalog for Godot 4.8

Checked on 2026-12-12, two days after 4.8 shipped. Confirm the newest release before installing: versions move fast, and a GDExtension must name your engine version.

| Need | Addon | Status on 4.8 |
|---|---|---|
| Unit tests | GdUnit4 (GDScript), gdUnit4Net (C#) | GdUnit4 6.2.3 passes this repo's test suite on 4.8; see `godot-testing-debug` |
| Behavior trees + state machines | LimboAI | 1.9.0 requires Godot 4.8 (GDExtension or module). Use 1.8.x on 4.6/4.7 |
| Behavior trees (pure GDScript) | Beehave | 2.9.3 (released for 4.7; GDScript only, so test it on 4.8) |
| Dialogue | Dialogue Manager | v4.2 (released for 4.7). See `godot-narrative` for Dialogic 2 (alpha) and Yarn Spinner |
| Camera behaviors (follow, framing, blends) | Phantom Camera | 0.12.x, 2D and 3D |
| Terrain (sculpting, texturing, LOD) | Terrain3D | 1.1.0 supports 4.8 (GDExtension, C# bindings) |
| Steam | GodotSteam | 4.24 (Steamworks 1.65). Use the GDExtension build, not a custom engine, unless you need its multiplayer peer |
| Google Play purchases | GodotGooglePlayBilling (official, 3.x) or AndroidIAPP | Android plugin v2, needs a Gradle build |
| Mods | Godot Mod Loader | 7.x: script extensions and hooks; see `godot-modding-dlc` |
| Procedural tiles | Wave Function Collapse (AlexeyBond) | TileMapLayer and GridMap; last release 2024, test before relying on it |

## Built in: don't install an addon for these
| Feature | Built-in replacement |
|---|---|
| Jolt physics | built in since 4.4, default for new projects since 4.6 |
| Tween and easing libraries | `Tween` |
| Autotiling | TileSet terrains on `TileMapLayer` |
| Simple IK | IK modifiers (4.6): `TwoBoneIK3D`, `FABRIK3D`, `CCDIK3D` |
| Virtual joystick | `VirtualJoystick` (4.7) |
| 3D trails (sword slashes, tire tracks) | `Trail3D` (4.8) |
| UI click and hover sounds | theme sound items (4.8), see `godot-ui` |
| Fuzzy search in lists | `FuzzySearch` (4.8, experimental) |
| Decals on Web | `Decal` works in the Compatibility renderer since 4.8 |
