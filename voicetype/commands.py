"""Parses transcribed text into a sequence of (literal_text | special_action) tokens.

Voice commands are matched as whole words/phrases, case-insensitive, anywhere in
the utterance, e.g. saying "tulis halo EO" produces: type "tulis halo" then press Enter.
"""
import re
from dataclasses import dataclass
from typing import Union

SPECIAL_KEYS = {"enter", "space", "tab", "backspace"}


@dataclass
class TypeText:
    text: str


@dataclass
class PressKey:
    key: str  # e.g. "enter", "ctrl+backspace"


Token = Union[TypeText, PressKey]


def _build_pattern(voice_commands: dict) -> re.Pattern:
    # Longest phrases first so "hapus kata" matches before a lone "hapus" would.
    phrases = sorted(voice_commands.keys(), key=len, reverse=True)
    escaped = [re.escape(p) for p in phrases]
    pattern = r"\b(" + "|".join(escaped) + r")\b"
    return re.compile(pattern, re.IGNORECASE)


def _normalize_for_matching(text: str) -> str:
    """Undoes two common ASR quirks that break an otherwise exact,
    case-insensitive phrase match:
    - Short spoken words like "eo"/"hh" often come back formatted as an
      initialism with periods ("E.O.", "H.H."); strip periods between
      consecutive single letters so "E.O." reads as "EO" again.
    - Multiple/irregular spaces between words collapse to one.
    parse() uses this normalized text for everything (matching AND the
    literal segments it types), so there's no original-text slicing to
    keep in sync."""
    normalized = re.sub(r"\b(?:[A-Za-z]\.){2,}", lambda m: m.group(0).replace(".", ""), text)
    return re.sub(r" {2,}", " ", normalized)


def parse(text: str, voice_commands: dict) -> list[Token]:
    if not text.strip():
        return []
    if not voice_commands:
        return [TypeText(text)]

    text = _normalize_for_matching(text)
    pattern = _build_pattern(voice_commands)
    tokens: list[Token] = []
    pos = 0

    for match in pattern.finditer(text):
        literal = text[pos:match.start()]
        if literal.strip():
            tokens.append(TypeText(_clean(literal)))
        action = voice_commands[match.group(0).lower()]
        tokens.append(PressKey(str(action)))
        pos = match.end()

    tail = text[pos:]
    if tail.strip():
        tokens.append(TypeText(_clean(tail)))

    return tokens


def _clean(segment: str) -> str:
    return re.sub(r"\s+", " ", segment).strip() + " "


def split_dangling_prefix(text: str, voice_commands: dict) -> tuple[str, str]:
    """Streaming chunks are cut on brief pauses, which can land right in
    the middle of a multi-word voice command (e.g. the chunk ends in
    "... hh" right before the user says "enter"). If the tail of `text`
    is a strict prefix of some multi-word command phrase, split it off so
    the caller can hold it back and prepend it to the next chunk instead
    of typing it out literally. Returns (text_without_prefix, prefix); if
    nothing looks like a dangling prefix, prefix is ""."""
    phrases = [p.lower() for p in voice_commands if " " in p]
    words = text.split()
    if not phrases or not words:
        return text, ""

    max_prefix_words = max(len(p.split()) for p in phrases) - 1
    for n in range(min(max_prefix_words, len(words)), 0, -1):
        candidate = " ".join(words[-n:]).lower().strip(".,!?")
        if any(phrase != candidate and phrase.startswith(candidate + " ") for phrase in phrases):
            remaining = " ".join(words[:-n])
            prefix = " ".join(words[-n:])
            return remaining, prefix

    return text, ""
