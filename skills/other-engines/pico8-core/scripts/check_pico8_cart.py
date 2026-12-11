#!/usr/bin/env python3
"""Check PICO-8 .p8 carts for problems that stop them running. Read-only.

Run it after editing a cart's code, the files it #includes, or its data
sections by hand. It reads .p8 text carts and their #include files and needs
no PICO-8 install.

What it checks:

* The header: line 1 must hold ``pico-8 cartridge`` (otherwise PICO-8 will
  not load the file) and line 2 must not be ``__lua__`` (PICO-8 reads line 2
  as the version, so the code would never be read).
* Tokens and characters, counted the way PICO-8's INFO command counts them:
  every tab plus the code of each #include file. For tokens, commas,
  periods, colons, semicolons, closing brackets, ``end``, ``local`` and
  comments are free, and a minus sign written directly before a number is
  part of the number. More than 8192 tokens is an error. More than 65535
  characters is an error when the cart's own code is that long (PICO-8 will
  not load it) and a warning when the #include files push it over (PICO-8
  cuts the program off there). Each cart gets a NOTE with both counts.
* The Lua standard library, which PICO-8 does not have: ``math.``,
  ``string.``, ``table.``, ``os.``, ``io.``, ``coroutine.``, ``debug.``,
  ``utf8.``, ``package.`` and ``bit32.``, and the globals ``require``,
  ``tonumber``, ``pcall``, ``xpcall``, ``error``, ``dofile``, ``loadstring``
  and ``collectgarbage``. Using one is an error unless the cart defines that
  name itself; the fix names the PICO-8 function to use.
* ``#include``: the file, or the tab in ``file.p8:N``, must exist relative to
  the cart. An ``#include`` inside an included file is an error (PICO-8 does
  not process it and stops with a syntax error). Including a whole ``.p8``
  joins its tabs without line breaks, which is a warning when two tabs meet
  on non-empty lines. A backslash in the path is a warning.
* Code PICO-8 cannot read: unterminated strings and long comments, brackets
  that do not match and characters that are not valid outside a string.
  ``x // 2`` is a warning: ``//`` starts a comment in PICO-8, so the division
  is silently dropped. The checker does not parse Lua, so a missing ``end``
  only shows when the cart runs.
* ``cartdata()``: a literal id must be 1-64 characters from a-z, 0-9, _ and
  -. ``dget``/``dset`` with no ``cartdata`` call is an error, and so is one
  written above the cart's only ``cartdata`` call with no ``end`` between
  the two.
* Data sections written by PICO-8's editors (``__gfx__``, ``__label__``,
  ``__gff__``, ``__map__``, ``__sfx__``, ``__music__``): rows with the wrong
  length or characters, too many rows, and sfx notes PICO-8 cannot store.
  These usually come from a hand edit that went wrong.

Not checked: the compressed size (run INFO in PICO-8), Lua syntax beyond
brackets, and anything that happens at run time.

Exit codes: 0 no errors, 1 errors (or warnings with --strict),
2 usage problem or no .p8 cart found.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TOOL = "check_pico8_cart"
SCHEMA = 1

HEADER = "pico-8 cartridge"
TOKEN_LIMIT = 8192  # more stops the cart: "program too large"
CHAR_LIMIT = 65535  # more and the cart does not load: "code size > 64k"
COMPRESSED_LIMIT = 15616  # the limit INFO prints in 0.2.7; a larger .p8.png save fails

KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto", "if",
    "in", "local", "nil", "not", "or", "repeat", "return", "then", "true", "until", "while",
}
# Tokens PICO-8 does not count. An opening bracket counts once for the pair.
FREE_TOKENS = {",", ".", ":", ";", "::", ")", "]", "}", "end", "local"}
PUNCTUATION = set("+-*/\\%&|^<>=~#()[]{};,?@$.:")
WHITESPACE = " \t\r\n"
HEX_DIGITS = "0123456789abcdefABCDEF"
BRACKETS = {"(": ")", "[": "]", "{": "}"}

# Lua standard library tables. PICO-8 provides its own globals instead.
STDLIB_TABLES = {
    "math": "PICO-8's maths functions are globals: flr, ceil, abs, min, max, mid, sqrt, sin, cos, "
            "atan2, rnd, srand, sgn.",
    "string": "PICO-8's string functions are globals: sub, ord, chr, split, tostr, tonum; #s is the "
              "length.",
    "table": "PICO-8's table functions are globals: add, del, deli, count, all, foreach, unpack.",
    "os": "Use time() for seconds since the cart started, or stat(80) to stat(95) for the date and "
          "time.",
    "io": "Use printh(text) for the host console and print(text) for the screen.",
    "coroutine": "PICO-8's coroutine functions are globals: cocreate, coresume, costatus, yield.",
    "debug": "There is no debug library; use printh(), assert() and stop().",
    "utf8": "PICO-8 strings hold P8SCII characters, not UTF-8; use ord() and chr().",
    "package": "There are no modules; split code into files with #include.",
    "bit32": "Use the bitwise operators & | ^^ ~ << >> >>>.",
}
STDLIB_FIXES = {
    "math.floor": "flr(x)",
    "math.ceil": "ceil(x)",
    "math.abs": "abs(x)",
    "math.min": "min(a, b)",
    "math.max": "max(a, b)",
    "math.sqrt": "sqrt(x)",
    "math.fmod": "a % b (in PICO-8, -7 % 3 is 2)",
    "math.random": "rnd(n), which returns 0 <= x < n (flr(rnd(n)) + 1 for a whole number from 1 to n)",
    "math.randomseed": "srand(seed)",
    "math.sin": "sin(turns): angles run 0..1, and sin is inverted for screen space (sin(0.25) is -1)",
    "math.cos": "cos(turns): angles run 0..1, not radians",
    "math.atan": "atan2(dx, dy): x comes first and the result is in turns (0..1)",
    "math.atan2": "atan2(dx, dy): x comes first and the result is in turns (0..1)",
    "math.pi": "turns instead of radians: 0.5 is half a turn",
    "math.huge": "0x7fff.ffff, the largest number",
    "string.sub": "sub(s, i, j)",
    "string.len": "#s",
    "string.byte": "ord(s, i)",
    "string.char": "chr(n)",
    "string.format": ".. to join strings (numbers convert) or tostr(n)",
    "table.insert": "add(t, v), or add(t, v, i) to insert at index i",
    "table.remove": "deli(t, i) to remove by index, or del(t, v) to remove a value",
    "table.concat": "a loop that joins with ..",
    "table.sort": "a short insertion sort of your own (PICO-8 has no sort)",
    "table.unpack": "unpack(t)",
    "table.pack": "pack(...)",
    "os.time": "time() for seconds since the cart started, or stat(80) to stat(85) for UTC time",
    "os.clock": "time()",
    "os.date": "stat(90) to stat(95) for the local date and time",
    "io.write": "printh(text)",
    "coroutine.create": "cocreate(f)",
    "coroutine.resume": "coresume(c, ...)",
    "coroutine.status": "costatus(c)",
    "coroutine.yield": "yield()",
    "coroutine.wrap": "cocreate(f) with coresume(c)",
}
# Lua globals PICO-8 does not define.
MISSING_GLOBALS = {
    "require": "#include file.lua on its own line",
    "tonumber": "tonum(s)",
    "pcall": "coresume(cocreate(f)), which returns false and the message when f fails",
    "xpcall": "coresume(cocreate(f)), which returns false and the message when f fails",
    "error": "assert(false, message) or stop(message)",
    "dofile": "#include file.lua",
    "loadstring": "nothing: PICO-8 has no loadstring, and its load() does not run code",
    "collectgarbage": "nothing; stat(0) reports how much Lua memory is in use",
}

CARTDATA_ID_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789_-")
CARTDATA_ID_MAX = 64
TAB_SUFFIX_RE = re.compile(r"(.*):([0-9a-fA-F])")
# The text of a // comment that reads like the right-hand side of a division, as in "x // 8".
SLASH_DIVISION_RE = re.compile(
    r"//[ \t]*(?:0[xX][0-9a-fA-F.]+|0[bB][01.]+|[0-9][0-9.]*)[ \t]*(?:$|[-+*/\\%^<>=~&|,)\]}])")

# Data sections: (most rows PICO-8 writes, characters per row, allowed characters, what a row is).
SECTIONS = {
    "gfx": (128, 128, set("0123456789abcdef"),
            "Each __gfx__ row is 128 pixels, one hex digit (colour 0-f) per pixel; sprite n covers "
            "rows 8*(n\\16) to 8*(n\\16)+7 and columns 8*(n%16) to 8*(n%16)+7."),
    "label": (128, 128, set("0123456789abcdefghijklmnopqrstuv"),
              "Each __label__ row is 128 pixels, one character (0-9 or a-v) per pixel. Capture a new "
              "label instead of editing it: run the cart and press CTRL-7."),
    "gff": (2, 256, set("0123456789abcdef"),
            "__gff__ has 2 rows of 128 sprites, two hex digits of flags per sprite."),
    "map": (32, 256, set("0123456789abcdef"),
            "Each __map__ row is 128 tiles, two hex digits (a sprite number) per tile. Map rows "
            "32-63 share memory with sprites 128-255 and are saved in the bottom half of __gfx__."),
    "sfx": (64, 168, set("0123456789abcdef"),
            "Each __sfx__ row is one sound: 8 hex digits of settings, then 32 notes of 5 hex "
            "digits (pitch 00-3f, waveform 0-f, volume 0-7, effect 0-7). Edit sounds in PICO-8's "
            "sfx editor."),
}
MUSIC_ROW_RE = re.compile(r"[0-9a-fA-F]{2} [0-9a-fA-F]{8}")
MUSIC_FIX = ("Each __music__ row is one pattern: 2 hex digits of flags, a space, then 8 hex digits, "
             "two per channel. Edit patterns in PICO-8's music editor.")
# The highest value PICO-8 stores for each part of an sfx note; a larger value changes the note.
SFX_NOTE_PARTS = (("pitch", 0, 2, 0x3F), ("volume", 3, 4, 7), ("effect", 4, 5, 7))


@dataclass
class Issue:
    severity: str  # "error", "warning" or "note"
    code: str
    file: str
    line: int | None
    message: str
    fix: str

    def as_dict(self) -> dict:
        return {"code": self.code, "file": self.file, "line": self.line, "message": self.message, "fix": self.fix}


@dataclass
class Token:
    kind: str  # "num", "str", "name", "kw" or "op"
    text: str
    start: int
    end: int
    line: int


@dataclass
class Include:
    target: str
    line: int
    length: int  # characters on the whole directive line, which PICO-8 replaces with the file


@dataclass
class Lexed:
    tokens: list[Token] = field(default_factory=list)
    includes: list[Include] = field(default_factory=list)
    problems: list[tuple[str, int, str, str]] = field(default_factory=list)  # code, line, message, fix
    slash_divisions: list[tuple[int, str]] = field(default_factory=list)  # line, comment text


@dataclass
class Piece:
    """One source of a program: the cart's own code or one #include'd file or tab."""

    file: str
    lexed: Lexed
    offset: int  # file line = offset + line within the code


@dataclass
class Cart:
    path: Path
    is_cart: bool
    code: str
    code_line: int  # file line of the first code line
    sections: dict[str, list[tuple[int, str]]]  # data section -> [(file line, row)]
    header_ok: bool = True  # line 1 holds the "pico-8 cartridge" header
    lua_on_line2: bool = False  # PICO-8 reads line 2 as the version, so a __lua__ there is never seen


# ---------------------------------------------------------------- reading


def read_text(path: Path) -> str:
    """Read a text file, tolerating a UTF-8 BOM, CRLF line endings and bad bytes."""
    text = path.read_bytes().decode("utf-8", errors="replace")
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def read_cart(path: Path) -> Cart:
    lines = read_text(path).split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    header_ok = bool(lines) and HEADER in lines[0]
    is_cart = any(HEADER in line for line in lines[:5])
    section = None
    code_lines: list[str] = []
    code_line = 0
    sections: dict[str, list[tuple[int, str]]] = {}
    for number, line in enumerate(lines, 1):
        clean = line.strip()
        if line.startswith("__") and clean.endswith("__") and len(clean) > 4:
            section = clean[2:-2]
            if section == "lua" and not code_line:
                is_cart = True
                code_line = number + 1
            elif section in SECTIONS or section == "music":
                sections.setdefault(section, [])
            continue
        if section == "lua":
            code_lines.append(line)
        elif section in sections and clean:
            sections[section].append((number, clean))
    lua_on_line2 = len(lines) > 1 and lines[1].strip() == "__lua__"
    return Cart(path, is_cart, "\n".join(code_lines), code_line or len(lines) + 1, sections,
                header_ok, lua_on_line2)


def split_tabs(code: str) -> list[tuple[int, str]]:
    """Split code at the editor's tab breaks: (lines before the tab, tab code) per tab."""
    tabs, current, start = [], [], 0
    for index, line in enumerate(code.split("\n")):
        if line == "-->8":
            tabs.append((start, "\n".join(current)))
            current, start = [], index + 1
        else:
            current.append(line)
    tabs.append((start, "\n".join(current)))
    return tabs


