# Quest and cutscene patterns (compiled by the tests)

`StoryState` (the `GameState` autoload) is in [dialogue.md](dialogue.md).

## Quests as Resources + QuestLog autoload
```gdscript
class_name QuestData
extends Resource

@export var id: StringName = &""
@export var title_key := ""
@export var objective_ids: Array[StringName] = []
@export var objective_required: PackedInt32Array = []  ## same order as objective_ids
@export var reward_flags: Dictionary[StringName, Variant] = {}
```
```gdscript
extends Node

## Autoload "QuestLog". Runtime progress lives here, never in the shared QuestData resources.

signal quest_started(quest: QuestData)
signal objective_updated(quest: QuestData, objective: StringName, count: int, required: int)
signal quest_completed(quest: QuestData)

var active: Dictionary[StringName, QuestData] = {}
var progress: Dictionary[StringName, Dictionary] = {}  # quest id -> {objective id: count}
var completed: Dictionary[StringName, bool] = {}

@onready var state: StoryState = get_node("/root/GameState")


func start(quest: QuestData) -> void:
	if active.has(quest.id) or completed.has(quest.id):
		return
	active[quest.id] = quest
	var p := {}
	for o in quest.objective_ids:
		p[o] = 0
	progress[quest.id] = p
	quest_started.emit(quest)


## Gameplay reports generic events, e.g. report(&"kill_wolf") or report(&"talk_elder").
func report(objective: StringName, amount := 1) -> void:
	for quest: QuestData in active.values():
		var i := quest.objective_ids.find(objective)
		if i == -1:
			continue
		var p: Dictionary = progress[quest.id]
		var required := quest.objective_required[i] if i < quest.objective_required.size() else 1
		p[objective] = mini(int(p[objective]) + amount, required)
		objective_updated.emit(quest, objective, p[objective], required)
		if _is_done(quest):
			_complete(quest)


func _is_done(quest: QuestData) -> bool:
	var p: Dictionary = progress[quest.id]
	for i in quest.objective_ids.size():
		var required := quest.objective_required[i] if i < quest.objective_required.size() else 1
		if int(p[quest.objective_ids[i]]) < required:
			return false
	return true


func _complete(quest: QuestData) -> void:
	active.erase(quest.id)
	completed[quest.id] = true
	for key in quest.reward_flags:
		state.set_flag(key, quest.reward_flags[key])
	quest_completed.emit(quest)
```

## Cutscene that waits for dialogue (Tween.tween_await, 4.7)
```gdscript
extends Node3D

signal dialogue_finished

@export var camera: Camera3D
@export var npc: Node3D


func play_intro() -> void:
	get_tree().paused = true
	var tween := create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tween.tween_property(camera, "global_position", npc.global_position + Vector3(0, 1.6, 2.5), 1.2)
	tween.tween_callback(_start_dialogue)
	tween.tween_await(dialogue_finished).set_timeout(120.0)  # tween pauses here until the signal
	tween.tween_property(camera, "fov", 75.0, 0.5)
	await tween.finished
	get_tree().paused = false


func _start_dialogue() -> void:
	# Hook your runner here; emit dialogue_finished from its dialogue_ended signal.
	dialogue_finished.emit.call_deferred()
```
