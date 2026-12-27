# Compatibility

Every skill in this repository is a plain `SKILL.md` folder in the
[Agent Skills](https://agentskills.io) open standard: YAML frontmatter (`name` + `description`)
followed by a Markdown playbook, with optional `references/`, `scripts/`, and `assets/`. The
standard was created by Anthropic and released as an open format, and many AI coding agents and
IDEs now read it natively. There is no editor-specific rule file to maintain and nothing to
convert — the same file installs everywhere.

For step-by-step install commands, see [`INSTALLATION.md`](INSTALLATION.md).

## TL;DR

- **A skill is just a folder with a `SKILL.md`.** Agents preload a short list of skills, then
  read the body when a request matches, then read bundled files on demand (progressive disclosure).
- **It's broadly supported.** Claude Code, Claude, Cursor, Windsurf, Cline, OpenAI Codex, Gemini
  CLI, GitHub Copilot, Kiro, Antigravity, VS Code, Roo Code, Junie, Trae, Factory, Tabnine, OpenCode, Goose and
  [many others](https://agentskills.io/clients) load the standard directly. Windsurf (Devin
  Desktop), Cline, Antigravity and Oh My Pi (omp) document native support in their own docs but
  are not listed in that client showcase.
- **One installer covers most of them.** `npx skills add gamedev-skills/awesome-gamedev-agent-skills -y`
  installs the library and router for detected agents. Claude.ai uploads and Oh My Pi use their own routes (see [`INSTALLATION.md`](INSTALLATION.md)).
- **One line makes skills start on their own.** Agents often answer without opening a skill.
  Add the [router line](#make-skills-start-on-their-own) to the instruction file your agent
  reads.
- **The skills here use only the portable core**, so a single tree works in every agent — no
  per-tool variants.

## Make skills start on their own

Add this line to the project's instruction file:

```text
For any game-development task, load the `router` skill first and follow the skill it points to.
```

| Agent | Instruction file | Source |
|---|---|---|
| Claude Code | Nothing to add if you use [our plugin](INSTALLATION.md#claude-code-plugin). Otherwise `CLAUDE.md` if the project or a folder above it has one, since Claude Code then ignores `AGENTS.md`. If neither does, `AGENTS.md` (2.1.277 or later) | [memory docs](https://code.claude.com/docs/en/memory#agents-md) |
| Codex | `AGENTS.md` | [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Cursor (Grok Build) | `AGENTS.md` | [rules docs](https://docs.grok.com/build/agents-window/rules) |
| GitHub Copilot | `AGENTS.md` | [repository instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions) |
| Gemini CLI | `GEMINI.md`, or `AGENTS.md` once it is listed in `context.fileName` | [GEMINI.md docs](https://geminicli.com/docs/cli/gemini-md/) |

The line matters most in Codex CLI, which since 0.176 shows the model skill names without
descriptions. To bring descriptions back, set `omit_skill_descriptions = false` under
`[features]` in `~/.codex/config.toml` and restart Codex
([docs](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli)).
To start a skill by hand, use `/router` in Claude Code and Cursor or `$router` in Codex.

## Game Loop in chat and coding tools

The [same library](INSTALLATION.md#make-a-game) works across coding agents. The
router matches a request to the project and the task. [Game Loop](../README.md#game-loop)
can build a new game or refine an existing one. The host determines which tools
the agent can use.

| Available tools | What the agent can check |
|---|---|
| Chat with file creation | Write a playable HTML file and give launch steps. Without a browser it cannot verify controls or visuals. |
| Local browser or Playwright | Launch the delivered game, exercise controls, collect errors, inspect screenshots and replay it. |
| Engine project with editor or CLI | Run the project's builds and tests. Some checks need a display, device, controller or multiple clients. |
| Persistent workspace | Keep builds and decisions across sessions. The Python checkpoint helper is optional. |

Skills installed in a project aren't available in web chats. In a chat without skills, paste a
prompt from the [Game Loop section](../README.md#game-loop) as a brief. For long runs, see
[long sessions](INSTALLATION.md#long-sessions).

## Install in one line

The [`skills` CLI](https://www.npmjs.com/package/skills) is a package manager for Agent Skills.
It needs Node.js 22.20 or later, auto-detects your agent(s), and by default
keeps one copy of each skill in `.agents/skills/` and symlinks it into each other agent's skills
directory (`--copy` writes independent copies):

```bash
# Install the full library and router for this project
npx skills add gamedev-skills/awesome-gamedev-agent-skills -y

# preview without installing
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# target a specific agent, and/or install globally for every project
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor -g
```

The `skills` CLI finds the catalog under `skills/` and the master [`router/`](../router) skill
through this repo's Claude plugin marketplace manifest (`.claude-plugin/marketplace.json`). Claude
Code and Codex users can alternatively use their native plugin commands (see [`INSTALLATION.md`](INSTALLATION.md)).

## Where each agent looks for skills

Skills install per-project (committed with your repo) or globally (every project). Paths can change
as tools evolve, so the `skills` CLI is the most reliable installer; the table below lists the
documented project locations and how each agent triggers a skill. Each row links to that agent's
own skills documentation.

| Agent | Project skills directory | How it triggers | Docs |
|-------|--------------------------|-----------------|------|
| **Claude Code** | `.claude/skills/` | auto by description · `/skill-name` · `/skills` menu | [docs](https://code.claude.com/docs/en/skills) |
| **Claude** (claude.ai) | upload the skill as a `.zip` | auto in chat | [docs](https://claude.com/docs/skills/how-to) |
| **Cursor** (Grok Build) | `.agents/skills/` or `.cursor/skills/` (also reads `.claude/skills/`, `.codex/skills/`) | auto by description · `/skill-name` | [docs](https://docs.grok.com/build/agents-window/skills) |
| **Windsurf / Devin Desktop** (Devin Local agent) | `.devin/skills/` (preferred); also `.agents/skills/` and the legacy `.windsurf/skills/` | auto by description · `/skill-name` | [docs](https://docs.devin.ai/desktop/devin-local/customizations) |
| **Cline** | `.cline/skills/` (also `.clinerules/skills/`, `.claude/skills/`) | auto by description · `/skill-name` | [docs](https://docs.cline.bot/customization/skills) |
| **OpenAI Codex** | `.agents/skills/` | `$skill` · `/skills` · implicit by name (CLI 0.176+ hides descriptions) | [docs](https://learn.chatgpt.com/docs/build-skills) |
| **Gemini CLI** | `.agents/skills/` or `.gemini/skills/` | activation + consent · `/skills` | [docs](https://geminicli.com/docs/cli/skills/) |
| **GitHub Copilot** | `.github/skills/`, `.claude/skills/`, or `.agents/skills/` | auto by description | [docs](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) |
| **Antigravity** (Google) | `.agents/skills/` (global `~/.gemini/config/skills/`) | auto by description · `/skill-name` | [docs](https://antigravity.google/docs/skills) |
| **Kiro** | `.kiro/skills/` (+ `~/.kiro/skills/`) | auto by description · `/skill-name` | [docs](https://kiro.dev/docs/skills/) |
| **OpenCode** | `.opencode/skills/` (also `.agents/skills/`, `.claude/skills/`) | auto by description | [docs](https://opencode.ai/docs/skills) |
| **Oh My Pi** (omp) | `.omp/skills/` (project; walks up) · `~/.omp/agent/skills/` (global) | auto by description · `/skill:<name>` | [docs](https://github.com/can1357/oh-my-pi/blob/main/docs/skills.md) |
| **Others** (VS Code, Roo Code, Junie, Trae, Factory, Tabnine, Goose, …) | see each tool | varies | [client list](https://agentskills.io/clients) |

`.agents/skills/` is the shared, cross-agent convention that many tools read, which is why one copy
there can serve several agents at once. The `skills` CLI maps each agent to its own location
automatically. One mismatch to know about: for `-a cline` the CLI writes to `.agents/skills/`, a
path Cline's skills page does not list, so if Cline does not show the skills, copy them into
`.cline/skills/` instead.

> **Kiro note.** The default Kiro agent auto-loads skills from `.kiro/skills/` and
> `~/.kiro/skills/` with no extra setup. A **custom** agent must opt in via its `resources`, e.g.
> `"resources": ["skill://.kiro/skills/*/SKILL.md"]`.

> **Grok Build note.** Cursor is now named Grok Build, and the Cursor row above is its desktop
> app. Its terminal app reads `.grok/skills/` or `.claude/skills/` but not the project's
> `.agents/skills/`, so terminal users install with `-a grok`
> ([docs](https://docs.grok.com/build/features/skills-plugins-marketplaces)).

> **Cline note.** Discovered skills are enabled by default; each skill has its own on/off toggle
> in Cline's skills panel.

> **Listing budget.** Agents preload every skill's description within a size limit and cut some
> descriptions past it. With many skills installed, install the router plus your engine's bundle
> rather than every skill. In Claude Code the budget is 1% of the context window; raise it with
> `skillListingBudgetFraction` (for example `0.02`) or `SLASH_COMMAND_TOOL_CHAR_BUDGET`
> ([docs](https://code.claude.com/docs/en/skills)). In Codex the list uses at most 2% of the
> context window (8,000 characters when the window is unknown). Since CLI 0.176 it holds names
> and locations only unless you turn descriptions back on. Set `skills.max_context_tokens` in
> `~/.codex/config.toml` to change the limit (capped at 10,000 tokens)
> ([docs](https://learn.chatgpt.com/docs/build-skills)). The
> [router line](#make-skills-start-on-their-own) helps here too: the router lists every skill
> by name, so it can still point to a skill whose description was cut.

## Compatibility boundary

A basic skill—`name`, `description`, a Markdown body, and optional `scripts/`, `references/`, and
`assets/`—is the shared contract. Clients may expose extra behavior, but extension keys and plugin
metadata are not assumed to be portable. Every committed `SKILL.md` therefore uses only the two
required frontmatter fields. Agent presentation lives beside the skill, such as
`agents/openai.yaml`, and distribution metadata lives at repository root.

## What's in a committed `SKILL.md` (the portable core)

- **Frontmatter:** exactly `name` (1–64 chars; lowercase, digits, hyphens; equals the folder name)
  and `description` (≤1024 chars; says *what it does* **and** *when to use it*).
- **Body:** the open-standard playbook — when-to-use, workflow, patterns, pitfalls, references —
  kept under ~500 lines, with depth pushed into `references/`.

The validator rejects extra frontmatter in this catalog and checks bundled OpenAI metadata
separately. This keeps the source unambiguous while recognizing that the open specification defines
optional fields other repositories may choose to use.

## Verify after installing

See [Verify after installing](INSTALLATION.md#verify-after-installing) in the install guide.

---

*Sources (checked 2026-11-30): the Agent Skills [specification](https://agentskills.io/specification)
and [client list](https://agentskills.io/clients); the [`skills` CLI](https://www.npmjs.com/package/skills)
and its [supported-agents list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md);
and each agent's skills docs linked in the table above. Instruction files and the Codex
skill list checked 2026-12-16. Grok Build's skill folders checked 2026-12-20.*
