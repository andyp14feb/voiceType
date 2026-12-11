"""Captures a key combo or mouse-button combo directly from user action,
for the settings window's "Assign" buttons - no typing required."""
import tkinter as tk

from pynput import keyboard, mouse

_MODIFIER_NAMES = {
    keyboard.Key.ctrl_l: "ctrl", keyboard.Key.ctrl_r: "ctrl", keyboard.Key.ctrl: "ctrl",
    keyboard.Key.alt_l: "alt", keyboard.Key.alt_r: "alt", keyboard.Key.alt: "alt",
    keyboard.Key.alt_gr: "alt",
    keyboard.Key.shift_l: "shift", keyboard.Key.shift_r: "shift", keyboard.Key.shift: "shift",
    keyboard.Key.cmd_l: "cmd", keyboard.Key.cmd_r: "cmd", keyboard.Key.cmd: "cmd",
}

_MOUSE_BUTTON_NAMES = {
    mouse.Button.left: "left",
    mouse.Button.right: "right",
    mouse.Button.middle: "middle",
}

_MODIFIER_ORDER = ("ctrl", "alt", "shift", "cmd")


def _key_name(key) -> str:
    try:
        if key.char is not None:
            return key.char.lower()
    except AttributeError:
        pass
    if key in _MODIFIER_NAMES:
        return _MODIFIER_NAMES[key]
    return str(getattr(key, "name", key)).lower()


def _sort_key_names(names):
    def rank(n):
        return (_MODIFIER_ORDER.index(n) if n in _MODIFIER_ORDER else len(_MODIFIER_ORDER), n)
    return sorted(set(names), key=rank)


def format_hotkey_combo(key_names) -> str:
    """pynput GlobalHotKeys format: multi-char names get <>, single chars stay bare."""
    parts = [f"<{n}>" if len(n) > 1 else n for n in _sort_key_names(key_names)]
    return "+".join(parts)


def format_plain_combo(key_names) -> str:
    """Our own plain format (no <>), used for push_to_talk_key / mouse combos."""
    return "+".join(_sort_key_names(key_names))


def _capture_dialog(parent, instruction: str, listener_factory):
    """Shows a modal dialog with `instruction`, runs the given listener
    (a 0-arg callable returning a started pynput Listener plus a way to
    read back the captured names), and returns the captured combo string
    or None if cancelled."""
    top = tk.Toplevel(parent)
    top.title("Assign")
    top.resizable(False, False)
    tk.Label(top, text=instruction, padx=24, pady=24, justify="left").pack()
    cancel_btn = tk.Button(top, text="Batal", command=top.destroy)
    cancel_btn.pack(pady=(0, 16))
    top.grab_set()
    top.transient(parent)

    result = {"value": None}

    def threadsafe_on_done(value):
        # Called from a pynput listener thread - Tk calls must happen on
        # the Tk thread, so marshal the actual widget-touching work via
        # after() instead of calling top.destroy() directly here.
        top.after(0, lambda: _finish(top, result, value))

    listener, get_result, stop = listener_factory(threadsafe_on_done)

    def _poll():
        if not top.winfo_exists():
            stop()
            return
        top.after(50, _poll)

    def on_close():
        stop()
        top.destroy()

    top.protocol("WM_DELETE_WINDOW", on_close)
    cancel_btn.config(command=on_close)
    top.after(50, _poll)

    top.wait_window()
    return result["value"]


def _finish(top, result, value):
    result["value"] = value
    try:
        top.destroy()
    except tk.TclError:
        pass


def capture_hotkey_combo(parent) -> str | None:
    """Captures a keyboard combo for the toggle hotkey. Returns pynput
    HotKey-format string, e.g. "<ctrl>+<alt>+v"."""
    return _capture_key_combo(parent, format_hotkey_combo,
                               "Tekan kombinasi tombol untuk hotkey\n(contoh Ctrl+Alt+V), lalu lepas semua.")


def capture_single_key(parent) -> str | None:
    """Captures a single key for hold-to-talk. Returns plain name, e.g. "space"."""
    return _capture_key_combo(parent, format_plain_combo,
                               "Tekan SATU tombol untuk hold-to-talk\n(contoh Spasi), lalu lepas.",
                               single=True)


def _capture_key_combo(parent, formatter, instruction, single=False):
    def listener_factory(on_done):
        pressed = set()
        max_pressed = set()
        state = {"finished": False}

        def on_press(key):
            if state["finished"]:
                return
            pressed.add(key)
            max_pressed.add(key)
            if single and len(max_pressed) >= 1:
                pass  # wait for release to finalize, same as combo

        def on_release(key):
            if state["finished"]:
                return False
            pressed.discard(key)
            if not pressed and max_pressed:
                state["finished"] = True
                names = [_key_name(k) for k in max_pressed]
                on_done(formatter(names))
                return False  # stop listener

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        return listener, None, listener.stop

    return _capture_dialog(parent, instruction, listener_factory)


def capture_mouse_combo(parent) -> str | None:
    """Captures one or more simultaneously-held mouse buttons. Returns
    plain format, e.g. "left+right"."""
    instruction = "Tekan kombinasi klik mouse\n(contoh klik kiri + kanan bersamaan), lalu lepas semua."

    def listener_factory(on_done):
        pressed = set()
        max_pressed = set()
        state = {"finished": False}

        def on_click(x, y, button, is_pressed):
            if state["finished"] or button not in _MOUSE_BUTTON_NAMES:
                return
            if is_pressed:
                pressed.add(button)
                max_pressed.add(button)
            else:
                pressed.discard(button)
                if not pressed and max_pressed:
                    state["finished"] = True
                    names = [_MOUSE_BUTTON_NAMES[b] for b in max_pressed]
                    on_done(format_plain_combo(names))
                    return False

        listener = mouse.Listener(on_click=on_click)
        listener.start()
        return listener, None, listener.stop

    return _capture_dialog(parent, instruction, listener_factory)
