---
name: godot-export-platforms
description: Ship Godot 4.8 games - export presets, templates, headless CLI export, PCK/patches, signing, GitHub Actions CI, platform notes (Windows, macOS, Linux, Android, iOS, Web, server), plus phone and browser behavior - safe areas, touch, app lifecycle, back button, battery, permissions, purchases, Web threads and COOP/COEP hosting. Use when exporting, signing, setting up CI, or for mobile/Web builds.
license: MIT
compatibility: "Godot 4.8+ (Web: GDScript only). Python 3.9+ for scripts/export.py and scripts/serve_web.py."
metadata:
  author: godot-agent-skills
  version: "2.1.0"
---

# Export, CI and platforms (4.8)

**Run it:**
- `python scripts/export.py --list` shows presets and whether templates are installed. `python scripts/export.py "Windows Desktop" [--debug|--pack|--patch --patches base.pck] [--out path]` exports headless and verifies the file. C# projects are built by the export.
- `python scripts/serve_web.py build/web --check` inspects a Web export (threads, sizes, hosting warnings). Without `--check` it serves the folder with COOP/COEP headers and prints the URL. Run it in the background; a browser must open it.

Touch controls and `VirtualJoystick` are in `godot-input`, UI layout in `godot-ui`, renderer limits in `godot-3d`.

