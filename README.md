<!-- markdownlint-disable MD033 MD041 -->

<a href="#game-loop">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/assets/awesome-gamedev-mobile.jpg">
    <img src="docs/assets/awesome-gamedev.jpg" width="100%" alt="Awesome GameDev Agent Skills. 82 skills, 12 engines, one install. Game interface mockups for a farm, downhill racer, dungeon crawler, platformer and railway builder.">
  </picture>
</a>

# Make a game with AI

**[Game Loop](#game-loop) is new in 3.0.** Give your coding agent one prompt.
It can be as short as **“Make me a game.”** Your agent can choose the engine,
build a playable version, try the controls and keep improving the game within
the limits you set.

**Already have a game?** Open your project and ask for a change. The [router](router/SKILL.md)
detects your engine and version, then picks the guides you need from
[82 game development skills across 12 engines](#catalog).

[**Make your first game**](#quick-start) · [How Game Loop works](#game-loop) ·
[Browse the skills](https://gamedev-skills.github.io/awesome-gamedev-agent-skills/) ·
[Installation guide](docs/INSTALLATION.md)

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills
```

Created and maintained by [Abhishek Barali](https://github.com/AbhishekBarali).

[![Latest release](https://img.shields.io/github/v/release/gamedev-skills/awesome-gamedev-agent-skills)](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/latest)
[![skills.sh installs](https://skills.sh/b/gamedev-skills/awesome-gamedev-agent-skills)](https://skills.sh/gamedev-skills/awesome-gamedev-agent-skills)
[![Engines checked](https://img.shields.io/badge/engines%20checked-2026--12--14-brightgreen)](docs/VERSION-SUPPORT.md)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Skills](https://img.shields.io/badge/skills-82%20%2B%20router-brightgreen)](skills/)
[![Format](https://img.shields.io/badge/format-Agent%20Skills-informational)](docs/SKILL-FORMAT.md)
[![Last commit](https://img.shields.io/github/last-commit/gamedev-skills/awesome-gamedev-agent-skills)](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commits/main)
[![Sponsor](https://img.shields.io/badge/sponsor-this%20project-ea4aaa)](#sponsors)

[Version guide](docs/VERSION-SUPPORT.md) · [How the router picks skills](#how-the-router-picks-skills)

## Sponsors

<!-- Featured sponsor first: one full-width banner (2:1 PNG, shown at width 820), not side by side
     with anything. Below it, centred: one open slot (your-product-here.svg, shown at width 640)
     linking to the sponsor email. When standard sponsors sign, they go in a two-per-row table of
     960x480 PNGs shown at width 380, and the open slot moves into that table. All banners live in
     docs/assets/sponsors/. -->
<p align="center">
  <a href="https://mable.gg/mcp?utm_source=agds&amp;utm_medium=sponsorship&amp;utm_campaign=agds_readme_2612&amp;ref=agds-sponsor">
    <img src="docs/assets/sponsors/mable.png" width="820"
         alt="Made a game? Publish on Mable and get players. Mable MCP: assets, publishing, players and analytics.">
  </a>
  <br>
  <sub>Sponsored · <a href="https://mable.gg/mcp?utm_source=agds&amp;utm_medium=sponsorship&amp;utm_campaign=agds_readme_2612&amp;ref=agds-sponsor">Mable</a></sub>
</p>

<p align="center">
  <a href="mailto:abhishekbarali6969@gmail.com?subject=Sponsoring%20awesome-gamedev-agent-skills">
    <img src="docs/assets/sponsors/your-product-here.svg" width="640"
         alt="Your product here: open monthly sponsor slot">
  </a>
  <br>
  <sub>Open slot · <a href="mailto:abhishekbarali6969@gmail.com?subject=Sponsoring%20awesome-gamedev-agent-skills">Become a sponsor</a></sub>
</p>

Want to reach game developers who build with AI coding agents? Email
[abhishekbarali6969@gmail.com](mailto:abhishekbarali6969@gmail.com?subject=Sponsoring%20awesome-gamedev-agent-skills).
Sponsor slots are monthly. Sponsored entries are labelled as sponsored and have no effect on which
skills the router picks.

## Contents

- [Quick start](#quick-start)
- [Game Loop](#game-loop)
- [What you can ask](#what-you-can-ask)
- [How the router picks skills](#how-the-router-picks-skills)
- [Catalog](#catalog)
- [Agent compatibility](#agent-compatibility)
- [Contributing](#contributing)

## Quick start

**Making your first game?** You can start without a terminal.

1. Download a starter for [**Codex**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/my-game-codex.zip)
   or [**Claude Code**](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/my-game-claude-code.zip).
2. Unzip it and open the **My Game** folder in that app.
3. Type `Make me a game. Surprise me.` Or describe your idea in your own words.

The folder includes Game Loop, Game Visuals and Web Game Playtest. For automatic
playtests, open it in an app that can run the game.
[Using ChatGPT, Claude or another tool?](docs/INSTALLATION.md#other-ways-to-start)

**Want the full library?** Run the command below in your project folder and choose
the skills and agents to install. The [skills CLI](https://github.com/vercel-labs/skills)
uses Node.js 22.20 or later.

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills
```

<details>
<summary>Install just the three starter skills in an existing project</summary>

With the skills CLI, keep the `-a` flags for the tools you use.

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills --skill game-loop game-visuals web-game-playtest -a codex -a claude-code -y
```

You can call `$game-loop` in Codex or `/game-loop` in Claude Code.

In Claude Code 2.1.275 or later, you can also install the starter as a plugin.

```text
/plugin install game-starter --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

Then try `/game-starter:game-loop make me a game`.

</details>

[Download Game Loop alone](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/game-loop.zip) ·
[All install options](docs/INSTALLATION.md) · [Agent compatibility](docs/COMPATIBILITY.md)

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

**If riding the barrier is faster than a clean drift, why learn to drift?**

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
<summary>Four more prompts inspired by the cover</summary>

**Farming sim** — I’ve got one watering can and a garden that wakes up at night.
Give every plant a different song. Let me hear when a row needs water.

**Platformer** — I’m a moth in a moonlit greenhouse. I can only fly in the dark.
Make me race the light from a swinging lantern.

**Dungeon crawler** — I’m a fox who casts spells by dodging. Give me three rooms
that teach three different ways to use the same move, without a tutorial.

**Railway builder** — Connect a mountain village before the snow sets in. Give me
one train, two passing loops and a timetable I can’t quite keep.

</details>

### How far should it go?

A pass is one improvement the agent tries and checks after the first playable build.
Pick a setting or give a limit in your own words.

| Effort | Improvement passes | What to spend them on |
|---|---|---|
| **Quick Play** | Up to 3 | Get the controls and retry right. |
| **Arcade** (default) | Up to 8 | Tune the challenge, art and sound. |
| **Overdrive** | Up to 16 | Compare routes, camera angles and pacing. |
| **Insane** | Up to 32 | Refine late play and performance in demanding scenes. |
| **Ultra** | No fixed count | Work across playable milestones and resume from checkpoints. |

> Use Game Loop on my racing game. Make the last hairpin easier to read without
> changing the controls. Keep my times and save files. Stop after four passes or
> one hour, whichever comes first.

Your limits come first. “Ultra graphics” describes the look. **Ultra effort** opts
into longer work and can use substantially more tokens. Your app controls runtime,
tool access and account limits. A [checkpoint](skills/workflows/game-loop/references/checkpoints.md)
lets the agent pick up from the last good build when you reopen the project.

[Start a game](#quick-start) · [How the agent chooses an engine](skills/workflows/game-loop/references/direction.md) ·
[Long sessions](docs/INSTALLATION.md#long-sessions) · [Browser playtests](skills/web-engines/web-game-playtest/SKILL.md)

## What you can ask

With the full catalog, these are likely starting points.

| You say | Where the agent starts |
|---------|-------------------------|
| "make me a game, surprise me" | `game-loop` |
| "make the water sparkle under the bridge" | `game-visuals` |
| "play my browser game on a phone and test restart" | `web-game-playtest` |
| "add a double jump to my Godot player" | `godot-2d-movement` + `platformer` |
| "make an inventory for my Unity RPG" | `unity-scriptableobjects` + `rpg` + `save-systems` |
| "build a 2D puzzle in Go with Ebitengine" | `game-loop` → `ebitengine-game` + `puzzle` |
| "add player movement to my Defold game" | `defold-core` + `input-systems` |
| "procedural dungeon roguelike in Godot" | `godot-tilemap` + `procedural-gen` + `roguelike` |
| "make a cohesive pixel-art player, enemies, and tiles" | `create-game-assets` + the detected engine importer |
| "how should I design save slots?" | `save-systems` |
| "publish my game on itch with butler" | `itch-publish` |

## How the router picks skills

The [router](router/SKILL.md) starts with the project and the request. It checks files like
`project.godot` or `*.uproject` and preserves the project's pinned version. In a new folder
it can choose a stack the agent can run and test. A small browser game often needs no engine.

A full game starts with Game Loop. A double-jump fix can start directly with movement
and platformer guidance. The agent reads specialist instructions when the work calls
for them. It can use connected editor tools or a project's existing tests.

[Routing table](router/references/routing-table.md) · [Trigger tests](evals/README.md) ·
[v2.0 benchmark](evals/RESULTS.md)

### How we checked skill selection

We ran **410 different requests** through three rounds of routing tests.
Across those rounds, **96.85%** of the skills selected matched the expected
choices, and the selectors found **99.21%** of the expected skills. These figures
measure how well the skill descriptions guide selection.

Separate browser tests replay keyboard, mouse and touch input and catch runtime
errors. Checkpoint tests verify that a resumed session can recover a working build.

[Methods and results](evals/GAME-LOOP.md#routing-review) ·
[Design references from OpenAI, Anthropic and others](evals/GAME-LOOP.md#design-references)

## Catalog

82 skills across 9 categories — each links to its `SKILL.md` below.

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

#### Unity — 9 ([`skills/unity/`](skills/unity/)) · Unity 6.3 LTS (6000.3)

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

#### Web engines — 7 ([`skills/web-engines/`](skills/web-engines/)) · Phaser 4.3 · PixiJS 8.23 · three.js r187

| Skill | Scope |
|-------|-------|
| [`web-game-playtest`](skills/web-engines/web-game-playtest/SKILL.md) | Play a browser game with real inputs, assert results and capture screenshots on desktop and touch |
| [`phaser-core`](skills/web-engines/phaser-core/SKILL.md) | Phaser 4.3 (and pinned 3.90): Game config, Scene lifecycle, loader, Phaser 3 to 4 migration |
| [`phaser-arcade-physics`](skills/web-engines/phaser-arcade-physics/SKILL.md) | Arcade Physics: bodies, velocity, gravity, colliders vs overlaps, groups, bullet pools |
| [`pixijs-rendering`](skills/web-engines/pixijs-rendering/SKILL.md) | PixiJS 8.23 for games: async init, `Assets`, `Container`/`Sprite` scene graph, pointer drag, v7 to v8 |
| [`threejs-scene-setup`](skills/web-engines/threejs-scene-setup/SKILL.md) | three.js r187 scene, camera, renderer, `setAnimationLoop`, resize, `OrbitControls`, `WebGPURenderer` |
| [`threejs-gltf-loading`](skills/web-engines/threejs-gltf-loading/SKILL.md) | glTF/GLB loading with DRACO, Meshopt and KTX2, `AnimationMixer` cross-fades, `SkeletonUtils` clones |
| [`threejs-materials-lighting`](skills/web-engines/threejs-materials-lighting/SKILL.md) | Standard, physical and unlit materials, lights, shadows, HDR environments, tone mapping |

#### Other engines — 12 ([`skills/other-engines/`](skills/other-engines/)) · Bevy · pygame · LÖVE · Defold · Roblox

| Skill | Scope |
|-------|-------|
| [`bevy-ecs`](skills/other-engines/bevy-ecs/SKILL.md) | Bevy ECS: components, `Query`/`Commands` systems, schedules, States, observers, headless tests (Bevy 0.20) |
| [`pygame-core`](skills/other-engines/pygame-core/SKILL.md) | pygame-ce event-update-draw loop, delta time, `Surface`/`Rect`, sprite groups, headless tests (pygame-ce 2.5.8) |
| [`love2d-core`](skills/other-engines/love2d-core/SKILL.md) | LÖVE callbacks, `conf.lua`, fixed steps, crisp pixel-art scaling, `love.filesystem` saves (LÖVE 11.5) |
| [`defold-core`](skills/other-engines/defold-core/SKILL.md) | Defold collections, game objects, input focus, `msg.post`, factories, collection proxies, Bob builds (Defold 1.14.2) |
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
| [`game-visuals`](skills/disciplines/game-visuals/SKILL.md) | Describe the look you want. Match lighting, reflections, particles and effects to the device. |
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

Compositional templates that orchestrate engine + discipline skills; they never re-teach
primitives.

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
| [`game-loop`](skills/workflows/game-loop/SKILL.md) | Turn an idea into a playable game, test and refine it, then replay the finished build. Includes resumable checkpoints. |
| [`game-jam`](skills/workflows/game-jam/SKILL.md) | Read the jam rules, scope to the clock, keep a cut list, check the build before submitting |
| [`prototype-fast`](skills/workflows/prototype-fast/SKILL.md) | Test a mechanic, decide what to keep, or scope a pitch slice |
| [`steam-publish`](skills/workflows/steam-publish/SKILL.md) | SteamPipe: depots, `app_build` scripts, `steamcmd` uploads, beta branches, SetLive, store review |
| [`itch-publish`](skills/workflows/itch-publish/SKILL.md) | `butler push` to channels, platform tags, HTML5 builds, `--userversion`, CI uploads |
| [`game-docs`](skills/workflows/game-docs/SKILL.md) | One-page GDD with a feature index and short per-feature notes, kept in sync with the code |

## Agent compatibility

<details>
<summary>Claude Code commands for the full catalog and individual bundles</summary>

Choose the full catalog or just the bundles you use. The full catalog includes the
starter and router. Installing the same skill under multiple plugins can duplicate
entries in the skill list.

```text
/plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install router --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install godot --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install unity --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install unreal --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install ebitengine --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install web-engines --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install other-engines --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install disciplines --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install genres --marketplace gamedev-skills/awesome-gamedev-agent-skills
/plugin install workflows --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

On older releases use the [two-step plugin install](docs/INSTALLATION.md#claude-code-plugin--recommended).

</details>

Every skill here is a plain `SKILL.md` folder in the [Agent Skills](https://agentskills.io) open
standard — the format Anthropic launched as Claude Skills — metadata plus a Markdown playbook the
agent reads on demand.

The same file loads **natively** across the ecosystem: Claude Code, Claude, Cursor, Windsurf,
Cline, OpenAI Codex, Gemini CLI, GitHub Copilot, Kiro, Antigravity, VS Code, and
[many more](https://agentskills.io/clients). Oh My Pi (omp) reads the same format natively as
well. There are no editor-specific rule files to maintain
and nothing to convert.

**Install with one command.** The universal CLI detects your agent and writes the skills to the
right place:

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills
```

**Or copy by hand.** Drop a skill's `<name>/` folder into your agent's skills directory:

| Agent | Skills directory |
|-------|------------------|
| Claude Code | `.claude/skills/` |
| Codex · Gemini CLI · GitHub Copilot · Antigravity | `.agents/skills/` _(shared path)_ |
| Cursor | `.cursor/skills/` _(also reads `.agents/skills/`)_ |
| Windsurf | `.devin/skills/` _(also reads `.windsurf/skills/`)_ |
| Cline | `.cline/skills/` |
| Kiro | `.kiro/skills/` |
| Oh My Pi (omp) | `.omp/skills/` _(also reads `.agents/skills/`)_ |

The exact per-agent paths, triggers, and the handful of optional fields that vary by agent are in
[`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md).

## A focused change in an existing project

Here’s how a request in an existing project can use two skills.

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
skills/        82 specialized skills, grouped by engine / discipline / genre / workflow
router/        the master router skill (+ references/)
docs/          authoring standard, installation, compatibility
templates/     SKILL.md template
scripts/       validate-skills.py, generate-site.py and tooling
tests/         regression tests for skills, code examples, tools and site
```

## Contributing

Contributions are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and the authoring standard
in [`docs/SKILL-FORMAT.md`](docs/SKILL-FORMAT.md). Every skill must pass the validator and the
rubric before merge:

```bash
python scripts/validate-skills.py --strict
python scripts/run-trigger-evals.py --check
```

## Maintainer

[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
was created and is maintained by [Abhishek Barali](https://github.com/AbhishekBarali).

## License

[Apache-2.0](LICENSE). See [`NOTICE`](NOTICE) for attribution and trademark notes.
