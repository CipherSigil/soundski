# soundski

A lightweight Linux system tray app for switching PulseAudio/PipeWire output devices with a global hotkey.

## Features

- **System tray icon** — lives in your notification area; right-click to switch output or open settings
- **Global hotkey** — cycle through enabled audio outputs from anywhere (default: `Ctrl+Shift+S`)
- **Settings window** — rename outputs, enable/disable them, and record a new hotkey with one click
- **Auto-detects sinks** — picks up PulseAudio/PipeWire sinks on startup and after a manual refresh
- **Moves active streams** — switches all currently playing audio to the new output, not just the default

## Requirements

- Python 3.10+
- PulseAudio or PipeWire (with `pactl` available)
- GTK 3 + AppIndicator3
- PyQt6
- pynput

Install Python dependencies:

```bash
pip install PyQt6 pynput
```

Install system dependencies (Arch/Manjaro):

```bash
sudo pacman -S libappindicator-gtk3 python-gobject
```

Install system dependencies (Ubuntu/Debian):

```bash
sudo apt install gir1.2-appindicator3-0.1 python3-gi
```

## Usage

```bash
python3 main.py
```

Soundski will appear as a headphones icon in your system tray. Left-click opens the menu; right-clicking also works depending on your desktop environment.

- **Cycle output** — press the global hotkey (default `Ctrl+Shift+S`) at any time
- **Switch directly** — click the tray icon and pick an output from the menu
- **Settings** — click the tray icon → Settings… to rename outputs, toggle them on/off, or change the hotkey

## Autostart on login

A `.desktop` file is provided for autostart. Copy it to your autostart directory:

```bash
cp soundski.desktop ~/.config/autostart/soundski.desktop
```

Edit the `Exec` line if soundski is not located at `/home/alan/projects/soundski/main.py`.

## Configuration

Config is stored at `~/.config/soundski/config.json`. It is written automatically — you do not need to edit it by hand. Example:

```json
{
  "sinks": [
    { "pactl_name": "alsa_output.pci-0000_00_1f.3.analog-stereo", "label": "Speakers", "enabled": true },
    { "pactl_name": "alsa_output.usb-Headset.stereo", "label": "Headset", "enabled": true }
  ],
  "hotkey": "<ctrl>+<shift>+s",
  "current_index": 0
}
```

## Project structure

```
soundski/
├── main.py        # Entry point — wires together GTK/Qt event loops
├── audio.py       # pactl wrappers: list sinks, set default, move streams
├── config.py      # Load/save ~/.config/soundski/config.json
├── hotkey.py      # Global hotkey listener (pynput)
└── ui/
    ├── tray.py    # AppIndicator3 tray icon and menu
    └── settings.py # PyQt6 settings window
```
