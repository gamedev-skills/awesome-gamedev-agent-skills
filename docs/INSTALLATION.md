# Installation

## Make a game

**In Claude Code**, install the plugin. It has **83 skills and the router**, and adds
[one line](#the-line-the-plugin-adds) to the start of each session so Claude uses them.

```bash
claude plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

**In any other agent**, run this in the folder where you want to work. It installs the same
skills and adds [one line](#make-skills-start-on-their-own) to the project's `AGENTS.md`. The
[skills CLI](https://github.com/vercel-labs/skills) needs Node.js 22.20 or later.

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -y &&
  printf '\n%s\n' 'For any game-development task, load the `router` skill first and follow the skill it points to.' >> AGENTS.md
```

That command is for macOS, Linux, WSL and Git Bash. In PowerShell, or for Gemini CLI, paste this
to your coding agent:

```text
Run `npx skills add gamedev-skills/awesome-gamedev-agent-skills -y` in this project. Then
add the line below to the instruction file you read: GEMINI.md if you are Gemini CLI,
CLAUDE.md if you are Claude Code and this project or a folder above it has one, otherwise
AGENTS.md. Skip it if the line is already there:
For any game-development task, load the `router` skill first and follow the skill it points to.
```

The installer detects your coding agents. Omit `-y` to choose individual skills or
review updates before replacing matching files. To update later, run only the `npx`
part, so the line isn't added twice.

Open the folder in your agent. Describe a game you’d like to play, or ask for a
change to an existing project. [Game Loop](../README.md#game-loop) can take an
idea through playable builds and playtests. To try the controls, your agent
needs access to a browser, an editor or another way to run the game.

### Make skills start on their own

Agents see a short list of skills and often answer without opening one. The router line
below tells them to start with the router, which then opens the skill for the task. The
commands above add it for you. After any other install, add it yourself or ask your agent to.

```text
For any game-development task, load the `router` skill first and follow the skill it points to.
```

| Agent | Put the line in |
|---|---|
| Claude Code | Nothing to add with the `gamedev` or `router` [plugin](#claude-code-plugin). Otherwise `CLAUDE.md` if there is one, or `AGENTS.md` (Claude Code 2.1.277 or later). |
| Codex, Cursor (Grok Build), GitHub Copilot | `AGENTS.md` |
| Gemini CLI | `GEMINI.md`, or list `AGENTS.md` in the `context.fileName` setting |

**A `CLAUDE.md` in a parent folder hides `AGENTS.md` too.** Claude Code
[ignores `AGENTS.md`](https://code.claude.com/docs/en/memory#agents-md) when the project or any
folder above it has a `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md`, even if the project
is its own Git repository. Your personal `~/.claude/CLAUDE.md` doesn't count. To keep both files,
put a `CLAUDE.md` containing `@AGENTS.md` next to your `AGENTS.md`.

If a skill still doesn't start, name it: `/router` or `/game-loop` in Claude Code and
Cursor (`/gamedev:router` with the plugin), `$router` or `$game-loop` in Codex. [Codex CLI lists skill names only](#gemini-cli--codex-cli-shared-location),
so the line matters most there.

### New project, no terminal

[Download the project folder](https://gamedev-skills.github.io/awesome-gamedev-agent-skills/downloads/gamedev-skills.zip).
Unzip it and open **My Game** in your coding agent. Keep the hidden folders inside.
The download contains the same library and router as the command above, plus an
`AGENTS.md` with the router line.

The folder works in apps that read `.agents/skills/` or `.claude/skills/`.
For a different location, [check your agent’s directory](COMPATIBILITY.md#where-each-agent-looks-for-skills)
and copy the contents of one skills folder there.

### Other ways to start

- [Choose individual skills](#universal-installer-any-agent) for an existing project.
- [Install manually](#install-folders-by-hand) or use your agent’s native plugin support below.
- [Upload a skill to Claude](#claudeai) if you use it on the web. Each upload contains one skill folder.
- In a chat without project access, you can still [use the example as a brief](../README.md#game-loop).

## Long sessions

**Arcade** is the default. **Ultra** removes the improvement count limit. You can say
“Work for up to two days, keep a playable build, and stop early if you're done.”
Each host controls how long it can run and what the run costs. Start with a small
limit if you're unsure. An art request like “ultra HD” only changes the look.

- **Codex in the ChatGPT desktop app.** Where available, turn on **Settings → General →
  Persistent mode**. Choose **GPT-6.3 Astra**, select **∞**, then describe the game and
  the budget, or type `/goal` with the goal and a time limit. OpenAI warns this can use
  substantially more tokens. [Long-running work](https://learn.chatgpt.com/docs/long-running-work)
- **Claude Code.** Start the run with `/goal` so Claude keeps working between turns, for
  example `/goal Game Loop has handed over a tested build, or stop after 3 hours`. Give it
  a project and a way to run the game. [Goal](https://code.claude.com/docs/en/goal)
- **Other agents.** Pick your strongest model, then give it the project, a time or pass
  limit, and a way to run the game.
- **After an interruption.** Open the same folder and say “Resume Game Loop. Check the
  last good build, honor the original budget and keep going.” If the agent used the
  [optional journal](../skills/workflows/game-loop/references/checkpoints.md), the agent
  finds it from the project folder. From anywhere else, paste the “Resume Game Loop from …”
  line that ended the last hand-over. Keep the game files, too. If you enabled snapshots for a
  single-file game, the agent can recover its best build to a new file.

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
`cp -R router .claude/skills/` after creating `.claude/skills/`. Individual skills also work on their own.

First get the files: `git clone https://github.com/gamedev-skills/awesome-gamedev-agent-skills`,
or download the [repository ZIP](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/archive/refs/heads/main.zip)
and unzip it. Run the examples below from that folder in a POSIX shell, and change the
destination (such as `.claude/skills/`) to the matching folder in your project. On
Windows, this PowerShell example copies a Godot skill and the router; change the
destination in both lines the same way. Repeating a manual copy replaces files of the
same name, so preserve any local edits first. Afterwards, add the
[router line](#make-skills-start-on-their-own) to your project.

```powershell
New-Item -ItemType Directory -Path .claude/skills -Force | Out-Null
Copy-Item -LiteralPath skills/godot/godot-tilemap,router -Destination .claude/skills -Recurse -Force
```

## Universal installer (any agent)

The [installer](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add)
can also show the catalog, target an agent or install just one skill.

```bash
# Preview the catalog
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# Choose a skill
npx skills add gamedev-skills/awesome-gamedev-agent-skills --skill game-feel

# Target one agent
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor
```

By default, the CLI uses a shared project folder and links it to agent-specific
directories where needed. Use `--copy` for independent copies or `-g` to install
across projects. Check the result with `npx skills list`. If a skill is missing,
reopen the project and [check your agent’s directory](COMPATIBILITY.md#where-each-agent-looks-for-skills).

## Claude Code plugin

This repository also works as a [Claude Code marketplace](../.claude-plugin/marketplace.json).
To install the full library and router with the native plugin on Claude Code 2.1.292 or later, run

```bash
claude plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills
```

Inside a Claude Code session, `/plugin install gamedev --marketplace gamedev-skills/awesome-gamedev-agent-skills`
works from 2.1.275. If you already installed the library with the skills CLI, you can skip
this. Installing both can cause duplicate entries.

For earlier versions, add the marketplace first.

```bash
claude plugin marketplace add gamedev-skills/awesome-gamedev-agent-skills
claude plugin install gamedev@awesome-gamedev-agent-skills
```

For a smaller install, choose a bundle. Each engine and category has its own plugin.

```bash
claude plugin install router@awesome-gamedev-agent-skills        # routes among installed skills
claude plugin install godot@awesome-gamedev-agent-skills         # engine: godot | unity | unreal | ebitengine | web-engines | other-engines
claude plugin install disciplines@awesome-gamedev-agent-skills   # cross-engine concepts
claude plugin install genres@awesome-gamedev-agent-skills        # genre templates
claude plugin install workflows@awesome-gamedev-agent-skills     # Game Loop / jam / prototype / shipping
```

Verify with `/plugin` or `/skills` inside Claude Code, or `claude plugin list` in your shell. Plugin
skills are namespaced by plugin, so to invoke one directly type `/<plugin>:<skill>`, for example
`/gamedev:router` or `/godot:godot-tilemap`.

Add `--scope project` to `claude plugin marketplace add` and `claude plugin install` to record
them in the project's settings and share them with your team. To pick up a new release, run
`claude plugin marketplace update awesome-gamedev-agent-skills`, then
`claude plugin update gamedev@awesome-gamedev-agent-skills` (or the plugin you installed), and
restart Claude Code.

**Many skills installed?** Claude Code fits the list of skill descriptions into 1% of
the context window by default. If space runs out it can drop descriptions for less
frequently used skills. Where available, run `/skill-doctor` to see usage and context
cost. For a smaller install, use `router` and your engine bundle.
For a larger list, see [Claude Code's skill budget](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short)
and the `skillListingBudgetFraction` setting.

### The line the plugin adds

The `gamedev` and `router` plugins run one small `SessionStart` hook. When a session starts,
and after `/clear` or compaction, it prints this line for Claude to read:

```text
For any game-development task, load the `gamedev:router` skill first and follow the skill it points to.
```

It is a plain `echo` that costs about 45 tokens. It reads no files, sends nothing anywhere and
doesn't show up in the chat. With the `router` plugin the line names `router:router`. The other
bundles don't add it. `gamedev` already includes the router, so you don't need both; with both
installed, Claude sees a line from each.

To turn it off:

- **In one project:** run `claude plugin disable gamedev@awesome-gamedev-agent-skills --scope local`
  there. This turns off the skills in that project as well.
- **Keep the skills, drop the line:** Claude Code can't switch off a single plugin hook. Install with
  the [skills CLI](#universal-installer-any-agent) or choose bundles other than `gamedev` and
  `router`. If you use no other hooks, you can set `"disableAllHooks": true` in your
  [settings](https://code.claude.com/docs/en/hooks#disable-or-remove-hooks).

To have the plugin in your game project only, run the install command there with `--scope local`.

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

For all projects, copy into `~/.claude/skills/` instead. Claude Code can pick a skill from its
`description`, and the [router line](#make-skills-start-on-their-own) makes that much more
likely. `/skills` opens an interactive menu.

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

Codex can also install the library as a native plugin. It reads this repository's
Claude Code marketplace, so the bundles are the same:

```bash
codex plugin marketplace add gamedev-skills/awesome-gamedev-agent-skills
codex plugin add gamedev@awesome-gamedev-agent-skills   # or router@… plus godot@…, unity@…, web-engines@…
```

Plugin skills show up as `gamedev:<name>`. Start a new session after installing.

- **Gemini CLI:** manage and verify with `/skills`; activation prompts for consent. Gemini
  CLI reads `GEMINI.md`, so put the [router line](#make-skills-start-on-their-own) there.
- **Codex CLI:** list with `/skills`, or mention `$router` or `$godot-tilemap`. Since Codex
  CLI 0.176, the model sees skill names only, not descriptions, so a skill whose name
  doesn't match the request rarely starts by itself. Add the
  [router line](#make-skills-start-on-their-own) to `AGENTS.md`. To show descriptions
  again, set `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml`
  and restart Codex ([docs](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli)).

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
# Cursor (Grok Build) — project; use ~/.cursor/skills for global. Cursor also reads .agents/skills and .claude/skills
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

Cursor is now named Grok Build. Its terminal app reads `.grok/skills/` or `.claude/skills/` but
not the project's `.agents/skills/`, so terminal users install with `-a grok`:

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a grok -y
```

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
"set up a tilemap with autotiling in Godot" — and confirm the skill activates. The router says
which skill it is using. If nothing starts, check that the
[router line](#make-skills-start-on-their-own) is in the file your agent reads.
