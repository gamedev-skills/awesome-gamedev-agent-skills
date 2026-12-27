---
name: prototype-fast
description: >
  Builds a quick throwaway prototype to answer one question, usually "is this mechanic
  fun?", or scopes a vertical slice for a pitch. Use for "prototype this", a quick
  playable test of one idea, a greybox or whether to keep prototype code. Not for
  "make me a game" or a whole game (game-loop), jam deadlines (game-jam) or level
  blockouts (level-design).
---

# Prototype Fast

Get a mechanic playable fast to learn whether it is worth building. The output is a
**decision** (keep, kill or retune) written in `BRIEF.md`, not a product. A pitch slice
can also demonstrate target quality.

## When to use

- Validating one mechanic or "what if", a quick slice of one interaction, or de-risking an idea
  before committing real time.

**Not for:** a jam with a deadline and submission (`game-jam`); level layout and blockout
(`level-design`); shipping (`steam-publish`, `itch-publish`); the production build of a
validated feature (engine or genre skill).

## Workflow

1. **Write the brief first** to `prototypes/<idea>/BRIEF.md` (Pattern 1): the uncertainty
   that could change the design, the core verb, keep and kill signals and the user's
   timebox. Confirm it with the user unless their request already states the question.
   Two questions means two prototypes. One that tests everything decides nothing.
2. **Default to throwaway, and contain it.** Build in `prototypes/<idea>/` (in Unity,
   `Assets/Prototypes/<idea>/`) or a test scene the main game never imports. Hard-code
   values as named constants (step 4). One file is fine. Add structure only when
   the user says the code will grow, and then follow the existing architecture. Prototypes
   that pretend to be production code rot into the shipping codebase.
3. **Greybox everything but the verb.** Boxes, capsules, the engine's default font, no
   audio or one debug beep. If the question depends on music, lighting or a camera, make
   that part real too.
4. **Instrument the question.** Show the values being judged (speed, timing window, time
   to first success) in a debug HUD or trace. Put tuning values in named constants at the
   top of the file, so a retune is a one-line change.
5. **Run it yourself first** (Verify). Try the mechanic, make a deliberate mistake, then
   retry. A self-test shows whether the mechanic works, not whether others want to replay it.
6. **Get an uncoached playtest.** Ask the user to play without explanation and report: did
   they do the core verb unprompted, how long did it take, did they replay, what felt off?
   If someone else can play, ask the user to watch them and report the same.
7. **Make the call against the brief** and add the RESULT line to `BRIEF.md`: keep (plan a
   rewrite in the real project), kill (one line on what was learned) or retune (change one
   constant and play again). Without a playtest yet, mark the result provisional.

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
3. The debug HUD or trace shows the values named in the brief, and they change as expected.
4. `git status` (or a search for imports) shows nothing outside the prototype folder changed
   and the main game does not import it.
5. `BRIEF.md` has a RESULT line with the evidence: final after the user's playtest, or
   marked provisional with what still needs a player.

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
- **Only the author playtests.** The author knows the controls and the intent. One uncoached
  player reveals more in two minutes than an hour of self-play, so ask for that report
  rather than judging fun yourself. Until it arrives, separate mechanical observations from
  guesses about what a new player would do.

## Related skills

- `game-jam`: the same scope discipline under a deadline with a submission.
- `level-design`: when the question is about a level's layout rather than a mechanic.
- `game-feel`: juice, only after the verb is proven.
- Engine cores (`godot-gdscript`, `phaser-core`, `love2d-core`, `unity-csharp-scripting`, ...)
  for the greybox itself and for the rewrite after a keep.
