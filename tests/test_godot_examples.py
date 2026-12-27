"""Run published GDScript examples in Godot."""
import os
import re
import shutil
import socket
import subprocess
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = os.environ.get("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4")
if not ENGINE and Path("/Applications/Godot.app/Contents/MacOS/Godot").is_file():
    ENGINE = "/Applications/Godot.app/Contents/MacOS/Godot"


def setUpModule():
    """An editor missing its .NET host can hang on a dialog even with --headless."""
    if os.environ.get("GODOT_MONO_BIN"):
        if not shutil.which("dotnet"):
            raise RuntimeError("GODOT_MONO_BIN tests require the .NET 10 SDK on PATH")
        sdks = subprocess.check_output(["dotnet", "--list-sdks"], text=True, timeout=15)
        if not re.search(r"(?m)^10\.", sdks):
            raise RuntimeError(f"Godot 4.8 C# examples need the .NET 10 SDK. Found: {sdks}")
    elif ENGINE and not (shutil.which("dotnet") or os.environ.get("DOTNET_ROOT")):
        version = subprocess.check_output([ENGINE, "--version"], text=True, timeout=15)
        if ".mono." in version:
            raise RuntimeError("Point GODOT_BIN at a standard Godot editor or install the matching .NET runtime")


def snippet(path, heading, language="gdscript"):
    section = (ROOT / path).read_text(encoding="utf-8").split(heading, 1)[1]
    match = re.search(r"```" + language + r"\n(.*?)```", section, re.S)
    if not match:
        raise AssertionError(f"Missing {language} example after {heading} in {path}")
    return match.group(1)


class GodotDiagnosticError(AssertionError):
    """A completed, successful process still emitted engine/script errors."""


