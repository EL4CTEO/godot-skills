<p align="center"><img src="assets/banner.png" alt="Godot Skills" width="640"></p>

<p align="center">
  <a href="https://www.npmjs.com/package/@el4cteo/godot-skills"><img alt="npm" src="https://img.shields.io/npm/v/@el4cteo/godot-skills?logo=npm"></a>
  <a href="https://github.com/EL4CTEO/godot-skills/releases"><img alt="Release" src="https://img.shields.io/github/v/release/EL4CTEO/godot-skills"></a>
  <a href="https://github.com/EL4CTEO/godot-skills/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/EL4CTEO/godot-skills/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Godot 4.7.2" src="https://img.shields.io/badge/Godot-4.7.2-478cbf?logo=godotengine&logoColor=white">
  <img alt="GDScript and C#" src="https://img.shields.io/badge/GDScript%20%7C%20C%23-supported-478cbf">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
</p>

# Godot Agent Skills

27 Godot **4.7** skills for AI coding agents (Claude Code, Codex, OpenCode, Gemini CLI, Copilot, Cursor), GDScript and C#/.NET.

Agents look up exact APIs from **your installed engine**, edit scenes safely through Godot itself, and verify with real compile, test and export runs. Every code example is compiled on Godot 4.7.2 by the test suite.

**Tip:** use Godot .NET with C# if you can: models know C# better and the compiler catches mistakes early. Pick GDScript if you need web export (not supported for C# in 4.x).

## Install

**Claude Code** (plugin):
```
/plugin marketplace add EL4CTEO/godot-skills
/plugin install godot-agent-skills@godot-agent-skills
```

**Codex**

```bash
codex plugin marketplace add EL4CTEO/godot-skills
codex plugin add godot-agent-skills@godot-agent-skills
```

**npm** (any agent):
```bash
npx @el4cteo/godot-skills
```

**Any agent** (clone, then run the installer):
```bash
git clone https://github.com/EL4CTEO/godot-skills
./godot-skills/install/install.sh          # macOS / Linux
.\godot-skills\install\install.ps1         # Windows
```
Installs to `~/.claude/skills` and `~/.agents/skills` (read by Codex, OpenCode, Gemini CLI, Copilot, Cursor). Options: `--agent claude|codex|opencode|gemini|copilot|cursor|all`, `--project DIR`, `--skills a,b`, `--uninstall` (PowerShell: `-Agent`, `-Project`, `-Skills`, `-Uninstall`).

**Requirements:** Godot 4.7+ (standard or .NET) and Python 3.9+. For C#, the .NET 8+ SDK. If Godot isn't found automatically, set `GODOT_EXE`.

## Skills

| Skill | What it does |
|---|---|
| `godot-core` | Start here: API lookup, headless runs, scene editing, what's new |
| `godot-gdscript` | Typed GDScript, signals, await, compile check |
| `godot-csharp` | .NET setup, signals, interop, build errors |
| `godot-architecture` | Project structure, autoloads, Resources, saves |
| `godot-2d` | TileMapLayer, Parallax2D, cameras, pixel art |
| `godot-3d-rendering` | Renderers, lighting, GI, materials, import |
| `godot-physics` | Jolt, character controllers, raycasts, ragdolls |
| `godot-ui` | Menus, themes, gamepad focus, localization |
| `godot-input` | Rebinding, gamepads, gyro, touch |
| `godot-animation` | AnimationTree, Tweens, root motion, IK |
| `godot-shaders-vfx` | Shaders, particles, post effects, shader check |
| `godot-audio` | Buses, 3D sound, adaptive music |
| `godot-networking` | Multiplayer, RPCs, replication, HTTP |
| `godot-performance` | Profiling, MultiMesh, threads |
| `godot-export-ci` | Exports, signing, GitHub Actions |
| `godot-editor-tooling` | Tool scripts, editor plugins, importers |
| `godot-testing-debug` | GdUnit4, gdUnit4Net, debugging |
| `godot-xr` | OpenXR VR/AR |
| `godot-navigation-ai` | Pathfinding, avoidance, enemy AI, behavior trees |
| `godot-3d-gameplay` | Third-person cameras, GridMap and CSG levels |
| `godot-procedural` | Noise, dungeons, caves, terrain meshes, chunks |
| `godot-migration` | Godot 3 or older 4.x to 4.7, Unity porting, API scanner |
| `godot-mobile-web` | Safe areas, app lifecycle, purchases, Web hosting |
| `godot-narrative` | Dialogue, choices, quests, cutscenes |
| `godot-modding-dlc` | Mod loading, PCK packs, DLC, patches |
| `godot-game-feel` | Screen shake, hit-stop, juice, trailer capture |
| `godot-addons` | Vetting and installing plugins, curated 4.7 list |

## Try it

> "Add a player with coyote-time jumping and a camera that shakes on landing."
> "My C# build fails after upgrading to 4.7, fix it."
> "Add enemies that patrol, spot the player and chase them around obstacles."

## Development

```bash
python tools/validate_skills.py --strict   # spec, token budgets, links
python tools/trigger_check.py              # skill routing
python tools/run_tests.py                  # real-engine tests (set GODOT_EXE if needed)
```

## Contributors

<a href="https://github.com/EL4CTEO/godot-skills/graphs/contributors"><img src="https://contrib.rocks/image?repo=EL4CTEO/godot-skills" alt="Contributors"></a>

## Credits

Godot logo by Andrea Calabró, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
