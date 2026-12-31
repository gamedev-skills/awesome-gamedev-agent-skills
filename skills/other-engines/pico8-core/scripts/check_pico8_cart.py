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
  part of the number. More than 8192 tokens is an error, and so are more
  than 65535 characters in the cart itself (PICO-8 does not load it), more
  than 65536 with the #include files (PICO-8 does not run it) and an
  #include file that does not fit in 65535 after the code above it. Each
  cart gets a NOTE with both counts. The one known difference: a string
  that goes on after ``\\z`` at the end of a line is one token here, while
  INFO counts its lines separately.
* The Lua standard library, which PICO-8 does not have: ``math.``,
  ``string.``, ``table.``, ``os.``, ``io.``, ``coroutine.``, ``debug.``,
  ``utf8.``, ``package.`` and ``bit32.``, and the globals ``require``,
  ``tonumber``, ``pcall``, ``xpcall``, ``error``, ``dofile``, ``loadstring``
  and ``collectgarbage``. Using one is an error unless the cart defines that
  global itself or the name is a local variable, parameter or loop variable
  there; the fix names the PICO-8 function to use.
* ``#include``: the file, or the tab in ``file.p8:N`` (N is one hex digit),
  must exist relative to the cart. An ``#include`` inside an included file,
  after other code on its line or not written exactly as ``#include name`` is
  an error (PICO-8 does not process it and stops with a syntax error).
  Including a whole ``.p8`` or ``.lua`` file joins its tabs without line
  breaks, which is a warning when two tabs meet on non-empty lines. A
  backslash in the path is a warning.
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

In a folder, a cart that another one #includes may use the globals and the
``cartdata`` call of the cart that includes it. A cart that cannot be read is
a warning, and the others are still checked.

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
from bisect import bisect_right
from dataclasses import dataclass, field
from operator import itemgetter
from pathlib import Path
from typing import NamedTuple

TOOL = "check_pico8_cart"
SCHEMA = 1

HEADER = "pico-8 cartridge"
TOKEN_LIMIT = 8192  # more stops the cart: "program too large"
CHAR_LIMIT = 65535  # more and the cart does not load: "code size > 64k"
RUN_LIMIT = 65536  # more, with the #include files, and RUN stops: "program exceeds char limit"
COMPRESSED_LIMIT = 15616  # the limit INFO prints in 0.2.7; a larger .p8.png save fails
SHORTEN = "Shorten names, strings and comments, or move data into the sprite sheet or map."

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


# ---------------------------------------------------------------- PICO-8 code
#
# From the PICO-8 manual and section 3.1 of the Lua 5.2 manual, with the details neither of them
# gives (which sign belongs to a number, what a glyph or an #include adds to the character count)
# read off INFO in PICO-8 0.2.7. tests/test_check_pico8_cart.py holds those INFO readings.

# PICO-8's characters outside ASCII, as printh(chr(n), "file.txt") writes them. The first line,
# characters 1 to 31 and 127, cannot be part of a name; the others can.
LOW_GLYPHS = "¹²³⁴⁵⁶⁷⁸ᵇᶜᵉᶠ▮■□⁙⁘‖◀▶「」¥•、。゛゜○"
HIGH_GLYPHS = (
    "█▒🐱░✽●♥☉웃⌂😐♪◆…★⧗ˇ∧❎▤▥"
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんっゃゅょ"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンッャュョ◜◝"
)
EMOJI_GLYPHS = "⬇⬅🅾➡⬆"  # each written with U+FE0F after it
GLYPH_RE = re.compile(f"[{EMOJI_GLYPHS}]\ufe0f|[{LOW_GLYPHS}{HIGH_GLYPHS}]")

