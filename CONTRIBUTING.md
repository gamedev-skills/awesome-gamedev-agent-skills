# Contributing

Thanks for wanting to help. This collection values correct, lean, original skills over volume.

**Fixing something?** Send a PR, no need to ask first. If a skill has a fact wrong and you don't
have time for a PR, [tell us in one line](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/issues/new?template=fix.yml).

**Planning a new skill or engine?** [Open an issue](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/issues/new?template=new-skill.yml)
and wait for a yes before you write it. Every new skill adds its description to every full install,
so we add few of them, and many ideas fit better in a skill we already have. Then follow the
authoring standard in [`docs/SKILL-FORMAT.md`](docs/SKILL-FORMAT.md) and the
[PR checklist](#pr-checklist-the-rubric).

One person reviews everything here, so a reply can take a little while.

## Ground rules

- **No skills for one paid service, and no promotion.** We don't take skills that only work with
  one paid service or that promote the author's product. That includes links added to a skill
  we already have.
- **Say if you work on the tool.** You can write about an engine, library or tool you make. Just
  tell us in the issue or PR.
- **AI-written PRs are fine** if you ran the result and can answer questions about it yourself.
- **Everything is written from scratch.** Work from primary documentation (engine and framework docs,
  language references, platform specs). You may study other skills or projects for general patterns,
  but never copy their text or code, even if their license allows it. State the engine or runtime
  version your examples target, check that the code runs, and don't invent APIs.

## What a skill is

A skill is a directory containing a `SKILL.md` file, with optional resources that
support the workflow. It lives under the matching category in `skills/`:

```
skills/<category>/<skill-name>/
├── SKILL.md
├── agents/openai.yaml # optional Codex UI metadata
├── references/        # optional deeper material
├── scripts/           # optional deterministic helpers
└── assets/            # optional templates and starter files
```

The directory name **must equal** the skill's `name` frontmatter field.

Start from [`templates/SKILL.template.md`](templates/SKILL.template.md).

## PR checklist (the rubric)

A skill is ready to merge when all of the following are true:

- [ ] **Frontmatter valid.** `name` is ≤64 chars, lowercase letters/digits/hyphens only,
      no leading/trailing hyphen, and equals the folder name; `name` and `description`
      are the only committed frontmatter fields.
- [ ] **Description is a trigger.** `description` is non-empty, ≤1024 chars, and states
      both *what the skill does* and *when to use it*: engine and job first, the words users
      type, and a `Not for ...` clause naming the neighbouring skill.
- [ ] **Lean body.** `SKILL.md` is under ~500 lines; deeper material is pushed into
      `references/`. It skips what a strong model already knows.
- [ ] **Gotchas.** One `## Gotchas` heading with the real traps (symptom → cause → fix).
- [ ] **Runnable final check.** The workflow ends with something the agent can run (script,
      headless run, test, build log, grep). State any remaining manual check and what to look for.
      Ask for input only when it would change the next step.
- [ ] **References say when to read them.** Files over 100 lines start with a contents list,
      and no reference links to another reference.
- [ ] **Dated version notes.** Facts that go stale sit in `## Version notes` with
      "Last verified YYYY-MM-DD".
- [ ] **Evals.** A new skill adds 3 should and 1 near-miss prompt to `evals/triggers.json`
      ([format](evals/README.md)).
- [ ] **Progressive disclosure.** Name + description are enough to decide relevance; the
      body is loaded on demand.
- [ ] **Correct, version-pinned code.** Examples are tested/idiomatic and name the
      engine/runtime version. No invented APIs.
- [ ] **Original.** No copied text or code; written from primary docs.
- [ ] **Links resolve.** Any `references/` links in the skill point at real files.
- [ ] **Resources verified.** Scripts have `--help`, fail safely, and were exercised;
      templates/JSON parse; any `agents/openai.yaml` names the skill in its default prompt.
      Python project checkers live in `scripts/` with the shared checker shape; checks that
      run inside the engine (such as a `.gd` file run with `godot --headless --script`) live
      in `assets/` and run in place ([details](docs/SKILL-FORMAT.md#scripts)).
- [ ] **Validator passes** with no new warnings (see below).
- [ ] **No growth/marketing language** anywhere in committed files.

## Validator

Run the validator before pushing. It checks every `skills/**/SKILL.md` and
`router/SKILL.md` for the authoring contract. It also checks bundled resource links,
OpenAI UI metadata, JSON assets, router coverage, catalog counts, and plugin manifests:

```bash
python scripts/sync-catalog.py    # only when you add, rename or remove a skill
python scripts/validate-skills.py --strict
```

It exits non-zero and prints a report if anything fails. It also prints `WARNING` lines for
the writing rules (missing `Not for` clause or `## Gotchas` heading, long references without a
contents list, references linking to references). CI uses `--strict` and treats these warnings as errors.

Check the trigger eval file the same way:

```bash
python scripts/run-trigger-evals.py --check
```

To see whether your description gets picked, score it with a judge command you already have,
such as `claude -p` or `codex exec -`; see [`evals/README.md`](evals/README.md).

If you have Claude Code installed, `claude plugin validate --strict .` additionally checks
`.claude-plugin/marketplace.json` against Claude Code's own marketplace schema (JSON syntax,
required fields, entry names and relative paths).

Run regression tests locally. Engine-specific examples run when their toolchains are available.

```bash
python -m unittest discover -s tests -v
```

The documentation site is generated from the same frontmatter, so a skill's page
appears as soon as its `SKILL.md` is committed. To preview it locally:

```bash
python scripts/generate-site.py     # writes _site/ (git-ignored)
python scripts/check-site.py        # per-page title/description/canonical checks
```

For a later rebuild, use `python scripts/generate-site.py --clean`. Non-empty output
is refused without this flag, and `--clean` only replaces directories carrying the
generator's `.gamedev-skills-site` marker. Use a new or empty directory for `--out`;
the repository, its ancestors, filesystem roots, and symlink outputs are rejected.
Everything inside a marked output directory is disposable when you use `--clean`.

CI runs strict validation, the trigger check, tests and both site steps on pull requests.
It also exercises the browser helpers in Chromium and checks Godot examples across two releases.

### Game Loop and the browser suite

Run `npm ci --ignore-scripts`, `npx playwright install chromium` and `npm test` in
`tests/web/` with Node.js 24. For local engine test settings and the scope of each
check, see [Game Loop verification](evals/GAME-LOOP.md).

To build the [project download](docs/INSTALLATION.md#new-project-no-terminal), run
`python scripts/package-game-loop.py --out dist/game` from a Git checkout.
Use a new or empty folder. The script reads the full marketplace bundle from
`HEAD` and writes `gamedev-skills.zip` and `SHA256SUMS.txt`. The Pages build publishes
both files. The two hidden folders in **My Game** let different agents discover
the same library without requiring symlinks.

Run `python -m unittest tests.test_package_game_loop` to compare the package with
the checkout. For development of the [portable plugin](scripts/game-starter/plugin.json)
only, pass `--plugin` and choose a separate output folder.

Background reading: Anthropic's
[skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).

## Updating the router when you add a skill

Keep the body of [the router](router/SKILL.md) small. Some hosts show only skill names, or
cut descriptions from a full install, so the router also keeps a names-only list.

1. **Routing table and README.** Add a row with the name, triggers and any engine bindings to
   [the full table](router/references/routing-table.md), and a row to the README catalog. Update
   the router body if the skill changes a common first move or resolves an important overlap.
2. **Detection.** For a new engine or project-file signal, update the target table
   in the router and [engine detection](router/references/engine-detection.md).
3. **Composition (genres).** If it's a genre, list the skills it `composes:` so it links out
   instead of re-teaching primitives.
4. **Let the script do the rest.** Run `python scripts/sync-catalog.py` and commit what it changes.
   It writes the plugin bundles, the router's **All skills** list and every skill count. If another
   skill was merged before yours, merge `main` into your branch and run it again. It also clears
   merge conflicts in those lists.
5. **Re-validate.** Run the validator (it checks `router/SKILL.md` too) and confirm a sample
   prompt routes to the new skill.

Keep the router lean. Hosts that show descriptions pick mostly by `name` + `description`, so a
precise description (see [Required frontmatter](docs/SKILL-FORMAT.md#required-frontmatter))
does most of the routing work.

## Commits & PRs

- Use **conventional commits**: `feat(<category>): …`, `docs: …`, `chore: …`,
  `fix: …`, `refactor: …`. Example: `feat(godot): add godot-tilemap skill`.
- Keep PRs focused — ideally one skill (or one coherent change) per PR.
- Describe what you added/changed and how you verified the example code.
- Leave `CHANGELOG.md` alone. We write it at release, and edits there conflict with other PRs.

## Code of conduct

Be respectful and constructive. Assume good faith and keep reviews focused on the work.
