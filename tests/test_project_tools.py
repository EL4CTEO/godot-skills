"""Tests for the project tools added in 1.1 (migrate_scan, addon_inspect, serve_web) and runtime checks
of data-only snippets (dungeon/cave generators, behavior tree, mod packs) on the real engine."""
import json
import re
import subprocess
import sys
import time
import urllib.request

from run_all import SKILLS, TMP, fixture, script
from test_snippets import FENCE


def _snippet(md_rel, heading):
    """Code of the first fenced block after a '## heading' line in skills/<md_rel>."""
    text = (SKILLS / md_rel).read_text("utf-8")
    start = text.index("## " + heading)
    return FENCE.search(text, start).group(2)


def _rules(r):
    return {f["rule"]: f for f in r["findings"]}


def test_migrate_scan_groups_by_rule():
    p = TMP / f"many_{time.time_ns()}"
    p.mkdir(parents=True)
    (p / "project.godot").write_text("config_version=4\n", "utf-8")
    (p / "a.gd").write_text("extends Node\n" + "onready var x = 1\n" * 30, "utf-8")
    r = script("godot-migration", "migrate_scan", p)
    f = _rules(r)["gd3-onready"]
    assert r["count"] == 30 and f["count"] == 30 and len(f["at"]) == 10, r
    assert f["at"][0] == "res://a.gd:2: onready var x = 1", f
    r = script("godot-migration", "migrate_scan", p, "--rule", "gd3-onready", "--limit", "99")
    assert len(r["findings"]) == 1 and len(r["findings"][0]["at"]) == 30, r


def test_migrate_scan_godot3_project():
    p = TMP / f"g3_{time.time_ns()}"
    (p / "scripts").mkdir(parents=True)
    (p / "project.godot").write_text('config_version=4\n\n[application]\nconfig/name="Old"\n', "utf-8")
    (p / "scripts" / "player.gd").write_text(
        "extends KinematicBody\nexport(int) var speed = 5\nonready var cam = $Camera\n\n"
        "func _physics_process(delta):\n\tvelocity = move_and_slide(velocity, Vector3.UP)\n"
        "\tyield(get_tree().create_timer(1), \"timeout\")\n", "utf-8")
    (p / "Enemy.cs").write_text("using Godot;\npublic class Enemy : Node\n{\n    [Signal] delegate void Hit(int d);\n}\n", "utf-8")
    (p / "m.shader").write_text("shader_type spatial;\nuniform vec4 c : hint_color;\n", "utf-8")
    (p / "a.tscn").write_text('[gd_scene load_steps=2 format=2]\n[node name="A" type="Spatial"]\n', "utf-8")
    r = script("godot-migration", "migrate_scan", p)
    assert not r["ok"] and r["project"]["godot"] == "3.x", r
    for rule in ("gd3-class-renames", "gd3-export", "gd3-onready", "gd3-move-and-slide-args", "gd3-yield",
                 "cs3-not-partial", "cs3-signal-delegate", "shader3-hint-color", "scene-format-2", "gd3-scene-types"):
        assert rule in _rules(r), (rule, _rules(r))
    assert "gd3-3d-suffix" not in _rules(r), "node path $Camera must not be flagged"
    d = script("godot-migration", "migrate_scan", p, "--convert")  # dry run through the engine converter
    assert d["mode"] == "dry-run" and "would be converted" in d["summary"], d
    assert any("CharacterBody3D" in c for c in d["changes"]), d["changes"]


