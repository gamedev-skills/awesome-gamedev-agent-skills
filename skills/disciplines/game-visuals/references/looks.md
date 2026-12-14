# Art direction in play

Let the player's description supply the goal. These examples show possible decisions,
not presets. Start with the most revealing corner of the game.

## “Like the first evening after the rain”

Try a cool ambient sky, a few warm windows and wet patches that break up the reflections.
Use one dry surface as a reference. Vary roughness across puddle edges. Raindrops can
disturb only the nearby water. For stylized 2D art, align a broken vertical reflection
with a lit window, tether the highlights to the world and keep distant ones quieter.

Pan until the window leaves the frame. A suddenly missing reflection suggests a
screen-space limit. A streak that slides along with the player may use screen coordinates
instead of the water's. Check both the look and the route to the next doorway.

## “A magical forest, but I get lost”

Give each kind of light a purpose. Pools of warm light can mark the route. Small cool
motes can drift sideways in shade. A rare bright glint may signal something collectible.
If everything sparkles, the player loses the distinction. Try making the background
darker and quieter first. Check with color removed. The path still needs value contrast
and a recognizable shape.

A drifting mote needs a lifetime, a little variation in speed and a fade. A glint can
live on an edge and brighten at a particular angle. A burst belongs to an event and
should end before the next decision. During fast pickups, check the last item as carefully
as the first. A particle pool or intensity cap can keep the action readable.

## “I want it to feel enormous”

Try a human-scale landmark, a foreground edge sliding past the camera, a middle-distance
silhouette and a far shape softened by atmospheric perspective. Keep the horizon and
object scale coherent. In a side scroller, separate layers by their parallax speed. In
3D, inspect the field of view, distance haze and contact with the ground. Watch in motion.
A perfectly sharp distant mountain moving at the same speed as a nearby fence flattens
the scene.

## “I can see the sun coming through the trees”

Separate the light on the ground from the beams in the air. Animate dappled patches with
moving foliage shadows, a projected mask or a painted pattern. Shafts need something
that scatters light, like mist. Try local volumes or a few soft, occluded shapes in a
2D scene. Move behind a trunk and check that a bright shaft doesn't paint over it.

## “Everything smears when I turn”

Compare the same turn slowly, rapidly and with the camera still. Trails behind thin
moving objects can come from temporal reconstruction, missing motion vectors or deliberate
motion blur. Compare one setting at a time. If only the background shimmers, inspect
texture minification and specular aliasing. If the entire frame jumps at intervals,
measure frame pacing with `performance-optimization`. A sharper still can make motion worse.

## “Make it feel fast, but I get dizzy”

Try streaks in the world, close foreground objects, a stronger engine note or a trailing
scarf before adding shake, heavy blur or sudden field-of-view changes. Keep the horizon
stable and the next turn readable. Compare a fast corner with reduced motion enabled.

## “An indie game with a handmade look”

Choose a medium and repeat its rules in the world, UI and feedback. A paper scene might
use cut edges, visible fibers, slight offsets between layers and short shadows in one
direction. A pixel scene might use an intentional base resolution, coherent sprite
scale, nearest filtering and limited animation poses. Test a slow diagonal pan for
uneven scrolling. “Indie” alone says little about the medium. The premise can supply it.

## “I want a high-end look on an older phone”

Build a representative view at the intended play size. Compare the warm scene with and
without the most expensive effect. For a 60 fps target, about 16.7 ms covers the whole
frame. At 30 fps it's about 33.3 ms. Measure several steady passes, including the busy
moment. Compare typical and slow frames and inspect the device's GPU timing if available.
A desktop browser resized to phone dimensions establishes layout, not thermal behavior.

If the effect is costly, keep the visual promise. Cache indirect color in art or a bake,
update a reflection less frequently, draw particles in a smaller region or cut a layer
that contributes little at normal speed. Replay on the same route. If explicit hardware
ray tracing was required, keep the fallback labeled separately and report the missing
device check.

## A useful handoff

“Lanterns now cast warm patches on the dock. Their broken reflections follow the ripples
as the boat turns. I used a mirrored drawing for the water. I checked the dock turn
with keyboard and simulated phone touch in Chrome. I couldn't measure an actual phone.”