@unittest.skipUnless(ENGINE, "Godot required; set GODOT_BIN to run GDScript examples")
class GodotExamplesTests(unittest.TestCase):
    def run_godot(self, files, body, timeout=20, complete=True):
        """Use an isolated project; Godot can exit zero after a script/runtime error."""
        runner = "extends SceneTree\n\nfunc _initialize():\n    call_deferred(\"_run\")\n\nfunc _run():\n"
        runner += textwrap.indent(textwrap.dedent(body).strip() + "\n", "    ")
        if complete:
            runner += '    print("GODOT_EXAMPLES_COMPLETE")\n    quit(0)\n'
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="Example tests"\n'
                '[rendering]\nrenderer/rendering_method="gl_compatibility"\n',
                encoding="utf-8",
            )
            for name, source in {**files, "runner.gd": runner}.items():
                target = project / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(source, encoding="utf-8")
            try:
                result = subprocess.run(
                    [ENGINE, "--headless", "--path", directory, "--log-file",
                     str(project / "godot.log"), "--script", "runner.gd"],
                    capture_output=True, text=True, timeout=timeout,
                )
            except subprocess.TimeoutExpired as error:
                self.fail(f"Godot timed out after {timeout}s: {error.stdout!r} {error.stderr!r}")
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("GODOT_EXAMPLES_COMPLETE", result.stdout, output)
        if re.search(r"(?im)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:)", output):
            raise GodotDiagnosticError(output)

    def run_compile_check(self, files, timeout=60):
        """Import a throwaway project, then run godot-gdscript's compile check on it."""
        check = ROOT / "skills/godot/godot-gdscript/assets/check_scripts_compile.gd"
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="Compile check"\n', encoding="utf-8"
            )
            for name, source in files.items():
                (project / name).write_text(source, encoding="utf-8")
            output = ""
            for args in (["--import"], ["--script", str(check)]):
                try:
                    result = subprocess.run(
                        [ENGINE, "--headless", "--path", directory, *args],
                        capture_output=True, text=True, timeout=timeout,
                    )
                except subprocess.TimeoutExpired as error:
                    self.fail(f"Godot timed out after {timeout}s: {error.stdout!r} {error.stderr!r}")
                output += result.stdout + result.stderr
        return result.returncode, output

    def run_asset(self, relative, files, *args, code=0):
        """Exercise the published runner in the project as a user would copy it."""
        script = ROOT / "skills/godot" / relative
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "project.godot").write_text('config_version=5\n', encoding="utf-8")
            for name, content in files.items():
                path = project / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(textwrap.dedent(content), encoding="utf-8")
            shutil.copyfile(script, project / script.name)
            command = [ENGINE, "--headless", "--path", directory, "--script", "res://" + script.name]
            if args:
                command.extend(["--", *args])
            result = subprocess.run(command, capture_output=True, timeout=25, encoding="utf-8", errors="replace")
            log = result.stdout + result.stderr
            self.assertEqual(result.returncode, code, log)
            self.assertNotIn("SCRIPT ERROR:", log)
            if code == 0:
                self.assertNotIn("ERROR:", log)
            return log

    def test_frame_stats_exercises_the_scene_and_checks_the_budget(self):
        asset = ROOT / "skills/disciplines/performance-optimization/assets/frame_stats.gd"
        files = {
            "main.tscn": """\
                [gd_scene load_steps=2 format=3]
                [ext_resource type="Script" path="res://bench.gd" id="1"]
                [node name="Bench" type="Node"]
                script = ExtResource("1")
            """,
            "bench.gd": """\
                extends Node
                func _ready():
                    print("BENCH_SCENE_READY")
                func _process(_dt):
                    OS.delay_usec(1000)
            """,
        }
        log = self.run_asset(asset, files, "res://main.tscn", "1", "30000")
        self.assertIn("BENCH_SCENE_READY", log)
        self.assertIn("over_budget=0/1", log)
        log = self.run_asset(asset, files, "res://main.tscn", "20", "0.01", code=1)
        self.assertIn("over_budget=20/20", log)
        self.assertRegex(log, r"FRAME avg=.*p95=.*p99=.*max=")

    def test_frame_stats_rejects_invalid_inputs_without_reporting_a_pass(self):
        asset = ROOT / "skills/disciplines/performance-optimization/assets/frame_stats.gd"
        self.assertIn("Could not load benchmark scene", self.run_asset(asset, {}, code=2))
        for count, budget in [("0", "16"), ("-1", "16"), ("1.5", "16"), ("5", "1ms"), ("2", "0")]:
            with self.subTest(count=count, budget=budget):
                log = self.run_asset(asset, {}, "res://main.tscn", count, budget, code=2)
                self.assertIn("positive sample count", log)
                self.assertNotIn("FRAME avg=", log)

    def test_bus_check_ignores_its_own_comments_and_reports_actual_references(self):
        asset = "godot-audio/assets/check_audio_buses.gd"
        files = {
            "main.gd": """\
                extends Node
                # bus = "Nothing"
                var message = 'bus = "Example"'
                func _ready():
                    print(AudioServer.get_bus_index(&"Master")) # bus = "Missing"
            """,
            "levels/ignored/.gdignore": "",
            "levels/ignored/test.gd": 'bus = "Missing"',
        }
        self.assertIn("unknown bus references: 0", self.run_asset(asset, files))
        files.update({"level.tscn": 'bus = &"FX#2"', "other.gd": "var bad = AudioServer.get_bus_index('Music')"})
        log = self.run_asset(asset, files, code=1)
        self.assertIn("unknown bus references: 2", log)
        self.assertIn('level.tscn:1: unknown audio bus "FX#2"', log)
        self.assertIn('other.gd:1: unknown audio bus "Music"', log)

    def test_animation_checker_rejects_missing_scene_and_disconnected_graph(self):
        asset = "godot-animation/assets/test_animation_states.gd"
        self.assertIn("Cannot instantiate", self.run_asset(asset, {}, code=1))
        files = {
            "player.tscn": """\
                [gd_scene load_steps=2 format=3]
                [ext_resource type="Script" path="res://player.gd" id="1"]
                [node name="Player" type="Node"]
                script = ExtResource("1")
            """,
            "player.gd": """\
                extends Node
                func _ready():
                    var anim := AnimationPlayer.new()
                    anim.name = "AnimationPlayer"
                    var library := AnimationLibrary.new()
                    for clip in ["idle", "run", "attack"]:
                        library.add_animation(clip, Animation.new())
                    anim.add_animation_library("", library)
                    add_child(anim)
                    var graph := AnimationNodeStateMachine.new()
                    for state in ["idle", "run"]:
                        var node := AnimationNodeAnimation.new()
                        node.animation = state
                        graph.add_node(state, node)
                    graph.add_transition("idle", "run", AnimationNodeStateMachineTransition.new())
                    var tree := AnimationTree.new()
                    tree.name = "AnimationTree"
                    tree.anim_player = ^"../AnimationPlayer"
                    tree.tree_root = graph
                    add_child(tree)
                    tree.active = true
            """,
        }
        self.assertIn("animation checks failed: 0", self.run_asset(asset, files))
        files["player.gd"] = files["player.gd"].replace("graph.add_transition", "# graph.add_transition")
        log = self.run_asset(asset, files, code=1)
        self.assertIn("FAIL enabled path from 'idle' to 'run'", log)
        self.assertIn("state machine reaches 'run'", log)  # travel() teleported

    def test_controller_checker_plays_both_published_controllers(self):
        scene = """\
            [gd_scene load_steps=3 format=3]
            [ext_resource type="Script" path="res://player.gd" id="1"]
            [sub_resource type="RectangleShape2D" id="Body"]
            size = Vector2(16, 16)
            [node name="Player" type="CharacterBody2D"]
            script = ExtResource("1")
            [node name="Shape" type="CollisionShape2D" parent="."]
            shape = SubResource("Body")
        """
        for heading in ("### 1. Platformer", "### 2. Top-down"):
            with self.subTest(heading=heading):
                code = snippet("skills/godot/godot-2d-movement/SKILL.md", heading)
                log = self.run_asset("godot-2d-movement/assets/test_character_controller.gd",
                                     {"player.gd": code, "player.tscn": scene})
                self.assertIn("controller checks failed: 0", log)

    def test_3d_scene_checker_detects_a_missing_camera(self):
        scene = """\
            [gd_scene format=3]
            [node name="Stage" type="Node3D"]
            [node name="KeyLight" type="DirectionalLight3D" parent="."]
            [node name="Camera" type="Camera3D" parent="."]
        """
        asset = "godot-3d-essentials/assets/check_3d_scene.gd"
        log = self.run_asset(asset, {"stage.tscn": scene}, "res://stage.tscn")
        self.assertIn("3D scene problems: 0", log)
        log = self.run_asset(asset, {"stage.tscn": scene.replace("Camera3D", "Node3D")},
                             "res://stage.tscn", code=1)
        self.assertIn("no current Camera3D", log)

    def test_compile_check_accepts_abstract_classes_and_reports_broken_scripts(self):
        shape = "@abstract\nclass_name Shape\nextends RefCounted\n\n@abstract func area() -> float\n"
        square = "class_name Square\nextends Shape\n\nfunc area() -> float:\n    return 1.0\n"
        code, output = self.run_compile_check({"shape.gd": shape, "square.gd": square})
        self.assertEqual(code, 0, output)
        self.assertIn("scripts checked: 2, broken: 0", output)
        code, output = self.run_compile_check({
            "shape.gd": shape,
            "square.gd": square,
            "missing_impl.gd": "class_name Missing\nextends Shape\n",
            "type_error.gd": 'extends Node\n\nfunc f() -> void:\n    var x: int = "no"\n',
        })
        self.assertEqual(code, 1, output)
        self.assertIn("scripts checked: 4, broken: 2", output)
        self.assertIn("BROKEN res://missing_impl.gd", output)
        self.assertIn("BROKEN res://type_error.gd", output)
        self.assertNotIn("BROKEN res://shape.gd", output)

    def test_root_and_named_child_animation_parameters(self):
        source = snippet("skills/godot/godot-animation/SKILL.md", "### 3. Blend space")
        self.run_godot({"example.gd": "extends Node\nvar tree: AnimationTree\n" + source}, """
            var example = load("res://example.gd").new()
            root.add_child(example)
            var tree = AnimationTree.new()
            example.tree = tree
            example.add_child(tree)
            tree.tree_root = AnimationNodeBlendSpace2D.new()
            example.update_locomotion(Vector2(0.25, -0.5))
            assert(tree.get("parameters/blend_position") == Vector2(0.25, -0.5))
            var nested = AnimationNodeBlendTree.new()
            nested.add_node("Move", AnimationNodeBlendSpace2D.new())
            tree.tree_root = nested
            tree.set("parameters/Move/blend_position", Vector2(-0.75, 0.5))
            assert(tree.get("parameters/Move/blend_position") == Vector2(-0.75, 0.5))
            example.free()
        """)

    def test_spawn_preserves_world_position_and_ready_initial_state(self):
        source = snippet("skills/godot/godot-nodes-scenes/SKILL.md", "### 1. Instance a scene")
        self.run_godot({
            "spawner.gd": source,
            "bullet.gd": textwrap.dedent("""\
                extends Node2D
                var direction: Vector2
                var ready_position: Vector2
                var ready_direction: Vector2
                func _ready():
                    ready_position = global_position
                    ready_direction = direction
            """),
            "bullet.tscn": '[gd_scene load_steps=2 format=3]\n'
                           '[ext_resource type="Script" path="res://bullet.gd" id="1"]\n'
                           '[node name="Bullet" type="Node2D"]\nscript = ExtResource("1")\n',
        }, """
            for transform in [Transform2D.IDENTITY,
                    Transform2D(0.0, Vector2.ONE, 0.0, Vector2(100, -30)),
                    Transform2D(0.7, Vector2(2, 0.5), 0.0, Vector2(100, -30))]:
                var spawner = load("res://spawner.gd").new()
                root.add_child(spawner)
                spawner.transform = transform
                var target = Vector2(10, 20)
                spawner.shoot(target, Vector2.LEFT)
                var bullet = spawner.get_child(0)
                assert(bullet.global_position.is_equal_approx(target))
                assert(bullet.ready_position.is_equal_approx(target))
                assert(bullet.ready_direction == Vector2.LEFT)
                spawner.free()
        """)

    def test_hit_stop_restores_prior_speed_on_expiry_and_scene_exit(self):
        source = snippet("skills/disciplines/game-feel/SKILL.md", "### 2. Hit-stop")
        self.run_godot({"impact.gd": source}, """
            var impact = load("res://impact.gd").new()
            root.add_child(impact)
            Engine.time_scale = 0.5
            impact.hit_stop(0.1, 0.05)
            var deadline = impact._until
            impact.hit_stop(0.01, 0.2)
            assert(impact._until >= deadline)
            assert(is_equal_approx(Engine.time_scale, 0.05))
            impact.hit_stop(0.15, 0.0)
            assert(Engine.time_scale == 0.0)
            await create_timer(0.23, true, false, true).timeout
            assert(is_equal_approx(Engine.time_scale, 0.5))
            impact.hit_stop(2.0)
            root.remove_child(impact)
            assert(is_equal_approx(Engine.time_scale, 0.5))
            Engine.time_scale = 0.0
            root.add_child(impact)
            impact.hit_stop()
            assert(Engine.time_scale == 0.0)
            impact.free()
            assert(Engine.time_scale == 0.0)
            Engine.time_scale = 1.0
        """)

    def test_shake_decays_at_zero_time_scale_and_pop_keeps_original_size(self):
        path = "skills/disciplines/game-feel/SKILL.md"
        self.run_godot({
            "shake.gd": snippet(path, "### 1. Screen shake"),
            "pop.gd": snippet(path, "### 3. Squash"),
        }, """
            var camera = load("res://shake.gd").new()
            var base = Vector2(40, -20)
            camera.offset = base
            camera.rotation = 0.25
            camera.decay = 8.0
            root.add_child(camera)
            Engine.time_scale = 0.0
            camera.add_trauma(0.7)
            camera.add_trauma(0.9)
            assert(camera.trauma == 1.0)
            camera.strength = 0.0
            camera._process(0.0)
            assert(camera.offset == base)
            camera.strength = 1.0
            await create_timer(0.23, true, false, true).timeout
            assert(camera.trauma == 0.0)
            assert(camera.offset == base and is_equal_approx(camera.rotation, 0.25))
            camera.free()
            Engine.time_scale = 1.0
            var visual = load("res://pop.gd").new()
            var size = Vector2(0.55, 1.3)
            visual.scale = size
            root.add_child(visual)
            visual.pop()
            visual.pop()
            await visual._pop.finished
            assert(visual.scale.is_equal_approx(size))
            visual.pop()
            root.remove_child(visual)
            assert(visual.scale.is_equal_approx(size))
            visual.free()
        """)

    def test_safe_area_rounds_inwards_and_ignores_transient_empty_layouts(self):
        source = snippet("skills/disciplines/game-ui-ux/SKILL.md", "### 3. Safe-area")
        self.run_godot({"hud.gd": source}, """
            var hud = load("res://hud.gd").new()
            var margin = MarginContainer.new()
            margin.name = "Margin"
            hud.add_child(margin)
            root.add_child(hud)
            var win = Rect2(10, 20, 800, 1600)
            var size = Vector2(400, 800)
            hud._fit(Rect2(21, 85, 770, 1500), win, size)
            for invalid in [Rect2(), Rect2(-100, -100, 10, 10)]:
                hud._fit(invalid, win, size)
                hud._fit(win, invalid, size)
            var names = ["margin_left", "margin_top", "margin_right", "margin_bottom"]
            for i in range(4):
                assert(margin.get_theme_constant(names[i]) == [6, 33, 10, 18][i])
            hud._fit(Rect2(0, 0, 900, 1700), win, size)
            for key in names:
                assert(margin.get_theme_constant(key) == 0)
            hud.free()
        """)

    def test_modal_restores_focus_and_handles_a_removed_menu_item(self):
        source = snippet("skills/disciplines/game-ui-ux/references/layout-and-flow.md", "## 3. Focus")
        self.run_godot({"ui.gd": source}, """
            var ui = load("res://ui.gd").new()
            var menu = Control.new()
            var modal = Control.new()
            menu.name = "Menu"
            modal.name = "Modal"
            ui.add_child(menu)
            ui.add_child(modal)
            modal.hide()
            var play = Button.new()
            var more = Button.new()
            var ok = Button.new()
            play.name = "Play"
            ok.name = "OK"
            menu.add_child(play)
            menu.add_child(more)
            modal.add_child(ok)
            root.add_child(ui)
            more.grab_focus()
            assert(root.gui_get_focus_owner() == more)
            ui.open_modal()
            ui.open_modal()
            assert(root.gui_get_focus_owner() == ok)
            assert(play.get_focus_mode_with_override() == Control.FOCUS_NONE)
            assert(play.get_mouse_filter_with_override() == Control.MOUSE_FILTER_IGNORE)
            ui.close_modal()
            assert(root.gui_get_focus_owner() == more)
            ui.open_modal()
            more.free()
            ui.close_modal()
            assert(root.gui_get_focus_owner() == play)
            ui.free()
        """)

    def test_hud_initial_sync_signal_updates_and_empty_health_range(self):
        source = snippet("skills/disciplines/game-ui-ux/SKILL.md", "### 5. Event-driven HUD")
        self.run_godot({
            "hud.gd": "extends Node\nvar player\n" + source,
            "player.gd": "extends Node\nsignal health_changed(current, max_health)\n"
                         "var hp = 100\nvar max_hp = 100\n",
        }, """
            var player = load("res://player.gd").new()
            root.add_child(player)
            var hud = load("res://hud.gd").new()
            var bar = ProgressBar.new()
            bar.name = "HealthBar"
            hud.add_child(bar)
            hud.player = player
            root.add_child(hud)
            assert(is_equal_approx(bar.value, 100.0))
            for sample in [[50, 100, 0.5], [0, 100, 0.0], [100, 100, 1.0],
                    [5, 0, 0.0], [5, -10, 0.0], [200, 100, 1.0], [-5, 100, 0.0]]:
                player.health_changed.emit(sample[0], sample[1])
                assert(is_equal_approx(bar.ratio, sample[2]))
            hud.free()
            player.free()
        """)

    def test_level_reachability_tracks_keys_on_one_directed_path(self):
        source = snippet("skills/disciplines/level-design/SKILL.md", "### 3. Gating")
        self.run_godot({"level.gd": "extends Node\n" + source}, """
            var level = load("res://level.gd").new()
            assert(not level.goal_reachable(level.ROOMS, "entry", "boss"))
            var rooms = {
                "entry": {"exits": [{"to": "key"}, {"to": "goal", "needs": "red"}]},
                "key": {"grants": "red", "exits": []},
                "goal": {"exits": []},
            }
            assert(not level.goal_reachable(rooms, "entry", "goal"))
            rooms["key"]["exits"] = [{"to": "entry"}]
            assert(level.goal_reachable(rooms, "entry", "goal"))
            rooms["goal"] = {"exits": [{"to": "end", "needs": "blue"}]}
            assert(not level.goal_reachable(rooms, "entry", "end"))
            rooms["goal"]["grants"] = "blue"
            assert(level.goal_reachable(rooms, "entry", "end"))
            assert(level.goal_reachable(rooms, "entry", "entry"))
            assert(not level.goal_reachable(rooms, "entry", "missing"))
            level.free()
        """)

    def test_jump_measurement_is_the_same_for_held_and_just_pressed_jumps(self):
        script = snippet("skills/disciplines/level-design/SKILL.md", "### 1. Measure the real jump")
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "project.godot").write_text(
                "config_version=5\n[input]\n" + "".join(
                    f'{name}={{\n"deadzone": 0.2,\n"events": []\n}}\n' for name in ("move_right", "jump")),
                encoding="utf-8")
            (project / "measure.gd").write_text(script, encoding="utf-8")
            (project / "player.tscn").write_text(
                '[gd_scene format=3]\n[ext_resource type="Script" path="res://player.gd" id="1"]\n'
                '[sub_resource type="RectangleShape2D" id="1"]\nsize = Vector2(24, 40)\n'
                '[node name="Player" type="CharacterBody2D"]\nscript = ExtResource("1")\n'
                '[node name="Shape" type="CollisionShape2D" parent="."]\nshape = SubResource("1")\n',
                encoding="utf-8")
            for jump, code, expected in [
                ("Input.is_action_pressed", 0, "JUMP apex=93.6 distance=212.0 airtime=0.883s"),
                ("Input.is_action_just_pressed", 0, "JUMP apex=93.6 distance=212.0 airtime=0.883s"),
                ("not InputMap.has_action", 1, "JUMP apex=0.0 distance=0.0"),    # never jumps
            ]:
                (project / "player.gd").write_text(textwrap.dedent(f"""
                    extends CharacterBody2D
                    func _physics_process(delta):
                        if not is_on_floor():
                            velocity.y += 980.0 * delta
                        elif {jump}("jump"):
                            velocity.y = -420.0
                        velocity.x = Input.get_action_strength("move_right") * 240.0
                        move_and_slide()
                """), encoding="utf-8")
                result = subprocess.run(
                    [ENGINE, "--headless", "--path", directory, "--fixed-fps", "60", "--script", "res://measure.gd"],
                    capture_output=True, text=True, timeout=30)
                log = result.stdout + result.stderr
                self.assertEqual(result.returncode, code, log)
                self.assertIn(expected, log)
                self.assertNotIn("ERROR:", log)

    def test_camera_look_ahead_eases_through_a_turn(self):
        source = snippet("skills/disciplines/camera-systems/SKILL.md", "### 3. Deadzone")
        self.run_godot({"camera.gd": "extends Node\nvar target: CharacterBody2D\nvar _focus := Vector2.ZERO\nvar _lead := Vector2.ZERO\n"
                        "var deadzone_half_extents := Vector2(48, 32)\nvar look_ahead_dist := 80.0\n"
                        "var lead_rate := 10.0\n" + source}, """
            var camera = load("res://camera.gd").new()
            camera.target = CharacterBody2D.new()
            camera.target.velocity = Vector2(300, 0)
            for i in 120:
                camera._camera_target(1.0 / 60.0)
            assert(absf(camera._lead.x - 80.0) < 0.1)
            var x = camera._camera_target(1.0 / 60.0).x
            camera.target.velocity.x = -300
            for i in 120:
                var next = camera._camera_target(1.0 / 60.0).x
                assert(next <= x and x - next < 80.0 * 0.5)
                x = next
            assert(absf(camera._lead.x + 80.0) < 0.1)
            camera.target.free()
            camera.free()
        """)

    def test_flash_shader_compiles(self):
        source = snippet("skills/disciplines/game-feel/references/feedback-recipes.md", "- **Flash:**", "glsl")
        source = textwrap.dedent(source)
        body = """
            var sprite = Sprite2D.new()
            sprite.material = ShaderMaterial.new()
            sprite.material.shader = load("res://flash.gdshader")
            root.add_child(sprite)
            sprite.set_instance_shader_parameter("flash", 1.0)
            assert(sprite.get_instance_shader_parameter("flash") == 1.0)
            sprite.free()
        """
        self.run_godot({"flash.gdshader": source}, body)
        # The headless renderer still compiles shader code, so a mistake would have failed above.
        with self.assertRaisesRegex(GodotDiagnosticError, "Shader compilation failed"):
            self.run_godot({"flash.gdshader": source.replace("vec3(1.0)", "white")}, body)

    def test_deadzone_zero_and_radial_response(self):
        source = snippet("skills/disciplines/input-systems/SKILL.md", "### 2. Analog deadzone")
        self.run_godot({"input.gd": "extends Node\n" + source}, """
            var input = load("res://input.gd").new()
            assert(input.apply_deadzone(Vector2.ZERO, 0.0) == Vector2.ZERO)
            assert(input.apply_deadzone(Vector2(0.2, 0), 0.2).is_zero_approx())
            assert(input.apply_deadzone(Vector2(0.1, 0), 0.2) == Vector2.ZERO)
            assert(input.apply_deadzone(Vector2(0.6, 0), 0.2).is_equal_approx(Vector2(0.5, 0)))
            assert(input.apply_deadzone(Vector2(0.6, 0), 0.2, 2.0).is_equal_approx(Vector2(0.25, 0)))
            var diagonal = input.apply_deadzone(Vector2.ONE)
            assert(diagonal.is_equal_approx(Vector2.ONE.normalized()))
            input.free()
        """)

    def test_deadzone_invalid_settings_report_errors_and_stop_movement(self):
        source = snippet("skills/disciplines/input-systems/SKILL.md", "### 2. Analog deadzone")
        # The harness still rejects ERROR output after every result and the completion marker.
        with self.assertRaisesRegex(GodotDiagnosticError, "apply_deadzone requires"):
            self.run_godot({"input.gd": "extends Node\n" + source}, """
                var input = load("res://input.gd").new()
                for settings in [[1.0, 1.0], [-0.1, 1.0], [1.1, 1.0], [0.2, 0.0], [0.2, -1.0]]:
                    var value = input.apply_deadzone(Vector2.RIGHT, settings[0], settings[1])
                    assert(value.is_finite() and value == Vector2.ZERO)
                input.free()
            """)

    def test_sidechain_duck_lowers_the_music_by_about_12_db(self):
        # Godot's compressor cuts about twice what its ratio suggests. If that changes, so must the skill.
        source = snippet("skills/disciplines/audio-design/SKILL.md", "### 2. Ducking")
        self.run_godot({"duck.gd": "extends Node\n" + source}, """
            for bus in ["Music", "Voice", "MusicDuck"]:
                AudioServer.add_bus()
                AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
            var duck = load("res://duck.gd").new()
            root.add_child(duck)
            var capture = AudioEffectCapture.new()
            capture.buffer_length = 2.0
            AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), capture)
            var tone = func(bus, period, peak_db):
                var wav = AudioStreamWAV.new()
                wav.format = AudioStreamWAV.FORMAT_16_BITS
                wav.mix_rate = int(AudioServer.get_mix_rate())
                wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
                wav.loop_end = period
                var data = PackedByteArray()
                data.resize(period * 2)
                for i in period:
                    data.encode_s16(i * 2, int(db_to_linear(peak_db) * sin(TAU * i / period) * 32767))
                wav.data = data
                var player = AudioStreamPlayer.new()
                player.stream = wav
                player.bus = bus
                root.add_child(player)
                player.play()
                return player
            var level = func():
                # Count mixed frames, not seconds, so a slow machine only takes longer.
                for wait in [32768, 8192]:
                    capture.clear_buffer()
                    while capture.get_frames_available() < wait:
                        await process_frame
                var peak = 0.0
                for frame in capture.get_buffer(8192):
                    peak = maxf(peak, absf(frame.x))
                return linear_to_db(peak)
            var players = [tone.call("Music", 50, -20.0)]
            var before = await level.call()
            players.append(tone.call("Voice", 100, -12.0))
            var dip = before - await level.call()
            assert(dip > 11.0 and dip < 13.5, "dip was %.1f dB" % dip)
            for player in players:
                player.stop()
                player.queue_free()
            duck.free()
            await create_timer(0.1).timeout
        """, timeout=40)

    def test_audio_preroll_first_beat_and_strict_next_boundary(self):
        source = snippet("skills/disciplines/audio-design/SKILL.md", "### 4. Beat-synced events")
        self.run_godot({
            "audio.gd": "extends Node\n" + source,
            # Override the clock, not the published quantization functions.
            "clock.gd": 'extends "res://audio.gd"\nvar time = 0.0\n'
                        'func song_time() -> float:\n    return time\n',
        }, """
            var audio = load("res://clock.gd").new()
            for sample in [[-0.1, 0.1, -1], [-0.6, 0.6, -2], [0.0, 0.5, 0],
                    [0.1, 0.4, 0], [0.5, 0.5, 1], [0.75, 0.25, 1]]:
                audio.time = sample[0]
                assert(is_equal_approx(audio.time_until_next_beat(), sample[1]))
                assert(audio.current_beat() == sample[2])
            audio.free()
        """)

    def test_multiplayer_patterns_keep_server_state_on_the_server(self):
        """Two headless peers built from Patterns 1, 3, 4 and 5, started as in the skill's step 8."""
        path = "skills/godot/godot-multiplayer/SKILL.md"
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        net = snippet(path, "### 1. Host or join")
        self.assertIn("const PORT := 7000", net)
        net = net.replace("const PORT := 7000", f"const PORT := {port}")
        avatar = snippet(path, "### 3. Per-node authority")
        # Pattern 4's _enter_tree() replaces Pattern 3's.
        avatar = (avatar.split("func _enter_tree", 1)[0] + snippet(path, "### 4. MultiplayerSynchronizer")
                  + "\nfunc _physics_process" + avatar.split("func _physics_process", 1)[1])
        actions = "".join(f'{name}={{\n"deadzone": 0.2,\n"events": []\n}}\n' for name in ("left", "right", "up", "down"))
        files = {
            "project.godot": 'config_version=5\n[application]\nconfig/name="Multiplayer"\n'
                             'run/main_scene="res://main.tscn"\nrun/flush_stdout_on_print=true\n'
                             f"[input]\n{actions}",
            "net.gd": "extends Node\n\n" + net + "\n" + snippet(path, "### 5. Host or join from the command line"),
            "player.gd": avatar,
            "player.tscn": '[gd_scene load_steps=2 format=3]\n'
                           '[ext_resource type="Script" path="res://player.gd" id="1"]\n'
                           '[node name="Player" type="CharacterBody2D"]\nscript = ExtResource("1")\n'
                           '[node name="OwnerSync" type="MultiplayerSynchronizer" parent="."]\n'
                           '[node name="ServerSync" type="MultiplayerSynchronizer" parent="."]\n',
            "main.tscn": '[gd_scene load_steps=2 format=3]\n'
                         '[ext_resource type="Script" path="res://main.gd" id="1"]\n'
                         '[node name="Main" type="Node"]\nscript = ExtResource("1")\n'
                         '[node name="Players" type="Node" parent="."]\n'
                         '[node name="MultiplayerSpawner" type="MultiplayerSpawner" parent="."]\n'
                         '_spawnable_scenes = PackedStringArray("res://player.tscn")\n'
                         'spawn_path = NodePath("../Players")\n',
            # The server damages the client's avatar; the client moves it and then writes 999.
            "main.gd": textwrap.dedent("""\
                extends "res://net.gd"

                var _cheated := false

                func _ready() -> void:
                    super()
                    get_tree().create_timer(20.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))
                    if multiplayer.is_server():
                        multiplayer.peer_connected.connect(_on_peer)
                        _spawn(1)
                        print("HOSTING")
                    else:
                        multiplayer.server_disconnected.connect(get_tree().quit)

                func _spawn(id: int) -> void:
                    var avatar = preload("res://player.tscn").instantiate()
                    avatar.name = str(id)
                    $Players.add_child(avatar, true)

                func _on_peer(id: int) -> void:
                    _spawn(id)
                    await get_tree().create_timer(1.0).timeout
                    var avatar = $Players.get_node(str(id))
                    avatar.health -= 1
                    avatar.score += 5
                    await get_tree().create_timer(3.0).timeout
                    print("SERVER_FINAL health=%d score=%d moved=%s"
                        % [avatar.health, avatar.score, avatar.position.x > 0])
                    get_tree().quit()

                func _process(_delta: float) -> void:
                    # Checked first: is_server() errors once the server has gone.
                    if _cheated or multiplayer.multiplayer_peer.get_connection_status() != MultiplayerPeer.CONNECTION_CONNECTED:
                        return
                    if multiplayer.is_server():
                        return
                    var avatar = $Players.get_node_or_null(str(multiplayer.get_unique_id()))
                    if avatar == null:
                        return
                    Input.action_press("right")
                    if avatar.health == 99:
                        print("CLIENT_SAW health=%d score=%d" % [avatar.health, avatar.score])
                        avatar.health = 999
                        avatar.score = 999
                        _cheated = true
            """),
        }
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for name, source in files.items():
                (project / name).write_text(source, encoding="utf-8")
            server_log = project / "server.log"
            with server_log.open("w", encoding="utf-8") as out:
                server = subprocess.Popen([ENGINE, "--headless", "--path", directory, "--", "--host"],
                                          stdout=out, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 20
                while "HOSTING" not in server_log.read_text(encoding="utf-8", errors="replace"):
                    if server.poll() is not None or time.monotonic() > deadline:
                        self.fail("server did not start:\n" + server_log.read_text(errors="replace"))
                    time.sleep(0.1)
                client = subprocess.run([ENGINE, "--headless", "--path", directory, "--", "--join", "127.0.0.1"],
                                        capture_output=True, encoding="utf-8", errors="replace", timeout=40)
                server.wait(timeout=20)
            finally:
                if server.poll() is None:
                    server.kill()
                    server.wait()
            server_out = server_log.read_text(encoding="utf-8", errors="replace")
        client_out = client.stdout + client.stderr
        logs = f"--- server\n{server_out}\n--- client\n{client_out}"
        self.assertEqual((server.returncode, client.returncode), (0, 0), logs)
        self.assertNotRegex(server_out + client_out, r"(?im)^\s*(?:SCRIPT ERROR:|ERROR:|Parse Error:)", logs)
        self.assertIn("peer_connected", server_out, logs)
        self.assertIn("connected_to_server", client_out, logs)
        self.assertIn("CLIENT_SAW health=99 score=5", client_out, logs)  # server state reaches the client
        # The client's own writes stay local; its movement still reaches the server.
        self.assertIn("SERVER_FINAL health=99 score=5 moved=true", server_out, logs)

    def test_save_state_survives_the_file_with_its_full_seed(self):
        skill = "skills/disciplines/save-systems/SKILL.md"
        state = snippet(skill, "### 1. State as plain data")
        files = {
            "state.gd": "extends RefCounted\nconst SAVE_VERSION := 3\nvar player\nvar world\n" + state,
            "save.gd": "extends RefCounted\n" + snippet(skill, "### 2. Atomic, crash-safe write"),
            "inventory.gd": """extends RefCounted
var items := []
func to_array(): return items.duplicate()
func from_array(value): items = value
""",
            "player.gd": """extends RefCounted
var hp := 100
var position := Vector2.ZERO
var inventory = preload("res://inventory.gd").new()
""",
            "world.gd": "extends RefCounted\nvar flags := {}\nvar seed := 0\n",
        }
        self.run_godot(files, """
            var saver = load("res://save.gd").new()
            var path := "user://seed_test_%d.json" % OS.get_process_id()
            var failed := []
            for world_seed in [42, -7, 9007199254740993, 9223372036854775807]:
                var games := []
                for _i in 2:
                    var game = load("res://state.gd").new()
                    game.player = load("res://player.gd").new()
                    game.world = load("res://world.gd").new()
                    games.append(game)
                var before = games[0]
                var after = games[1]
                before.player.hp = 7
                before.player.position = Vector2(1.5, -2.0)
                before.player.inventory.items = ["key"]
                before.world.flags = {"met_guard": true}
                before.world.seed = world_seed
                if saver.save_atomic(path, before.capture_state()) != OK:
                    failed.append("save")
                after.apply_state(saver.load_save(path))
                if after.world.seed != world_seed:
                    failed.append("seed %d loaded as %d" % [world_seed, after.world.seed])
                if after.capture_state() != before.capture_state():
                    failed.append("state for seed %d" % world_seed)
            for file in [path, path + ".bak"]:
                DirAccess.remove_absolute(ProjectSettings.globalize_path(file))
            if not failed.is_empty():
                push_error("Not restored: %s" % [failed])
                quit(1)
                return
        """)

    def test_harness_requires_completion_marker(self):
        with self.assertRaisesRegex(AssertionError, "GODOT_EXAMPLES_COMPLETE"):
            self.run_godot({}, "quit(0)", complete=False)

    def test_harness_bounds_a_stalled_script(self):
        with self.assertRaisesRegex(AssertionError, "timed out"):
            self.run_godot({}, "while true:\n    pass", timeout=0.5)


@unittest.skipUnless(os.environ.get("GODOT_MONO_BIN"), "Set GODOT_MONO_BIN to the Godot 4.8 .NET editor")
class GodotDotnetExamplesTests(unittest.TestCase):
    def test_build_and_reenter_tree(self):
        """Use the editor's bundled NuGet feed, even with an empty local cache."""
        from xml.sax.saxutils import quoteattr

        editor = Path(os.environ["GODOT_MONO_BIN"]).resolve()
        feed = editor.parent / "GodotSharp/Tools/nupkgs"
        self.assertTrue((feed / "Godot.NET.Sdk.4.8.0.nupkg").is_file(), feed)
        skill = "skills/godot/godot-csharp/SKILL.md"
        files = {
            "Probe.csproj": """<Project Sdk="Godot.NET.Sdk/4.8.0">
              <PropertyGroup>
                <TargetFramework>net10.0</TargetFramework>
                <EnableDynamicLoading>true</EnableDynamicLoading>
              </PropertyGroup>
            </Project>""",
            "NuGet.Config": f"""<configuration><packageSources><clear/>
              <add key="editor" value={quoteattr(str(feed))}/>
            </packageSources></configuration>""",
            "project.godot": ('config_version=5\n[application]\nconfig/name="Probe"\n'
                              'run/main_scene="res://main.tscn"\n[dotnet]\nproject/assembly_name="Probe"\n'),
            "main.tscn": """[gd_scene load_steps=2 format=3]
                [ext_resource type="Script" path="res://Probe.cs" id="1"]
                [node name="Probe" type="Node"]
                script = ExtResource("1")
            """,
            "spark.tscn": '[gd_scene format=3]\n[node name="Spark" type="Node2D"]\n',
            "Player.cs": snippet(skill, "### 1.", "csharp"),
            "Health.cs": snippet(skill, "### 2.", "csharp"),
            "Spawner.cs": snippet(skill, "### 3.", "csharp"),
            "Probe.cs": """using Godot;

                public partial class Probe : Node
                {
                    public override void _Ready()
                    {
                        var hp = new Health();
                        AddChild(hp);
                        hp.TakeDamage(5);
                        RemoveChild(hp);
                        hp.TakeDamage(5);
                        AddChild(hp);
                        hp.TakeDamage(5);

                        var spawner = new Spawner { Position = new Vector2(32, 16) };
                        AddChild(spawner);
                        spawner.Spawn(new Vector2(72, 90));
                        GD.Print("SPARK ", spawner.GetChild<Node2D>(0).GlobalPosition);
                        GetTree().Quit();
                    }
                }""",
        }
        with tempfile.TemporaryDirectory() as directory:
            for name, content in files.items():
                (Path(directory) / name).write_text(content, encoding="utf-8")
            env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
                       NUGET_PACKAGES=str(Path(directory) / ".packages"))
            for command in (["dotnet", "build", "Probe.csproj", "--disable-build-servers"],
                            [editor, "--headless", "--path", ".", "--quit-after", "60"]):
                completed = subprocess.run(command, cwd=directory, capture_output=True, env=env,
                                           encoding="utf-8", errors="replace", timeout=90)
                log = completed.stdout + completed.stderr
                self.assertEqual(completed.returncode, 0, log)
                self.assertNotRegex(log, r"(?im)^\s*(?:SCRIPT ERROR:|ERROR:|Unhandled exception)", log)
            self.assertEqual(re.findall(r"HP \d+/100", log), ["HP 95/100", "HP 85/100"], log)
            self.assertIn("SPARK (72, 90)", log)


if __name__ == "__main__":
    unittest.main()
