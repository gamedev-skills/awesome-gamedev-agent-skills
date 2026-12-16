# Game Loop verification

We checked how well the router distinguishes new games, ongoing work, narrow fixes
and playtest requests. We also exercised [Game Loop](../skills/workflows/game-loop/SKILL.md)
with its journal helper and [Web Game Playtest](../skills/web-engines/web-game-playtest/SKILL.md).
The checks below cover routing, software behavior and installation.

## Routing review

For each catalog, three fresh model sessions (selectors) received the skill names,
descriptions and unlabelled prompts, and each picked skills for every request. So each
request was judged three times. The selector model and batch size were not recorded, and
the per-run picks are not published. The prompts are in [`triggers.json`](triggers.json),
and the totals below can be recomputed from the counts.
The first four rows below compare the **same 365 requests**. We shuffled 390 requests
with Python `random.Random` and seeds 24831–24833, filtering to the common set for the
original catalog. For the last catalog, we inserted 20 new visual requests, using
the same seeds with `randrange(len(cases) + 1)` and preserving the existing order.

| Catalog or subset | Cases passed | Correct / extra / missed selections | Precision | Recall |
|---|---:|---:|---:|---:|
| `88cd631` on main | 1,066 / 1,095 | 1,100 / 83 / 25 | 92.98% | 97.78% |
| First routing revision | 1,083 / 1,095 | 1,116 / 86 / 9 | 92.85% | 99.20% |
| After narrowing overlapping descriptions | 1,087 / 1,095 | 1,117 / 33 / 8 | 97.13% | 99.29% |
| With Game Visuals | 1,088 / 1,095 | 1,118 / 37 / 7 | 96.80% | 99.38% |
| 25 new or revised requests, last catalog | 75 / 75 | 78 / 4 / 0 | 95.12% | 100% |
| 20 lighting and related requests, last catalog | 57 / 60 | 63 / 0 / 3 | 100% | 95.45% |
| **All 410 requests, last catalog** | **1,220 / 1,230** | **1,259 / 41 / 10** | **96.85%** | **99.21%** |

The repository's `score_item` can pass a case with extra selections. The first revision
added `game-ui-ux` 37 times beyond the expected labels. Two engine guides had suggested
that pairing on every UI task. We made it conditional on needing design help.

All three final selectors chose lighting alone for a loaded GLB, omitted `phaser-core`
on a pickup animation and chose profiling alone when asked to keep the glitter in
slow snow. Another miss involved Luau. We kept the reference labels and linked the
relevant guides so an agent starting at the first match can find the next one.

These are **batched description tests**. Requests share context within each batch, so
these are not fresh sessions per request. They measure agreement with labels, which can
be debatable. The descriptions were revised while reviewing results on the same 365
requests, so those rows are not a held-out test. Descriptions edited after 3.0.0 (the
Unity skills, `game-loop`, `game-jam` and `prototype-fast`) have not been re-scored.
Whether an app loads a skill without being asked, actual context usage and game quality
are separate questions. Use the
[runner guide](README.md) for independent per-request tests.

The [v2.0 results](RESULTS.md) split the prompts across judges and judged each one once.
That method differs, so compare 3.0 with the `88cd631` row above, not with RESULTS.md.

## Reproduce the automated checks

From the repository root with Python 3.10+, Node.js 24 and npm installed:

```sh
python scripts/validate-skills.py --strict
python scripts/run-trigger-evals.py --check
python scripts/run-trigger-evals.py --list --skill game-loop --skill game-visuals --skill web-game-playtest
python -m unittest discover -s tests -v
cd tests/web
npm ci --ignore-scripts
npx playwright install chromium
npm test
```

The offline trigger commands check data and show prompts. They never call a judge.
`npm test` runs two suites at a time. This keeps simultaneous browser launches
from eating into the time allowed for the first tap or screenshot on a busy machine.
The browser suite checks mouse and touch paths, keyboard input, the saved action plan,
video output and the runner’s handling of broken pages. It exercises Phaser, PixiJS and
three.js. It also restores a file from a Game Loop snapshot and requires a fresh replay
before accepting the result. Use `PLAYTEST_CHANNEL=chrome` to target an installed Chrome.

