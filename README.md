# SlowWrite

A local Python utility that types text from `draft.txt` character by character with human-like pacing, punctuation pauses, occasional corrected typos, configurable WPM / target duration, and a bottom-right status overlay.

## Features

- **Cross-app typing:** Simulates keyboard input into whichever window is currently focused (Google Docs, text editors, browsers, etc.).
- **File-driven workflow:** Reads your draft from `draft.txt` and settings from `config.json`.
- **Pacing & duration control:** Configure target `wpm` and optional `duration_seconds` to scale typing delays across a target timeframe.
- **Optional pre-type deletion:** Delete existing characters with backspace before typing when `delete_before_type` is enabled.
- **Bottom-right live HUD:** Shows words typed, live WPM, and estimated time remaining without stealing focus.
- **Global hotkeys:** Start with `Super + X` and stop immediately with `Super + Q`.

## Setup (Linux / Ubuntu)

1. **Install system dependencies** (if not already installed):

   ```bash
   sudo apt update && sudo apt install -y python3-venv python3-pip python3-tk xclip
