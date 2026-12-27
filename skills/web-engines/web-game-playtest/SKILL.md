---
name: web-game-playtest
description: >
  Playtests a browser game through real inputs and verifies the result with screenshots,
  game state and browser errors. Use for a playable web build, a canvas smoke test, an
  automated game replay or checking a mobile tap, score or restart in Playwright. Not for
  building a whole game (game-loop), ordinary website QA or fixing Phaser physics
  (phaser-arcade-physics).
---

# Browser game playtesting

Prove a short player journey in the running build. Use the project's existing browser tests,
an available browser driver, or the bundled local runner. Keep test data and saves isolated.

## Workflow

1. Find the launch command, actual controls, starting state and expected outcome. Run the
   build and relevant logic tests. Open a self-contained local HTML game offline or start a
   trusted local server bound to loopback. Record the target and viewport. Use a new
   browser context with no personal login.
2. Pick an observable **before → input → after**. Example: score reads 0, move right to
   a pickup, score becomes 1. Include a failure or alternate route, then restart in the
   same tab. Check that one action still counts once. Try holding the activation key on
   a focused button. Native key repeat can produce multiple clicks.
3. Wait for an interactive control or gameplay state. Drive real keys, clicks, taps or drags.
   A canvas element alone can appear before a loader or physics world is ready. Never
   mutate the state under test to force a pass.
4. Capture opening, active play and outcome. Inspect the **whole viewport** for controls
   covering the player, a blank renderer, clipped text and layout jumps. On a short laptop
   (e.g. 1024 × 600) and a phone in both orientations, check that the player can read the
   cues and reach the controls. Touch emulation cannot measure phone GPU speed.
5. Read page exceptions, console errors, failed requests and HTTP failures. Verify the
   state change and the screenshot agree. Report reproduction steps and actual evidence.
   When asked to fix problems, replay the same route on the changed build, then a new one.

## Local runner

From a trusted directory with `playwright` or `@playwright/test` installed, use the absolute
path of this skill's `scripts/playtest.mjs`. Use `--file` for a standalone HTML file. For
a URL start the server first.
If the package is absent, use an available browser tool or an isolated test environment.
Keep test dependencies out of the game's production bundle.

```bash
node scripts/playtest.mjs --file "My Game.html" --plan pickup.json --out offline-01
node scripts/playtest.mjs http://127.0.0.1:5173 --plan pickup.json --out run-01
```

Example `pickup.json` for a game with HTML score and restart controls. Adapt selectors,
values and keys to the actual game. Each output directory must be new.

```json
{
  "viewport": [1280, 720],
  "steps": [
    {"click": "#start"},
    {"expectText": ["#score", "0"]},
    {"capture": "ready"},
    {"down": "ArrowRight"},
    {"expectText": ["#score", "1"]},
    {"up": "ArrowRight"},
    {"capture": "pickup"},
    {"click": "#retry"},
    {"expectText": ["#score", "0"]},
    {"capture": "reset"}
  ]
}
```

For canvas coordinates, continuous gestures, state hooks or CI read
[browser plans](references/browser-plans.md). Add `--video` to inspect movement between
captures in a silent WebM. Use the project's tests for multitouch, iframes or pointer lock.

## Verify

Exit 0 means the plan finished with no captured browser errors, 1 means a browser or test
failure, 2 means setup or plan error. Read `report.json` and open the PNGs even on success.
Replay a route with the saved `plan.json` in a new directory. The report records the browser
version and target, excluding the URL query and fragment. Offline mode also records the HTML
file’s SHA-256 and flags requests for other local files. Use a loopback server for a
multi-file build. Keep game data, plans, logs and recordings private. Inspect the pixels
yourself. On failure check `failedStep` and `_failure.png` if available.
Provide the evidence path, limitations and the first failed
interaction. Stop only the local servers you started.

## Gotchas

- **A test passes without moving** → it asserted an already true value. Establish the
  starting state, trigger a different outcome and test the inverse on restart.
- **Taps miss on high DPI** → use the on-screen canvas rectangle. Its drawing buffer can
  be much larger. Avoid screen coordinates tied to one viewport.
- **A held key does nothing** → check focus, overlays and pause state. Use `down` through
  a state transition and `up` after it. A single `press` may fall between update ticks.
- **Every test saves a black frame** → confirm the renderer and context, inspect page
  errors and compare a headed run if available. A successful JS assertion cannot prove rendering.
- **A local page loads remote content** → test a standalone file in offline mode to detect
  network dependencies. In server mode only the initial URL is restricted to loopback.
  Neither mode is a sandbox. Use a trusted build.

## Version notes

Last verified 2026-12-14 with Node.js 24 and Playwright 1.66. The runner needs Node 22+,
one of those packages and its Chromium browser or installed Chrome or Edge.
[Playwright input](https://playwright.dev/docs/input) ·
[Video](https://playwright.dev/docs/videos) ·
[Locators](https://playwright.dev/docs/locators) ·
[Browser contexts](https://playwright.dev/docs/browser-contexts)