Engine checks are optional when a toolchain is absent. Set `GODOT_BIN` to a Godot 4
editor and `GODOT_MONO_BIN` to a Godot 4.8 .NET editor with the .NET 10 SDK installed.
Set `BOB_JAR` to Defold's Bob 1.14.2 and optionally `JAVA` to a Java 25 executable for the
headless bundle on x86_64 Windows or Linux. On Ubuntu the game needs `libopenal1`, even
headless. A machine without audio can use `ALSOFT_DRIVERS=null`. The project, scripts
and smoke bootstrap come from the published code blocks. A clean exit alone can hide a
Lua error.

For pygame, install `pygame-ce==2.5.8`. For LÖVE on Linux, set `LOVE_BIN` to an absolute
path to the 11.5 executable. The tests render through Mesa with offscreen SDL and null
audio. If SDL cannot initialize OpenGL on a headless Ubuntu machine, check the EGL,
GLES and Mesa packages listed in the [CI workflow](../.github/workflows/ci.yml).

Additional local checks included Godot 4.7.2 and 4.8, Godot .NET, Ebitengine v2.10.7
native and WebAssembly builds, Defold 1.14.2, Luau 0.750 compilation and the Lune 0.11.2
economy tests. We also checked the test-result parser against XML fixtures and reviewed
the [engine baselines](../docs/VERSION-SUPPORT.md) against official releases and API
documentation.

Not run: Unity Editor, Unreal Editor and Roblox Studio.

## Installation checks

We extracted `gamedev-skills.zip` on Windows and opened the same **My Game**
folder with fresh client configurations. Codex 0.177.4 listed the 82 skills and router
at project scope. Claude Code 2.1.346 listed the same 83 entries at initialization.
Each client found each entry once. These discovery checks sent no prompts to a model.

The [packaging tests](../tests/test_package_game_loop.py) compare skills, router
and supporting files with the repository. Linux and Windows produced the same
ZIP checksum. All 259 files in the skills directory matched a fresh CLI install
after normalizing line endings. See the
[build instructions](../CONTRIBUTING.md#game-loop-and-the-browser-suite).

The skills CLI 1.11.0 installed the full catalog from the public repository in a
clean project. For the 3.0.0 release we also checked a three-skill subset.
Codex accepted the locally packaged plugin. Claude Code 2.1.346 reported three skills
and no hooks or servers via `claude plugin details game-starter@awesome-gamedev-agent-skills`.
It estimated about 321 tokens of always-on context. This is a CLI estimate for that
build, separate from usage during a session. See [installation](../docs/INSTALLATION.md)
for the supported paths.

## Design references

- [OpenAI Game Studio](https://github.com/openai/plugins/tree/main/plugins/game-studio/skills)
  separates creation from playtesting. Its [game-playtest](https://github.com/openai/plugins/blob/main/plugins/game-studio/skills/game-playtest/SKILL.md)
  and [Anthropic's browser testing skill](https://github.com/anthropics/skills/tree/main/skills/webapp-testing)
  informed the use of ordinary controls, screenshots and runtime diagnostics.
- [Unity's official skills](https://github.com/Unity-Technologies/skills) and
  [Roblox Creator Hub](https://create.roblox.com/docs/ai/build-with-assistant) inform
  when to use a connected editor for evidence a headless script cannot provide.
- [Anthropic's long-running agent guidance](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
  and [follow-up experiments](https://www.anthropic.com/research/harness-design-long-running-apps)
  influenced the shorter core, restart checks and small playable milestones.
- [Ralph](https://github.com/snarktank/ralph), [Ralph Loop](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop)
  and [autoresearch](https://github.com/karpathy/autoresearch) illustrate different ways to
  repeat work and evaluate experiments. Here the host runs the agent. The optional journal
  records decisions and has no scheduler, stop hook or version-control side effects.
- [OpenAI's long-running work guide](https://learn.chatgpt.com/docs/long-running-work)
  and [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/overview)
  explain model and host capabilities. The skills use the tools the session exposes.
- [Lighting by renderer](../skills/disciplines/game-visuals/references/renderers.md) links
  to the official Unreal, Unity, Godot, three.js and Roblox feature and device references.
- [Agent Skills](https://agentskills.io/specification), [Vercel's installer](https://github.com/vercel-labs/skills)
  and [Claude custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)
  document how agents discover skills and how to package supporting files.
  The [installer’s agent list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)
  maps agent names to project directories.
