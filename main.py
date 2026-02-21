import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from PyQt6.QtWidgets import QApplication
import config
import audio
from hotkey import HotkeyListener
from ui.tray import SoundskiTray


def _merge_detected_sinks(cfg: dict) -> None:
    try:
        detected = audio.get_sinks()
    except Exception:
        return
    known = {s["pactl_name"] for s in cfg["sinks"]}
    for d in detected:
        if d["pactl_name"] not in known:
            cfg["sinks"].append({
                "pactl_name": d["pactl_name"],
                "label": d["pactl_name"],
                "enabled": True,
            })


def main():
    qt_app = QApplication(sys.argv)
    qt_app.setQuitOnLastWindowClosed(False)

    # Drive Qt's event loop from GLib's main loop
    GLib.timeout_add(10, lambda: (qt_app.processEvents(), True)[1])

    cfg = config.load()
    _merge_detected_sinks(cfg)
    config.save(cfg)

    def on_config_saved(new_cfg: dict) -> None:
        tray.set_config(new_cfg)
        listener.update(new_cfg.get("hotkey", "<ctrl>+<shift>+s"))

    def on_quit() -> None:
        Gtk.main_quit()

    tray = SoundskiTray(cfg, on_quit=on_quit, on_settings_saved=on_config_saved)

    def on_hotkey() -> None:
        GLib.idle_add(tray.cycle_sink)

    listener = HotkeyListener(cfg.get("hotkey", "<ctrl>+<shift>+s"), on_hotkey)
    listener.start()

    Gtk.main()


if __name__ == "__main__":
    main()
