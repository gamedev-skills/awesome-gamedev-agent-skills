#!/usr/bin/env python3
"""Check fresh NUnit 3 XML from Unity's Test Runner. Python 3.10+, standard library."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def inspect_results(file: Path, required: list[str]) -> dict:
    root = ET.parse(file).getroot()
    if root.tag != "test-run":
        raise ValueError("expected NUnit 3 <test-run> XML (not a JUnit report)")
    cases = list(root.iter("test-case"))
    counts = Counter()
    passed = set()
    problems = []
    for case in cases:
        name = case.get("fullname") or case.get("name") or "(unnamed test)"
        outcome = case.get("result", "").split(":", 1)[0]
        counts[outcome] += 1
        if outcome == "Passed":
            passed.add(name)
        elif outcome != "Skipped":
            detail = case.findtext("failure/message") or case.findtext("reason/message") or "no message"
            problems.append(f"{name} ({outcome or 'unknown result'}): {detail.strip()}")
    if root.get("result") != "Passed":
        problems.append(f"run result: {root.get('result', 'missing')}")
    if not counts["Passed"]:
        problems.append("no test case passed")
    for attribute, actual in (("total", len(cases)), ("passed", counts["Passed"]),
                              ("failed", counts["Failed"]), ("skipped", counts["Skipped"])):
        if attribute in root.attrib and int(root.attrib[attribute]) != actual:
            problems.append(f"{attribute} count differs from the test cases")
    for name in sorted(set(required) - passed):
        problems.append(f"required test did not pass: {name}")
    return {"ok": not problems, "total": len(cases), "passed": counts["Passed"],
            "failed": counts["Failed"], "skipped": counts["Skipped"], "problems": problems}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--require", action="append", default=[], metavar="FULLNAME",
                        help="require this exact test case to have passed (repeatable)")
    parser.add_argument("--json", action="store_true", help="write a JSON summary")
    args = parser.parse_args()
    try:
        report = inspect_results(args.file, args.require)
    except (OSError, ET.ParseError, ValueError) as exc:
        print(f"Cannot read test results: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("{total} tests, {passed} passed, {failed} failed, {skipped} skipped".format(**report))
        for problem in report["problems"]:
            print("  -", problem)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
