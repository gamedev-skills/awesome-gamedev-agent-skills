# Choosing tools and art

Start with the experience the user wants to have. These are options when the direction is
open. Existing projects, named engines, target hardware and delivery requirements come first.

## From a blank folder

| What matters | A reasonable starting point | First risk to test |
|---|---|---|
| Double-click one file, share a tiny game | Inline HTML, SVG or Canvas and Web Audio | Open offline, play without a server, unlock sound on first interaction |
| Play on phones and laptops | Responsive web game. Phaser for a scene or physics-heavy 2D game, PixiJS for custom 2D rendering | Hit areas, touch vs scrolling, orientation and frame time on the smallest target |
| A 3D link anyone can open | three.js with the project's bundler or local assets | Camera, controls, loading budget and support on target devices |
| An editable 2D or 3D game project | An available engine such as Godot or Unity | Can you run the editor or headless tests, import assets and produce the requested build? |
| A detailed cinematic 3D environment on PC | Unreal when the editor, hardware and delivery target fit. Consider an existing Unity or Godot pipeline too | Get a player through one lit, fully dressed area and measure it before expanding |
| A game inside a specific platform, language or engine | The platform's own workflow, e.g. Roblox Studio or Ebitengine for Go | Prove the actual play and delivery path early |

Pick the smallest set of tools that can realize the strongest idea. If the user asks for
Unreal and the editor is missing, keep the Unreal project, test what is available and name
the unverified editor steps. For a general request with no fixed engine, choose the option
that gets the player to a working build. Avoid large downloads, new accounts and paid tools
unless authorized.

If installed, `router` can disambiguate an existing project. Once you have a direction, use
the matching engine skill for a specific problem or a discipline such as `game-feel`,
`level-design` or `create-game-assets` for the current pass. Skip any that add no value.
An engine-native editor bridge can often run and inspect play directly.

## Plan a larger game

Test the part most likely to change your choice of engine, controls or art pipeline.
For a downhill racer, try one hairpin at speed. Compare a clean line, a controlled
slide and holding the throttle against the barrier. Record entry speed, exit speed
and time to the next gate. If scraping the wall wins, check the collision response
before dressing the track. A late recovery should still feel possible. Retest on a
different corner, then check that the ghost and saved best time survive a restart.

- **Find the right scale.** A phone game shared by link may need a short download,
  simple materials and thumb controls. A desktop racer might justify a larger map,
  controller support and tire sounds that track the loss of grip.
  Preserve the user's chosen platform. Spend the available budget on what matters in play.
- **Make the next area cheaper to build.** Where it helps, separate authored routes,
  tuning and assets from the code that runs them. Try a second area with different
  timing and sight lines. Let a real difference justify the abstraction.
- **Keep the world coherent.** Reuse scale, material response, camera rules and sound
  cues. Check the busiest view, a scene transition, a retry and a save loaded after
  restart. Carry remaining content, asset sources and known performance risks into
  the next milestone.

## Understand what they mean

Listen for the change the player wants to feel or see. Use the game to resolve ambiguity,
make a reversible choice and check it. Keep the technical translation in the work unless
the user wants an explanation.

| Their words | A useful experiment |
|---|---|
| “The room should pick up the red of that carpet” | Try indirect light or baked color bounce. Global illumination describes that light transport. Compare a neutral wall in shadow at fixed exposure. |
| “Ray-traced look” | Look for what matters in the reference, such as wet reflections, soft contact shadows or bounced light. Choose an affordable method. For an explicit hardware ray tracing requirement, verify active support or state the gap. |
| “The coins need to sparkle” | Test a glint while idle and a burst on collection separately. If the issue is *unwanted* sparkle during a pan, investigate aliasing instead. |
| “It feels floaty” | Watch takeoff, time at the apex, falling and landing. Compare a faster descent against a clearer landing sound and pose. |
| “My taps feel late” | Check input, state change and displayed response separately. Look for a delayed animation, missing input buffer or a frame stall. |
| “It feels empty” | Follow the first route. Try a moving landmark, an audible change or a decision where the player currently waits. |
| “Make it relaxing” | Try less time pressure, reversible mistakes and sounds that fade gently. Check whether a new player can explore without a costly failure. |

## Translate a look into a game

- **“Ultra-realistic.”** Pick a moment the camera gets close to. Establish believable scale,
  lighting, materials, movement and contact with the ground. Check a shadow or reflection in
  motion. Test detail against input latency at the requested resolution. If the target is
  4K, check actual output dimensions and the internal render scale.
- **“Indie” or “cozy.”** Look for a distinctive shape, motion or sound that belongs to this
  particular world. Make the important state changes clear with the sound off, too.
- **“Surprise me.”** Try a few very different ideas in your head. Pick one with an unusual
  player decision or payoff you can actually deliver. A single compelling interaction is
  a good reason to cut two ordinary features.

Use the project's art first. Choose a suitable medium, from hand-authored shapes and
procedural animation to original generated imagery, licensed packs or DCC-made models.
Compare a representative piece in a real gameplay frame before expanding the set. Preserve
sources, licenses and credits for incorporated assets. A tiny self-contained game can
document original code-drawn art and synthesized sound in source comments.

Judge at normal play size. Can the player spot the next opportunity while everything is
moving? If a dramatic effect hides the next action, solve that before adding more detail.
