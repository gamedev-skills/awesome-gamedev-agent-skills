# LGUI MVC bindings, web host integration, and Unity 6 + PuerTS export

Reference for **LGUI 0.6.0**. Covers the declarative binding vocabulary, framework `Common`
components, optional `host/main.ts` web-canvas mounting, and the Unity 6000.6.x + PuerTS 3.0.3
export and Windows Release IL2CPP build workflow.

## Contents

- [View classes and static declarations](#view-classes-and-static-declarations)
- [Binding vocabulary (`bind`)](#binding-vocabulary-bind)
- [Framework `Common` package contract](#framework-common-package-contract)
- [Web host (`host/main.ts`) with a 3D canvas](#web-host-hostmaints-with-a-3d-canvas)
- [Unity 6000.6.x + PuerTS 3.0.3 export and IL2CPP Player](#unity-60006x--puerts-303-export-and-il2cpp-player)

## View classes and static declarations

- `View<CompUI>`: top-level screen placed on one of 5 layers (`'hud' | 'page' | 'popup' | 'modal' | 'toast'`).
- `ItemView<CompUI, TItem>`: list or tree item renderer (only `static component` allowed).
- `PartView<CompUI>`: reusable embedded widget shared across views (only `static component` allowed).

Allowed `static` properties on `View<CompUI>` (any extra static fails `LGUI-MVC-003`):

| Static field | Required | Default | Purpose |
|--------------|:--------:|---------|---------|
| `component` | Yes | — | `'<Pkg>/<Comp>'` (landscape name; `@portrait` resolved automatically) |
| `layer` | Yes | — | `'hud' \| 'page' \| 'popup' \| 'modal' \| 'toast'` (annotate with `as const`) |
| `fullScreen` | No | `false` | Stretches root to full visible area; requires `safe` graph + `@portrait` (or `bothOrientations`) |
| `params` | No | none | Default-valued object defining parameters accepted by `lgui.ui.open(MyView, params)` |
| `result` | No | none | Type-only declaration (`static result: { itemId: string }`) returned via `lgui.ui.close(MyView, value)` |
| `inputMode` | No | `'game'` on `hud`, `'ui'` elsewhere | `'ui'` blocks underlying scene input; `'game'` forwards hits outside UI controls; `'all'` forwards both |
| `bothOrientations` | No | `false` | Set `true` when a full-screen view intentionally shares one layout for landscape and portrait |
| `music` | No | none | `'ui://<Pkg>/<sound>'` or `'synth://<name>'`; crossfades automatically when view becomes active |

## Binding vocabulary (`bind`)

Keys in `bind` match control names, dot-paths (`'header.count'`), controller names, or transition
names generated into `lgui/ui`. Display properties take a literal or `pick(source, selector,
formatter?)` in `View`/`PartView`, or `(item) => value` in `ItemView`. Action callbacks must
delegate directly to a single Controller method (`LGUI-MVC-008`).

| Keyword | Applies to | Notes |
|---------|-----------|-------|
| `text` | Text, Button/Label title, TextInput, ArtText | Never hardcode player-facing strings (`LGUI-MVC-014`); use `ui/` for static text and `lgui.t(...)` for dynamic text |
| `visible` / `enabled` | Any control | Boolean (`enabled: false` grays out and blocks interaction) |
| `icon` | Loader, Button, Label | `ui://...`, `icon://...` (web/test only), or HTTP URL; Buttons/Labels/ComboBoxes must contain an `icon` loader child (`LGUI-UI-066`) |
| `progress` / `value` | ProgressBar (`0..100`) / Slider (`min..max`) | Driven from Model |
| `page` / `change` | Controller (or `change` on Slider) | Controllers accept only `page` and `change` |
| `items` / `item` / `key` | List, Tree, ComboBox | Scrollable lists (`overflow="scroll"`) automatically enable virtualization; `key` is mandatory on Trees |
| `selected` / `select` | List, Tree, ComboBox, Check/Radio Button | Binding `selected` on a `Common`-mode button throws `LGUI-RT-242` |
| `view` | Nested subcomponent | Mounts a `PartView` subclass |
| `redDot` | Control containing a `redDot` child | Dot-separated path (`'bag.new'`), managed via `lgui.redDot.set(path, countOrBool)` |
| `click` / `doubleClick` / `hold` | Interactive controls | `hold: { ms, action }`; add a `holdProgress` ProgressBar child to display hold progress |
| `drag` / `swipe` / `pinch` / `wheel` / `hover` | Interactive controls | Pointer/gesture callbacks routed to Controller |
| `dragData` / `dragIcon` / `drop` | Drag-and-drop controls | Game-style ghost icon drag; `drop` fires only on matching targets and updates Model |
| `input` | TextInput | Fires on text commit (skips IME composition); box re-syncs from `text` binding |
| `lockWhilePending` | Controls with `click` | Disables button until the async Controller action settles |
| `visibleOn` | Any control | Array of input types (`['touch']`, `['keyboardMouse']`) |
| `placeholder` | Loader | Override default placeholder (`ui://...`, `icon://...`, or `null`) |
| `playing` / `play` / `done` | Transitions (`playing` also on MovieClip) | `playing` = boolean loop/stop; `play` = trigger on value change (not in `ItemView`); `done` = completion callback |
| `roll` | Paired with numeric `text` or `progress` | `{ duration, ease? }` smoothly interpolates numeric changes (not in `ItemView`) |
| `tick` | Any display binding | Positive interval in ms; pauses while view is covered by a full-screen view |

`pick(source, selector, formatter?)` skips updates when `Object.is` reports an unchanged selected
value, avoiding unnecessary redraws when unrelated Model fields change.

## Framework `Common` package contract

`lgui init` creates `ui/assets/Common/` with framework-owned components. You may restyle them,
but keep their names and required children intact (`LGUI-UI-014`):

| Component | Used by | Required child controls |
|-----------|---------|-------------------------|
| `Common/Toast` | `lgui.toast(key, params?)` | `text` (text) |
| `Common/Confirm` | `lgui.confirm({ title, message, params? })` | `title`, `message` (text); `ok`, `cancel` (button) |
| `Common/Loading` | `lgui.loading` | `text` (text) |
| `Common/ActionHintBar` | Key hint bar (bottom 64 design px, hidden on touch) | `list` (list using `Common/ActionHint` with `key`, `label`) |
| `Common/RedDot` | `redDot` binding | `count` (text, when displaying numeric counts) |
| `Common/HoldProgress` | `hold` progress | Component with `extention="ProgressBar"` |
| `Common/ArtText` | Sprite-font numbers (`customData="font=<Pkg>/<name>;..."`) | none |

Run `lgui ui list --shared --json` before building new shared widgets to avoid duplicate assets.

## Web host (`host/main.ts`) with a 3D canvas

To render a browser 3D engine (such as three.js) behind LGUI without breaking `src/` portability:

1. Create `host/main.ts` using `defineWebHost` from `lgui/host`. LGUI creates a full-screen
   `<canvas class="lgui-canvas">` (`z-index: 0`) under `<fgui-stage>` (`z-index: 1`) and passes
   a `WebStage` (`canvas`, `size()`, `safeArea()`, `onResize()`, `onFrame()`, `input`) into
   `mount(stage)`.
2. Route scene input through `stage.input.onPointer`, `onWheel`, and `onKey`. LGUI splits
   multi-touch pointers by `pointerId` according to the active view's `inputMode` (`'game'` vs
   `'ui'`) and sends `cancel`/`up` events cleanly when a modal takes focus.
3. On every view with `inputMode` `'game'` or `'all'` (including `hud` views), add
   `opaque="false"` to the root `<component>` in both landscape and `@portrait` XMLs so blank
   areas let pointer events pass through (`LGUI-UI-070`).
4. Keep `host/main.ts` browser-specific: `lgui check` type-checks `host/` with the DOM lib,
   `lgui test` skips `host/` so UI tests still run without WebGL, `lgui verify --no-host`
   captures pure UI, and `lgui unity export` skips `host/` with a notice (Unity manages its own
   3D camera/scene).

```ts
// host/main.ts (web-only; skipped by lgui test and lgui unity export)
import { defineWebHost } from 'lgui/host';

export default defineWebHost({
  mount(stage) {
    const offResize = stage.onResize(({ width, height, pixelRatio }) => {
      // Resize WebGL renderer / camera to width x height @ pixelRatio
    });
    const offPointer = stage.input.onPointer(ev => {
      // Only fires for pointers not consumed by UI when inputMode === 'game'
    });
    const offFrame = stage.onFrame(deltaMs => {
      // Step and render 3D scene onto stage.canvas
    });
    return () => { offFrame(); offPointer(); offResize(); };
  },
});
```

## Unity 6000.6.x + PuerTS 3.0.3 export and IL2CPP Player

### Prerequisites

1. Create a **Unity 6000.6.x** project (with **Windows Build Support (IL2CPP)** if shipping a
   Windows IL2CPP Player).
2. Download official `PuerTS_Core_3.0.3.tar.gz` and `PuerTS_V8_3.0.3.tar.gz` from the PuerTS
   `Unity_v3.0.3` release and unpack them as embedded local packages inside the Unity project:
   - `Packages/com.tencent.puerts.core/package.json`
   - `Packages/com.tencent.puerts.v8/package.json`
   Registry installs, `Library/PackageCache/`, and directory symlinks are rejected (`LGUI-CLI-051`).
3. Ensure the project uses zero `icon://` code icons (`LGUI-CLI-144`); replace them with `ui://`
   PNG resources before exporting.

### Export command and generated layout

```bash
lgui check --json
lgui test --json
lgui unity export --to /path/to/MyUnityGame --json
```

`lgui unity export` verifies the Unity version (`LGUI-CLI-052`), verifies the SHA256 of PuerTS's
`Editor/Resources/puerts/xil2cpp/Puerts_il2cpp.cpp.txt` before applying 4 Unity 6.6 compatibility
patches, installs `Packages/com.lumiogames.lgui/`, writes `Assets/LGUI/link.xml`, creates
`Assets/LGUI/LGUIBoot.unity` once (preserved on re-export), and replaces:

- `Assets/LGUI/Resources/UI/` (`<Pkg>_fui.bytes`, `<Pkg>_atlas*.png`, `i18n/<lang>.xml`, and
  subsetted `fonts/` when `ui/fonts/` is used)
- `Assets/LGUI/Resources/Game/game.js.txt` (bundled `src/` + Unity backend adapter)

Never place hand-written scripts or assets inside `Assets/LGUI/Resources/UI/` or `Game/`; keep
custom Unity C# code outside `Assets/LGUI/`.

### Editor play and Windows Release IL2CPP Player steps

Ask the user to complete and report the following Unity-side checks:

1. Open the project in Unity 6000.6.x, wait for import/compile, open `Assets/LGUI/LGUIBoot.unity`,
   and enter Play Mode to verify UI rendering, input, audio, and logs.
2. For Windows Release IL2CPP Player (`File > Build Profiles` → Windows, Intel 64-bit `x86_64`,
   Development Build off, `Assets/LGUI/LGUIBoot.unity` as startup scene):
   - Player Settings: **IL2CPP**, **C++ Compiler Configuration = Release**, **Managed Code Variant
     = Release**, **Managed Stripping Level = Low**, **API Compatibility Level = .NET Standard**.
   - Run `Tools/PuerTS/Generate il2cpp/Reflection Mode`
     (`Puerts.Editor.Generator.UnityMenu.GenV2WithoutWrapper()`). Do not substitute Static Wrapper
     Mode. Keep both `Assets/LGUI/link.xml` and PuerTS's generated `link.xml` (Unity ignores
     `link.xml` inside UPM packages).
   - Keep `LGUIBoot.debugPort` at `-1` for normal Players.
   - Build and test the `.exe` in both landscape and portrait windowed dimensions (for example
     `-screen-fullscreen 0 -screen-width 1280 -screen-height 720` and `450` × `800`).
3. Verify known cross-backend differences:
   - **Formatting:** PuerTS 3.0.3 V8 has no `Intl`, so numbers, dates, and currencies use LGUI's
     built-in fallbacks (for example `USD 123.5` instead of browser `$123.50`).
   - **Fonts:** projects with `ui/fonts/` auto-import TMP Essential Resources if missing
     (`LGUI-CLI-143` if unavailable); runtime-only characters fall back to OS fonts on native
     targets, whereas WebGL/mini-game Unity exports need a full-charset font in `ui/fonts/`.
   - **Platform services:** storage writes to `Application.persistentDataPath/LGUI/`; HTTP uses
     `UnityWebRequest`; WebSocket is not implemented yet (`LGUI-RT-001`).