KEYWORDS = frozenset(
    "and break do else elseif end false for function goto if in local nil not or repeat return then "
    "true until while".split()
)
# Every binary operator can be followed by "=", as in x += 1 and name ..= "!".
BINARY = "+ - * / \\ % ^ .. & | ^^ << >> >>> <<> >><".split()
ASSIGNING = [operator + "=" for operator in BINARY]
COMPARING = "== ~= != < > <= >=".split()
SYMBOLS = BINARY + ASSIGNING + COMPARING + "= # ~ @ $ ? ... ( ) [ ] { } , . : :: ;".split()
BRACKETS = {"(": ")", "[": "]", "{": "}"}

TOKEN_RE = re.compile(
    r"""
      (?P<comment>--\[(?P<c>=*)\[.*?\](?P=c)\])         # --[[ ... ]] or --[==[ ... ]==]
    | (?P<string>\[(?P<s>=*)\[.*?\](?P=s)\]             # [[ ... ]] or [==[ ... ]==]
        | "(?:\\z\s*(?!\s)|\\[^z]|[^"\\\n])*"         # \z skips the line breaks after it
        | '(?:\\z\s*(?!\s)|\\[^z]|[^'\\\n])*')
    | (?P<unclosed>(?:--)?\[=*\[.*|["'][^\n]*)          # to the end of the code, or of the line
    | (?P<remark>(?:--|//)[^\n]*)
    | (?P<directive>\#include\ [^\n]*)
    | (?P<number>0[xX][0-9a-fA-F.]*|0[bB][01.]*|\.?[0-9][0-9.]*)
    | (?P<name>[^\x00-/:-@\[-^`{-\x7f%s]+)
    | (?P<symbol>%s)
    | (?P<stray>\S)
    """ % (LOW_GLYPHS, "|".join(re.escape(text) for text in sorted(SYMBOLS, key=len, reverse=True))),
    re.DOTALL | re.VERBOSE,
)

# What INFO does not count.
FREE = frozenset(", . : :: ; ) ] } end local".split())
# After one of these, a "-" or "~" written directly before a number is part of the number. After
# anything else INFO counts it, and that includes "..", ";", "#", "@", "$" and "in".
SIGN_AFTER = frozenset(
    BINARY + ASSIGNING + COMPARING + "( [ { , = ? ~ and or not return if elseif while until".split()
) - {".."}
# INFO counts "<<" and ">>" twice when one character and "=" follow, as in x>>1==y.
COUNTED_TWICE_RE = re.compile(rf"(?:<<|>>)(?:{GLYPH_RE.pattern}|[\x00-\x7f])=")


class Token(NamedTuple):
    kind: str  # comment, directive, string, number, name, keyword, symbol, unclosed or stray
    text: str
    start: int
    end: int


def lex(code: str) -> list[Token]:
    tokens = []
    for match in TOKEN_RE.finditer(code):
        kind = match.lastgroup
        if kind == "remark":
            kind = "comment"
        elif kind == "name" and match[0] in KEYWORDS:
            kind = "keyword"
        tokens.append(Token(kind, match[0], match.start(), match.end()))
    return tokens


def count_tokens(code: str, tokens: list[Token]) -> int:
    counted = [t for t in tokens if t.kind not in ("comment", "directive")]
    total, before = 0, ""
    for index, token in enumerate(counted):
        signs_number = (
            token.text in ("-", "~") and before in SIGN_AFTER and index + 1 < len(counted)
            and counted[index + 1].kind == "number" and counted[index + 1].start == token.end
        )
        if token.text in ("<<", ">>") and COUNTED_TWICE_RE.match(code, token.start):
            total += 2
        elif token.text not in FREE and not signs_number:
            total += 1
        before = token.text
    return total


def count_characters(code: str) -> int:
    """A PICO-8 character is one each, whatever its size in UTF-8; anything else counts as its bytes."""
    return len(GLYPH_RE.sub("?", code).encode("utf-8", errors="surrogateescape"))


def first_characters(code: str, most: int) -> str:
    """The code up to the given number of PICO-8 characters."""
    if count_characters(code) <= most:
        return code
    return code[:bisect_right(range(len(code)), most, key=lambda end: count_characters(code[:end])) - 1]


