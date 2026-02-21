import copy
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QSizePolicy, QFrame, QScrollArea, QAbstractButton,
    QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot, QPropertyAnimation, QEasingCurve, QRect
from PyQt6.QtGui import QIcon, QColor, QPainter, QBrush, QPen, QFont
import audio
import config


# ── palette ──────────────────────────────────────────────────────────────────
BG       = "#F0F2F5"
CARD     = "#FFFFFF"
BORDER   = "#E4E6EA"
ACCENT   = "#5B86E5"
ACCENT_H = "#4B76D5"
TEXT     = "#1C1E21"
MUTED    = "#90949C"
DANGER   = "#E84040"
TOGGLE_OFF = "#CED0D4"

APP_STYLESHEET = f"""
QWidget {{
    font-family: "Inter", "Noto Sans", "Segoe UI", sans-serif;
    font-size: 13px;
    color: {TEXT};
}}
QWidget#root {{
    background: {BG};
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    width: 6px;
    background: transparent;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: #C8C8C8;
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QFrame#card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 10px;
}}
QLabel#section {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.8px;
    color: {MUTED};
}}
QPushButton {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 7px;
    padding: 6px 14px;
    color: {TEXT};
}}
QPushButton:hover {{
    background: #F2F4F7;
    border-color: #C8CACD;
}}
QPushButton:pressed {{
    background: #E8EAED;
}}
QPushButton#accent {{
    background: {ACCENT};
    border: none;
    color: white;
    font-weight: 600;
    padding: 7px 20px;
}}
QPushButton#accent:hover {{
    background: {ACCENT_H};
}}
QPushButton#accent:pressed {{
    background: #3B66C5;
}}
QPushButton#ghost {{
    background: transparent;
    border: none;
    color: {MUTED};
    padding: 7px 14px;
}}
QPushButton#ghost:hover {{
    background: #E8EAED;
    color: {TEXT};
    border-radius: 7px;
}}
QPushButton#record {{
    background: #FFF0F0;
    border: 1px solid #F5C6C6;
    color: {DANGER};
    font-weight: 600;
    border-radius: 7px;
    padding: 6px 14px;
}}
QPushButton#record:hover {{
    background: #FFE4E4;
}}
QPushButton#record_active {{
    background: {DANGER};
    border: 1px solid {DANGER};
    color: white;
    font-weight: 600;
    border-radius: 7px;
    padding: 6px 14px;
}}
QLineEdit#sink-name {{
    border: none;
    border-bottom: 2px solid transparent;
    background: transparent;
    font-size: 14px;
    font-weight: 600;
    color: {TEXT};
    padding: 2px 0px;
    selection-background-color: {ACCENT};
}}
QLineEdit#sink-name:focus {{
    border-bottom: 2px solid {ACCENT};
}}
QLineEdit#hotkey {{
    background: #F0F4FF;
    border: 1.5px solid #C8D8FF;
    border-radius: 7px;
    padding: 8px 12px;
    font-family: "JetBrains Mono", "Fira Code", "Cascadia Code", monospace;
    font-size: 13px;
    font-weight: 600;
    color: {ACCENT};
    letter-spacing: 0.5px;
}}
"""


def _icon(name: str, fallback: str = "") -> QIcon:
    icon = QIcon.fromTheme(name)
    if icon.isNull() and fallback:
        icon = QIcon.fromTheme(fallback)
    return icon


def _merge_sinks(cfg_sinks: list[dict], detected: list[dict]) -> list[dict]:
    known = {s["pactl_name"]: s for s in cfg_sinks}
    result = list(cfg_sinks)
    for d in detected:
        if d["pactl_name"] not in known:
            result.append({"pactl_name": d["pactl_name"], "label": d["pactl_name"], "enabled": True})
    return result


