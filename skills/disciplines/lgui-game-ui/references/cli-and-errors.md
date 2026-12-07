# LGUI CLI, project configuration, art slicing, and error codes

Reference for **LGUI 0.6.0**. All commands are invoked via `node <plugin-dir>/tools/lgui.mjs`
and accept global flags `--json` and `--help`.

## Contents

- [CLI command matrix](#cli-command-matrix)
- [Project layout and `.lgui/project.json`](#project-layout-and-lguiprojectjson)
- [Art slicing (`art split` and `art cut`)](#art-slicing-art-split-and-art-cut)
- [High-frequency error codes](#high-frequency-error-codes)

## CLI command matrix

Commands marked **Proj** require a `.lgui/project.json` in the current or ancestor directory.
Commands marked **Ver** fail with `LGUI-CLI-003` if `.lgui/project.json`'s `lguiVersion` differs
from the plugin version.

| Command | Flags | Proj | Ver | Purpose |
|---------|-------|:----:|:---:|---------|
| `init [dir]` | `--name <name>`, `--code-only` | No | No | Create an LGUI project (`--code-only` omits `placeholder.png` and sets `placeholder: null`) |
| `doctor` | `--paths` | No | No | Verify Node >= 24, supported OS/arch, bundled tools, and Chrome/Edge availability |
| `dev` | `--port <n>`, `--no-open` | Yes | Yes | Start `127.0.0.1` hot-reload preview (watches `ui/`, `src/`, `host/`, `i18n/`, plus `devWatch`) |
| `editor` | `--no-open` | Yes | Yes | Open the browser-hosted FairyGUI visual editor (`editorPort`, default `4174`) |
| `editor props <Pkg/Comp> <path> <k=v>...` | — | Yes | Yes | Update properties on an existing control while `lgui editor` is connected |
| `new view <Pkg>/<Comp>` | `--pattern <split\|tabs\|grid\|dialog>` | Yes | Yes | Generate landscape + `@portrait` XMLs (`+ Item` for `split`/`grid`), `package.xml`, `View`, and `i18n/` entries |
| `new module <name>` | `--pattern <split\|tabs\|grid\|dialog>` | Yes | Yes | Generate `Model`, `Controller`, test skeleton, and (with `--pattern`) matching UI + `View` |
| `check` | — | Yes | Yes | Run TypeScript check (`src/`, `tests/`, and strict DOM check on `host/`), `LGUI-UI-*`, `LGUI-MVC-*`, font, and i18n checks |
| `test [files/dirs...]` | `--name <substr>`, `--browser` | Yes | Yes | Run `tests/**/*.test.ts` on headless Node backend, or on Chrome/Edge H5 backend with `--browser` |
| `verify` | `--size <name>`, `--view <Class>`, `--params <json>`, `--lang <code\|pseudo>`, `--no-host` | Yes | Yes | Capture screenshots + debug snapshots under `.lgui/build/verify/` across standard sizes and orientations |
| `build` | `--out <dir>`, `--no-minify` | Yes | Yes | Emit production static web bundle (`dist/` default) and report total, `app.js`, and LGUI runtime byte counts |
| `ui list` | `--shared` | Yes | Yes | List packages, components, and control paths; `--shared` inventories reusable `Common/` items and duplicate candidates |
| `i18n extract` | — | Yes | Yes | Extract static `ui/` labels, button/label titles, input prompts (`@prompt`), and combo items (`@item<j>`) to default locale JSON |
| `art split <img.png>` | `--grid CxR`, `--size WxH`, `--pkg <Pkg>`, `--names <list\|file>` | Yes | Yes | Slice a uniform grid sheet, scale cells, register images in `package.xml`, and archive source to `ui/art-src/` |
| `art cut <img.png>` | `--pkg <Pkg>`, `--names <list\|file>`, `--size WxH`, `--scale <f>`, `--pad <px>`, `--gap <px>`, `--speck <px>`, `--defringe <px>` | Yes | Yes | Detect transparent-background sprites, apply uniform page scale, defringe edges, build 9-slice/tile entries, and emit a sheet review PNG |
| `ux crop <img.png>` | `--rect x,y,w,h`, `--zoom <n>`, `--step <n>`, `--scale <f>`, `--colors <n>`, `--out <file>` | No | No | Zoom a prototype region with a coordinate grid and dominant color swatch readout |
| `ux page <design.json\|dir>` | — | No | No | Validate a UX `design.json` and generate clickable `prototype.html`, wireframes, and handoff docs |
| `unity export` | `--to <UnityProject>` | Yes | Yes | Export `ui/`, `src/`, and `i18n/` into a Unity 6000.6.x + PuerTS 3.0.3 project |
| `upgrade` | — | Yes | No | Copy the plugin's framework into `.lgui/framework/` and update the Unity package at `unityProject` |

`lgui dev`, `lgui verify`, `lgui test`, and `lgui build` use separate intermediate folders under
`.lgui/build/<cmd>/`, so checks, tests, and builds can run safely while `lgui dev` is active.

## Project layout and `.lgui/project.json`

Edit only `ui/`, `src/`, `host/` (optional web host), `tests/`, `i18n/`, and `.lgui/project.json`.
Do not edit `.lgui/framework/` (vendored offline copy), `.lgui/build/`, or `dist/`.

Unknown keys or wrong types in `.lgui/project.json` fail immediately with `LGUI-CLI-004`.

| Field | Type | Default | Role |
|-------|------|---------|------|
| `name` | non-empty string | required | Project name |
| `lguiVersion` | semver string | required | Must match plugin version (`LGUI-CLI-003` otherwise) |
| `designSize` | `{ landscape: {width,height}, portrait: {width,height} }` | `1920x1080` / `1080x1920` | Design coordinates; shared short edge keeps font and icon sizes uniform across orientations |
| `orientation` | `"both" \| "landscape" \| "portrait"` | `"both"` | Auto-switch `@portrait` components or lock one orientation |
| `verifySizes` | `[{ name, width, height, safeArea? }]` | 6 presets (`desktop`, `ultrawide`, `phone-landscape`, `tablet`, `phone-portrait`, `tablet-portrait`) | Viewports for `lgui verify` (deduplicated across orientations → 8 default shots) |
| `languages` | `string[]` | `["zh-CN", "en"]` | Enabled locales (`i18n/<lang>.json`) |
| `defaultLanguage` | `string` | `"zh-CN"` | Must appear in `languages`; default static text is sourced from `ui/` |
| `keyMap` | `{ [platform]: { [key]: action } }` | `{}` | Per-platform key-to-action overrides |
| `uiCache` | `{ keepClosedViews: number }` | `{ keepClosedViews: 0 }` | Number of recently closed views to reuse instead of destroying |
| `requestErrorToast` | `boolean` | `true` | Auto-toast on `lgui.request` failures |
| `requestTimeoutMs` | positive int (ms) | `10000` | `lgui.request` timeout |
| `placeholder` | `ui://... \| icon://... \| null` | `"ui://Common/placeholder"` | Default loader placeholder (`null` under `--code-only`) |
| `sounds` | `{ click: string \| null }` | `{ click: null }` | Default button click sound (`ui://<Pkg>/<name>` or `synth://<name>`) |
| `defaultFont` | `string \| null` | `null` | Font name matching `ui/fonts/<Name>.ttf\|.otf` (`null` uses platform sans-serif fallback) |
| `devPort` | `1..65535` | `4173` | `lgui dev` HTTP port (`127.0.0.1` only) |
| `devWatch` | `string[]` | `[]` | Extra project-relative paths watched by `lgui dev` (`.lgui/build/` is excluded) |
| `editorPort` | `1..65535` | `4174` | `lgui editor` port (keep stable so browser directory permissions persist) |
| `backend` | `"h5"` | `"h5"` | Default preview backend |
| `unityProject` | `string \| null` | `null` | Path recorded by `lgui unity export` and targeted by `lgui upgrade` |

## Art slicing (`art split` and `art cut`)

- **`lgui art cut` input sheet constraints:**
  - Transparent-background PNG (no solid fill or drawn checkerboard).
  - Leave >= 32 px clear separation between objects; avoid semi-transparent drop shadows or glows
    that blur object bounding boxes.
  - Draw at ~2× export size so downscaling produces crisp edges; keep objects on one sheet at
    comparable scale (objects scaling below half their non-stretched target trigger `LGUI-CLI-111`).
  - Keep 9-slice panels significantly larger than `2 * (left + right)` and `2 * (top + bottom)` so
    the center stretch band stays intact (`LGUI-CLI-085`).
- **Names file syntax (one entry per row, left-to-right, top-to-bottom):**

```text
btnPrimary=320x84 9grid=36,0,36,0 fit
frameCard=240x240 9grid=24,24,24,24 pkg=Common
tabStripBg=360x120 tile
EMPTY
iconClose=64x64 pkg=Common
```

  - `9grid=left,top,right,bottom`: margins measured in export pixels (`0` disables stretching on
    that axis).
  - `tile`: verifies seamless horizontal tiling (`LGUI-CLI-086` on mismatch) and writes
    `scale="tile"`.
  - `fit`: scales a single 9-slice or tiled asset independently instead of participating in the
    shared page scale.
  - `pkg=<Pkg>`: routes an asset into a shared package (such as `Common`) instead of `--pkg`.
  - Replacing an already-registered image updates the file in place and preserves its 8-char
    resource ID; if the existing entry is a 9-slice, include `9grid=...` (`LGUI-CLI-112`).

## High-frequency error codes

### CLI (`LGUI-CLI-*`)

| Code | Cause | Fix |
|------|-------|-----|
| `LGUI-CLI-002` | No `.lgui/project.json` found upward from CWD | Run inside an LGUI project or run `lgui init` |
| `LGUI-CLI-003` | `lguiVersion` or Unity `com.lumiogames.lgui` version mismatch | Check `unityProject` in `.lgui/project.json` and run `lgui upgrade` |
| `LGUI-CLI-004` | Invalid or unknown fields in `.lgui/project.json` | Fix keys/types against the project config table above |
| `LGUI-CLI-005` | Unsupported OS/arch for bundled `esbuild`/`sharp` | Run on macOS arm64/x64, Linux x64 (glibc), or Windows x64 |
| `LGUI-CLI-051` | Missing embedded PuerTS 3.0.3 packages, symlinked packages, or unexpected `Puerts_il2cpp.cpp.txt` SHA256 | Unpack official PuerTS Core/V8 3.0.3 directly into `Packages/com.tencent.puerts.core/` and `com.tencent.puerts.v8/` |
| `LGUI-CLI-052` | Target is not Unity 6000.6.x or managed paths are symlinks/wrong type | Point `--to` at a Unity 6000.6.x root with real directories |
| `LGUI-CLI-113` | Image exceeds package atlas max size (default `4096`) | Resize/split the image, or add `maxAtlasSize="8192"` on the existing `<publish>` tag in `package.xml` |
| `LGUI-CLI-140` / `141` / `142` | Unsupported font file (variable/TTC/WOFF), missing static glyphs in `ui/fonts/`, or `defaultFont` not in `ui/fonts/` | Use single-weight TTF/OTF in `ui/fonts/<PascalName>.ttf`, replace missing glyphs/emoji, or set `defaultFont: null` |
| `LGUI-CLI-143` | Project uses `ui/fonts/` and Unity lacks TMP Settings / `com.unity.ugui` package archive | Open the project once in Unity 6000.6.x or import TMP Essential Resources manually |
| `LGUI-CLI-144` | Project uses `icon://` code icons during `lgui unity export` | Replace `icon://` with `ui://` PNGs registered in `package.xml` |
| `LGUI-CLI-150` | Unsafe `lgui build --out` path (root, repo root, source dir, or symlink) | Use default `dist/` or a dedicated non-symlink output folder |

### Static UI & MVC checks (`LGUI-UI-*`, `LGUI-MVC-*`)

| Code | Rule | Fix |
|------|------|-----|
| `LGUI-UI-001` / `002` / `003` | Package/resource IDs must be unique 8-char lowercase alphanumeric; element IDs unique (`n0`, `n1`) | Fix duplicate or malformed IDs (never change existing referenced IDs) |
| `LGUI-UI-007` | Landscape and `@portrait` components must share exact control names, types, controllers, and page names | Align both XML files |
| `LGUI-UI-010` / `011` / `068` | Text requires explicit `autoSize`, `fontSize >= 20`, and `singleLine="true"` for single-line `shrink`/`ellipsis` boxes | Set `fontSize`, `autoSize`, and `singleLine="true"` |
| `LGUI-UI-017` | `@<lang>` localized images need a default un-suffixed file and must be bound dynamically via `<loader>` + `bind.icon` | Avoid `<image>` or static XML `url`/`icon` for localized images |
| `LGUI-UI-020` *(warn)* | Cross-package `<component>` must omit `fileName` | Keep only `pkg` and `src` so `lgui editor` can save losslessly |
| `LGUI-UI-060` / `061` | No player-facing strings in `gearText`; buttons cannot directly bind controllers (`<Button controller=.../>`) | Use `gearDisplay` + `pick(..., lgui.t(...))` and route clicks to a Controller |
| `LGUI-UI-064` | Full-screen views require a direct child `<graph name="safe">` in both orientations | Add `safe` right after `bg` and anchor content to it |
| `LGUI-UI-070` | With `host/main.ts`, views with `inputMode` `'game'` or `'all'` must set `opaque="false"` on root `<component>` | Add `opaque="false"` on both landscape and `@portrait` roots |
| `LGUI-UI-080` / `081` / `082` | `font` must exist in `ui/fonts/`; `strokeSize + max(\|shadowX\|, \|shadowY\|) <= 0.075 * fontSize`; no `italic="true"` or `[i]` | Stay within TMP SDF limits and avoid synthetic italics |
| `LGUI-MVC-001` | No DOM (`document`, `window`, `fetch`, `localStorage`) or Unity (`CS`) globals in `src/` | Use `lgui.platform.*` or move web-only code to `host/main.ts` |
| `LGUI-MVC-005`..`015` | Strict MVC separation: valid bind keys/vocabulary, `pick(...)` display values, single Controller call for actions, no hardcoded UI text or coordinates | Keep Model pure, View declarative, Controller handling mutations/I/O |
| `LGUI-MVC-016` | Full-screen `View` needs `@portrait` XML or `static bothOrientations = true` | Add `@portrait` or opt into single-layout with `bothOrientations` |
| `LGUI-MVC-020` *(warn)* | Do not mutate `this.ui.*` properties in lifecycle hooks | Move visual state into `bind` + `pick(...)` so rotation/locale rebuilds keep it |

### Runtime & testing (`LGUI-RT-*`)

| Code | Cause | Fix |
|------|-------|-----|
| `LGUI-RT-001` | Feature not implemented on current backend (e.g., WebSocket on Unity) | Use supported platform APIs or evaluate backend support |
| `LGUI-RT-032` | Test clicked an unreachable or non-interactive control (`text`/`image`/`movieclip` or obscured in `--browser`) | Bind interactions on buttons/components/lists/filled graphs and verify visibility |
| `LGUI-RT-071` | Dynamic `ui://Pkg/img` points to an unloaded package | Declare dependency via an exported cross-package component or `<image pkg="..." src="...">` |
| `LGUI-RT-176` | An `error`-level log fired during `lgui test` | Inspect the logged code/message and fix the root cause |
| `LGUI-RT-242` | `selected` bound on a `Common`-mode button | Switch the button component mode to `Check` or `Radio` in `ui/` |
| `LGUI-RT-260` | Headless test read layout/relation metrics or property-gear attributes | Run the test with `lgui test <file> --browser` |
| `LGUI-RT-261` | Virtual list bound without `overflow="scroll"` | Add `overflow="scroll"` (plus `scrollBar="hidden"` if desired) on `<list>` |
| `LGUI-RT-263` | Unsupported `--browser` test construct (`t.test`, `mock`, `done`, async `describe`, or `t.advance > 10000`) | Use top-level `test`/`describe`, `lgui.time.setServerOffset` for long jumps, or keep in headless |
| `LGUI-RT-282` / `283` | `this.tween` property conflict with gear/transition/button effect, or scaling/rotating with pivot `(0,0)` | Separate animated layers (wrapper component) and set `pivot="0.5,0.5"` in `ui/` |
