"""Dependency-free Markdown to HTML for the SKILL.md playbooks.

Covers what the skills use: ATX headings, paragraphs, nested ordered and unordered
lists, fenced code (also inside list items), GFM tables, block quotes, rules, and
inline code, links, bold and italic. Raw HTML in the source is always escaped, so
placeholders such as ``<project>`` render as text.

Code blocks get a small regex highlighter: comments, strings, numbers, keywords,
types, function calls and annotations, per language.
"""

from __future__ import annotations

import html
import re
from typing import Callable, Optional

# --------------------------------------------------------------------------- #
# Block parsing
# --------------------------------------------------------------------------- #

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([\w+#.-]*)[^`]*$")
HEADING_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
UL_RE = re.compile(r"^(\s*)([-*+])\s+(.*)$")
OL_RE = re.compile(r"^(\s*)(\d{1,9})([.)])\s+(.*)$")
HR_RE = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
QUOTE_RE = re.compile(r"^ {0,3}>\s?(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _dedent(line: str, n: int) -> str:
    cut = min(n, _indent(line))
    return line[cut:]


def slugify(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).lower()
    text = re.sub(r"[`*_~]", "", text)
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_]+", "-", text).strip("-") or "section"


class Rendered:
    """Rendered HTML plus the h2/h3 table of contents as (level, id, text)."""

    def __init__(self, html_: str, toc: list[tuple[int, str, str]]) -> None:
        self.html = html_
        self.toc = toc


class Renderer:
    """Render one Markdown document. ``resolve_link`` rewrites link targets;
    ``code_link`` returns a URL for an inline code span (e.g. a skill name) or None;
    ``code_label`` optionally gives that link a readable label instead of the code."""

    def __init__(
        self,
        resolve_link: Optional[Callable[[str], str]] = None,
        code_link: Optional[Callable[[str], Optional[str]]] = None,
        code_label: Optional[Callable[[str], Optional[str]]] = None,
    ) -> None:
        self.resolve_link = resolve_link or (lambda url: url)
        self.code_link = code_link or (lambda text: None)
        self.code_label = code_label or (lambda text: None)
        self.toc: list[tuple[int, str, str]] = []
        self._ids: set[str] = set()

    def render(self, text: str) -> Rendered:
        lines = text.replace("\t", "    ").splitlines()
        return Rendered(self.blocks(lines), self.toc)

    # -- block helpers ------------------------------------------------------ #

    def starts_block(self, line: str) -> bool:
        return bool(
            FENCE_RE.match(line)
            or HEADING_RE.match(line)
            or QUOTE_RE.match(line)
            or UL_RE.match(line)
            or OL_RE.match(line)
            or HR_RE.match(line)
        )

    def blocks(self, lines: list[str], tight: bool = False) -> str:
        out: list[str] = []
        i, n = 0, len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue

            m = FENCE_RE.match(line)
            if m:
                indent, fence, lang = len(m.group(1)), m.group(2), m.group(3)
                code: list[str] = []
                j = i + 1
                while j < n:
                    s = lines[j].strip()
                    if s.startswith(fence[0] * len(fence)) and not s.strip(fence[0]):
                        break
                    code.append(_dedent(lines[j], indent))
                    j += 1
                out.append(code_block("\n".join(code), lang))
                i = j + 1
                continue

            m = HEADING_RE.match(line)
            if m:
                out.append(self.heading(len(m.group(1)), m.group(2)))
                i += 1
                continue

            if HR_RE.match(line):
                out.append("<hr>")
                i += 1
                continue

            if QUOTE_RE.match(line):
                quoted: list[str] = []
                while i < n and lines[i].strip():
                    q = QUOTE_RE.match(lines[i])
                    quoted.append(q.group(1) if q else lines[i].strip())
                    i += 1
                out.append(f"<blockquote>\n{self.blocks(quoted)}\n</blockquote>")
                continue

            if "|" in line and i + 1 < n and "-" in lines[i + 1] and TABLE_SEP_RE.match(lines[i + 1]):
                html_, i = self.table(lines, i)
                out.append(html_)
                continue

            if UL_RE.match(line) or OL_RE.match(line):
                html_, i = self.list_block(lines, i)
                out.append(html_)
                continue

            para = [line.strip()]
            i += 1
            while i < n and lines[i].strip() and not self.starts_block(lines[i]):
                if "|" in lines[i] and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]):
                    break
                para.append(lines[i].strip())
                i += 1
            text = self.inline("\n".join(para))
            out.append(text if tight else f"<p>{text}</p>")
        return "\n".join(out)

    def heading(self, level: int, raw: str) -> str:
        inner = self.inline(raw)
        plain = re.sub(r"<[^>]+>", "", inner)
        base = slugify(plain)
        hid, k = base, 2
        while hid in self._ids:
            hid, k = f"{base}-{k}", k + 1
        self._ids.add(hid)
        if level in (2, 3):
            self.toc.append((level, hid, html.unescape(plain)))
        return (
            f'<h{level} id="{hid}">{inner}'
            f'<a class="anchor" href="#{hid}" aria-label="Link to this section">#</a></h{level}>'
        )

    def list_block(self, lines: list[str], i: int) -> tuple[str, int]:
        n = len(lines)
        first_ol = OL_RE.match(lines[i])
        ordered = bool(first_ol) and not UL_RE.match(lines[i])
        marker_re = OL_RE if ordered else UL_RE
        base = _indent(lines[i])
        start = int(first_ol.group(2)) if ordered and first_ol else 1
        items: list[list[str]] = []
        loose = False

        while i < n:
            m = marker_re.match(lines[i])
            if not m or _indent(lines[i]) != base:
                break
            content = m.group(4) if ordered else m.group(3)
            content_indent = len(lines[i]) - len(content)
            item = [content]
            i += 1
            prev_blank = False
            while i < n:
                cur = lines[i]
                if not cur.strip():
                    j = i
                    while j < n and not lines[j].strip():
                        j += 1
                    if j < n and _indent(lines[j]) > base and (
                        _indent(lines[j]) >= content_indent
                        or UL_RE.match(lines[j]) or OL_RE.match(lines[j])
                    ):
                        item.extend([""] * (j - i))
                        i = j
                        prev_blank = True
                        continue
                    break
                ind = _indent(cur)
                is_marker = bool(UL_RE.match(cur) or OL_RE.match(cur))
                if ind >= content_indent or (ind > base and is_marker):
                    item.append(_dedent(cur, content_indent))
                    if prev_blank and not is_marker:
                        loose = True
                    prev_blank = False
                    i += 1
                    continue
                if is_marker or prev_blank or self.starts_block(cur):
                    break
                item.append(cur.strip())  # lazy continuation
                i += 1
            items.append(item)
            # A blank line before the next sibling makes the list loose.
            if i < n and i > 0 and not lines[i - 1].strip():
                loose = True
            while i < n and not lines[i].strip():
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and marker_re.match(lines[j]) and _indent(lines[j]) == base:
                    i = j
                    loose = True
                break

        tag = "ol" if ordered else "ul"
        attr = f' start="{start}"' if ordered and start != 1 else ""
        body = "\n".join(f"<li>{self.blocks(item, tight=not loose)}</li>" for item in items)
        return f"<{tag}{attr}>\n{body}\n</{tag}>", i

    def table(self, lines: list[str], i: int) -> tuple[str, int]:
        header = split_row(lines[i])
        aligns = []
        for cell in split_row(lines[i + 1]):
            c = cell.strip()
            if c.startswith(":") and c.endswith(":"):
                aligns.append("center")
            elif c.endswith(":"):
                aligns.append("right")
            else:
                aligns.append("")
        i += 2
        rows = []
        while i < len(lines) and lines[i].strip() and "|" in lines[i]:
            rows.append(split_row(lines[i]))
            i += 1

        def cell(tag: str, text: str, k: int) -> str:
            align = aligns[k] if k < len(aligns) else ""
            style = f' style="text-align:{align}"' if align else ""
            # Short values (numbers, ranges, names) read better on one line.
            short = ' class="nw"' if tag == "td" and len(re.sub(r"[`*]", "", text)) <= 16 else ""
            return f"<{tag}{style}{short}>{self.inline(text)}</{tag}>"

        head = "".join(cell("th", c, k) for k, c in enumerate(header))
        body = "\n".join(
            "<tr>" + "".join(cell("td", c, k) for k, c in enumerate(r)) + "</tr>" for r in rows
        )
        return (
            f'<div class="table-wrap"><table>\n<thead><tr>{head}</tr></thead>\n'
            f"<tbody>\n{body}\n</tbody>\n</table></div>",
            i,
        )

    # -- inline ------------------------------------------------------------- #

    def inline(self, text: str) -> str:
        stash: list[str] = []

        def keep(fragment: str) -> str:
            stash.append(fragment)
            return f"\x00{len(stash) - 1}\x00"

        def code_span(m: re.Match) -> str:
            code = m.group(2).replace("\n", " ")
            if len(code) > 2 and code.startswith(" ") and code.endswith(" "):
                code = code[1:-1]
            esc = html.escape(code, quote=False)
            target = self.code_link(code)
            if target:
                label = self.code_label(code)
                if label:
                    return keep(
                        f'<a class="ref" href="{html.escape(target)}" title="{esc}">{html.escape(label)}</a>'
                    )
                return keep(f'<a class="ref" href="{html.escape(target)}"><code>{esc}</code></a>')
            if len(code) > 24:
                # Let long paths and identifiers wrap at natural joints on small screens.
                esc = re.sub(r"([/._])", r"\1<wbr>", esc)
            return keep(f"<code>{esc}</code>")

        text = re.sub(r"(`+)(.+?)\1", code_span, text, flags=re.S)
        text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|<>~])", lambda m: keep(html.escape(m.group(1))), text)
        text = re.sub(r"<(https?://[^\s>]+)>", lambda m: keep(self._link_open(m.group(1)) + html.escape(m.group(1)) + "</a>"), text)
        text = html.escape(text, quote=False)

        def link(m: re.Match) -> str:
            label, url = m.group(1), html.unescape(m.group(2))
            return keep(self._link_open(url)) + label + keep("</a>")

        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+&quot;[^&]*&quot;)?\)", link, text)
        text = re.sub(
            r"(?<![\w/\"'=])(https?://[^\s<)\x00]+[^\s<).,;:!?\x00])",
            lambda m: keep(self._link_open(m.group(1)) + m.group(1) + "</a>"),
            text,
        )
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<![\w_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![\w_])", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"(?: {2,}|\\)\n", "<br>\n", text)
        for _ in range(3):
            if "\x00" not in text:
                break
            text = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], text)
        return text

    def _link_open(self, url: str) -> str:
        href = self.resolve_link(url)
        external = href.startswith(("http://", "https://")) and "gamedev-skills.github.io" not in href
        rel = ' rel="noopener"' if external else ""
        return f'<a href="{html.escape(href)}"{rel}>'