# ---------------------------------------------------------------- names


@dataclass
class Scope:
    opener: str  # the bracket or keyword that opened it
    names: set[str] = field(default_factory=set)  # the local variables declared in it
    ifs: list[int] = field(default_factory=list)  # where the ifs in it start that have no then yet


def name_list(code: list[Token], index: int) -> list[int]:
    """The indexes of the names in a list such as ``a, b, c`` that starts at index."""
    names = []
    while code[index].kind == "name":
        names.append(index)
        if code[index + 1].text != ",":
            break
        index += 2
    return names


def close_block(scopes: list[Scope]) -> Scope:
    """Leave the innermost block, and any bracket left open in it."""
    while len(scopes) > 1:
        scope = scopes.pop()
        if scope.opener not in BRACKETS:
            return scope
    return Scope("")


def find_globals(code: list[Token], text: str) -> tuple[list[int], set[str]]:
    """Tell global variables from locals, parameters, fields and table keys.

    Returns the indexes of the names in code that mean a global, and the globals the program sets.
    Where _ENV is a local, a name can be a field of that table, so none counts as a global.
    """
    uses: list[int] = []
    defined: set[str] = set()
    declared: set[int] = set()  # names that a local, a function or a for statement declares
    loop_names: set[str] = set()  # the variables of a for statement, until its do
    scopes = [Scope("")]

    def is_local(name: str) -> bool:
        return any(name in scope.names or "_ENV" in scope.names for scope in scopes)

    def declare(first: int) -> set[str]:
        names = name_list(code, first)
        declared.update(names)
        return {code[name].text for name in names}

    for index, token in enumerate(code):
        word, scope = token.text, scopes[-1]
        before = code[index - 1].text if index else ""
        if token.kind == "name":
            if index in declared or before in (".", ":", "::", "goto") or is_local(word):
                continue
            if scope.opener == "{" and code[index + 1].text == "=":  # a key: {x=1}
                continue
            if scope.opener not in BRACKETS and code[name_list(code, index)[-1] + 1].text == "=":
                defined.add(word)
            uses.append(index)
        elif word == "local":
            scope.names |= declare(index + 1)
        elif word == "function":
            name = index + 1
            if code[name].kind == "name" and code[name + 1].text == "(":  # not a.b() or a:b()
                declared.add(name)
                if before == "local":
                    scope.names.add(code[name].text)
                elif not is_local(code[name].text):
                    defined.add(code[name].text)
            while code[name].text not in ("(", ""):
                name += 1
            scopes.append(Scope(word, declare(name + 1) if code[name].text else set()))
        elif word == "for":
            loop_names = declare(index + 1)
        elif word == "do":
            scopes.append(Scope(word, loop_names))
            loop_names = set()
        elif word == "if":
            scope.ifs.append(token.start)
        elif word in ("then", "repeat"):
            if word == "then" and scope.ifs:
                scope.ifs.pop()
            scopes.append(Scope(word))
        elif word == "else" and scope.ifs and "\n" not in text[scope.ifs[-1]:token.start]:
            scope.ifs.pop()  # part of a one-line if (x) a() else b(), which has no then and no end
        elif word in ("else", "elseif", "end", "until"):
            closed = close_block(scopes)
            if word == "else":
                scopes.append(Scope(word))
            elif word == "until":  # the condition still sees the locals of the block
                scopes[-1].names |= closed.names
        elif word in BRACKETS:
            scopes.append(Scope(word))
        elif word in BRACKETS.values() and scope.opener in BRACKETS:
            scopes.pop()
    return uses, defined


# ---------------------------------------------------------------- carts and programs

SECTION_RE = re.compile(r"__(?:(?:lua|gfx|gff|label|map|sfx|music|change_mask)__|meta:)")
TAB_BREAK = "\n-->8\n"
Rows = list[tuple[int, str]]  # lines of a file with their line numbers


