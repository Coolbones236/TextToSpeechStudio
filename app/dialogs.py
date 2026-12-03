"""Preferences dialog for options that don't live in the Settings view."""
from __future__ import annotations

import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .config import FONT_FAMILY, OPEN_FOLDER_CHOICES, VOICE_LOCALES, default_settings


class PreferencesDialog(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        theme = app.get_theme_colors()
        s = app.settings

        self.title("Preferences")
        self.geometry("480x640")
        self.resizable(False, False)
        self.configure(fg_color=theme["BG"])
        self.transient(app)
        self.after(150, self._grab)

        self.pitch_var = ctk.IntVar(value=int(s.get("pitch", 0)))
        self.locale_var = ctk.StringVar(value=s.get("voice_locale", "en-US"))
        self.confirm_exit_var = ctk.BooleanVar(value=s.get("confirm_on_exit", True))
        self.confirm_large_var = ctk.BooleanVar(value=s.get("confirm_large_text", True))
        self.confirm_delete_var = ctk.BooleanVar(value=s.get("confirm_delete", True))
        self.threshold_var = ctk.StringVar(value=str(s.get("large_text_threshold", 20000)))
        self.open_folder_var = ctk.StringVar(value=s.get("open_folder_after_save", "ask"))
        self.purge_var = ctk.BooleanVar(value=s.get("purge_cache_on_exit", True))
        self.history_var = ctk.StringVar(value=str(s.get("max_history", 50)))
        self.retry_var = ctk.StringVar(value=str(s.get("retry_attempts", 2)))
        self.export_var = ctk.StringVar(value=s.get("export_dir", ""))
        self.import_var = ctk.StringVar(value=s.get("import_dir", ""))

        body = ctk.CTkScrollableFrame(self, fg_color=theme["PANEL"], corner_radius=10)
        body.pack(fill="both", expand=True, padx=16, pady=(16, 8))
        self._body, self._theme = body, theme

        self._section("Voice")
        self.pitch_lbl = self._label(f"Pitch: {self.pitch_var.get():+d} Hz")
        ctk.CTkSlider(
            body, from_=-50, to=50, number_of_steps=100, variable=self.pitch_var,
            command=lambda v: self.pitch_lbl.configure(text=f"Pitch: {int(v):+d} Hz"),
            progress_color=theme["ACCENT_CYAN"], button_color=theme["ACCENT_PURPLE"],
        ).pack(fill="x", padx=12, pady=(0, 8))
        self._label("Voice locale (reloads voice list)")
        ctk.CTkOptionMenu(body, values=VOICE_LOCALES, variable=self.locale_var,
                          fg_color=theme["CARD"], button_color=theme["BORDER"]).pack(anchor="w", padx=12, pady=(0, 8))

        self._section("Prompts")
        self._switch("Confirm before closing while audio is generating", self.confirm_exit_var)
        self._switch("Confirm before generating very long text", self.confirm_large_var)
        self._switch("Confirm before deleting a generation", self.confirm_delete_var)
        self._label("Long-text threshold (characters)")
        self._entry(self.threshold_var, width=120)
        self._label("After saving a file, open its folder")
        ctk.CTkOptionMenu(body, values=OPEN_FOLDER_CHOICES, variable=self.open_folder_var,
                          fg_color=theme["CARD"], button_color=theme["BORDER"]).pack(anchor="w", padx=12, pady=(0, 8))

        self._section("Storage & network")
        self._switch("Delete preview cache on exit", self.purge_var)
        self._label("Max history entries")
        self._entry(self.history_var, width=120)
        self._label("Retries on network failure (0-5)")
        self._entry(self.retry_var, width=120)
        self._folder_row("Export folder", self.export_var)
        self._folder_row("Import folder", self.import_var)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(0, 16))
        ctk.CTkButton(bar, text="Reset to defaults", fg_color="transparent", border_width=1,
                      border_color=theme["BORDER"], text_color=theme["TEXT_SECONDARY"],
                      hover_color=theme["BTN_HOVER"], command=self._reset).pack(side="left")
        ctk.CTkButton(bar, text="Save", fg_color=theme["ACCENT_CYAN"], text_color="#000000",
                      command=self._save, width=90).pack(side="right")
        ctk.CTkButton(bar, text="Cancel", fg_color=theme["CARD"], hover_color=theme["BTN_HOVER"],
                      command=self.destroy, width=90).pack(side="right", padx=8)

    # ---- widget helpers ----------------------------------------------
    def _grab(self):
        try:
            self.grab_set()
            self.focus_set()
        except Exception:
            pass

    def _section(self, text):
        ctk.CTkLabel(self._body, text=text, font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
                     text_color=self._theme["ACCENT_PURPLE"]).pack(anchor="w", padx=12, pady=(14, 6))

    def _label(self, text):
        lbl = ctk.CTkLabel(self._body, text=text, font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                           text_color=self._theme["TEXT_PRIMARY"])
        lbl.pack(anchor="w", padx=12, pady=(2, 2))
        return lbl

    def _switch(self, text, var):
        ctk.CTkSwitch(self._body, text=text, variable=var, progress_color=self._theme["ACCENT_CYAN"],
                      text_color=self._theme["TEXT_PRIMARY"]).pack(anchor="w", padx=12, pady=4)

    def _entry(self, var, width=300):
        ctk.CTkEntry(self._body, textvariable=var, width=width, fg_color=self._theme["CARD"],
                     border_color=self._theme["BORDER"]).pack(anchor="w", padx=12, pady=(0, 8))

    def _folder_row(self, title, var):
        self._label(title)
        row = ctk.CTkFrame(self._body, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkEntry(row, textvariable=var, fg_color=self._theme["CARD"],
                     border_color=self._theme["BORDER"]).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="Browse", width=70, fg_color=self._theme["CARD"],
                      hover_color=self._theme["BTN_HOVER"],
                      command=lambda: self._browse(var)).pack(side="left", padx=(6, 0))

    def _browse(self, var):
        chosen = filedialog.askdirectory(initialdir=var.get() or os.path.expanduser("~"), parent=self)
        if chosen:
            var.set(chosen)

    # ---- actions -----------------------------------------------------
    def _reset(self):
        if not messagebox.askyesno("Reset preferences", "Restore all preferences on this page to defaults?", parent=self):
            return
        d = default_settings()
        self.pitch_var.set(d["pitch"])
        self.pitch_lbl.configure(text=f"Pitch: {d['pitch']:+d} Hz")
        self.locale_var.set(d["voice_locale"])
        self.confirm_exit_var.set(d["confirm_on_exit"])
        self.confirm_large_var.set(d["confirm_large_text"])
        self.confirm_delete_var.set(d["confirm_delete"])
        self.threshold_var.set(str(d["large_text_threshold"]))
        self.open_folder_var.set(d["open_folder_after_save"])
        self.purge_var.set(d["purge_cache_on_exit"])
        self.history_var.set(str(d["max_history"]))
        self.retry_var.set(str(d["retry_attempts"]))
        self.export_var.set(d["export_dir"])
        self.import_var.set(d["import_dir"])

    def _save(self):
        try:
            threshold = int(self.threshold_var.get())
            history = int(self.history_var.get())
            retries = int(self.retry_var.get())
        except ValueError:
            messagebox.showerror("Invalid value", "Threshold, history and retries must be whole numbers.", parent=self)
            return
        for label, path in (("Export", self.export_var.get()), ("Import", self.import_var.get())):
            if not path.strip():
                messagebox.showerror("Missing folder", f"{label} folder can't be empty.", parent=self)
                return

        self.app.apply_preferences({
            "pitch": int(self.pitch_var.get()),
            "voice_locale": self.locale_var.get(),
            "confirm_on_exit": self.confirm_exit_var.get(),
            "confirm_large_text": self.confirm_large_var.get(),
            "confirm_delete": self.confirm_delete_var.get(),
            "large_text_threshold": threshold,
            "open_folder_after_save": self.open_folder_var.get(),
            "purge_cache_on_exit": self.purge_var.get(),
            "max_history": history,
            "retry_attempts": retries,
            "export_dir": self.export_var.get().strip(),
            "import_dir": self.import_var.get().strip(),
        })
        self.destroy()
