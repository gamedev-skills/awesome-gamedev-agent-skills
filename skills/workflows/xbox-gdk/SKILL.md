---
name: xbox-gdk
description: >
  Packages, configures, and troubleshoots Xbox and Windows PC GDK titles with
  MicrosoftGame.config, makepkg, the Microsoft xbox CLI, and PlayFab REST APIs:
  validates title identity fields, checks PC vs console header parity, decodes
  GDK HRESULTs, and manages Partner Center sandboxes and PlayFab LiveOps. Use
  for MicrosoftGame.config, %GameDK%, makepkg, wdapp, xberror, 0x8015DC12,
  0x89240105, xbox CLI, PlayFab TitleId/EntityToken, or "ship on Xbox". Not for
  Steam (`steam-publish`), itch.io (`itch-publish`), or engine gameplay code
  (`unreal-cpp-gameplay`, `unity-csharp-scripting`).
---

# Xbox GDK & PlayFab Workflow

Configure, validate, package, and troubleshoot Windows PC and Xbox console titles built against
the Microsoft Game Development Kit (GDK), Partner Center's `xbox` CLI, and PlayFab LiveOps
services. Targets public GDK editions (`251000`–`261000`), Microsoft's `xbox` CLI, and the
20 public PlayFab REST API groups.

## When to use

- Validating or editing `MicrosoftGame.config` (`Identity`, `ExecutableList`, `MSAAppId`,
  `TitleId`, `StoreId`, `SCID`, 4-part version, shell visuals).
- Building or packaging PC GDK builds with `GamingDesktopVars.cmd`, `msbuild`, `makepkg`, and
  `wdapp`, or checking GDK C++ header parity and edition upgrades (`251000` → `261000`).
- Decoding Xbox Live / Store / GDK `HRESULT` errors (such as `0x8015DC12` or `0x89240105`).
- Managing Partner Center sandboxes, playtests, test accounts, or PlayFab title data through
  the `xbox` CLI or PlayFab REST APIs.
- Project signals: `MicrosoftGame.config`, `%GameDK%`, `XUser*` / `XStore*` / `XAsync*` calls,
  `PLAYFAB_TITLE_ID`, or `xbox` CLI scripts.

**Not for:** Steam uploads (`steam-publish`), itch.io uploads (`itch-publish`), general engine
gameplay or rendering code (`unreal-cpp-gameplay`, `unity-csharp-scripting`,
`godot-gdscript-patterns`), or legal/certification waivers (point the user to Partner Center
documentation and their Microsoft representative).

## Workflow

