"""
assistant/gui.py
────────────────
Optional Tkinter GUI for ARIA voice assistant.

Provides a visual dashboard showing:
  • Status indicator (idle / listening / speaking)
  • Transcript of what you said
  • Response from the assistant
  • Quick command buttons

Run standalone:
    python -m assistant.gui

Or import from main:
    from assistant.gui import launch_gui
    launch_gui()
"""

import tkinter as tk
from tkinter import scrolledtext, font as tkfont
import threading
import datetime

from assistant.speech import listen, speak
from assistant.brain import process_command
from assistant.utils import log


# ── Color Theme ──────────────────────────────────────────────────────────────
COLORS = {
    "bg":           "#0B68F4",   # Deep dark background
    "surface":      "#161b22",   # Card surfaces
    "border":       "#30363d",   # Subtle borders
    "primary":      "#58a6ff",   # Blue accent
    "success":      "#3fb950",   # Green (speaking)
    "warning":      "#f78166",   # Red/orange (listening)
    "text":         "#e6edf3",   # Primary text
    "text_muted":   "#8b949e",   # Secondary text
}


class ARIAApp:
    """
    The main GUI window for NOVA voice assistant.
    Runs the listen/respond loop in a background thread
    so the UI stays responsive.
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Nova— AI Voice Assistant")
        self.root.geometry("900x800")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)

        self._is_running = False
        self._build_ui()

    # ─── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        """Build all UI components."""
        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=COLORS["bg"], pady=20)
        header.pack(fill="x")

        title_font = tkfont.Font(family="Courier New", size=22, weight="bold")
        tk.Label(
            header, text="◆ NOVA", font=title_font,
            fg=COLORS["primary"], bg=COLORS["bg"]
        ).pack()

        subtitle_font = tkfont.Font(family="Courier New", size=10)
        tk.Label(
            header, text="AI Voice Assistant",
            font=subtitle_font, fg=COLORS["text_muted"], bg=COLORS["bg"]
        ).pack()

        # ── Status Indicator ────────────────────────────────────────────────
        status_frame = tk.Frame(self.root, bg=COLORS["surface"], pady=12)
        status_frame.pack(fill="x", padx=20, pady=(0, 10))

        self.status_dot = tk.Label(
            status_frame, text="●", font=("Arial", 16),
            fg=COLORS["text_muted"], bg=COLORS["surface"]
        )
        self.status_dot.pack(side="left", padx=(15, 5))

        self.status_label = tk.Label(
            status_frame, text="Idle — Click 'Start Listening'",
            font=("Courier New", 11), fg=COLORS["text_muted"], bg=COLORS["surface"]
        )
        self.status_label.pack(side="left")

        # ── Transcript Window ────────────────────────────────────────────────
        chat_frame = tk.Frame(self.root, bg=COLORS["bg"])
        chat_frame.pack(fill="both", expand=True, padx=20)

        chat_label = tk.Label(
            chat_frame, text="CONVERSATION LOG",
            font=("Courier New", 9), fg=COLORS["text_muted"], bg=COLORS["bg"]
        )
        chat_label.pack(anchor="w", pady=(5, 2))

        self.chat_box = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=("Courier New", 11),
            insertbackground=COLORS["primary"],
            relief="flat",
            bd=0,
            padx=12,
            pady=10,
            height=15,
        )
        self.chat_box.pack(fill="both", expand=True)
        self.chat_box.config(state="disabled")

        # Define text tags for coloring
        self.chat_box.tag_config("nisha",   foreground=COLORS["primary"])
        self.chat_box.tag_config("nova",   foreground=COLORS["success"])
        self.chat_box.tag_config("system", foreground=COLORS["text_muted"])
        self.chat_box.tag_config("time",   foreground=COLORS["border"])

        # ── Control Buttons ──────────────────────────────────────────────────
        btn_frame = tk.Frame(self.root, bg=COLORS["bg"], pady=12)
        btn_frame.pack(fill="x", padx=20)

        btn_style = {
            "font": ("Courier New", 11, "bold"),
            "relief": "flat",
            "bd": 0,
            "padx": 18,
            "pady": 8,
            "cursor": "hand2",
        }

        self.start_btn = tk.Button(
            btn_frame,
            text="▶  Start Listening",
            bg=COLORS["primary"],
            fg="#0d1117",
            command=self._start_listening,
            **btn_style
        )
        self.start_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = tk.Button(
            btn_frame,
            text="■  Stop",
            bg=COLORS["border"],
            fg=COLORS["text"],
            command=self._stop_listening,
            state="disabled",
            **btn_style
        )
        self.stop_btn.pack(side="left", padx=(0, 8))

        clear_btn = tk.Button(
            btn_frame,
            text="⌫  Clear",
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            command=self._clear_log,
            **btn_style
        )
        clear_btn.pack(side="left")

        # ── Quick Command Chips ──────────────────────────────────────────────
        chips_frame = tk.Frame(self.root, bg=COLORS["bg"], pady=6)
        chips_frame.pack(fill="x", padx=20)

        tk.Label(
            chips_frame, text="Quick commands:",
            font=("Courier New", 9), fg=COLORS["text_muted"], bg=COLORS["bg"]
        ).pack(side="left", padx=(0, 8))

        quick_commands = ["what time is it", "tell me a joke", "open youtube", "what's the weather"]
        for cmd in quick_commands:
            tk.Button(
                chips_frame,
                text=cmd,
                font=("Courier New", 9),
                bg=COLORS["surface"],
                fg=COLORS["text_muted"],
                relief="flat",
                bd=0,
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda c=cmd: self._run_quick_command(c),
            ).pack(side="left", padx=3)

        # ── Footer ──────────────────────────────────────────────────────────
        tk.Label(
            self.root,
            text="Say 'quit' or 'exit' to stop  •  NOVA v1.0",
            font=("Courier New", 8),
            fg=COLORS["border"],
            bg=COLORS["bg"],
        ).pack(pady=(2, 8))

        # Initial log entry
        self._append_chat("system", "NOVA started. Click 'Start Listening' or use quick commands.")

    # ─── Chat Log Helpers ─────────────────────────────────────────────────────

    def _append_chat(self, role: str, text: str):
        """Add a line to the chat box. role: 'user' | 'nova' | 'system'."""
        self.chat_box.config(state="normal")

        time_str = datetime.datetime.now().strftime("%H:%M")
        prefix = {"user": "Nisha", "nova": "NOVA", "system": "—"}.get(role, role)

        self.chat_box.insert("end", f"[{time_str}] ", "time")
        self.chat_box.insert("end", f"{prefix}: ", role)
        self.chat_box.insert("end", f"{text}\n\n")
        self.chat_box.see("end")
        self.chat_box.config(state="disabled")

    def _set_status(self, text: str, color: str):
        """Update the status indicator."""
        self.status_label.config(text=text, fg=color)
        self.status_dot.config(fg=color)

    def _clear_log(self):
        """Clear the conversation log."""
        self.chat_box.config(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.config(state="disabled")

    # ─── Listening Control ────────────────────────────────────────────────────

    def _start_listening(self):
        """Start the background listening loop."""
        if self._is_running:
            return

        self._is_running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self._set_status("Listening...", COLORS["warning"])
        self._append_chat("system", "Assistant activated. Speak now.")

        # Run in daemon thread so it doesn't block the GUI
        thread = threading.Thread(target=self._listen_loop, daemon=True)
        thread.start()

    def _stop_listening(self):
        """Stop the listening loop."""
        self._is_running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self._set_status("Idle", COLORS["text_muted"])
        self._append_chat("system", "Assistant stopped.")

    def _listen_loop(self):
        """Background thread: continuously listen and respond."""
        while self._is_running:
            # Update status on main thread
            self.root.after(0, self._set_status, "Listening...", COLORS["warning"])

            command = listen(timeout=6, phrase_limit=10, prompt="")

            if not self._is_running:
                break

            if command is None:
                continue

            # Stop command
            if command.lower() in ["quit", "exit", "stop", "bye"]:
                self.root.after(0, self._append_chat, "Nisha", command)
                response = "Goodbye! Have a great day."
                self.root.after(0, self._append_chat, "nova", response)
                self.root.after(0, self._stop_listening)
                speak(response)
                break

            # Show user message
            self.root.after(0, self._append_chat, "Nisha", command)

            # Process and respond
            self.root.after(0, self._set_status, "Thinking...", COLORS["primary"])
            response = process_command(command)

            if response:
                self.root.after(0, self._append_chat, "nova", response)
                self.root.after(0, self._set_status, "Speaking...", COLORS["success"])
                speak(response)

    def _run_quick_command(self, command: str):
        """Execute a quick command button press."""
        self._append_chat("user", command)
        response = process_command(command)
        if response:
            self._append_chat("nova", response)
            thread = threading.Thread(target=speak, args=(response,), daemon=True)
            thread.start()


def launch_gui():
    """Launch the NOVA GUI window."""
    root = tk.Tk()
    app = ARIAApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()