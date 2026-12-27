---
name: performance-optimization
description: >
  Finds and fixes game frame-rate problems by measurement in Godot, Unity, Unreal or Roblox: CPU-
  vs GPU-bound, then the biggest fix (draw calls, pooling, GC spikes). Use for low FPS, stutter, a
  first-use hitch, or requests to optimize or profile. Not for build size (`unity-build-size`),
  physics jitter (`physics-tuning`) or network lag (`roblox-networking`, `godot-multiplayer`).
---

# Performance optimization

The loop: **set a budget, measure, find the one bottleneck, fix it, measure again, report the
numbers.** Reproduce the slow moment and find where the frame time goes before changing
anything. Keep what helps the player. The user can describe the symptom in their own words.

## When to use

- The frame rate is low or uneven, or a target (60 FPS desktop, 30 or 60 on mobile) is missed.
- Hitches: first-time effects, loading mid-game, periodic GC pauses, big fights.
- Choosing what to optimize, setting budgets, or adding a performance check to CI.

**Not this skill:** physics stability (`physics-tuning`), install or download size
(`unity-build-size`), network latency (`roblox-networking`, `godot-multiplayer`), shader maths
(`shader-programming`).

## Core workflow

1. **Turn the complaint into a number.** Target FPS gives the budget: 60 FPS is 16.67 ms, 30 is
   33.3 ms, 120 is 8.33 ms. Find a repeatable worst-case scene and save it (a test level, a
   recorded input, a fixed seed).
2. **Record the real baseline.** A 4 ms frame and a 15 ms frame can both show 60 FPS.
   For a second diagnostic run on desktop, compare with caps and VSync off if supported.
   Use Godot `--disable-vsync --max-fps 0`, Unity `QualitySettings.vSyncCount = 0` and
   `Application.targetFrameRate = -1` or Unreal `r.VSync 0` and `t.MaxFPS 0`. Restore
   the player's settings and verify the result at the intended cap.
3. **Profile a release-like build on target hardware.** Editor and debug builds add overhead
   and skip compiler optimization; use a Godot release export, a Unity Development build with
   the profiler attached, or an Unreal Development or Test build.
4. **Separate time spent working from time spent waiting.** Look at CPU and GPU timelines,
   including synchronization, stalls, frame caps and the cost of presenting. Timing one
   function on the CPU says little about GPU load. Fixing the side that isn't limiting
   changes nothing.
5. **Fix the single biggest cost**, preferring doing less work (cache, partition space,
   run less often) over polishing a hot line. Test one explanation at a time. For example,
   hold the particle count constant and cut the screen area each covers. If GPU time drops,
   inspect blending and overdraw. Next try fewer particles with similar coverage.
6. **Re-measure the same route on the same machine**, at least three runs each, and keep
   or revert on the numbers. A change smaller than the spread between runs is noise.
   For “keep the look”, capture before and after at play size. Compare the brightest
   accent, the player's outline and the busy moment in motion. Use `game-visuals` to
   find a cheaper treatment if the effect lost its character.
