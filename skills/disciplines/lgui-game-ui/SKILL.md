---
name: lgui-game-ui
description: >
  Authors, checks, tests and exports game UI with LGUI 0.6.0: FairyGUI XML under ui/, TypeScript
  MVC Model/View/Controller bindings, landscape and @portrait layouts, art slicing (art split,
  art cut), headless/browser tests, multi-viewport screenshots, and Unity 6 + PuerTS export. Use
  when a project has .lgui/project.json or ui/UI.fairy, or mentions LGUI, lgui check, lgui test,
  lgui verify, lgui unity export, or LGUI-UI/LGUI-MVC errors. Pair with game-ui-ux for UI design
  rules. Not for general HUD/menu design (game-ui-ux), Godot UI (godot-ui-control), Roblox UI
  (roblox-ui), or generating raw art (create-game-assets).
---

# LGUI game UI

Build, verify, and export game UI screens using **LGUI 0.6.0**: screens are authored once as
FairyGUI XML in `ui/`, logic is written in engine-independent TypeScript MVC modules under `src/`,
tests run headless in Node or in Chrome/Edge, and the same project builds to static web (`dist/`)
or exports to Unity 6 (`6000.6.x`) with PuerTS `3.0.3`. Preserve an existing project's
`lguiVersion` in `.lgui/project.json` unless upgrading with `lgui upgrade`.

