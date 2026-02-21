import gi
gi.require_version("AppIndicator3", "0.1")
gi.require_version("Gtk", "3.0")
gi.require_version("Notify", "0.7")
from gi.repository import AppIndicator3, Gtk, Notify

import audio
import config

APPID = "soundski"


def _enabled_sinks(cfg: dict) -> list[dict]:
    return [s for s in cfg["sinks"] if s.get("enabled", True)]


class SoundskiTray:
    def __init__(self, cfg: dict, on_quit=None, on_settings_saved=None):
        self._cfg = cfg
        self._on_quit = on_quit
        self._on_settings_saved = on_settings_saved
        self._settings_win = None

        Notify.init(APPID)

        self._indicator = AppIndicator3.Indicator.new(
            APPID,
            "audio-headphones",
            AppIndicator3.IndicatorCategory.HARDWARE,
        )
        self._indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self._build_menu()

    def set_config(self, cfg: dict) -> None:
        self._cfg = cfg
        self._build_menu()

    def _build_menu(self) -> None:
        menu = Gtk.Menu()

        header = Gtk.MenuItem(label=self._current_label())
        header.set_sensitive(False)
        menu.append(header)
        menu.append(Gtk.SeparatorMenuItem())

        for i, sink in enumerate(self._cfg["sinks"]):
            if not sink.get("enabled", True):
                continue
            item = Gtk.MenuItem(label=sink.get("label", sink["pactl_name"]))
            item.connect("activate", lambda _w, ix=i: self._switch_to_index(ix))
            menu.append(item)

        menu.append(Gtk.SeparatorMenuItem())

        settings_item = Gtk.MenuItem(label="Settings\u2026")
        settings_item.connect("activate", lambda _w: self._open_settings())
        menu.append(settings_item)

        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", lambda _w: self._quit())
        menu.append(quit_item)

        menu.show_all()
        self._indicator.set_menu(menu)

    def _current_label(self) -> str:
        enabled = _enabled_sinks(self._cfg)
        if not enabled:
            return "No sinks configured"
        idx = self._cfg.get("current_index", 0)
        sinks = self._cfg["sinks"]
        if 0 <= idx < len(sinks) and sinks[idx].get("enabled", True):
            return sinks[idx].get("label", sinks[idx]["pactl_name"])
        return enabled[0].get("label", enabled[0]["pactl_name"])

    def cycle_sink(self) -> None:
        enabled = _enabled_sinks(self._cfg)
        if len(enabled) < 2:
            return

        current_idx = self._cfg.get("current_index", 0)
        sinks = self._cfg["sinks"]

        if 0 <= current_idx < len(sinks) and sinks[current_idx].get("enabled", True):
            try:
                pos = enabled.index(sinks[current_idx])
            except ValueError:
                pos = 0
        else:
            pos = 0

        next_pos = (pos + 1) % len(enabled)
        next_sink = enabled[next_pos]
        next_idx = sinks.index(next_sink)

        self._cfg["current_index"] = next_idx
        try:
            audio.switch_to(next_sink["pactl_name"])
        except Exception as e:
            self._notify("soundski error", str(e))
            return

        config.save(self._cfg)
        self._build_menu()
        self._notify("soundski", f"\u2192 {next_sink.get('label', next_sink['pactl_name'])}")

    def _switch_to_index(self, idx: int) -> None:
        sinks = self._cfg["sinks"]
        if idx < 0 or idx >= len(sinks):
            return
        sink = sinks[idx]
        self._cfg["current_index"] = idx
        try:
            audio.switch_to(sink["pactl_name"])
        except Exception as e:
            self._notify("soundski error", str(e))
            return
        config.save(self._cfg)
        self._build_menu()

    def _notify(self, title: str, body: str) -> None:
        n = Notify.Notification.new(title, body, "audio-headphones")
        try:
            n.show()
        except Exception:
            pass

    def _open_settings(self) -> None:
        from ui.settings import SettingsWindow
        if self._settings_win is None or not self._settings_win.isVisible():
            self._settings_win = SettingsWindow(self._cfg)
            if self._on_settings_saved:
                self._settings_win.config_saved.connect(self._on_settings_saved)
            self._settings_win.show()
        else:
            self._settings_win.raise_()
            self._settings_win.activateWindow()

    def _quit(self) -> None:
        if self._on_quit:
            self._on_quit()