7. **Set budgets** per subsystem (Pattern 1) and per asset ([asset budgets](references/profiling-and-budgets.md#7-asset-budgets-prevent-regressions-at-the-source)) so the fix stays fixed, and add
   the frame-time check to CI where the engine allows it (Pattern 3 in Godot).
8. **Report** the hardware, build, scene, before and after typical frame time and slow
   frames (p95 or p99), the bottleneck and the fix. Say what was measured headless or in
   the editor and what still needs the user's device.

## Patterns

### 1. Frame budget split

```text
@60 FPS = 16.67 ms. The slower of CPU frame and GPU frame sets the frame rate.
Example sub-budgets: gameplay/scripts ~5 ms · physics ~3 ms · render submit ~4 ms · UI ~2 ms · slack.
Mobile: keep 20-30% headroom so the game survives thermal throttling.
```

### 2. Where each engine reports the split

```text
Godot 4.8     : Debugger > Profiler (script and physics), Visual Profiler (CPU vs GPU render time
                per pass), Monitors (FPS, draw calls, memory, pipeline compilations).
                Performance.get_monitor(TIME_PROCESS) is the worst frame of the last second in
                SECONDS, refreshed once a second; time frames yourself for per-frame spikes.
Unity 6.3 LTS : Profiler window + Frame Debugger. ProfilerRecorder on "CPU Main Thread Frame Time"
                and "GPU Frame Time" (release players need Frame Timing Stats in Player Settings).
Unreal 5.9    : stat unit (Frame / Game / Draw / RHIT / GPU), stat scenerendering (draw calls),
                Unreal Insights; `csvprofile frames=600` writes a CSV capture you can read.
Roblox        : MicroProfiler (Ctrl+F6 in Studio and the desktop client; mobile via its web UI).
# Game and Draw are CPU threads. Frame near Game or Draw points at that thread. GPU time
# tracks Frame anyway, so with Game and Draw well under Frame, suspect the GPU.
```

**Roblox:** profile on a mid-range phone, because a capped desktop hides the problem. With
Studio Assistant, Roblox's built-in `rbx-perf-profiling` (reads MicroProfiler captures) and
`rbx-scene-analysis` (rendering cost, memory, leaked instances) give real data; use
`roblox-studio-workflow` to run checks in Studio, `roblox-physics` for assembly and simulation
cost, and `roblox-networking` when "lag" means network delay rather than frame time.

### 3. Check a steady workload in Godot

Copy [frame_stats.gd](assets/frame_stats.gd) into a disposable test project with the
representative scene. Import it first. Keep a seed and input trace constant.

```sh
godot --headless --path . --import
godot --headless --fixed-fps 60 --path . --script res://frame_stats.gd -- res://levels/worst.tscn 600 16.67
```

`--fixed-fps 60` advances **simulation** by 1/60 s per step. The script still measures
wall time between process frames. It ignores 60 warm-up frames and takes the requested
sample count, then prints a `FRAME` summary. Exit 1 means p95 is over the ms budget, so
the script can gate CI. Exit 2 signals a bad argument or scene setup. Treat missing
output, errors in the log or an early exit as an incomplete run. Match the actual scene
workload. A menu or idle character can be much cheaper than an active level. On a shared
or busy machine, compare runs on that one machine only. In CI, set the budget well above
the local p95 so it catches big regressions, and re-measure locally when it fails.

This headless test catches changes in script and physics cost. It cannot establish GPU
time, first-use hitches or real frame pacing. For those, run a release export with
`--disable-vsync --max-fps 0 --print-fps` for frame times, and run the same scene from the
editor with the Visual Profiler for CPU and GPU ms. Record any target you couldn't test.

### 4. Object pooling (stop allocating and freeing in hot loops)

```gdscript
var _pool: Array[Node2D] = []                     # Node3D for 3D; both have `visible`
func acquire() -> Node2D:
    var n: Node2D = _pool.pop_back() if not _pool.is_empty() else bullet_scene.instantiate()
    n.set_process(true); n.visible = true
    return n
func release(n: Node2D) -> void:
    n.set_process(false); n.visible = false       # disable + hide; don't free
    _pool.append(n)
# Pre-warm at load. Also reset velocity, timers and signal connections on release.
```

### 5. Cut draw calls and state changes

```text
- Atlas textures and share materials so sprites and meshes batch.
- Identical meshes: GPU instancing (Unity; under URP/HDRP the SRP Batcher or GPU Resident Drawer
  takes over), MultiMesh/MultiMeshInstance (Godot), Instanced Static Mesh (Unreal).
- Static geometry: static batching (off by default in new Unity 6.7 projects; turn it on
  in Player Settings) or baking. Bake lighting that does not move.
- Overdraw: fewer large overlapping transparent and particle layers.
- Fill-rate bound: lower render resolution or scale (2x pixel ratio is 4x the pixels).
Measure main thread, render thread, draw calls and GPU ms. A win on one need not change all four.
```

### 6. Kill per-frame allocations (GC spikes are periodic hitches)

```csharp
// Unity 6.3 LTS. Steady state should be 0 B "GC Allocated In Frame".
void Update() {
    _hits = Physics.RaycastNonAlloc(ray, _hitBuffer);   // reuse a preallocated array
    for (int i = 0; i < _hits; i++) { /* ... */ }
}   // hit order is undefined and a full buffer may miss the nearest hit: size it, sort if needed
// No LINQ, string building or FindObjectsByType in Update. Cache references once.
// GDScript: reuse Arrays/Dictionaries instead of building new ones each _process.
```

## Gotchas

- **A fixed FPS reading hides changes.** Check work and wait time in ms on the same target.
- **Reading `TIME_PROCESS` every frame in Godot.** It is the worst frame of the last second,
  updated once a second, so per-frame samples repeat one value. Time frames directly.
- **Shader and pipeline compile hitches** the first time an effect, enemy or material appears,
  often gone on the second run because the driver cached it. Godot 4.4+: watch the pipeline
  compilation monitors, load features early and keep hidden instances of spawned effects in the
  scene. Unity 6: trace and warm PSOs with `GraphicsStateCollection` (experimental) or warm
  shader variants on older APIs. Unreal: PSO precaching and a bundled PSO cache.
- **A phone starts smooth and degrades.** Compare a sustained session on the same device
  against its first minute. Check thermal state, memory growth and work accumulating per round.
  An emulated phone viewport cannot establish thermal behavior.
- **Unity Android and iOS run at 30 FPS by default** (`targetFrameRate = -1`). Set
  `Application.targetFrameRate` deliberately before calling it a performance problem.
- **Fixing the wrong side.** CPU micro-optimizations do nothing for a GPU-bound frame, and the
  reverse.
- **Pooling everything.** Confirm that allocation or destruction costs matter first. A pool
  retains memory. Disable physics, callbacks and timers while instances are idle.
- **Unity "Enable GPU Instancing" with no effect** under URP/HDRP: the SRP Batcher takes
  precedence for compatible shaders. Check the Frame Debugger; for many identical meshes use the
  GPU Resident Drawer (Forward+, compute-capable APIs, not OpenGL ES).
- **Deep Profile or editor numbers reported as results.** Both distort timings; quote a build.
- **No budgets.** Without per-subsystem ms and asset ceilings, performance regresses quietly.
- **Optimizing a prototype** before it is fun or measured adds complexity that may be thrown away.

## References

- `references/profiling-and-budgets.md`: read when you need a per-engine profiler walkthrough,
  the CPU-vs-GPU triage steps, a generic pool with prewarm and overflow policy, batching and
  instancing rules per engine, allocation rules for C# and GDScript, do-less techniques (LOD,
  culling, time-slicing) or starting asset budgets.

## Related skills

- `physics-tuning`: fixed-step cost, sleeping bodies, broadphase layers.
- `shader-programming`: per-pixel cost of an effect; `godot-shaders` for Godot shader compiles.
- `godot-export`, `unity-build-pipeline`, `unreal-packaging`: building the release build you
  should profile.
- `procedural-gen`, `game-ai`: common CPU hotspots (generation, pathfinding) to defer or slice.

## Version notes

Godot and Unreal documentation reviewed 2026-12-14.

- Godot 4.8: `TIME_PROCESS` and `TIME_PHYSICS_PROCESS` are per-second maxima set in
  `main/main.cpp`; headless sleeps `low_processor_usage_mode_sleep_usec` per frame
  (`core/os/os.cpp`); CLI `--disable-vsync`, `--max-fps`, `--print-fps`. Pipeline
  precompilation and its monitors arrived in 4.4, the shader baker in 4.5
  (https://docs.godotengine.org/en/4.8/tutorials/performance/pipeline_compilations.html).
  The frame-time script was run on 4.7.2 and 4.8 headless.
- Unity 6.3: `targetFrameRate` defaults and the 30 FPS mobile default
  (https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/application/targetframerate);
  `GraphicsStateCollection` is experimental
  (https://docs.unity.com/en-us/engine/6000.3/manual/materials-and-shaders/shaders/shader-troubleshooting/shader-reduce-stalling/shader-prevent-stutter/shader-pso-trace-warming/shader-pso-introduction).
- Unreal: `stat unit` reading (https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine);
  PSO precaching (https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine);
  `csvprofile` (https://dev.epicgames.com/documentation/unreal-engine/csv-profiler?application_version=4.27;
  the page has no 5.x version, and `CsvProfile` is still listed in
  https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-console-commands-reference?application_version=5.9).
- Roblox: MicroProfiler shortcuts and mobile web UI
  (https://create.roblox.com/docs/performance-optimization/microprofiler.md); built-in
  Assistant skills `rbx-perf-profiling` and `rbx-scene-analysis`
  (https://create.roblox.com/docs/assistant/skills.md).
- RenderDoc 1.47 (2026-10-31), Tracy 0.15.0 (2026-11-05), Unity Project Auditor package 3.2.0
  (2026-11-03): GitHub releases and the Unity package registry.
