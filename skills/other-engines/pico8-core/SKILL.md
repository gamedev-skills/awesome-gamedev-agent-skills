---
name: pico8-core
description: >
  Builds and debugs PICO-8 0.2.7 carts in Lua: the .p8 file and its data sections,
  _update/_draw, btn/btnp input, map collision, cartdata saves, #include and the 8192-token and
  65535-character limits. Use for .p8 files, "program too large", "attempt to index global
  'math'", a cart that will not load, or code that calls math.floor or require. Not for LÖVE
  (`love2d-core`), Defold (`defold-core`) or publishing to itch.io (`itch-publish`).
---

# PICO-8 Core

Write, fix and check PICO-8 carts: the `.p8` text file, the game loop, input, map collision,
saves, and the limits that stop a cart from loading or running. Examples target **PICO-8
0.2.7**, which saves carts as `version 43`, and were run in it (see
[Version notes](#version-notes)). Keep an existing cart's version and style.

## When to use

- Use when writing or fixing a PICO-8 cart: a `.p8` file whose first line holds
  `pico-8 cartridge`, its `__lua__` code and `-->8` tabs, `#include` files, the `__gfx__`,
  `__map__`, `__sfx__` and other data sections, token and character counts, or `cartdata`
  saves.

**When *not* to use:** LÖVE or Defold projects (`love2d-core`, `defold-core`); uploading a
finished game to itch.io (`itch-publish`); engine-agnostic design handled by the related skills
below.

## Workflow

1. **Inspect first.** Read the header, every code tab, each `#include` and the file it names,
   and the data sections the request touches. Keep the cart's naming and layout: short names
   and `?` for `print` are often there to stay under the character limit.
2. **Write PICO-8 Lua, not Lua 5.x.** There is no standard library (`math`, `string`, `table`,
   `os`, `require` and `pcall` are all nil); use the globals in [PICO-8 Lua](#pico-8-lua).
   Draw sprites, the map and sounds in PICO-8's editors; when data rows must be written by
   hand, follow `references/cart-format.md`.
3. **Run the checker.** `python scripts/check_pico8_cart.py <cart.p8 or folder>` (path relative
   to this skill folder; Python 3.10+, no PICO-8 needed). Fix every `ERROR`: a header PICO-8
   will not load, more than 8192 tokens or 65535 characters, standard-library calls, code
   PICO-8 cannot parse (unclosed strings, comments and brackets, stray characters), `#include`
   problems, and `cartdata` problems: no call, a `dget` or `dset` just above the call, or a bad
   id. Warnings cover `//` written as division, tabs that an `#include` runs together, `\` in
   `#include` paths, malformed data rows, sfx notes PICO-8 cannot store, and files it could not
   read. The `NOTE` line gives tokens and characters as PICO-8's `INFO` counts them. Re-run
   until it exits 0.
4. **Run it in PICO-8.** Ask the user to `load` the cart in the PICO-8 console, type `info` and
   `run`, and report the counts and any error text. Error lines count from the top of their
   tab: line 1 of tab 0 is the line after `__lua__` (`line 26 (tab 0)` is file line 29 in a cart
   PICO-8 saved), and tab 1 starts after the first `-->8`. `INFO` also prints the compressed
   size, which the checker does not count: above 15616 bytes the cart still saves as `.p8` but
   not as `.p8.png`. For input, sound or anything on screen, ask what they see, and say what you
   could not verify. PICO-8 runs the copy it loaded: after editing the `.p8` on disk, `load` it
   again (edited `#include` files are read again on every `run`). Without a PICO-8 licence, the
   free Education Edition at https://www.pico-8-edu.com loads a `.p8` dropped onto the page, but
   a dropped cart cannot `#include` files; its `printh()` lines go to the browser's developer
   console.

## Patterns

### The cart file

```text
pico-8 cartridge // http://www.pico-8.com
version 43
__lua__
function _init()
end
-->8
-- the second code tab
```

Line 1 must hold `pico-8 cartridge` in lower case; a blank line before it, or upper case, gives
`could not load`. Line 2 is the version: a newer one than the running PICO-8 gives
`could not load: future version`, and a `__lua__` moved up to line 2 is read as the version, so
none of the code loads. `-->8` on its own line starts the next code tab. In files PICO-8 saves,
the data sections (`__gfx__`, `__gff__`, `__label__`, `__map__`, `__sfx__`, `__music__`) come
after the code; their row formats are in `references/cart-format.md`.

### Game loop, input and map collision

A complete cart body: the player is sprite 1, walls are map cells whose sprite has flag 0 set,
and ❎ saves the furthest x reached.

```lua
function _init()
 cartdata("mygame_v1") -- once, before any dget or dset
 best=dget(0)
 p={x=60,y=60}
 rw,rh=32,16 -- the room's size in map cells, from the map's top-left
end

-- true if the map cell under pixel x,y holds a sprite with flag 0 set
function solid(x,y)
 return fget(mget(x\8,y\8),0)
end

-- any corner of an 8x8 box at x,y
function hits(x,y)
 return solid(x,y) or solid(x+7,y)
  or solid(x,y+7) or solid(x+7,y+7)
end

function _update60() -- 60 updates a second; _update gives 30
 local dx,dy=0,0
 if (btn(⬅️)) dx-=1
 if (btn(➡️)) dx+=1
 if (btn(⬆️)) dy-=1
 if (btn(⬇️)) dy+=1
 if (not hits(p.x+dx,p.y)) p.x+=dx
 if (not hits(p.x,p.y+dy)) p.y+=dy
 if btnp(❎) then -- true on the press, then repeats while held
  sfx(0)
  best=max(best,p.x)
  dset(0,best)
 end
end

function _draw()
 cls()
 -- follow the player, but stop at the room's edges
 camera(mid(0,p.x-60,rw*8-128),mid(0,p.y-60,rh*8-128))
 map()
 spr(1,p.x,p.y)
 camera() -- back to screen space for the hud
 print("best "..best.." x "..p.x,1,1,7)
end
```

- `btn(b)` is true while a button is held. `btnp(b)` is true on the press, again 15 frames
  later, then every 4 frames while held (30 and 8 frames under `_update60`);
  `poke(0x5f5c,255)` turns the repeat off. Buttons are 0-5, the same values as the glyphs
  ⬅️➡️⬆️⬇️🅾️❎; on a keyboard 🅾️ is Z and ❎ is X.
- `camera(x,y)` puts world position x,y at the screen's top-left for everything drawn after it.
  Clamping it with `mid` keeps the space outside the room off screen; `camera()` resets it for
  the HUD.
- `mget(cx,cy)` returns the sprite in a map cell (cells are 8 pixels, so `x\8`) and `fget(n,f)`
  one of its 8 flags, which are set in the sprite editor and saved in `__gff__`. `map()` skips
  cells holding sprite 0, and colour 0 is transparent in `spr` and `map` until
  `palt(0,false)`.

### Saving with cartdata

`cartdata(id)` opens 64 saved numbers, `dget(0)` to `dget(63)`, which read 0 until set and are
still there after PICO-8 restarts. Call it once, before any `dget` or `dset`. The id is 1 to 64
characters from `a-z`, `0-9`, `_` and `-`; prefix it with your name so it does not collide with
another cart's. A second `cartdata` call switches to that id's numbers without an error, and
`dset` past index 63 stores nothing.

### PICO-8 Lua

| Lua 5.x | PICO-8 |
|---|---|
| `math.floor`, `math.sqrt`, ... | globals: `flr ceil abs min max mid sgn sqrt` |
| `math.random(n)` | `rnd(n)` is 0 ≤ x < n; `flr(rnd(n))+1` for 1 to n |
| `math.sin(r)`, `math.cos(r)` | `sin(t)`, `cos(t)` take turns (0-1), and `sin` is inverted: `sin(0.25)` is -1 |
| `math.atan2(y, x)` | `atan2(dx, dy)` in turns: `atan2(1,0)` is 0, `atan2(0,-1)` is 0.25 |
| `string.sub`, `string.byte`, `string.char` | `sub(s,i,j)`, `ord(s,i)`, `chr(n)`; `#s` is the length |
| `s:len()`, `s:sub(1,2)`, `s:upper()` | strings have no methods: `#s`, `sub(s,1,2)`; `s[1]` is the first character |
| `tonumber(s)`, `string.format` | `tonum(s)`; join with `..` (numbers convert) or `tostr(n)` |
| `table.insert(t, i, v)`, `table.remove(t, i)` | `add(t,v,i)`, `deli(t,i)`; `add(t,v)` appends, `del(t,v)` removes the value v |
| `table.sort` | none: write a short insertion sort |
| `require "x"`, `dofile` | `#include x.lua` on its own line |
| `pcall(f)` | `coresume(cocreate(f))` returns false and the message when f fails |
| `error(msg)` | `assert(false, msg)` or `stop(msg)` |
| `os.time()`, `os.date()` | `time()` (seconds since the cart started), `stat(80)`-`stat(85)` UTC and `stat(90)`-`stat(95)` local date and time |

- Numbers are 16.16 fixed point: `32767+1` is -32768 and `0x7fff.ffff` is the largest value.
  There are no exponents: `1e3` is a syntax error.
- `\` divides and floors (`7\2` is 3, `-7\2` is -4), and `-7 % 3` is 2.
- `//` starts a comment, so `x=7//2` sets x to 7 without an error.
- Bitwise operators replace `bit32`: `& | ^^ ~ << >> >>>` (`^^` is xor; `-8>>1` is -4,
  `-8>>>1` is 32764).
- PICO-8 also accepts `+=` and `-=`, `!=`, a one-line `if (cond) statement` without `then`
  and `end`, and `?expr` for `print`.

## Gotchas

- **`could not load`** → line 1 is not `pico-8 cartridge` in lower case, or a blank line comes
  first. Start the file with the two header lines above.
- **`program too large`** when the cart runs → more than 8192 tokens, counting `#include`
  files. Shorten code or move data into the sprite sheet or map; the checker's `NOTE` and
  `INFO` both show the count.
- **`could not load: code size > 64k`** → the cart's own code is over 65535 characters.
  Code in `#include` files does not count towards that, but the cart then stops when it runs:
  **`program exceeds char limit`** when the total is over 65536, or **`#include file too long`**
  when a file does not fit after the code above it. Splitting a cart into files does not raise
  the limit.
- **`attempt to index global 'math' (a nil value)`**, **`attempt to call global 'require'
  (a nil value)`** or **`attempt to call method 'sub' (a nil value)`** → Lua 5.x code. Use the
  [PICO-8 Lua](#pico-8-lua) globals and `#include`.
- **A value is wrong but nothing errors, e.g. `x=7//2` sets x to 7** → `//` starts a comment
  in PICO-8. Write `7\2`.
- **`could not #include file: "inc.lua"` and `try without the quotes`** → write
  `#include inc.lua`, with no quotes and no comment after it; paths are relative to the cart and
  use `/`.
- **`unexpected symbol near '#'` on an `#include` line** → the `#include` is inside an included
  file, and includes are not nested: move it into the cart itself. Or it is not written as
  `#include name`, in lower case and on a line of its own.
- **After `#include lib.p8`, one tab's code runs into the next (a syntax error, or code that
  never runs)** → a whole `.p8`, or a `.lua` file with `-->8` lines, is inserted with its tabs
  joined and no line break between them, so a `--` comment at the end of one tab swallows the
  next tab's first line. End each tab with an empty line, or include tabs one at a time
  (`#include lib.p8:1`).
- **`dget called before cartdata()`** (or `dset`) → call `cartdata` in `_init`, before any
  `dget` or `dset`.
- **`cart data id: bad char`**, **`bad cart data id`** → the id has a character outside `a-z`,
  `0-9`, `_` and `-` (upper case and spaces included), or is empty. An id over 64 characters
  fails without a message and the first `dset` stops with `dset called before cartdata()`.
- **`compressed code size too large` and `could not save` when saving `.p8.png`** → the
  compressed code is over 15616 bytes (`INFO` shows it). The `.p8` still saves; shrink the
  code until `INFO` shows less than 15616.
- **`warning: label is blank` when saving `.p8.png`** → run the cart and press CTRL-7 to
  capture the screen as the label.
- **A counter or timer jumps from 32767 to -32768** → fixed-point overflow wraps. Count
  seconds, not frames, or reset the counter.
- **Trig code ported from Lua 5.x moves or turns the wrong way** → angles are turns (0-1), not
  radians, and `sin` is inverted (`sin(0.25)` is -1).
- **A held button fires again and again** → that is `btnp`'s repeat. Use `poke(0x5f5c,255)` or
  track the previous `btn` state yourself.
- **Black parts of a sprite are see-through, or map cells holding sprite 0 stay empty** →
  colour 0 is transparent until `palt(0,false)`, and `map()` skips sprite 0. Draw solid tiles
  from sprite 1 up.

## References

- Read `references/cart-format.md` before writing or repairing a data section by hand, or when
  the checker's counts and `INFO` disagree: the row format of every section, how tokens and
  characters are counted, and how `#include` inserts files and tabs.
- Run `scripts/check_pico8_cart.py` after editing a cart (workflow step 3); `--help` lists
  every check.

## Related skills

- `game-feel`, `platformer`, `puzzle` — design guidance to build with this skill's loop.
- `game-jam`, `prototype-fast` — scope for the short projects PICO-8 is often used for.
- `save-systems` — what to save; `cartdata` gives 64 numbers to save it in.
- `love2d-core`, `defold-core` — the other Lua engines in this catalog.
- `itch-publish` — uploading the finished game to itch.io.

## Version notes

Last verified: 2026-12-11.

- PICO-8 0.2.7 is the version the official manual documents; it saves carts as `version 43`.
- Every example, count and quoted error above was run in the PICO-8 0.2.7 Education Edition
  (`pico8_edu_0207.js`) at https://www.pico-8-edu.com, which shows them in capitals. Its
  `export` command prints `EXPORT IS UNAVAILABLE`, so HTML and binary export are not covered.
- The Education Edition does not find `#include` paths written with `\` (`could not #include
  file`); `/` works.
- Sources: [PICO-8 manual](https://www.lexaloffle.com/dl/docs/pico-8_manual.html),
  [PICO-8 Education Edition](https://www.pico-8-edu.com).
