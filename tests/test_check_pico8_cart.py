"""End-to-end tests for the pico8-core cart checker."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "skills" / "other-engines" / "pico8-core" / "scripts" / "check_pico8_cart.py"

HEADER = "pico-8 cartridge // http://www.pico-8.com\nversion 43\n"


def cart(code: str, data: str = "") -> str:
    return HEADER + "__lua__\n" + code + data


def comment(size: int) -> str:
    """One comment line of the given number of characters, its line break included."""
    return "--" + "a" * (size - 3) + "\n"


GAME_CODE = """\
-- tab 0
#include player.lua
function _init()
 cartdata("pico8core_test")
 best=dget(0)
end

function _update()
 move_player()
end

function _draw()
 cls(1)
 spr(1,p.x,p.y)
 print("best "..best,1,1,7)
end
-->8
-- tab 1
function hit(a,b)
 return abs(a.x-b.x)<8 and abs(a.y-b.y)<8
end
"""

GAME_DATA = (
    "__gfx__\n" + ("0" * 128 + "\n") * 2
    + "__gff__\n" + "00" * 128 + "\n"
    + "__map__\n" + "01" * 128 + "\n"
    + "__sfx__\n" + "00010000" + "0" * 160 + "\n"
    + "__music__\n00 01424344\n"
)

PLAYER_LUA = """\
p={x=64,y=64}
function move_player()
 if (btn(0)) p.x-=1
 if (btn(1)) p.x+=1
 if (btnp(4)) dset(0,max(best,p.x))
