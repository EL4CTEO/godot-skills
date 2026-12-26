# Dialogue patterns (compiled by the tests)

## Dialogue data as Resources (edit in the inspector, or build from JSON)
```gdscript
class_name DialogueChoiceData
extends Resource

@export var text_key := ""            ## translation key, shown with tr()
@export var next_id: StringName = &""  ## line to jump to
@export var condition := ""          ## e.g. "gold >= 10", empty = always
@export var set_flags: Dictionary[StringName, Variant] = {}
```
```gdscript
class_name DialogueLineData
extends Resource

@export var id: StringName = &""
@export var speaker: StringName = &""
@export var emotion: StringName = &"neutral"
@export_multiline var text_key := ""
@export var next_id: StringName = &""  ## empty = end of conversation
@export var choices: Array[DialogueChoiceData] = []
@export var set_flags: Dictionary[StringName, Variant] = {}
```
```gdscript
class_name DialogueGraph
extends Resource

@export var start_id: StringName = &"start"
@export var lines: Array[DialogueLineData] = []

var _by_id: Dictionary[StringName, DialogueLineData] = {}


func get_line(id: StringName) -> DialogueLineData:
	if _by_id.is_empty():
		for line in lines:
			_by_id[line.id] = line
	return _by_id.get(id)
```

## Story state (autoload "GameState")
```gdscript
class_name StoryState
extends Node

## Register as autoload "GameState". The class_name gives other scripts a typed handle.

signal flag_changed(name: StringName, value: Variant)

var flags: Dictionary[StringName, Variant] = {}

var _conditions: Dictionary[String, Array] = {}  # condition -> [Expression, names it uses]
var _identifier := RegEx.create_from_string("[A-Za-z_]\\w*")


func get_flag(flag: StringName, default: Variant = null) -> Variant:
	return flags.get(flag, default)


func set_flag(flag: StringName, value: Variant) -> void:
	if flags.get(flag) == value:
		return
	flags[flag] = value
	flag_changed.emit(flag, value)


## Evaluates "gold >= 10 and not met_king" against current flags. Missing flags count as 0.
func check(condition: String) -> bool:
	if condition.strip_edges().is_empty():
		return true
	if not _conditions.has(condition):
		var names := PackedStringArray()  # an identifier missing from this list makes execute() fail
		for found in _identifier.search_all(condition):
			if not names.has(found.get_string()):
				names.append(found.get_string())
		var parsed := Expression.new()
		if parsed.parse(condition, names) != OK:
			push_error("Bad condition '%s': %s" % [condition, parsed.get_error_text()])
			return false
		_conditions[condition] = [parsed, names]
	var expr: Expression = _conditions[condition][0]
	var values := []
	for flag: String in _conditions[condition][1]:
		values.append(flags.get(StringName(flag), 0))
	var result: Variant = expr.execute(values, self, false, true)  # const_calls_only: no side effects
	return not expr.has_execute_failed() and bool(result)


func to_save() -> Dictionary:
	return {"flags": flags.duplicate()}


func from_save(data: Dictionary) -> void:
	flags.clear()
	var saved: Dictionary = data.get("flags", {})
	for key in saved:
		flags[StringName(key)] = saved[key]
```

## Dialogue runner (logic only, no UI)
```gdscript
extends Node

## Emits what to show; the UI calls advance() and choose(). Uses the GameState autoload.

signal line_shown(line: DialogueLineData)
signal choices_shown(choices: Array[DialogueChoiceData])
signal dialogue_ended

var graph: DialogueGraph
var current: DialogueLineData

@onready var state: StoryState = get_node("/root/GameState")
var _visible_choices: Array[DialogueChoiceData] = []


func start(dialogue: DialogueGraph, from_id: StringName = &"") -> void:
	graph = dialogue
	_go(from_id if from_id != &"" else graph.start_id)


func advance() -> void:
	if current == null or not _visible_choices.is_empty():
		return  # waiting for a choice
	_go(current.next_id)


func choose(index: int) -> void:
	if index < 0 or index >= _visible_choices.size():
		return
	var choice := _visible_choices[index]
	_apply(choice.set_flags)
	_visible_choices.clear()
	_go(choice.next_id)


func _go(id: StringName) -> void:
	current = graph.get_line(id) if id != &"" else null
	if current == null:
		dialogue_ended.emit()
		return
	_apply(current.set_flags)
	line_shown.emit(current)
	_visible_choices.clear()
	for c in current.choices:
		if state.check(c.condition):
			_visible_choices.append(c)
	if not _visible_choices.is_empty():
		choices_shown.emit(_visible_choices)


func _apply(changes: Dictionary[StringName, Variant]) -> void:
	for key in changes:
		state.set_flag(key, changes[key])
```