def test_migrate_scan_47_project():
    p = TMP / f"g47_{time.time_ns()}"
    (p / "scripts").mkdir(parents=True)
    (p / "project.godot").write_text(
        'config_version=5\n\n[application]\nconfig/features=PackedStringArray("4.7", "C#")\n\n'
        "[input_devices]\n\npointing/android/enable_long_press_as_right_click=true\n", "utf-8")
    (p / "Old.csproj").write_text(
        '<Project Sdk="Godot.NET.Sdk/4.7.2">\n  <PropertyGroup>\n    <TargetFramework>net8.0</TargetFramework>\n'
        "  </PropertyGroup>\n</Project>\n", "utf-8")
    (p / "scripts" / "probe.gd").write_text(
        "extends Node3D\n\n\nfunc _enter_world() -> void:\n\tpass\n\n\n"
        "func pack(img: Image) -> void:\n\timg.compress(Image.COMPRESS_ASTC, Image.COMPRESS_SOURCE_GENERIC, Image.ASTC_FORMAT_4x4)\n\n\n"
        "func ui_toggle(spin_box: SpinBox) -> void:\n\tspin_box.suffix = \"px\"\n\tprint(InputMap.has_action(&\"ui_toggle_fullscreen\"))\n", "utf-8")
    (p / "scripts" / "plugin.gd").write_text(
        "@tool\nextends EditorPlugin\n\n\nfunc _has_main_screen() -> bool:\n\treturn true\n", "utf-8")
    r = script("godot-migration", "migrate_scan", p)
    assert not r["ok"] and r["project"] == {"config_version": 5, "godot": "4.7", "csharp": True}, r
    for rule in ("world-callbacks-removed", "image-compress-astc", "spinbox-prefix-suffix", "main-screen-plugin",
                 "csproj-sdk-old", "csproj-tfm-old", "long-press-right-click"):
        assert rule in _rules(r), (rule, _rules(r))
    assert "custom-fullscreen-toggle" not in _rules(r), "the built-in action name must not be flagged"


def test_migrate_scan_clean_on_48_code():
    p = fixture("gd_project")
    (p / "snips").mkdir()
    ext = {"gdscript": ".gd", "csharp": ".cs", "gdshader": ".gdshader"}
    n = 0
    for md in sorted(SKILLS.glob("*/**/*.md")):
        for i, (lang, code) in enumerate(FENCE.findall(md.read_text("utf-8"))):
            if "snippet: skip" in code.splitlines()[0]:
                continue
            (p / "snips" / f"{md.parent.parent.name}_{md.stem}_{i}{ext[lang]}").write_text(code, "utf-8")
            n += 1
    r = script("godot-migration", "migrate_scan", p)
    assert n > 100 and r["errors"] == 0, [f for f in r["findings"] if f["severity"] == "error"][:10]


def test_addon_inspect_reports_and_toggles():
    p = fixture("gd_project")
    (p / "addons" / "good").mkdir(parents=True)
    (p / "addons" / "good" / "plugin.cfg").write_text('[plugin]\nname="Good"\nversion="1.2.3"\nscript="plugin.gd"\n', "utf-8")
    (p / "addons" / "good" / "plugin.gd").write_text("@tool\nextends EditorPlugin\n", "utf-8")
    (p / "addons" / "ext").mkdir()
    (p / "addons" / "ext" / "ext.gdextension").write_text(
        '[configuration]\nentry_symbol="init"\ncompatibility_minimum="4.9"\n\n[libraries]\n'
        'windows.x86_64="res://addons/ext/missing.dll"\n', "utf-8")
    (p / "export_presets.cfg").write_text('[preset.0]\nname="Droid"\nplatform="Android"\n', "utf-8")
    r = script("godot-addons", "addon_inspect", p)
    by = {a["name"]: a for a in r["addons"]}
    assert not r["ok"] and by["good"]["version"] == "1.2.3" and not by["good"]["enabled"], r
    w = " | ".join(by["ext"]["warnings"])
    assert "needs Godot 4.9+" in w and "missing binary" in w and "'android'" in w, w
    e = script("godot-addons", "addon_inspect", p, "--enable", "good")
    assert e["ok"] and "res://addons/good/plugin.cfg" in e["enabled"]
    assert 'enabled=PackedStringArray("res://addons/good/plugin.cfg")' in (p / "project.godot").read_text("utf-8")
    assert script("godot-addons", "addon_inspect", p, "--disable", "good")["enabled"] == []