## Presets and templates
- `export_presets.cfg` (commit it) holds the presets. **Secrets go to `.godot/export_credentials.cfg`** (never commit `.godot/`). Create presets in the editor (Project → Export; 4.8 has a filter box for options). A preset written by hand needs `name`, `platform`, `runnable`, `export_filter`, `include_filter`, `exclude_filter`, `export_path` and a `[preset.N.options]` section.
- List a platform's options and defaults with `api_lookup.py EditorExportPlatformWindows` (also `...Android`, `...Web`, `...MacOS`, `...LinuxBSD`, `...IOS`).
- Feature tags: platform (`windows`, `android`, `web`), `debug`/`release`, `dedicated_server`, plus custom tags per preset (`demo`, `steam`). Test with `OS.has_feature("steam")` and override project settings per tag.
- Resources: export everything, selected scenes or resources, or "Dedicated Server" (strips textures and audio). Exclude `test/`, `*.md` and dev tools with `exclude_filter`.
- **Shader baker:** `shader_baker/enabled = true` per preset removes first-run shader hitches (slower export).
- **Templates must match the editor exactly:** `4.8.stable` for the standard editor, `4.8.stable.mono` for .NET. A .NET editor exports **only** with .NET templates, even for GDScript-only projects. Install them from Editor → Manage Export Templates. In CI, unzip `Godot_v4.8-stable[_mono]_export_templates.tpz` into `~/.local/share/godot/export_templates/<ver>/` (Windows: `%APPDATA%\Godot\export_templates\<ver>\`). `export.py` reports the exact missing path.

## CLI
`godot --headless --path P --export-release "<preset>" build/game.exe` (also `--export-debug`, `--export-pack "<preset>" out.pck|.zip`, `--export-patch "<preset>" out.pck --patches base.pck`). Run `--import` first on fresh clones. The output folder must exist. Exit code 0 doesn't always mean success, so check that the artifact exists (`export.py` does both).

## Platform notes
| Platform | Must know |
|---|---|
| Windows | `binary_format/embed_pck` gives a single exe. Sign with `codesign/*` or env vars `GODOT_WINDOWS_CODESIGN_IDENTITY/_IDENTITY_TYPE/_PASSWORD`. Ship the console wrapper only for debugging. |
| macOS | Sign and notarize, or Gatekeeper blocks the app: `GODOT_MACOS_CODESIGN_CERTIFICATE_FILE/_PASSWORD`, `GODOT_MACOS_NOTARIZATION_API_UUID/_API_KEY/_API_KEY_ID`. Universal by default; 4.8 can export one architecture (`binary_format/architecture` = `arm64` or `x86_64`) at about half the size. |
| Linux | x86_64 and arm64 templates. Ship the `.pck` alongside or embed it. |
| Android | **4.8: Project → Setup Android Build… downloads the Java and Android SDKs** and keeps the Gradle project in `res://android/build` valid (it is recreated after an editor upgrade). Keystores: `keystore/*` or `GODOT_ANDROID_KEYSTORE_RELEASE_PATH/_USER/_PASSWORD` (and `_DEBUG_*`). Gradle build (`gradle_build/use_gradle_build`) is required for plugins, AAB (Google Play) and AAR (embed in another app); turn on `gradle_build/minification` for release. C# targets net10.0. Ship arm64-v8a. |
| iOS | The export is an Xcode project: build and sign in Xcode on macOS. `.gdip` plugins can pull Swift Package Manager dependencies (4.8). |
| Web | **No C# in Godot 4.** Compatibility renderer only. See "Web" below for threads and hosting. |
| Server | A preset with "Dedicated Server" resources and the `dedicated_server` tag, run with `--headless`. |

Consoles need a licensed porting partner. Steam: GodotSteam (GDExtension), with `steam_appid.txt` next to the exe during development only. PCK encryption needs custom templates built with `GODOT_SCRIPT_ENCRYPTION_KEY`; it deters casual extraction and isn't DRM.

**CI:** the workflow in [references/ci.md](references/ci.md) runs import, GDScript check, C# build, tests and exports on Linux runners with cached templates. Keep the Godot version in one variable, pinned to the editor the team uses.

## Phones: screen, touch, lifecycle
- Renderer: Mobile for modern phones with 3D (`rendering_method.mobile`), Compatibility for old Android and widest reach. Import textures with `rendering/textures/vram_compression/import_etc2_astc = true`.
- Stretch `canvas_items` + aspect `expand`. Design for 16:9, test 19.5:9 phones and 4:3 tablets, anchor the HUD to corners. Orientation: `display/window/handheld/orientation` or `DisplayServer.screen_set_orientation()`.
- **Safe area:** `DisplayServer.get_display_safe_area()` (screen pixels) and `get_display_cutouts()`. Convert to viewport units and pad a `MarginContainer` around the HUD. Backgrounds go edge to edge; buttons stay inside.
- Touch targets ≥ 48 dp. `emulate_mouse_from_touch` (default on) makes Controls work with taps. For gameplay use `InputEventScreenTouch`/`InputEventScreenDrag` with `index`, and track two touches yourself for pinch. Long press: `InputEventScreenTouch.long_press` (4.8; the long-press-as-right-click setting is deprecated). Test on desktop with `emulate_touch_from_mouse`.
- Virtual keyboard: `LineEdit.virtual_keyboard_type`. Shift the UI by `DisplayServer.virtual_keyboard_get_height()`.

| Event | Do |
|---|---|
| `NOTIFICATION_APPLICATION_PAUSED` | **save now** (iOS kills the app after ~5 s), pause audio and the game |
| `NOTIFICATION_APPLICATION_RESUMED` | show a pause menu; don't resume gameplay by itself |
| `NOTIFICATION_APPLICATION_FOCUS_OUT`/`_IN` | pause on desktop and browser tab switches too |
| `NOTIFICATION_WM_GO_BACK_REQUEST` (Android back) | set `get_tree().quit_on_go_back = false` and close menus; quit only from the main menu |

Saves go to `user://` (app-private storage on mobile, IndexedDB on Web): write a temp file, then rename.

- **Battery:** `Engine.max_fps = 60` (or 30, as a setting). Menu-only apps: `application/run/low_processor_mode`. 3D: `rendering/scaling_3d/scale` 0.6–0.8, baked lighting, few dynamic shadows. Phones throttle after minutes, so test 15–20 minute sessions on a mid-range device. Logs: `adb logcat -s godot`.
- **Haptics:** `Input.vibrate_handheld(duration_ms, amplitude)` needs the Android `permissions/vibrate` option.
- **Permissions:** tick them in the preset, then ask at the moment of use with `OS.request_permission("android.permission.RECORD_AUDIO")`; the answer arrives on `get_tree().on_request_permissions_result`.
- **Sensors:** `Input.get_accelerometer()`, `get_gyroscope()`, and `Input.get_device_orientation()` (4.8, experimental; turn on `input_devices/sensors/enable_device_orientation`).
- **Plugins:** Android plugins (v2) are AARs or GDExtensions registered by an `EditorExportPlugin`, and need a Gradle build. Reach them with `Engine.has_singleton("Name")` → `Engine.get_singleton("Name")`, always guarded so desktop builds still run.
- **Purchases:** GodotGooglePlayBilling or AndroidIAPP on Android, a StoreKit plugin on iOS. Wrap them in one `Store` autoload with the same signals everywhere, and validate valuable purchases on a server. Gate ads and analytics behind consent (GDPR/ATT).

## Web
- **Threads:** `variant/thread_support = false` (the default) runs on any https host, including itch.io, GitHub Pages and iOS Safari. `true` gives smoother audio and `WorkerThreadPool`, but the server must send `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` (itch.io: tick "SharedArrayBuffer support"; elsewhere a PWA with `progressive_web_app/ensure_cross_origin_isolation_headers`).
- **Audio** starts only after a user gesture, so open with a "click to start" screen. Web players default to **Sample** playback, which skips bus effects: set `playback_type = AudioServer.PLAYBACK_TYPE_STREAM` on players that need them.
- **Size:** the engine `.wasm` is tens of MB raw and far smaller with brotli/gzip, which the host must apply. Keep the `.pck` small (compressed textures, Ogg audio, lazy-loaded levels).
- **Rendering:** Compatibility only. Decals work there since 4.8; there's no SDFGI, volumetric fog or SSR.
- GDExtensions need `variant/extensions_support`. Feature tags: `web`, plus `web_android`/`web_ios` for mobile browsers (show touch controls).
- JavaScript: `JavaScriptBridge.eval()`, `get_interface("localStorage")`, `create_callback()` (keep a reference to the result), `download_buffer()` to hand a file to the user.
- Fullscreen, pointer lock and clipboard need a user gesture: call them from an input handler.

Lifecycle and back-button handler, touch pinch-zoom, haptics, store wrapper, web bridge, audio unlock, permissions (compiled by the tests): [references/mobile-web.md](references/mobile-web.md)
