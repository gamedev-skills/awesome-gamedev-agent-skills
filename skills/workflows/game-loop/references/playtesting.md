# Play the game you made

Select the route that fits the available tools. Use the actual project's commands, assets,
controls and version. Never point tests at production saves, live purchases or real accounts.

## Build a repeatable route

Capture a short trace with a seed or save fixture, device and input timing. Test both the
real input path and deterministic game rules when possible. A simulation that directly
calls `collect()` can test scoring but cannot show that the pickup is reachable.

| Player experience | Probe | What to compare |
|---|---|---|
| Platforming | Jump early, at the edge, a beat late and while landing. Hold through landing. | Position on the first accepted frame, accidental repeats, readable landing zone |
| Puzzle or tactics | Solve a known board, make a wrong move, undo, then try another seed. | Legal choices, reversibility, reachable objective, no forced dead end without a reset |
| Exploration or 3D | Approach from both sides, enter a corner, turn, pause and resume. | Camera occlusion, control handoff, signs readable before the fork |
| Builder or simulator | Play a first purchase, spend down to zero and reload a local save. | Time without a choice, recovery without a purchase, no duplicate rewards |
| Endless or arcade | Try passive play, a risky route and an ordinary run. Restart from a loss. | Whether the same tactic always wins, warning time, score reset and recovery |
| Rhythm or action | Compare a recording of input, response frame and sound. Test muted. | Does feedback land on the event? Can a player act without hearing it? |

For difficulty, isolate a spike. Repeat the same seeded section with early, ordinary and
late input. Count actual attempts and the first failure location. Compare one change to that
section, then test a route you withheld. A bot's success rate is evidence about that bot.
Do not present it as a human playtest or a measured player preference.

If there's an instruction, actually follow it at the moment it appears. Does the suggested
move work when the next two targets are on the same side? Watch what happens when a player
follows the first hint literally or tries to replay as soon as the button appears.

### Try the awkward second round

Take the input that ended the previous round and try it too soon, a little late or held
down. Can it skip the celebration, spend two moves or act on the next screen? Check where
keyboard focus lands. Try to restart with the controls you were already using.

For an update, keep a disposable copy of an older save. Open the new build against it,
earn a worse result, close the game and reopen. Check the actual stored progress. An
offline HTML game may get fresh storage at a new file path, even in the same browser.
Test an upgrade at the same test path. Explain how to preserve the original save before
replacing a file. Never experiment on the player's only copy.

## Choose a way to run

| Project | Useful first check | Evidence beyond boot |
|---|---|---|
| Browser, Phaser, PixiJS, three.js | Browser driver against the local project server, or the `web-game-playtest` runner with `--file` for standalone HTML. | Drive keys, taps or a continuous drag. Match a score or state change to a screenshot. Try `--video` for a silent replay of a tricky transition. |
| Godot | `godot --headless --path . --import` and the project's test runner. | Read stderr even on exit 0. Drive actions through physics ticks. Capture the real renderer for visuals. |
| Unity | Run the project's PlayMode tests or use its connected editor. | Check frame count advances before sampling movement. Inspect fresh test XML and console errors. |
| Unreal | Run the project's automation test filter with the matching Editor. | Verify a nonzero test count. Use a rendered Play In Editor or packaged run for camera and materials. |
| Roblox | Use Studio Test or an existing Studio connection. | Exercise the client UI and inspect server state. Use Server & Clients for shared results. |
| Ebitengine | `go test ./...` where graphics are available. The bundled starter supports `go run . -demo -shot run.png`. | Inspect the capture and test actual controls after scripted playback. |
| Bevy | `cargo test` for deterministic schedules, then the project's run target. | Step app updates through state transitions, then inspect the rendered world. |
| pygame, LÖVE, Defold | Project Python entry, `love .` or a matching Bob build and bundle. | Feed real inputs and require an end-of-run result. Dummy displays and headless bundles cannot prove visual quality. |

Prefer existing scripts. When tools are missing, inspect project-local dependencies, use
another permitted runtime or exercise isolated rules first. Keep test hooks local to test
builds. A missing editor is a reason to qualify evidence, never to silently switch engines.

## Find the strongest next change

Review the opening, a busy moment and the outcome. Hide the debug HUD. Watch for contrast,
camera framing, competing sounds, visual feedback that arrives late and a missing route back
to play. Inspect a short laptop screen and a phone turned sideways when relevant. A scaled
canvas can fit perfectly while its labels become unreadable. Check the first move without
scrolling or zooming. Probe a lost focus, held key, interrupted
drag or second controller. Pick the most consequential observed issue for the next pass.

When audio or video tools exist, compare the same short event on adjacent builds. At 60 fps
a three-frame delay is about 50 ms. Use the recording's timestamps for variable-rate video.
Screen recordings include capture latency, so use game timestamps for precise measurements.
Review game output only and avoid capturing unrelated apps, notifications or microphones.
