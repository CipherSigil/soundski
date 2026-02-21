import threading
from pynput import keyboard


class HotkeyListener:
    def __init__(self, hotkey_str: str, callback):
        self._hotkey_str = hotkey_str
        self._callback = callback
        self._listener = None
        self._thread = None

    def start(self) -> None:
        self._launch()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def update(self, new_hotkey_str: str) -> None:
        self.stop()
        self._hotkey_str = new_hotkey_str
        self._launch()

    def _launch(self) -> None:
        self._listener = keyboard.GlobalHotKeys({
            self._hotkey_str: self._callback,
        })
        self._listener.daemon = True
        self._thread = threading.Thread(
            target=self._listener.run, daemon=True
        )
        self._thread.start()
