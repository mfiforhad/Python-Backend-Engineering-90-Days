#!/usr/bin/env python3
"""Dependency-free documentation integrity checks for the course repository."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book"
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$", re.MULTILINE)
FENCE_RE = re.compile(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$")
INLINE_CODE_RE = re.compile(r"(?<!`)`+[^\n`]*`+(?!`)")

# These are learner-created deliverables, not links to course source files.
GENERATED_DELIVERABLES = {
    "docs/architecture.md",
    "docs/load-test-report.md",
    "docs/runbook.md",
}


def strip_code(text: str) -> str:
    text = FENCE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", text)


def slug(text: str) -> str:
    text = re.sub(r"[`*_~]", "", text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    # GitHub heading slugs preserve repeated whitespace as repeated hyphens.
    return re.sub(r"\s", "-", text.strip())


def validate_markdown(path: Path) -> list[str]:
    errors: list[str] = []
    original = path.read_text(encoding="utf-8")
    relative = path.relative_to(ROOT)
    fences = len(re.findall(r"^\s*(?:`{3,}|~{3,})", original, re.MULTILINE))
    if fences % 2:
        errors.append(f"{relative}: odd fenced-code delimiter count ({fences})")

    prose = strip_code(original)
    opening_details = len(re.findall(r"<details\b[^>]*>", prose, re.IGNORECASE))
    closing_details = len(re.findall(r"</details\s*>", prose, re.IGNORECASE))
    if opening_details != closing_details:
        errors.append(
            f"{relative}: unbalanced <details> tags "
            f"({opening_details} open, {closing_details} close)"
        )

    for target in LINK_RE.findall(prose):
        target = target.strip().split()[0].strip("<>")
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or target.startswith(("mailto:", "tel:")):
            continue
        dest = unquote(parts.path)
        if dest in GENERATED_DELIVERABLES:
            continue
        dest_path = path if not dest else (path.parent / dest).resolve()
        try:
            dest_path.relative_to(ROOT)
        except ValueError:
            errors.append(f"{relative}: link escapes repository: {target}")
            continue
        if not dest_path.exists():
            errors.append(f"{relative}: missing link target: {target}")
            continue
        if parts.fragment and dest_path.suffix.lower() == ".md":
            destination_text = strip_code(dest_path.read_text(encoding="utf-8"))
            anchors = {slug(match.group(1)) for match in HEADING_RE.finditer(destination_text)}
            if unquote(parts.fragment) not in anchors:
                errors.append(f"{relative}: missing heading anchor: {target}")
    return errors


def validate_decks() -> list[str]:
    errors: list[str] = []
    for deck in sorted((BOOK / "revision").glob("*.tsv")):
        rows = [line for line in deck.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not rows:
            errors.append(f"{deck.relative_to(ROOT)}: empty deck")
            continue
        ids: list[str] = []
        for number, row in enumerate(rows[1:], start=2):
            cells = row.split("\t")
            if len(cells) < 3:
                errors.append(f"{deck.relative_to(ROOT)}:{number}: expected at least 3 TSV columns")
                continue
            ids.append(cells[0].strip())
        if len(ids) != len(set(ids)):
            errors.append(f"{deck.relative_to(ROOT)}: duplicate card IDs")
    return errors


def main() -> int:
    markdown = sorted(BOOK.rglob("*.md")) + sorted((ROOT / "docs").glob("*.md"))
    errors: list[str] = []
    for path in markdown:
        errors.extend(validate_markdown(path))
    errors.extend(validate_decks())
    if errors:
        print("\n".join(errors))
        print(f"Documentation validation failed: {len(errors)} issue(s)")
        return 1
    print(
        f"Documentation validation passed: {len(markdown)} Markdown files; "
        "revision TSV IDs unique."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