def split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, buf, in_code, k = [], [], False, 0
    while k < len(s):
        c = s[k]
        if c == "\\" and k + 1 < len(s) and s[k + 1] == "|":
            buf.append("\\|")
            k += 2
            continue
        if c == "`":
            in_code = not in_code
        if c == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(c)
        k += 1
    cells.append("".join(buf).strip())
    return cells


# --------------------------------------------------------------------------- #
# Code blocks and highlighting
# --------------------------------------------------------------------------- #

LANG_ALIASES = {
    "js": "javascript", "javascript": "javascript", "ts": "javascript", "typescript": "javascript",
    "mjs": "javascript", "jsx": "javascript", "tsx": "javascript",
    "cs": "csharp", "csharp": "csharp", "c#": "csharp",
    "cpp": "cpp", "c++": "cpp", "c": "cpp", "h": "cpp", "hpp": "cpp",
    "py": "python", "python": "python", "python3": "python",
    "gd": "gdscript", "gdscript": "gdscript", "gdshader": "glsl",
    "lua": "lua", "luau": "lua",
    "sh": "bash", "bash": "bash", "shell": "bash", "zsh": "bash", "console": "bash",
    "bat": "bat", "cmd": "bat", "powershell": "bash", "ps1": "bash",
    "glsl": "glsl", "hlsl": "glsl", "shader": "glsl", "wgsl": "glsl",
    "rust": "rust", "rs": "rust", "go": "go", "golang": "go",
    "ini": "ini", "toml": "ini", "cfg": "ini",
    "yaml": "yaml", "yml": "yaml", "json": "json", "jsonc": "json",
    "xml": "xml", "html": "xml", "svg": "xml",
}

