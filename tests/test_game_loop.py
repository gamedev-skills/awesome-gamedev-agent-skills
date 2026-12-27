"""End-to-end checks for a portable journal, run without importing game code."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills/workflows/game-loop"
CHECKS = ["--play", "Reached the dock", "--replay", "Two clean starts",
          "--presentation", "Inspected phone HUD", "--challenge", "Night route",
          "--health", "No console errors"]


class GameLoopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.script = self.root / "game_loop.py"
        shutil.copyfile(SKILL / "scripts/game_loop.py", self.script)
        self.journal = self.root / "test run"

    def run_tool(self, action, *args, code=0, cwd=None):
        journal = [self.journal] if self.journal else []
        result = subprocess.run([sys.executable, self.script, action, *journal, *args],
                                cwd=cwd or self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout) if code == 0 else result.stderr

    def start(self, *args, **kwargs):
        return self.run_tool("start", "--brief", "Deliver the mail", "--evidence", "Opened dock",
                             *args, **kwargs)

    def record(self, action, *args, **kwargs):
        return self.run_tool(action, "--change", "Shift HUD", "--evidence", "Replayed route",
                             "--next", "First tap", *args, **kwargs)

    def test_resume_after_kept_and_discarded_builds_and_finish(self):
        self.assertEqual(self.start()["remaining"], 8)
        self.record("keep")
        self.record("discard")
        latest = self.record("discard")
        self.assertEqual(self.run_tool("status"), latest)
        self.assertEqual(latest["phase"], "rethink")
        self.assertEqual(latest["best_pass"], 1)
        self.assertEqual(latest["last_decision"], "discard")
        self.assertEqual(latest["last_change"], "Shift HUD")
        self.assertEqual(latest["last_evidence"], "Replayed route")
        self.assertEqual(latest["next"], "First tap")
        self.assertEqual(latest["remaining"], 5)
        self.assertEqual(self.record("keep")["phase"], "improve")
        self.run_tool("finish", *CHECKS[:-2], code=2)
        closed = self.run_tool("finish", *CHECKS)
        self.assertEqual(closed["phase"], "finished")
        self.assertEqual(closed["verification"]["play"], "Reached the dock")
        self.assertEqual(closed["verification"]["health"], "No console errors")
        self.assertIsNone(closed["next"])
        self.record("keep", code=2)
        self.run_tool("finish", *CHECKS, code=2)
        self.assertEqual(self.run_tool("status"), closed)

    def test_all_effort_presets(self):
        for name, cap in [("quick", 3), ("arcade", 8), ("overdrive", 16), ("insane", 32), ("ultra", None)]:
            with self.subTest(name=name):
                self.journal = self.root / name
                state = self.start("--effort", name)
                self.assertEqual(state["remaining"], cap)
                self.assertEqual(state["phase"], "improve")

    def test_explicit_limit_wins_and_discard_counts(self):
        self.start("--passes", "1", "--effort", "ultra")
        result = self.record("discard")
        self.assertEqual(result["phase"], "review")
        self.assertEqual(result["best_pass"], 0)
        self.record("keep", code=2)
        self.assertEqual(self.run_tool("finish", *CHECKS)["phase"], "finished")

    def test_deadline_survives_a_new_process_and_allows_final_review(self):
        initial = self.start("--effort", "ultra", "--hours", "48")
        self.assertEqual(initial["until"], self.run_tool("status")["until"])
        first = self.journal / "000000.json"
        event = json.loads(first.read_text())
        event["until"] = "2000-01-01T00:00:00+00:00"
        first.write_text(json.dumps(event))
        self.assertEqual(self.run_tool("status")["phase"], "review")
        self.record("keep", code=2)
        self.run_tool("finish", *CHECKS)

    def test_invalid_start_leaves_no_journal(self):
        for args in [("--passes", "-2"), ("--hours", "nan"), ("--hours", "0"),
                     ("--effort", "extreme"), ("--brief", " "), ("--snapshot",)]:
            self.start(*args, code=2)
            self.assertFalse(self.journal.exists())
            self.assertFalse((self.root / ".game-loop").exists())

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_new_chat_in_the_game_folder_finds_a_journal_kept_elsewhere(self):
        game = self.root / "ice game"
        game.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=game, check=True)
        self.journal = self.root / "scratch" / "ice-01"
        self.journal.parent.mkdir()
        (game / "index.html").write_bytes(b"day one")
        day_one = self.start("--effort", "overdrive", "--artifact", "index.html", cwd=game)
        self.record("keep", "--artifact", "index.html", cwd=game)
        pointer = game / ".game-loop" / "journal"
        self.assertEqual(Path(pointer.read_text(encoding="utf-8").strip()), self.journal.resolve())
        self.assertEqual(Path(day_one["journal"]), self.journal.resolve())
        # The pointer holds a local path, so it must never reach a commit.
        listed = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                                cwd=game, capture_output=True, text=True, check=True).stdout
        self.assertEqual(listed.split(), ["??", "index.html"])

        saved, self.journal = self.journal, None
        resumed = self.run_tool("status", "--artifact", "index.html", cwd=game)
        self.assertEqual((resumed["effort"], resumed["passes"], resumed["remaining"]), ("overdrive", 1, 15))
        self.assertEqual(Path(resumed["journal"]), saved.resolve())
        elsewhere = self.root / "other game"
        elsewhere.mkdir()
        self.assertIn("pass the journal path", self.run_tool("status", cwd=elsewhere, code=2))
        pointer.write_text("relative/run\n", encoding="utf-8")
        self.run_tool("status", cwd=game, code=2)

        # A new journal after the cap becomes the one a new chat resumes.
        self.journal = self.root / "scratch" / "ice-02"
        self.start("--passes", "2", "--artifact", "index.html", cwd=game)
        self.journal = None
        self.assertEqual(self.run_tool("status", cwd=game)["remaining"], 2)

    def test_compare_earlier_snapshots_after_delivery_without_a_budget_change(self):
        game = self.root / "build.html"
        game.write_bytes(b"first")
        self.start("--snapshot", "--artifact", game, "--effort", "ultra")
        game.write_bytes(b"second")
        self.record("keep", "--artifact", game)
        self.record("discard", "--artifact", game)
        game.write_bytes(b"current")
        self.record("keep", "--artifact", game)
        closed = self.run_tool("finish", "--artifact", game, *CHECKS)
        self.assertNotIn("history", closed)
        state = self.run_tool("status", "--history")
        self.assertEqual([e["decision"] for e in state["history"]], ["start", "keep", "discard", "keep"])
        for i, contents in [(0, b"first"), (1, b"second"), (3, b"current")]:
            dest = self.root / f"compare-{i}.html"
            result = self.run_tool("export", "--pass", str(i), "--out", dest)
            self.assertEqual(result["exported_pass"], i)
            self.assertEqual(result["exported_sha256"], hashlib.sha256(contents).hexdigest())
            self.assertEqual(dest.read_bytes(), contents)
        for i in [-1, 2, 4, 5]:
            dest = self.root / f"invalid-{i}.html"
            self.run_tool("export", "--pass", str(i), "--out", dest, code=2)
            self.assertFalse(dest.exists())
        self.assertEqual(self.run_tool("status"), closed)
        self.assertEqual(game.read_bytes(), b"current")

    def test_snapshot_export_recovers_best_without_overwriting_newer_work(self):
        game = self.root / "game.html"
        recovered = self.root / "recovered game.html"
        game.write_bytes(b"baseline")
        first = self.start("--snapshot", "--artifact", game, "--passes", "2")
        self.assertEqual(Path(first["best_snapshot"]).read_bytes(), b"baseline")
        game.write_bytes(b"improved")
        self.record("keep", code=2)
        saved = self.record("keep", "--artifact", game)
        self.assertEqual(saved, self.run_tool("status", "--artifact", game))
        game.write_bytes(b"newer work from a collaborator")
        self.run_tool("status", "--artifact", game, code=2)
        self.run_tool("export", "--out", game, code=2)
        self.run_tool("export", "--out", self.journal / "more.json", code=2)
        self.assertEqual(game.read_bytes(), b"newer work from a collaborator")
        self.assertEqual(Path(first["best_snapshot"]).read_bytes(), b"baseline")
        result = self.run_tool("export", "--out", recovered)
        self.assertEqual(Path(result["exported"]), recovered.resolve())
        self.assertEqual(recovered.read_bytes(), b"improved")
        self.assertEqual(self.run_tool("status"), saved)  # export is read-only on the journal
        self.record("discard", "--artifact", game, code=2)
        last = self.record("discard", "--artifact", recovered)
        self.assertEqual(last["phase"], "review")
        self.assertEqual(last["best_snapshot"], saved["best_snapshot"])
        self.assertEqual(last["best_pass"], 1)
        self.run_tool("finish", *CHECKS, "--artifact", recovered)
        retry = self.root / "after finish.html"
        self.assertEqual(self.run_tool("export", "--out", retry)["phase"], "finished")
        self.assertEqual(retry.read_bytes(), b"improved")

    def test_snapshots_are_optional_and_never_follow_a_path_from_notes(self):
        game = self.root / "game.html"
        game.write_bytes(b"playable")
        start = self.start("--artifact", game)
        self.assertNotIn("best_snapshot", start)
        self.assertFalse(list(self.journal.glob("*.snapshot")))
        self.run_tool("export", "--out", self.root / "copy.html", code=2)
        self.journal = self.root / "snapshot run"
        start = self.start("--snapshot", "--artifact", game)
        self.record("keep", "--artifact", game)
        self.assertEqual(len(list(self.journal.glob("*.snapshot"))), 1)
        first = self.journal / "000000.json"
        event = json.loads(first.read_text(encoding="utf-8"))
        # A path from the notes cannot redirect an export to an unrelated file.
        other = self.root / "other.txt"
        other.write_bytes(b"unrelated")
        event.update(artifact=str(other), best_snapshot=str(other))
        first.write_text(json.dumps(event), encoding="utf-8")
        copy = self.root / "verified.html"
        self.run_tool("export", "--out", copy)
        self.assertEqual(copy.read_bytes(), b"playable")
        snapshot = Path(start["best_snapshot"])
        snapshot.write_bytes(b"damaged")
        self.run_tool("status", code=2)
        self.run_tool("export", "--out", self.root / "bad.html", code=2)
        self.assertFalse((self.root / "bad.html").exists())
        self.run_tool("finish", *CHECKS, "--artifact", game, code=2)
        self.assertEqual(snapshot.read_bytes(), b"damaged")

    def test_never_replace_an_existing_folder_or_silently_skip_damage(self):
        self.start()
        first = self.journal / "000000.json"
        before = first.read_bytes()
        self.start(code=2)
        self.assertEqual(first.read_bytes(), before)
        self.record("keep")
        step = self.journal / "000001.json"
        step.rename(self.journal / "000002.json")
        self.run_tool("status", code=2)
        step.write_text("not complete")
        self.record("discard", code=2)
        self.assertEqual(step.read_text(), "not complete")
        self.assertEqual(first.read_bytes(), before)

    def test_resume_checks_retained_artifact_without_restoring_or_overwriting_edits(self):
        game = self.root / "playable game.zip"
        game.write_bytes(b"version one")
        state = self.start("--artifact", game)
        for action in ("discard", "keep"):
            self.assertIn("--artifact", self.record(action, code=2))
        self.assertIn("--artifact", self.run_tool("finish", *CHECKS, code=2))
        self.assertEqual(state["best_sha256"], hashlib.sha256(game.read_bytes()).hexdigest())
        self.assertEqual(self.run_tool("status", "--artifact", game), state)
        game.write_bytes(b"new edit")
        self.run_tool("status", "--artifact", game, code=2)
        self.record("discard", "--artifact", game, code=2)
        self.run_tool("finish", *CHECKS, "--artifact", game, code=2)
        self.assertEqual(game.read_bytes(), b"new edit")
        self.assertEqual(self.run_tool("status"), state)
        updated = self.record("keep", "--artifact", game)
        self.assertNotEqual(updated["best_sha256"], state["best_sha256"])
        self.run_tool("finish", *CHECKS, "--artifact", game)

    def test_first_fingerprint_on_restored_build_is_still_enforced(self):
        self.start()
        game = self.root / "recovered game.html"
        game.write_bytes(b"restored build")
        state = self.record("discard", "--artifact", game)
        self.assertEqual(state["best_pass"], 0)
        self.assertEqual(Path(state["best_artifact"]), game.resolve())
        self.assertEqual(state, self.run_tool("status", "--artifact", game))
        self.record("keep", code=2)
        game.write_bytes(b"newer edit")
        self.run_tool("status", "--artifact", game, code=2)
        self.run_tool("finish", *CHECKS, "--artifact", game, code=2)
        self.assertEqual(self.run_tool("status"), state)

    def test_web_evidence_needs_passing_report_new_run_and_local_png(self):
        self.start()
        path = self.root / "report.json"
        report = {"schema": "web-game-playtest/1", "passed": True, "errors": [],
                  "runId": "3e41a515-8d00-4f19-9e34-48f50b28bee9", "completed": 5,
                  "captures": ["saved.png"]}
        for bad in [{"passed": False}, {"errors": ["404"]}, {"captures": ["../saved.png"]},
                    {"captures": []}, {"completed": 0}, {}]:
            path.write_text(json.dumps(report | bad))
            self.record("keep", "--web-report", path, code=2)
        self.assertEqual(self.run_tool("status")["passes"], 0)
        (self.root / "saved.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        game = self.root / "my game.html"
        game.write_bytes(b"this is the retained game")
        report["sha256"] = hashlib.sha256(game.read_bytes()).hexdigest()
        recording = self.root / "replay.webm"
        for name in ("../replay.webm", "replay.webm"):
            path.write_text(json.dumps(report | {"video": name}))
            self.record("keep", "--web-report", path, code=2)
        recording.write_bytes(b"empty")
        self.record("keep", "--web-report", path, code=2)
        recording.write_bytes(b"\x1aE\xdf\xa3")
        report["video"] = recording.name
        path.write_text(json.dumps(report))
        other = self.root / "another game.html"
        other.write_bytes(b"different")
        self.record("keep", "--web-report", path, "--artifact", other, code=2)
        saved = self.record("keep", "--web-report", path)
        self.assertEqual(Path(saved["last_report"]), path.resolve())
        self.assertEqual(Path(saved["last_video"]), recording.resolve())
        self.assertEqual(saved["best_report"], saved["last_report"])
        self.assertEqual(self.run_tool("status", "--artifact", game)["best_sha256"], report["sha256"])
        self.run_tool("finish", *CHECKS, "--web-report", path, code=2)
        self.assertEqual(self.run_tool("status")["passes"], 1)

    def test_new_report_does_not_inherit_an_unverified_path(self):
        game = self.root / "old.html"
        game.write_bytes(b"old")
        self.start("--artifact", game)
        path = self.root / "report.json"
        (self.root / "new.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        report = {"schema": "web-game-playtest/1", "passed": True, "errors": [],
                  "runId": "46c7948f-5974-491c-969f-451ea41c41dc", "completed": 3,
                  "captures": ["new.png"], "sha256": hashlib.sha256(b"new").hexdigest()}
        path.write_text(json.dumps(report), encoding="utf-8-sig")
        state = self.record("keep", "--web-report", path)
        self.assertIsNone(state["best_artifact"])
        self.assertEqual(state["best_sha256"], report["sha256"])


if __name__ == "__main__":
    unittest.main()
