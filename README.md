# Dictate

Voice dictation to keyboard on Linux and Windows — fully offline (Parakeet, German, CPU).

Current version: **0.2.5** — the main window is gone; the tray icon (left or right click)
opens a menu with **Settings**, **Restart** and **Quit**. The version is shown in the
Settings dialog and the tray tooltip; `python3 src/version.py` prints it from the shell.

Hold a hotkey, speak, release — the transcribed text is typed wherever your cursor is. Works in any application (X11 and native Wayland alike), including editors, terminals, browsers, chat windows.

## Features

- Push-to-talk or tap-to-toggle modes
- System tray icon with status (ready / recording / transcribing)
- Hotkey bound to any function key, modifier (Ctrl / Alt / Shift), or Logitech-style mouse side button
- Offline transcription with `parakeet-primeline` (German fine-tune of `nvidia/parakeet-tdt-0.6b-v3`, int8 ONNX via [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)). CPU-only, ~50 ms decode for 2 s audio at 4 threads. No network, no API key.
- Optional minimum-hold threshold to ignore accidental modifier presses
- Settings stored in `~/.config/dictate/config.json` (mode 600; Windows: `%APPDATA%\dictate\config.json`)
- **Wayland-compatible**: uses `evdev` for key capture and `ydotool` for typing, falls back to `pynput`/`xdotool` on X11
- **Windows**: hotkeys and typing go through `pynput`, notifications appear as tray messages — see [Windows](#windows)

## Requirements

- Linux (X11 or Wayland — see the Wayland section below) or Windows 10/11
- Python 3.10+
- A microphone (on Linux one that PipeWire/PulseAudio can see)
- About 640 MB of disk for the speech model. No API key and no network after the one-time download

## Install

```bash
git clone https://github.com/winidi/dictate.git
cd dictate
./scripts/install.sh
```

The installer adds:

- system packages: `xdotool`, `ydotool`, `python3-evdev`, `libnotify-bin`, `python3-pip`, `libxcb-cursor0`, `libportaudio2`
- Python packages from [requirements.txt](requirements.txt), speech engine and network packages pinned exactly, the rest open to patch updates: `PyQt6`, `sounddevice`, `pynput`, `numpy`, `sherpa-onnx`, `huggingface_hub` (plus their native helper packages)
- membership in group `input` (needed for evdev on Wayland)
- a desktop entry so **Dictate** shows up in your app menu

The Parakeet ONNX model itself (~640 MB) is *not* downloaded by `scripts/install.sh` — the download is triggered from Settings (or the first-run prompt).

If the installer added you to the `input` group you must log out and back in for it to take effect (or reboot — see docs/WAYLAND_NOTES.md for the `systemd-linger` gotcha that can defeat a plain logout).

## Windows

Install Python 3.10+ from python.org (tick "Add python.exe to PATH"), then in PowerShell:

```powershell
git clone https://github.com/winidi/dictate.git
cd dictate
powershell -ExecutionPolicy Bypass -File scripts/install.ps1
```

The installer pip-installs the same Python packages as on Linux and adds a **Dictate** entry to the Start menu (started through `pythonw.exe`, so no console window). Nothing else is needed: no group membership, no system packages.

Differences from Linux:

- Mouse side buttons cannot be used as a hotkey (they need the Linux evdev backend); keyboard keys all work
- The microphone list shows the devices of Windows' default audio API (MME)
- Files live under `%APPDATA%\dictate\` (config) and `%LOCALAPPDATA%\dictate\` (log, model) instead of `~/.config` / `~/.local`

## First run

Launch **Dictate** from the app menu (or `python3 src/gui.py`). On first launch Settings opens so you can download the model.

## Usage

Default hotkey is **F9**. Hold it, speak, release. The transcription is typed at the cursor.

Right-click the tray icon and choose **Restart** to restart Dictate with your saved
settings. Any recording or transcription in progress is interrupted.

In **Settings** you can change:

- **Mode** — push-to-talk (hold) or toggle (tap to start / tap to stop)
- **Paste into** (Wayland) — select **Terminal / Codex CLI (Ctrl+Shift+V)** for terminal input, or **Applications (Ctrl+V)** for browser/editor text fields. The terminal must have Ctrl+Shift+V bound to paste. Switch this setting when changing between these targets.
- **Hotkey** — F1–F12, modifier keys (Ctrl / Alt / Shift / Super), or one of the Logitech-style mouse side buttons (`MOUSE BACK`, `MOUSE FORWARD`, `MOUSE SIDE`, `MOUSE EXTRA`, `MOUSE TASK`). Mouse buttons only work with the evdev backend (i.e. `input`-group setup complete).
- **CPU threads** — sherpa-onnx worker threads. 4 is the sweet spot on typical CPUs; more brings little benefit and starves the rest of the system.
- **Min hold to send** — recordings shorter than this duration are discarded. Recommended ~2.0s when bound to Ctrl / Alt / Shift so regular keyboard shortcuts do not trigger recording.

## Offline transcription

Dictate gives you German dictation with no network at all. Settings shows a "Download model (~640 MB)" button — the ONNX weights come from the pinned HuggingFace revision of [`flozen1981/parakeet-primeline-onnx`](https://huggingface.co/flozen1981/parakeet-primeline-onnx) and land in `~/.local/share/dictate/models/parakeet-primeline-onnx/`.

Latency on a modest desktop CPU (measured on a Ryzen 9 workstation, 4 sherpa-onnx threads): about 50 ms decode for a 2 s clip, 100 ms for a 5 s clip. Model load + warmup happens once in the background at Dictate startup (~0.8 s).

Attribution (CC-BY-4.0): [primeline](https://huggingface.co/flozen1981/parakeet-primeline-onnx) (fine-tune), [NVIDIA](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (base model), [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (runtime).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests run headless and offline: no microphone, no model, no network and no real hotkey hook are needed, and they never touch your configuration. They also guard the privacy promises below (no network libraries, no audio written to disk, no usage logging, telemetry off). The `evdev` tests only run on Linux with `python-evdev` installed.

## Privacy

Full details for data protection officers (German): [DATENSCHUTZ.md](docs/DATENSCHUTZ.md).

- **No audio or text is stored.** Recordings live in memory only and are discarded after transcription; the transcribed text is typed at the cursor and kept nowhere.
- **No network use during dictation.** Recognition runs locally on the CPU. The only network access is the optional one-time model download from HuggingFace (which sees your IP address, not your dictation); `huggingface_hub` usage telemetry is disabled (`HF_HUB_DISABLE_TELEMETRY=1`).
- **Files on disk:** the settings (`config.json`), the model, and `dictate.log`, which holds warnings and errors only — no usage entries and no transcribed text.
- **Clipboard (Wayland only):** the text is placed on the clipboard for about 0.3 s to paste it, then the previous clipboard content is restored. A clipboard manager running on the system could record it in that moment. On Windows and X11, text is typed directly without the clipboard.

## Wayland notes

On Wayland (GNOME Mutter in particular) the compositor does not forward global key events to XWayland, so `pynput`'s X-based listener sees nothing. Dictate works around this by reading `/dev/input/event*` directly via `evdev`. The `scripts/install.sh` script sets this up. Typing likewise uses `ydotool` (via `/dev/uinput`) because `xdotool` cannot type into native Wayland windows.

If a hotkey silently does nothing after install, the two things to check are:

1. `groups | grep input` — you must be in the `input` group in the current session. A fresh login is required; on Ubuntu the "Log out" menu item is often hidden when only one account exists, use `gnome-session-quit --logout --no-prompt` or reboot.
2. Watch the tray icon (its tooltip shows the state too). If it never switches to "Recording" while you hold the hotkey, evdev is not receiving events. If it switches to "Recording" but not "Transcribing" when you release, your microphone is not producing audio — see the troubleshooting section.

## Troubleshooting

**Codex CLI reports "Failed to paste image: no image on clipboard"**

On Wayland, Dictate uses clipboard paste to preserve umlauts and keyboard layouts.
With the default Ctrl+V shortcut, Codex CLI can receive an image-paste command.
Restart Dictate after updating, then choose **Settings → Paste into → Terminal / Codex CLI (Ctrl+Shift+V)**.
This uses the terminal's text-paste shortcut instead.

**A dictation went nowhere**

- A failed dictation raises a desktop notification: no audio frames, silent microphone (`peak` under 300 of 32768), nothing recognised, or typing failed. Errors and warnings (never the text, and no entry for successful recordings) are written to `~/.local/state/dictate/dictate.log`
- The local Parakeet model cannot take more than 400 s in one pass; recordings over 90 s are split at a pause and decoded in pieces. Quiet audio is raised in level before decoding, and a piece that still comes back empty is retried in 20 s parts

**Hotkey does nothing / tray icon never changes to "Recording..."**

- Verify `groups | grep input` in the same terminal you launched Dictate from
- Check the launcher output for `keyboard listener: evdev`. If it says `evdev unavailable (...) falling back to pynput`, evdev could not open `/dev/input/event*` and pynput will be silently blind on Wayland

**Tray icon shows "Transcribing..." but never returns to "Ready" (or comes back with empty text)**

- Your PipeWire default source may point at a device that is not currently plugged in. `wpctl status` shows both the runtime default (`*` next to a source) and the *configured* default at the bottom (`Default Configured Node Names`). If the configured default is a mic you have unplugged, `sd.rec()` will hang instead of falling back
- Fix with `wpctl set-default <ID>` for a live source, or pick an input in GNOME Sound Settings

**Dictation is transcribed (tray icon goes through "Typing...") but nothing appears in your target window**

- `ydotool` is missing or `/dev/uinput` is not writable. Reinstall with `sudo apt install ydotool` and confirm `python3 -c 'import os; os.open("/dev/uinput", os.O_WRONLY)'` succeeds. On systemd systems membership in `input` should be enough

**GUI freezes for a few seconds when releasing the hotkey**

- Should not happen since the audio-stop + transcribe pipeline runs in a worker thread. If it does, check the launcher stderr for exceptions

See [docs/WAYLAND_NOTES.md](docs/WAYLAND_NOTES.md) for the longer story of the four combined bugs that had to be untangled to make this work on GNOME Wayland with NVIDIA.

## Configuration file

`~/.config/dictate/config.json`:

```json
{
  "mode": "ptt",
  "key": "f9",
  "threshold": 0.0,
  "local_stt_num_threads": 4
}
```

Obsolete keys from older versions are ignored and dropped on the next save.

## License

MIT. See [LICENSE](LICENSE).
