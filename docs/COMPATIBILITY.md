# Compatibility

Every skill in this repository is a plain `SKILL.md` folder in the
[Agent Skills](https://agentskills.io) open standard: YAML frontmatter (`name` + `description`)
followed by a Markdown playbook, with optional `references/`, `scripts/`, and `assets/`. The
standard was created by Anthropic and released as an open format; it is now read **natively** by a
large and growing set of AI coding agents and IDEs. There is no editor-specific rule file to
maintain and nothing to convert — the same file installs everywhere.

For step-by-step install commands, see [`INSTALLATION.md`](INSTALLATION.md).

## Game Loop in chat and coding tools

The [starter install](INSTALLATION.md#make-a-game) contains Game Loop, Game Visuals and a browser
tester. Game Loop works alone. Full-game requests go to Game Loop. A single bug or a
question can go straight to a specialist. The host decides whether to invoke a skill.

| Available tools | What the agent can check |
|---|---|
| Chat with file creation | Write a playable HTML file and give launch steps. Without a browser it cannot verify controls or visuals. |
| Local browser or Playwright | Launch the delivered game, exercise controls, collect errors, inspect screenshots and replay it. |
| Engine project with editor or CLI | Run the project's builds and tests. Some checks need a display, device, controller or multiple clients. |
| Persistent workspace | Keep builds and decisions across sessions. The Python checkpoint helper is optional. |

OpenAI documents [standalone and bundled skills](https://learn.chatgpt.com/docs/build-skills).
Installing a local skill doesn't add it to every online chat. A plain prompt from the
[Game Loop section](../README.md#game-loop)
works as a brief even in a tool without skill support. For GPT-6.3 Astra, Claude Opus 5.5
and other models, see [long sessions](INSTALLATION.md#long-sessions).

## TL;DR

- **A skill is just a folder with a `SKILL.md`.** Agents preload only `name` + `description`, then
  read the body when a request matches, then read bundled files on demand (progressive disclosure).
- **It's broadly supported.** Claude Code, Claude, Cursor, Windsurf, Cline, OpenAI Codex, Gemini
  CLI, GitHub Copilot, Kiro, Antigravity, VS Code, Roo Code, Junie, Trae, Factory, Tabnine, OpenCode, Goose and
  [many others](https://agentskills.io/clients) load the standard directly. Windsurf (Devin
  Desktop), Cline, Antigravity and Oh My Pi (omp) document native support in their own docs but
  are not listed in that client showcase.
- **One installer covers most of them.** `npx skills add gamedev-skills/awesome-gamedev-agent-skills`
  offers a choice of skills and target agents. Claude.ai uploads and Oh My Pi use their own routes (see [`INSTALLATION.md`](INSTALLATION.md)).
- **The skills here use only the portable core**, so a single tree works in every agent — no
  per-tool variants.

## Install in one line

The [`skills` CLI](https://www.npmjs.com/package/skills) is the package manager for the Agent
Skills ecosystem. It needs Node.js 22.20 or later, auto-detects your agent(s), and by default
keeps one copy of each skill in `.agents/skills/` and symlinks it into each other agent's skills
directory (`--copy` writes independent copies):

```bash
# choose skills and target agents, including the router and all 82 skills if wanted
npx skills add gamedev-skills/awesome-gamedev-agent-skills

# preview without installing
npx skills add gamedev-skills/awesome-gamedev-agent-skills --list

# target a specific agent, and/or install globally for every project
npx skills add gamedev-skills/awesome-gamedev-agent-skills -a cursor -g
```

The `skills` CLI finds the catalog under `skills/` and the master [`router/`](../router) skill
through this repo's Claude plugin marketplace manifest (`.claude-plugin/marketplace.json`). Claude
Code users can alternatively use the native plugin commands (see [`INSTALLATION.md`](INSTALLATION.md));
Codex is supported through the standard `.agents/skills/` layout and universal installer.

## Where each agent looks for skills

Skills install per-project (committed with your repo) or globally (every project). Paths can change
as tools evolve, so the `skills` CLI is the most reliable installer; the table below lists the
documented project locations and how each agent triggers a skill. Each row links to that agent's
own skills documentation.

| Agent | Project skills directory | How it triggers | Docs |
|-------|--------------------------|-----------------|------|
| **Claude Code** | `.claude/skills/` | auto by description · `/skill-name` · `/skills` menu | [docs](https://code.claude.com/docs/en/skills) |
| **Claude** (claude.ai) | upload the skill as a `.zip` | auto in chat | [docs](https://claude.com/docs/skills/how-to) |
| **Cursor** | `.agents/skills/` or `.cursor/skills/` (also reads `.claude/skills/`, `.codex/skills/`) | auto by description · `/skill-name` | [docs](https://cursor.com/docs/skills) |
| **Windsurf / Devin Desktop** (Devin Local agent) | `.devin/skills/` (preferred); also `.agents/skills/` and the legacy `.windsurf/skills/` | auto by description · `/skill-name` | [docs](https://docs.devin.ai/desktop/devin-local/customizations) |
| **Cline** | `.cline/skills/` (also `.clinerules/skills/`, `.claude/skills/`) | auto by description · `/skill-name` | [docs](https://docs.cline.bot/customization/skills) |
| **OpenAI Codex** | `.agents/skills/` | `$skill` · `/skills` · implicit | [docs](https://learn.chatgpt.com/docs/build-skills) |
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

> **Cline note.** Discovered skills are enabled by default; each skill has its own on/off toggle
> in Cline's skills panel.

> **Listing budget.** Agents preload every skill's description within a size limit and cut some
> descriptions past it. With many skills installed, install the router plus your engine's bundle
> rather than every skill. In Claude Code the budget is 1% of the context window; raise it with
> `skillListingBudgetFraction` (for example `0.02`) or `SLASH_COMMAND_TOOL_CHAR_BUDGET`
> ([docs](https://code.claude.com/docs/en/skills)). In Codex the list uses at most 2% of the
> context window (8,000 characters when the window is unknown); past that, Codex shortens
> descriptions and can omit skills. Set `skills.max_context_tokens` in `~/.codex/config.toml` to
> change it (capped at 10,000 tokens) ([docs](https://learn.chatgpt.com/docs/build-skills)).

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

1. List installed skills — `npx skills list`, or `/skills` inside agents that expose it.
2. Ask a prompt that should route — e.g. *"set up a tilemap with autotiling in Godot"* — and
   confirm the router loads the matching skill(s) before it edits code.

## Why this is portable

The standard formalizes two things: **progressive disclosure** (metadata → body → resources) and a
tiny required frontmatter contract (`name` + `description`). Any agent that implements the standard
can load any compliant skill, so a correct `SKILL.md` is portable by construction — the broad
adoption above is what turns "write it once" into "runs everywhere."

---

*Sources (checked 2026-11-30): the Agent Skills [specification](https://agentskills.io/specification)
and [client list](https://agentskills.io/clients); the [`skills` CLI](https://www.npmjs.com/package/skills)
and its [supported-agents list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md);
and each agent's skills docs linked in the table above.*