# ---------------------------------------------------------------- lexing


def is_name_char(ch: str) -> bool:
    # P8SCII glyphs above 0x7f (button symbols, kana) are valid in names; in a .p8 file they
    # are stored as Unicode characters.
    return ch.isalnum() or ch == "_" if ch.isascii() else True


def long_bracket_end(code: str, i: int) -> int | None:
    """code[i] is '['. Return the index after the matching close, None if this is not a long
    bracket opener, or -1 if the long bracket is never closed."""
    j = i + 1
    while j < len(code) and code[j] == "=":
        j += 1
    if j >= len(code) or code[j] != "[":
        return None
    close = "]" + "=" * (j - i - 1) + "]"
    end = code.find(close, j + 1)
    return -1 if end < 0 else end + len(close)


def lex(code: str) -> Lexed:
    """Split PICO-8 Lua into tokens, following PICO-8's own lexer rules (// comments, ?, !=,
    \\, ^^, >>>, <<>, >><, @, % and $ are PICO-8 additions to Lua 5.2)."""
    out = Lexed()
    tokens = out.tokens
    i, n, line = 0, len(code), 1
    at_line_start, line_begin = True, 0
    while i < n:
        ch = code[i]
        if ch in WHITESPACE:
            if ch == "\n":
                line += 1
                at_line_start, line_begin = True, i + 1
            i += 1
            continue
        line_start, at_line_start = at_line_start, False

        if ch == "#" and line_start and code[i + 1:i + 2] not in ("", " ", "\t", "\r", "\n", "("):
            end = code.find("\n", i)
            end = n if end < 0 else end
            words = code[i:end].split(None, 1)
            if words[0] == "#include" and len(words) == 2:
                out.includes.append(Include(words[1].strip(), line, end - line_begin))
                i = end
                continue

        if "0" <= ch <= "9" or (ch == "." and "0" <= code[i + 1:i + 2] <= "9"):
            if code.startswith(("0x", "0X"), i):
                digits, j = HEX_DIGITS, i + 2
            elif code.startswith(("0b", "0B"), i):
                digits, j = "01", i + 2
            else:
                digits, j = "0123456789", i
            while j < n and (code[j] in digits or code[j] == "."):
                j += 1
            tokens.append(Token("num", code[i:j], i, j, line))
            i = j
        elif is_name_char(ch):
            j = i + 1
            while j < n and is_name_char(code[j]):
                j += 1
            word = code[i:j]
            tokens.append(Token("kw" if word in KEYWORDS else "name", word, i, j, line))
            i = j
        elif ch in "\"'":
            j, closed = i + 1, False
            while j < n and code[j] != "\n":
                if code[j] == "\\":
                    if code[j + 1:j + 2] == "z":  # \z skips the line break and indentation after it
                        j += 2
                        while j < n and code[j] in WHITESPACE:
                            j += 1
                    else:
                        j += 2  # an escaped character, including an escaped line break
                    continue
                j += 1
                if code[j - 1] == ch:
                    closed = True
                    break
            if not closed:
                out.problems.append(("string-unclosed", line, "A string is not closed on this line.",
                                     "Close the quote; write \\n for a line break inside a string."))
            tokens.append(Token("str", code[i:j], i, j, line))
            line += code.count("\n", i, j)
            i = j
        elif ch == "[" and code[i + 1:i + 2] in ("[", "="):
            end = long_bracket_end(code, i)
            if end is None:
                out.problems.append(("invalid-char", line, "'[=' is not followed by '[' to open a long string.",
                                     "Write a long string as [[...]] or [=[...]=]."))
                tokens.append(Token("op", "[", i, i + 1, line))
                i += 1
            elif end < 0:
                out.problems.append(("long-unclosed", line, "This long string is never closed.",
                                     "Close it with ]] (with as many = signs as the opening bracket)."))
                tokens.append(Token("str", code[i:], i, n, line))
                i = n
            else:
                tokens.append(Token("str", code[i:end], i, end, line))
                line += code.count("\n", i, end)
                i = end
        elif code.startswith("--", i):
            if code[i + 2:i + 3] == "[":
                end = long_bracket_end(code, i + 2)
                if end is not None and end >= 0:
                    line += code.count("\n", i, end)
                    i = end
                    continue
                if end == -1:
                    out.problems.append(("long-unclosed", line, "This long comment is never closed.",
                                         "Close it with ]] (with as many = signs as the opening bracket)."))
            end = code.find("\n", i)
            i = n if end < 0 else end
        elif code.startswith("//", i):
            end = code.find("\n", i)
            end = n if end < 0 else end
            previous = tokens[-1] if tokens else None
            if (previous is not None and previous.line == line
                    and (previous.kind in ("name", "num") or previous.text in (")", "]"))
                    and SLASH_DIVISION_RE.match(code, i, end)):
                out.slash_divisions.append((line, code[i:end].strip()))
            i = end
        elif ch in PUNCTUATION:
            j = i + 1
            if ch in ".:/^<>" and code[j:j + 1] == ch:
                j += 1
                if ch in ".>" and code[j:j + 1] == ch:  # ... and >>>
                    j += 1
                    if ch == ">" and code[j:j + 1] == "=":
                        j += 1
                elif ch in "<>" and code[j:j + 1] == (">" if ch == "<" else "<"):  # <<> and >><
                    j += 1
                    if code[j:j + 1] == "=":
                        j += 1
                elif ch in "./^<>" and code[j:j + 1] == "=":  # ..= ^^= <<= >>=
                    j += 1
            elif ch in "+-*/\\%&|^<>=~" and code[j:j + 1] == "=":
                j += 1
            tokens.append(Token("op", code[i:j], i, j, line))
            i = j
        elif code.startswith("!=", i):
            tokens.append(Token("op", "!=", i, i + 2, line))
            i += 2
        else:
            out.problems.append(("invalid-char", line,
                                 f"The character {ch!r} is not valid outside a string or comment.",
                                 "Remove it or put it in a string; not-equal is != or ~=."))
            i += 1
    return out


