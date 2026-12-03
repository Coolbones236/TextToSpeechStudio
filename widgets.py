"""Recent Generations list with per-entry Play / Save As / Delete buttons (used by views.py)."""
from __future__ import annotations

import os
import time

import customtkinter as ctk

from config import FONT_FAMILY


class RecentGenerationsList(ctk.CTkScrollableFrame):
    def __init__(self, master, app, paths=None, allow_delete=True, **kwargs):
        """paths: optional callable returning file paths (default: app.recent_generations)."""
        theme = app.get_theme_colors()
        kwargs.setdefault("fg_color", theme["PANEL"])
        super().__init__(master, **kwargs)
        self.app = app
        self._paths = paths or (lambda: self.app.recent_generations)
        self._allow_delete = allow_delete
        self.refresh()

    def refresh(self):
        theme = self.app.get_theme_colors()
        self.configure(fg_color=theme["PANEL"])
        for child in self.winfo_children():
            child.destroy()

        entries = [p for p in self._paths() if os.path.exists(p)]
        if not entries:
            ctk.CTkLabel(
                self, text="Nothing here yet. Generated audio will appear in this list.",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12), text_color=theme["TEXT_SECONDARY"],
            ).pack(padx=12, pady=16)
            return

        for path in entries:
            self._row(path, theme)

    def _row(self, path: str, theme: dict):
        row = ctk.CTkFrame(self, fg_color=theme["CARD"], corner_radius=8)
        row.pack(fill="x", padx=6, pady=4)
        row.grid_columnconfigure(0, weight=1)

        modified = time.strftime("%b %d, %H:%M", time.localtime(os.path.getmtime(path)))
        size_kb = os.path.getsize(path) / 1024
        ctk.CTkLabel(
            row, text=os.path.basename(path), anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
            text_color=theme["TEXT_PRIMARY"],
        ).grid(row=0, column=0, padx=12, pady=(8, 0), sticky="w")
        ctk.CTkLabel(
            row, text=f"{modified}  ·  {size_kb:,.0f} KB", anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=11), text_color=theme["TEXT_SECONDARY"],
        ).grid(row=1, column=0, padx=12, pady=(0, 8), sticky="w")

        buttons = (
            ("▶", lambda p=path: self.app.load_and_play_history(p), theme["ACCENT_CYAN"]),
            ("💾", lambda p=path: self.app.save_entry_as(p), theme["ACCENT_PURPLE"]),
        )
        if self._allow_delete:
            buttons += (("🗑", lambda p=path: self.app.delete_entry(p), theme["TEXT_SECONDARY"]),)
        for col, (text, command, color) in enumerate(buttons, start=1):
            ctk.CTkButton(
                row, text=text, width=36, height=30, fg_color="transparent",
                hover_color=theme["BTN_HOVER"], text_color=color, command=command,
            ).grid(row=0, column=col, rowspan=2, padx=(0, 6))
