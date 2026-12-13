#!/usr/bin/env python3
"""Decide whether a social-post PR may be auto-published.

Usage: social_guard.py <changed file> [<changed file> ...]
Prints reasons and exits 1 if the PR needs 민준's own approval, 0 if it may
auto-merge. A PR is auto-safe only when ALL of these hold:
  - it touches only _social/, _posts/ and assets/img/social/
  - every _social file says `risk: auto` and `status: approved`
  - no changed text file matches a built-in pattern (email, phone, IP,
    Korean resident number) or a term in SNS_REVIEW_KEYWORDS
    (comma-separated, kept as a repo secret so names never sit in this
    public repo)
"""
import os
import pathlib
import re
import sys

import yaml

ALLOWED = ("_social/", "_posts/", "assets/img/social/")
PATTERNS = {
    "email address": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone number": re.compile(r"(?<!\d)01[016789][- .]?\d{3,4}[- .]?\d{4}(?!\d)"),
    "IP address": re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"),
    "resident number": re.compile(r"(?<!\d)\d{6}-?[1-4]\d{6}(?!\d)"),
}


def front_matter(text):
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    return (yaml.safe_load(parts[1]) or {}) if len(parts) >= 3 else {}


def main(files):
    keywords = [k.strip().lower() for k in os.environ.get("SNS_REVIEW_KEYWORDS", "").split(",") if k.strip()]
    reasons = []
    if not any(f.startswith("_social/") for f in files):
        reasons.append("no _social file in this PR")
    for name in files:
        if not name.startswith(ALLOWED):
            reasons.append(f"{name}: outside social paths")
            continue
        path = pathlib.Path(name)
        if not path.exists() or path.suffix.lower() not in (".md", ".markdown", ".yml", ".yaml"):
            continue
        text = path.read_text(encoding="utf-8")
        if name.startswith("_social/"):
            meta = front_matter(text)
            if meta.get("risk") != "auto":
                reasons.append(f"{name}: risk is {meta.get('risk')!r}, not 'auto'")
            if meta.get("status") != "approved":
                reasons.append(f"{name}: status is {meta.get('status')!r}")
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                reasons.append(f"{name}: contains {label}")
        lowered = text.lower()
        hits = sum(1 for k in keywords if k in lowered)
        if hits:
            reasons.append(f"{name}: matches {hits} review keyword(s)")
    for r in reasons:
        print(r)
    print("REVIEW" if reasons else "AUTO")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