def count_tokens(tokens: list[Token]) -> int:
    count = 0
    for index, token in enumerate(tokens):
        if token.kind in ("op", "kw") and token.text in FREE_TOKENS:
            continue
        if token.text in ("-", "~") and token.kind == "op" and 0 < index < len(tokens) - 1:
            following, before = tokens[index + 1], tokens[index - 1]
            if (following.kind == "num" and following.start == token.end
                    and before.kind not in ("num", "str", "name")
                    and before.text not in (")", "]", "}", ";", "end")):
                continue  # -1 is one token, unless the minus is a subtraction
        count += 1
    return count


def text_chars(text: str) -> int:
    # Button glyphs such as the left arrow are stored with a trailing variation selector
    # (U+FE0F) that is not a separate PICO-8 character.
    return len(text) - text.count("\ufe0f")


def defined_names(tokens: list[Token]) -> set[str]:
    """Globals and locals the program defines itself (math = {}, local function require...)."""
    names = set()
    for index, token in enumerate(tokens):
        before = tokens[index - 1].text if index else ""
        after = tokens[index + 1].text if index + 1 < len(tokens) else ""
        if token.kind == "kw" and token.text == "local":
            j = index + 1
            if j < len(tokens) and tokens[j].text == "function":
                j += 1
            while j < len(tokens) and tokens[j].kind == "name":
                names.add(tokens[j].text)
                if j + 1 < len(tokens) and tokens[j + 1].text == ",":
                    j += 2
                else:
                    break
        elif token.kind == "name" and before not in (".", ":"):
            if after == "=" or (before == "function" and after == "("):
                names.add(token.text)
    return names


