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
