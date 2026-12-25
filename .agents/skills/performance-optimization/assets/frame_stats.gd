# Godot 4.7–4.8. Run from a test project with a representative scene.
# godot --headless --fixed-fps 60 --path . --script res://frame_stats.gd -- res://main.tscn 600 16.67
extends SceneTree


func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var scene_path := args[0] if not args.is_empty() else "res://main.tscn"
    var frames := args[1].to_int() if args.size() > 1 else 600
    var budget_ms := args[2].to_float() if args.size() > 2 else 1000.0 / 60.0
    if (args.size() > 3 or (args.size() > 1 and not args[1].is_valid_int())
            or (args.size() > 2 and not args[2].is_valid_float())
            or frames < 1 or not is_finite(budget_ms) or budget_ms <= 0):
        printerr("Expected a scene, a positive sample count and a positive frame budget in ms.")
        quit(2)
        return

    OS.low_processor_usage_mode_sleep_usec = 0
    await process_frame
    if not ResourceLoader.exists(scene_path, "PackedScene") or change_scene_to_file(scene_path) != OK:
        printerr("Could not load benchmark scene: ", scene_path)
        quit(2)
        return
    await scene_changed
    for i in 60:  # Leave startup out of the steady-state measurement.
        await process_frame
    var ms := PackedFloat64Array()
    var last := Time.get_ticks_usec()
    for i in frames:
        await process_frame
        var now := Time.get_ticks_usec()
        ms.append((now - last) / 1000.0)
        last = now

    ms.sort()
    var total := 0.0
    for value in ms:
        total += value
    # Nearest rank. On 100 samples, the 95th observation has index 94.
    var p95 := ms[ceili(frames * 0.95) - 1]
    var p99 := ms[ceili(frames * 0.99) - 1]
    var over := frames - ms.bsearch(budget_ms, false)
    print("FRAME avg=%.3fms p95=%.3fms p99=%.3fms max=%.3fms over_budget=%d/%d"
            % [total / frames, p95, p99, ms[-1], over, frames])
    quit(1 if p95 > budget_ms else 0)
