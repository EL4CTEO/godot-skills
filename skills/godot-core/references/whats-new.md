# What's new in 4.5 to 4.8 (what to use, what changed)

Sources: diffs of the engine API between 4.4, 4.5, 4.7.2 and 4.8, the official release notes and the migration guides. Check exact signatures with `api_lookup.py`.

## 4.8 (current, Dec 2026; patch releases have no compatibility breaks)
**Use**
- `Trail3D`: sword slashes, tire tracks, projectile trails in every renderer (`lifetime` or `max_length`, `width_curve`, `color_gradient`, billboard mode). See `godot-shaders-vfx`.
- **Theme sounds:** Controls play sounds from theme items (`pressed_sound`, `hover_sound`, `focus_sound`…) on the bus `audio/buses/gui_theme_bus`. Override per node with `add_theme_sound_override()`. See `godot-ui`.
- Text that fits its box: `Label`/`RichTextLabel.resize_font_to_fit` with `minimum_font_size`/`maximum_font_size`. `SpinBox.format` (`"%d px"`), `TabBar.tab_sizing`, `BoxContainer.reverse_sort`, sticky `Tree` rows.
- `FuzzySearch` (experimental): `search(query, target)` and `search_all(query, targets)` return scored `FuzzySearchMatch` objects.
- Physics queries without allocations: `PhysicsDirectSpaceState3D.intersect_ray_into(params, result)` and the other `*_into` methods fill reusable result objects. `RigidBody2D/3D.get_velocity_at_position()`.
- Rendering: screen-space contact shadows for directional lights and multi-bounce AO (Forward+), texture mip streaming (Forward+/Mobile, experimental), `LightmapGI.specular_intensity`, **decals in the Compatibility renderer** (so on Web too), ASTC 6×6 and `Image.CompressProfile`, the import option `mipmaps/preserve_alpha_test_coverage` for foliage.
- Animation: `Animation.INTERPOLATION_MAKIMA` (smooth, no overshoot), `AnimationNodeObserver` objects that emit signals for AnimationTree one-shots, transitions and blend spaces (experimental), `BoneSpaceAdjuster3D` with `Skeleton3D.set_bone_skin_scale()`.
- Input: gamepad touchpads (`Input.get_joy_touchpad_fingers()`), `InputEventScreenTouch.long_press`, `Input.get_device_orientation()`, gyro auto-calibration, a built-in fullscreen toggle (Alt+Enter, action `ui_toggle_fullscreen`).
- `HTTPRequest.keep_partial_download` + `append_to_download_file` resume downloads. `DisplayServer.send_toast_notification()` (Windows). `ResourceLoader.get_resource_type(path)`, `OS.get_preferred_locales()`, `BaseButton.press()`, `Vector2.inverse()`.
- GDScript: `[note]`, `[warning]`, `[tip]`, `[important]` tags in doc comments; wavy underlines for errors; experimental symbol rename.
- C#: .NET 10 (C# 14), `[IgnoreMember]` keeps a member away from Godot, faster interop.
- Shaders: `bool` converts implicitly to `float`/`int`/`uint` constants; VisualShader node groups; `Shader.set_include_path()`.
- Editor: main screens are docks (`EditorDock.DOCK_SLOT_MAIN_SCREEN`), Project → Setup Android Build… installs the Android and Java SDKs, AAR export, a macOS architecture selector, a filter for export options, `Object` values written one property per line in `.tscn`/`.tres` (smaller diffs), an upgrade prompt for older projects in the Project Manager.