LANG_LABELS = {
    "javascript": "JavaScript", "csharp": "C#", "cpp": "C++", "python": "Python",
    "gdscript": "GDScript", "lua": "Lua", "bash": "Shell", "bat": "Batch", "glsl": "Shader",
    "rust": "Rust", "go": "Go", "ini": "Config", "yaml": "YAML", "json": "JSON", "xml": "Markup",
    "yarn": "Yarn", "ink": "Ink", "text": "Text",
}

_KW = {
    "gdscript": "if elif else for while match when break continue pass return class class_name extends "
                "is in as self signal func static const enum var await preload breakpoint super and or "
                "not true false null void PI TAU INF NAN",
    "python": "False None True and as assert async await break class continue def del elif else except "
              "finally for from global if import in is lambda nonlocal not or pass raise return try "
              "while with yield self match case print",
    "javascript": "break case catch class const continue debugger default delete do else export extends "
                  "finally for function if import in instanceof let new return super switch this throw "
                  "try typeof var void while with yield async await of static get set from as null "
                  "undefined true false interface type enum implements readonly",
    "csharp": "abstract as base bool break byte case catch char checked class const continue decimal "
              "default delegate do double else enum event explicit extern false finally fixed float for "
              "foreach goto if implicit in int interface internal is lock long namespace new null object "
              "operator out override params private protected public readonly ref return sbyte sealed "
              "short sizeof stackalloc static string struct switch this throw true try typeof uint ulong "
              "unchecked unsafe ushort using virtual void volatile while var async await partial get set "
              "value nameof record init yield where",
    "cpp": "auto bool break case catch char class const constexpr continue default delete do double else "
           "enum explicit extern false float for friend if inline int long mutable namespace new nullptr "
           "operator private protected public return short signed sizeof static struct switch template "
           "this throw true try typedef typename union unsigned using virtual void volatile while "
           "override final uint8 uint16 uint32 int32 int64 float32",
    "lua": "and break do else elseif end false for function goto if in local nil not or repeat return "
           "then true until while type export continue self",
    "glsl": "attribute const uniform varying in out inout layout break continue do for while if else "
            "discard return void bool int uint float double vec2 vec3 vec4 ivec2 ivec3 ivec4 mat2 mat3 "
            "mat4 sampler2D samplerCube struct true false precision highp mediump lowp float2 float3 "
            "float4 half half3 half4 shader_type render_mode instance global source_color",
    "rust": "as async await break const continue crate dyn else enum extern false fn for if impl in let "
            "loop match mod move mut pub ref return self Self static struct super trait true type unsafe "
            "use where while",
    "go": "break case chan const continue default defer else fallthrough for func go goto if import "
          "interface map package range return select struct switch type var true false nil",
    "bash": "if then else elif fi for in do done while until case esac function return export local "
            "set unset exit cd source echo",
    "json": "true false null",
    "yaml": "true false null yes no on off",
}
KEYWORDS = {lang: set(words.split()) for lang, words in _KW.items()}

