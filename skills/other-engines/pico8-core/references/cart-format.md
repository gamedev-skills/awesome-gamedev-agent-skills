# PICO-8 cart format

Contents: [File layout](#file-layout) · [Data sections](#data-sections) ·
[Counting tokens](#counting-tokens) · [Counting characters](#counting-characters) ·
[#include](#include)

Everything here was checked against PICO-8 0.2.7 (Education Edition): files were loaded,
`INFO` was compared with the checker, and the data was read back with `peek`, `mget`, `fget`
and saves.

## File layout

```text
pico-8 cartridge // http://www.pico-8.com
version 43
__lua__
-- tab 0
-->8
-- tab 1
__gfx__
...
```

- Line 1 must contain `pico-8 cartridge` in lower case. A leading space is fine; a blank line
  before it, upper case or a missing header gives `could not load`.
- Line 2 is read as the version. PICO-8 0.2.7 writes `version 43`; a larger number gives
  `could not load: future version`. A section header on line 2 is not seen.
- The code runs from `__lua__` to the next section header. Each `-->8` line starts a new tab
  (tab 0, 1, ...), and errors name the tab: `syntax error line 2 (tab 0)`.
- Files with CRLF line endings or a UTF-8 byte order mark load as well.
- When PICO-8 saves, the data sections come after the code and empty sections are left out
  (a cart with only a label and one sound gets `__lua__`, `__label__` and `__sfx__`).

## Data sections

| Section | Rows | One row |
|---|---|---|
| `__gfx__` | up to 128 | 128 hex digits, one colour (0-f) per pixel |
| `__gff__` | up to 2 | 256 hex digits: one byte of flags per sprite, sprites 0-127 then 128-255 |
| `__label__` | up to 128 | 128 characters, one per pixel: `0`-`9` and `a`-`f` for colours 0-15, `g`-`v` for colours 128-143 |
| `__map__` | up to 32 | 256 hex digits: two per cell (the sprite number), 128 cells |
| `__sfx__` | up to 64 | 8 hex digits of settings, then 32 notes of 5 hex digits |
| `__music__` | up to 64 | 2 hex digits of flags, a space, then 8 hex digits, two per channel |

- **Sprites.** Sprite n covers `__gfx__` rows `8*(n\16)` to `8*(n\16)+7` and columns `8*(n%16)`
  to `8*(n%16)+7`. Rows 64-127 hold sprites 128-255 and are the same memory as map rows 32-63:
  a 33rd `__map__` row is loaded as map row 32, on top of `__gfx__` row 64.
- **Flags.** In `__gff__`, the two digits of sprite n are its flags as one byte: `01` sets flag
  0, `03` flags 0 and 1. `fget(n,f)` reads one flag and `fget(n)` the byte.
- **Label.** Do not draw it by hand: run the cart, press CTRL-7 to capture the screen, and
  save. Saving a `.p8.png` with no label warns `label is blank`.
- **Sounds.** The settings' digits 3-4 are the speed (`01100000` is speed 16). A note is pitch
  (2 digits, `00`-`3f`), waveform (`0`-`f`), volume (`0`-`7`) and effect (`0`-`7`); a pitch,
  volume or effect above those values is not stored as written. Make sounds in the sfx
  editor; when saving, PICO-8 leaves out the empty rows after the last sound.

## Counting tokens

`INFO` and the checker count the same way, `#include` files included:

- Every name, number, string, operator and opening bracket is one token; `?` counts as one.
- Free: `,` `.` `:` `;` `::`, closing brackets, `end`, `local` and comments.
- A `-` or `~` written straight against a number, where it cannot be a subtraction, is part of
  the number: `a=-1` is 3 tokens and `b=2-1` is 5.

Over 8192 tokens, `run` stops with `program too large` and `8193 / 8192 tokens`.

## Counting characters

`INFO` counts every character of the code, including `-->8` lines, the blank lines before the
first data section, and a glyph such as ⬅️ as one character. For `#include`, it removes the
whole line (indentation too) and adds the inserted code: a `.lua` file plus 2 characters, and 1
more when the `#include` is the last line of the code; a whole `.p8`, its tabs joined with no
line break.

The 65535-character load limit applies to the code as written in the file
(`LOADED NAME.P8 (N CHARS)` shows that count, `#include` lines and all). Included code does not
count toward it, but when the cart runs, the program with its included code is cut off at 65535
characters.

## #include

- `#include file.lua` on its own line, indented or not, inserts the file. An `#include` inside a
  long string or a comment is ignored.
- Paths are relative to the cart and use `/` (`#include lib/player.lua`). Quotes give
  `could not #include file: "inc.lua"` and `try without the quotes`; a missing file gives
  `could not #include file: nope.lua`.
- `#include lib.p8` inserts every code tab of that cart, joined with no line break between them.
  `#include lib.p8:1` inserts tab 1 only, and a tab that does not exist gives
  `could not find tab 5`. A `.p8.png` cart can be included too; the checker cannot read its
  code, so its tokens and characters are not in the `NOTE`.
- Included files are read on every `run`, so edits to them show without a new `load`.
- An `#include` inside an included file is not processed: the cart stops with `unexpected symbol
  near '#'` on that line.