**Breaking / behavior**
- **C# needs .NET 10** (`net10.0`, Visual Studio 2026 or the .NET 10 SDK). The Sdk is `Godot.NET.Sdk/4.8.0`.
- `Node3D._enter_world`/`_exit_world` are gone: handle `NOTIFICATION_ENTER_WORLD`/`NOTIFICATION_EXIT_WORLD`.
- `Image.compress()`/`compress_from_channels()` take a `CompressProfile` where the ASTC format was.
- `ClassDB.can_instantiate()` is false for script global classes: look them up in `ProjectSettings.get_global_class_list()`.
- GDScript: a script can't extend its own inner class. A triple-quoted string used as a comment now raises the `standalone_expression` warning. `@onready var x := $Node as Type` raises `onready_with_cast`.
- New-project defaults only: focus navigation strategy Balloon (`gui/common/auto_focus_strategy`), gamepad input ignored while the window is unfocused, multi-bounce AO on. Existing projects keep their values.
- Alt+Enter toggles fullscreen by default: drop your own toggle or turn off `display/window/size/enable_toggle_fullscreen_shortcut`.
- Gamepad gyro calibrates itself: `Input.set_joy_motion_sensors_auto_calibration_enabled(device, false)` to opt out.
- Compositor effects see resolved depth after the transparent pass only when `access_resolved_depth` is true.
- Editor plugins: `_has_main_screen`, `_get_plugin_icon`, `EditorInterface.get_editor_main_screen()` and `set_main_screen_editor()` are deprecated; `ScriptEditor` is an `EditorDock`. `EditorContextMenuPlugin._popup_menu` → `_get_menu_options`.
- Deprecated: `SpinBox.prefix`/`suffix` (use `format`), `Generic6DOFJoint3D` `*_motor_*/force_limit` (use `angular_drive_*/torque_limit` and `linear_drive_*/force_limit`), the Android long-press-as-right-click setting.
- GDExtension classes can't register a member that shadows a superclass member.
- Android Gradle project layout changed: `GodotApp.java` and `res` moved under `res://android/build/dataLib/src/main/`.
- C# source breaks: `DisplayServer.orientation_changed` passes a `SensorOrientation`; `AnimationNodeBlendSpace2D.Triangles` was removed.
- One main thread only (LibGodot embedders).

