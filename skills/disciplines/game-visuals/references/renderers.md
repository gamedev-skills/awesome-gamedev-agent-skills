# Lighting and effects by renderer

Use the row for the running project. Verify it in the build the player opens. An editor
preview may use another quality level or graphics API. Sources checked 2026-12-14
(three.js 2026-12-27).

## Contents

- [What actually provides the light?](#what-actually-provides-the-light)
- [Unreal Engine](#unreal-engine-59)
- [Unity](#unity-63-lts)
- [Godot](#godot-48)
- [Browser and 2D games](#browser-and-2d-games)
- [Roblox Studio](#roblox-studio)

## What actually provides the light?

- A surface can **look bright** through its material. Bloom spreads bright pixels into a
  halo. To **light something else**, use an actual light, supported indirect lighting or
  a deliberately painted contribution. Check the receiver with bloom disabled.
- **Global illumination** models indirect light. It can be precomputed, updated at
  runtime or approximated. **Ray tracing** is a way to find what a ray hits. It can
  contribute to reflections, visibility, shadows or GI. One effect doesn't prove another.
- A reflection probe samples a captured environment. A planar reflection can draw a
  mirrored camera for a flat surface. Screen-space reflections use what's on screen.
  A scene trace can reach off-camera geometry represented by its acceleration structure.
  Choose by what must stay visible while the camera moves.

## Unreal Engine 5.9

Inspect the active rendering path, Dynamic Global Illumination Method, Reflection Method,
scalability settings and any post-process volume overrides. Lumen can use screen traces
with software distance-field tracing or hardware ray tracing. A Lumen checkbox alone
doesn't establish hardware RT. Verify the project's RHI, device support, ray tracing
settings and active passes in a GPU capture. Check the Lumen Scene and Surface Cache
views for missing coverage before raising quality.

Lumen is incompatible with Forward Shading. Enabling Lumen GI hides precomputed static
lighting contributions. Keep an existing baked setup when that suits the target.
Tiny, very bright emissive objects can produce noise. A controlled practical light can
give a steadier pool of light. For particles use `unreal-niagara`. Check bounds and
overdraw at the busiest camera angle.

[Technical details](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine?application_version=5.9)
· [GI and reflections](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine?application_version=5.9)
· [Hardware tracing](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-ray-tracing-in-unreal-engine?application_version=5.9)

## Unity 6.3 LTS

Check the pipeline asset for the active quality tier and its renderer. In URP, try
baked indirect light, probes and a limited set of direct lights for a static room.
Use a URP 2D Renderer, compatible lit sprite material and Light 2D for responsive
sprite lighting. Verify which sprites and sorting layers receive the light.

HDRP provides built-in ray-traced reflections and GI. In HDRP 17.3 these require the
supported Windows Editor or Player running DirectX 12 and compatible hardware. Check
the HDRP asset, camera frame settings and volume overrides. Built-in and URP lack
these built-in ray-traced effects. Avoid a disruptive pipeline migration for an open
request such as “warmer light”.

[Pipeline comparison](https://docs.unity3d.com/6000.3/Documentation/Manual/render-pipelines-feature-comparison.html)
· [URP 2D lights](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/Lights-2D-intro.html)
· [HDRP ray tracing](https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.3/manual/Ray-Tracing-Getting-Started.html)

## Godot 4.8

Check the actual rendering method and platform overrides. Reflection probes work across
renderers. For a static room, consider `LightmapGI`. Compatibility can display baked
lightmaps. Baking needs suitable rendering hardware. `VoxelGI`, SDFGI, screen-space
reflections and volumetric fog need Forward+. On Mobile or Compatibility, test probes,
baked light and simpler fog at the target camera. Check a moving object separately.

In 2D, `CanvasModulate` sets an ambient tint. `PointLight2D`, a light texture and optional
occluders can light a path. Keep important UI in a separate canvas layer. For crawling
specular highlights inspect roughness and normal maps. MSAA alone doesn't address that
kind of aliasing. Where available, compare the roughness limiter or temporal AA and
inspect motion trails.

[Renderer comparison](https://docs.godotengine.org/en/4.8/tutorials/rendering/renderers.html)
· [GI](https://docs.godotengine.org/en/4.8/tutorials/3d/global_illumination/introduction_to_global_illumination.html)
· [2D lighting](https://docs.godotengine.org/en/4.8/tutorials/2d/2d_lights_and_shadows.html)
· [Antialiasing](https://docs.godotengine.org/en/4.8/tutorials/3d/3d_antialiasing.html)

## Browser and 2D games

In three.js r188, check a well-lit `MeshStandardMaterial` with a suitable environment
before adding passes. Roughness controls the spread of reflections. A wet road is
usually a dielectric with a smooth water layer. Turning the road metallic changes
the material. Since r188 ambient and hemisphere lights reflect too, so lower that fill if
a dark wet road looks too bright. Consider `Reflector` for a flat mirror and budget for
another view. For bloom, inspect highlights before the final output transform. A `Raycaster` used
for object picking says nothing about how pixels are rendered.

For Canvas, Phaser or PixiJS, a cropped, vertically flipped drawing below the shoreline,
broken into moving strips and tinted by depth, can sell water. Use pooled sprites for
fireflies and cap transparent layers. On slow phones, cache the static scenery, reduce
the water or glow layer resolution and preserve the input rate.

[Standard material](https://threejs.org/docs/#MeshStandardMaterial)
· [Reflector](https://github.com/mrdoob/three.js/blob/r188/examples/jsm/objects/Reflector.js)
· [Bloom pass](https://github.com/mrdoob/three.js/blob/r188/examples/jsm/postprocessing/UnrealBloomPass.js)

## Roblox Studio

Inspect `Lighting.LightingStyle` and test more than one graphics quality setting.
A `BloomEffect` in Lighting affects everyone. A camera-local one can serve a single
player. Use a local light for spill on nearby walls. For a pickup, try a brief
`ParticleEmitter:Emit()` burst with a bounded lifetime. Compare particle overlap at
close range. A huge transparent glow can cost more than many small points.

[Lighting](https://create.roblox.com/docs/environment/lighting)
· [Post-processing](https://create.roblox.com/docs/environment/post-processing-effects)
· [Particles](https://create.roblox.com/docs/effects/particle-emitters)