def test_serve_web_check_and_headers():
    d = TMP / f"web_{time.time_ns()}"
    d.mkdir()
    (d / "index.html").write_text("<script>const GODOT_THREADS_ENABLED = true;</script>", "utf-8")
    (d / "index.wasm").write_bytes(b"\0asm" + b"\0" * 1024)
    (d / "index.pck").write_bytes(b"GDPC")
    r = script("godot-export-platforms", "serve_web", d, "--check")
    assert r["ok"] and r["threads"] is True and any("COOP" in w for w in r["warnings"]), r
    port = 18060 + time.time_ns() % 500
    proc = subprocess.Popen([sys.executable, str(SKILLS / "godot-export-platforms" / "scripts" / "serve_web.py"), str(d),
                             "--port", str(port), "--seconds", "10"], stdout=subprocess.PIPE, text=True)
    try:
        assert json.loads(proc.stdout.readline())["url"].endswith("/index.html")
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/index.wasm", timeout=5) as resp:
            assert resp.headers["Content-Type"] == "application/wasm"
            assert resp.headers["Cross-Origin-Opener-Policy"] == "same-origin"
            assert resp.headers["Cross-Origin-Embedder-Policy"] == "require-corp"
    finally:
        proc.kill()


def test_data_snippets_run():
    """Generators, behavior tree, loot table and registry from the skills actually run (not just compile)."""
    p = fixture("gd_project")
    (p / "gen").mkdir()
    files = {
        "caves.gd": ("godot-procedural/references/levels-2d.md", "Cellular-automata caves"),
        "bsp.gd": ("godot-procedural/references/levels-2d.md", "BSP dungeon"),
        "poisson.gd": ("godot-procedural/references/levels-2d.md", "Poisson-disc scatter"),
        "loot.gd": ("godot-procedural/references/levels-2d.md", "Weighted loot table"),
        "bt.gd": ("godot-navigation-ai/references/ai.md", "Minimal behavior tree"),
        "registry.gd": ("godot-modding-dlc/references/patterns.md", "Content registry"),
    }
    for name, (md, heading) in files.items():
        (p / "gen" / name).write_text(_snippet(md, heading), "utf-8")
    (p / "check.gd").write_text('''extends SceneTree

func _init() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var caves: Dictionary = load("res://gen/caves.gd").generate(rng, Vector2i(40, 30))
	var open := caves.values().count(false)
	var Bsp: GDScript = load("res://gen/bsp.gd")
	var ok_levels := 0
	for s in 20:
		var d = Bsp.new()
		d.build(s, Rect2i(0, 0, 80, 60))
		if d.rooms.size() >= 4 and d.is_connected_level():
			ok_levels += 1
	var pts: PackedVector2Array = load("res://gen/poisson.gd").poisson_disc(rng, Vector2(200, 200), 12.0)
	var min_d := INF
	for i in pts.size():
		for j in range(i + 1, pts.size()):
			min_d = minf(min_d, pts[i].distance_to(pts[j]))
	var loot = LootTable.new()
	loot.items.assign([&"sword", &"gold"])
	loot.weights = PackedFloat32Array([1.0, 3.0])
	var counts := {}
	for i in 400:
		var item: StringName = loot.roll(rng)
		counts[item] = counts.get(item, 0) + 1
	var seq := BTNode.Sequence.new([BTNode.Condition.new(func(_a, _b): return true), BTNode.Action.new(func(_a, _b): return BTNode.Status.RUNNING)])
	var sel := BTNode.Selector.new([BTNode.Condition.new(func(_a, _b): return false), seq])
	ContentRegistry.register(&"items", &"sword", 5)
	print("RESULT ", JSON.stringify({"open": open, "cells": caves.size(), "levels": ok_levels, "points": pts.size(),
		"min_d": min_d, "gold": counts.get(&"gold", 0), "sword": counts.get(&"sword", 0),
		"bt": sel.tick(null, {}), "reg": ContentRegistry.get_entry(&"items", &"sword")}))
	quit()
''', "utf-8")
    script("godot-core", "run_godot", "import", cwd=p)
    r = script("godot-core", "run_godot", "script", "check.gd", "--timeout", "120", cwd=p)
    line = next((ln for ln in r["stdout_tail"] if ln.startswith("RESULT ")), None) if isinstance(r["stdout_tail"], list) else \
        next((ln for ln in r["stdout_tail"].splitlines() if ln.startswith("RESULT ")), None)
    assert line, r
    res = json.loads(line[7:])
    assert res["cells"] == 1200 and 200 < res["open"] < 1100, res
    assert res["levels"] >= 18, res
    assert res["points"] > 80 and res["min_d"] >= 12.0, res
    assert res["gold"] > res["sword"] > 40, res
    assert res["bt"] == 2 and res["reg"] == 5, res  # RUNNING, registry round trip
    assert not [e for e in r.get("errors", []) if "error" in e.get("type", "")], r["errors"]


