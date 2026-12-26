# Navigation patterns (compiled by the tests)

## 3D agent with avoidance (CharacterBody3D)
```gdscript
extends CharacterBody3D

@export var speed := 4.0
@export var turn_speed := 10.0

@onready var agent: NavigationAgent3D = $NavigationAgent3D


func _ready() -> void:
	agent.velocity_computed.connect(_on_velocity_computed)
	agent.link_reached.connect(_on_link_reached)


## Safe to call from _ready: the agent waits for the first navigation map sync (a few physics frames).
func go_to(target: Vector3) -> void:
	agent.target_position = target


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity += get_gravity() * delta
	if agent.is_navigation_finished():
		_apply_velocity(Vector3(0.0, velocity.y, 0.0))
		return
	var next := agent.get_next_path_position()
	var dir := global_position.direction_to(next)
	dir.y = 0.0
	var desired := dir.normalized() * speed
	if dir.length_squared() > 0.001:
		var look := Basis.looking_at(dir)
		basis = basis.slerp(look, clampf(turn_speed * delta, 0.0, 1.0)).orthonormalized()
	if agent.avoidance_enabled:
		agent.velocity = Vector3(desired.x, velocity.y, desired.z)  # result arrives in velocity_computed
	else:
		_apply_velocity(Vector3(desired.x, velocity.y, desired.z))


func _on_velocity_computed(safe_velocity: Vector3) -> void:
	_apply_velocity(safe_velocity)


func _apply_velocity(v: Vector3) -> void:
	velocity = v
	move_and_slide()


func _on_link_reached(details: Dictionary) -> void:
	# details has "owner" (the NavigationLink3D), "position", "link_entry_position", "link_exit_position".
	print("using link ", details.get("owner"))
```
```csharp
using Godot;

public partial class Chaser : CharacterBody3D
{
    [Export] public float Speed { get; set; } = 4f;

    private NavigationAgent3D _agent = null!;

    public override void _Ready()
    {
        _agent = GetNode<NavigationAgent3D>("NavigationAgent3D");
        _agent.VelocityComputed += OnVelocityComputed;
    }

    public void GoTo(Vector3 target) => _agent.TargetPosition = target;

    public override void _PhysicsProcess(double delta)
    {
        Vector3 v = Velocity;
        if (!IsOnFloor())
            v += GetGravity() * (float)delta;
        if (_agent.IsNavigationFinished())
        {
            Move(new Vector3(0, v.Y, 0));
            return;
        }
        Vector3 dir = GlobalPosition.DirectionTo(_agent.GetNextPathPosition()) with { Y = 0 };
        Vector3 desired = dir.Normalized() * Speed;
        desired.Y = v.Y;
        if (_agent.AvoidanceEnabled)
            _agent.Velocity = desired;
        else
            Move(desired);
    }

    private void OnVelocityComputed(Vector3 safeVelocity) => Move(safeVelocity);

    private void Move(Vector3 v)
    {
        Velocity = v;
        MoveAndSlide();
    }
}
```

## 2D agent (top-down)
```gdscript
extends CharacterBody2D

@export var speed := 160.0

@onready var agent: NavigationAgent2D = $NavigationAgent2D


func _ready() -> void:
	agent.velocity_computed.connect(func(v: Vector2) -> void:
		velocity = v
		move_and_slide())


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		# Snap the click to the navmesh so unreachable clicks still give a sensible goal.
		var map := get_world_2d().navigation_map
		agent.target_position = NavigationServer2D.map_get_closest_point(map, get_global_mouse_position())


func _physics_process(_delta: float) -> void:
	if agent.is_navigation_finished():
		return
	var desired := global_position.direction_to(agent.get_next_path_position()) * speed
	if agent.avoidance_enabled:
		agent.velocity = desired
	else:
		velocity = desired
		move_and_slide()
```