def read_text(path: Path) -> str:
    """Read a file as PICO-8 does: a byte order mark and carriage returns are dropped."""
    text = path.read_bytes().decode("utf-8", errors="surrogateescape")
    return text.removeprefix("\ufeff").replace("\r", "")


def number_lines(text: str) -> Rows:
    return list(enumerate(text.split("\n"), 1))


def join(rows: Rows) -> str:
    return "\n".join(text for _, text in rows)


def split_tabs(rows: Rows) -> list[Rows]:
    """The rows of each tab. A tab break on the first or last line of the code is only a comment."""
    tabs, start = [], 0
    for text in join(rows).split(TAB_BREAK):
        end = start + text.count("\n") + 1
        tabs.append(rows[start:end])
        start = end + 1
    return tabs


@dataclass
class Cart:
    path: Path
    text: str
    header_ok: bool
    lua_on_line2: bool
    sections: dict[str, Rows] = field(default_factory=dict)

    @property
    def is_cart(self) -> bool:
        return self.header_ok or "lua" in self.sections

    @property
    def code(self) -> Rows:
        return self.sections.get("lua", [])


def read_cart(path: Path) -> Cart:
    text = read_text(path)
    lines = number_lines(text.removesuffix("\n"))
    header_ok = HEADER in lines[0][1]
    cart = Cart(path, text, header_ok, header_ok and lines[1:2] == [(2, "__lua__")])
    rows: Rows = []
    for number, line in lines:
        section = SECTION_RE.match(line)
        if section and (number > 2 or not cart.header_ok):
            rows = cart.sections.setdefault(section[0].strip("_:"), [])
        else:
            rows.append((number, line))
    return cart


