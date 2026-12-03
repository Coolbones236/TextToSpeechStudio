"""Views for Text To Speech Studio: StudioView, HistoryView and SettingsView."""
from __future__ import annotations

import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

import config
from backend import SUPPORTED_EXTENSIONS, extract_text_from_file
from config import COLOR_THEMES, FONT_FAMILY
from widgets import RecentGenerationsList


def _font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


class BaseView(ctk.CTkFrame):
    """Frame that re-colours registered widgets whenever the theme changes."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self._styled: list[tuple] = []

    def _reg(self, widget, **opts):
        """Register a widget; opts map configure() options to theme keys."""
        self._styled.append((widget, opts))
        return widget

    def _card(self, parent):
        return self._reg(ctk.CTkFrame(parent, corner_radius=12), fg_color="CARD")

    def _title(self, parent, text):
        return self._reg(ctk.CTkLabel(parent, text=text, font=_font(15, "bold")), text_color="ACCENT_PURPLE")

    def _label(self, parent, text, secondary=False, **kw):
        return self._reg(
            ctk.CTkLabel(parent, text=text, font=kw.pop("font", _font(12)), **kw),
            text_color="TEXT_SECONDARY" if secondary else "TEXT_PRIMARY",
        )

    def _button(self, parent, text, command, primary=False, **kw):
        btn = ctk.CTkButton(parent, text=text, command=command, font=_font(13), corner_radius=8, **kw)
        if primary:
            return self._reg(btn, fg_color="ACCENT_CYAN", hover_color="ACCENT_PURPLE", text_color="BG")
        return self._reg(btn, fg_color="PANEL", hover_color="BTN_HOVER", text_color="TEXT_PRIMARY")

    def _restyle(self):
        theme = self.app.get_theme_colors()
        for widget, opts in self._styled:
            try:
                widget.configure(**{opt: theme[key] for opt, key in opts.items()})
            except Exception:
                pass

    def refresh(self):
        self._restyle()


# ----------------------------------------------------------------------
# Studio
# ----------------------------------------------------------------------
class StudioView(BaseView):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        s = app.settings

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=3)
        self.grid_rowconfigure(2, weight=2)

        self.voice_var = ctk.StringVar(value="Fetching voices...")
        self.format_var = ctk.StringVar(value=s.get("format", "mp3"))

        self._build_text_card()
        self._build_options_card()
        self._build_player_card()
        self._build_recent_card()
        self.load_from_settings()
        self._restyle()

    # ---- construction -------------------------------------------------
    def _build_text_card(self):
        card = self._card(self)
        card.grid(row=0, column=0, sticky="nsew", padx=(24, 8), pady=(0, 8))
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        self._title(card, "Text").grid(row=0, column=0, padx=16, pady=(12, 4), sticky="w")

        self.text_entry = self._reg(
            ctk.CTkTextbox(card, wrap="word", font=_font(14), corner_radius=8, border_width=1),
            fg_color="PANEL", text_color="TEXT_PRIMARY", border_color="BORDER",
        )
        self.text_entry.grid(row=1, column=0, padx=16, pady=4, sticky="nsew")
        self.text_entry.bind("<KeyRelease>", lambda e: self._update_count())
        self.text_entry.bind("<Control-Return>", self._on_ctrl_enter)

        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.grid(row=2, column=0, padx=16, pady=(4, 12), sticky="ew")
        self._button(bar, "📄 Import document", self.import_document, width=150).pack(side="left")
        self._button(bar, "Clear", self.clear_text, width=70).pack(side="left", padx=8)
        self.count_label = self._label(bar, "0 characters", secondary=True)
        self.count_label.pack(side="right")

    def _build_options_card(self):
        card = self._card(self)
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 24), pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)

        self._title(card, "Voice & Output").grid(row=0, column=0, padx=16, pady=(12, 8), sticky="w")

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.grid(row=1, column=0, padx=16, sticky="ew")
        row.grid_columnconfigure(0, weight=1)
        self.voice_combo = self._reg(
            ctk.CTkComboBox(row, variable=self.voice_var, values=["Fetching voices..."], state="readonly",
                            command=self.update_voice_metadata, font=_font(12)),
            fg_color="PANEL", border_color="BORDER", button_color="BORDER", button_hover_color="BTN_HOVER",
            text_color="TEXT_PRIMARY", dropdown_fg_color="CARD", dropdown_text_color="TEXT_PRIMARY",
            dropdown_hover_color="BTN_HOVER",
        )
        self.voice_combo.grid(row=0, column=0, sticky="ew")
        self._button(row, "🔄", self.app.reload_voices, width=36).grid(row=0, column=1, padx=(6, 0))

        tags = ctk.CTkFrame(card, fg_color="transparent")
        tags.grid(row=2, column=0, padx=16, pady=(6, 10), sticky="w")
        self.tag_gender = self._label(tags, "Gender: N/A", secondary=True)
        self.tag_gender.pack(side="left", padx=(0, 14))
        self.tag_lang = self._label(tags, "Lang: N/A", secondary=True)
        self.tag_lang.pack(side="left")

        self.speed_label = self._label(card, "Speed: 5")
        self.speed_label.grid(row=3, column=0, padx=16, sticky="w")
        self.speed_slider = self._slider(card, 1, 10, 9, self._on_speed)
        self.speed_slider.grid(row=4, column=0, padx=16, pady=(0, 10), sticky="ew")

        self.volume_label = self._label(card, "Volume: 100%")
        self.volume_label.grid(row=5, column=0, padx=16, sticky="w")
        self.volume_slider = self._slider(card, 0, 100, 100, self._on_volume)
        self.volume_slider.grid(row=6, column=0, padx=16, pady=(0, 10), sticky="ew")

        self._label(card, "Format").grid(row=7, column=0, padx=16, sticky="w")
        self.format_seg = self._reg(
            ctk.CTkSegmentedButton(card, values=["mp3", "wav"], variable=self.format_var, font=_font(12)),
            fg_color="PANEL", selected_color="ACCENT_CYAN", selected_hover_color="ACCENT_PURPLE",
            unselected_color="PANEL", unselected_hover_color="BTN_HOVER", text_color="TEXT_PRIMARY",
        )
        self.format_seg.grid(row=8, column=0, padx=16, pady=(0, 14), sticky="w")

    def _slider(self, parent, lo, hi, steps, command):
        return self._reg(
            ctk.CTkSlider(parent, from_=lo, to=hi, number_of_steps=steps, command=command),
            fg_color="BORDER", progress_color="ACCENT_CYAN", button_color="ACCENT_PURPLE",
            button_hover_color="ACCENT_CYAN",
        )

    def _build_player_card(self):
        card = self._card(self)
        card.grid(row=1, column=0, columnspan=2, sticky="ew", padx=24, pady=8)
        card.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")

        self.gen_btn = self._button(bar, "⚡ Generate", self.app.generate_preview, primary=True, width=130)
        self.gen_btn.pack(side="left")
        self.play_btn = self._button(bar, "▶ Play", self._on_play, width=80, state="disabled")
        self.play_btn.pack(side="left", padx=(14, 4))
        self.pause_btn = self._button(bar, "⏸ Pause", self.app.pause_audio, width=80, state="disabled")
        self.pause_btn.pack(side="left", padx=4)
        self.stop_btn = self._button(bar, "⏹ Stop", self.app.stop_audio, width=80, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        self.download_btn = self._button(bar, "💾 Save a copy", self.app.download_audio, width=120, state="disabled")
        self.download_btn.pack(side="right")

        self.progress_bar = self._reg(
            ctk.CTkProgressBar(card, height=8), fg_color="BORDER", progress_color="ACCENT_CYAN",
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=1, column=0, padx=16, pady=6, sticky="ew")

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.grid(row=2, column=0, padx=16, pady=(0, 12), sticky="ew")
        self.status_label = self._label(info, "Status: Ready")
        self.status_label.pack(side="left")
        self.time_label = self._label(info, "00:00 / 00:00 (0%)", secondary=True)
        self.time_label.pack(side="right")

    def _build_recent_card(self):
        card = self._card(self)
        card.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=24, pady=(8, 20))
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        self._title(card, "Recent Generations").grid(row=0, column=0, padx=16, pady=(12, 4), sticky="w")
        self.recent_list = RecentGenerationsList(card, self.app)
        self.recent_list.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")

    # ---- sync with settings ------------------------------------------
    def load_from_settings(self):
        s = self.app.settings
        self.speed_slider.set(float(s.get("speed", 5)))
        self.volume_slider.set(float(s.get("volume", 100)))
        self.format_var.set(str(s.get("format", "mp3")).lstrip("."))
        self._on_speed(self.speed_slider.get())
        self._on_volume(self.volume_slider.get())

    def _on_speed(self, value):
        self.speed_label.configure(text=f"Speed: {int(round(value))}")

    def _on_volume(self, value):
        self.volume_label.configure(text=f"Volume: {int(round(value))}%")

    # ---- voice metadata ----------------------------------------------
    def update_voice_metadata(self, selected: str):
        try:
            voice = self.app.voices[int(selected.split(":")[0])]
        except (ValueError, IndexError, AttributeError):
            self.tag_gender.configure(text="Gender: N/A")
            self.tag_lang.configure(text="Lang: N/A")
            return
        self.tag_gender.configure(text=f"Gender: {voice.get('Gender', 'N/A')}")
        self.tag_lang.configure(text=f"Lang: {voice.get('Locale', 'N/A')}")

    # ---- text handling -----------------------------------------------
    def _update_count(self):
        n = len(self.text_entry.get("1.0", "end").strip())
        self.count_label.configure(text=f"{n:,} characters")

    def _on_ctrl_enter(self, event=None):
        self.app.generate_preview()
        return "break"

    def clear_text(self):
        if self.text_entry.get("1.0", "end").strip() and not messagebox.askyesno(
            "Clear text", "Remove all text from the editor?"
        ):
            return
        self.text_entry.delete("1.0", "end")
        self._update_count()

    def import_document(self):
        patterns = " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS)
        path = filedialog.askopenfilename(
            title="Import document", initialdir=self.app.settings.get("import_dir"),
            filetypes=[("Documents", patterns), ("All files", "*.*")],
        )
        if not path:
            return
        self.app.settings["import_dir"] = os.path.dirname(path)
        self.status_label.configure(text="Status: Importing document...")
        self.app.loop.create_task(self._import_async(path))

    async def _import_async(self, path: str):
        loop = self.app.loop
        try:
            text = await loop.run_in_executor(None, extract_text_from_file, path)
        except Exception as exc:
            self.status_label.configure(text="Status: Import failed")
            messagebox.showerror("Import Error", f"Could not read {os.path.basename(path)}:\n{exc}")
            return
        if not text.strip():
            self.status_label.configure(text="Status: Ready")
            messagebox.showwarning("Empty Document", "No readable text was found in that file.")
            return

        existing = self.text_entry.get("1.0", "end").strip()
        if existing:
            choice = messagebox.askyesnocancel(
                "Existing text", "The editor already has text.\n\nYes = replace it\nNo = append the document\nCancel = discard import"
            )
            if choice is None:
                self.status_label.configure(text="Status: Ready")
                return
            if choice:
                self.text_entry.delete("1.0", "end")
            else:
                self.text_entry.insert("end", "\n\n")
        self.text_entry.insert("end", text)
        self._update_count()
        self.status_label.configure(text=f"Status: Imported {os.path.basename(path)}")

    # ---- playback -----------------------------------------------------
    def _on_play(self):
        if self.app.is_paused:
            self.app.resume_audio()
        else:
            self.app.play_audio()

    # ---- hooks used by TTSApp ----------------------------------------
    def refresh_recent_generations(self):
        self.recent_list.refresh()

    def refresh(self):
        self._restyle()
        self.recent_list.refresh()
        self._update_count()


# ----------------------------------------------------------------------
# History
# ----------------------------------------------------------------------
class HistoryView(BaseView):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, padx=24, pady=(0, 8), sticky="ew")
        self.tab_var = ctk.StringVar(value="Recent")
        self.tabs = self._reg(
            ctk.CTkSegmentedButton(bar, values=["Recent", "Exported"], variable=self.tab_var,
                                   command=self._show_tab, font=_font(12)),
            fg_color="CARD", selected_color="ACCENT_CYAN", selected_hover_color="ACCENT_PURPLE",
            unselected_color="CARD", unselected_hover_color="BTN_HOVER", text_color="TEXT_PRIMARY",
        )
        self.tabs.pack(side="left")
        self._button(bar, "📂 Open export folder", self._open_export_folder, width=170).pack(side="right")

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, padx=24, pady=(0, 20), sticky="nsew")
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)

        self.recent_list = RecentGenerationsList(self.body, app)
        self.exported_list = RecentGenerationsList(
            self.body, app, paths=app.get_all_exported_files, allow_delete=False
        )
        self._show_tab("Recent")
        self._restyle()

    def _show_tab(self, name: str):
        self.recent_list.grid_forget()
        self.exported_list.grid_forget()
        target = self.recent_list if name == "Recent" else self.exported_list
        target.grid(row=0, column=0, sticky="nsew")
        target.refresh()

    def _open_export_folder(self):
        from gui import open_folder  # local import avoids a circular import at load time
        folder = self.app.get_export_dir()
        os.makedirs(folder, exist_ok=True)
        open_folder(folder)

    def refresh(self):
        self._restyle()
        self.recent_list.refresh()
        self.exported_list.refresh()


# ----------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------
class SettingsView(BaseView):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.grid_columnconfigure(0, weight=1)

        card = self._card(self)
        card.grid(row=0, column=0, sticky="new", padx=24, pady=(0, 20))
        card.grid_columnconfigure(0, weight=1)

        self._title(card, "Appearance").grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        self.theme_var = ctk.StringVar(value=app.settings.get("color_theme", config.DEFAULT_THEME))
        self.theme_menu = self._reg(
            ctk.CTkOptionMenu(card, values=list(COLOR_THEMES), variable=self.theme_var,
                              command=self._on_theme, font=_font(12)),
            fg_color="PANEL", button_color="BORDER", button_hover_color="BTN_HOVER",
            text_color="TEXT_PRIMARY", dropdown_fg_color="CARD", dropdown_text_color="TEXT_PRIMARY",
            dropdown_hover_color="BTN_HOVER",
        )
        self.theme_menu.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="w")

        self._title(card, "Folders").grid(row=2, column=0, padx=16, pady=(10, 6), sticky="w")
        self.export_var = ctk.StringVar(value=app.get_export_dir())
        self.import_var = ctk.StringVar(value=app.settings.get("import_dir", ""))
        self._folder_row(card, 3, "Export folder (Save As starts here)", "export_dir", self.export_var)
        self._folder_row(card, 5, "Import folder (document picker starts here)", "import_dir", self.import_var)

        self._title(card, "More").grid(row=7, column=0, padx=16, pady=(10, 6), sticky="w")
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.grid(row=8, column=0, padx=16, pady=(0, 16), sticky="w")
        self._button(actions, "🔧 Open Preferences", self.app.open_preferences, width=160).pack(side="left")
        self._button(actions, "Reset all settings", self._reset_all, width=150).pack(side="left", padx=10)
        self._restyle()

    def _folder_row(self, parent, row, title, key, var):
        self._label(parent, title).grid(row=row, column=0, padx=16, sticky="w")
        line = ctk.CTkFrame(parent, fg_color="transparent")
        line.grid(row=row + 1, column=0, padx=16, pady=(2, 8), sticky="ew")
        line.grid_columnconfigure(0, weight=1)
        entry = self._reg(
            ctk.CTkEntry(line, textvariable=var, font=_font(12)),
            fg_color="PANEL", border_color="BORDER", text_color="TEXT_PRIMARY",
        )
        entry.grid(row=0, column=0, sticky="ew")
        entry.bind("<Return>", lambda e: self._commit_dir(key, var))
        entry.bind("<FocusOut>", lambda e: self._commit_dir(key, var))
        self._button(line, "Browse", lambda: self._browse(key, var), width=80).grid(row=0, column=1, padx=(6, 0))

    def _browse(self, key, var):
        chosen = filedialog.askdirectory(initialdir=var.get() or os.path.expanduser("~"))
        if chosen:
            var.set(chosen)
            self._commit_dir(key, var)

    def _commit_dir(self, key, var):
        path = var.get().strip()
        if not path or path == self.app.settings.get(key):
            return
        if key == "export_dir":
            try:
                os.makedirs(path, exist_ok=True)
            except OSError as exc:
                messagebox.showerror("Folder Error", f"Can't use that folder:\n{exc}")
                var.set(self.app.settings.get(key, ""))
                return
        self.app.settings[key] = path
        self.app.save_settings()

    def _on_theme(self, name: str):
        self.app.settings["color_theme"] = name
        self.app.save_settings()
        self.app.apply_theme_refresh()

    def _reset_all(self):
        if not messagebox.askyesno(
            "Reset settings", "Restore every setting to its default?\nYour generated audio is kept."
        ):
            return
        recents = self.app.recent_generations
        self.app.settings = config.default_settings()
        self.app.settings["recent_generations"] = recents
        self.app.frames["Studio"].load_from_settings()
        self.theme_var.set(self.app.settings["color_theme"])
        self.export_var.set(self.app.get_export_dir())
        self.import_var.set(self.app.settings["import_dir"])
        self.app.apply_theme_refresh()
        self.app.save_settings()
        self.app.reload_voices()

    def refresh(self):
        self._restyle()