# ---------------------------------------------------------------- checks


class Checker:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.issues: list[Issue] = []
        self.seen: set[tuple] = set()
        self.files: set[Path] = set()

    def rel(self, path: Path) -> str:
        try:
            return Path(os.path.relpath(path, self.root)).as_posix()
        except ValueError:  # another drive on Windows
            return path.as_posix()

    def add(self, severity: str, code: str, file: str, line: int | None, message: str, fix: str) -> None:
        key = (severity, code, file, line, message)
        if key not in self.seen:
            self.seen.add(key)
            self.issues.append(Issue(severity, code, file, line, message, fix))

    def check_cart(self, cart: Cart) -> None:
        name = self.rel(cart.path)
        if not cart.header_ok:
            self.add("error", "header", name, 1,
                     f"Line 1 is not the '{HEADER}' header, so PICO-8 does not load the file "
                     "('could not load').",
                     "Start the file with the two lines PICO-8 writes: 'pico-8 cartridge // "
                     "http://www.pico-8.com' and 'version 43'. Nothing, not even an empty line, may "
                     "come before them.")
        elif cart.lua_on_line2:
            self.add("error", "header", name, 2,
                     "__lua__ is on line 2, where PICO-8 reads the version, so none of the code below "
                     "it loads.",
                     "Put 'version 43' on line 2, as PICO-8 writes it, and __lua__ after it.")
        self.check_sections(cart, name)
        lexed = lex(cart.code)
        pieces = [Piece(name, lexed, cart.code_line - 1)]
        own_chars = chars = text_chars(cart.code)
        last_line = cart.code.count("\n") + 1
        complete, files = True, 0
        for include in lexed.includes:
            found = self.include(cart, name, include)
            if found is None:
                complete = False
                continue
            new_pieces, inserted = found
            pieces += new_pieces
            files += 1
            # PICO-8 swaps the directive line for the code; a directive on the last line adds one.
            chars += inserted - include.length + (include.line == last_line)
        self.check_program(name, pieces, own_chars, chars, files, complete)

    def include(self, cart: Cart, name: str, include: Include) -> tuple[list[Piece], int] | None:
        """Resolve one #include: the pieces of code it inserts and their length in characters."""
        line = cart.code_line - 1 + include.line
        target, tab = include.target, None
        if "\\" in target:
            target = target.replace("\\", "/")
            self.add("warning", "include-backslash", name, line,
                     f"#include {include.target} has a backslash in its path; PICO-8 0.2.7 Education "
                     "Edition does not find the file ('could not #include file').",
                     f"Use / between folders: #include {target}.")
        match = TAB_SUFFIX_RE.fullmatch(target)
        if match and match.group(1).lower().endswith(".p8"):
            target, tab = match.group(1), int(match.group(2), 16)
        path = cart.path.parent / target
        if not path.is_file():
            self.add("error", "include-missing", name, line,
                     f"#include {include.target}: {self.rel(path)} does not exist.",
                     "Create the file or fix the name: no quotes, and the path is relative to the "
                     "cart's folder.")
            return None
        shown = self.rel(path)
        self.files.add(path)
        if path.name.lower().endswith((".png", ".rom")):
            self.add("warning", "include-binary", name, line,
                     f"#include {include.target}: code in a binary cart is not read, so its tokens and "
                     "characters are not counted here.",
                     "Save that cart as .p8 and include the .p8 instead.")
            return None
        is_p8 = path.name.lower().endswith(".p8")
        try:
            if is_p8:
                included = read_cart(path)
                code, offset = included.code, included.code_line - 1
            else:
                code, offset = read_text(path), 0
        except OSError as error:
            self.add("error", "include-unreadable", name, line,
                     f"#include {include.target}: cannot read {shown} ({error.strerror}).",
                     "Check the file's permissions.")
            return None
        if not is_p8:
            # PICO-8 adds two characters around an included .lua file.
            parts, extra = [(offset, code)], 2
        else:
            tabs = split_tabs(code)
            if tab is None:
                parts, extra = [(offset + start, text) for start, text in tabs], 0
                self.check_tab_joins(name, line, include.target, shown, parts)
            elif tab < len(tabs):
                start, text = tabs[tab]
                parts, extra = [(offset + start, text)], 0
            else:
                self.add("error", "include-tab", name, line,
                         f"#include {include.target}: {shown} has {len(tabs)} tab(s), numbered "
                         f"0 to {len(tabs) - 1}.",
                         "Use a tab number that exists; the first tab is 0.")
                return None
        pieces = []
        for part_offset, text in parts:
            lexed = lex(text)
            for nested in lexed.includes:
                self.add("error", "include-nested", shown, part_offset + nested.line,
                         f"#include {nested.target} is inside an included file. PICO-8 does not include "
                         "recursively, so the line stays in the code and the cart stops with a syntax "
                         "error (unexpected symbol near '#').",
                         f"Move this #include into {name}.")
            pieces.append(Piece(shown, lexed, part_offset))
        return pieces, sum(text_chars(text) for _, text in parts) + extra

    def check_tab_joins(self, name: str, line: int, target: str, shown: str,
                        parts: list[tuple[int, str]]) -> None:
        """Including a whole .p8 puts its tabs one after another with no line break between them."""
        for (start, text), (next_start, next_text) in zip(parts, parts[1:]):
            if text.split("\n")[-1].strip() and next_text.split("\n")[0].strip():
                self.add("warning", "include-tab-join", name, line,
                         f"#include {target} inserts the tabs of {shown} with no line break between "
                         f"them, so line {start + text.count(chr(10)) + 1} of {shown} runs into line "
                         f"{next_start + 1}.",
                         f"End each tab of {shown} with an empty line, or include its tabs one at a "
                         f"time ({target}:0, {target}:1, ...).")
                return

    def check_program(self, name: str, pieces: list[Piece], own_chars: int, chars: int, files: int,
                      complete: bool) -> None:
        defined = defined_names([t for piece in pieces for t in piece.lexed.tokens])
        for piece in pieces:
            for code, line, message, fix in piece.lexed.problems:
                self.add("error", code, piece.file, piece.offset + line, message, fix)
            if not piece.lexed.problems:  # an unclosed string also leaves its brackets unbalanced
                self.check_brackets(piece)
            for line, comment in piece.lexed.slash_divisions:
                self.add("warning", "slash-comment", piece.file, piece.offset + line,
                         f"'{comment}' is a comment in PICO-8, not integer division, so the value is "
                         "not divided.",
                         "Use \\ for integer division (x \\ 8) or flr(x / 8).")
            self.check_library(piece, defined)
        self.check_cartdata(pieces, defined, complete)

        tokens = sum(count_tokens(piece.lexed.tokens) for piece in pieces)
        if tokens > TOKEN_LIMIT:
            self.add("error", "token-limit", name, None,
                     f"The program has {tokens} tokens; PICO-8 allows {TOKEN_LIMIT} for all tabs and "
                     "#include files together and stops with 'program too large'.",
                     "Cut tokens: remove unused code, turn repeated code into functions, and keep data "
                     "tables in a string read with split(). Re-run to see the new count.")
        shorten = "Shorten names, strings and comments, or move data into the sprite sheet or map."
        if own_chars > CHAR_LIMIT:
            self.add("error", "char-limit", name, None,
                     f"The cart's code is {own_chars} characters; PICO-8 does not load a cart with more "
                     f"than {CHAR_LIMIT} ('could not load: code size > 64k').", shorten)
        elif chars > CHAR_LIMIT:
            self.add("warning", "char-limit-include", name, None,
                     f"With its #include files the program is {chars} characters; PICO-8 cuts it off "
                     f"at {CHAR_LIMIT}, and code past that point is lost.", shorten)
        counted = f", counting {files} #include file{'s' if files != 1 else ''}" if files else ""
        self.add("note", "counts", name, None,
                 f"{tokens}/{TOKEN_LIMIT} tokens ({tokens * 100 // TOKEN_LIMIT}%), "
                 f"{chars}/{CHAR_LIMIT} characters{counted}.",
                 "INFO in PICO-8 prints these counts and the compressed size, which is not counted "
                 f"here: saving as .p8.png fails when it is over {COMPRESSED_LIMIT} bytes.")

    def check_brackets(self, piece: Piece) -> None:
        stack: list[Token] = []
        fix = ("Balance the brackets; otherwise PICO-8 stops with a syntax error when the cart runs "
               "(for example 'unclosed (').")
        for token in piece.lexed.tokens:
            if token.kind != "op":
                continue
            if token.text in BRACKETS:
                stack.append(token)
            elif token.text in (")", "]", "}"):
                if not stack:
                    self.add("error", "brackets", piece.file, piece.offset + token.line,
                             f"'{token.text}' has no opening bracket.", fix)
                    return
                opener = stack.pop()
                if BRACKETS[opener.text] != token.text:
                    self.add("error", "brackets", piece.file, piece.offset + token.line,
                             f"'{token.text}' closes the '{opener.text}' opened on line "
                             f"{piece.offset + opener.line}.", fix)
                    return
        if stack:
            self.add("error", "brackets", piece.file, piece.offset + stack[-1].line,
                     f"'{stack[-1].text}' is never closed.", fix)

    def check_library(self, piece: Piece, defined: set[str]) -> None:
        tokens = piece.lexed.tokens
        for index, token in enumerate(tokens):
            if token.kind != "name" or token.text in defined or index + 1 >= len(tokens):
                continue
            if index and tokens[index - 1].text in (".", ":", "::", "goto", "function"):
                continue
            after = tokens[index + 1]
            line = piece.offset + token.line
            if token.text in STDLIB_TABLES and after.text in (".", ":", "["):
                member = ""
                if after.text != "[" and index + 2 < len(tokens) and tokens[index + 2].kind == "name":
                    member = tokens[index + 2].text
                full = f"{token.text}.{member}" if member else token.text
                fix = f"Use {STDLIB_FIXES[full]}." if full in STDLIB_FIXES else STDLIB_TABLES[token.text]
                self.add("error", "lua-stdlib", piece.file, line,
                         f"{full}: PICO-8 has no Lua standard library, so {token.text} is nil and this "
                         "line fails when it runs.", fix)
            elif token.text in MISSING_GLOBALS and (after.text in ("(", "{") or after.kind == "str"):
                self.add("error", "lua-stdlib", piece.file, line,
                         f"{token.text}() does not exist in PICO-8, so this call fails when it runs.",
                         f"Use {MISSING_GLOBALS[token.text]}.")

    def check_cartdata(self, pieces: list[Piece], defined: set[str], complete: bool) -> None:
        calls = 0
        uses: list[tuple[str, int, str]] = []
        early: tuple[str, int, str, int] | None = None  # a dget/dset above the first cartdata
        for piece in pieces:
            tokens = piece.lexed.tokens
            pending: list[tuple[str, int, str]] = []  # dget/dset calls since the last end
            for index, token in enumerate(tokens):
                if token.kind == "kw" and token.text == "end":
                    pending = []
                    continue
                if (token.kind != "name" or token.text not in ("cartdata", "dget", "dset")
                        or token.text in defined or index + 1 >= len(tokens)):
                    continue
                if index and tokens[index - 1].text in (".", ":", "function"):
                    continue
                after = tokens[index + 1]
                if after.text != "(" and after.kind != "str":  # f(x) or f"x"
                    continue
                line = piece.offset + token.line
                if token.text != "cartdata":
                    uses.append((piece.file, line, token.text))
                    pending.append((piece.file, line, token.text))
                    continue
                calls += 1
                if calls == 1 and pending:
                    early = (*pending[0], line)
                if after.kind == "str":
                    arg, closed = after, True
                else:
                    arg = tokens[index + 2] if index + 2 < len(tokens) else None
                    closed = index + 3 < len(tokens) and tokens[index + 3].text == ")"
                if (arg is not None and arg.kind == "str" and arg.text[0] in "\"'"
                        and "\\" not in arg.text and closed):
                    self.check_cartdata_id(piece.file, line, arg.text[1:-1])
        if uses and not calls and complete:
            file, line, name = uses[0]
            self.add("error", "cartdata-missing", file, line,
                     f"{name}() is used but cartdata() is never called; PICO-8 stops the cart at the "
                     f"first dget or dset ('{name} called before cartdata()').",
                     'Call cartdata("mygame_v1") once in _init(), before the first dget or dset.')
        elif early and calls == 1 and complete:
            file, line, name, cartdata_line = early
            self.add("error", "cartdata-order", file, line,
                     f"{name}() comes before the cartdata() call on line {cartdata_line}, and PICO-8 "
                     f"stops the cart at it ('{name} called before cartdata()').",
                     "Move the cartdata() call above the first dget or dset.")

    def check_cartdata_id(self, file: str, line: int, value: str) -> None:
        fix = "Use an id such as mygame_v1: 1 to 64 characters from a-z, 0-9, _ and -."
        bad = sorted(set(value) - CARTDATA_ID_CHARS)
        if not value:
            self.add("error", "cartdata-id", file, line,
                     "cartdata(\"\") stops the cart with 'bad cart data id'.", fix)
        elif bad:
            shown = " ".join(repr(ch) for ch in bad)
            self.add("error", "cartdata-id", file, line,
                     f'cartdata id "{value}" has {shown}; PICO-8 allows only a-z, 0-9, _ and - and stops '
                     "the cart with 'cart data id: bad char'.", fix)
        elif len(value) > CARTDATA_ID_MAX:
            self.add("error", "cartdata-id", file, line,
                     f"cartdata id is {len(value)} characters; past {CARTDATA_ID_MAX}, cartdata() fails "
                     "and the first dget or dset stops the cart ('dset called before cartdata()').", fix)

    def check_sections(self, cart: Cart, name: str) -> None:
        for section, rows in cart.sections.items():
            if section == "music":
                most, fix = 64, MUSIC_FIX
                problems = [(line, "is not 2 hex digits, a space and 8 hex digits")
                            for line, row in rows if not MUSIC_ROW_RE.fullmatch(row)]
            else:
                most, width, allowed, fix = SECTIONS[section]
                problems = []
                for line, row in rows:
                    if len(row) != width:
                        problems.append((line, f"has {len(row)} characters, not {width}"))
                    elif not set(row.lower()) <= allowed:
                        kind = "0-9 and a-v" if section == "label" else "hex digits"
                        problems.append((line, f"has characters other than {kind}"))
            if problems:
                line, problem = problems[0]
                more = f" ({len(problems)} rows in this section are malformed)" if len(problems) > 1 else ""
                self.add("warning", "section-row", name, line,
                         f"This __{section}__ row {problem}{more}.", fix)
            elif section == "sfx":
                self.check_sfx_notes(name, rows, fix)
            if len(rows) > most:
                self.add("warning", "section-rows", name, rows[most][0],
                         f"__{section}__ has {len(rows)} rows; PICO-8 writes at most {most}.", fix)

    def check_sfx_notes(self, name: str, rows: list[tuple[int, str]], fix: str) -> None:
        """Each note is 5 hex digits: pitch (2), waveform, volume, effect."""
        found = []
        for line, row in rows:
            for number in range(32):
                note = row[8 + 5 * number:13 + 5 * number]
                for part, start, end, top in SFX_NOTE_PARTS:
                    value = int(note[start:end], 16)
                    if value > top:
                        found.append((line, number, part, note[start:end], top))
        if found:
            line, number, part, value, top = found[0]
            more = f" ({len(found)} values in __sfx__ are out of range)" if len(found) > 1 else ""
            self.add("warning", "sfx-note", name, line,
                     f"Note {number} of this __sfx__ row has {part} {value}, above {top:x}; PICO-8 does "
                     f"not store it as written{more}.", fix)


