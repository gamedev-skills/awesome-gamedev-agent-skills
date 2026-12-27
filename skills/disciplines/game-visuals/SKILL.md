---
name: game-visuals
description: >
  Turns everyday requests for a game's look into lighting, materials, particles
  and rendering choices. Use for "make it feel rainy", "sparkles in the air",
  "wet streets that reflect the signs", light bouncing off walls, cinematic
  atmosphere, global illumination or ray-traced reflections on a target device.
  Not for drawing new assets (create-game-assets), shader math (shader-programming),
  or a known engine API fix such as a broken Niagara emitter (unreal-niagara).
---

# Game Visuals

Work from what the player should notice. The user can describe a feeling, an image or
something that bothers them. Take care of the technical choices, then check the result
in play. Keep the explanation as simple or technical as their request.

## Read the scene

Look at the existing game, art direction, camera, lighting and target device. Find the
moment where the effect matters. Choose a visible change and a way to judge it. A wet
street might need a broken streak of reflected red under each sign that moves as you
turn. The road markings should still guide the player.

A phrase like “that global elimination thing where the red wall lights the room” points
to **global illumination** (GI). In a discussion of tournament rules, elimination means
something else. Let context resolve slips. If a detail is still open, try a reversible
sample. A user who says “make it sparkle” doesn't need to choose a render pipeline.

## Match the words to the effect

| What they might say | What to try | What to watch |
|---|---|---|
| “Make it sparkle” | Glints that follow the viewing angle on metal, fleeting highlights along water ripples, or luminous motes drifting in air. A reward can use a short burst at the instant of collection. | Does it belong to the surface, float in space or confirm an action? Does it compete with a real pickup? |
| “The floor sparkles when I move. Fix it.” | Suspect aliasing. Inspect fine normal maps, texture filtering, subpixel edges and bright reflections during a slow pan. | Unwanted crawling should subside without smearing fine detail. |
| “I want light from the window to fill the room” | Try indirect light from nearby surfaces, baked or dynamic. Compare the shadowed side of an object and a neutral wall near a colored one. | Raising exposure also changes the window. Check highlight detail and corners for leaks. |
| “I want that ray-traced look” | Identify the cue in the reference. It could be soft contact shadows, a clear mirror, rough reflections or color bouncing between surfaces. | Check reflections as the source leaves view and shadows as an object moves. |
| “The neon should light up the alley” | Emissive lettering, a restrained halo and colored light on the pavement. | Turn off the halo. The ground should still pick up light. |
| “It all looks like plastic” | Vary roughness at the right scale. Check metal versus paint, environment reflections, texture color space and light size. | Compare the shapes of highlights at a grazing angle. |
| “Make it cinematic” | Start with composition, a light source with a reason to be there, layered depth, controlled values and a focal silhouette. | Move the camera. Keep the player and upcoming hazards clear. |
| “Make it crisp, like 4K” | Check output size, render scale, texture detail, filtering, UI scaling and motion clarity separately. | Read the actual frame dimensions. Look for shimmer and ghost trails in motion. |

For a specific engine, consult [lighting and effects by renderer](references/renderers.md).
For brief, concrete comparisons, see [art direction in play](references/looks.md).

## Choose the technique

Honor an explicit technical requirement. If they ask for hardware ray tracing, verify
that the device, graphics API, engine and active settings support it, and that the effect
actually runs. If blocked, describe the gap and distinguish any preview or fallback.
When they ask for the look, use the approach that best serves the art, pace and device.
Keep the project's renderer unless a change is requested. A lighting feature can have
a very different cost from a painted reflection.

## Verify

Compare the same route with and without the change. Keep camera, exposure, time of day
and seed comparable. Inspect a still, slow pan and busy moment at play size. Try another
angle and the least capable available target. Check frame time, visual clarity and any
new errors. Use the project's capture tools, an editor connection or `web-game-playtest`.
If the brief includes a slowdown, use `performance-optimization` to isolate its cause.
Report what was seen, the target tested and any missing device or renderer check.

## Gotchas

- **The effect makes everything louder.** Confine the brightest accents to a few places.
  Try a quieter background before raising particle count or bloom.
- **It looks great until the camera turns.** Screen-space techniques lose information
  beyond the frame. Test a probe, planar reflection or other supported fallback.
- **It looks expensive but feels slow.** Compare frame times on the same device. Reduce
  overdraw, effect resolution or update frequency where the player notices it least.
- **A cue disappears with effects reduced.** Keep a stable shape, sound or motion cue.
  Avoid rapid, high-contrast flashes. Respect motion and accessibility settings.

## Version notes

Reviewed 2026-12-14. Check the installed version and actual rendering path before using
the engine-specific examples. The light study uses Canvas 2D and runs without a server.
