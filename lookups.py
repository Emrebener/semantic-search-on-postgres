"""Exact lookups: queries for a command-line flag or an error message.

The benchmark's own queries are nearly all plain-language questions, so they say
little about exact matches. These are made from the questions themselves: take a
flag or an error line that only a few posts contain, search for it, and count
the posts that contain it as correct.

This favours keyword search by design. It shows how often vectors miss an exact
match, not which search is better overall, so never average it with the rest.
"""

import hashlib
import re
from collections import defaultdict

FLAG = re.compile(r"(?<![\w-])--[a-z][a-z0-9]*(?:-[a-z0-9]+)*(?![\w-])")
# Switches from pasted ./configure output. Nobody searches for those.
CONFIGURE = ("--enable", "--disable", "--with", "--without")
# A line of terminal output such as "rm: cannot remove `x': Permission denied".
PROGRAM = re.compile(r"^[\w./\[(-]+:")
PROBLEM = re.compile(
    r"\b(error|cannot|can't|failed|denied|not found|invalid|unable|no such|refused|timed out)\b",
    re.IGNORECASE,
)
PER_KIND = 200
MOST_POSTS = 5


def flags(body: str) -> set[str]:
    return {f for f in FLAG.findall(body) if len(f) >= 8 and not f.startswith(CONFIGURE)}


def errors(body: str) -> set[str]:
    # The dataset lost its line breaks, but the indentation of code survived.
    lines = (line.strip() for line in re.split(r"\s{4,}", body))
    return {
        line
        for line in lines
        if 4 <= len(line.split()) <= 14 and PROGRAM.match(line) and PROBLEM.search(line)
    }


def pick(found: dict[str, set[int]]) -> list[tuple[str, set[int]]]:
    """A fixed pseudo-random sample, so that nobody chose the examples by hand."""
    rare = [(text, posts) for text, posts in found.items() if len(posts) <= MOST_POSTS]
    rare.sort(key=lambda item: hashlib.md5(item[0].encode()).digest())
    return rare[:PER_KIND]


def build(questions: list[tuple[int, str, str]]) -> list[tuple[str, str, set[int]]]:
    """(kind, query text, ids of the posts that contain it)."""
    with_flag, with_error = defaultdict(set), defaultdict(set)
    for id, title, body in questions:
        for flag in flags(f"{title} {body}"):
            with_flag[flag].add(id)
        for error in errors(body):
            with_error[error].add(id)
    return [("flag", f"What does {flag} do?", posts) for flag, posts in pick(with_flag)] + [
        ("error", error, posts) for error, posts in pick(with_error)
    ]
