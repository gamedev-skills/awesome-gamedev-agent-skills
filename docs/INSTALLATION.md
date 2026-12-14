# Installation

## Make a game

Start with [Game Loop](../README.md#game-loop). Describe what you want to play or just say
“Make me a game.” To have the agent playtest and improve the result, choose an app
that can launch the game in your workspace.

**Pick one installation method.** Game Loop works by itself. The starter adds
[Game Visuals](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/game-visuals.zip)
for lighting and effects and [Web Game Playtest](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/web-game-playtest.zip)
for browser checks. The runner can use an existing Playwright installation. The skills
do not subscribe to a service or install a game engine.

### New project, no terminal

1. Download the folder for [Codex](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/my-game-codex.zip)
   or [Claude Code](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/my-game-claude-code.zip).
2. Unzip it. Open the **My Game** folder containing `Start here.txt` in that app.
3. Say **“Make me a game. Surprise me and give me one file I can open.”**

You can rename the folder. Keep the hidden [`.agents/skills`](https://learn.chatgpt.com/docs/build-skills)
or [`.claude/skills`](https://code.claude.com/docs/en/skills) directory inside it.
The three skills apply to this project only. To remove them, remove those three skill
directories. Keep the files your agent made.

### Other ways to start

| Your tool | How to start |
|---|---|
| [Claude](#claudeai) | [Download Game Loop](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/game-loop.zip), upload the ZIP under **Customize → Skills** and enable it. |
| Claude Code 2.1.275+ | In a session, run `/plugin install game-starter --marketplace gamedev-skills/awesome-gamedev-agent-skills`. Then try `/game-starter:game-loop make me a game`. |
| Codex CLI or IDE | Run the starter command below in your project. Type `$game-loop`, or just ask for a game. |
| ChatGPT desktop | In a local coding project, install the starter for Codex. Check **Skills** for Game Loop, or use `@` to select it where available. |
| ChatGPT on web or mobile | Describe your game in chat. Local Codex installs stay on that computer. A distributed plugin needs to be available in your workspace. |

The skills CLI uses Node.js 22.20 or later. `-y` accepts the CLI's selections. Remove it
for a guided install. For Claude Code without the plugin, use `-a claude-code` and
invoke `/game-loop`. To install for both, pass both `-a` flags.

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills --skill game-loop game-visuals web-game-playtest -a codex -y
```

Open the folder and say **“Make me a game. Surprise me. Give me one file I can open.”**
If a new skill is missing, check the project directory and restart the agent. With the full
Claude Code plugin use `/gamedev:game-loop`. See [OpenAI's skills guide](https://learn.chatgpt.com/docs/build-skills)
and [Claude Code's plugin guide](https://code.claude.com/docs/en/discover-plugins).

## Long sessions

**Arcade** is the default. **Ultra** removes the improvement count limit. You can say
“Work for up to two days, keep a playable build, and stop early if you're done.”
Each host controls how long it can run and what the run costs. Start with a small
limit if you're unsure. An art request like “ultra HD” only changes the look.

- **GPT-6.3 Astra.** Where available, turn on **Settings → General → Persistent mode**
  in the ChatGPT desktop app. Choose **GPT-6.3 Astra**, select **∞**, then describe the
  game and the budget. OpenAI warns this can use substantially more tokens.
  [Long-running work](https://learn.chatgpt.com/docs/long-running-work)
- **Claude Opus 5.5 and other coding models.** Choose the model in the host. Give it a
  project, a limit and tools for testing. The same workflow works across models.
  [Opus 5.5 overview](https://platform.claude.com/docs/en/models/opus-5-5/overview)
- **After an interruption.** Open the same folder and say “Resume Game Loop. Check the
  last good build, honor the original budget and keep going.” If the agent used the
  [optional journal](../skills/workflows/game-loop/references/checkpoints.md), give it
  the journal location. Keep the game files, too. If you enabled snapshots for a
  single-file game, the agent can recover its best build to a new file.

### Portable plugin for developers

[Download the starter plugin](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/releases/download/v3.0.0/game-starter-plugin.zip)
to inspect or test a skills-only [Agent Plugins package](https://developers.openai.com/plugins/build/plugins).
It contains `plugin.json`, an icon, all three skills, the license and attribution. Use the
individual skill ZIPs for Claude uploads. This download does not install a plugin into
an online ChatGPT account or imply a public directory listing.

## Install folders by hand

Skills are stored here as:

```
skills/<category>/<name>/SKILL.md
```

The `<name>/` folder — the direct parent of `SKILL.md` — **is** the skill, and its name equals
the skill's `name`. To install a skill, copy that `<name>/` folder (with its `references/`,
`scripts/`, `assets/` if present) into the agent's skills directory. Skill names are unique
across this repository, so installing every skill into one flat directory is safe.

**For the full catalog, include the [router](../router).** Copy the `router` folder
into the same skills directory as the other folders. For example, use
`cp -R router .claude/skills/` after creating `.claude/skills/`. Game Loop and the
starter work on their own.

The examples below use POSIX shell from the repository root. On Windows, this
PowerShell example copies a Godot skill and the router into the current project.
Change the destination in both lines to target a different project. Repeating a
manual copy replaces files of the same name, so preserve any local edits first.

```powershell
New-Item -ItemType Directory -Path .claude/skills -Force | Out-Null
Copy-Item -LiteralPath skills/godot/godot-tilemap,router -Destination .claude/skills -Recurse -Force
```

## Universal installer (any agent)

The [`skills` CLI](https://www.npmjs.com/package/skills) is the package manager for the Agent
Skills ecosystem. It detects the agents installed on your machine and installs the skills you select
from the router and 82 skills into each one's skills directory — no clone required. It needs Node.js 22.20
or later. Interactive runs ask which skills and agents to use; by default each skill is stored
once in `.agents/skills/` and symlinked into each other agent's directory (add `--copy` for
independent copies, `-y` to skip the prompts):

```bash
# install into whatever agent(s) you have
npx skills add gamedev-skills/awesome-gamedev-agent-skills

# preview the skill list without installing anything
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# target one agent · install globally for all projects · grab a subset
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor
npx skills add gamedev-skills/awesome-gamedev-agent-skills -g
npx skills add gamedev-skills/awesome-gamedev-agent-skills --skill godot-tilemap platformer
```

Companions: `npx skills list` (what's installed), `npx skills check` (look for updates),
`npx skills update` (pull latest), and `npx skills remove` (uninstall). This is the recommended
path for Cursor, Windsurf, Codex, Gemini CLI, GitHub Copilot, Kiro, and most other agents. For
Cline, check that the skills appear afterwards: the CLI writes Cline installs to `.agents/skills/`,
which Cline's own docs do not list (see [Cline](#cursor--windsurf--cline-native-skills) below).
The sections below cover each agent's native or manual route if you'd rather not use the CLI.

## Claude Code (plugin — recommended)

This repo is a Claude Code plugin marketplace (see [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json)),
so you can install it without cloning or copying files. On Claude Code 2.1.275 or later,
one command adds the marketplace and enables just the three starter skills.

```bash
claude plugin install game-starter --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

Claude Code can cache the whole repository on disk. The [marketplace entry](https://code.claude.com/docs/en/plugins/manifest-reference#how-entry-fields-combine-with-pluginjson)
selects which skills load. On versions with `plugin details`, verify the three names and
check the estimated context cost locally.

```bash
claude plugin details game-starter@awesome-gamedev-agent-skills
```

For earlier versions or a different bundle, add the marketplace once.

```bash
claude plugin marketplace add gamedev-skills/awesome-gamedev-agent-skills
```

For the starter use `claude plugin install game-starter@awesome-gamedev-agent-skills`.
For all 82 skills plus the router use the full plugin.

```bash
claude plugin install gamedev@awesome-gamedev-agent-skills
```

Or install just what you use (each engine and category is its own plugin):

```bash
claude plugin install router@awesome-gamedev-agent-skills        # routes among installed skills
claude plugin install godot@awesome-gamedev-agent-skills         # engine: godot | unity | unreal | ebitengine | web-engines | other-engines
claude plugin install disciplines@awesome-gamedev-agent-skills   # cross-engine concepts
claude plugin install genres@awesome-gamedev-agent-skills        # genre templates
claude plugin install workflows@awesome-gamedev-agent-skills     # Game Loop / jam / prototype / shipping
```

Verify with `/plugin` or `/skills` inside Claude Code, or `claude plugin list` in your shell. Plugin
skills are namespaced by plugin, so to invoke one directly type `/<plugin>:<skill>`, for example
`/gamedev:router` or `/godot:godot-tilemap`; automatic selection by description works as usual.

Add `--scope project` to `claude plugin marketplace add` and `claude plugin install` to record
them in the project's settings and share them with your team. To pick up a new release, run
`claude plugin marketplace update awesome-gamedev-agent-skills`, then
`claude plugin update gamedev@awesome-gamedev-agent-skills` (or the plugin you installed).

**Many skills installed?** Claude Code fits the list of skill descriptions into 1% of
the context window by default. If space runs out it can drop descriptions for less
frequently used skills. Where available, run `/skill-doctor` to see usage and context
cost. For a smaller install, try the starter or `router` plus your engine bundle.
For a larger list, see [Claude Code's skill budget](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short)
and the `skillListingBudgetFraction` setting.

## Claude Code (manual copy)

Prefer to copy files instead of using the plugin system:

```bash
# project-local
mkdir -p .claude/skills
cp -R skills/godot/godot-tilemap .claude/skills/

# …or every skill (names are globally unique, so flattening is safe)
find skills -name SKILL.md -type f -exec dirname {} \; | while read -r d; do
  cp -R "$d" .claude/skills/
done
cp -R router .claude/skills/
```

For all projects, copy into `~/.claude/skills/` instead. Claude Code auto-triggers a skill from
its `description`; `/skills` opens an interactive menu.

## Kiro

```bash
mkdir -p .kiro/skills          # or ~/.kiro/skills for global
cp -R skills/godot/godot-tilemap .kiro/skills/
```

The default agent auto-loads skills from both locations. A **custom** agent must opt in via its
`resources`:

```json
{ "name": "my-agent",
  "resources": ["skill://.kiro/skills/*/SKILL.md", "skill://~/.kiro/skills/*/SKILL.md"] }
```

Trigger automatically by description match, or explicitly with `/skill-name`.

## Oh My Pi (omp)

omp discovers skills natively — no conversion. Copy each skill's `<name>/` folder
(flattened, as above) into the native project or user directory:

```bash
# project-local (committed; omp walks up to find .omp/skills/)
mkdir -p .omp/skills
cp -R skills/godot/godot-tilemap .omp/skills/
cp -R router .omp/skills/

# …or every skill (names are globally unique, so flattening is safe)
find skills -name SKILL.md -type f -exec dirname {} \; | while read -r d; do
  cp -R "$d" .omp/skills/
done
```

For all projects, copy into `~/.omp/agent/skills/` instead. omp also reads the
shared `.agents/skills/` path, so one copy there serves omp alongside Codex,
Gemini CLI, and Copilot.

Skills trigger automatically by description, or explicitly with `/skill:<name>` when
`skills.enableSkillCommands` is on.

## Gemini CLI & Codex CLI (shared location)

Both read `.agents/skills/`, so one copy serves both:

```bash
mkdir -p .agents/skills        # repo-local; or ~/.agents/skills for user-global
cp -R skills/godot/godot-tilemap .agents/skills/
```

Gemini CLI and Codex can also be targeted by the universal CLI, no clone needed:

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a gemini-cli   # or: -a codex
```

- **Gemini CLI:** manage and verify with `/skills`; activation prompts for consent.
- **Codex CLI:** list with `/skills`, or mention `$godot-tilemap`; implicit activation by
  description also works.

## Claude Agent SDK (Python)

Skills are filesystem artifacts under `.claude/skills/` (project) or `~/.claude/skills/` (user).
Default `query()` options already load both sources; if you set `setting_sources` yourself, keep
`"user"` and `"project"` in it or no skills are discovered:

```python
from claude_agent_sdk import ClaudeAgentOptions

options = ClaudeAgentOptions(
    cwd="/path/to/project",                 # contains .claude/skills/
    setting_sources=["user", "project"],    # only needed when overriding the default sources
    skills="all",                           # or ["godot-tilemap", ...]; adds the Skill tool for you
    allowed_tools=["Read", "Write", "Bash"],
)
```

## Claude.ai

Skills run in Claude's code sandbox and are available on Free, Pro, Max, Ultra, Team, and
Enterprise plans ([Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude);
packaging: [Claude skills docs](https://claude.com/docs/skills/how-to)).

1. Settings → Capabilities → turn on **Code execution and file creation** (called **Create and
   edit files** in the newer Settings layout). On Team and Enterprise, an Owner controls this under
   Organization settings → Plugins & skills → **Policy**, where both **Code execution and file
   creation** and **Skills** must be on (on by default for Team).
2. Zip the skill folder from its parent directory so that the folder (named exactly like `name`)
   is the zip root and `SKILL.md` sits inside it: `zip -r godot-tilemap.zip godot-tilemap/`.
3. Customize → Skills → upload the ZIP, then turn the skill on.

Upload the complete skill folder so bundled references, scripts, and assets remain available.

## Cursor / Windsurf / Cline (native skills)

These editors read `SKILL.md` natively — there is no rule-file conversion. The simplest install is
the universal CLI (`npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor`; swap in
`devin` (writes `.devin/skills/`, which Devin Desktop prefers) or `cline`). To place files by hand:

```bash
# Cursor — project; use ~/.cursor/skills for global. Cursor also reads .agents/skills and .claude/skills
mkdir -p .cursor/skills && cp -R skills/godot/godot-tilemap .cursor/skills/

# Windsurf / Devin Desktop — .devin/skills is preferred; .agents/skills and the legacy
# .windsurf/skills are also read. Global: ~/.config/devin/skills/ or ~/.codeium/windsurf/skills/
mkdir -p .devin/skills && cp -R skills/godot/godot-tilemap .devin/skills/

# Cline — also reads .clinerules/skills/ and .claude/skills/ ; global: ~/.cline/skills/
mkdir -p .cline/skills && cp -R skills/godot/godot-tilemap .cline/skills/
```

Copy `router` into the same directory so the agent can route requests. Cursor, Cline and Devin
Desktop also accept `/skill-name` to force a skill. The per-agent paths are in
[`COMPATIBILITY.md`](COMPATIBILITY.md).

## GitHub Copilot

Copilot reads project skills from `.github/skills/`, `.claude/skills/`, or `.agents/skills/`, and
personal skills from `~/.copilot/skills/` or `~/.agents/skills/`
([docs](https://docs.github.com/en/copilot/concepts/customizations/agent-skills)). Copy the
skills into one of those directories as above, or use GitHub CLI 2.90.0 or later, whose
`gh skill` command is in public preview:

```bash
gh skill install gamedev-skills/awesome-gamedev-agent-skills --all           # every skill + router
gh skill install gamedev-skills/awesome-gamedev-agent-skills godot-tilemap   # one skill
```

`gh skill` writes source-tracking metadata into each installed `SKILL.md` so `gh skill update`
can find newer versions; `--agent` and `--scope project|user` choose where the files go.

## Verify after installing

Open your agent and confirm the skill is listed (e.g. `/skills` in Claude Code, Kiro, Codex, or
Gemini). Then ask a question that should trigger it — for `godot-tilemap`, something like
"set up a tilemap with autotiling in Godot" — and confirm the skill activates.
