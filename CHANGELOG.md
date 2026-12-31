# Changelog

Notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and releases use [semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- **The Claude Code plugin opens the router by itself.** The `gamedev` and `router` plugins add one
  line at the start of each session. The install guide shows the line and how to turn it off.
- `scripts/sync-catalog.py` updates the skill lists and counts, so adding a skill no longer means
  editing them by hand. There are short forms for reporting a problem or suggesting a skill, and
  CONTRIBUTING.md states the ground rules up front.
- `roblox-datastores` covers teleporting players without losing data, and `roblox-studio-workflow`
  says which Studio test modes can teleport. Thanks @darealKin (#80).
- `godot-export` explains what a release export hides when a game breaks for a player: script errors
  are never logged, calling a method on a missing or freed node closes the game, and a crash can leave
  `godot.log` empty. One project setting keeps the log. Thanks @banjtheman (#78).
- `save-systems` covers online state: daily rewards, saves from two devices and leaderboard scores,
  with a local script that checks the rules. By @niwa-kazutomo (#123).
- `bevy-ecs` has a page on recording a clip of your game with even motion. Thanks @edison7009 (#57).
- `unity-navmesh` covers area masks, area costs and matching agent types.

### Changed

- The three.js skills move to r188: what the new ambient and hemisphere reflections and softer
  ambient occlusion change, which addons were removed, and which packages don't accept r188 yet.
- `create-game-assets` agrees the total with you before a paid batch.
- The website moves to [gamedevskills.org](https://gamedevskills.org/). Old links forward to it.

### Fixed

- Corrected Godot facts across the skills, re-checked on 4.8: white hit flash, music bus order and
  ducking strength, input matching, deadzones and key labels, jump measurement, CSG baking,
  `AStarGrid2D.update()`, camera look-ahead, macOS safe area, imported clip names, and saving random
  generator state in JSON. The Godot project checker also reads load paths in C# scripts. Most of
  these were found by @mango-computer.
- `phaser-arcade-physics`: moving platforms carry the player at any frame rate, with new notes on
  tilemap overlaps and physics group defaults.
- `td_curve_check.py` sizes a wave with several groups by its hardest stretch, so the order of the
  groups no longer matters, and reads specs saved with a byte order mark. Reported by @zuraruldev
  (#104).
- `jump_tuner.py` reads logs with a byte order mark and skips a last row that was cut off. Thanks
  @ultradevx (#119).
- `defold-core`'s project checker no longer reports run-time paths as missing files. Thanks
  @ultradevx (#118).
- The `save-systems` example restores the world seed. Thanks @ibrahim0795 (#117).
- The router finds skills in installs that keep every skill in one folder, and the validator rejects
  blank skill names. Thanks @AnkitPandit120 (#73).
- The validator rejects extra plugin manifests that would stop the bundles from loading.

## [3.1.0] - 2026-12-20 — Skills start on their own

### Changed

- **Skills start on their own more often.** The README, install guide and every install page
  on the site give one line to add to your project's `AGENTS.md` (or `CLAUDE.md` /
  `GEMINI.md`) so the agent opens the router first, plus a prompt that installs the library
  and adds the line for you. `llms.txt` includes it too.
- **Game Loop resumes from a new chat.** It leaves the journal's location in the game's folder
  (kept out of Git and the project download), so "carry on with my game" finds it and keeps
  the original budget. Every hand-over ends with a line that resumes the run from any chat.
- The router lists every skill by name again, for apps that hide or cut skill descriptions,
  and tells the user which skill it is using.
- Unity 6.7 LTS is the baseline for new Unity projects; 6.3 LTS stays supported for existing
  ones. The Godot skills were re-checked on Godot 4.8.
- Game Loop reports passes used at hand-over and its journal guide is shorter.
  `prototype-fast`, `game-feel` and `performance-optimization` get their concrete checks back.
- Clearer README and site text, a 3.0 share image for the site, and documented Codex plugin
  installs. The install docs note Cursor's new name, Grok Build, and how its terminal app
  installs skills (`-a grok`).

### Fixed

- `godot-multiplayer` keeps health and score on a synchronizer the server owns. Before, the
  patterns let each player's own client send them, so server damage could stay hidden and a
  client could set its own health. A two-instance test now checks both directions.

## [3.0.1] - 2026-12-14 — One project download

### Changed

- The [quick start](README.md#quick-start) installs the full library and router for
  the current project. A single [project download](docs/INSTALLATION.md#new-project-no-terminal)
  includes the same skills for apps that read project folders.

## [3.0.0] - 2026-12-14 — Game Loop

**Make a game from a prompt.** Tell your coding agent what you want to play.
[Game Loop](README.md#game-loop) can choose an engine, build the game, try the controls
and use each playtest to decide what to improve next.

### Added

- **[Game Loop](skills/workflows/game-loop/SKILL.md)** builds a playable game from a
  short idea and improves it through playtests. Five effort settings range from Quick
  Play to Ultra. Longer runs can resume with an optional local journal that tracks the
  best build, remaining budget, rejected experiments and file fingerprints. Optional
  snapshots recover the baseline or any kept version of a single-file game without
  overwriting changes.
- **[Game Visuals](skills/disciplines/game-visuals/SKILL.md)** translates plain-language
  art direction into lighting, material and effect choices for the target device.
- **[Web Game Playtest](skills/web-engines/web-game-playtest/SKILL.md)** replays keys,
  clicks, timed holds, taps, continuous drags and reloads on a local site or offline
  HTML file. Save plans, screenshots, optional video, errors and a report for Game Loop.
- **Starter downloads:** project folders for Codex and Claude Code, individual skill
  ZIPs and a portable plugin (replaced by one project download in 3.0.1). The
  `game-starter` Claude Code plugin bundles the three new skills: Game Loop, Game
  Visuals and Web Game Playtest.
- **Search and routing.** The catalog now has 82 skills plus the router. Search
  understands everyday questions and descriptions of a look. The site's `llms.txt`
  links to the skill guides for AI tools. We [checked routing](evals/GAME-LOOP.md) across 410 requests.

### Changed

- The router distinguishes whole games, prototypes, questions, single fixes and
  playtests. Specialist guides use available tests and preserve creative choices.
- Game feel examples preserve camera offsets, sprite scale and the speed in effect
  before an impact. The Godot UI examples handle empty screen measurements during
  rotation and a missing focus target when a dialog closes.
- [Version support](docs/VERSION-SUPPORT.md) reviewed 2026-12-14. New projects target
  Godot 4.8 with .NET 10 for C#, Unreal Engine 5.9, Unity 6.3 LTS 6000.3.30f1, Phaser
  4.3.0, Ebitengine v2.10.7 and Defold 1.14.2. Roblox tools include Luau 0.750,
  luau-lsp 1.71.0, selene 0.33.0 and Lune 0.11.2. Existing projects keep their versions.
- The November review covered PixiJS 8.23.0, Ren'Py 8.6.2, Yarn Spinner 3.3,
  Cinemachine 3.1.8, PhantomCamera v0.12 and python-tcod 21.2.5.
- **Install docs:** current Claude.ai plans and admin settings, Devin Desktop's Devin Local agent
  (`/skill-name`, `.devin/skills/`), how the `skills` CLI shares one copy from `.agents/skills/`,
  and the Codex skill-listing budget. The site's install pages name each agent's skills directory.
- **Evals:** compare a description change over three runs per side without copying a failing
  prompt's words, and give new skills a with/without outcome check.

### Fixed

- Phaser HUD initialization and repeat jump input, Godot audio bus and disconnected
  animation checks, Roblox tag cleanup, and runtime errors hidden by successful Defold exits.
- PixiJS drags now track one pointer in a scaled world. The three.js recovery example waits
  for a restored WebGL context and checks that rendering resumes.
- Site checks now measure decoded metadata and report missing canonical links cleanly.
- **Godot:** the check runner no longer flags valid `@abstract` scripts on 4.8; corrected
  `@onready` timing, `CharacterBody` floating mode, lightmap and camera-attribute settings,
  multiplayer authority and RPC checksums, `LIGHT_COLOR`, export filters and exported `.tres`
  secrets.
- **Unity and Unreal:** `unity build --output`, the `navmesh bake_surfaces` stub, what
  `settings.physics set` can change, missing `using` lines, IL2CPP stripping levels, iOS On-Demand
  Resources deprecation; Unreal 5.8 doc links pinned so they no longer open the 5.9 docs.
- **Web and other engines:** Phaser 4 removed APIs and mask limits, Arcade debug defaults and the
  collision-category limit, PixiJS `interactive` and cached-texture cleanup, three.js
  gltf-transform instancing and pruned marker nodes (`--join false --prune false` keeps them),
  three.js WebGPU limits, Ebitengine volume above 1, checker deprecations and stable-Go CI,
  Defold build variant, log check, `require` paths and comma-separated `include_dirs`, Bevy's
  Rust 1.97.1 minimum, LÖVE's 128-level push stack, legacy pygame on Python 3.14+.
- **Roblox:** `PreRender` instead of `RenderStepped` for new code, deprecated selection-group
  methods and which PhysicsService methods are deprecated, screen actions on the Input Action
  System (ContextActionService binding is planned for deprecation), the
  `PlayerScriptsUseInputActionSystem` setting, `PlayerCharacterDestroyBehavior` `Default`
  behaving as `Enabled` since 2026-11-11, TestService, Performance Simulator, automated
  data-erasure (RTBF) templates, Studio MCP data scopes.
- **Disciplines, genres and workflows:** Steam review times, itch.io disclosure scope, trust notes
  for third-party pages, Pillow helpers that run with `uv run` or a venv, the fbm noise range, the
  safe-area fallback and the platformer jump fix.
- **Router and contributing guide:** section references point at the right steps.

## [2.0.0] - 2026-11-11

### v2 quality release

- **Every skill rewritten to Anthropic's skill-authoring guidance:** a description that says what
  the skill is for and which neighbour handles the rest, one `## Gotchas` section, a final check the
  agent runs itself, editor clicks with a file, code or CLI alternative, contents lists on long
  references, and dated `## Version notes`.
- **Clear ownership for requests two skills both claimed** (behavior trees, coyote time, Unity 2D
  physics, procedural generation vs roguelike vs card games, RPG vs survival inventory, Roblox
  replication), followed by the router and every description.
- **Shorter descriptions:** the full pack lists 29,866 characters, so it fits agents' skill
  listing budgets.
- **Router:** reads the project's pinned engine version first, warns when the project is newer
  than our baseline, and hands live-editor work to official vendor tools (Unity, Roblox, Epic,
  OpenAI game-studio) when they are already installed.
- **Engine baselines refreshed and verified 2026-11-11:** Godot 4.7.2, Unity 6.3 LTS, UE 5.8,
  Phaser 4.2.1, PixiJS 8.22.0, three.js r187, Bevy 0.20.1, Defold 1.14.1, Ebitengine 2.10.6,
  LÖVE 11.5, pygame-ce 2.5.8.
- **New check tools:** five headless GDScript check runners in the Godot skills, a jump tuner for
  `platformer`, a wave-curve checker for `tower-defense`.
- **Measured:** trigger evals and outcome A/B tests, with results in `evals/RESULTS.md`.
- New skills: `unity-build-size` ([#41](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/41))
  and `game-docs` ([#35](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/35)),
  both upgraded and A/B tested before merging. 79 skills in total.
- Validator fix for link-like code inside fences ([#48](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/48)).

### Added

- Trigger evals: `evals/triggers.json` (366 prompts), `evals/README.md` and `evals/RESULTS.md`; `scripts/run-trigger-evals.py`
  checks it offline and scores skill descriptions with any judge command (`claude -p`,
  `codex exec -`). CI runs the offline check.
- Validator warnings for the new writing rules: no `Not for` clause in the description, no
  `## Gotchas` heading, a long reference without a contents list, a reference that links to
  another reference. `--strict` makes them errors.
- `CHANGELOG.md`.
- `ai-behavior-trees-utility-ai`: engine-neutral behavior trees and utility AI
  ([#12](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/12)).
- Five Roblox skills for UI, networking, characters, physics and Studio workflows
  ([#10](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/10)).
- `godot-gdscript-headless-testing`: GDScript tests that run headless and in CI
  ([#16](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/16)).
- Project check scripts for Godot, Unity and Steam builds that catch broken references
  before the project is opened ([#21](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/21)).
- Ebitengine: the `ebitengine-game` skill and an Ebitengine bundle
  ([#22](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/22)), with
  follow-up fixes ([#24](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/24)).
- `defold-core` and Defold routing ([#25](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/25)).
- `roblox-simulator-economy` ([#32](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/32)).
- `create-game-assets` with asset reports and preview sheets, a version support page and
  agent UI metadata ([#9](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/9),
  bringing in [#8](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/8)).
- A documentation site generated from skill frontmatter, built in CI
  ([#7](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/7)).
- Install docs for the Oh My Pi agent ([#13](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/13)).
- Router guidance for custom and proprietary engines, wall slide and wall jump in
  `platformer`, and new Phaser and three.js gotchas
  ([#34](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/34)).
- A sponsors section in the README ([#50](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/50),
  [#51](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/51)).

### Changed

- Every skill now uses only `name` and `description` in its frontmatter, and engine baselines
  moved to current releases ([#9](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/9)).
- Content refresh against official engine docs and vendor skills
  ([#17](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/17)).
- `bevy-ecs` updated to Bevy 0.20 ([#18](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/18)).
- All skills, the router and the docs checked again against the latest stable engines on
  2026-10-24 ([#26](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/26)).
- Outdated skill content updated for Godot 4.7, Unity and Unreal 5.8
  ([#47](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/47)).
- The README states the skill count the same way everywhere
  ([#14](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/14)).
- Contributor docs (`docs/SKILL-FORMAT.md`, `CONTRIBUTING.md`, the skill template) describe the
  new writing rules: `Not for` clause, `## Gotchas`, a runnable final check, when to read each
  reference, contents lists, dated `## Version notes`, and trigger evals for new skills.

### Fixed

- `tower-defense` now implements the targeting modes it advertised, plus version gotchas for
  Godot scene changes, Unity Domain Reload and tilemap refreshes
  ([#4](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/4)).
- The validator enforces the frontmatter portability rules it documents
  ([#6](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/6)).
- Runtime examples that kept stale state or broke when combined; the site generator no longer
  deletes output it does not own ([#39](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/39)).
- Issues 27 to 31: Phaser keys stuck down, three.js timer and pixel-ratio problems, and a false
  GPU readback warning in the Ebitengine checker
  ([#34](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/34)).
- The validator no longer treats link-like code inside fences as a link
  ([#48](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/pull/48)).

## [1.1.0] - 2026-06-26

66 skills and the router.

### Added

- Four cross-engine disciplines: `game-feel`, `game-ui-ux`, `camera-systems` and
  `performance-optimization`.
- One-command install as a Claude Code plugin, with skills grouped by category in
  `.claude-plugin/marketplace.json`, and the `npx skills` installer.
- A project banner in the README.

### Changed

- Agent compatibility docs cover more agents, including Antigravity.

## [1.0.0] - 2026-06-25

First stable release: 62 skills and a master router.

### Added

- Engine skills for Godot (15), Unity (8), Unreal (6), the web (6: Phaser, PixiJS, three.js)
  and other engines (5: Bevy, pygame, LÖVE, Roblox).
- Nine disciplines, nine genres and four workflows (game jam, fast prototypes, Steam and itch.io
  publishing).
- `router/SKILL.md`, which detects the engine and task and loads only the skills needed.
- The authoring standard, the skill template and `scripts/validate-skills.py`.

[Unreleased]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v3.1.0...HEAD
[3.1.0]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v3.0.1...v3.1.0
[3.0.1]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v3.0.0...v3.0.1
[3.0.0]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v2.0.0...v3.0.0
[2.0.0]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/tag/v1.0.0
