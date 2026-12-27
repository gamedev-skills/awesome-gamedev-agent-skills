"""Check online-state invariants in a disposable local SQLite database."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest


class State:
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE profile (player TEXT PRIMARY KEY, name TEXT,
                                      revision INTEGER, coins INTEGER);
                CREATE TABLE grant_log (player TEXT, day TEXT, PRIMARY KEY (player, day));
                CREATE TABLE receipt (player TEXT, request TEXT, day TEXT, amount INTEGER,
                                      PRIMARY KEY (player, request));
                CREATE TABLE run (player TEXT, id TEXT, score INTEGER, PRIMARY KEY (player, id));
                CREATE TABLE board (player TEXT PRIMARY KEY, best INTEGER);
                INSERT INTO profile VALUES ('p', 'initial', 0, 0);
                INSERT INTO run VALUES ('p', 'high', 80), ('p', 'low', 20), ('q', 'foreign', 90);
            """)

    def connect(self):
        return sqlite3.connect(self.path, isolation_level=None, timeout=5)

    def claim(self, player, request, accepted_at):
        # accepted_at is captured by the server, never supplied by a client.
        day = accepted_at.astimezone(timezone.utc).date().isoformat()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT day, amount FROM receipt WHERE player=? AND request=?",
                (player, request),
            ).fetchone()
            if prior is not None:
                return prior
            inserted = db.execute(
                "INSERT INTO grant_log VALUES (?, ?) ON CONFLICT DO NOTHING", (player, day)
            ).rowcount
            amount = 10 if inserted else 0
            if amount:
                if db.execute("UPDATE profile SET coins=coins+? WHERE player=?",
                              (amount, player)).rowcount != 1:
                    raise ValueError("unknown player")
            db.execute("INSERT INTO receipt VALUES (?, ?, ?, ?)", (player, request, day, amount))
            return day, amount

    def save(self, player, revision, name):
        with closing(self.connect()) as db:
            return db.execute(
                "UPDATE profile SET name=?, revision=revision+1 WHERE player=? AND revision=?",
                (name, player, revision),
            ).rowcount == 1

    def submit_score(self, player, run_id, claimed):
        if type(claimed) is not int or not 0 <= claimed <= 100:
            raise ValueError("invalid score")
        with closing(self.connect()) as db:
            # The run table is written only by trusted game logic.
            run = db.execute("SELECT score FROM run WHERE player=? AND id=?", (player, run_id)).fetchone()
            if run != (claimed,):
                raise ValueError("unverified run or score")
            db.execute(
                "INSERT INTO board VALUES (?, ?) ON CONFLICT(player) DO UPDATE "
                "SET best=max(best, excluded.best)", (player, run[0])
            )


def simultaneous(first, second):
    barrier = Barrier(2)

    def attempt(operation):
        barrier.wait(timeout=5)
        return operation()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(attempt, op) for op in (first, second)]
        return [future.result(timeout=10) for future in futures]


BEFORE = datetime(2026, 1, 1, 23, 59, 59, tzinfo=timezone.utc)
AFTER = datetime(2026, 1, 2, tzinfo=timezone.utc)


class OnlineStateTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.state = State(Path(directory.name) / "state.db")

    def rows(self, sql):
        with closing(self.state.connect()) as db:
            return db.execute(sql).fetchall()

    def test_daily_reward(self):
        # Two devices submit different request IDs for the same player and period.
        ids = ("device-a-1", "device-b-1")
        results = simultaneous(*(lambda key=key: self.state.claim("p", key, BEFORE) for key in ids))
        self.assertEqual(sorted(results), [("2026-01-01", 0), ("2026-01-01", 10)])
        self.assertEqual(self.rows("SELECT coins FROM profile"), [(10,)])
        for key, receipt in zip(ids, results):
            self.assertEqual(self.state.claim("p", key, AFTER), receipt)
        self.assertEqual(self.state.claim("p", "new-day", AFTER), ("2026-01-02", 10))
        self.assertEqual(self.rows("SELECT day FROM grant_log ORDER BY day"),
                         [("2026-01-01",), ("2026-01-02",)])
        self.assertEqual(self.rows("SELECT coins FROM profile"), [(20,)])
        # A different player's claim received before reset can be processed later.
        with closing(self.state.connect()) as db:
            db.execute("INSERT INTO profile VALUES ('q', 'other', 0, 0)")
        self.assertEqual(self.state.claim("q", ids[0], BEFORE), ("2026-01-01", 10))
        self.assertEqual(self.rows("SELECT player, coins FROM profile ORDER BY player"),
                         [("p", 20), ("q", 10)])

    def test_failed_grant_rolls_back(self):
        with closing(self.state.connect()) as db:
            db.execute("CREATE TRIGGER fail_balance BEFORE UPDATE OF coins ON profile "
                       "BEGIN SELECT RAISE(ABORT, 'test failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.state.claim("p", "retry", BEFORE)
        self.assertEqual(self.rows("SELECT * FROM grant_log"), [])
        self.assertEqual(self.rows("SELECT * FROM receipt"), [])
        self.assertEqual(self.rows("SELECT coins FROM profile"), [(0,)])
        with closing(self.state.connect()) as db:
            db.execute("DROP TRIGGER fail_balance")
        self.assertEqual(self.state.claim("p", "retry", BEFORE), ("2026-01-01", 10))
        self.assertEqual(self.rows("SELECT coins FROM profile"), [(10,)])

    def test_concurrent_profile_saves(self):
        self.state.claim("p", "reward", BEFORE)
        names = ("device-a", "device-b")
        outcomes = simultaneous(*(lambda name=name: self.state.save("p", 0, name) for name in names))
        self.assertEqual(outcomes.count(True), 1)
        winner = names[outcomes.index(True)]
        self.assertFalse(self.state.save("p", 0, "stale"))
        self.assertEqual(self.rows("SELECT name, revision, coins FROM profile"), [(winner, 1, 10)])

    def test_leaderboard(self):
        for run_id, score in (("high", -1), ("high", 101), ("high", True), ("high", 80.0),
                              ("high", 99), ("foreign", 90), ("missing", 80)):
            with self.assertRaises(ValueError):
                self.state.submit_score("p", run_id, score)
        self.assertEqual(self.rows("SELECT * FROM board"), [])
        for run_id, score in (("high", 80), ("high", 80), ("low", 20)):
            self.state.submit_score("p", run_id, score)
        self.assertEqual(self.rows("SELECT player, best FROM board"), [("p", 80)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
