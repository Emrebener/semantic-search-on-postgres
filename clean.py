"""Remove the answers that leaked into the benchmark.

Stack Exchange used to paste a banner into posts closed as duplicates:

    > **Possible Duplicate:**   >  Title of the other question The post itself...

332 posts still carry one, and the quoted title is often a test query, word for
word. Any search that reads the body would find the match by reading the answer.

The dataset has lost its line breaks, so nothing marks where the quoted title
stops and the post starts. Most quoted titles exist in the dataset, which gives
the cut-off point. For the others, guess.
"""

import re

BANNER = re.compile(r"^\W*possible duplicates?:\W*", re.IGNORECASE)
NEXT_TITLE = re.compile(r"^.{0,200}?\s{3}>\s+")
FALLBACK_WORDS = 8


def letters(text: str) -> str:
    """Only letters and digits, because quoted titles differ in punctuation."""
    return "".join(ch for ch in text.lower() if ch.isalnum())


def strip_banner(body: str, titles: set[str]) -> str:
    """`body` without its banner. `titles` holds every known title, as `letters`."""
    banner = BANNER.match(body)
    if not banner:
        return body
    rest = body[banner.end() :]

    # A banner can quote several titles. All but the last end at the next '>'.
    while another := NEXT_TITLE.match(rest):
        rest = rest[another.end() :]

    end = known_title_end(rest, titles) or guessed_title_end(rest)
    return rest[end:].lstrip(" ?.!)\"'") or rest


def known_title_end(text: str, titles: set[str]) -> int:
    """Where the longest known title at the start of `text` ends, or 0."""
    end, seen = 0, ""
    for position, ch in enumerate(text[:300], start=1):
        if ch.isalnum():
            seen += ch.lower()
            at_word_end = not text[position : position + 1].isalnum()
            if at_word_end and seen in titles:
                end = position
    return end


def guessed_title_end(text: str) -> int:
    """Up to the first question mark, or a title's worth of words."""
    question_mark = text.find("? ", 0, 150)
    if question_mark != -1:
        return question_mark + 1
    return len(" ".join(text.split(" ")[:FALLBACK_WORDS]))