_NUM = r"\b(?:0x[0-9a-fA-F_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?[fFuUlLdD]?)\b"
_DQ = r'"(?:\\.|[^"\\\n])*"'
_SQ = r"'(?:\\.|[^'\\\n])*'"

_SPECS: dict[str, list[tuple[str, str]]] = {
    "gdscript": [("c", r"#[^\n]*"), ("s", r'"""[\s\S]*?"""'), ("s", r'[&^]?' + _DQ), ("s", _SQ),
                 ("a", r"@\w+"), ("v", r"\$[\w/]+|%\w+"), ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "python": [("c", r"#[^\n]*"), ("s", r'[rbfu]?"""[\s\S]*?"""'), ("s", r"[rbfu]?'''[\s\S]*?'''"),
               ("s", r"[rbfu]?" + _DQ), ("s", r"[rbfu]?" + _SQ), ("a", r"@[\w.]+"), ("n", _NUM),
               ("w", r"\b[A-Za-z_]\w*\b")],
    "javascript": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("s", r"`(?:\\.|[^`\\])*`"),
                   ("s", _DQ), ("s", _SQ), ("n", _NUM), ("w", r"\b[A-Za-z_$][\w$]*\b")],
    "csharp": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("s", r'\$?@?' + _DQ), ("s", _SQ),
               ("a", r"\[(?:[A-Z]\w*)(?:\([^\]\n]*\))?\]"), ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "cpp": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("a", r"^\s*#\s*\w+"), ("s", r'(?:TEXT\()?' + _DQ),
            ("s", _SQ), ("a", r"\b(?:UCLASS|UPROPERTY|UFUNCTION|USTRUCT|UENUM|GENERATED_BODY)\b"),
            ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "lua": [("c", r"--\[\[[\s\S]*?\]\]"), ("c", r"--[^\n]*"), ("s", r"\[\[[\s\S]*?\]\]"), ("s", _DQ),
            ("s", _SQ), ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "glsl": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("a", r"^\s*#\s*\w+"), ("s", _DQ),
             ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "rust": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("a", r"#!?\[[^\]\n]*\]"), ("s", _DQ),
             ("f", r"\b\w+!"), ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "go": [("c", r"/\*[\s\S]*?\*/"), ("c", r"//[^\n]*"), ("s", r"`[^`]*`"), ("s", _DQ), ("s", _SQ),
           ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "bash": [("c", r"(?:(?<=\s)|^)#[^\n]*"), ("s", _DQ), ("s", _SQ), ("v", r"\$\{[^}\n]*\}|\$\w+|\$[@#?*!$]"),
             ("a", r"(?:(?<=\s)|^)--?[A-Za-z][\w-]*"), ("w", r"\b[A-Za-z_][\w.-]*\b")],
    "bat": [("c", r"^\s*(?i:rem\b|::)[^\n]*"), ("s", _DQ), ("v", r"%\w+%")],
    "ini": [("c", r"^\s*[;#][^\n]*"), ("t", r"^\s*\[[^\]\n]+\]"), ("k", r"^\s*[\w.\-/\"]+(?=\s*=)"),
            ("s", _DQ), ("s", _SQ), ("n", _NUM)],
    "yaml": [("c", r"(?:(?<=\s)|^)#[^\n]*"), ("k", r"^\s*-?\s*[\w.\-\"']+(?=\s*:)"), ("s", _DQ), ("s", _SQ),
             ("n", _NUM), ("w", r"\b[A-Za-z_]\w*\b")],
    "json": [("k", _DQ + r"(?=\s*:)"), ("s", _DQ), ("n", r"-?" + _NUM), ("w", r"\b[a-z]+\b")],
    "xml": [("c", r"<!--[\s\S]*?-->"), ("k", r"</?[\w:.-]+|/?>"), ("a", r"(?<=\s)[\w:.-]+(?==)"), ("s", _DQ), ("s", _SQ)],
}

_COMPILED = {
    lang: re.compile("|".join(f"(?P<{kind}{k}>{pat})" for k, (kind, pat) in enumerate(spec)), re.M)
    for lang, spec in _SPECS.items()
}


def highlight(code: str, lang: str) -> str:
    rx = _COMPILED.get(lang)
    if rx is None:
        return html.escape(code, quote=False)
    keywords = KEYWORDS.get(lang, set())
    out: list[str] = []
    pos = 0
    for m in rx.finditer(code):
        if m.start() > pos:
            out.append(html.escape(code[pos:m.start()], quote=False))
        kind = (m.lastgroup or "x")[0]
        tok = m.group(0)
        esc = html.escape(tok, quote=False)
        if kind == "w":
            nxt = code[m.end():m.end() + 2].lstrip()
            if tok in keywords:
                cls = "k"
            elif nxt.startswith("("):
                cls = "f"
            elif tok[:1].isupper() and lang not in ("bash", "yaml", "json"):
                cls = "t"
            else:
                cls = ""
            out.append(f'<span class="tk-{cls}">{esc}</span>' if cls else esc)
        else:
            out.append(f'<span class="tk-{kind}">{esc}</span>')
        pos = m.end()
    out.append(html.escape(code[pos:], quote=False))
    return "".join(out)


def code_block(code: str, lang: str) -> str:
    raw = (lang or "").lower()
    key = LANG_ALIASES.get(raw, raw or "text")
    label = LANG_LABELS.get(key, raw.capitalize() if raw else "Text")
    body = highlight(code.rstrip("\n"), key)
    return (
        f'<figure class="code"><figcaption><span>{html.escape(label)}</span>'
        '<button class="copy" type="button" data-copy-code>'
        '<svg aria-hidden="true" viewBox="0 0 16 16"><use href="#i-copy"/></svg>'
        '<span>Copy</span></button></figcaption>'
        f'<pre><code class="lang-{html.escape(key)}">{body}</code></pre></figure>'
    )
