---
name: godot-shaders-vfx
description: Shaders and VFX in Godot 4.8 - shading language (spatial, canvas_item, particles, sky, fog), instance/global uniforms, screen/depth textures, stencil_mode, includes, ready effects (dissolve, outline, water, toon), GPU particles, Trail3D trails, compositor effects, shader stutter fixes, headless shader validation. Use for .gdshader files, material effects, particles or trails.
license: MIT
compatibility: Godot 4.8+. Python 3.9+ for scripts/shader_check.py.
metadata:
  author: godot-agent-skills
  version: "2.1.0"
---

# Shaders and VFX (4.8)

**Validate after every edit:** `python scripts/shader_check.py [paths]` compiles each `.gdshader` with the engine's shader compiler, headless, and returns `{file, line, msg}`. Errors inside `#include`d `.gdshaderinc` files point at the include. Looks still need a real GPU, so ask the user to check them visually.

## Shading language essentials
- The first line is `shader_type spatial | canvas_item | particles | sky | fog;`. Entry points are `vertex()`, `fragment()`, `light()` (custom lighting) and `start()/process()` (particles).
- `render_mode` (spatial): `unshaded`, `cull_disabled`, `depth_draw_always`, `blend_add`, `diffuse_toon`, `specular_toon`, `world_vertex_coords`, … An invalid mode is a compile error, so the checker catches it.
- Uniform hints: `source_color` (**required on color and albedo textures**, or colors come out wrong), `hint_range(a, b, step)`, `hint_normal`, `hint_default_white/black`, `filter_nearest`, `repeat_enable`. Group them in the inspector with `group_uniforms Name;` … `group_uniforms;`.
- In canvas_item `fragment()`, `COLOR` already is texture × modulate (Godot 3 differed): tint with `COLOR.rgb = ...`. Overwriting it from `texture(TEXTURE, UV)` drops the modulate.
- Screen reads: `uniform sampler2D s : hint_screen_texture, filter_linear_mipmap;`, `hint_depth_texture` and `hint_normal_roughness_texture` (Forward+). They replace `SCREEN_TEXTURE`/`DEPTH_TEXTURE` from Godot 3. canvas_item screen reads need a `BackBufferCopy` only when several effects stack.
- Per-instance values without duplicating materials: `instance uniform float flash;` set with `set_instance_shader_parameter("flash", 1.0)` (3D and 2D). Project-wide values: `global uniform vec4 wind;` declared in Project Settings → Shader Globals and set with `RenderingServer.global_shader_parameter_set`.
- `varying` passes data from vertex to fragment. `#include "res://shaders/lib.gdshaderinc"`, `#define` and `#ifdef` work. Godot shaders are GLSL-like but not GLSL: there are no `in`/`out` globals, and built-ins are UPPERCASE (`ALBEDO`, `UV`, `VERTEX`, `NORMAL`, `TIME`, `SCREEN_UV`, `MODEL_MATRIX`, `INV_VIEW_MATRIX`). Ported GLSL: `vec3(true)` and other bool-to-number constructors compile since 4.8.
- **Stencil (4.5+):** `stencil_mode write, compare_always, 1;` on the mask material, `stencil_mode read, compare_equal, 1;` on the revealed one (portals, x-ray, outlines). StandardMaterial3D has ready-made `STENCIL_MODE_OUTLINE`/`XRAY` presets.
- Visual shaders are for artists (4.8 adds reusable node groups, `VisualShaderGroup`). When writing shaders as an agent, use text `.gdshader` files: they're diffable and checkable. A `Shader` built in code resolves `#include` once you call `set_include_path()` (4.8).

