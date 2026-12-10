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


def parse(text: str, voice_commands: dict) -> list[Token]:
    if not text.strip():
        return []
    if not voice_commands:
        return [TypeText(text)]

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
