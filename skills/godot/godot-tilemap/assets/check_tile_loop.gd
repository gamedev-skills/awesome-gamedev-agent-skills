# Godot 4.8. Check a trusted, imported atlas against an independent playback plan.
extends SceneTree

const USAGE := "Usage: -- res://tiles.tres source_id x y A:210 B:140 C:240 B:160 D:250"

func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    if args.size() == 1 and args[0] == "--help":
        print(USAGE)
        print("Give each distinct frame image a label. Reuse it for identical pixels. Times in ms.")
        quit(0)
        return
    var problem := check_loop(args)
    if problem.is_empty():
        print("Tile animation matches %d steps." % (args.size() - 4))
        quit(0)
    else:
        printerr(problem)
        quit(1)

func check_loop(args: PackedStringArray) -> String:
    if args.size() < 6 or not args[0].begins_with("res://") or not args[0].ends_with(".tres"):
        return USAGE
    for i in range(1, 4):
        if not args[i].is_valid_int() or args[i].to_int() < 0:
            return USAGE
    var id := args[1].to_int()
    var cell := Vector2i(args[2].to_int(), args[3].to_int())
    if not ResourceLoader.exists(args[0], "TileSet"):
        return "Missing TileSet. Check the path and run --import first."
    var tiles := load(args[0]) as TileSet
    if tiles == null or not tiles.has_source(id):
        return "Check the TileSet and source ID."
    var atlas := tiles.get_source(id) as TileSetAtlasSource
    if atlas == null or not atlas.has_tile(cell) or atlas.texture == null:
        return "Expected a textured atlas tile at %s in source %d." % [cell, id]
    var count := atlas.get_tile_animation_frames_count(cell)
    if count != args.size() - 4:
        return "Expected %d steps at %s, got %d." % [args.size() - 4, cell, count]
    var speed := atlas.get_tile_animation_speed(cell)
    if not is_finite(speed) or speed <= 0:
        return "Use a positive animation speed."
    var image := atlas.texture.get_image()
    if image == null or image.is_empty() or image.is_compressed():
        return "Use a readable lossless atlas for pixel comparisons."
    var samples := {}
    var seen := {}
    for i in count:
        var step := args[i + 4].split(":")
        if step.size() != 2 or step[0].is_empty() or not step[1].is_valid_float():
            return USAGE
        var ms := step[1].to_float()
        if not is_finite(ms) or ms <= 0:
            return USAGE
        var actual := 1000.0 * atlas.get_tile_animation_frame_duration(cell, i) / speed
        if not is_finite(actual) or not is_equal_approx(actual, ms):
            return "Step %d expected %.3f ms, got %.3f ms." % [i + 1, ms, actual]
        var rect := atlas.get_tile_texture_region(cell, i)
        if not rect.has_area() or not Rect2i(Vector2i.ZERO, image.get_size()).encloses(rect):
            return "Step %d is outside the texture." % (i + 1)
        var pixels := image.get_region(rect).get_data()
        var label := step[0]
        if samples.has(label):
            if samples[label] != pixels:
                return "Step %d no longer repeats %s." % [i + 1, label]
        elif seen.has(pixels):
            return "Step %d duplicates a differently labelled image." % (i + 1)
        else:
            samples[label] = pixels
            seen[pixels] = true
    return ""
