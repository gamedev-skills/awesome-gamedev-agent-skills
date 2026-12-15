---
name: prototype-fast
description: >
  Tests a game mechanic quickly with a playable prototype, or scopes a vertical slice
  for a pitch. Use for a throwaway greybox, deciding what needs to be real, or whether
  to keep a prototype. Not for delivering a finished game (game-loop), jam deadlines
  (game-jam) or level blockouts (level-design).
---

# Prototype Fast

Get a mechanic playable fast to learn whether it is worth building. Aim for a
decision grounded in playable evidence. A pitch slice can also demonstrate target quality.

## When to use

- Validating one mechanic or "what if", a quick slice of one interaction, or de-risking an idea
  before committing real time.

**Not for:** a jam with a deadline and submission (`game-jam`); level layout and blockout
(`level-design`); shipping (`steam-publish`, `itch-publish`); the production build of a
validated feature (engine or genre skill).

## Workflow

1. **Pick the question.** Identify the uncertainty that could change the design, the
   action worth trying and a sign to keep or drop it. Use the user's timebox. A sentence
   can be enough. For a team, the brief below can live in `prototypes/<idea>/BRIEF.md`.
2. **Isolate the experiment.** Use a throwaway folder or a project test scene. Keep it
   out of the shipping build. Preserve existing architecture when the code will be reused.
3. **Spend effort on what matters.** For a timing test, shapes and a clear input cue may
   suffice. If the question depends on music or lighting, put that in the prototype.
4. **Make it observable.** Track the values relevant to this test, such as time to first
   success or the timing window. Expose a tuning variable. Use a trace or temporary HUD.
5. **Play, compare, decide.** Try the mechanic, make a deliberate mistake, then retry.
   Compare with the original question. Keep it, cut it or change one thing and test again.
   Use uncoached player feedback if available. A self-test can show whether a mechanic
   works. It cannot establish that other people want to replay it.

### When the goal is a vertical slice

A publisher looking at one minute of play needs to see the game's promise and how well
the team can deliver it. Choose a representative stretch with a decision, a consequence
and a payoff. Make the controls, signature mechanic, camera, feedback and intended look
real. One authored encounter can stand in for procedural levels. Mock a shop preview
or skip the world map if neither matters. Label any staged content in the pitch notes.

Test the slice from a cold launch through the payoff and a retry. Check performance on the
presentation machine. A linear demo should still respond to mistakes. If planning is all
the user requested, explain what to show and what to cut without creating a project.

## Patterns

### 1. `BRIEF.md`

```text
QUESTION:   The one thing this must prove, ideally yes/no.
CORE VERB:  The single action the player repeats.
THROWAWAY:  yes (default) | no, because ...
TIMEBOX:    e.g. 60 min; stop when it ends, even if unfinished.
KEEP IF:    observable signal (see Pattern 3).
KILL IF:    observable signal.
RESULT:     <date> keep | kill | retune - evidence from the playtest
```

### 2. Only the verb is real (engine-neutral pseudocode)

```text
const RUN_SPEED = 8.0, JUMP_VELOCITY = 12.0, GRAB_WINDOW = 0.15   # tune here

on update(dt):
    read_input()
    apply_core_mechanic(dt)                  # the only thing being tested
    draw_box(player)                         # a box, not a sprite
    draw_debug_hud(speed, airtime, window_hits, time_to_first_success)
    # enemies, menus, saves, audio, art: stubbed or absent
```

### 3. Keep, kill or retune

```text
KEEP when, with placeholder art:
  - a fresh player does the core verb on purpose within about 30 s, unprompted, and
  - they replay the loop without being asked.
KILL when:
  - the verb only feels good after it is explained, or
  - making it fun needs systems far beyond the prototype, or
  - art or levels are being added to avoid admitting the verb is flat.
RETUNE when one value is clearly off (too slow, window too tight): change it, play again.
```

## Verify

Run these yourself before handing the prototype to the user:

1. It launches from the command line (the engine's run or headless command, or a local web
   server on `127.0.0.1`) with no errors in the log or console.
2. The loop completes: start, perform the verb, succeed or fail, restart. Drive it with a
   scripted input or a short automated run where the engine allows; otherwise play it once.
3. The observed gameplay values change as expected, using a trace or HUD as appropriate.
4. `git status` (or a search for imports) shows nothing outside `prototypes/<idea>/` changed
   and the main game does not import it.
5. Record a provisional or final decision and the evidence for it. Name any unknowns.

## Gotchas

- **Polishing too early.** Art, menus and audio make a flat verb look finished and delay the
  verdict.
- **No kill criteria.** Without a written "kill if", every prototype "has potential" and nothing
  is cut. Decide the signal before anyone is attached to the code.
- **Building systems instead of the mechanic.** Inventory, saves and settings are not the
  question. Stub them.
- **The spike becomes the product.** A keep authorizes a rewrite in the real project, not a
  copy-paste of prototype code and its assumptions.
- **Prototyping inside the real codebase.** It tangles experiments with shipping systems and
  makes the spike expensive to delete.
- **Only the author playtests.** Familiarity hides friction. If an uncoached player or
  a recording is available, watch the first attempt. Without one, separate mechanical
  observations from guesses about what a new player would do.

## Related skills

- `game-jam`: the same scope discipline under a deadline with a submission.
- `level-design`: when the question is about a level's layout rather than a mechanic.
- `game-feel`: juice, only after the verb is proven.
- Engine cores (`godot-gdscript`, `phaser-core`, `love2d-core`, `unity-csharp-scripting`, ...)
  for the greybox itself and for the rewrite after a keep.
