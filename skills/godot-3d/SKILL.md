---
name: godot-3d
description: 3D in Godot 4.8, look and play - renderer matrix (Forward+/Mobile/Compatibility), Environment, lights, GI, materials, glTF/Blender import suffixes, LOD, texture streaming, HDR output, plus third-person/orbit/top-down/RTS cameras (SpringArm3D), camera-relative movement, GridMap and CSG levels, interactables. Use for 3D scenes, lighting, model import, cameras, controllers or level building.
license: MIT
compatibility: Godot 4.8+ (GDScript and C#).
metadata:
  author: godot-agent-skills
  version: "2.0.0"
---

# 3D: rendering and gameplay (4.8)

Neighbors: shaders, particles and `Trail3D` are `godot-shaders-vfx`; bodies, raycasts and the first-person controller are `godot-physics`; animation blending is `godot-animation`; frame time is `godot-performance`. Headless runs don't render, so ask the user for screenshots, or use a Godot MCP screenshot tool if one is connected.

## Pick the renderer first (`rendering/renderer/rendering_method`)
| Feature | Compatibility | Mobile | Forward+ |
|---|---|---|---|
| Targets | web (the only option), low-end | phones and tablets | desktop and console |
| SDFGI, VoxelGI, SSR, SSIL, volumetric fog, TAA, FSR2, contact shadows, multi-bounce AO | no | no | yes |
| LightmapGI | render only (bake on RD hardware) | yes | yes |
| SSAO | yes | no | yes |
| Decals | yes since 4.8 (64 per frame, 8 per surface) | yes (8 per mesh) | yes |
| Compositor effects, HDR 2D, DOF blur, texture streaming | no | yes | yes |
| Glow, fog (depth and height), tonemapping, MSAA 3D | yes | yes | yes |
| Omni and spot lights per mesh | 8 | 8 (256 per view) | clustered, 512 per cluster |
| AreaLight3D shadows | none | approximate penumbra | PCSS |

Set a per-platform override with `rendering_method.mobile`. Check the current choice with `project_inspect.py`. Windows uses D3D12 by default for new projects (4.6+), and macOS/iOS use Metal.

## Environment (WorldEnvironment → Environment)
- Sky: `Sky` + `ProceduralSkyMaterial` (stylized), `PhysicalSkyMaterial` (realistic) or `PanoramaSkyMaterial` (HDRI). Set background mode Sky and take ambient and reflected light from the sky.
- Tonemap: `TONE_MAPPER_AGX` for natural highlights (tune `tonemap_agx_white`/`tonemap_agx_contrast`). Use Filmic/ACES only to match an existing look.
- Glow blends before tonemapping (4.6+). Keep `glow_intensity` low and get bloom from emissive materials with energy above 1.
- Forward+ extras: SSAO and SSIL, SSR (half-resolution option), volumetric fog plus `FogVolume`, SDFGI. Multi-bounce AO (4.8, `rendering/lights_and_shadows/multi_bounce_occlusion/enabled`, on in new projects) uses albedo so occlusion doesn't over-darken bright surfaces.
- `CameraAttributesPractical` (DOF, auto exposure) or `CameraAttributesPhysical` go on the WorldEnvironment or the Camera3D.

## Lights and global illumination
- `DirectionalLight3D`: PSSM 4 splits. Keep `directional_shadow_max_distance` as small as the game allows (100–200 m) for sharper shadows.
- **Contact shadows (4.8, Forward+, directional lights only):** `rendering/lights_and_shadows/contact_shadow/enabled` grounds small props and foliage, even with `cast_shadow` off. Per light: `shadow_contact_shadows_allow` and `shadow_contact_shadows_blur`.
- Omni and spot lights: shadows only where they matter, `distance_fade_*` for far ones. `AreaLight3D` (4.7) is a rectangular soft light (`area_size`, `area_texture`) that costs more, so use few.

| Need | Use |
|---|---|
| Static level, best quality | `LightmapGI`: needs UV2 ("Lightmap UV" on import) and `light_bake_mode = BAKE_STATIC` on baked lights. 4.8: `specular_intensity` adds highlights when `directional` is on |
| Dynamic objects in a mid-size static area | `VoxelGI` (bake, Forward+) |
| Open world, time of day, no baking | SDFGI (Environment, Forward+) |
| Glossy surfaces | `ReflectionProbe` (`interior` indoors), plus SSR |

## Materials and import
- ORM-packed textures go in `ORMMaterial3D`. Albedo is sRGB; normal and ORM maps import as linear.
- Transparency: prefer `TRANSPARENCY_ALPHA_SCISSOR` or `ALPHA_HASH` (foliage, no sorting issues). Use `ALPHA` only for glass and VFX. For alpha-tested foliage and hair, turn on the texture import option `mipmaps/preserve_alpha_test_coverage` (4.8) so they don't thin out far away.
- Per instance: `material_override` or `set_surface_override_material(i, m)`. `duplicate()` a shared material before changing it at runtime.
- Stencil (4.5+): `STENCIL_MODE_OUTLINE` and `STENCIL_MODE_XRAY` give outlines and see-through-walls without shaders. `Decal` projects onto any surface.
- Use glTF (`.glb`, +Y up, transforms applied). Configure in the Import dock or Advanced Import Settings (per-mesh LOD, collisions, materials, clips). `.blend` import needs Blender installed and `filesystem/import/blender/enabled`, so use GLB in CI.
- Name suffixes in the source file create nodes: `-col`, `-convcol`, `-colonly`, `-convcolonly` (collision), `-rigid`, `-navmesh`, `-occ`/`-occonly` (occluders), `-noimp` (skip), `-loop`/`-cycle` (looping animation). Prefer `-colonly` boxes to trimesh colliders.
- Keep edited materials across reimports with `materials/extract = 1` (Extract Once). List every import option with `api_lookup.py ResourceImporterScene`.

## Scaling detail and big worlds
- Mesh LOD is generated on import. Tune it per viewport with `mesh_lod_threshold` (higher is more aggressive). `visibility_range_begin/end` (+ fade) handles HLOD and impostors.
- Occlusion culling: `rendering/occlusion_culling/use_occlusion_culling`, `OccluderInstance3D`, then bake. It helps indoor and urban scenes.
- **Texture streaming (4.8, experimental, 3D only):** set `rendering/textures/streaming/enabled`, restart, then reimport the largest textures with the **Texture2D Streamed** importer. Mip levels load by on-screen size; `min_lod`/`max_lod` and `memory_budget_mb` cap VRAM, and the `TextureStreaming` singleton overrides them at runtime (a texture-quality option). Skip it when the project already fits in VRAM.
- Resolution: `Viewport.scaling_3d_mode` (FSR 1, FSR2 on Forward+, MetalFX on Apple) plus `scaling_3d_scale`. Anti-aliasing: MSAA 3D, `screen_space_aa` (FXAA, SMAA) or TAA (Forward+).
- HDR output (4.7): `display/window/hdr/request_hdr_output` or `Window.hdr_output_requested`. Check `DisplayServer.window_is_hdr_output_supported()` and offer a toggle.
- Past ~10 km from the origin, jitter appears: shift the world origin or use a double-precision build. Stream areas with `ResourceLoader.load_threaded_request()`. Terrain: the Terrain3D addon or a heightmap mesh (`godot-procedural`).

## Player and camera rig
```
Player (CharacterBody3D)            # movement, script
├─ CollisionShape3D (capsule)
├─ Model (Node3D)                   # rotate this to face movement, not the body
└─ CameraRig (Node3D, top_level)    # follows the player in _process, owns the yaw
   └─ Pitch (Node3D)
      └─ SpringArm3D → Camera3D     # camera collision
```
- `top_level = true` keeps the rig from inheriting the body's rotation and physics jitter. Follow `player.get_global_transform_interpolated()` when physics interpolation is on.
- Turn the **Model** (`lerp_angle` or `Basis.slerp`), not the body, so the collider and camera stay stable.
- Camera-relative movement: `dir := (yaw_basis * Vector3(input.x, 0, input.y)).normalized()` with the rig's **yaw** only, so looking down doesn't slow the player. Accelerate with `move_toward`.
- `SpringArm3D` must not hit the player: `add_excluded_object(player.get_rid())` or leave the player layer out of its `collision_mask`.
- Mouse look goes in `_unhandled_input` (`InputEventMouseMotion.relative`), stick look in `_process` (times `delta`).

| Camera | Recipe |
|---|---|
| Third-person orbit | yaw on the rig, pitch on a child (clamp −70°..60°), `SpringArm3D` with a sphere `shape` of radius 0.2–0.3 |
| Over-the-shoulder aim | tween the spring length and `Camera3D.h_offset`, lower `fov` |
| Lock-on | the rig looks at the midpoint of player and target; the player strafes facing the target |
| Top-down / ARPG | fixed pitch −50..−60°, smooth follow, mouse picking on the ground plane |
| Isometric / tactics | `PROJECTION_ORTHOGONAL`, `size` = zoom, 45° yaw, about −35° pitch |
| RTS | the rig moves on XZ (keys, edge pan), the wheel changes height or `size`, clamp to the map |
| Rail / cinematic | `PathFollow3D` on a `Path3D`, `progress` driven by a tween or AnimationPlayer |

Switch cameras with `make_current()`. Blending needs a tween of one camera's transform (or the Phantom Camera addon). Shake and FOV kicks are in `godot-game-feel`.

## Levels and gameplay objects
- **GridMap:** build one `MeshInstance3D` per tile with a `StaticBody3D` + `CollisionShape3D` child, then Scene → Export As → MeshLibrary. Set `mesh_library` and `cell_size`. Code: `set_cell_item(Vector3i, item, orientation)` with `get_orthogonal_index_from_basis(basis)`, `get_used_cells_by_item`, `local_to_map`/`map_to_local`. 4.8 adds item categories (`MeshLibrary.set_item_category`) and `debug_show_octants`.
- **CSG** is for blockout. Ship it baked: `bake_static_mesh()` + `bake_collision_shape()`, with `use_collision` on the root only.
- **Interactables:** an `interact(actor)` method plus group `interactable`, found with a `ShapeCast3D` or `RayCast3D` from the camera (`godot-physics`).
- **Pickups and triggers:** `Area3D.body_entered` with masks so only the player layer fires them.
- **Doors, lifts, platforms:** `AnimatableBody3D` moved by an AnimationPlayer, tween or `PathFollow3D`, so riders are carried.
- **Spawners:** `Marker3D` points; `add_child` to a level container **before** setting `global_position`. Pool bullets and debris (`godot-performance`).
- **Respawn:** store a `Transform3D` and call `reset_physics_interpolation()` after the teleport.
- **World-space UI:** `Label3D`/`Sprite3D` with `billboard`, or 2D UI at `camera.unproject_position(p)` (hide when `camera.is_position_behind(p)`).
- **Vehicles:** `VehicleBody3D` + `VehicleWheel3D` for arcade cars, or a `RigidBody3D` with raycast suspension.

## References (compiled by the tests)
- Environment, day/night, materials, graphics settings, HLOD: [references/rendering.md](references/rendering.md)
- Third-person controller, orbit rig, lock-on, top-down aim, RTS camera, GridMap painting, CSG baking, rail camera, health bars: [references/gameplay.md](references/gameplay.md)
