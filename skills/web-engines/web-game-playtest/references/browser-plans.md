# Browser replay plans

## Contents

- [Setup](#setup)
- [Canvas and touch](#canvas-and-touch)
- [Actions](#actions)
- [Follow a path](#follow-a-path)
- [Review motion](#review-motion)
- [Repeat safely](#repeat-safely)

## Setup

A plan is JSON data. The runner does not execute JavaScript from the plan or start a server.
Use unique CSS selectors in the main document. Wait for an observable state before sending
the next input. Set `--timeout-ms 15000` for slower individual steps. Browser startup uses
Playwright's separate launch timeout. Choose `--channel chrome` or `--channel msedge` to
use an installed browser in a fresh context. The default is the Chromium bundled for
the installed Playwright version.

## Canvas and touch

If a game already exposes a read-only state snapshot, use it. Otherwise prefer visible DOM
assertions or the game's own tests. For a canvas that has no accessible state, a **test-only**
adapter in the fixture can expose a few stable values. Keep it out of release builds.

```js
// Install in the test entry point, where run refers to the current game.
window.render_game_to_text = () => JSON.stringify({
  phase: run.phase,
  lives: run.lives,
  docked: run.boat.isDocked,
});
```

`expectState` waits for the listed top-level fields to match exactly. Values must be strings,
numbers, booleans or null. Use stable milestones instead of an exact moving coordinate.
A `tap` or `holdTouch` requires `"touch": true`. This enables touch and mobile viewport
handling in Chromium. Check the game's viewport meta tag if the page looks zoomed out.
A point is a selector and two fractions from 0 inclusive to 1 exclusive, measured from the
left and top of an untransformed element's padding box. Map any letterboxing first.

```json
{
  "viewport": [390, 844],
  "touch": true,
  "steps": [
    {"visible": "canvas"},
    {"expectState": {"phase": "ready"}},
    {"tap": ["canvas", 0.5, 0.75]},
    {"expectState": {"phase": "sailing", "docked": false}},
    {"capture": "underway"}
  ]
}
```

## Actions

Each step is one object with exactly one key. Include an input. After the last action or
reload, check an expectation and capture a frame. You may release a held key between the
check and the picture. Never put secrets into a plan. The runner saves it to replay.

| Key | Value |
|---|---|
| `visible` | Wait for one visible element matching a CSS selector. |
| `expectText` | Pair of CSS selector and exact rendered text after trimming. |
| `expectState` | Subset of the JSON returned by `window.render_game_to_text()`. |
| `press` | A Playwright key or chord, e.g. `Enter` or `Shift+ArrowRight`. |
| `down`, `up` | Hold a key and release it later in the same plan. |
| `click`, `tap` | Selector for center or `[selector, x, y]` for a point. |
| `hold` | `["Space", 400]` holds for 400 milliseconds, then releases. |
| `holdTouch` | `["canvas", 0.5, 0.75, 400]` holds one finger there for 400 milliseconds. |
| `drag` | `{"path": ["#seed", "#pot"], "ms": 700}` slides a mouse or one finger through the path. |
| `reload` | `true` reloads in the same context. Release held keys first. |
| `capture` | Unique short lowercase label, e.g. `second-run`. Writes a viewport PNG. |

Hold and drag durations are whole milliseconds from 1 to 10,000. These use the real clock and
may vary under load. Use them for a player's timed action. For level loading, wait for
observable state. `hold` sends a key down and up. To test OS-style key repeat, send
additional key-down events with Playwright and check for unintended extra actions.

## Follow a path

Use a drag to draw a line, swipe on a board or steer with a virtual stick. Set
`"touch": true` for one finger. A path has 2–64 points, each a selector for the
element's center or a selector with two fractions. The route uses the original
positions, with equal time per segment. Keep all points visible at once.

```json
{
  "viewport": [390, 844],
  "touch": true,
  "steps": [
    {"expectText": ["#result", "Ready"]},
    {"drag": {"path": [["canvas", 0.2, 0.7], ["canvas", 0.5, 0.3], ["canvas", 0.8, 0.7]], "ms": 800}},
    {"expectText": ["#result", "Connected"]},
    {"capture": "connected"}
  ]
}
```

## Review motion

With `--video`, the runner also saves `replay.webm`, including on a failed assertion.
Playwright needs its FFmpeg binary (`npx playwright install ffmpeg` if missing).
Inspect the first sign of trouble, the action and the response. A correct final score
can hide a one-frame jump or a cue that arrives after a hit. Playwright scales the
video and records no sound. Use the PNGs for fine detail, a separate audio capture
for timing with sound and a profiler for frame times. Recording itself can slow a game.

## Repeat safely

For local save checks, earn a score, reload and inspect it. Try a lower score and reload
again. Each invocation opens a fresh browser profile. Upgrades from an older file need a
separate test using a disposable copy at the same path.

For CI, pin the project browser dependency and install the matching browser before running
the plan. Archive failures as well as successes. Use a fresh output directory per pass.
A failed network request could be an aborted navigation. Inspect its cause before changing
game code. Browser logs and images may contain private game data. Keep them local.
