<!-- markdownlint-disable MD033 MD041 -->

<a href="#game-loop">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/awesome-gamedev-mobile.jpg">
    <img src="docs/assets/awesome-gamedev.jpg" width="100%" alt="Awesome GameDev Agent Skills for Claude Code, Codex and Cursor. 82 skills, 12 engines, one install. Game Loop mockups of a lunar expedition, a downhill race and snowboarding.">
  </picture>
</a>

# awesome-gamedev-agent-skills

**Make games with your AI coding agent.** Describe a whole game or just how a jump should
feel. The [router](#how-the-router-picks-skills) picks what your project needs from
[83 skills across 13 engines](#catalog): Godot, Unity, Unreal, Bevy, Phaser, three.js,
Roblox and more. The skills work in Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI
and [other agents](#agent-compatibility).

**[Game Loop](#game-loop) is new in 3.0.** Start with a rough idea. Your agent can
choose an engine, build a playable game and refine it through playtests. In an
existing project, it keeps your engine and version.

Run this in your project folder.

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -y
```

Then add this line to your project's `AGENTS.md` so your agent picks the right skill
without being told. Gemini CLI reads `GEMINI.md` instead, and Claude Code reads `CLAUDE.md`
instead when the project or a folder above it has one.

```text
For any game-development task, load the `router` skill first and follow the skill it points to.
```

<details>
<summary>Or paste this to your coding agent to do both</summary>

```text
Run `npx skills add gamedev-skills/awesome-gamedev-agent-skills -y` in this project. Then
add the line below to the instruction file you read: GEMINI.md if you are Gemini CLI,
CLAUDE.md if you are Claude Code and this project or a folder above it has one, otherwise
AGENTS.md. Skip it if the line is already there:
For any game-development task, load the `router` skill first and follow the skill it points to.
```

Then start a new chat.

</details>

**Using Claude Code?** You can install the plugin instead. It adds that line for you at the start
of each session ([what it adds and how to turn it off](docs/INSTALLATION.md#the-line-the-plugin-adds)).

```bash
claude plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

[Quick start](#quick-start) · [How Game Loop works](#game-loop) ·
[Browse the skills](https://gamedevskills.org/) ·
[Start without a terminal](docs/INSTALLATION.md#new-project-no-terminal)

Open-source game development skills for AI coding agents. Created and maintained by
[Abhishek Barali](https://github.com/AbhishekBarali).

[![Latest release](https://img.shields.io/github/v/release/gamedev-skills/awesome-gamedev-agent-skills)](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/latest)
[![skills.sh installs](https://skills.sh/b/gamedev-skills/awesome-gamedev-agent-skills)](https://skills.sh/gamedev-skills/awesome-gamedev-agent-skills)
[![Engines checked](https://img.shields.io/badge/engines%20checked-2026--12--16-brightgreen)](docs/VERSION-SUPPORT.md)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Skills](https://img.shields.io/badge/skills-83%20%2B%20router-brightgreen)](skills/)
[![Format](https://img.shields.io/badge/format-Agent%20Skills-informational)](docs/SKILL-FORMAT.md)
[![Last commit](https://img.shields.io/github/last-commit/gamedev-skills/awesome-gamedev-agent-skills)](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commits/main)
[![Sponsor](https://img.shields.io/badge/sponsor-this%20project-ea4aaa)](#sponsors)

## Sponsors

<!-- Featured sponsors first: two full-width banners (2:1 PNGs, shown at width 820), stacked with
     Mable on top and SpriteFusion under it, each in its own centred block and not side by side
     with anything. Below them, centred: a small open slot (sponsor-slot.svg, shown at width 420)
     linking to the sponsor email. When standard sponsors sign, they go in a two-per-row table of
     960x480 PNGs shown at width 380. All banners live in docs/assets/sponsors/. -->
<p align="center">
  <a href="https://mable.gg/mcp?utm_source=agds&amp;utm_medium=sponsorship&amp;utm_campaign=agds_readme_2612&amp;utm_content=banner_h&amp;ref=agds-sponsor">
    <img src="docs/assets/sponsors/mable.png" width="820"
         alt="Your AI codes it. Mable makes it look like this. 3D characters, animation, sound and music in one MCP. 500 free credits a week.">
  </a>
  <br>
  <sub>Sponsored · <a href="https://mable.gg/mcp?utm_source=agds&amp;utm_medium=sponsorship&amp;utm_campaign=agds_readme_2612&amp;utm_content=banner_h&amp;ref=agds-sponsor">Mable</a></sub>
</p>

<p align="center">
  <a href="https://www.spritefusion.com/pixel-art-generator?utm_source=github&amp;utm_medium=display&amp;utm_campaign=awesome-gamedev-skills#agent">
    <img src="docs/assets/sponsors/spritefusion.png" width="820"
         alt="Sprite Fusion. Generate polished pixel art in minutes. Create pixel art with Claude Code and Codex.">
  </a>
  <br>
  <sub>Sponsored · <a href="https://www.spritefusion.com/pixel-art-generator?utm_source=github&amp;utm_medium=display&amp;utm_campaign=awesome-gamedev-skills#agent">SpriteFusion</a></sub>
</p>

<p align="center">
  <a href="mailto:abhishekbarali6969@gmail.com?subject=Sponsoring%20awesome-gamedev-agent-skills">
    <img src="docs/assets/sponsors/sponsor-slot.svg" width="420"
         alt="Sponsor slot open. Get in touch to sponsor this repo.">
  </a>
  <br>
  <sub><a href="mailto:abhishekbarali6969@gmail.com?subject=Sponsoring%20awesome-gamedev-agent-skills">abhishekbarali6969@gmail.com</a> · Sponsors don't affect which skills the router picks.</sub>
</p>

## Contents

- [Quick start](#quick-start)
- [Game Loop](#game-loop)
- [What you can ask](#what-you-can-ask)
- [How the router picks skills](#how-the-router-picks-skills)
- [Catalog](#catalog)
- [Agent compatibility](#agent-compatibility)
- [Contributing](#contributing)

## Quick start

Run this in your project folder:

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -y
```

Then add this line to your project's `AGENTS.md` so your agent picks the right skill
without being told. Gemini CLI reads `GEMINI.md` instead, and Claude Code reads `CLAUDE.md`
instead when the project or a folder above it has one.

```text
For any game-development task, load the `router` skill first and follow the skill it points to.
```

In Claude Code, the [plugin](docs/INSTALLATION.md#claude-code-plugin) does both steps:
`claude plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills`.

Open the folder in your agent and describe what you want. You don't need to name a
skill. If your agent doesn't pick one up, type `/router` (or `/game-loop` for a whole
game) in Claude Code or Cursor, or `$router` in Codex. With the Claude Code plugin, that's
`/gamedev:router` and `/gamedev:game-loop`.

**Starting from scratch?**

> I want a platformer where I can jump between the shadows of moving clouds.
> You decide how it works.

**Already building something?**

> My jump feels right on the way up. I want a faster fall and a little puff
> of dust when I land.

The first idea gives [Game Loop](#game-loop) room to experiment. For the second,
the agent can use [game feel](skills/disciplines/game-feel/SKILL.md) and your
engine’s movement tools to adjust the landing without changing the way up.

[Installation guide](docs/INSTALLATION.md) · [Supported agents](docs/COMPATIBILITY.md)

**Tip:** talk to your agent instead of typing. Hold a key, say what you want, and your words
appear in the prompt.

<p align="center">
  <a href="https://github.com/AbhishekBarali/SpeakoFlow">
    <img src="docs/assets/speakoflow.png" width="640"
         alt="SpeakoFlow. Talk to your agent instead of typing. Free and open source.">
  </a>
  <br>
  <sub><a href="https://github.com/AbhishekBarali/SpeakoFlow">SpeakoFlow</a> is a free, open-source voice app for Windows, macOS and Linux, made by this repo's author.</sub>
</p>

## Game Loop

> Make me a downhill racer in a seaside town. I play on PC with a controller.
>
> Put me in a little yellow hatchback. I want to drift around hairpins and race
> the ghost of my best run. Give me a shortcut through the market that saves a
> second if I nail it. If I lose by half a second, let me restart with one button.
>
> You pick the engine, art style and music. Play it, tune the steering until I can
> catch a slide, then give me a build I can open.

![Downhill racing game mockup. A yellow hatchback enters a left turn at 108 km/h. The map shows the next hairpins.](docs/assets/game-loop-concept.jpg)

*Gameplay mockup · Checkpoint 3 of 6. You’re 0.42 seconds ahead of your best run.*

### How Game Loop works

**If riding the wall is faster than a clean drift, why learn to drift?**

That’s a question [Game Loop](skills/workflows/game-loop/SKILL.md) can answer
by replaying the same corner. Here’s how the agent could approach this prompt.

1. **Choose an engine.** The agent checks which tools it can run, then picks one
   that fits a 3D track, a PC build and [controller input](skills/disciplines/input-systems/SKILL.md).
2. **Build one timed descent.** It sets up the car, camera, checkpoints and instant
   restart. It saves the fastest run so you have a ghost to chase.
3. **Race the corner three ways.** It brakes early, drifts through the bend, then
   rides the wall. It compares exit speeds and split times, tunes the grip and
   checks that a good line pays off without making a late turn impossible to save.
4. **Try to break the race.** Can the shortcut skip a checkpoint? Does restarting
   erase the best time? The agent fixes what it finds, replays the better build
   from a fresh start and hands it over with the controls and what it tested.

You can direct the details in your own words. **“I want to hear when the tires
start to slip”** gives the agent a cue for [sound design](skills/disciplines/audio-design/SKILL.md).
**“Make the sun glint off the back window as I turn”** points
[Game Visuals](skills/disciplines/game-visuals/SKILL.md) toward moving reflections.

<details>
<summary>Two more game prompts</summary>

**Lunar rescue** — I’ve got 32% oxygen left and the airlock is 46 meters away.
I can hear another explorer on the radio. Give me just enough air to turn back
for them if I’m clever with my jumps. Let me hear my breathing change.

**Rooftop courier** — I have until the last lantern goes out to deliver a letter.
Each roof crumbles behind me. Give me one button to jump and a second tap to
dash. Place the coins so I can read the fastest route without slowing down.

</details>

### How far should it go?

A pass is one change the agent tries and replays after the first playable build.
Changes it throws away count too. Name a setting (“use Overdrive”) or give a limit
in your own words.

| Effort | Improvement passes | What to spend them on |
|---|---|---|
| **Quick Play** | Up to 3 | Get the controls and retry right. |
| **Arcade** (default) | Up to 8 | Tune the challenge, art and sound. |
| **Overdrive** | Up to 16 | Compare routes, camera angles and pacing. |
| **Insane** | Up to 32 | Refine late play and performance in demanding scenes. |
| **Ultra** | No fixed count | Work across playable milestones and pick up where it left off. |

> Use Game Loop on my racing game. Make the last hairpin easier to read without
> changing the controls. Keep my times and save files. Stop after four passes or
> one hour, whichever comes first.

Your own limits always win. **Ultra** has no fixed pass count, so it can run for hours
and use many more tokens. Add a time or pass limit if you want one. Ultra is a Game Loop
setting. It isn't Codex's Ultra mode or your app's effort setting, and “ultra graphics”
only changes the look.

For a long run in Claude Code or Codex, start with `/goal` so the agent keeps going
between turns, for example
`/goal Game Loop has handed over a tested build of my racer, or stop after 3 hours`.
If the agent keeps its optional [journal](skills/workflows/game-loop/references/checkpoints.md),
it picks up from the last good build when you reopen the project (or tell it where the journal is).

[Start a game](#quick-start) · [How the agent chooses an engine](skills/workflows/game-loop/references/direction.md) ·
[Long sessions](docs/INSTALLATION.md#long-sessions) · [Browser playtests](skills/web-engines/web-game-playtest/SKILL.md)

## What you can ask

Describe the task in plain words. The agent usually starts with the skills in the
right column.

| You say | Where the agent starts |
|---------|-------------------------|
| "make me a game, surprise me" | `game-loop` |
| "make the water sparkle under the bridge" | `game-visuals` |
| "play my browser game on a phone and test restart" | `web-game-playtest` |
| "add a double jump to my Godot player" | `godot-2d-movement` + `platformer` |
| "make an inventory for my Unity RPG" | `unity-scriptableobjects` + `rpg` + `save-systems` |
| "build a 2D puzzle in Go with Ebitengine" | `game-loop` → `ebitengine-game` + `puzzle` |
| "add player movement to my Defold game" | `defold-core` + `input-systems` |
| "make a platformer in PICO-8" | `pico8-core` + `platformer` |
| "procedural dungeon roguelike in Godot" | `godot-tilemap` + `procedural-gen` + `roguelike` |
| "make a cohesive pixel-art player, enemies, and tiles" | `create-game-assets` + the detected engine importer |
| "how should I design save slots?" | `save-systems` |
| "publish my game on itch with butler" | `itch-publish` |

## How the router picks skills

The [router](router/SKILL.md) does three things on each request:

1. **Finds your engine** from files like `project.godot` or `*.uproject`, and keeps the
   version your project pins. In an empty folder it picks a stack it can run and test.
   A small browser game often needs no engine.
2. **Reads the request.** A whole game starts with Game Loop. A double-jump fix goes
   straight to movement and platformer guidance.
3. **Loads only what the step needs**, and reads more guides as the work calls for them.
   It uses connected editor tools or your project's tests when they're there.

[Routing table](router/references/routing-table.md) · [Trigger tests](evals/README.md)

### How we checked skill selection

We gave **410 requests** to three separate model sessions. Each one saw only the
skill names and descriptions and worked through the requests in batches. **96.85%**
of the skills they picked were the expected ones, and they found **99.21%** of the
skills each request needed. This tested the 3.0.0 descriptions, which were tuned on
most of these requests. Whether your app loads a skill without being asked depends on
the app.

Browser tests replay keyboard, mouse and touch input and catch runtime errors.
Journal tests check that a resumed run can recover its best build. We didn't run
tests inside the Unity Editor, Unreal Editor or Roblox Studio.

[Methods and results](evals/GAME-LOOP.md#routing-review) ·
[Design references from OpenAI, Anthropic and others](evals/GAME-LOOP.md#design-references) ·
[v2.0 results](evals/RESULTS.md) (a different method, so the numbers don't compare)

## Catalog

83 skills across 9 categories — each links to its `SKILL.md` below. Engine versions
are in the [version guide](docs/VERSION-SUPPORT.md).

### Engines

#### Godot — 16 ([`skills/godot/`](skills/godot/)) · Godot 4.8

| Skill | Scope |
|-------|-------|
| [`godot-gdscript`](skills/godot/godot-gdscript/SKILL.md) | GDScript 2.0: static typing, `@export`/`@onready`, `await`, porting 3.x code |
| [`godot-nodes-scenes`](skills/godot/godot-nodes-scenes/SKILL.md) | Scene tree, instancing, autoloads, checker for broken `res://` paths and uids |
| [`godot-signals-groups`](skills/godot/godot-signals-groups/SKILL.md) | Typed signals, `connect()` with Callables, event buses, groups |
| [`godot-2d-movement`](skills/godot/godot-2d-movement/SKILL.md) | `CharacterBody2D` platformer and top-down movement, slopes, one-way platforms, headless landing test |
| [`godot-tilemap`](skills/godot/godot-tilemap/SKILL.md) | `TileMapLayer`/`TileSet`: atlases, data layers, terrain autotiling, runtime `set_cell` |
| [`godot-physics`](skills/godot/godot-physics/SKILL.md) | Body and Area types (2D+3D), collision layers/masks, raycasts, Jolt |
| [`godot-ui-control`](skills/godot/godot-ui-control/SKILL.md) | `Control` nodes: anchors, containers, themes, focus, headless layout check |
| [`godot-animation`](skills/godot/godot-animation/SKILL.md) | `AnimationPlayer`, `AnimationTree` state machines, `AnimatedSprite2D`, `Tween` |
| [`godot-shaders`](skills/godot/godot-shaders/SKILL.md) | Godot shading language: `canvas_item`, `spatial` and particle shaders, headless compile check |
| [`godot-3d-essentials`](skills/godot/godot-3d-essentials/SKILL.md) | 3D cameras, lights, `WorldEnvironment`, materials, `GridMap`, headless scene check |
| [`godot-resources`](skills/godot/godot-resources/SKILL.md) | Custom `Resource` data, `.tres`, shared vs `duplicate_deep()`, threaded loading |
| [`godot-audio`](skills/godot/godot-audio/SKILL.md) | `AudioStreamPlayer` 2D/3D, buses, volume, looping, playback position for beat sync |
| [`godot-multiplayer`](skills/godot/godot-multiplayer/SKILL.md) | ENet, `@rpc`, `MultiplayerSpawner`/`MultiplayerSynchronizer`, two-instance headless test |
| [`godot-export`](skills/godot/godot-export/SKILL.md) | Export templates and presets, command-line export, web COOP/COEP headers |
| [`godot-csharp`](skills/godot/godot-csharp/SKILL.md) | C#/.NET in Godot: partial classes, `[Export]`/`[Signal]`, signals as events, GDScript interop |
| [`godot-gdscript-headless-testing`](skills/godot/godot-gdscript-headless-testing/SKILL.md) | GDScript tests with `godot --headless`, non-zero exit on failure, CI jobs |

#### Unity — 9 ([`skills/unity/`](skills/unity/)) · Unity 6.7 LTS and 6.3 LTS

| Skill | Scope |
|-------|-------|
| [`unity-csharp-scripting`](skills/unity/unity-csharp-scripting/SKILL.md) | `MonoBehaviour` lifecycle, serialization, `.meta`/GUID discipline, command-line compile and test checks |
| [`unity-input-system`](skills/unity/unity-input-system/SKILL.md) | Input System: `.inputactions`, action maps, `PlayerInput`, control schemes |
| [`unity-physics`](skills/unity/unity-physics/SKILL.md) | 3D and 2D physics: Rigidbody and Rigidbody2D, collisions, layers, raycasts, joints |
| [`unity-animation`](skills/unity/unity-animation/SKILL.md) | Animator: states and transitions, blend trees, Avatar Masks, root motion, humanoid IK |
| [`unity-scriptableobjects`](skills/unity/unity-scriptableobjects/SKILL.md) | `ScriptableObject` config assets, shared runtime variables, event channels |
| [`unity-tilemap-2d`](skills/unity/unity-tilemap-2d/SKILL.md) | Tile Palette, Tilemap Collider 2D with a Composite Collider, Rule Tiles, runtime `SetTile` |
| [`unity-navmesh`](skills/unity/unity-navmesh/SKILL.md) | AI Navigation: `NavMeshSurface` baking, `NavMeshAgent`, `NavMeshLink`, runtime rebakes |
| [`unity-build-pipeline`](skills/unity/unity-build-pipeline/SKILL.md) | Build and player settings, IL2CPP vs Mono, code stripping, scripted and CI builds, Addressables |
| [`unity-build-size`](skills/unity/unity-build-size/SKILL.md) | Build Report triage, uncompressed glTF/GLB textures, texture/audio import budgets, per-platform size levers (Web, Android, iOS, desktop, Steam) |

#### Unreal — 6 ([`skills/unreal/`](skills/unreal/)) · Unreal Engine 5.9

| Skill | Scope |
|-------|-------|
| [`unreal-blueprints`](skills/unreal/unreal-blueprints/SKILL.md) | Blueprint Classes vs the Level Blueprint, Event Graph, Cast, Interfaces, Event Dispatchers |
| [`unreal-cpp-gameplay`](skills/unreal/unreal-cpp-gameplay/SKILL.md) | C++ reflection (`UCLASS`/`UPROPERTY`), Gameplay Framework, GC-safe pointers, command-line builds |
| [`unreal-enhanced-input`](skills/unreal/unreal-enhanced-input/SKILL.md) | Input Actions, Mapping Contexts, `ETriggerEvent` bindings, remappable keys |
| [`unreal-behavior-trees`](skills/unreal/unreal-behavior-trees/SKILL.md) | Behavior Trees, Blackboards, EQS and StateTree: Observer Aborts, C++ `BTTask` nodes |
| [`unreal-niagara`](skills/unreal/unreal-niagara/SKILL.md) | Niagara systems, emitters, User parameters, spawning, bounds, GPU vs CPU sim |
| [`unreal-packaging`](skills/unreal/unreal-packaging/SKILL.md) | Shipping builds, cooking, pak/IoStore, `RunUAT BuildCookRun`, reading UAT and cook logs |

#### Ebitengine — 1 ([`skills/ebitengine/`](skills/ebitengine/)) · Ebitengine v2.10.7 · Go 1.25+

| Skill | Scope |
|-------|-------|
| [`ebitengine-game`](skills/ebitengine/ebitengine-game/SKILL.md) | Go 2D games: play-and-retry loop, input, pixel-art scaling, text, audio, tests, desktop, WASM and mobile builds |

#### Web engines — 7 ([`skills/web-engines/`](skills/web-engines/)) · Phaser 4.3 · PixiJS 8.23 · three.js r188

| Skill | Scope |
|-------|-------|
| [`web-game-playtest`](skills/web-engines/web-game-playtest/SKILL.md) | Play a browser game with real inputs, assert results and capture screenshots on desktop and touch |
| [`phaser-core`](skills/web-engines/phaser-core/SKILL.md) | Phaser 4.3 (and pinned 3.90): Game config, Scene lifecycle, loader, Phaser 3 to 4 migration |
| [`phaser-arcade-physics`](skills/web-engines/phaser-arcade-physics/SKILL.md) | Arcade Physics: bodies, velocity, gravity, colliders vs overlaps, groups, bullet pools |
| [`pixijs-rendering`](skills/web-engines/pixijs-rendering/SKILL.md) | PixiJS 8.23 for games: async init, `Assets`, `Container`/`Sprite` scene graph, pointer drag, v7 to v8 |
| [`threejs-scene-setup`](skills/web-engines/threejs-scene-setup/SKILL.md) | three.js r188 scene, camera, renderer, `setAnimationLoop`, resize, `OrbitControls`, `WebGPURenderer` |
| [`threejs-gltf-loading`](skills/web-engines/threejs-gltf-loading/SKILL.md) | glTF/GLB loading with DRACO, Meshopt and KTX2, `AnimationMixer` cross-fades, `SkeletonUtils` clones |
| [`threejs-materials-lighting`](skills/web-engines/threejs-materials-lighting/SKILL.md) | Standard, physical and unlit materials, lights, shadows, HDR environments, tone mapping |

#### Other engines — 13 ([`skills/other-engines/`](skills/other-engines/)) · Bevy · pygame · LÖVE · Defold · PICO-8 · Roblox

| Skill | Scope |
|-------|-------|
| [`bevy-ecs`](skills/other-engines/bevy-ecs/SKILL.md) | Bevy ECS: components, `Query`/`Commands` systems, schedules, States, observers, headless tests (Bevy 0.20) |
| [`pygame-core`](skills/other-engines/pygame-core/SKILL.md) | pygame-ce event-update-draw loop, delta time, `Surface`/`Rect`, sprite groups, headless tests (pygame-ce 2.5.8) |
| [`love2d-core`](skills/other-engines/love2d-core/SKILL.md) | LÖVE callbacks, `conf.lua`, fixed steps, crisp pixel-art scaling, `love.filesystem` saves (LÖVE 11.5) |
| [`defold-core`](skills/other-engines/defold-core/SKILL.md) | Defold collections, game objects, input focus, `msg.post`, factories, collection proxies, Bob builds (Defold 1.14.2) |
| [`pico8-core`](skills/other-engines/pico8-core/SKILL.md) | PICO-8 `.p8` carts: game loop, `btn`/`btnp`, map collision, `cartdata` saves, `#include`, token and character limits (PICO-8 0.2.7) |
| [`roblox-luau`](skills/other-engines/roblox-luau/SKILL.md) | Luau services, Instances, Script vs LocalScript vs ModuleScript, `task` library, typed Luau, selene and luau-lsp checks |
| [`roblox-datastores`](skills/other-engines/roblox-datastores/SKILL.md) | `DataStoreService`: load on join, save on leave and `BindToClose`, `UpdateAsync`, session locking, ordered leaderboards |
| [`roblox-ui`](skills/other-engines/roblox-ui/SKILL.md) | `ScreenGui`/`PlayerGui`, `UDim2` scaling, layouts, safe areas, StyleSheet, gamepad selection, touch controls |
| [`roblox-networking`](skills/other-engines/roblox-networking/SKILL.md) | Remote contracts, server authority, rate limits, hit validation, replication |
| [`roblox-characters`](skills/other-engines/roblox-characters/SKILL.md) | `CharacterAdded` lifecycle, `Humanoid`, R6/R15/custom rigs, respawn, Tools |
| [`roblox-physics`](skills/other-engines/roblox-physics/SKILL.md) | Assemblies, constraints, collision groups, `Raycast`/`Shapecast`, network ownership |
| [`roblox-studio-workflow`](skills/other-engines/roblox-studio-workflow/SKILL.md) | Safe edits to an existing place or Rojo project, proven with the right test mode or Studio MCP |
| [`roblox-simulator-economy`](skills/other-engines/roblox-simulator-economy/SKILL.md) | Simulator/tycoon/idle economy: cost curves, income per second, rebirth pacing, big numbers, paid-egg odds (Lune 0.11.2 calculator) |

### Disciplines — 16 ([`skills/disciplines/`](skills/disciplines/))

Cross-engine techniques for design and implementation.

| Skill | Scope |
|-------|-------|
| [`create-game-assets`](skills/disciplines/create-game-assets/SKILL.md) | Consistent game art: style guides, sprites, pixel art, tilesets, icons, textures, QA and licence records |
| [`game-visuals`](skills/disciplines/game-visuals/SKILL.md) | Plain-language art direction turned into lighting, reflections, particles and effects that suit the device |
| [`game-ai`](skills/disciplines/game-ai/SKILL.md) | Enemy and NPC AI: choosing FSM, BT, utility or GOAP; perception, steering, A* pathfinding |
| [`ai-behavior-trees-utility-ai`](skills/disciplines/ai-behavior-trees-utility-ai/SKILL.md) | Engine-neutral behavior tree and utility AI code: Blackboard, reactive composites, decorators, response curves |
| [`procedural-gen`](skills/disciplines/procedural-gen/SKILL.md) | Seeded RNG, dungeon layouts, wave function collapse, noise terrain, loot tables |
| [`dialogue-systems`](skills/disciplines/dialogue-systems/SKILL.md) | Branching dialogue with Ink, Yarn Spinner or a JSON graph: choices, conditions, variables, localization IDs |
| [`save-systems`](skills/disciplines/save-systems/SKILL.md) | What to serialize, slots and autosave, atomic writes, versioned migration |
| [`audio-design`](skills/disciplines/audio-design/SKILL.md) | Bus layout, decibel volume sliders, loudness, ducking, adaptive music, SFX variation |
| [`shader-programming`](skills/disciplines/shader-programming/SKILL.md) | How effects work (dissolve, outline, fresnel rim, post) in GLSL with HLSL equivalents |
| [`physics-tuning`](skills/disciplines/physics-tuning/SKILL.md) | Fixed timestep and interpolation, CCD against tunnelling, damping, solver iterations, layer matrices |
| [`level-design`](skills/disciplines/level-design/SKILL.md) | Player metrics, key and ability gating with a soft-lock check, blockouts, pacing |
| [`input-systems`](skills/disciplines/input-systems/SKILL.md) | Named actions, stick deadzones, buffered presses, rebinding with conflict checks |
| [`game-feel`](skills/disciplines/game-feel/SKILL.md) | Juice: trauma-based screen shake, hit-stop, eased tweens, squash & stretch, knockback |
| [`game-ui-ux`](skills/disciplines/game-ui-ux/SKILL.md) | HUD and menu rules: anchors, scaling, safe areas, gamepad focus, event-driven HUDs, accessibility minimums |
| [`camera-systems`](skills/disciplines/camera-systems/SKILL.md) | 2D follow with deadzone and look-ahead, third-person orbit, first-person look, split-screen |
| [`performance-optimization`](skills/disciplines/performance-optimization/SKILL.md) | Measure first: CPU- vs GPU-bound, then the biggest fix (draw calls, pooling, GC spikes) |

### Genres — 9 ([`skills/genres/`](skills/genres/))

Genre guides that build on the engine and discipline skills instead of repeating them.

| Skill | Scope |
|-------|-------|
| [`platformer`](skills/genres/platformer/SKILL.md) | Jump feel (coyote time, jump buffer, variable height, fall gravity), wall jumps, hazards, checkpoints, jump calculator |
| [`roguelike`](skills/genres/roguelike/SKILL.md) | Run structure, permadeath, meta-progression, seeded and daily runs, turn order, field of view |
| [`rpg`](skills/genres/rpg/SKILL.md) | Stats with a modifier stack, XP curves, damage formulas, items and equipment, quests |
| [`fps-shooter`](skills/genres/fps-shooter/SKILL.md) | Hitscan vs projectiles, time-to-kill, damage falloff, recoil, ADS sensitivity, lag-compensated hits |
| [`tower-defense`](skills/genres/tower-defense/SKILL.md) | Lane and maze pathing, wave pacing, targeting, armoured and flying counters, gold economy, wave-curve checker |
| [`card-game`](skills/genres/card-game/SKILL.md) | Cards as data with one effect interpreter, deck zones, trigger stack, seeded shuffles, roguelike deckbuilders |
| [`visual-novel`](skills/genres/visual-novel/SKILL.md) | Routes and endings, save-anywhere, backlog, skip-read-only, typewriter text (Ren'Py or any engine) |
| [`survival-crafting`](skills/genres/survival-crafting/SKILL.md) | Gathering, recipes and tech trees, carry weight, spoilage, needs, base building |
| [`puzzle`](skills/genres/puzzle/SKILL.md) | Match-3 cascades, Sokoban, unique-solution grids, exact undo, solver-checked levels |

### Workflows — 6 ([`skills/workflows/`](skills/workflows/))

| Skill | Scope |
|-------|-------|
| [`game-loop`](skills/workflows/game-loop/SKILL.md) | Turn an idea into a playable game, test and refine it, then replay the finished build. Can resume after a break. |
| [`game-jam`](skills/workflows/game-jam/SKILL.md) | Read the jam rules, scope to the clock, keep a cut list, check the build before submitting |
| [`prototype-fast`](skills/workflows/prototype-fast/SKILL.md) | Test a mechanic, decide what to keep, or scope a pitch slice |
| [`steam-publish`](skills/workflows/steam-publish/SKILL.md) | SteamPipe: depots, `app_build` scripts, `steamcmd` uploads, beta branches, SetLive, store review |
| [`itch-publish`](skills/workflows/itch-publish/SKILL.md) | `butler push` to channels, platform tags, HTML5 builds, `--userversion`, CI uploads |
| [`game-docs`](skills/workflows/game-docs/SKILL.md) | One-page GDD with a feature index and short per-feature notes, kept in sync with the code |

## Agent compatibility

Each skill is a folder with a `SKILL.md` file of instructions in the open
[Agent Skills](https://agentskills.io) format. Your agent lists the skills up front and
opens the full instructions only when a request needs them. The same skills work across
Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI, OpenCode and
[other supported agents](docs/COMPATIBILITY.md). Each app provides its own editing,
build and playtest tools.

Agent Skills is the format Anthropic launched as Claude Skills, and Windsurf (now Devin
Desktop), Cline, Kiro and Antigravity read it too. In Claude Code you can also install
everything as a [Claude Code plugin](docs/INSTALLATION.md#claude-code-plugin).

[Installation options](docs/INSTALLATION.md) · [Project folders and shortcuts](docs/COMPATIBILITY.md#where-each-agent-looks-for-skills)

## A focused change in an existing project

Here’s how a request in an existing project can use two skills. This is example output.
Your agent's wording will differ.

```text
> add a double jump to my player

Detected Godot (project.godot). Loading godot-2d-movement for the controller
and platformer for jump feel.
```

```gdscript
extends CharacterBody2D

@export var speed := 220.0
@export var jump_velocity := -380.0
@export var max_jumps := 2

var _jumps_left := max_jumps

func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity += get_gravity() * delta   # Godot 4.8 baseline
    else:
        _jumps_left = max_jumps

    if Input.is_action_just_pressed("ui_accept") and _jumps_left > 0:
        velocity.y = jump_velocity
        _jumps_left -= 1

    velocity.x = Input.get_axis("ui_left", "ui_right") * speed
    move_and_slide()
```

## Repository layout

```
skills/        83 specialized skills, grouped by engine / discipline / genre / workflow
router/        the master router skill (+ references/)
docs/          authoring standard, installation, compatibility
evals/         routing tests and results
templates/     SKILL.md template
scripts/       validate-skills.py, generate-site.py and tooling
tests/         regression tests for skills, code examples, tools and site
```

## Contributing

Contributions are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and the authoring standard
in [`docs/SKILL-FORMAT.md`](docs/SKILL-FORMAT.md). Every skill must pass the validator and the
[PR checklist](CONTRIBUTING.md#pr-checklist-the-rubric) before merge:

```bash
python scripts/validate-skills.py --strict
python scripts/run-trigger-evals.py --check
```

## Maintainer

[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
was created and is maintained by [Abhishek Barali](https://github.com/AbhishekBarali).

## License

[Apache-2.0](LICENSE). See [`NOTICE`](NOTICE) for attribution and trademark notes.
