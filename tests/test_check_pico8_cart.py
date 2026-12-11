"""End-to-end tests for the pico8-core cart checker."""

from __future__ import annotations

import json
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

# Carts whose counts were read from INFO in PICO-8 0.2.7: cart -> (tokens, characters).
# A .lua include adds 2 characters, a directive on the last line adds 1, and a whole .p8
# include joins its tabs with no line break between them.
INFO_FILES = {
    "inc.lua": '?"from inc"\nv=7\n',
    "i3.lua": "v=7",
    "i4.lua": "v=7\n",
    "lib.p8": cart('?"lib tab0"\n-->8\n?"lib tab1"\n-->8\n?"lib tab2"\n'),
    "lib3.p8": cart('print("u0")\n-- end comment\n\n-->8\nprint("u1")\n\n-->8\nprint("u2")\n'),
    "main.p8": cart('#include inc.lua\n?"main v="..v\n'),
    "indent.p8": cart(' #include inc.lua\n?"indent v="..tostr(v)\n'),
    "ia.p8": cart("#include i3.lua\n?v\n"),
    "ib.p8": cart("#include i4.lua\n?v\n"),
    "ic.p8": cart("?v\n#include i3.lua\n"),
    "ie.p8": cart("#include i3.lua\n#include i3.lua\n?v\n"),
    "tabinc.p8": cart('#include lib.p8:1\n?"tabinc done"\n'),
    "id.p8": cart("?v\n#include lib.p8:1\n"),
    "incall3.p8": cart('#include lib3.p8\nprint("incall3 done")\n'),
    "ig.p8": cart("?v\n#include lib3.p8\n"),
    "gx.p8": cart("?1\n\n\n", "__gfx__\n" + "0" * 128 + "\n"),
}
INFO_COUNTS = {
    "lib.p8": (6, 45), "lib3.p8": (9, 62), "main.p8": (9, 32), "indent.p8": (11, 41),
    "ia.p8": (5, 8), "ib.p8": (5, 9), "ic.p8": (5, 9), "ie.p8": (8, 14), "tabinc.p8": (4, 26),
    "id.p8": (4, 15), "incall3.p8": (12, 72), "ig.p8": (11, 54), "gx.p8": (2, 4),
}

# 45 tokens by PICO-8's rules: free commas, closing brackets, end, local and comments,
# and a minus or ~ written against a number (after an operator) is part of the number.
TOKEN_RULES = """\
a=-1
b=2-1
c=(-1)
d= - 1
e=~2
f={-1,"s",[[long]]}
g=t[1]
-- comment
// pico-8 comment
--[[ long
comment ]]
local h,i=1,2
?"hi"
if a!=b then a+=1 end
"""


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
        path.write_text(text, encoding="utf-8", newline="\n")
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

    def test_counts_match_pico8_info(self) -> None:
        for rel, text in INFO_FILES.items():
            self.write(f"info/{rel}", text)
        code, payload = self.report(target=str(self.root / "info"))
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["warnings"], [], payload)
        for rel, (tokens, chars) in INFO_COUNTS.items():
            note = self.counts(payload, rel)
            self.assertTrue(note.startswith(f"{tokens}/8192 tokens"), (rel, note))
            self.assertIn(f", {chars}/65535 characters", note, rel)

    def test_token_counting_rules(self) -> None:
        self.write("game.p8", cart(TOKEN_RULES))
        _, payload = self.report()
        self.assertTrue(self.counts(payload).startswith("45/8192 tokens (0%)"), payload)

    def test_glyph_is_one_character(self) -> None:
        self.write("game.p8", cart("btn(\u2b05\ufe0f)"))
        _, payload = self.report()
        self.assertTrue(self.counts(payload).startswith("3/8192 tokens (0%), 6/65535 characters"), payload)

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
        self.write("game.p8", cart('?"ok"\n--' + "a" * (65535 - 8) + "\n"))
        code, payload = self.report()
        self.assertEqual(code, 0, payload)
        self.write("game.p8", cart('?"ok"\n--' + "a" * (65536 - 8) + "\n"))
        code, payload = self.report()
        self.assertEqual(code, 1)
        self.assertIn("could not load", self.assert_only(payload, "errors", "char-limit")["message"])
        self.write("lib.lua", "x=1\n")
        self.write("game.p8", cart("#include lib.lua\n--" + "a" * (65536 - 19) + "\n"))
        _, payload = self.report()
        self.assert_only(payload, "errors", "char-limit")
        # Included code past 65535 is cut off when the cart runs: a warning.
        self.write("game.p8", cart("#include big.lua\n"))
        self.write("big.lua", "--" + "a" * 65530 + '\n?"tail"\n')  # 65541 characters
        code, payload = self.report()
        self.assertEqual(code, 0, payload)
        issue = self.assert_only(payload, "warnings", "char-limit-include")
        self.assertIn("65544 characters", issue["message"])  # +2 for a .lua file, +1 on the last line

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

    # -- #include

    def test_include_missing(self) -> None:
        self.edit("game.p8", "#include player.lua", '#include "player.lua"')
        code, payload = self.report()
        self.assertEqual(code, 1)
        issue = self.assert_only(payload, "errors", "include-missing")
        self.assertEqual((issue["file"], issue["line"]), ("game.p8", 5))
        self.assertIn("no quotes", issue["fix"])

    def test_include_one_tab(self) -> None:
        self.write("game.p8", cart("#include lib.p8:1\n"))
        self.write("lib.p8", cart("a=1\n-->8\nb=2\nc=3\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        self.assertTrue(self.counts(payload).startswith("6/8192 tokens"), payload)
        self.write("game.p8", cart("#include lib.p8:2\n"))
        _, payload = self.report(target=str(self.root / "game.p8"))
        issue = self.assert_only(payload, "errors", "include-tab")
        self.assertIn("2 tab(s), numbered 0 to 1", issue["message"])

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

    def test_include_backslash_warns(self) -> None:
        self.write("game.p8", cart("#include sub\\x.lua\n"))
        self.write("sub/x.lua", "x=1\n")
        code, payload = self.report(target=str(self.root / "game.p8"))
        self.assertEqual(code, 0, payload)
        issue = self.assert_only(payload, "warnings", "include-backslash")
        self.assertIn("#include sub/x.lua", issue["fix"])
        self.assertIn("counting 1 #include file", self.counts(payload))

    def test_include_inside_string_or_comment_is_code(self) -> None:
        self.write("game.p8", cart('--[[\n#include gone.lua\n]]\ns="\\z\n#include gone.lua"\n'))
        code, payload = self.report()
        self.assertEqual(code, 0, payload)

    # -- unreadable code

    def test_unclosed_string(self) -> None:
        self.write("game.p8", cart('x=1\nprint("hi)\n'))
        _, payload = self.report()
        issue = self.assert_only(payload, "errors", "string-unclosed")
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