# ----------------------------------------------------------------------- CLI


def find_carts(folder: Path) -> list[Path]:
    carts = []
    for current, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        carts += [Path(current) / f for f in sorted(files)
                  if f.lower().endswith(".p8") and not f.startswith(".")]
    return carts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="check_pico8_cart.py",
        description=(
            "Read-only check of PICO-8 .p8 carts: the header, token and character limits (all tabs "
            "plus #include files), Lua standard library calls PICO-8 does not have, #include "
            "problems, unclosed strings and brackets, // written as division, cartdata ids and calls, and "
            "malformed __gfx__, __map__, __sfx__ and other data rows."
        ),
        epilog=(
            "example:\n"
            "  python scripts/check_pico8_cart.py path/to/game.p8\n"
            "  python scripts/check_pico8_cart.py path/to/carts --json --max-issues 20\n\n"
            "exit codes: 0 no errors, 1 errors found (or warnings with --strict), "
            "2 usage problem or no .p8 cart"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("target", nargs="?", default=".", metavar="TARGET",
                        help="a .p8 cart, or a folder whose .p8 carts are all checked (default: current folder)")
    parser.add_argument("--json", action="store_true", help="print one JSON object instead of text")
    parser.add_argument("--strict", action="store_true", help="exit 1 when there are warnings too")
    parser.add_argument("--max-issues", type=int, default=50, metavar="N",
                        help="print at most N issues, errors first (default: 50; 0 = no limit)")
    return parser


def main(argv: list[str] | None = None) -> int:
    # A console or pipe that cannot encode a file name (Windows code pages) must not crash the report.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_issues < 0:
        parser.error("--max-issues must be 0 or more")
    target = Path(args.target).expanduser()
    if not target.exists():
        print(f"error: {args.target} does not exist", file=sys.stderr)
        return 2
    if target.is_file():
        lower = target.name.lower()
        if lower.endswith((".p8.png", ".p8.rom")):
            print(f"error: {args.target} is a binary cart; save it as .p8 in PICO-8 (SAVE NAME.P8) "
                  "to check it", file=sys.stderr)
            return 2
        if not lower.endswith(".p8"):
            print(f"error: {args.target} is not a .p8 cart", file=sys.stderr)
            return 2
        root, paths = target.resolve().parent, [target.resolve()]
    else:
        root = target.resolve()
        paths = find_carts(root)
        if not paths:
            print(f"error: no .p8 carts found in {args.target}", file=sys.stderr)
            return 2
    try:
        carts = [read_cart(path) for path in paths]
    except OSError as error:
        print(f"error: cannot read {error.filename}: {error.strerror}", file=sys.stderr)
        return 2
    if target.is_file() and not carts[0].is_cart:
        print(f"error: {args.target} is not a PICO-8 cart (no 'pico-8 cartridge' header or __lua__ "
              "section)", file=sys.stderr)
        return 2

    checker = Checker(root)
    for cart in carts:
        checker.files.add(cart.path)
        if cart.is_cart:
            checker.check_cart(cart)
        else:
            checker.add("warning", "not-a-cart", checker.rel(cart.path), None,
                        "This .p8 file has no 'pico-8 cartridge' header or __lua__ section.",
                        "Save it from PICO-8, or rename it if it is not a cart.")

    def sort_key(issue: Issue) -> tuple:
        return (issue.file, issue.line or 0, issue.code, issue.message)

    errors = sorted((i for i in checker.issues if i.severity == "error"), key=sort_key)
    warnings = sorted((i for i in checker.issues if i.severity == "warning"), key=sort_key)
    notes = sorted((i for i in checker.issues if i.severity == "note"), key=sort_key)
    ordered = errors + warnings + notes
    shown = ordered[: args.max_issues] if args.max_issues else ordered
    truncated = len(ordered) > len(shown)
    files_checked = len(checker.files)

    if args.json:
        payload = {
            "tool": TOOL,
            "schema": SCHEMA,
            "root": root.as_posix(),
            "files_checked": files_checked,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "errors": [i.as_dict() for i in shown if i.severity == "error"],
            "warnings": [i.as_dict() for i in shown if i.severity == "warning"],
            "note_count": len(notes),
            "notes": [i.as_dict() for i in shown if i.severity == "note"],
            "truncated": truncated,
        }
        print(json.dumps(payload, indent=2))
    else:
        for issue in shown:
            where = f"{issue.file}:{issue.line}" if issue.line else issue.file
            print(f"{issue.severity.upper()} {where}: {issue.message}")
            print(f"  fix: {issue.fix}")
        if truncated:
            print(f"... and {len(ordered) - len(shown)} more")
        print(f"Summary: {len(errors)} errors, {len(warnings)} warnings in {files_checked} files checked")
        if notes:
            print(f"Notes: {len(notes)} informational findings (do not affect --strict)")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