def _run_check(p, source, name="check.gd"):
    """Run a SceneTree script that prints 'RESULT {json}'; returns (json, run result)."""
    (p / name).write_text(source, "utf-8")
    script("godot-core", "run_godot", "import", cwd=p)
    r = script("godot-core", "run_godot", "script", name, "--timeout", "120", cwd=p)
    tail = r["stdout_tail"] if isinstance(r["stdout_tail"], list) else r["stdout_tail"].splitlines()
    line = next((ln for ln in tail if ln.startswith("RESULT ")), None)
    assert line, r
    return json.loads(line[7:]), r


def test_gameplay_snippets_behave():
    """Story conditions, atomic saves, stamina start value, chunk normals: behavior, not just compilation."""
    p = fixture("gd_project")
    (p / "gen").mkdir()
    for name, (md, heading) in {
        "story.gd": ("godot-narrative/references/dialogue.md", "Story state"),
        "save.gd": ("godot-architecture/references/patterns.md", "Save system"),
        "stamina.gd": ("godot-gdscript/references/patterns.md", "Typed component"),
        "chunks.gd": ("godot-procedural/references/terrain-3d.md", "Threaded chunk"),
    }.items():
        (p / "gen" / name).write_text(_snippet(md, heading), "utf-8")
    res, r = _run_check(p, '''extends SceneTree

func _initialize() -> void:
	var story: Node = load("res://gen/story.gd").new()
	var conds := {}
	for c in ["not met_king", "gold >= 10", "gold >= 10 and not met_king", ""]:
		conds[c] = [story.check(c)]
	story.set_flag(&"gold", 12)
	story.set_flag(&"met_king", true)
	for c in conds:
		conds[c].append(story.check(c))
	story.free()
	var save: Node = load("res://gen/save.gd").new()
	var data := {"coins": 3}
	var errs := [save.save_game(97, data), save.save_game(97, {"coins": 4})]
	var loaded: Dictionary = save.load_game(97)
	var leftovers := FileAccess.file_exists("user://save_97.json.tmp")
	DirAccess.remove_absolute("user://save_97.json")
	save.free()
	var stamina: Node = load("res://gen/stamina.gd").new()
	stamina.maximum = 250.0
	root.add_child(stamina)
	var chunks: Node3D = load("res://gen/chunks.gd").new()
	var player := Node3D.new()
	chunks.player = player
	chunks.view_chunks = 1
	root.add_child(player)
	root.add_child(chunks)
	for i in 30:
		await process_frame
	var normal_ok := false
	if chunks.get_child_count() > 0:
		var arrays: Array = (chunks.get_child(0).mesh as ArrayMesh).surface_get_arrays(0)
		normal_ok = (arrays[Mesh.ARRAY_NORMAL] as PackedVector3Array).size() == 289 and arrays[Mesh.ARRAY_NORMAL][0].y > 0.5
	print("RESULT ", JSON.stringify({"conds": conds, "errs": errs, "coins": loaded.get("coins"), "mutated": data.has("version"),
		"tmp": leftovers, "stamina": stamina.current, "chunks": chunks.get_child_count(), "normals": normal_ok}))
	player.position.x = 500.0  # new chunks start, then the node leaves while workers run
	await process_frame
	chunks.queue_free()
	quit()
''')
    assert res["conds"] == {"not met_king": [True, False], "gold >= 10": [False, True],
                            "gold >= 10 and not met_king": [False, False], "": [True, True]}, res
    assert res["errs"] == [0, 0] and res["coins"] == 4 and not res["mutated"] and not res["tmp"], res
    assert res["stamina"] == 250 and res["chunks"] == 9 and res["normals"], res
    assert r["ok"] and not r["errors"], r


