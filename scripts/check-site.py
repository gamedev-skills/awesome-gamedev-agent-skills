"""Verify the generated site: unique titles/descriptions, canonical correctness."""
from __future__ import annotations

import re
import sys
from collections import Counter
from html import unescape
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
BASE = (
    sys.argv[2]
    if len(sys.argv) > 2
    else "https://gamedev-skills.github.io/awesome-gamedev-agent-skills"
).rstrip("/")

title_re = re.compile(r"<title>(.*?)</title>", re.S)
desc_re = re.compile(r'<meta name="description" content="(.*?)">', re.S)
canon_re = re.compile(r'<link rel="canonical" href="(.*?)">')

pages = sorted(OUT.rglob("index.html"))
titles, descs, problems = [], [], []
canons = set()

for p in pages:
    t = title_re.search(html := p.read_text(encoding="utf-8"))
    d = desc_re.search(html)
    c = canon_re.search(html)
    rel = p.relative_to(OUT).parent.as_posix()
    expect = f"{BASE}/" if rel == "." else f"{BASE}/{rel}/"

    # Measure rendered text. A quoted title can contain several six-byte &quot; entities.
    title = unescape(t.group(1)).strip() if t else ""
    description = unescape(d.group(1)).strip() if d else ""
    if not title:
        problems.append(f"{rel}: missing title")
    else:
        titles.append(title)
    if not description:
        problems.append(f"{rel}: missing description")
    else:
        descs.append(description)
        if len(description) > 165:
            problems.append(f"{rel}: description {len(description)} chars (>165)")
    if not c:
        problems.append(f"{rel}: missing canonical")
    else:
        canonical = unescape(c.group(1))
        canons.add(canonical)
        if canonical != expect:
            problems.append(f"{rel}: canonical {canonical!r} != {expect!r}")
    if 'lang="en"' not in html:
        problems.append(f"{rel}: missing lang attribute")
    if 'class="skip"' not in html:
        problems.append(f"{rel}: missing skip link")

print(f"pages checked: {len(pages)}")
print(f"unique titles: {len(set(titles))}/{len(titles)}")
print(f"unique descriptions: {len(set(descs))}/{len(descs)}")

for label, values in (("title", titles), ("description", descs)):
    dupes = [v for v, n in Counter(values).items() if n > 1]
    for v in dupes:
        problems.append(f"duplicate {label}: {v[:80]!r}")

sitemap = (OUT / "sitemap.xml").read_text(encoding="utf-8")
locs = re.findall(r"<loc>(.*?)</loc>", sitemap)
print(f"sitemap urls: {len(locs)} (unique {len(set(locs))})")
if len(set(locs)) != len(locs):
    problems.append("duplicate URLs in sitemap")
missing = canons - set(locs)
if missing:
    problems.append(f"{len(missing)} canonical URLs absent from sitemap")
if not (OUT / "robots.txt").is_file():
    problems.append("robots.txt missing")
for asset in ("styles.css", "site.js", "world.js", "search.json", "assets/art/favicon-32.png", "assets/art/far.png", "assets/art/near.png"):
    if not (OUT / asset).is_file():
        problems.append(f"{asset} missing")

# Every relative link and asset in every generated page must resolve to a file.
link_re = re.compile(r'(?:href|src)="([^"#?]*)(?:[?#][^"]*)?"')
broken: set[str] = set()
code_re = re.compile(r"<(pre|code)[ >].*?</\1>", re.S)  # code samples are text, not links
for p in sorted(OUT.rglob("*.html")):
    for target in link_re.findall(code_re.sub("", p.read_text(encoding="utf-8"))):
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("//"):
            continue
        dest = (p.parent / target).resolve()
        if target.endswith("/") or dest.is_dir():
            dest = dest / "index.html"
        if not dest.is_file():
            broken.add(f"{p.relative_to(OUT).as_posix()} -> {target}")
print(f"internal links checked: {len(broken)} broken")
problems.extend(f"broken link: {b}" for b in sorted(broken))

if problems:
    print(f"\nFAILED — {len(problems)} problem(s):")
    for pr in problems[:30]:
        print(f"  - {pr}")
    sys.exit(1)
print("\nAll checks passed.")