end
"""

# Every count below was read from INFO in PICO-8 0.2.7.

# Pieces of code by their number of tokens.
INFO_TOKENS = {
    0: ["--a", "//a", "--[[a\nb]]", "--[==[a]]b]==]", "--[=a", "//[[a"],
    1: ["local a", "do end", "::a::"],
    2: ["a()", "a{}", 'a"b"', "a[[b]]", "?-1", "?~1", "return -1"],
    3: ["x=nil", "a=1;", "a:b()", "goto a ::a::", "function f() end", "local function f() end",
        # numbers and strings
        "x=1.5", "x=.5", "x=0x1f.8", "x=0b101.1", "x=[==[a]]b]==]", 'x="a\\"b"', "x='a\\\nb'", 'x="--[["',
        # names
        "x=\u2b05\ufe0f", "x=\u3042", "x=a\u2b05\ufe0f",
        # a sign written directly before a number is part of it ...
        "x=-1", "x=~1", "x=-.5", "x=-0x1", "f(-1)", "a+=-1", "a..=-1", "x=--[[a]]-1"],
    4: ["x=a.b", "x=(a)", "a.b.c()", "x=#a", "x=@a", "x=%a", "x=$a", "x=not a",
        "x=not -1", "x={-1}", "f(a,-1)", "x=@1",
        # ... but not with a space between them, or before anything else
        "x=- 1", "x=- -1", "x=-~1", "x=-a", "x=~a"],
    5: ["a,b=b,a", "while (a) b()",
        # after an operator, a comma or a keyword
        "x=a+-1", "x=a*-1", "x=a^-1", "x=a==-1", "x=a>=-1", "x=a<<-1", "x=a-~1", "x=a|~1",
        "a,b=1,-1", "x=a and -1", "x=a or ~1", "t[-1]=a",
        # a minus after a value is an operator
        "x=1-1", "x=a -1", "x=a\n-1", "x=a--[[b]]-1", "x={}-1", 'x="a"-1', "x=[[a]]-1", "x=nil-1", "x=...-1",
        "x=a~1", "x=-(-1)", "x=-1^2",
        # these three count the sign
        "x=@-1", "x=#-1", "x=$-1"],
    6: ["for a=1,2 do end", "if (a) b=1", "x=(a)-1", "x=function() end-1", "x=a..-1", "x={1;-1}",
        "for a in -1 do end"],
    7: ["if a then elseif b then else end", "x=a and b or c", "x={[1]=2}", "x=t[a]-1", "x=a-1-1",
        "x=a>>1 ==b", "x=a>>10==b", "x=a>>>1==b"],
    # << and >> with one character and then = after them count twice
    8: ["for a,b in pairs(c) do end", "x=a>>1==b", "x=a<<b==c", "x=a>>b.x==c"],
    9: ["x={a=1,b=2}"],
    10: ["x=a>>1>>1==b"],
}
BINARY_OPERATORS = "+ - * / \\ % ^ .. & | ^^ << >> >>> <<> >><".split()
INFO_TOKENS[3] += [f"a{operator}=b" for operator in BINARY_OPERATORS]
INFO_TOKENS[5] += [f"x=a{operator}b" for operator in (*BINARY_OPERATORS, "==", "~=", "!=", "<", ">", "<=", ">=")]

# Code and its number of characters: the last line break is not counted, one of PICO-8's own
# characters is 1, and any other character is as many as it has bytes in UTF-8.
INFO_CHARACTERS = {
    "?1": 2, "?1\n": 2, "?1\n\n\n": 4, "?1\r\n?2\r\n": 5,
    "--\u2b05\ufe0f": 3, "--\u2b05": 5, "--\u2665": 3, "--\u3042": 3, "--\u00b9": 3, "--\u25cb": 3,
    "--\u2192": 5, "--\u30ac": 5, "--\u00e9": 4, "--\U0001f431": 3, "--\U0001f600": 6,
}

# Files to include, and code with its tokens and characters.
INCLUDED = {
    "v.lua": "v=7\n",
    "no_end.lua": "v=7",
    "empty.lua": "",
    "crlf.lua": "v=7\r\nw=8\r\n",
    "bom.lua": "\ufeffv=7\n",
    "glyph.lua": "--\u2b05\ufe0f\u00e9\n",
    "list.lua": "1,2,3",
    "my file.lua": "v=7\n",
    "sub/v.lua": "v=7\n",
    "v.txt": "v=7\n",
    # tabs count in a .lua file and in a file with the cart header, but not in other text files
    "tabs.lua": "v=7\n-->8\nw=8\n",
    "tabs.txt": "v=7\n-->8\nw=8\n",
    "no_header.p8": "v=7\n-->8\nw=8\n",
    "cart.lua": cart("v=7\n-->8\nw=8\n"),
    "lib.p8": cart("a=1\n-->8\nb=2 c=3\n-->8\n\n-->8\nd=4\n"),
    "tabs12.p8": cart("-->8\n".join("a=1\n" * (tab + 1) for tab in range(12))),
    "no_code.p8": HEADER + "__gfx__\n" + "0" * 128 + "\n",
    "no_tabs.p8": cart("-->8\na=1\n -->8\nb=2\n-->8 \nc=3\n-->8\n"),
}
INFO_INCLUDES = {
    # a .lua file gets two line breaks, any other text file one, a cart none
    "#include v.lua\n?v\n": (5, 9), "#include no_end.lua\n?v\n": (5, 8), "#include empty.lua\n?v\n": (2, 5),
    "#include v.txt\n?v\n": (5, 8), "#include crlf.lua\n?v\n": (8, 13), "#include bom.lua\n?v\n": (5, 9),
    "#include glyph.lua\n?v\n": (2, 11), "#include v.lua\n#include v.lua\n?v\n": (8, 16),
    "x={\n#include list.lua\n}\n?v\n": (8, 16),
    # the #include line keeps its own line break, also as the last line
    "#include v.lua\n": (3, 7), "?v\n#include v.lua": (5, 10), "?v\n#include v.lua\n\n": (5, 10),
    # names
    "#include my file.lua\n?v\n": (5, 9), "#include sub/v.lua\n?v\n": (5, 9), "#include ./v.lua\n?v\n": (5, 9),
    " \t#include  v.lua \t\n?v\n": (5, 9), "#include v.lua:x\n?v\n": (5, 9),
    # one tab, by its number in hex
    "#include lib.p8\n?v\n": (14, 16), "#include lib.p8:0\n?v\n": (5, 6), "#include lib.p8:1\n?v\n": (8, 10),
    "#include lib.p8:2\n?v\n": (2, 3), "#include lib.p8:01\n?v\n": (8, 10), "#include lib.p8:0x1\n?v\n": (8, 10),
    "?v\n#include lib.p8:0\n": (5, 7), "#include tabs12.p8:9\n?v\n": (32, 42),
    "#include tabs12.p8:b\n?v\n": (38, 50), "#include tabs12.p8:B\n?v\n": (38, 50),
    "#include tabs12.p8\n?v\n": (236, 303), "#include no_code.p8\n?v\n": (2, 3), "#include no_tabs.p8\n?v\n": (11, 36),
    "#include tabs.lua\n?v\n": (8, 12), "#include tabs.lua:0\n?v\n": (5, 6), "#include tabs.lua:1\n?v\n": (5, 9),
    "#include cart.lua\n?v\n": (8, 9), "#include cart.lua:1\n?v\n": (5, 6),
    "#include tabs.txt\n?v\n": (8, 17), "#include tabs.txt:1\n?v\n": (8, 17),
    "#include no_header.p8\n?v\n": (8, 17), "#include no_header.p8:1\n?v\n": (8, 17),
    # text in a comment or a string is not an #include
    "--[[\n#include v.lua\n]]\n?v\n": (2, 25), "x=[[\n#include v.lua\n]]\n?v\n": (5, 25),
    'x="\\\n#include v.lua"\n?v\n': (5, 23), "--#include v.lua\n?v\n": (2, 19),
}

# Code with its tokens and characters: a line that starts with a section name ends the code.
INFO_SECTIONS = {
    "a=1\n__gfx__\nb=2\n": (3, 3), "a=1\n__gfx__ b\nb=2\n": (3, 3), "a=1\n__meta:title__\nb=2\n": (3, 3),
    "a=1\n__change_mask__\nb=2\n": (3, 3), "a=1\n__gfx__\n__lua__\nb=2\n": (6, 7),
    "a=1\n __gfx__\nb=2\n": (7, 16), "a=1\n__GFX__\nb=2\n": (7, 15), "a=1\n__foo__\nb=2\n": (7, 15),
}


class CheckPico8CartTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "game"
        self.root.mkdir()
        self.write("game.p8", cart(GAME_CODE, GAME_DATA))
        self.write("player.lua", PLAYER_LUA)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
        return path

    def edit(self, rel: str, old: str, new: str) -> None:
        path = self.root / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

    def run_checker(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CHECKER), *args],
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )

    def report(self, *args: str, target: str | None = None) -> tuple[int, dict]:
        result = self.run_checker(target or str(self.root), "--json", *args)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.returncode, json.loads(result.stdout)

    def check(self, code: str) -> dict:
        """Check one cart with the given code, next to the files of the game folder."""
        return self.report(target=str(self.write("one.p8", cart(code))))[1]

    def check_all(self, codes: list[str], files: dict[str, str] | None = None) -> list[tuple[list[str], str]]:
        """Check each piece of code as a cart of its own: its error codes and its counts."""
        for rel, text in (files or {}).items():
            self.write(f"all/{rel}", text)
        for number, code in enumerate(codes):
            self.write(f"all/cart{number}.p8", cart(code))
        _, payload = self.report("--max-issues", "0", target=str(self.root / "all"))
        found = []
        for number in range(len(codes)):
            name = f"cart{number}.p8"
            found.append(([i["code"] for i in payload["errors"] if i["file"] == name], self.counts(payload, name)))
        return found

    def assert_only(self, payload: dict, kind: str, code: str) -> dict:
        other = "warnings" if kind == "errors" else "errors"
        self.assertEqual([i["code"] for i in payload[kind]], [code], payload)
        self.assertEqual(payload[other], [], payload)
        return payload[kind][0]

    def counts(self, payload: dict, file: str = "game.p8") -> str:
        notes = [n["message"] for n in payload["notes"] if n["file"] == file]
        self.assertEqual(len(notes), 1, payload)
        return notes[0]

    # -- clean project and counting

    def test_clean_project_passes(self) -> None:
        code, payload = self.report()
        self.assertEqual(code, 0)
        self.assertEqual((payload["error_count"], payload["warning_count"]), (0, 0), payload)
        self.assertEqual(payload["files_checked"], 2)
        self.assertEqual(payload["tool"], "check_pico8_cart")
        self.assertIn("counting 1 #include file.", self.counts(payload))

    def test_tokens_match_info(self) -> None:
        codes = {code: tokens for tokens, codes in INFO_TOKENS.items() for code in codes}
        for (code, tokens), (errors, counts) in zip(codes.items(), self.check_all(list(codes))):
            with self.subTest(code=code):
                self.assertEqual(errors, [])
                self.assertEqual(counts.split("/")[0], str(tokens))

    def test_characters_match_info(self) -> None:
        for (code, characters), (errors, counts) in zip(
                INFO_CHARACTERS.items(), self.check_all(list(INFO_CHARACTERS))):
            with self.subTest(code=code):
                self.assertEqual(errors, [])
                self.assertIn(f"%), {characters}/65535 characters", counts)

    def test_includes_match_info(self) -> None:
        for (code, (tokens, characters)), (errors, counts) in zip(
                INFO_INCLUDES.items(), self.check_all(list(INFO_INCLUDES), INCLUDED)):
            with self.subTest(code=code):
                self.assertEqual(errors, [])
                self.assertTrue(counts.startswith(f"{tokens}/8192 tokens"), counts)
                self.assertIn(f"%), {characters}/65535 characters", counts)

    def test_include_tokens_count_toward_limit(self) -> None:
        self.write("game.p8", cart("#include lib.lua\n"))
        self.write("lib.lua", "x=1\n" * 2731)  # 8193 tokens
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "token-limit")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", None))
        self.assertIn("8193 tokens", issue["message"])

    def test_token_limit_boundary(self) -> None:
        self.write("game.p8", cart("x=1\n" * 2730 + "y=1-2"))  # 8190 + 5 = 8195
        _, payload = self.report()
        self.assert_only(payload, "errors", "token-limit")
        self.write("game.p8", cart("x=1\n" * 2730 + "y=2"))  # 8193
        _, payload = self.report()
        self.assert_only(payload, "errors", "token-limit")
        self.write("game.p8", cart("x=1\n" * 2730 + "y"))  # 8191
        code, payload = self.report()
        self.assertEqual(code, 0, payload)

    def test_character_limits(self) -> None:
        # The cart's own code, #include lines included, must fit in 65535 to load at all.
        self.write("game.p8", cart('?"ok"\n' + comment(65536 - 6)))  # the last line break is free
        code, payload = self.report()
        self.assertEqual(code, 0, payload)
        self.write("game.p8", cart('?"ok"\n' + comment(65537 - 6)))
        code, payload = self.report()
        self.assertEqual(code, 1)
        self.assertIn("could not load", self.assert_only(payload, "errors", "char-limit")["message"])
        self.write("lib.lua", "x=1\n")
        self.write("game.p8", cart("#include lib.lua\n" + comment(65537 - 17)))
        _, payload = self.report()
        self.assert_only(payload, "errors", "char-limit")

    def test_character_limits_with_includes(self) -> None:
        # RUN accepts 65536 characters. This file adds 10000, and 3 for being a .lua file.
        self.write("big.lua", comment(10000))
        payload = self.check("#include big.lua\n" + comment(65536 - 10003 + 1))
        self.assertEqual(payload["errors"], [])
        self.assertIn(", 65536/65535 characters", self.counts(payload, "one.p8"))
        payload = self.check("#include big.lua\n" + comment(65537 - 10003 + 1))
        issue = self.assert_only(payload, "errors", "char-limit-include")
        self.assertIn("program exceeds char limit", issue["message"])
        # An #include must fit in 65535 after the code above it, or the cart stops there.
        self.write("big.lua", comment(65535 - 50000 - 1))
        issue = self.assert_only(self.check(comment(50000) + "#include big.lua\n"), "errors", "include-too-long")
        self.assertEqual((issue["file"], issue["line"]), ("one.p8", 5))
        self.assertIn("#include file too long", issue["message"])
        self.write("big.lua", comment(65535 - 50000 - 2))
        self.assertEqual(self.check(comment(50000) + "#include big.lua\n")["errors"], [])
        # Only an #include with no code above it is cut off there.
        self.write("big.lua", comment(65535))
        self.assertEqual(self.check("#include big.lua\n")["errors"], [])
        self.write("big.lua", comment(65535) + "x=1\n")
        issue = self.assert_only(self.check("#include big.lua\n"), "errors", "include-too-long")
        self.assertIn("the code after them is lost", issue["message"])

    # -- the header

    def test_header(self) -> None:
        body = '__lua__\n?"hi"\n'
        for text in ("\n" + HEADER + body, body, HEADER.upper() + body):
            self.write("game.p8", text)
            code, payload = self.report()
            self.assertEqual(code, 1, text)
            self.assertEqual(self.assert_only(payload, "errors", "header")["line"], 1)
        for text in (" " + HEADER + body, "pico-8 cartridge\nversion 43\n" + body,
                     "pico-8 cartridge\n\n" + body):
            self.write("game.p8", text)
            code, payload = self.report()
            self.assertEqual(code, 0, (text, payload))

    def test_lua_on_line_two(self) -> None:
        self.write("game.p8", 'pico-8 cartridge // http://www.pico-8.com\n__lua__\n?"hi"\n')
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "header")
        self.assertEqual(issue["line"], 2)
        self.assertIn("none of the code below it loads", issue["message"])

    # -- Lua standard library

    def test_stdlib_call_is_error(self) -> None:
        self.write("game.p8", cart("x=1\ny=math.floor(x/2)\n"))
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "lua-stdlib")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 5))
        self.assertIn("math.floor", issue["message"])
        self.assertIn("flr(x)", issue["fix"])

    def test_stdlib_in_included_file_reports_that_file(self) -> None:
        self.write("player.lua", PLAYER_LUA + "table.insert(enemies,e)\n")
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "lua-stdlib")
        self.assertEqual((issue["file"], issue["line"]), ("player.lua", 7))
        self.assertIn("add(t, v)", issue["fix"])

    def test_missing_globals_are_errors(self) -> None:
        self.write("game.p8", cart('n=tonumber("12")\nrequire "util"\nok=pcall(f)\n'))
        _, payload = self.report()
        self.assertEqual([i["line"] for i in payload["errors"]], [4, 5, 6], payload)
        self.assertIn("tonum(s)", payload["errors"][0]["fix"])
        self.assertIn("#include", payload["errors"][1]["fix"])

    def test_names_the_cart_defines_or_fields_are_not_flagged(self) -> None:
        self.write("game.p8", cart(
            "math={floor=flr}\n"
            "x=math.floor(1.5)\n"
            "local function require(n) return n end\n"
            "require(1)\n"
            "obj={string={}}\n"
            "y=obj.string\n"
            "z=v.table.x\n"
        ))
        code, payload = self.report()
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["errors"], [])

    def test_local_names_are_not_the_library(self) -> None:
        for local_code in (
            "function f(table,string)\n add(table.list,string.x)\nend\n",
            "function f(self,...)\n local os,io=...\n return os.x+io.x\nend\n",
            "obj={draw=function(debug) print(debug.x) end}\n",
            "local string={x=1}\nprint(string.x)\n",
            "for _,table in pairs({{n=1}}) do\n print(table.n)\nend\n",
            "for bit32 in all({{n=1}}) do print(bit32.n) end\n",
            "repeat\n local table={done=true}\nuntil table.done\n",
            "if x then\n local os={n=1}\n print(os.n)\nelse\n print(1)\nend\n",
            "if (x) print(1) else print(2)\nlocal io={n=1}\nprint(io.n)\n",
            "do\n local _ENV={math={n=1}}\n n=math.n\nend\n",
        ):
            with self.subTest(code=local_code):
                self.assertEqual(self.check(local_code)["errors"], [])
                # The same names are the library again where the local is out of scope.
                payload = self.check(local_code + "y=math.max(1,2)\n")
                issue = self.assert_only(payload, "errors", "lua-stdlib")
                self.assertEqual(issue["line"], 4 + local_code.count("\n"))
        code = "function f(table)\n return table.x\nend\ntable.insert(a,1)\n"
        self.assertEqual(self.assert_only(self.check(code), "errors", "lua-stdlib")["line"], 7)

    # -- #include

    def test_include_missing(self) -> None:
        self.edit("game.p8", "#include player.lua", '#include "player.lua"')
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "include-missing")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 5))
        self.assertIn("no quotes", issue["fix"])

    def test_include_name_must_match(self) -> None:
        names = ["v", "v.lua -- a", "v.lua // a", "'v.lua'", "sub", "n" * 300 + ".lua", "n" * 5000 + ".lua"]
        for name, (errors, counts) in zip(
                names, self.check_all([f"#include {name}\n?v\n" for name in names], INCLUDED)):
            with self.subTest(name=name[:20]):
                self.assertEqual(errors, ["include-missing"])
                self.assertLess(len(counts), 200)
        payload = self.check("#include " + "n" * 5000 + "\n")
        self.assertLess(len(self.assert_only(payload, "errors", "include-missing")["message"]), 200)

    def test_include_one_tab(self) -> None:
        self.write("game.p8", cart("#include lib.p8:1\n"))
        self.write("lib.p8", cart("a=1\n-->8\nb=2\nc=3\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        self.assertTrue(self.counts(payload).startswith("6/8192 tokens"), payload)
        self.write("game.p8", cart("#include lib.p8:2\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "errors", "include-tab")
        self.assertIn("2 tab(s), numbered 0 to 1", issue["message"])

    def test_include_tab_must_exist(self) -> None:
        # Tab numbers are hex digits, and only a line that is exactly -->8 starts a tab.
        names = ["lib.p8:4", "lib.p8:10", "tabs12.p8:c", "v.lua:1", "tabs.lua:2", "no_code.p8:1", "no_tabs.p8:1"]
        for name, (errors, _) in zip(names, self.check_all([f"#include {name}\n?v\n" for name in names], INCLUDED)):
            with self.subTest(name=name):
                self.assertEqual(errors, ["include-tab"])

    def test_nested_include_is_error(self) -> None:
        self.write("player.lua", "#include more.lua\n" + PLAYER_LUA)
        self.write("more.lua", "z=1\n")
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "include-nested")
        self.assertEqual((issue["file"], issue["line"]), ("player.lua", 1))
        self.write("game.p8", cart("#include lib.p8\n"))
        self.write("lib.p8", cart("a=1\n\n-->8\n#include more.lua\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "errors", "include-nested")
        self.assertEqual((issue["file"], issue["line"]), ("lib.p8", 7))

    def test_whole_cart_include_joins_tabs(self) -> None:
        self.write("game.p8", cart("#include lib.p8\n"))
        self.write("lib.p8", cart("a=1\n-- end of tab 0\n-->8\nb=2\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "warnings", "include-tab-join")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 4))
        self.assertIn("line 5 of lib.p8 runs into line 7", issue["message"])
        self.write("lib.p8", cart("a=1\n-- end of tab 0\n\n-->8\nb=2\n"))
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual((code, payload["warnings"]), (0, []), payload)
        self.write("game.p8", cart("#include tabs.lua\n"))  # a .lua file can have tabs as well
        self.write("tabs.lua", "a=1\n-->8\nb=2\n")
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "warnings", "include-tab-join")
        self.assertIn("line 1 of tabs.lua runs into line 3", issue["message"])

    def test_include_backslash_warns(self) -> None:
        self.write("game.p8", cart("#include sub\\x.lua\n"))
        self.write("sub/x.lua", "x=1\n")
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual(code, 0, payload)
        issue = self.assert_only(payload, "warnings", "include-backslash")
        self.assertIn("#include sub/x.lua", issue["fix"])
        self.assertIn("counting 1 #include file", self.counts(payload))

    def test_include_written_another_way_is_code(self) -> None:
        # PICO-8 stops at each of these with "unexpected symbol near '#'".
        for line in ("#include\tv.lua", "#INCLUDE v.lua", "# include v.lua", "x=1 #include v.lua", "--[[a]] #include v.lua"):
            with self.subTest(line=line):
                issue = self.assert_only(self.check(f"a=1\n{line}\n"), "errors", "include-syntax")
                self.assertEqual((issue["file"], issue["line"]), ("one.p8", 5))

    def test_missing_include_hides_no_other_problem(self) -> None:
        # The missing file could define string or call cartdata(), so only its own error is certain.
        code = '#include gone.lua\nx=string.rep("a",3)\ndset(0,1)\n'
        payload = self.check(code)
        self.assert_only(payload, "errors", "include-missing")
        self.assertIn("without gone.lua", self.counts(payload, "one.p8"))
        self.write("gone.lua", "")
        self.assertEqual([i["code"] for i in self.check(code)["errors"]], ["lua-stdlib", "cartdata-missing"])

    # -- code PICO-8 cannot read

    def test_unclosed_string(self) -> None:
        self.write("game.p8", cart('x=1\nprint("hi)\n'))
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "string-unclosed")
        self.assertEqual(issue["line"], 5)
        payload = self.check('x="' + "\\z " * 5000 + "\n")  # must not take long either
        self.assert_only(payload, "errors", "string-unclosed")

    def test_bad_character(self) -> None:
        for code in ("a=1\nx=!a\n", "a=1\nx=`a\n"):
            issue = self.assert_only(self.check(code), "errors", "bad-character")
            self.assertEqual(issue["line"], 5)

    def test_brackets(self) -> None:
        self.write("game.p8", cart("x=(1+2\ny=3\n"))
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "brackets")
        self.assertEqual(issue["line"], 4)
        self.assertIn("never closed", issue["message"])
        self.write("game.p8", cart("t={1,2]\n"))
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "brackets")
        self.assertIn("closes the '{'", issue["message"])

    def test_long_comment_unclosed(self) -> None:
        self.write("game.p8", cart("x=1\n--[[ never closed\ny=2\n"))
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "long-unclosed")
        self.assertEqual(issue["line"], 5)

    def test_slash_division_warns(self) -> None:
        self.write("game.p8", cart("w=100\nx=w // 8\ny=1 // speed in px\nz=w\\8\n"))
        _, payload = self.report()
        issue = self.assert_only(payload, "warnings", "slash-comment")
        self.assertEqual(issue["line"], 5)
        self.assertIn("x \\ 8", issue["fix"])

    # -- cartdata

    def test_cartdata_id(self) -> None:
        bad = {
            '"My-Game"': "'G' 'M'",
            '"my game"': "' '",
            '""': "bad cart data id",
            '"' + "a" * 65 + '"': "65 characters",
            '"x.y"': "'.'",
        }
        for literal, expected in bad.items():
            self.write("game.p8", cart(f"cartdata({literal})\nx=dget(0)\n"))
            code, payload = self.report(target=str(self.root / "game.p8"))
            self.assertEqual(code, 1, literal)
            issue = self.assert_only(payload, "errors", "cartdata-id")
            self.assertEqual(issue["line"], 4)
            self.assertIn(expected, issue["message"])
        for literal in ('"my-game"', '"zep_dark_forest"', '"' + "a" * 64 + '"'):
            self.write("game.p8", cart(f"cartdata({literal})\nx=dget(0)\n"))
            code, payload = self.report(target=str(self.root / "game.p8"))
            self.assertEqual(code, 0, (literal, payload))
        self.write("game.p8", cart('cartdata"Bad"\nx=dget(0)\n'))  # a call without brackets
        _, payload = self.report(target=str(self.root / "game.p8"))
        self.assert_only(payload, "errors", "cartdata-id")

    def test_cartdata_missing(self) -> None:
        self.edit("game.p8", ' cartdata("pico8core_test")\n', "")
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "cartdata-missing")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 7))
        self.assertIn("dget called before cartdata()", issue["message"])
        # A second cartdata() call is allowed, and a cart may define its own dget/dset.
        self.write("game.p8", cart('cartdata("a")\ncartdata("b")\ndset(0,1)\n'))
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual(code, 0, payload)
        self.write("game.p8", cart("function dget(i) return 0 end\nx=dget(0)\n"))
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual(code, 0, payload)

    def test_cartdata_order(self) -> None:
        self.edit("game.p8", ' cartdata("pico8core_test")\n best=dget(0)\n',
                  ' best=dget(0)\n cartdata("pico8core_test")\n')
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "cartdata-order")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 7))
        self.assertIn("cartdata() call on line 8", issue["message"])
        self.assertIn("dget called before cartdata()", issue["message"])
        self.write("game.p8", cart('dset(0,1)\ncartdata("a")\n'))
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "errors", "cartdata-order")
        self.assertIn("dset called before cartdata()", issue["message"])
        # Code written above cartdata() that runs after it: a function body, a menu callback,
        # and a dget after an #include whose file makes the first cartdata() call.
        self.write("save.lua", 'cartdata("a")\n')
        for code_text in (
            'function load()\n best=dget(0)\nend\ncartdata("a")\nload()\n',
            'menuitem(1,"reset",function() dset(0,0) end)\ncartdata("a")\n',
            '#include save.lua\nbest=dget(0)\ncartdata("b")\n',
        ):
            self.write("game.p8", cart(code_text))
            code, payload = self.report(target=str(self.root / "game.p8"))
            self.assertEqual(code, 0, (code_text, payload))

    # -- data sections

    def test_sections_match_info(self) -> None:
        for (code, (tokens, characters)), (errors, counts) in zip(
                INFO_SECTIONS.items(), self.check_all(list(INFO_SECTIONS))):
            with self.subTest(code=code):
                self.assertEqual(errors, [])
                self.assertTrue(counts.startswith(f"{tokens}/8192 tokens"), counts)
                self.assertIn(f"%), {characters}/65535 characters", counts)

    def test_section_rows(self) -> None:
        self.edit("game.p8", "0" * 128 + "\n__gff__", "0" * 127 + "\n__gff__")
        self.edit("game.p8", "00 01424344", "00 0142434")
        _, payload = self.report()
        self.assertEqual([(w["code"], w["line"]) for w in payload["warnings"]],
                         [("section-row", 27), ("section-row", 35)], payload)
        self.assertIn("has 127 characters, not 128", payload["warnings"][0]["message"])

    def test_sfx_notes_out_of_range(self) -> None:
        # Note = pitch (2 hex digits), waveform, volume, effect. PICO-8 keeps 3f777 and 00f00
        # but not pitch 40, volume 8 or effect 8.
        def sfx(*notes: str) -> str:
            notes = notes + ("00000",) * (32 - len(notes))
            return "__sfx__\n01100000" + "".join(notes) + "\n"

        self.write("game.p8", cart("x=1\n", sfx("3f777", "00f00")))
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual((code, payload["warnings"]), (0, []), payload)
        for note, expected in (("40000", "pitch 40"), ("00080", "volume 8"), ("00008", "effect 8")):
            self.write("game.p8", cart("x=1\n", sfx("3f777", note)))
            _, payload = self.report(target=str(self.root / "game.p8"))
            issue = self.assert_only(payload, "warnings", "sfx-note")
            self.assertIn(f"Note 1 of this __sfx__ row has {expected}", issue["message"])

    def test_too_many_rows(self) -> None:
        self.edit("game.p8", "__map__\n", "__gff__\n" + "00" * 128 + "\n" + "00" * 128 + "\n__map__\n")
        _, payload = self.report()
        issue = self.assert_only(payload, "warnings", "section-rows")
        self.assertIn("__gff__ has 3 rows", issue["message"])

    # -- CLI contract

    def test_folder_checks_every_cart_but_hidden(self) -> None:
        self.write("levels/boss.p8", cart("x=math.max(1,2)\n"))
        self.write(".backup/old.p8", cart("y=string.sub(s,1)\n"))
        _, payload = self.report()
        self.assertEqual([(i["file"], i["code"]) for i in payload["errors"]], [("levels/boss.p8", "lua-stdlib")])
        self.assertEqual(payload["note_count"], 2)

    def test_cart_that_another_includes(self) -> None:
        # lib.p8 runs as part of game.p8, which sets string and calls cartdata() for it.
        self.write("game.p8", cart('cartdata("a")\nstring={rep=1}\n#include lib.p8\n'))
        self.write("lib.p8", cart("best=dget(0)\nx=string.rep\n"))
        code, payload = self.report()
        self.assertEqual((code, payload["errors"], payload["warnings"]), (0, [], []), payload)
        _, payload = self.report(target=str(self.root / "lib.p8"))
        self.assertEqual([(i["code"], i["line"]) for i in payload["errors"]], [("cartdata-missing", 4), ("lua-stdlib", 5)])
        self.edit("game.p8", 'cartdata("a")\n', "")
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "cartdata-missing")
        self.assertEqual((issue["file"], issue["line"]), ("lib.p8", 4))

    def test_unreadable_cart_does_not_stop_the_folder(self) -> None:
        try:
            (self.root / "broken.p8").symlink_to("gone.p8")
        except OSError:
            self.skipTest("cannot create symlinks here")
        self.write("other.p8", cart("x=math.max(1,2)\n"))
        code, payload = self.report()
        self.assertEqual(code, 1)
        self.assertEqual([(i["file"], i["code"]) for i in payload["errors"]], [("other.p8", "lua-stdlib")])
        self.assertEqual([(i["file"], i["code"]) for i in payload["warnings"]], [("broken.p8", "file-unreadable")])
        self.assertEqual(payload["note_count"], 2)

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "needs POSIX permissions as a normal user")
    def test_file_without_read_permission(self) -> None:
        os.chmod(self.root / "player.lua", 0)
        code, payload = self.report()
        self.assertEqual(code, 0, payload)
        self.assertEqual(self.assert_only(payload, "warnings", "file-unreadable")["file"], "player.lua")
        os.chmod(self.root / "game.p8", 0)
        result = self.run_checker(str(self.root / "game.p8"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot read", result.stderr)

    def test_text_output_and_limits(self) -> None:
        self.write("game.p8", cart("a=math.abs(1)\nb=math.abs(2)\nc=string.len(s)\n"))
        result = self.run_checker(str(self.root), "--max-issues", "2")
        self.assertEqual(result.returncode, 1)
        lines = result.stdout.splitlines()
        self.assertTrue(lines[0].startswith("ERROR game.p8:4: math.abs"), lines)
        self.assertTrue(lines[1].startswith("  fix: Use abs(x)."), lines)
        self.assertIn("... and 2 more", result.stdout)
        self.assertIn("Summary: 3 errors, 0 warnings in 1 files checked", result.stdout)
        self.assertIn("Notes: 1 informational findings", result.stdout)
        _, payload = self.report("--max-issues", "1")
        self.assertTrue(payload["truncated"])

    def test_strict_fails_on_warnings(self) -> None:
        self.edit("game.p8", " cls(1)", " cls(1)\n w=128 // 2")
        self.assertEqual(self.run_checker(str(self.root)).returncode, 0)
        self.assertEqual(self.run_checker(str(self.root), "--strict").returncode, 1)

    def test_usage_errors_exit_2(self) -> None:
        empty = Path(self.temp_dir.name) / "empty"
        empty.mkdir()
        result = self.run_checker(str(empty))
        self.assertEqual(result.returncode, 2)
        self.assertIn("no .p8 carts", result.stderr)
        self.assertEqual(self.run_checker(str(empty / "missing.p8")).returncode, 2)
        png = self.write("game.p8.png", "")
        result = self.run_checker(str(png))
        self.assertEqual(result.returncode, 2)
        self.assertIn("binary cart", result.stderr)
        notes = self.write("notes.p8", "just some text\n")
        result = self.run_checker(str(notes))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a PICO-8 cart", result.stderr)
        self.assertEqual(self.run_checker(str(self.root / "player.lua")).returncode, 2)

    def test_help_has_example(self) -> None:
        result = self.run_checker("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("example:", result.stdout)


if __name__ == "__main__":
    unittest.main()