# ── toggle switch ─────────────────────────────────────────────────────────────
class ToggleSwitch(QAbstractButton):
    def __init__(self, checked: bool = True, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(42, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)

        track = QColor(ACCENT if self.isChecked() else TOGGLE_OFF)
        p.setBrush(QBrush(track))
        p.drawRoundedRect(0, 4, 42, 16, 8, 8)

        handle_x = 20 if self.isChecked() else 2
        p.setBrush(QBrush(QColor("white")))
        p.drawEllipse(handle_x, 2, 20, 20)
        p.end()

    def sizeHint(self):
        from PyQt6.QtCore import QSize
        return QSize(42, 24)


# ── sink row ──────────────────────────────────────────────────────────────────
class SinkRow(QFrame):
    def __init__(self, sink: dict, parent=None):
        super().__init__(parent)
        self._sink = sink
        self.setObjectName("card")
        self.setFixedHeight(66)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 0, 16, 0)
        outer.setSpacing(12)

        # Toggle
        self._toggle = ToggleSwitch(sink.get("enabled", True))
        outer.addWidget(self._toggle)

        # Name + raw
        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        name_col.setContentsMargins(0, 0, 0, 0)

        self._name_edit = QLineEdit(sink.get("label", sink["pactl_name"]))
        self._name_edit.setObjectName("sink-name")
        self._name_edit.setPlaceholderText("Friendly name…")
        name_col.addWidget(self._name_edit)

        raw = QLabel(sink["pactl_name"])
        raw.setStyleSheet(f"color: {MUTED}; font-size: 11px;")
        raw.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        name_col.addWidget(raw)

        outer.addLayout(name_col, stretch=1)

        # Audio icon
        icon_lbl = QLabel()
        icon_lbl.setPixmap(_icon("audio-card", "audio-volume-high").pixmap(20, 20))
        outer.addWidget(icon_lbl)

    def get_values(self) -> dict:
        return {
            "pactl_name": self._sink["pactl_name"],
            "label": self._name_edit.text().strip() or self._sink["pactl_name"],
            "enabled": self._toggle.isChecked(),
        }


# ── hotkey capture thread ─────────────────────────────────────────────────────
class HotkeyCapture(QThread):
    captured = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener = None

    def run(self):
        from pynput import keyboard
        pressed = set()
        done = []

        def on_press(key):
            pressed.add(key)

        def on_release(key):
            if done:
                return False
            mods, regular = [], None
            for k in pressed:
                if k in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                    mods.append("<ctrl>")
                elif k in (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r):
                    mods.append("<shift>")
                elif k in (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r):
                    mods.append("<alt>")
                elif k in (keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r):
                    mods.append("<cmd>")
                else:
                    regular = (k.char.lower() if hasattr(k, "char") and k.char
                               else f"<{k.name}>" if hasattr(k, "name") else None)
            if mods and regular:
                combo = "+".join(sorted(mods)) + "+" + regular
                done.append(combo)
                self.captured.emit(combo)
                return False

        with keyboard.Listener(on_press=on_press, on_release=on_release) as l:
            self._listener = l
            l.join()

    def stop_capture(self):
        if self._listener:
            self._listener.stop()