## Runtime navmesh rebake (procedural levels, opened doors)
```gdscript
extends NavigationRegion3D

## Rebakes after level geometry changes. Coalesces rapid requests into one bake.

var _pending := false


func _ready() -> void:
	bake_finished.connect(_on_bake_finished)


func request_rebake() -> void:
	if is_baking():
		_pending = true
		return
	bake_navigation_mesh(true)  # threaded: no frame hitch


func _on_bake_finished() -> void:
	if _pending:
		_pending = false
		bake_navigation_mesh(true)
```

## Bake chunks through the server (parse on main thread, bake async)
```gdscript
extends Node3D

@export var template: NavigationMesh

var _region_rid: RID


func _ready() -> void:
	_region_rid = NavigationServer3D.region_create()
	NavigationServer3D.region_set_map(_region_rid, get_world_3d().navigation_map)


func bake_chunk(chunk_root: Node3D) -> void:
	var nav_mesh: NavigationMesh = template.duplicate()
	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(nav_mesh, source, chunk_root)
	NavigationServer3D.bake_from_source_geometry_data_async(nav_mesh, source,
			_on_baked.bind(nav_mesh))


func _on_baked(nav_mesh: NavigationMesh) -> void:
	NavigationServer3D.region_set_navigation_mesh(_region_rid, nav_mesh)


func _exit_tree() -> void:
	NavigationServer3D.free_rid(_region_rid)
```

## Path query with costs and filters (no agent)
```gdscript
extends Node3D


func find_path(from: Vector3, to: Vector3, layers := 1) -> PackedVector3Array:
	var params := NavigationPathQueryParameters3D.new()
	params.map = get_world_3d().navigation_map
	params.start_position = from
	params.target_position = to
	params.navigation_layers = layers
	params.simplify_path = true
	params.simplify_epsilon = 0.25
	var result := NavigationPathQueryResult3D.new()
	NavigationServer3D.query_path(params, result)
	return result.path


func random_wander_point(layers := 1) -> Vector3:
	return NavigationServer3D.map_get_random_point(get_world_3d().navigation_map, layers, true)
```

## Grid pathfinding with AStarGrid2D (tactics, roguelike)
```gdscript
extends Node2D

@export var walls: TileMapLayer
@export var swamp_cost := 3.0

var grid := AStarGrid2D.new()


func _ready() -> void:
	grid.region = walls.get_used_rect()
	grid.cell_size = Vector2(walls.tile_set.tile_size)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.update()  # required after region/cell_size changes, before any query
	for cell in walls.get_used_cells():
		var data := walls.get_cell_tile_data(cell)
		if data and data.get_custom_data("solid"):
			grid.set_point_solid(cell)
		elif data and data.get_custom_data("swamp"):
			grid.set_point_weight_scale(cell, swamp_cost)


func path_cells(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	if not grid.is_in_boundsv(from) or not grid.is_in_boundsv(to):
		return []
	return grid.get_id_path(from, to, true)  # partial path if the goal is blocked


func path_world(from_world: Vector2, to_world: Vector2) -> PackedVector2Array:
	var from := walls.local_to_map(walls.to_local(from_world))
	var to := walls.local_to_map(walls.to_local(to_world))
	var out := PackedVector2Array()
	for cell in path_cells(from, to):
		out.append(walls.to_global(walls.map_to_local(cell)))
	return out
```
```csharp
using Godot;
using Godot.Collections;

public partial class GridPathfinder : Node
{
    private readonly AStarGrid2D _grid = new();

    public void Build(Rect2I region, Vector2 cellSize, System.Collections.Generic.IEnumerable<Vector2I> solid)
    {
        _grid.Region = region;
        _grid.CellSize = cellSize;
        _grid.DiagonalMode = AStarGrid2D.DiagonalModeEnum.OnlyIfNoObstacles;
        _grid.Update();
        foreach (Vector2I cell in solid)
            _grid.SetPointSolid(cell);
    }

    public Array<Vector2I> FindPath(Vector2I from, Vector2I to) =>
        _grid.IsInBoundsv(from) && _grid.IsInBoundsv(to) ? _grid.GetIdPath(from, to, true) : new Array<Vector2I>();
}
```