Throughout this skill, `lgui` means `node <plugin-dir>/tools/lgui.mjs`, where `<plugin-dir>` is
the installed LGUI plugin directory (for example `~/.claude/plugins/cache/lumio-lgui/lgui/<ver>/`,
`~/.codex/plugins/cache/lumio-lgui/lgui/<ver>/`, or a local LGUI checkout's `plugin/` folder).
Every CLI subcommand supports `--json`.

## When to use

- Working inside an LGUI project (`.lgui/project.json` and `ui/UI.fairy`), or initializing one
  with `lgui init`.
- Scaffolding or editing FairyGUI XML components (`ui/assets/<Pkg>/`), landscape + `@portrait`
  pairs, `package.xml` manifests, or `i18n/<lang>.json` tables.
- Writing or debugging `lgui.Model`, `View`/`ItemView`/`PartView` binding tables, `Controller`
  flows, `lgui.testing` specs, or `host/main.ts` web-canvas bridges.
- Slicing sprite sheets (`lgui art split` / `lgui art cut`), running static/visual checks
  (`lgui check`, `lgui test`, `lgui verify`), building web output (`lgui build`), or exporting
  to Unity (`lgui unity export`).

**When not to use:** hand off engine-neutral HUD/menu layout, focus, and accessibility rules to
`game-ui-ux`; Godot `Control` nodes to `godot-ui-control`; Roblox `ScreenGui` work to `roblox-ui`;
raw image generation and art direction to `create-game-assets`; and Unity C# gameplay or Player
build configuration outside `Assets/LGUI/` to `unity-csharp-scripting` and `unity-build-pipeline`.

## Workflow

1. **Inspect environment and project state.**
   - Read `.lgui/project.json` to check `lguiVersion`, `orientation`, `designSize`, `languages`,
     `defaultLanguage`, `defaultFont`, `verifySizes`, `placeholder`, and `unityProject`.
   - On a new machine or setup issue, run `lgui doctor --json` (checks Node >= 24, supported
     platform binaries, bundled tools, and Chrome/Edge).
   - Run `lgui ui list --json` and `lgui ui list --shared --json` before adding components or
     assets so you reuse existing `Common/` items and match exact control names and types.

2. **Author screens under `ui/` only.**
   - Scaffold new screens with `lgui new view <Pkg>/<Comp> --pattern split|tabs|grid|dialog` or
     full features with `lgui new module <name> --pattern <pattern>`. Both generate matching
     landscape + `@portrait` XMLs, valid 8-char IDs, `safe` area nodes, `package.xml` entries,
     and initial `i18n/` keys.
   - Never hand-edit generated files in `.lgui/build/`, `dist/`, or Unity's
     `Assets/LGUI/Resources/UI/` and `Assets/LGUI/Resources/Game/`.
   - Never edit XML files on disk while `lgui editor` is open; either close the editor first or
     apply live property updates through `lgui editor props <Pkg>/<Comp> <path> <prop>=<val>`.

3. **Slice art sheets when bringing in images.**
   - Uniform grids: `lgui art split <sheet.png> --grid CxR --size WxH --pkg <Pkg> --names <list>`.
   - Irregular transparent sheets (including 9-slice and tiled panels): `lgui art cut <sheet.png>
     --pkg <Pkg> --names <names-file>`. Inspect `.lgui/build/art/<Pkg>/<sheet>-sheet.png` after
     cutting to verify scale uniformity, naming order, and 9-slice stretch margins.
   - Code-only web projects can use `lgui init --code-only` and `icon://<name>` vector/canvas
     icons, but Unity export rejects `icon://` (`LGUI-CLI-144`); use `ui://` PNGs when targeting
     Unity.

4. **Implement MVC logic under `src/modules/<feature>/`.**
   - Keep `Model` pure state + domain rules (`lgui.Model(initial, (set, get) => ...)`), `View`
     purely declarative (`bind: Bind<CompUI>`, `keys: Keys`, `pick(...)`), `Controller` owning
     user actions, requests (`lgui.request`), events (`lgui.defineEvent`), and screen transitions
     (`lgui.ui.open` / `close`), and `Service` encapsulating I/O without touching UI.
   - Keep `src/` free of browser globals (`document`, `window`, `fetch`, `localStorage`) and
     Unity globals (`CS.*`). Mount web-only 3D renderers (such as three.js) or Web Audio synths
     in `host/main.ts` via `defineWebHost` from `lgui/host`.

5. **Extract and sync localization.**
   - Keep default-language static strings in `ui/` XML (authoritative source for default locale).
   - Run `lgui i18n extract --json` after editing static labels, then translate every non-default
     `i18n/<lang>.json` keeping `{placeholder}` tokens identical across locales.

6. **Run the verification gate.**
   - **Static check:** run `lgui check --json`. Pass means `"ok": true` and `"errors": 0` (fixes
     TypeScript types, `LGUI-UI-*`, `LGUI-MVC-*`, fonts, and i18n rules). Resolve warnings where
     applicable (such as `LGUI-UI-020` cross-package `fileName`, `LGUI-UI-021` duplicate images,
     and `LGUI-UI-062` untranslated strings).
   - **Automated tests:** run `lgui test --json`. Pass means `"ok": true` and `"failedCount": 0`.
     Add `--browser` for specs that verify computed layout, hit-testing, or gear-driven visual
     properties.
   - **Visual screenshot sweep:** run `lgui verify --json` (narrow with `--size`, `--view`,
     `--params`, `--lang pseudo`, or `--no-host`), then inspect the generated PNGs under
     `.lgui/build/verify/` for text clipping, overlap, and safe-area clearance.
   - **Build / Unity handoff:** run `lgui build --json` for static web delivery (`dist/`), or
     `lgui unity export --to <UnityProject> --json` for Unity 6000.6.x + PuerTS 3.0.3. For Unity,
     ask the user to open `Assets/LGUI/LGUIBoot.unity`, run Play mode (and for Windows IL2CPP
     Player, run `Tools/PuerTS/Generate il2cpp/Reflection Mode` before building), test both
     landscape and portrait windows, and report visual or log issues.

## Patterns

### 1. Full-screen FairyGUI component (`ui/assets/Quest/`)

Register every package and exported component in `package.xml` with unique 8-character lowercase
alphanumeric IDs:

```xml
<?xml version="1.0" encoding="utf-8"?>
<packageDescription id="qst00001">
  <resources>
    <component id="qstbrd01" name="QuestBoard.xml" path="/" exported="true"/>
    <component id="qstbrd02" name="QuestBoard@portrait.xml" path="/" exported="true"/>
  </resources>
  <publish name="Quest">
  </publish>
</packageDescription>
```

Keep `bg` anchored to the root (`target=""`), place a non-touchable `safe` graph directly below
`bg`, anchor interactive content to `safe` (`target="n1"`), set `fontSize >= 20`, declare
`autoSize`, and add `singleLine="true"` on single-line boxes. Omit `fileName` on cross-package
`<component>` tags:

```xml
<?xml version="1.0" encoding="utf-8"?>
<component size="1920,1080">
  <displayList>
    <graph id="n0" name="bg" xy="0,0" size="1920,1080" type="rect" lineSize="0" fillColor="#101826">
      <relation target="" sidePair="width-width,height-height"/>
    </graph>
    <graph id="n1" name="safe" xy="0,0" size="1920,1080" touchable="false">
      <relation target="" sidePair="width-width,height-height"/>
    </graph>
    <text id="n2" name="heading" xy="64,48" size="600,64" fontSize="36" color="#f5efe2"
          align="left" vAlign="middle" autoSize="shrink" singleLine="true" text="Daily Quests">
      <relation target="n1" sidePair="left-left,top-top"/>
    </text>
    <text id="n3" name="progressText" xy="64,140" size="600,56" fontSize="28" color="#d4c6a8"
          align="left" vAlign="middle" autoSize="shrink" singleLine="true" text="">
      <relation target="n1" sidePair="left-left,top-top"/>
    </text>
    <component id="n4" name="claimButton" pkg="cmn00001" src="button01" xy="64,228" size="260,72">
      <relation target="n1" sidePair="left-left,top-top"/>
      <Button title="Claim"/>
    </component>
  </displayList>
</component>
```

Give `QuestBoard@portrait.xml` `size="1080,1920"` with identical control names, control types,
controller names/pages, and static default-language text.

### 2. Strict MVC module (`src/modules/quest/`)

Keep `Model`, `Controller`, and `View` in separate files (one `View` per file). Always annotate
`bind: Bind<CompUI>`, `keys: Keys`, and `static layer = '...' as const` so `lgui check` verifies
every control path against generated `lgui/ui` types:

```ts
// src/modules/quest/QuestModel.ts
import { lgui } from 'lgui';

export interface QuestState {
  completed: number;
  target: number;
  claimed: boolean;
}

const initial = (): QuestState => ({ completed: 3, target: 3, claimed: false });

export const questModel = lgui.Model(initial(), (set, get) => ({
  claim(): boolean {
    const s = get();
    if (s.claimed || s.completed < s.target) return false;
    set({ claimed: true });
    return true;
  },
  reset() { set(initial()); },
}));
```

```ts
// src/modules/quest/QuestController.ts
import { Controller, lgui } from 'lgui';
import { questModel } from './QuestModel';
import { QuestBoardView } from './QuestBoardView';

export class QuestController extends Controller {
  claim() {
    if (!questModel.claim()) return;
    lgui.toast('quest.claimed');
  }
  close() { lgui.ui.close(QuestBoardView); }
}

export const questController = new QuestController();
```

```ts
// src/modules/quest/QuestBoardView.ts
import { View, pick, lgui } from 'lgui';
import type { Bind, Keys } from 'lgui';
import type { QuestBoardUI } from 'lgui/ui';
import { questModel } from './QuestModel';
import { questController } from './QuestController';

export class QuestBoardView extends View<QuestBoardUI> {
  static component = 'Quest/QuestBoard';
  static layer = 'page' as const;
  static fullScreen = true;

  bind: Bind<QuestBoardUI> = {
    progressText: {
      text: pick(questModel, s => lgui.t('quest.progress', { done: s.completed, total: s.target })),
    },
    claimButton: {
      enabled: pick(questModel, s => !s.claimed && s.completed >= s.target),
      click: () => questController.claim(),
    },
  };
  keys: Keys = { back: 'close' };
}
```

### 3. Headless and browser-compatible test (`tests/quest.test.ts`)

Use `node:test` and `node:assert/strict` only, reset module-level `Model` state in `beforeEach`,
and finish with `t.end()` to assert clean teardown of views, listeners, timers, and tweens:

```ts
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { lgui } from 'lgui';
import app from '../src/main';
import { questModel } from '../src/modules/quest/QuestModel';
import { QuestBoardView } from '../src/modules/quest/QuestBoardView';

beforeEach(() => questModel.reset());

test('claim disables button and survives portrait switch', async () => {
  const t = await lgui.testing.start(app, { language: 'en' });
  await t.open(QuestBoardView);
  assert.equal(t.text('Quest/QuestBoard.progressText'), '3 / 3');
  await t.click('Quest/QuestBoard.claimButton');
  assert.equal(t.enabled('Quest/QuestBoard.claimButton'), false);
  assert.equal(t.text('Common/Toast.text'), 'Reward claimed');
  await t.setScreen(1080, 1920);
  assert.equal(t.snapshot().orientation, 'portrait');
  assert.equal(t.enabled('Quest/QuestBoard.claimButton'), false);
  t.end();
});
```

## Gotchas

- **Hand-written `<text>` fails `lgui check` (`LGUI-UI-010`, `LGUI-UI-011`, `LGUI-UI-068`)** →
  FairyGUI defaults `fontSize` to 12 (below the 20 minimum), requires explicit `autoSize`
  (`shrink`, `height`, `ellipsis`, or `both`), and requires `singleLine="true"` whenever box
  height is below `2 * fontSize + leading` (default `leading` is 3); add all three explicitly.
- **Text stroke/shadow or italic fails `lgui check` (`LGUI-UI-081`, `LGUI-UI-082`)** → Unity TMP
  SDF atlas padding limits `strokeSize + max(|shadowX|, |shadowY|)` to `0.075 * fontSize`, and
  single-weight TMP fonts render `italic="true"` / `[i]` blank; reduce effect offsets or raise
  `fontSize`, and replace italic with color/bold or a dedicated italic font file in `ui/fonts/`.
- **Cross-package `<component>` blocks saving in `lgui editor` (`LGUI-UI-020`)** → `fileName`
  was left on a cross-package reference; remove `fileName` and keep only `pkg` and `src`.
- **Click never fires or tests fail with `LGUI-RT-032`** → `click` or gestures were bound to a
  `<text>`, `<image>`, or `<movieclip>` (non-interactive across FairyGUI runtimes), or the node
  is hidden, disabled, or covered in `--browser`; bind interactions to buttons, components,
  lists, or filled `<graph>` elements.
- **Headless `lgui test` throws `LGUI-RT-260`** → the test read relation/layout-computed metrics
  or an attribute managed by a property gear (`gearXY`, `gearSize`, `gearText`, `gearColor`,
  `gearIcon`, `gearLook`, `gearFontSize`), which headless intentionally does not simulate; run
  that test with `lgui test <file> --browser`.
- **Test hangs or hits `LGUI-RT-263` when advancing long timers** → headless `t.advance(ms)`
  steps 16 ms per frame (millions of frames for hours), and `--browser` waits in real time with a
  10 s cap; use `lgui.time.setServerOffset(ms)` for long jumps and keep `t.advance` for short
  ticks or animations.
- **One test pollutes the next in headless mode** → tests in one file share module-level `Model`
  instances; add `reset()` to each `Model` and call it in `beforeEach`.
- **Direct `this.ui.*` changes vanish after rotate or locale switch (`LGUI-MVC-020`)** →
  orientation and language switches recreate the underlying component while keeping the `View`
  instance; drive every displayed value through `bind` + `pick(...)`.
- **`lgui dev` refuses `http://localhost:<port>`** → the dev server binds and accepts `127.0.0.1`
  only to prevent DNS rebinding; open `http://127.0.0.1:<devPort>/`.
- **Dynamic `ui://Pkg/img` loader fails with `LGUI-RT-071`** → dynamic URL strings do not declare
  package dependencies; include an exported cross-package component or `<image pkg="..." src="...">`
  so the owning package loads with the view.
- **`lgui unity export` aborts with `LGUI-CLI-051`, `LGUI-CLI-052`, or `LGUI-CLI-144`** → Unity
  export requires Unity `6000.6.x`, embedded local `Packages/com.tencent.puerts.core` and
  `com.tencent.puerts.v8` at `3.0.3` (not `Library/PackageCache/` or symlinks), an unmodified
  `Puerts_il2cpp.cpp.txt`, and zero `icon://` code icons (switch to `ui://` PNGs for Unity).
- **Commands fail with `LGUI-CLI-003` after updating the plugin** → `.lgui/project.json`'s
  `lguiVersion` (or the exported Unity `com.lumiogames.lgui` package) lags the plugin; confirm
  `unityProject` in `.lgui/project.json`, run `lgui upgrade`, then re-run `lgui unity export`.

## Resources

- Read [`references/cli-and-errors.md`](references/cli-and-errors.md) when looking up CLI
  subcommands and flags, `.lgui/project.json` schema fields, `art cut` naming files and input
  constraints, or diagnosing `LGUI-CLI-*`, `LGUI-UI-*`, `LGUI-MVC-*`, and `LGUI-RT-*` codes.
- Read [`references/mvc-and-unity.md`](references/mvc-and-unity.md) when picking binding
  vocabulary keywords, wiring `host/main.ts` behind a 3D canvas (such as three.js), or executing
  a Unity 6000.6.x + PuerTS 3.0.3 export and Windows Release IL2CPP Player build.

## Related skills

- `game-ui-ux`: HUD and menu design rules, safe-area strategy, focus navigation, and
  accessibility minimums; load alongside this skill.
- `create-game-assets`: generating style-consistent icon and UI sprite sheets before slicing with
  `lgui art split` or `lgui art cut`.
- `threejs-scene-setup`: three.js scenes mounted on the canvas managed by `host/main.ts`.
- `unity-csharp-scripting`, `unity-build-pipeline`: Unity C# gameplay code and Player build
  configuration outside `Assets/LGUI/`.

## Version notes

Last verified: 2026-12-03 against **LGUI 0.6.0** (released 2026-11-19).

- **Runtime and platforms:** requires Node.js >= 24 (24.22.1 recommended) and Chrome or Edge for
  `lgui verify` and `lgui test --browser`. Bundled native tools (`esbuild`, `sharp`) support
  macOS arm64, macOS x64, Linux x64 (glibc), and Windows x64 (`LGUI-CLI-005` elsewhere).
- **UI and build formats:** XML targets OpenFairyGUI 0.7.0; `lgui build` emits web `.json`
  package and i18n files (`dist/`), while `lgui unity export` emits `_fui.bytes` and `<lang>.xml`.
- **Unity target and limits:** targets Unity `6000.6.x` with embedded PuerTS Core/V8 `3.0.3`.
  WebSocket is not yet implemented on the Unity backend (`LGUI-RT-001`), and PuerTS 3.0.3 V8
  omits `Intl` (framework falls back to built-in numeric/date/currency formatters).
- **License:** LGUI is **source-available** under PolyForm Shield License 1.0.0 with LumioGames
  Additional Permission (free for commercial games, apps, and websites; excludes competing UI
  frameworks, toolkits, editors, or game-development tools).
- **Primary sources:** [LumioGames/LGUI](https://github.com/LumioGames/LGUI) (`plugin/plugin.json`,
  `plugin/tools/lib/cli.mjs`, `plugin/references/ui-spec.md`, `plugin/references/mvc-spec.md`,
  `plugin/references/project-layout.md`, `plugin/references/unity.md`,
  `plugin/references/error-codes.md`, `LICENSE`).
