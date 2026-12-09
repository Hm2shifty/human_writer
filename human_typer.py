from pathlib import Path
import json
import time
import random
import threading
import tkinter as tk
from pynput.keyboard import Controller, Key, GlobalHotKeys

keyboard = Controller()
is_typing = False
BASE_DIR = Path(__file__).resolve().parent
DRAFT_TXT = BASE_DIR / "draft.txt"
CONFIG_JSON = BASE_DIR / "config.json"

DEFAULT_CONFIG = {
    "wpm": 100,
    "duration_seconds": 120,
    "delete_before_type": False,
    "delete_chars": 0,
}


class StatusOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#14171f")

        width, height, margin = 250, 96, 24
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = max(0, screen_w - width - margin)
        y = max(0, screen_h - height - margin)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

        frame = tk.Frame(
            self.root,
            bg="#14171f",
            padx=12,
            pady=10,
            highlightbackground="#2e3545",
            highlightthickness=1,
        )
        frame.pack(fill="both", expand=True)

        self.words_var = tk.StringVar(value="Words: 0 / 0")
        self.speed_var = tk.StringVar(value="Speed: 0.0 WPM")
        self.eta_var = tk.StringVar(value="Time left: --:--")

        for var, size, bold in [
            (self.words_var, 11, True),
            (self.speed_var, 10, False),
            (self.eta_var, 10, False),
        ]:
            font_spec = ("DejaVu Sans", size, "bold") if bold else ("DejaVu Sans", size)
            tk.Label(
                frame,
                textvariable=var,
                fg="#f1f5f9",
                bg="#14171f",
                font=font_spec,
                anchor="w",
            ).pack(fill="x")

    def update_stats(self, words_done: int, total_words: int, wpm_now: float, seconds_left: float):
        mins = max(0, int(seconds_left // 60))
        secs = max(0, int(seconds_left % 60))
        self.root.after(
            0,
            lambda: (
                self.words_var.set(f"Words: {words_done} / {total_words}"),
                self.speed_var.set(f"Speed: {wpm_now:.1f} WPM"),
                self.eta_var.set(f"Time left: {mins:02d}:{secs:02d}"),
            ),
        )


def load_config():
    if not CONFIG_JSON.exists():
        CONFIG_JSON.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")
        return DEFAULT_CONFIG.copy()
    try:
        data = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
        merged = DEFAULT_CONFIG.copy()
        merged.update({k: v for k, v in data.items() if k in DEFAULT_CONFIG})
        return merged
    except json.JSONDecodeError as exc:
        print(f"Invalid config.json ({exc}). Using default settings.")
        return DEFAULT_CONFIG.copy()


def load_draft_text():
    if not DRAFT_TXT.exists():
        DRAFT_TXT.write_text("", encoding="utf-8")
        print(f"Created {DRAFT_TXT.name}. Paste your text there and save.")
        return ""
    return DRAFT_TXT.read_text(encoding="utf-8")


def delete_existing_text(count):
    for _ in range(count):
        if not is_typing:
            break
        keyboard.press(Key.backspace)
        keyboard.release(Key.backspace)
        time.sleep(random.uniform(0.02, 0.05))


def get_step_delay(base_delay, char, scale=1.0):
    delay = random.uniform(base_delay * 0.6, base_delay * 1.4) * scale
    if char in [".", "!", "?"]:
        delay += random.uniform(0.3, 0.8) * scale
    elif char == ",":
        delay += random.uniform(0.15, 0.35) * scale
    return max(0.005, delay)


def run_typing(overlay: StatusOverlay):
    global is_typing
    if is_typing:
        return

    config = load_config()
    text = load_draft_text()
    if not text.strip():
        print(f"{DRAFT_TXT.name} is empty! Paste text into it and save first.")
        return

    is_typing = True
    print("Starting in 2 seconds... click into your target window!")
    time.sleep(2)

    if config["delete_before_type"] and is_typing:
        chars_to_delete = (
            int(config["delete_chars"]) if int(config["delete_chars"]) > 0 else len(text)
        )
        print(f"Deleting up to {chars_to_delete} characters...")
        delete_existing_text(chars_to_delete)
        time.sleep(0.25)

    wpm = max(1.0, float(config["wpm"]))
    base_delay = 1.0 / ((wpm * 5) / 60)
    duration_seconds = float(config["duration_seconds"])
    scale = (
        duration_seconds / max(len(text) * base_delay, 0.1)
        if duration_seconds > 0 and len(text) > 0
        else 1.0
    )

    total_words = len(text.split())
    typed_so_far = []
    start_time = time.monotonic()

    for idx, char in enumerate(text, start=1):
        if not is_typing:
            print("Stopped.")
            break

        if char == "\n":
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            step_delay = random.uniform(0.3, 0.7) * scale
        elif char == "\r":
            continue
        else:
            if char.isalpha() and random.random() < 0.02:
                wrong_char = random.choice("abcdefghijklmnopqrstuvwxyz")
                keyboard.type(wrong_char)
                time.sleep(random.uniform(0.15, 0.35) * scale)
                keyboard.press(Key.backspace)
                keyboard.release(Key.backspace)
                time.sleep(random.uniform(0.1, 0.25) * scale)

            keyboard.type(char)
            step_delay = get_step_delay(base_delay, char, scale=scale)

        typed_so_far.append(char)
        words_done = len("".join(typed_so_far).split())
        elapsed = max(0.05, time.monotonic() - start_time)
        live_wpm = (words_done / elapsed) * 60.0
        remaining_chars = len(text) - idx
        avg_sec_per_char = elapsed / idx
        eta_seconds = remaining_chars * avg_sec_per_char

        overlay.update_stats(words_done, total_words, live_wpm, eta_seconds)
        time.sleep(step_delay)

    is_typing = False
    print("Finished typing.")


def stop_typing():
    global is_typing
    is_typing = False


def main():
    overlay = StatusOverlay()

    def start_hotkey():
        threading.Thread(target=run_typing, args=(overlay,), daemon=True).start()

    listener = GlobalHotKeys({"<cmd>+x": start_hotkey, "<cmd>+q": stop_typing})
    listener.daemon = True
    listener.start()

    overlay.root.mainloop()
    listener.stop()


if __name__ == "__main__":
    main()