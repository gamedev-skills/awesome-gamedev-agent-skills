# Headless check that a scene's animation clips and state-machine states exist and that
# the AnimationTree can follow the ordered state route (Godot 4.7–4.8).
#
# Copy to res://tests/, set SCENE, CLIPS and STATES to the names the game code uses, then:
#   godot --headless --path . --script res://tests/test_animation_states.gd
# Exit code 0 means every check passed and 1 means one failed (details on stderr).
extends SceneTree

const SCENE := "res://player.tscn"
const PLAYER_PATH := "AnimationPlayer"  # node paths inside SCENE
const TREE_PATH := "AnimationTree"      # leave the node out of the scene to skip tree checks
const CLIPS := ["idle", "run", "attack"]  # every name the code passes to play()
const STATES := [&"idle", &"run"]         # one intended route through a flat root state machine

var failed := 0


func _initialize() -> void:
	await process_frame  # root is not inside the tree until the first frame
	var packed := load(SCENE) as PackedScene
	if packed == null or not packed.can_instantiate():
		push_error("Cannot instantiate %s" % SCENE)
		quit(1)
		return
	var scene := packed.instantiate()
	scene.set_process(false)  # keep the root script from choosing states during the test
	scene.set_physics_process(false)
	root.add_child(scene)

	var anim := scene.get_node_or_null(PLAYER_PATH) as AnimationPlayer
	check(anim != null, "%s has an AnimationPlayer at '%s'" % [SCENE, PLAYER_PATH])
	if anim:
		for clip: String in CLIPS:
			check(anim.has_animation(clip), "clip '%s' exists" % clip)

	var tree := scene.get_node_or_null(TREE_PATH) as AnimationTree
	if tree:
		check(tree.active, "AnimationTree.active is true")
		check(tree.get_node_or_null(tree.anim_player) is AnimationPlayer,
				"AnimationTree.anim_player points at an AnimationPlayer")
		var playback := tree.get("parameters/playback") as AnimationNodeStateMachinePlayback
		check(playback != null, "the tree root is a state machine")
		var graph := tree.tree_root as AnimationNodeStateMachine
		if playback and graph:
			tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
			var previous := &""
			for state: StringName in STATES:
				check(graph.has_node(state), "state '%s' exists" % state)
				if not graph.has_node(state):
					break
				if previous == &"":
					playback.start(state)
				else:
					# travel() silently teleports if no enabled route exists.
					check(connected(graph, previous, state), "enabled path from '%s' to '%s'" % [previous, state])
					playback.travel(state)
				for i in 10:
					tree.advance(0.05)
				check(playback.get_current_node() == state, "state machine reaches '%s'" % state)
				previous = state

	print("animation checks failed: %d" % failed)
	quit(1 if failed > 0 else 0)


func connected(graph: AnimationNodeStateMachine, source: StringName, target: StringName) -> bool:
	var pending: Array[StringName] = [source]
	var seen := {}
	while not pending.is_empty():
		var state: StringName = pending.pop_back()
		if state == target:
			return true
		if seen.has(state):
			continue
		seen[state] = true
		for i in graph.get_transition_count():
			if graph.get_transition_from(i) != state:
				continue
			var edge := graph.get_transition(i)
			if edge.advance_mode != AnimationNodeStateMachineTransition.ADVANCE_MODE_DISABLED:
				pending.append(graph.get_transition_to(i))
	return false


func check(ok: bool, label: String) -> void:
	if ok:
		print("ok   ", label)
	else:
		failed += 1
		push_error("FAIL " + label)
