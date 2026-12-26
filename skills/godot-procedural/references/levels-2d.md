# Tile maps, caves, dungeons, scatter and loot (compiled by the tests)

## Seeded noise world on a TileMapLayer (height + moisture biomes)
```gdscript
extends TileMapLayer

@export var world_seed := 12345
@export var size := Vector2i(128, 96)
@export var source_id := 0

const WATER := Vector2i(0, 0)
const SAND := Vector2i(1, 0)
const GRASS := Vector2i(2, 0)
const FOREST := Vector2i(3, 0)
const ROCK := Vector2i(4, 0)

var height := FastNoiseLite.new()
var moisture := FastNoiseLite.new()


func _ready() -> void:
	generate(world_seed)


func generate(seed_value: int) -> void:
	height.seed = seed_value
	height.frequency = 0.02
	height.fractal_octaves = 5
	moisture.seed = seed_value + 1  # independent noise per channel
	moisture.frequency = 0.03
	clear()
	for x in size.x:
		for y in size.y:
			set_cell(Vector2i(x, y), source_id, _biome(x, y))


func _biome(x: int, y: int) -> Vector2i:
	var h := (height.get_noise_2d(x, y) + 1.0) * 0.5
	# fall off toward the edges to make an island
	var edge := Vector2(x, y) / Vector2(size) * 2.0 - Vector2.ONE
	h -= edge.length_squared() * 0.35
	var m := (moisture.get_noise_2d(x, y) + 1.0) * 0.5
	if h < 0.3:
		return WATER
	if h < 0.35:
		return SAND
	if h > 0.75:
		return ROCK
	return FOREST if m > 0.55 else GRASS
```

## Cellular-automata caves (data first, then terrain autotile)
```gdscript
extends RefCounted

## Returns a Dictionary[Vector2i, bool] (true = wall). Deterministic for a given rng seed.


static func generate(rng: RandomNumberGenerator, size: Vector2i, fill := 0.47, passes := 5) -> Dictionary[Vector2i, bool]:
	var walls: Dictionary[Vector2i, bool] = {}
	for x in size.x:
		for y in size.y:
			var border := x == 0 or y == 0 or x == size.x - 1 or y == size.y - 1
			walls[Vector2i(x, y)] = border or rng.randf() < fill
	for i in passes:
		var next: Dictionary[Vector2i, bool] = {}
		for cell: Vector2i in walls:
			var n := 0
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					if (dx != 0 or dy != 0) and walls.get(cell + Vector2i(dx, dy), true):
						n += 1
			next[cell] = n >= 5 or (walls[cell] and n >= 4)
		walls = next
	return walls


static func apply(layer: TileMapLayer, walls: Dictionary[Vector2i, bool], terrain_set := 0, terrain := 0) -> void:
	var wall_cells: Array[Vector2i] = []
	for cell: Vector2i in walls:
		if walls[cell]:
			wall_cells.append(cell)
	layer.clear()
	layer.set_cells_terrain_connect(wall_cells, terrain_set, terrain)  # one call per terrain
```

