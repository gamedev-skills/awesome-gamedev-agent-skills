# Version support

Last verified **2026-12-16** against the linked release sources. These baselines guide new
projects. Keep an existing project's declared engine version and lockfile unless the
user asks for migration. Individual skills record their API checks and test environments.
See [Game Loop verification](../evals/GAME-LOOP.md) for the checks run during this update.

| Stack | New-project baseline | Last verified | Detection / source |
|-------|----------------------|---------------|--------------------|
| Godot | 4.8 stable | 2026-12-16 | `project.godot`; [4.8-stable release](https://github.com/godotengine/godot/releases/tag/4.8-stable), [official archive](https://godotengine.org/download/archive/) and [stable docs](https://docs.godotengine.org/en/stable/) |
| Godot .NET | Godot 4.8 + .NET 10 SDK (desktop and Android) | 2026-12-14 | `.csproj`; [Godot C# basics](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html) and [.NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) |
| Unity | Unity 6.7 LTS / 6000.7 (6000.7.0f1, released 2026-12-09) for new projects. Unity 6.3 LTS / 6000.3 (6000.3.30f1, released 2026-12-03) stays supported for existing projects, until December 2027 | 2026-12-16 | `ProjectSettings/ProjectVersion.txt`; [6000.7.0f1 release notes](https://unity.com/releases/editor/whats-new/6000.7.0f1), [upgrade to Unity 6.7](https://docs.unity.com/en-us/engine/6000.7/manual/upgrade-guides/upgrade-guide-unity67), [6000.3.30f1 release notes](https://unity.com/releases/editor/whats-new/6000.3.30f1) and [Unity 6 support](https://unity.com/releases/unity-6/support) |
| Unreal Engine | 5.9 | 2026-12-16 | `*.uproject` · [5.9 release](https://forums.unrealengine.com/t/unreal-engine-5-9-released/2880274) and [release notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-9-release-notes?application_version=5.9) |
| Ebitengine | v2.10.7 / Go 1.25+ | 2026-12-16 | `go.mod`, `go.work` and `replace` directives; [v2.10.7 release](https://github.com/hajimehoshi/ebiten/releases/tag/v2.10.7), [toolchain requirement](https://github.com/hajimehoshi/ebiten/blob/v2.10.7/go.mod) and [API reference](https://pkg.go.dev/github.com/hajimehoshi/ebiten/v2@v2.10.7) |
| Phaser | 4.3 (4.3.0) | 2026-12-16 | `package.json` + lockfile; [v4.3.0 release](https://github.com/phaserjs/phaser/releases/tag/v4.3.0) and [3→4 migration](https://phaser.io/news/2026/04/migrating-from-phaser-3-to-phaser-4-what-you-need-to-know) |
| PixiJS | 8.23 (8.23.0) | 2026-12-16 | `package.json` + lockfile; [v8.23.0 release](https://github.com/pixijs/pixijs/releases/tag/v8.23.0) |
| three.js | r188 (npm 0.188.0) | 2026-12-27 | `package.json` + lockfile; [r188 release](https://github.com/mrdoob/three.js/releases/tag/r188) and [migration guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide#187--188) |
| Bevy | 0.20 (0.20.1) / Rust 1.97.1+ | 2026-12-16 | `Cargo.toml` + `Cargo.lock`; [v0.20.1 release](https://github.com/bevyengine/bevy/releases/tag/v0.20.1), [toolchain requirement](https://github.com/bevyengine/bevy/blob/v0.20.1/Cargo.toml), [Bevy 0.20](https://bevy.org/news/bevy-0-20/) and [migration guide](https://bevy.org/learn/migration-guides/0-19-to-0-20/) |
| pygame-ce | 2.5.8 | 2026-12-16 | Python dependency/lockfile; [2.5.8 release](https://github.com/pygame-community/pygame-ce/releases/tag/2.5.8) |
| LÖVE | 11.5 (12.0 not yet released) | 2026-12-16 | `conf.lua` / `main.lua`; [11.5 release](https://github.com/love2d/love/releases/tag/11.5) and [version history](https://love2d.org/wiki/Version_History) |
| Defold | 1.14.2 (examples built with Bob 1.14.2 and run on the 1.14.2 headless engine) | 2026-12-16 | `game.project` has no version key: the editor/`bob.jar` version the project is built with, `library.defold_min_version`; [stable release info](https://d.defold.com/stable/info.json), [1.14.2 release](https://github.com/defold/defold/releases/tag/1.14.2) and [Bob manual](https://defold.com/manuals/bob/) |
| PICO-8 | 0.2.7, which saves carts as `version 43` (examples run in the 0.2.7 Education Edition) | 2026-12-11 | `*.p8` cart: line 1 `pico-8 cartridge`, line 2 the cart version; [PICO-8 manual](https://www.lexaloffle.com/dl/docs/pico-8_manual.html) and [Education Edition](https://www.pico-8-edu.com) |
| Roblox | Rolling platform APIs (Creator Hub review 2026-11-30), Luau 0.750 | 2026-12-16 | Rojo project / place files; [Creator Hub](https://create.roblox.com/docs) and [Luau 0.750](https://github.com/luau-lang/luau/releases/tag/0.750) |

### Browser playtests

The optional `web-game-playtest` runner uses Playwright and Node.js. The browser suite
pins its development dependencies in [tests/web](../tests/web/package.json). Existing
projects can use their local Playwright installation.

### Roblox tools

| Tool | Version | Source |
|------|---------|--------|
| Rojo | 7.7.1 | [release](https://github.com/rojo-rbx/rojo/releases/tag/v7.7.1) |
| selene | 0.33.0 | [release](https://github.com/Kampfkarren/selene/releases/tag/0.33.0) |
| luau-lsp | 1.71.0 | [release](https://github.com/JohnnyMorganz/luau-lsp/releases/tag/1.71.0) |
| Lune | 0.11.2 | [release](https://github.com/lune-org/lune/releases/tag/v0.11.2) |

## Rules for version-sensitive work

1. Read the project version before proposing APIs.
2. Preserve the installed version and its package lock.
3. Never combine snippets from different engine majors or Bevy minor releases.
4. If the project is newer than the baseline above, say so and read the engine's release notes
   for the versions in between before trusting a skill's API details.
5. If migration is requested, read every intervening official migration guide and isolate the
   migration from unrelated feature work.
6. Run the engine/compiler/browser build that matches the project and verify the real output.

## Maintenance cadence

Review this table and search all skills for old baselines at least quarterly and whenever a covered
stack ships a stable/LTS release. A baseline update must include code review, routing/catalog
updates, primary-source links, and validator/tests—not a version-string-only change.
