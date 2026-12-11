"""Injects keystrokes into whatever application currently has focus."""
from pynput.keyboard import Controller, Key

from .commands import Token, TypeText, PressKey

_controller = Controller()

_KEY_MAP = {
    "enter": Key.enter,
    "space": Key.space,
    "tab": Key.tab,
    "backspace": Key.backspace,
}


def execute(tokens: list[Token]) -> None:
    for token in tokens:
        if isinstance(token, TypeText):
            _controller.type(token.text)
        elif isinstance(token, PressKey):
            _press(token.key)


# Keys that delete rather than insert - not counted for undo, since
# backspacing them further would delete unrelated, earlier text.
_DELETE_KEYS = {"backspace", "ctrl+backspace"}


def count_typed_chars(tokens: list[Token]) -> int:
    """How many characters/keypresses `execute(tokens)` actually inserted -
    used to undo exactly one chunk with that many Backspace presses."""
    total = 0
    for token in tokens:
        if isinstance(token, TypeText):
            total += len(token.text)
        elif isinstance(token, PressKey) and token.key.lower() not in _DELETE_KEYS:
            total += 1
    return total


def undo_chars(count: int) -> None:
    for _ in range(count):
        _controller.press(Key.backspace)
        _controller.release(Key.backspace)


def _press(key_spec: str) -> None:
    """key_spec is either a single key name ("enter"), a literal character
    ("."), or a combo like "ctrl+backspace"."""
    parts = key_spec.lower().split("+")
    keys = [_resolve_key(p) for p in parts]

    for k in keys:
        _controller.press(k)
    for k in reversed(keys):
        _controller.release(k)


def _resolve_key(name: str):
    name = name.strip()
    if name in _KEY_MAP:
        return _KEY_MAP[name]
    if name == "ctrl":
        return Key.ctrl
    if name == "alt":
        return Key.alt
    if name == "shift":
        return Key.shift
    # fall back to a literal character (e.g. ".", ",", "?")
    return name
