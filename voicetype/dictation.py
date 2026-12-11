"""Light post-processing on transcribed text/tokens before typing:
- stutter/repeated-word removal ("saya saya mau" -> "saya mau")
- auto-capitalizing the start of each sentence across chunks
"""
import re

from .commands import Token, TypeText, PressKey

_SENTENCE_END_KEYS = {"enter", ".", "!", "?"}


def remove_stutter(text: str) -> str:
    """Collapses an immediately-repeated word (hesitation/stutter) down to
    one occurrence, e.g. "saya saya mau" -> "saya mau". Case-insensitive
    so "Saya saya" also collapses; keeps the first occurrence's casing."""
    return re.sub(r"\b(\w+)\b(?:[\s,]+\1\b)+", r"\1", text, flags=re.IGNORECASE)


def apply_capitalization(tokens: list[Token], capitalize_next: bool) -> tuple[list[Token], bool]:
    """Capitalizes the first letter typed after a sentence boundary
    (start of session, or a prior ".", "!", "?", Enter). Works across
    streaming chunks via the `capitalize_next` flag the caller threads
    through calls. Returns (possibly-modified tokens, new capitalize_next)."""
    out: list[Token] = []
    need_cap = capitalize_next

    for token in tokens:
        if isinstance(token, TypeText):
            text = token.text
            if need_cap:
                lead = len(text) - len(text.lstrip())
                if lead < len(text):
                    text = text[:lead] + text[lead].upper() + text[lead + 1:]
                    need_cap = False
            out.append(TypeText(text))

            tail = text.rstrip()
            if tail:
                need_cap = tail[-1] in ".!?"
        else:
            out.append(token)
            if token.key.lower() in _SENTENCE_END_KEYS:
                need_cap = True

    return out, need_cap