## BSP dungeon: rooms + corridors, with a connectivity guarantee
```gdscript
extends RefCounted

## Splits a rect recursively, puts a room in each leaf, joins siblings with L-shaped corridors.

var rng := RandomNumberGenerator.new()
var rooms: Array[Rect2i] = []
var floor_cells: Dictionary[Vector2i, bool] = {}
var min_leaf := 10


func build(seed_value: int, area: Rect2i) -> void:
	rng.seed = seed_value
	rooms.clear()
	floor_cells.clear()
	_split(area, 0)


func _split(rect: Rect2i, depth: int) -> Vector2i:
	var can_h := rect.size.y >= min_leaf * 2
	var can_v := rect.size.x >= min_leaf * 2
	if depth > 6 or not (can_h or can_v):
		return _make_room(rect)
	var horizontal := can_h and (not can_v or rng.randf() < 0.5)
	var a: Rect2i
	var b: Rect2i
	if horizontal:
		var cut := rng.randi_range(min_leaf, rect.size.y - min_leaf)
		a = Rect2i(rect.position, Vector2i(rect.size.x, cut))
		b = Rect2i(rect.position + Vector2i(0, cut), Vector2i(rect.size.x, rect.size.y - cut))
	else:
		var cut := rng.randi_range(min_leaf, rect.size.x - min_leaf)
		a = Rect2i(rect.position, Vector2i(cut, rect.size.y))
		b = Rect2i(rect.position + Vector2i(cut, 0), Vector2i(rect.size.x - cut, rect.size.y))
	var ca := _split(a, depth + 1)
	var cb := _split(b, depth + 1)
	_corridor(ca, cb)
	return ca if rng.randf() < 0.5 else cb


func _make_room(leaf: Rect2i) -> Vector2i:
	var w := rng.randi_range(4, leaf.size.x - 2)
	var h := rng.randi_range(4, leaf.size.y - 2)
	var pos := leaf.position + Vector2i(rng.randi_range(1, leaf.size.x - w - 1), rng.randi_range(1, leaf.size.y - h - 1))
	var room := Rect2i(pos, Vector2i(w, h))
	rooms.append(room)
	for x in range(room.position.x, room.end.x):
		for y in range(room.position.y, room.end.y):
			floor_cells[Vector2i(x, y)] = true
	return room.get_center()


func _corridor(from: Vector2i, to: Vector2i) -> void:
	var corner := Vector2i(to.x, from.y) if rng.randf() < 0.5 else Vector2i(from.x, to.y)
	for seg: Array in [[from, corner], [corner, to]]:
		var p: Vector2i = seg[0]
		var end: Vector2i = seg[1]
		var step := (end - p).sign()
		while p != end:
			floor_cells[p] = true
			p += step
		floor_cells[p] = true


func is_connected_level() -> bool:
	if rooms.is_empty():
		return false
	var start := rooms[0].get_center()
	var seen: Dictionary[Vector2i, bool] = {start: true}
	var stack: Array[Vector2i] = [start]
	while not stack.is_empty():
		var c: Vector2i = stack.pop_back()
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n := c + d
			if floor_cells.has(n) and not seen.has(n):
				seen[n] = true
				stack.append(n)
	return seen.size() == floor_cells.size()
```

## Poisson-disc scatter (even spacing for trees, rocks, spawn points)
```gdscript
extends RefCounted


static func poisson_disc(rng: RandomNumberGenerator, area: Vector2, radius: float, tries := 30) -> PackedVector2Array:
	var cell := radius / sqrt(2.0)
	var grid_size := Vector2i(ceili(area.x / cell), ceili(area.y / cell))
	var grid := PackedInt32Array()
	grid.resize(grid_size.x * grid_size.y)
	grid.fill(-1)
	var points := PackedVector2Array()
	var active: Array[int] = []
	var first := Vector2(rng.randf() * area.x, rng.randf() * area.y)
	points.append(first)
	active.append(0)
	grid[int(first.y / cell) * grid_size.x + int(first.x / cell)] = 0
	while not active.is_empty():
		var idx := rng.randi_range(0, active.size() - 1)
		var origin := points[active[idx]]
		var placed := false
		for t in tries:
			var p := origin + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(radius, radius * 2.0)
			if p.x < 0 or p.y < 0 or p.x >= area.x or p.y >= area.y:
				continue
			var gp := Vector2i(int(p.x / cell), int(p.y / cell))
			var ok := true
			for x in range(maxi(gp.x - 2, 0), mini(gp.x + 3, grid_size.x)):
				for y in range(maxi(gp.y - 2, 0), mini(gp.y + 3, grid_size.y)):
					var other := grid[y * grid_size.x + x]
					if other != -1 and points[other].distance_squared_to(p) < radius * radius:
						ok = false
			if ok:
				grid[gp.y * grid_size.x + gp.x] = points.size()
				active.append(points.size())
				points.append(p)
				placed = true
				break
		if not placed:
			active.remove_at(idx)
	return points
```

## Weighted loot table as a Resource
```gdscript
class_name LootTable
extends Resource

@export var items: Array[StringName] = []
@export var weights: PackedFloat32Array = []
@export var nothing_weight := 0.0


func roll(rng: RandomNumberGenerator) -> StringName:
	var all := weights.duplicate()
	all.append(nothing_weight)
	var i := rng.rand_weighted(all)
	return &"" if i < 0 or i >= items.size() else items[i]
```
