# Keep progress across interruptions

Use the helper for a longer run, when comparing alternatives or when context may reset.
All commands below are relative to the installed skill folder. Use an absolute path for
`scripts/game_loop.py` when working elsewhere. Run `python scripts/game_loop.py --help`.
It needs only Python 3.10+. Use `python3` where appropriate.

## Contents

- [Start](#start)
- [Compare](#compare)
- [Check the actual file](#check-the-actual-file)
- [Recover a single-file game](#recover-a-single-file-game)
- [Resume or finish](#resume-or-finish)

## Start

Choose a new, dedicated folder in persistent local scratch space outside the game's build,
exports and source control. Keep the path in working notes. Save a copy of the last good
version of the files you change separately. By default the journal stores decisions
and optional fingerprints. A single-file game can also use [snapshots](#recover-a-single-file-game).
The parent folder must exist. Examples assume a fresh `run-01`.

```bash
python scripts/game_loop.py start run-01 --effort arcade --brief "Lantern boat, phone, watercolor. Spend light to see a shortcut. Reach the dock and replay." --evidence "Build A. Tap moves boat. Reached dock. Thumb hides channel marker at 390x844."
```

`--effort quick` allows 3 trials, `arcade` 8, `overdrive` 16, `insane` 32. Only `ultra` has
no pass cap (`remaining` is null). Use `--passes N` for a user's explicit limit.
For a time limit, subtract time already spent and add `--hours 1.5` for 90 minutes left.
The journal records an absolute UTC deadline so breaks count too. Check it before a pass.
The script cannot interrupt work, meter tokens or extend host limits.

## Compare

After **each tested change**, save your strongest build and record a decision. If the new
version is worse, first remove only your own experiment and replay the restored build.
Give a precise location for the build or backup when it could be hard to find again.

```bash
python scripts/game_loop.py keep run-01 --change "Offset the destination ring above the touch" --evidence "Build B. Ring visible during six taps in both lower corners. Dock reached." --next "Check the fork when the lantern is empty."
python scripts/game_loop.py discard run-01 --change "Brighten the whole river" --evidence "Hid the fork contrast. Restored B and replayed both routes." --next "Try a rim on the fork buoys."
python scripts/game_loop.py status run-01
```

With `web-game-playtest` you can append `--web-report PATH/report.json` to a decision,
start or finish. Use a new passing run of the **retained** build. The helper checks the
result, run ID and local PNG signatures. If the run recorded video, it checks the local
WebM signature too. It cannot judge the pixels or know whether notes are true. Keep
the report folder alongside the journal, outside the numbered entries.

## Check the actual file

For a single-file game, add `--artifact "game.html"` to `start` and each decision to save
the retained file's SHA-256 and local path. A passing offline `web-game-playtest` report
supplies the hash automatically. If you give both, the hashes must match. With `discard`, test the restored
file. With `finish`, test the same retained bytes. Once tracking a file, include
`--artifact` or an offline report in every later decision and the final check.
For a project with many files, keep the revision and changed paths in evidence. A
revision alone misses uncommitted edits. Use the project's existing backup or packaging
workflow. If delivery is a ZIP, fingerprint that exact archive, unpack a copy into a
fresh folder and play it. Keep source and the playable build where the user can find them.

```bash
python scripts/game_loop.py status run-01 --artifact "game.html"
```

A mismatch stops the check without editing either file. Inspect what changed, especially
new user work, before replaying. The hash only confirms file identity. It cannot prove a win.

## Recover a single-file game

For a long run on a small standalone game, start with `--snapshot` and name the file
with `--artifact`. Include `--artifact` on each `keep`. Each distinct retained build
takes one file's worth of space. Use a private folder. A snapshot copies the complete
file, including any embedded data. It won't capture external assets or an engine project.

```bash
python scripts/game_loop.py start run-02 --effort ultra --hours 48 --snapshot --artifact "game.html" --brief "One-file puzzle" --evidence "Solved board 1 by touch"
python scripts/game_loop.py keep run-02 --artifact "game.html" --change "Bigger stars" --evidence "Solved on a narrow screen" --next "Try the last board"
python scripts/game_loop.py status run-02 --artifact "game.html"
```

If a later experiment spoils the game, recover the last good version to a **new file**.
Compare it to the current work before using it. Test it again. Keep newer user edits.

```bash
python scripts/game_loop.py export run-02 --out "recovered.html"
python scripts/game_loop.py discard run-02 --artifact "recovered.html" --change "Tighter star spacing" --evidence "Targets overlapped. Recovered build replayed cleanly" --next "Try stronger outlines"
```

`export` checks the snapshot against its saved SHA-256 and refuses existing destinations.
It doesn't spend a pass or reopen a finished run. It verifies file identity only. Inspect
the project and trust its source before running recovered code.

To compare against the original or investigate a regression, run `status --history`
and choose pass 0 or an earlier `keep`. Rejected experiments have no saved candidate.

```bash
python scripts/game_loop.py status run-02 --history
python scripts/game_loop.py export run-02 --pass 0 --out "baseline.html"
```

Play the same board with the same inputs on both copies. Check `exported_sha256` for
the exported version. `best_sha256` still identifies the most recent retained build.

## Resume or finish

- `status` returns the brief, best pass (0 is the baseline), best evidence, next test and
  remaining attempts. `best_artifact` shows the file location if supplied for those bytes.
  `best_report` links the retained pass to its browser evidence. `last_report` and
  `last_video` refer to the latest entry if provided. `verification` contains the five
  final checks after `finish`. Keep the journal private. Inspect these paths yourself.
  A status check only hashes a file when
  you name it with `--artifact`. Never restore over newer work.
- `improve` means room to experiment. `rethink` follows two discarded approaches. Pick a
  different problem or simplify. `review` means the cap is reached. Stop experimenting,
  check the best build and hand it over. The final verification does not spend a pass.
- Only run `finish` after observing all five checks on the same delivered version. It
  closes the journal even if there were unused passes. On an incomplete or interrupted
  run leave it open, state the missing check and retain the path for resumption.

```bash
python scripts/game_loop.py finish run-01 --play "Tap steered through fork to dock." --replay "Retried twice, light refilled each time." --presentation "Buoys clear at 390x844. Mute silenced the bell." --challenge "Reached dock on seed 37 without a shortcut." --health "Build and tests passed. No console errors."
```

Exit 0 records or displays progress. Exit 2 means invalid input, invalid evidence, closed
journal or exhausted attempts. Entries use exclusive creation. For a damaged entry, preserve
the original directory, inspect the last complete entry and use a new directory only with the
remaining budget. The helper never runs a model, calls a network service or reverts edits.
