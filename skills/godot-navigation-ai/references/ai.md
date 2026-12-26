# Enemy AI patterns (compiled by the tests)

## Enemy brain: enum states, timed decisions, perception
```gdscript
extends CharacterBody3D

enum State { PATROL, CHASE, SEARCH, ATTACK }

@export var patrol_points: Array[Marker3D] = []
@export var sight_range := 15.0
@export var fov_degrees := 110.0
@export var attack_range := 1.8
@export_flags_3d_physics var sight_mask := 1

var state := State.PATROL
var target: Node3D
var last_known_position := Vector3.ZERO
var _patrol_index := 0

@onready var agent: NavigationAgent3D = $NavigationAgent3D
@onready var think: Timer = $ThinkTimer


func _ready() -> void:
	think.wait_time = randf_range(0.15, 0.3)  # stagger AI updates across enemies
	think.timeout.connect(_think)
	think.start()


func _think() -> void:
	var player := get_tree().get_first_node_in_group(&"player") as Node3D
	var sees := player != null and can_see(player)
	if sees:
		target = player
		last_known_position = player.global_position
	match state:
		State.PATROL:
			if sees:
				_enter(State.CHASE)
			elif agent.is_navigation_finished() and not patrol_points.is_empty():
				_patrol_index = (_patrol_index + 1) % patrol_points.size()
				agent.target_position = patrol_points[_patrol_index].global_position
		State.CHASE:
			if not sees:
				_enter(State.SEARCH)
			elif global_position.distance_to(target.global_position) <= attack_range:
				_enter(State.ATTACK)
			else:
				agent.target_position = target.global_position
		State.SEARCH:
			if sees:
				_enter(State.CHASE)
			elif agent.is_navigation_finished():
				_enter(State.PATROL)
		State.ATTACK:
			if not sees or global_position.distance_to(target.global_position) > attack_range * 1.2:
				_enter(State.CHASE)


func _enter(next: State) -> void:
	state = next
	match next:
		State.SEARCH:
			agent.target_position = last_known_position
		State.ATTACK:
			agent.target_position = global_position


func can_see(other: Node3D) -> bool:
	var eye := global_position + Vector3.UP * 1.6
	var to_other := other.global_position + Vector3.UP - eye
	if to_other.length() > sight_range:
		return false  # cheapest check first
	var forward := -global_basis.z
	if forward.dot(to_other.normalized()) < cos(deg_to_rad(fov_degrees * 0.5)):
		return false
	var query := PhysicsRayQueryParameters3D.create(eye, eye + to_other, sight_mask, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit.is_empty() or hit.collider == other


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity += get_gravity() * delta
	var facing := Vector3.ZERO
	if agent.is_navigation_finished():
		velocity.x = 0.0
		velocity.z = 0.0
		if state == State.ATTACK and is_instance_valid(target):
			facing = target.global_position - global_position
	else:
		var dir := global_position.direction_to(agent.get_next_path_position())
		var speed := 5.0 if state == State.CHASE else 2.5
		velocity.x = dir.x * speed
		velocity.z = dir.z * speed
		facing = dir
	facing.y = 0.0
	if facing.length_squared() > 0.001:  # turn the body: the view cone in can_see() follows it
		basis = basis.slerp(Basis.looking_at(facing), minf(8.0 * delta, 1.0)).orthonormalized()
	move_and_slide()
```

## Hearing: a global noise event
```gdscript
extends Node3D

## Listener component: put it on any AI. Emitters call NoiseListener3D.emit_noise(...).

signal heard(position: Vector3)

@export var hearing_multiplier := 1.0


func _ready() -> void:
	add_to_group(&"noise_listeners")


static func emit_noise(tree: SceneTree, origin: Vector3, radius: float) -> void:
	tree.call_group(&"noise_listeners", &"on_noise", origin, radius)


func on_noise(origin: Vector3, radius: float) -> void:
	if global_position.distance_to(origin) <= radius * hearing_multiplier:
		heard.emit(origin)
```

## Minimal behavior tree (no addon)
```gdscript
class_name BTNode
extends RefCounted

## Tiny behavior tree: composites and leaves return SUCCESS, FAILURE or RUNNING each tick.

enum Status { SUCCESS, FAILURE, RUNNING }


func tick(_actor: Node, _bb: Dictionary) -> Status:
	return Status.SUCCESS


class Sequence extends BTNode:
	var children: Array[BTNode]

	func _init(nodes: Array[BTNode]) -> void:
		children = nodes

	func tick(actor: Node, bb: Dictionary) -> Status:
		for child in children:
			var s := child.tick(actor, bb)
			if s != Status.SUCCESS:
				return s
		return Status.SUCCESS


class Selector extends BTNode:
	var children: Array[BTNode]

	func _init(nodes: Array[BTNode]) -> void:
		children = nodes

	func tick(actor: Node, bb: Dictionary) -> Status:
		for child in children:
			var s := child.tick(actor, bb)
			if s != Status.FAILURE:
				return s
		return Status.FAILURE


class Condition extends BTNode:
	var check: Callable

	func _init(predicate: Callable) -> void:
		check = predicate

	func tick(actor: Node, bb: Dictionary) -> Status:
		return Status.SUCCESS if check.call(actor, bb) else Status.FAILURE


class Action extends BTNode:
	var run: Callable

	func _init(callable: Callable) -> void:
		run = callable

	func tick(actor: Node, bb: Dictionary) -> Status:
		return run.call(actor, bb)
```
```gdscript
extends Node

## Builds a tree from BTNode and ticks it on a timer.

var root: BTNode
var blackboard := {}


func _ready() -> void:
	root = BTNode.Selector.new([
		BTNode.Sequence.new([
			BTNode.Condition.new(func(_a: Node, bb: Dictionary) -> bool: return bb.get("health", 100) < 25),
			BTNode.Action.new(_flee),
		]),
		BTNode.Sequence.new([
			BTNode.Condition.new(func(_a: Node, bb: Dictionary) -> bool: return bb.has("target")),
			BTNode.Action.new(_attack),
		]),
		BTNode.Action.new(_wander),
	])
	var t := Timer.new()
	t.wait_time = 0.2
	t.autostart = true
	t.timeout.connect(func() -> void: root.tick(get_parent(), blackboard))
	add_child(t)


func _flee(_actor: Node, _bb: Dictionary) -> BTNode.Status:
	return BTNode.Status.RUNNING


func _attack(_actor: Node, _bb: Dictionary) -> BTNode.Status:
	return BTNode.Status.SUCCESS


func _wander(_actor: Node, _bb: Dictionary) -> BTNode.Status:
	return BTNode.Status.RUNNING
```

## Utility AI: score actions, pick the best
```csharp
using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

public sealed record UtilityAction(string Name, Func<Node, float> Score, Action<Node> Execute);

public partial class UtilityBrain : Node
{
    [Export] public double ThinkInterval { get; set; } = 0.25;
    [Export] public float Inertia { get; set; } = 0.1f; // bonus that keeps the current action, prevents flip-flopping

    public List<UtilityAction> Actions { get; } = new();
    public UtilityAction? Current { get; private set; }

    private double _timer;

    public override void _Process(double delta)
    {
        _timer -= delta;
        if (_timer > 0 || Actions.Count == 0)
            return;
        _timer = ThinkInterval;
        Node actor = GetParent();
        UtilityAction best = Actions
            .OrderByDescending(a => a.Score(actor) + (a == Current ? Inertia : 0f))
            .First();
        if (best != Current)
        {
            Current = best;
            GD.Print($"{actor.Name} -> {best.Name}");
        }
        Current.Execute(actor);
    }
}
```