def test_mod_loader_order():
    """The documented mod loader mounts dependencies first and explains what it skips."""
    p = fixture("gd_project")
    (p / "gen").mkdir()
    (p / "gen" / "loader.gd").write_text(_snippet("godot-modding-dlc/references/patterns.md", "Mod loader"), "utf-8")
    (p / "gen" / "registry.gd").write_text(_snippet("godot-modding-dlc/references/patterns.md", "Content registry"), "utf-8")
    text = (p / "project.godot").read_text("utf-8")
    (p / "project.godot").write_text(text.replace('config/name="GdFixture"', 'config/name="GdFixtureMods"'), "utf-8")
    res, r = _run_check(p, '''extends SceneTree

const MODS := {
	"zt_a": {"id": "zt_a", "priority": 0, "depends": ["zt_b"]},
	"zt_b": {"id": "zt_b", "priority": 9},
	"zt_c": {"id": "zt_c", "depends": ["zt_missing"]},
	"zt_d": {"id": "zt_d", "game_version": "99.0"},
}

func _initialize() -> void:
	for id: String in MODS:
		DirAccess.make_dir_recursive_absolute("user://mods/" + id)
		var f := FileAccess.open("user://mods/%s/mod.json" % id, FileAccess.WRITE)
		f.store_string(JSON.stringify(MODS[id]))
		f.close()
	var loader: GDScript = load("res://gen/loader.gd")
	var first: Node = loader.new()
	var before: int = first.loaded.size()
	first.set_enabled(PackedStringArray(MODS.keys()))
	first.free()
	var mods: Node = loader.new()
	print("RESULT ", JSON.stringify({"before": before, "loaded": mods.loaded, "problems": mods.problems}))
	mods.free()
	for id: String in MODS:
		DirAccess.remove_absolute("user://mods/%s/mod.json" % id)
		DirAccess.remove_absolute("user://mods/" + id)
	DirAccess.remove_absolute("user://mods.cfg")
	quit()
''')
    assert res["before"] == 0 and res["loaded"] == ["zt_b", "zt_a"], res
    assert set(res["problems"]) == {"zt_c", "zt_d"} and "zt_missing" in res["problems"]["zt_c"], res
    assert r["ok"] and not r["errors"], r


def test_mod_pack_round_trip():
    """PCKPacker builds a mod pack; load_resource_pack mounts it and the mod scene loads."""
    p = fixture("gd_project")
    (p / "make_and_load.gd").write_text('''extends SceneTree

func _init() -> void:
	var src := "user://mod_src.tscn"
	var root := Node2D.new()
	root.name = "ModRoot"
	var ps := PackedScene.new()
	ps.pack(root)
	ResourceSaver.save(ps, src)
	root.free()
	var cfg := ConfigFile.new()
	cfg.set_value("mod", "id", "demo")
	cfg.save("user://mod_src.cfg")
	var packer := PCKPacker.new()
	packer.pck_start("user://demo.pck")
	packer.add_file("res://mods/demo/level.tscn", src)
	packer.add_file("res://mods/demo/mod.cfg", "user://mod_src.cfg")
	var flushed := packer.flush()
	var mounted := ProjectSettings.load_resource_pack("user://demo.pck", false)
	var scene := load("res://mods/demo/level.tscn") as PackedScene
	var inst := scene.instantiate() if scene else null
	var c2 := ConfigFile.new()
	print("RESULT ", JSON.stringify({"flush": flushed, "mounted": mounted, "name": inst.name if inst else "",
		"cfg": c2.load("res://mods/demo/mod.cfg") == OK and c2.get_value("mod", "id") == "demo"}))
	if inst:
		inst.free()
	quit()
''', "utf-8")
    r = script("godot-core", "run_godot", "script", "make_and_load.gd", "--timeout", "120", cwd=p)
    tail = r["stdout_tail"] if isinstance(r["stdout_tail"], list) else r["stdout_tail"].splitlines()
    line = next((ln for ln in tail if ln.startswith("RESULT ")), None)
    assert line, r
    res = json.loads(line[7:])
    assert res == {"flush": 0, "mounted": True, "name": "ModRoot", "cfg": True}, res