1. **Inspect the workspace and pinned GDK edition first.**
   - Read `MicrosoftGame.config`, the solution/project files (`.sln`, `.uproject`, or Unity
     project settings), and check `%GameDK%` (for example `C:\Program Files (x86)\Microsoft GDK\`)
     so header lookups and build commands match the exact edition the project targets.
   - If the session already has an MCP server for Xbox/PlayFab (such as the community
     [`xbox-codemode`](https://github.com/0xBreadguy/xbox-codemode) server via
     `npx -y xbox-codemode`), use its read-only `search` tool for schema lookup, header diffing,
     and `MicrosoftGame.config` checks before writing code. Everything below also works directly
     with local tools and public docs.
2. **Validate `MicrosoftGame.config` before building or packaging.**
   - Confirm `<Identity Version="A.B.C.D">` uses four numeric segments (`0`–`65535`).
   - Confirm `MSAAppId`, `TitleId` (8-hex-digit uppercase), `StoreId` (12-char alphanumeric), and
     `SCID` (GUID) are real Partner Center values rather than SDK sample placeholders.
   - Confirm every `<Executable Name="...">` path exists in the packaged output directory and
     that `ShellVisuals` logo assets match the referenced relative paths.
3. **Verify GDK C++ API usage and header parity.**
   - Check every `XAsync*` call has a matching `XAsyncGetStatus` / `*Result` handler and a
     cancellation/cleanup path on shutdown.
   - Close every `XUserHandle`, `XStoreContextHandle`, and `XTaskQueueHandle` cleanly; leaked
     handles trigger runtime errors on suspend or exit.
   - When targeting both PC and console, verify symbol declarations against the pinned GDK
     edition headers (`windows/include` vs `xbox/include` where authorized).
4. **Drive Partner Center and PlayFab safely (read-only first).**
   - For the `xbox` CLI, check sign-in and active context (`xbox auth status`, `xbox context`)
     and pass `--no-input --output json-compact` in scripts so commands never hang waiting for
     prompts. Keep destructive commands (publishing, sandbox changes, title writes) behind
     explicit user confirmation.
   - For PlayFab REST calls (`https://<TitleId>.playfabapi.com/<Group>/<Operation>`), remember
     PlayFab uses `POST` for both reads and writes. Legacy Client/Server/Admin APIs accept
     `X-SecretKey` or session tickets; modern Entity, Economy v2, Multiplayer Servers (MPS),
     Lobby, and Matchmaking APIs require a Title `X-EntityToken` obtained via
     `/Authentication/GetEntityToken`. Never commit `PLAYFAB_SECRET_KEY` or tokens into source
     control or print them into logs.
5. **Verify the result before handing back.**
   - Run the XML and config checks below, test a local package build with `makepkg` if on
     Windows with the GDK installed, or run `xberror <HRESULT>` to confirm any error code
     interpretation.
   - When a step requires Partner Center web actions (creating a Store ID, configuring Xbox
     services, assigning test accounts to a sandbox, or submitting for certification), ask the
     user to perform it in Partner Center and report the resulting IDs or status.

## Key patterns

### Build and package a PC GDK build (Windows)

```bat
call "%GameDK%\261000\GamingDesktopVars.cmd" GamingDesktopVS2022
msbuild MyGame.sln /p:Configuration=Release /p:Platform=Gaming.Desktop.x64
makepkg pack /v /f chunks.xml /d .\Build\Release /pd .\Packages
wdapp register .\Build\Release
```

### Non-interactive `xbox` CLI inspection

```bash
xbox auth status --no-input --output json-compact
xbox seller list --no-input --output json-compact
```

### Self-check `MicrosoftGame.config` (cross-platform)

```bash
python3 -c '
import xml.etree.ElementTree as ET, re, sys
root = ET.parse("MicrosoftGame.config").getroot()
ver = root.find("Identity").attrib.get("Version", "")
assert re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ver), f"Bad 4-part Version: {ver}"
for tag in ("MSAAppId", "TitleId"):
    el = root.find(tag)
    assert el is not None and el.text and "00000000" not in el.text, f"Check {tag}"
print("MicrosoftGame.config basic checks passed:", ver)
'
```

A pass prints `MicrosoftGame.config basic checks passed:` with exit code `0`.

## Gotchas

| Symptom | Likely cause | Remedy |
|---|---|---|
| `0x8015DC12` (`E_GAMERUNTIME_NOT_INITIALIZED` / sandbox or Store identity failure) | Wrong active sandbox, missing `StoreId`/`TitleId`, or Gaming Services not matching the configured sandbox | Verify `MicrosoftGame.config` IDs against Partner Center and switch the test PC to the matching sandbox (`XblPCSandbox.exe <SANDBOX>`) before launching. |
| `0x89240105` (`E_GAMEUSER_MAX_USERS_ADDED` / stale user handle) | `XUserHandle` leaked across sign-out, suspend, or retries | Pair every `XUserAddResult` / `XUserDuplicateHandle` with `XUserCloseHandle` on teardown and error paths. |
| `makepkg` succeeds locally, launch fails immediately | `<Executable Name="...">` does not match the staged binary path or `Identity/@Version` is not 4-part | Verify every executable path relative to the layout root and enforce `A.B.C.D` numeric versioning. |
| PlayFab Economy v2 / MPS / Lobby returns `401` with `X-SecretKey` | Modern Entity APIs reject `X-SecretKey` directly and expect `X-EntityToken` | Exchange the Title Secret Key host-side via `/Authentication/GetEntityToken` and send the returned `X-EntityToken` header. |
| Code compiles on PC (`Gaming.Desktop.x64`) but breaks on Xbox console | API or macro differs between `windows/include` and `xbox/include` | Check symbol availability across both header trees for the exact pinned GDK edition before merging. |
| Offline GDK docs expose confidential console details in a public repo | Mixing `permissioned-type: private` or `secret` GDKX Markdown docs into public tools | Keep public repositories and general AI tools restricted to `permissioned-type: public` docs; never copy NDA GDKX content into public repos. |

## Version notes

- Checked **2026-12-04** against public Microsoft GDK documentation (`docs.xbox.com`), public
  `PlayFab/API_Specs` (20 REST API groups), and the Microsoft `xbox` CLI.
- GDK edition directory names follow `YYMM00` (for example `251000`, `261000`); always verify
  the installed edition under `%GameDK%` rather than hardcoding a single folder.
- Official docs: [Microsoft Game Development Kit docs](https://learn.microsoft.com/en-us/gaming/gdk/),
  [Xbox Developer Docs](https://docs.xbox.com/), and
  [PlayFab API Specs](https://github.com/PlayFab/API_Specs).