# ── settings window ───────────────────────────────────────────────────────────
class SettingsWindow(QWidget):
    config_saved = pyqtSignal(dict)

    def __init__(self, cfg: dict, parent=None):
        super().__init__(parent)
        self._cfg = copy.deepcopy(cfg)
        self._rows: list[SinkRow] = []
        self._capture_thread = None
        self._setup_ui()
        self._populate_sinks()

    def _setup_ui(self):
        self.setWindowTitle("soundski")
        self.setObjectName("root")
        self.setMinimumWidth(540)
        self.setStyleSheet(APP_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # ── header ──
        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(_icon("audio-headphones", "audio-volume-high").pixmap(28, 28))
        header.addWidget(logo)
        title = QLabel("soundski")
        title.setStyleSheet("font-size: 18px; font-weight: 700; padding-left: 6px;")
        header.addWidget(title)
        header.addStretch()
        root.addLayout(header)

        # ── sinks section ──
        sinks_header = QHBoxLayout()
        sinks_lbl = QLabel("OUTPUT DEVICES")
        sinks_lbl.setObjectName("section")
        sinks_header.addWidget(sinks_lbl)
        sinks_header.addStretch()
        self._refresh_btn = QPushButton("  Refresh")
        self._refresh_btn.setIcon(_icon("view-refresh", "view-refresh-symbolic"))
        self._refresh_btn.setIconSize(__import__("PyQt6.QtCore", fromlist=["QSize"]).QSize(16, 16))
        self._refresh_btn.clicked.connect(self._refresh_sinks)
        sinks_header.addWidget(self._refresh_btn)
        root.addLayout(sinks_header)

        # Scroll area for sink rows
        self._sinks_scroll = QScrollArea()
        self._sinks_scroll.setWidgetResizable(True)
        self._sinks_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._sinks_inner = QWidget()
        self._sink_container = QVBoxLayout(self._sinks_inner)
        self._sink_container.setSpacing(6)
        self._sink_container.setContentsMargins(0, 0, 0, 0)
        self._sinks_scroll.setWidget(self._sinks_inner)
        root.addWidget(self._sinks_scroll)

        # ── hotkey section ──
        hotkey_lbl = QLabel("GLOBAL HOTKEY")
        hotkey_lbl.setObjectName("section")
        root.addWidget(hotkey_lbl)

        hotkey_card = QFrame()
        hotkey_card.setObjectName("card")
        hotkey_layout = QHBoxLayout(hotkey_card)
        hotkey_layout.setContentsMargins(16, 12, 16, 12)
        hotkey_layout.setSpacing(10)

        kb_icon = QLabel()
        kb_icon.setPixmap(_icon("input-keyboard", "input-keyboard-symbolic").pixmap(20, 20))
        hotkey_layout.addWidget(kb_icon)

        self._hotkey_edit = QLineEdit(self._cfg.get("hotkey", "<ctrl>+<shift>+s"))
        self._hotkey_edit.setObjectName("hotkey")
        self._hotkey_edit.setReadOnly(True)
        hotkey_layout.addWidget(self._hotkey_edit, stretch=1)

        self._record_btn = QPushButton("  Record")
        self._record_btn.setObjectName("record")
        self._record_btn.setIcon(_icon("media-record", "media-record-symbolic"))
        self._record_btn.setIconSize(__import__("PyQt6.QtCore", fromlist=["QSize"]).QSize(14, 14))
        self._record_btn.clicked.connect(self._start_record)
        hotkey_layout.addWidget(self._record_btn)

        root.addWidget(hotkey_card)

        # ── footer buttons ──
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {BORDER};")
        root.addWidget(sep)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("ghost")
        cancel_btn.clicked.connect(self.close)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("  Save")
        save_btn.setObjectName("accent")
        save_btn.setIcon(_icon("document-save", "document-save-symbolic"))
        save_btn.setIconSize(__import__("PyQt6.QtCore", fromlist=["QSize"]).QSize(16, 16))
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

    def _populate_sinks(self):
        while self._sink_container.count():
            item = self._sink_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._rows.clear()

        for sink in self._cfg["sinks"]:
            row = SinkRow(sink)
            self._rows.append(row)
            self._sink_container.addWidget(row)

        self._sink_container.addStretch()

        if not self._cfg["sinks"]:
            placeholder = QLabel("No sinks found — click Refresh.")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            placeholder.setStyleSheet(f"color: {MUTED}; padding: 20px;")
            self._sink_container.insertWidget(0, placeholder)

        # Resize scroll area to fit content (max ~4 rows)
        row_h = 66 + 6
        total = min(len(self._cfg["sinks"]), 4) * row_h + 10
        self._sinks_scroll.setFixedHeight(max(total, 80))

    def _refresh_sinks(self):
        try:
            detected = audio.get_sinks()
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "soundski", f"Could not read sinks:\n{e}")
            return
        self._cfg["sinks"] = _merge_sinks(self._cfg["sinks"], detected)
        self._populate_sinks()

    def _start_record(self):
        self._record_btn.setObjectName("record_active")
        self._record_btn.setText("  Listening…")
        self._record_btn.setEnabled(False)
        self._record_btn.setStyleSheet("")  # force re-apply
        self._hotkey_edit.setText("Press your key combo…")
        self._capture_thread = HotkeyCapture(self)
        self._capture_thread.captured.connect(self._on_captured)
        self._capture_thread.finished.connect(self._on_capture_done)
        self._capture_thread.start()

    @pyqtSlot(str)
    def _on_captured(self, combo: str):
        self._hotkey_edit.setText(combo)

    @pyqtSlot()
    def _on_capture_done(self):
        self._record_btn.setObjectName("record")
        self._record_btn.setText("  Record")
        self._record_btn.setEnabled(True)
        self._record_btn.setStyleSheet("")  # force re-apply

    def _save(self):
        self._cfg["sinks"] = [row.get_values() for row in self._rows]
        self._cfg["hotkey"] = self._hotkey_edit.text()
        config.save(self._cfg)
        self.config_saved.emit(copy.deepcopy(self._cfg))
        self.close()

    def closeEvent(self, event):
        if self._capture_thread and self._capture_thread.isRunning():
            self._capture_thread.stop_capture()
            self._capture_thread.wait(1000)
        super().closeEvent(event)