## Particles
- Use `GPUParticles2D/3D` + `ParticleProcessMaterial` by default (they work on all renderers in 4.x). Use `CPUParticles*` only for exact CPU control or many tiny emitters in the Compatibility renderer (convert with `convert_from_particles`).
- One-shot bursts: `one_shot = true`, `explosiveness = 1`, `emitting = true`, then free on `finished`. Pre-warm ambient effects with `preprocess`.
- Shape the effect with `emission_shape`, `color_ramp` (Gradient), `scale_curve`, `turbulence_enabled`, sub-emitters (on collision or end) and particle trails (`trail_enabled` + ribbon or tube mesh; Forward+ and Mobile only). 3D particle scale and rotation: `use_scale_3d`, `use_rotation_3d` (4.7).
- Collision: `collision_mode` on the material, plus `GPUParticlesCollisionBox3D/Sphere3D/SDF3D/HeightField3D` nodes in the level. Attractors: `GPUParticlesAttractor*3D`.
- Set `visibility_aabb`/`visibility_rect` large enough, or particles pop out of view (Particles menu → Generate AABB). Use `amount_ratio` to scale intensity without a restart.
- Spawn from code: `emit_particle(xform, velocity, color, custom, flags)` with `amount` as the pool size, for impacts at arbitrary points. Set `particle_flag_preserve_color` (4.8) so the material keeps the color you pass.

## Trail3D (4.8): trails behind one moving object
- Sword slashes, tire tracks, rockets, dashes. It works in **every renderer** (particle trails don't), and replaces trail addons.
- `limit_mode`: `LIMIT_MODE_LIFETIME` (fades after `lifetime` seconds, longer when faster) or `LIMIT_MODE_MAX_LENGTH` (fixed `max_length`, stays while the node is still).
- Shape and color: `width`, `width_curve`, `color`, `color_gradient` (both along the trail, start at 0). Lower `min_section_length` when curves look blocky.
- `mesh_alignment`: `LineBase3D.MESH_ALIGNMENT_BILLBOARD` (the default, faces the camera: smoke, rockets) or `MESH_ALIGNMENT_LOCAL` (follows the node's orientation: blades, tire marks).
- `material_mode`: `MATERIAL_MODE_MIX`, `MATERIAL_MODE_ADD` (energy, magic), or `MATERIAL_MODE_CUSTOM` with a spatial `ShaderMaterial` in `material` for textures. Multiply `ALBEDO`/`ALPHA` by `COLOR` there; `tiling_mode` and `pin_uv` control the UVs.
- `emitting = false` lets the trail fade out. Turning it on again clears it and starts at the node's position; `clear()` does that at once (after a teleport).

## Post-processing
- Simple: a full-screen `ColorRect` (canvas_item shader with `hint_screen_texture`) on a `CanvasLayer`. That's enough for vignettes, CRT and color grading LUTs.
- Proper 3D post: `Compositor` + `CompositorEffect` (experimental; Forward+ and Mobile) running a compute shader through `RenderingDevice` at `EFFECT_CALLBACK_TYPE_POST_TRANSPARENT` and similar points. With MSAA, set `access_resolved_depth = true` to read depth after the transparent pass (4.8 resolves it only on request). See the reference skeleton.
- Prefer Environment features (glow, fog, adjustments with a LUT, DOF) before writing custom post effects.

## Shader stutter (first-time compile hitches)
- 4.4+ uses ubershaders and pipeline precompilation automatically.
- 4.5+ has the **shader baker**: turn on the export option `shader_baker/enabled` per preset (`api_lookup.py --search shader_baker`). It pre-compiles for the target driver, with much faster first loads on D3D12 and Metal.
- Keep the number of unique shaders and material variants low. Toggling `#define`-style features at runtime creates new pipelines. Uniform changes are free.

## Common effects (see the reference)
dissolve with an edge glow, hit flash (instance uniform), 2D outline, spatial rim and fresnel, scrolling-UV water with depth fade, toon `light()`, vertex wind sway with a global uniform, full-screen vignette, stencil x-ray.

Shader library (validated by shader_check in the tests): [references/shaders.md](references/shaders.md). VFX scripts (impact burst, flash driver, particles at points, weapon trail, compositor effect skeleton): [references/vfx.md](references/vfx.md)
