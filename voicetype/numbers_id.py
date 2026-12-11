"""Converts spoken Indonesian number words in transcribed text into
digits, e.g. "dua ribu dua puluh lima" -> "2025". Also recognizes a
trailing "rupiah" to format the result as currency, e.g.
"lima ribu rupiah" -> "Rp5.000".

Scope: cardinal numbers up to miliar (billions) in everyday dictation
use (counts, ages, prices). Ordinals, fractions, and spoken-time phrases
("jam tiga lewat lima belas") are out of scope for now.
"""
import re

_UNITS = {
    "satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5,
    "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9,
}
_SCALES = {"ribu": 1_000, "juta": 1_000_000, "miliar": 1_000_000_000}
_SE_SCALES = {"seribu": 1_000, "sejuta": 1_000_000, "semiliar": 1_000_000_000}

_NUMBER_WORDS = (
    set(_UNITS) | set(_SCALES) | set(_SE_SCALES)
    | {"nol", "kosong", "sepuluh", "sebelas", "seratus", "belas", "puluh", "ratus"}
)


def _parse_small(tokens: list[str], i: int) -> tuple[int | None, int]:
    """Parses a number below 1000 starting at tokens[i]. Returns
    (value, next_index), or (None, i) if tokens[i] doesn't start one."""
    value = 0
    matched = False

    if i < len(tokens) and tokens[i] == "seratus":
        value += 100
        i += 1
        matched = True
    elif i + 1 < len(tokens) and tokens[i] in _UNITS and tokens[i + 1] == "ratus":
        value += _UNITS[tokens[i]] * 100
        i += 2
        matched = True

    if i < len(tokens):
        if tokens[i] == "sepuluh":
            value += 10
            i += 1
            matched = True
        elif tokens[i] == "sebelas":
            value += 11
            i += 1
            matched = True
        elif i + 1 < len(tokens) and tokens[i] in _UNITS and tokens[i + 1] == "belas":
            value += _UNITS[tokens[i]] + 10
            i += 2
            matched = True
        elif i + 1 < len(tokens) and tokens[i] in _UNITS and tokens[i + 1] == "puluh":
            tens = _UNITS[tokens[i]] * 10
            i += 2
            if i < len(tokens) and tokens[i] in _UNITS:
                tens += _UNITS[tokens[i]]
                i += 1
            value += tens
            matched = True
        elif tokens[i] in _UNITS:
            value += _UNITS[tokens[i]]
            i += 1
            matched = True
        elif tokens[i] in ("nol", "kosong") and not matched:
            value = 0
            i += 1
            matched = True

    return (value, i) if matched else (None, i)


def words_to_number(tokens: list[str]) -> tuple[int | None, int]:
    """Parses as many leading `tokens` as possible into one integer.
    Returns (value, number_of_tokens_consumed); value is None if tokens
    doesn't start with a recognizable number."""
    i = 0
    total = 0
    any_matched = False

    while i < len(tokens):
        if tokens[i] in _SE_SCALES:
            total += _SE_SCALES[tokens[i]]
            i += 1
            any_matched = True
            continue

        val, j = _parse_small(tokens, i)
        if val is None:
            break
        i = j
        any_matched = True

        if i < len(tokens) and tokens[i] in _SCALES:
            total += val * _SCALES[tokens[i]]
            i += 1
        else:
            total += val
            break  # a bare small number ends the sequence (no more scale word follows)

    return (total if any_matched else None, i)


def _format_currency(amount: int) -> str:
    return "Rp" + f"{amount:,}".replace(",", ".")


def convert_number_words(text: str) -> str:
    """Scans `text` for runs of Indonesian number words and replaces each
    with its digit form; a trailing "rupiah" turns the result into a
    formatted "Rp" amount instead of a bare number."""
    words = text.split()
    out: list[str] = []
    i = 0
    while i < len(words):
        bare = words[i].lower().strip(".,!?")
        if bare in _NUMBER_WORDS:
            value, consumed = words_to_number([w.lower().strip(".,!?") for w in words[i:]])
            if value is not None and consumed > 0:
                next_i = i + consumed
                if next_i < len(words) and words[next_i].lower().strip(".,!?") == "rupiah":
                    out.append(_format_currency(value))
                    i = next_i + 1
                else:
                    out.append(str(value))
                    i = next_i
                continue
        out.append(words[i])
        i += 1
    return " ".join(out)