## 4.7 (4.7.2, Aug 2026)
**Use**
- `AreaLight3D`: a rectangular area light (`area_size`, `area_texture`, `area_normalize_energy`) for screens, windows and neon tubes. Shadows use PCSS. Mobile has an approximate penumbra and Compatibility has no area-light shadows. It costs more GPU time than omni and spot lights.
- HDR output on Windows, macOS, iOS, visionOS and Linux Wayland: `Window.hdr_output_requested`, `DisplayServer.window_is_hdr_output_supported()`.
- `Tween.tween_await(signal)`: pauses a tween until the signal fires. `AwaitTweener.set_timeout()` adds a timeout.
- `VirtualJoystick`: a built-in touch joystick (Fixed, Dynamic and Following modes).
- Gamepad motion sensors: `Input.set_joy_motion_sensors_enabled()`, `get_joy_gyroscope()`, `get_joy_accelerometer()`, `get_joy_gravity()`. Also `has_joy_light()`/`set_joy_light()`, plus vibration queries.
- `Control.offset_transform_*`: a visual transform (position, rotation, scale, pivot) that containers don't overwrite. It's handy for juicy UI animation.
- `SceneTree.change_scene_to_node(node)`; `Thread.is_main_thread()` (C#: `GodotThread.IsMainThread()`).
- `PopupMenu`/`OptionButton` search bar; `RichTextLabel` `[img height=1em]` sizing; conic gradients (`GradientTexture2D.FILL_CONIC`).
- 3D particle scale and rotation: `ParticleProcessMaterial.use_scale_3d`, `use_rotation_3d`.
- `CSGShape3D.autosmooth`/`smoothing_angle`; `Window.set_taskbar_progress_*`; Android picture-in-picture (`DisplayServer.pip_mode_*`).
- `AccessibilityServer` (accessibility moved out of `DisplayServer`); `GodotInstance` (LibGodot embedding).
- Editor: the Asset Store replaces the Asset Library, there's an export template downloader per platform, a MeshLibrary editor and inline shader previews.

**Breaking / behavior**
- New projects default to stretch mode `canvas_items` and aspect `expand`.
- `AnimationNodeBlendSpace1D/2D.sync` became `sync_mode` (enum).
- GDScript: an override of a typed-return method must return explicitly. Setting one element of a packed array no longer calls the property setter.
- `InputEvent.device` is `DEVICE_ID_KEYBOARD`/`DEVICE_ID_MOUSE` for keyboard and mouse.
- Jolt: `WorldBoundaryShape3D.plane.d` sign is flipped. SoftBody3D mass defaults to 1 kg total. `Area3D` now reports SoftBody3D overlaps.
- `AudioStreamPlayer2D/3D.area_mask` default is now 0. `LookAtModifier3D.relative` default is now false.
- CanvasItem line drawing lost its antialiasing feather, so lines look thinner.
- C# binary or source breaks: `Animation.length` is `double`; `Control.accessibility_live` moved to an `AccessibilityServer` enum; `RichTextLabel` image `width_unit`/`height_unit`; `EditorSceneFormatImporter` flags moved to the `ImportFlags` enum.
- macOS 11+ is required. `AudioEffectSpectrumAnalyzer.tap_back_pos` was removed.

## 4.6
**Use**
- **Jolt is the default 3D physics engine for new projects.** Existing projects keep their setting (`physics/3d/physics_engine`).
- New IK framework on `SkeletonModifier3D`: `IKModifier3D` with `TwoBoneIK3D`, `FABRIK3D`, `CCDIK3D`, `SplineIK3D`, `JacobianIK3D`, plus `JointLimitationCone3D`, `BoneTwistDisperser3D` and `LimitAngularVelocityModifier3D`.
- `Control.pivot_offset_ratio` (a 0–1 pivot). Mouse focus and keyboard focus are separate (`grab_focus(hide_focus)`).
- SSR overhaul; glow blends before tonemapping (default blend mode is Screen); `Environment.tonemap_agx_white`/`tonemap_agx_contrast`; octahedral reflection probes.
- Unique node IDs in scenes; delta-encoded patch PCKs (`--export-patch`); Direct3D 12 is the default on Windows for new projects.
- Tracy, Perfetto and Instruments profiling for GDScript, C# and GDExtension.
- `StreamPeerUDS`/`UDSServer` (Unix domain sockets).
- Editor: the Modern theme, floating docks and a select-only mode. `EditorDock` lets plugins create docks.

**Breaking / behavior**
- C#: `AnimationPlayer.current_animation`/`assigned_animation`/`autoplay` are `StringName`.
- `MeshInstance3D.skeleton` default changed to `NodePath("")`.
- Glow defaults changed, and volumetric fog looks brighter.
- `StreamPeerTCP`/`TCPServer` methods moved to `StreamPeerSocket`/`SocketServer`.
- `FileAccess.get_as_text(skip_cr)` lost its argument.
- Re-save scenes through **Project > Tools > Upgrade Project Files** to avoid large VCS diffs.

## 4.5
**Use**
- GDScript `@abstract` classes and methods; variadic functions `func f(...args: Array)`.
- Script backtraces (`Engine.capture_script_backtraces()`, `ScriptBacktrace`). Custom `Logger` subclasses via `OS.add_logger()` for in-game bug reports.
- `duplicate_deep()` on `Array`, `Dictionary` and `Resource`. Plain `duplicate(true)` no longer copies external sub-resources.
- `ResourceUID.path_to_uid()`/`uid_to_path()`.
- Stencil buffer on `BaseMaterial3D` (`stencil_mode`, outline and x-ray presets); bent normals; specular occlusion; SMAA.
- Shader baker (export option) pre-compiles shaders for much faster first loads.
- Screen readers via AccessKit (`Control.accessibility_*`, experimental). `FoldableContainer`.
- `Control.focus_behavior_recursive`/`mouse_behavior_recursive` disable input for a whole subtree.
- TileMapLayer physics chunking (`physics_quadrant_size`, default 16 cells per body).
- Bone constraints: `AimModifier3D`, `CopyTransformModifier3D`, `ConvertTransformModifier3D`.
- SDL3 gamepad driver; a separate 2D navigation server; `Input.is_action_just_pressed_by_event()`.
- `SceneTree.scene_changed` signal; `Node.get_orphan_node_ids()`.

**Breaking / behavior**
- C# Android export needs .NET 9 on 4.5–4.7 (their csproj adds a `net9.0` condition for Android). 4.8 uses `net10.0` everywhere.
- `Node.get_rpc_config` was renamed `get_node_rpc_config`.
- `TileMapLayer.get_coords_for_body_rid()` behaves differently because of chunking. Set `physics_quadrant_size = 1` to get the old behavior.
- Navigation region updates are asynchronous by default.