## Typewriter dialogue box with choices (UI only)
```gdscript
extends CanvasLayer

signal advance_requested
signal choice_made(index: int)

@export var chars_per_second := 40.0
@export var blip_every := 3
@export var portraits: Dictionary[StringName, Texture2D] = {}

@onready var name_label: Label = %Name
@onready var text: RichTextLabel = %Text
@onready var portrait: TextureRect = %Portrait
@onready var choices_box: VBoxContainer = %Choices
@onready var blip: AudioStreamPlayer = %Blip

var _tween: Tween
var _input_block_until := 0
var _last_blip := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # works while the game is paused
	text.bbcode_enabled = true
	text.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	hide()


func show_line(speaker: StringName, body: String, emotion: StringName = &"neutral") -> void:
	show()
	_clear_choices()
	name_label.text = tr(String(speaker))
	portrait.texture = portraits.get(StringName("%s_%s" % [speaker, emotion]), portraits.get(speaker))
	text.text = body
	text.visible_ratio = 0.0
	_last_blip = 0
	_input_block_until = Time.get_ticks_msec() + 120  # a held button must not skip the line
	var duration := text.get_total_character_count() / chars_per_second
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_method(_set_ratio, 0.0, 1.0, duration)


func _set_ratio(r: float) -> void:
	text.visible_ratio = r
	var shown := text.visible_characters
	if blip and shown - _last_blip >= blip_every:
		_last_blip = shown
		blip.play()


func is_typing() -> bool:
	return _tween != null and _tween.is_running()


func show_choices(labels: PackedStringArray) -> void:
	_clear_choices()
	for i in labels.size():
		var b := Button.new()
		b.text = "%d. %s" % [i + 1, labels[i]]
		b.pressed.connect(choice_made.emit.bind(i))
		choices_box.add_child(b)
	if choices_box.get_child_count() > 0:
		(choices_box.get_child(0) as Button).grab_focus()  # gamepad/keyboard ready


func _clear_choices() -> void:
	for c in choices_box.get_children():
		choices_box.remove_child(c)  # queue_free alone leaves it there until the end of the frame
		c.queue_free()


func _unhandled_input(event: InputEvent) -> void:
	if not visible or Time.get_ticks_msec() < _input_block_until:
		return
	if event.is_action_pressed("ui_accept") or (event is InputEventMouseButton and event.pressed):
		get_viewport().set_input_as_handled()
		if is_typing():
			_tween.kill()
			text.visible_ratio = 1.0  # first press completes the line
		elif choices_box.get_child_count() == 0:
			advance_requested.emit()
	elif event is InputEventKey and event.pressed and choices_box.get_child_count() > 0:
		var n: int = event.keycode - KEY_1
		if n >= 0 and n < choices_box.get_child_count():
			choice_made.emit(n)
```

## Typewriter in C#
```csharp
using Godot;

public partial class TypewriterLabel : RichTextLabel
{
    // Not "Finished": RichTextLabel already has a signal with that name (threaded text loading).
    [Signal] public delegate void TypingFinishedEventHandler();

    [Export] public float CharsPerSecond { get; set; } = 40f;

    private Tween? _tween;

    public bool IsTyping => _tween is not null && _tween.IsRunning();

    public void Play(string bbcode)
    {
        BbcodeEnabled = true;
        VisibleCharactersBehavior = TextServer.VisibleCharactersBehavior.CharsAfterShaping;
        Text = bbcode;
        VisibleRatio = 0f;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenProperty(this, "visible_ratio", 1f, GetTotalCharacterCount() / CharsPerSecond);
        _tween.Finished += () => EmitSignal(SignalName.TypingFinished);
    }

    public void Complete()
    {
        _tween?.Kill();
        VisibleRatio = 1f;
        EmitSignal(SignalName.TypingFinished);
    }
}
```