class Program:
    """A cart's code with its #include files pasted in, which is what PICO-8 counts and runs."""

    def __init__(self) -> None:
        self.text = ""
        self.pieces: list[tuple[int, str, list[int]]] = []  # (offset, file, its line numbers)
        self.files: set[Path] = set()  # the #include files that were read
        self.unread: list[str] = []  # the #include files whose code is missing here
        self.too_long = False  # an #include file did not fit
        self.tokens: list[Token] = []
        self.code: list[Token] = []  # the tokens without comments, and three empty ones to look ahead
        self.globals: list[int] = []  # the indexes in code of names that mean a global
        self.defined: set[str] = set()  # the globals the program sets

    def paste(self, file: str, rows: Rows) -> None:
        self.pieces.append((len(self.text), file, [number for number, _ in rows]))
        self.text += join(rows)

    def analyse(self) -> None:
        self.tokens = lex(self.text)
        end = Token("", "", len(self.text), len(self.text))
        self.code = [t for t in self.tokens if t.kind not in ("comment", "directive")] + [end] * 3
        self.globals, self.defined = find_globals(self.code, self.text)

    def place(self, token: Token) -> tuple[str, int]:
        """The file and the line a token is written in."""
        start, file, numbers = self.pieces[bisect_right(self.pieces, token.start, key=itemgetter(0)) - 1]
        return file, numbers[self.text.count("\n", start, token.start)]

    def calls(self, name: str) -> list[int]:
        """The indexes in code of the calls to a global function: f(x), f{x} and f"x"."""
        return [index for index in self.globals if self.code[index].text == name
                and (self.code[index + 1].text in ("(", "{") or self.code[index + 1].kind == "string")]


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

    # -- #include

    def build(self, cart: Cart) -> Program:
        """Paste the #include files into a cart's code."""
        name, rows = self.rel(cart.path), cart.code
        program, code, done = Program(), join(rows), 0
        for token in lex(code):
            if token.kind != "directive":
                continue
            row = code.count("\n", 0, token.start)
            line, text = rows[row]
            if text.lstrip() != token.text:  # after other code, so PICO-8 does not include it
                continue
            if row > done:
                program.paste(name, rows[done:row])
                program.text += "\n"
            self.include(program, cart, line, token.text.removeprefix("#include").strip())
            done = row + 1
        program.paste(name, rows[done:])
        program.analyse()
        return program

    def include(self, program: Program, cart: Cart, line: int, target: str) -> None:
        """Paste one #include file as PICO-8 does, or report why PICO-8 cannot."""
        name = self.rel(cart.path)
        shown = target if len(target) <= 80 else target[:77] + "..."
        written, _, tab = target.replace("\\", "/").partition(":")
        if "\\" in target:
            self.add("warning", "include-backslash", name, line,
                     f"#include {shown} has \\ in its path, which PICO-8 does not find on every system.",
                     f"Use /: #include {shown.replace(chr(92), '/')}")
        path, problem = self.find_include(cart.path, written)
        if path is None:
            program.unread.append(shown)
            self.add("error", "include-missing", name, line, f"#include {shown}: {problem}.",
                     "Write the path from the cart's folder, with / and no quotes, and nothing after it on "
                     "the line: #include lib/player.lua")
            return
        file, kind = self.rel(path), path.suffix.lower()
        if kind in (".png", ".rom"):  # a binary cart
            program.unread.append(shown)
            return
        try:
            included = read_cart(path)
        except OSError:
            program.unread.append(shown)
            self.add_unreadable(path)
            return
        self.files.add(path.resolve())
        program.files.add(path.resolve())
        number = re.match(r"\s*(?:0[xX])?([0-9a-fA-F]+)", tab)
        # The header makes a file a cart, not its extension. PICO-8 adds two line breaks to a .lua
        # file, which can have tabs as well, and one to any other text file, which has none.
        if included.header_ok:
            tabs = split_tabs(included.code)
        elif kind == ".lua":
            tabs = split_tabs(number_lines(included.text + "\n\n"))
        else:
            tabs, number = [number_lines(included.text + "\n")], None
        if number and int(number[1], 16) >= len(tabs):
            program.unread.append(shown)
            self.add("error", "include-tab", name, line,
                     f"#include {shown}: {file} has {len(tabs)} tab(s), numbered 0 to "
                     f"{len(tabs) - 1:x}, so there is no tab {number[1]} to include.",
                     f"Name a tab that exists, or include the whole file with #include {written}")
            return
        if number:
            tabs = [tabs[int(number[1], 16)]]
        before = count_characters(program.text)
        self.check_room(program, "".join(join(rows) for rows in tabs), before, name, line, shown)
        self.paste_tabs(program, tabs, name, line, written, file)
        if not before:
            program.text = first_characters(program.text, CHAR_LIMIT)
        program.text += "\n"  # the line break of the #include line

    def find_include(self, cart: Path, written: str) -> tuple[Path | None, str]:
        """The file an #include names, or what is wrong with the name."""
        if not written:
            return None, "it names no file, so nothing is included"
        # A path that starts with / is looked up from the folder PICO-8 keeps its carts in.
        folders = cart.parents if written.startswith("/") else cart.parents[:1]
        found = [folder / written.lstrip("/") for folder in folders]
        for path in found:
            if os.path.isfile(path):  # False, not an error, for a name the system does not allow
                return path, ""
        if any(os.path.isdir(path) for path in found):
            return None, "this is a folder, so none of its code is included"
        return None, "there is no such file, so PICO-8 stops with 'could not #include file'"

    def check_room(self, program: Program, code: str, before: int, name: str, line: int, shown: str) -> None:
        """PICO-8 cuts an #include at the top of the program off at its limit, and refuses a later one."""
        size = count_characters(code)
        if program.too_long or before + size <= CHAR_LIMIT:
            return
        if before:
            problem = (f"{size} characters do not fit after the {before} above it, so PICO-8 stops with "
                       f"'#include file too long' (the limit is {CHAR_LIMIT}).")
        elif count_characters(code.rstrip("\n")) > CHAR_LIMIT:
            problem = f"PICO-8 reads its first {CHAR_LIMIT} characters, and the code after them is lost."
        else:
            return
        program.too_long = True
        self.add("error", "include-too-long", name, line, f"#include {shown}: {problem}", SHORTEN)

    def paste_tabs(self, program: Program, tabs: list[Rows], name: str, line: int, written: str,
                   file: str) -> None:
        """PICO-8 pastes the tabs of a file one after the other, with no line break between them."""
        last = None  # the line of the file that the pasted code ends on, unless a line break follows it
        for rows in tabs:
            code = join(rows)
            if last is not None and code and not code.startswith("\n"):
                self.add("warning", "include-tab-join", name, line,
                         f"#include {written} joins its tabs with no line break between them, so line "
                         f"{last} of {file} runs into line {rows[0][0]}.",
                         f"End each tab of {file} with an empty line, or include its tabs one at a time "
                         f"(#include {written}:0).")
            program.paste(file, rows)
            if code:
                last = None if code.endswith("\n") else rows[-1][0]

    def add_unreadable(self, path: Path) -> None:
        self.add("warning", "file-unreadable", self.rel(path), None,
                 "File could not be read, so it was not checked.", "Check the file's permissions.")

    # -- one cart

    def check_cart(self, cart: Cart, program: Program, includers: list[Program]) -> None:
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
        self.check_syntax(program)
        # The carts that include this one give it their globals too, and so may a file that was not read.
        defined = program.defined.union(*(includer.defined for includer in includers))
        complete = not any(p.unread for p in (program, *includers))
        if complete:
            self.check_library(program, defined)
        self.check_cartdata(program, defined, name, complete and not any(p.calls("cartdata") for p in includers))
        self.check_size(cart, program, name)

    def check_size(self, cart: Cart, program: Program, name: str) -> None:
        tokens, chars = count_tokens(program.text, program.tokens), count_characters(program.text)
        if tokens > TOKEN_LIMIT:
            self.add("error", "token-limit", name, None,
                     f"The program has {tokens} tokens; PICO-8 allows {TOKEN_LIMIT} for all tabs and "
                     "#include files together and stops with 'program too large'.",
                     "Cut tokens: remove unused code, turn repeated code into functions, and keep data "
                     "tables in a string read with split(). Re-run to see the new count.")
        own_chars = count_characters(join(cart.code))
        if own_chars > CHAR_LIMIT:
            self.add("error", "char-limit", name, None,
                     f"The cart's code is {own_chars} characters; PICO-8 does not load a cart with more "
                     f"than {CHAR_LIMIT} ('could not load: code size > 64k').", SHORTEN)
        elif chars > RUN_LIMIT and not program.too_long:
            self.add("error", "char-limit-include", name, None,
                     f"With its #include files the program is {chars} characters; PICO-8 runs at most "
                     f"{RUN_LIMIT} and stops with 'program exceeds char limit'.", SHORTEN)
        files = len({file for _, file, _ in program.pieces} - {name})
        counted = f", counting {files} #include file{'s' if files != 1 else ''}" if files else ""
        if program.unread:
            counted += f", without {', '.join(sorted(set(program.unread)))}"
        self.add("note", "counts", name, None,
                 f"{tokens}/{TOKEN_LIMIT} tokens ({tokens * 100 // TOKEN_LIMIT}%), "
                 f"{chars}/{CHAR_LIMIT} characters{counted}.",
                 "INFO in PICO-8 prints these counts and the compressed size, which is not counted "
                 f"here: saving as .p8.png fails when it is over {COMPRESSED_LIMIT} bytes.")

    def check_syntax(self, program: Program) -> None:
        unclosed = False
        for before, token in zip([None, *program.tokens], program.tokens):
            if token.kind == "directive":
                file, line = program.place(token)
                start = program.text.rfind("\n", 0, token.start) + 1
                if program.text[start:token.start].strip():
                    self.add_unread_include(file, line)
                else:
                    self.add("error", "include-nested", file, line,
                             "This #include is in an included file. PICO-8 does not include files inside "
                             "included files and stops here with a syntax error ('unexpected symbol near "
                             "'#'').",
                             "Move the #include into the cart itself, above the one for this file.")
            elif token.kind == "unclosed":
                unclosed = True
                file, line = program.place(token)
                if token.text[0] in "\"'":
                    self.add("error", "string-unclosed", file, line,
                             "This string has no closing quote on its line, so PICO-8 stops with a syntax "
                             "error ('unfinished string').",
                             "Close the string, or write \\n for a line break inside it.")
                else:
                    what = "comment" if token.text.startswith("--") else "string"
                    self.add("error", "long-unclosed", file, line,
                             f"This long {what} is never closed, so the rest of the code is part of it and "
                             f"PICO-8 stops with a syntax error ('unfinished long {what}').",
                             "Close it with ]], or with the same number of = signs as it opens with: "
                             "[==[ ... ]==].")
            elif token.kind == "stray":
                file, line = program.place(token)
                self.add("error", "bad-character", file, line,
                         f"{token.text!r} is not valid outside a string or comment, so PICO-8 stops with a "
                         f"syntax error ('unexpected symbol').",
                         "Remove it, or put it in quotes.")
            elif (token.kind == "comment" and SLASH_DIVISION_RE.match(token.text) and before is not None
                    and (before.kind in ("name", "number") or before.text in (")", "]"))
                    and "\n" not in program.text[before.end:token.start]):
                self.add("warning", "slash-comment", *program.place(token),
                         f"'{token.text.rstrip()}' is a comment in PICO-8, not integer division, so the "
                         "value is not divided.",
                         "Use \\ for integer division (x \\ 8) or flr(x / 8).")
        for index, token in enumerate(program.code):
            if token.text == "#" and self.looks_like_include(program, index):
                self.add_unread_include(*program.place(token))
        if not unclosed:  # an unclosed string leaves its brackets unbalanced as well
            self.check_brackets(program)

    def looks_like_include(self, program: Program, index: int) -> bool:
        """True for #INCLUDE x.lua, # include x.lua and #include written with a tab after it."""
        sign, word, after = program.code[index:index + 3]
        start = program.text.rfind("\n", 0, sign.start) + 1
        return (word.text.lower() == "include" and after.kind in ("name", "string")
                and "\n" not in program.text[sign.start:after.start]
                and not program.text[start:sign.start].strip())

    def add_unread_include(self, file: str, line: int) -> None:
        self.add("error", "include-syntax", file, line,
                 "PICO-8 reads this #include as code and stops with a syntax error ('unexpected symbol "
                 "near '#'').",
                 "Put #include on a line of its own, in lower case, with one space and the file name after "
                 "it: #include player.lua")

    def check_brackets(self, program: Program) -> None:
        stack: list[Token] = []
        fix = ("Balance the brackets; otherwise PICO-8 stops with a syntax error when the cart runs "
               "(for example 'unclosed (').")
        for token in program.code:
            if token.text in BRACKETS:
                stack.append(token)
            elif token.text in BRACKETS.values():
                file, line = program.place(token)
                if not stack:
                    self.add("error", "brackets", file, line, f"'{token.text}' has no opening bracket.", fix)
                    return
                opener = stack.pop()
                if BRACKETS[opener.text] != token.text:
                    opener_file, opener_line = program.place(opener)
                    where = f"line {opener_line}" + (f" of {opener_file}" if opener_file != file else "")
                    self.add("error", "brackets", file, line,
                             f"'{token.text}' closes the '{opener.text}' opened on {where}.", fix)
                    return
        if stack:
            self.add("error", "brackets", *program.place(stack[-1]),
                     f"'{stack[-1].text}' is never closed.", fix)

    def check_library(self, program: Program, defined: set[str]) -> None:
        code = program.code
        for index in program.globals:
            name, after = code[index].text, code[index + 1]
            if name in defined:
                continue
            if name in STDLIB_TABLES and after.text in (".", ":", "["):
                member = code[index + 2].text if after.text != "[" and code[index + 2].kind == "name" else ""
                full = f"{name}.{member}" if member else name
                fix = f"Use {STDLIB_FIXES[full]}." if full in STDLIB_FIXES else STDLIB_TABLES[name]
                self.add("error", "lua-stdlib", *program.place(code[index]),
                         f"{full}: PICO-8 has no Lua standard library, so {name} is nil and this "
                         "line fails when it runs.", fix)
            elif name in MISSING_GLOBALS and (after.text in ("(", "{") or after.kind == "string"):
                self.add("error", "lua-stdlib", *program.place(code[index]),
                         f"{name}() does not exist in PICO-8, so this call fails when it runs.",
                         f"Use {MISSING_GLOBALS[name]}.")

    def check_cartdata(self, program: Program, defined: set[str], cart: str, only_call: bool) -> None:
        """only_call: no other code that runs with this program can make the cartdata() call."""
        code = program.code
        opens = [] if "cartdata" in defined else program.calls("cartdata")
        for index in opens:
            first = index + 1 if code[index + 1].kind == "string" else index + 2  # f"x" or f("x")
            if (code[first].kind == "string" and code[first].text[0] in "\"'" and "\\" not in code[first].text
                    and (first == index + 1 or code[first + 1].text == ")")):
                self.check_cartdata_id(*program.place(code[index]), code[first].text[1:-1])
        uses = sorted(i for name in ("dget", "dset") if name not in defined for i in program.calls(name))
        if not uses or not only_call:
            return
        if not opens:
            first = next((i for i in uses if program.place(code[i])[0] == cart), uses[0])
            name = code[first].text
            self.add("error", "cartdata-missing", *program.place(code[first]),
                     f"{name}() is used but cartdata() is never called; PICO-8 stops the cart at the "
                     f"first dget or dset ('{name} called before cartdata()').",
                     'Call cartdata("mygame_v1") once in _init(), before the first dget or dset.')
        elif len(opens) == 1:
            ends = [i for i in range(opens[0]) if code[i].text == "end"]
            early = [i for i in uses if (ends[-1] if ends else -1) < i < opens[0]]
            if early:
                name = code[early[0]].text
                file, line = program.place(code[early[0]])
                cartdata_file, cartdata_line = program.place(code[opens[0]])
                where = f"line {cartdata_line}" + (f" of {cartdata_file}" if cartdata_file != file else "")
                self.add("error", "cartdata-order", file, line,
                         f"{name}() comes before the cartdata() call on {where}, and PICO-8 "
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
        for section in (*SECTIONS, "music"):
            rows = [(line, row) for line, row in cart.sections.get(section, []) if row]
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
    checker = Checker(root)
    carts = []
    for path in paths:
        try:
            carts.append(read_cart(path))
        except OSError as error:
            if target.is_file():
                print(f"error: cannot read {args.target}: {error.strerror}", file=sys.stderr)
                return 2
            checker.add_unreadable(path)
    if target.is_file() and not carts[0].is_cart:
        print(f"error: {args.target} is not a PICO-8 cart (no 'pico-8 cartridge' header or __lua__ "
              "section)", file=sys.stderr)
        return 2

    programs = []
    for cart in carts:
        checker.files.add(cart.path.resolve())
        if cart.is_cart:
            programs.append((cart, checker.build(cart)))
        else:
            checker.add("warning", "not-a-cart", checker.rel(cart.path), None,
                        "This .p8 file has no 'pico-8 cartridge' header or __lua__ section.",
                        "Save it from PICO-8, or rename it if it is not a cart.")
    for cart, program in programs:
        includers = [other for _, other in programs if cart.path.resolve() in other.files]
        checker.check_cart(cart, program, includers)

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
