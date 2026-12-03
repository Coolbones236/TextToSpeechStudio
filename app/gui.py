import asyncio
import os
import queue
import shutil
import subprocess
import sys
import time

import customtkinter as ctk
from tkinter import filedialog, messagebox

from . import config
from .config import COLOR_THEMES, FONT_FAMILY, OPEN_FOLDER_CHOICES, VOICE_LOCALES, default_settings
from .backend import TTSProcessor
from .dialogs import PreferencesDialog
from .studio_view import StudioView
from .history_view import HistoryView
from .settings_view import SettingsView


def resource_path(relative_path: str) -> str:
    base_path = getattr(
        sys,
        "_MEIPASS",
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )
    return os.path.join(base_path, relative_path)


def open_folder(path: str) -> None:
    """Open a folder in the OS file manager."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as exc:
        messagebox.showerror("Open Folder", f"Could not open folder:\n{exc}")


class TTSApp(ctk.CTk):
    def __init__(self, loop: asyncio.AbstractEventLoop):
        super().__init__()

        self.loop = loop
        self.title("Text To Speech Studio")

        self.config_dir = config.CONFIG_DIR
        self.cache_dir = config.CACHE_DIR
        self.config_file = config.CONFIG_FILE
        self.load_settings()

        try:
            self.geometry(self.settings.get("window_geometry", "1200x800"))
        except Exception:
            self.geometry("1200x800")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.gui_queue = queue.Queue()
        self.bind("<<DispatchGUI>>", self._process_gui_queue)

        self.backend = TTSProcessor(cache_dir=self.cache_dir)
        self.audio_file = ""
        self.temp_audio_path = ""
        self.is_paused = False
        self.duration = 0.0
        self.start_time = 0.0
        self.pause_start_time = 0.0
        self.total_paused_duration = 0.0
        self.voices = []
        self.active_page = "Studio"

        self._generating = False
        self._gen_task = None
        self._progress_job = None

        self.library_dir = config.LIBRARY_DIR
        os.makedirs(self.library_dir, exist_ok=True)
        # Drop history entries whose files were deleted outside the app.
        self.recent_generations = [p for p in self.recent_generations if os.path.exists(p)]

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.sidebar_btns = {}
        self.create_sidebar()
        self.create_top_bar()

        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.grid(row=1, column=1, rowspan=2, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.frames = {
            "Studio": StudioView(self.main_container, self),
            "History": HistoryView(self.main_container, self),
            "Settings": SettingsView(self.main_container, self),
        }

        self.apply_theme_refresh()
        self.navigate("Studio")
        self.loop.create_task(self._init_voices_async())

        icon_file = resource_path(os.path.join("assets", "icon.ico"))
        if os.path.exists(icon_file):
            try:
                self.iconbitmap(icon_file)
                self.after(200, lambda p=icon_file: self.iconbitmap(p))
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Theme / settings
    # ------------------------------------------------------------------
    def get_theme_colors(self):
        return COLOR_THEMES.get(self.settings.get("color_theme"), COLOR_THEMES[config.DEFAULT_THEME])

    def apply_theme_refresh(self):
        theme = self.get_theme_colors()
        self.configure(fg_color=theme["BG"])
        self.sidebar_frame.configure(fg_color=theme["SIDEBAR"])
        self.top_bar_frame.configure(fg_color=theme["BG"])
        self.title_lbl.configure(text_color=theme["ACCENT_PURPLE"])
        self.top_title_lbl.configure(text_color=theme["ACCENT_PURPLE"])

        for frame in self.frames.values():
            if hasattr(frame, "refresh"):
                frame.refresh()
        self.update_sidebar_button_styles(self.active_page)

    def load_settings(self):
        self.settings = config.load_settings(self.config_file)
        self.recent_generations = self.settings.get("recent_generations", [])
        ctk.set_appearance_mode("Dark")

    def save_settings(self):
        try:
            studio = self.frames.get("Studio") if hasattr(self, "frames") else None
            if studio and getattr(studio, "voice_var", None):
                voice = studio.voice_var.get()
                if voice and ":" in voice and voice.split(":")[0].isdigit():
                    self.settings["voice_index"] = int(voice.split(":")[0])
                self.settings["speed"] = studio.speed_slider.get()
                self.settings["volume"] = studio.volume_slider.get()
                self.settings["format"] = studio.format_var.get().replace(".", "")

            limit = int(self.settings.get("max_history", 50))
            self.recent_generations = self.recent_generations[:limit]
            self.settings["recent_generations"] = self.recent_generations

            try:
                self.settings["window_geometry"] = self.geometry()
            except Exception:
                pass
            config.save_settings(self.settings, self.config_file)
        except Exception as exc:
            print(f"Failed to save settings: {exc}")

    def open_preferences(self):
        PreferencesDialog(self)

    def apply_preferences(self, new_values: dict):
        old_locale = self.settings.get("voice_locale")
        self.settings.update(new_values)
        self.settings = config.sanitize(self.settings)
        os.makedirs(self.settings["export_dir"], exist_ok=True)
        self.save_settings()
        if self.settings["voice_locale"] != old_locale:
            self.settings["voice_index"] = 0
            self.reload_voices()
        studio = self.frames.get("Studio")
        if studio and hasattr(studio, "refresh_recent_generations"):
            studio.refresh_recent_generations()

    # ------------------------------------------------------------------
    # Thread-safe GUI dispatch
    # ------------------------------------------------------------------
    def dispatch_gui_task(self, func, *args, **kwargs):
        self.gui_queue.put((func, args, kwargs))
        try:
            self.event_generate("<<DispatchGUI>>", when="tail")
        except Exception:
            pass

    def _process_gui_queue(self, event=None):
        while True:
            try:
                func, args, kwargs = self.gui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                func(*args, **kwargs)
            except Exception as exc:
                print(f"GUI task failed: {exc}")

    # ------------------------------------------------------------------
    # Closing
    # ------------------------------------------------------------------
    def on_closing(self):
        if (
            self._generating
            and self.settings.get("confirm_on_exit", True)
            and not messagebox.askyesno(
                "Generation in progress", "Audio is still being generated. Quit anyway?"
            )
        ):
            return

        self.withdraw()
        self.save_settings()
        if self._gen_task and not self._gen_task.done():
            self._gen_task.cancel()
        self.backend.cleanup_cache(purge=self.settings.get("purge_cache_on_exit", True))

        try:
            for after_id in self.tk.call("after", "info"):
                self.after_cancel(after_id)
        except Exception:
            pass

        if self.loop.is_running():
            self.loop.stop()
        try:
            self.destroy()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Voices
    # ------------------------------------------------------------------
    def reload_voices(self):
        """Manually re-fetch voices."""
        studio = self.frames.get("Studio")
        if studio:
            studio.voice_combo.configure(values=["Fetching voices..."])
            studio.voice_var.set("Fetching voices...")
            studio.tag_gender.configure(text="Gender: N/A")
            studio.tag_lang.configure(text="Lang: N/A")
        self.loop.create_task(self._init_voices_async())

    async def _init_voices_async(self):
        try:
            self.voices = await self.backend.load_voices_async(self.settings.get("voice_locale", "en-US"))
            if not self.voices:
                raise RuntimeError("No voices were returned.")
            self.dispatch_gui_task(self._populate_voice_dropdown)
        except Exception as exc:
            message = str(exc)

            def on_fail():
                studio = self.frames.get("Studio")
                if studio:
                    studio.voice_combo.configure(values=["Error loading voices"])
                    studio.voice_var.set("Error loading voices")
                messagebox.showerror(
                    "Voice Load Error",
                    f"Failed to fetch voices online:\n{message}\n\nClick the 🔄 Refresh button to try again.",
                )
            self.dispatch_gui_task(on_fail)

    def _populate_voice_dropdown(self):
        voice_names = [f"{i}: {v.get('ShortName', f'Voice {i}')}" for i, v in enumerate(self.voices)]
        if not voice_names:
            return
        idx = self.settings.get("voice_index", 0)
        if idx >= len(voice_names):
            idx = 0
        studio = self.frames["Studio"]
        studio.voice_combo.configure(values=voice_names)
        studio.voice_var.set(voice_names[idx])
        studio.update_voice_metadata(voice_names[idx])

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _make_sidebar_button(self, text, row, command, pady=5):
        theme = self.get_theme_colors()
        btn = ctk.CTkButton(
            self.sidebar_frame, text=text, font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            fg_color="transparent", text_color=theme["TEXT_PRIMARY"], hover_color=theme["BTN_HOVER"],
            anchor="w", corner_radius=8, height=42, command=command,
        )
        btn.grid(row=row, column=0, padx=15, pady=pady, sticky="ew")
        return btn

    def create_sidebar(self):
        theme = self.get_theme_colors()
        self.sidebar_frame = ctk.CTkFrame(self, fg_color=theme["SIDEBAR"], corner_radius=0, width=220)
        self.sidebar_frame.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)

        self.title_lbl = ctk.CTkLabel(
            self.sidebar_frame, text="Text To Speech",
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"), text_color=theme["ACCENT_PURPLE"],
        )
        self.title_lbl.grid(row=0, column=0, padx=20, pady=(30, 0), sticky="w")
        ctk.CTkLabel(
            self.sidebar_frame, text="Studio Edition",
            font=ctk.CTkFont(family=FONT_FAMILY, size=12), text_color=theme["TEXT_SECONDARY"],
        ).grid(row=1, column=0, padx=20, pady=(0, 30), sticky="w")

        pages = {"Studio": "🎙️", "History": "🕒"}
        for i, (name, icon) in enumerate(pages.items()):
            btn = self._make_sidebar_button(f"  {icon}   {name}", i + 2, lambda n=name: self.navigate(n))
            self.sidebar_btns[name] = (btn, icon)

        settings_btn = self._make_sidebar_button("  ⚙️   Settings", 8, lambda: self.navigate("Settings"))
        self.sidebar_btns["Settings"] = (settings_btn, "⚙️")

        # Not a page: opens the Preferences dialog.
        self._make_sidebar_button("  🔧   Preferences", 9, self.open_preferences, pady=(5, 20))

    def create_top_bar(self):
        theme = self.get_theme_colors()
        self.top_bar_frame = ctk.CTkFrame(self, fg_color=theme["BG"], corner_radius=0, height=70)
        self.top_bar_frame.grid(row=0, column=1, sticky="ew")
        self.top_title_lbl = ctk.CTkLabel(
            self.top_bar_frame, text="Studio Workspace",
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold"), text_color=theme["ACCENT_PURPLE"],
        )
        self.top_title_lbl.grid(row=0, column=0, padx=30, pady=20, sticky="w")

    def update_sidebar_button_styles(self, active_page):
        theme = self.get_theme_colors()
        for name, (btn, icon) in self.sidebar_btns.items():
            if name == active_page:
                btn.configure(
                    fg_color=theme["CARD"], text_color=theme["ACCENT_CYAN"],
                    border_color=theme["ACCENT_CYAN"], border_width=1,
                    font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                    text=f" ➡️ {icon}  {name}",
                )
            else:
                btn.configure(
                    fg_color="transparent", text_color=theme["TEXT_PRIMARY"], border_width=0,
                    font=ctk.CTkFont(family=FONT_FAMILY, size=13), text=f"  {icon}   {name}",
                )

    def navigate(self, page_name):
        self.active_page = page_name
        self.top_title_lbl.configure(
            text="Application Settings" if page_name == "Settings" else f"{page_name} Workspace"
        )
        self.update_sidebar_button_styles(page_name)
        for name, frame in self.frames.items():
            if name == page_name:
                frame.grid(row=0, column=0, sticky="nsew")
                if hasattr(frame, "refresh"):
                    frame.refresh()
            else:
                frame.grid_forget()

    # ------------------------------------------------------------------
    # Files
    # ------------------------------------------------------------------
    def get_export_dir(self) -> str:
        return self.settings.get("export_dir") or config.DEFAULT_EXPORT_DIR

    def get_all_exported_files(self):
        export_dir = self.get_export_dir()
        if not os.path.isdir(export_dir):
            return []
        files = [
            os.path.join(export_dir, f) for f in os.listdir(export_dir)
            if f.lower().endswith((".mp3", ".wav"))
        ]
        files.sort(key=os.path.getmtime, reverse=True)
        return files

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def generate_preview(self):
        studio = self.frames["Studio"]

        if self._generating:
            return
        if not self.voices:
            messagebox.showwarning("Voices Loading", "System voices are still fetching. Please wait a moment or click Refresh.")
            return

        voice_str = studio.voice_var.get()
        if not voice_str or ":" not in voice_str or not voice_str.split(":")[0].isdigit():
            messagebox.showwarning("Voices Not Ready", "Voices are unavailable. Click the 🔄 Refresh button to reload.")
            return

        text = studio.text_entry.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Missing Text", "Please enter text or import a document.")
            return

        threshold = int(self.settings.get("large_text_threshold", 20000))
        if self.settings.get("confirm_large_text", True) and len(text) > threshold:
            if not messagebox.askyesno(
                "Large text",
                f"This text is {len(text):,} characters (threshold {threshold:,}).\n"
                "Generation may take a while. Continue?",
            ):
                return

        if self.backend.is_playing():
            self.stop_audio()

        fmt = studio.format_var.get().replace(".", "")
        stamp = time.strftime("%Y%m%d_%H%M%S")
        self.temp_audio_path = os.path.join(
            self.library_dir, f"tts_{stamp}_{os.urandom(2).hex()}.{fmt}"
        )

        self._generating = True
        studio.status_label.configure(text="Status: Generating preview...")
        studio.gen_btn.configure(state="disabled")
        studio.download_btn.configure(state="disabled")

        self._gen_task = self.loop.create_task(self._run_async_generation(text, fmt, self.temp_audio_path))

    async def _run_async_generation(self, text: str, fmt: str, save_path: str):
        studio = self.frames["Studio"]
        try:
            voice_index = int(studio.voice_var.get().split(":")[0])
            voice_id = self.voices[voice_index]["ShortName"]
            speed = int(round(studio.speed_slider.get()))
            volume = float(studio.volume_slider.get()) / 100.0

            await self.backend.generate_audio_async(
                text, voice_id, speed, volume, fmt, save_path,
                pitch_hz=int(self.settings.get("pitch", 0)),
                retries=int(self.settings.get("retry_attempts", 2)),
            )

            def success():
                self._generating = False
                self.audio_file = save_path
                studio.play_btn.configure(state="normal")
                studio.status_label.configure(text="Status: ✅ Added to Recent Generations")
                studio.gen_btn.configure(state="normal")
                studio.download_btn.configure(state="normal")
                self._add_recent(save_path)
            self.dispatch_gui_task(success)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            err = str(exc)

            def failure():
                self._generating = False
                studio.gen_btn.configure(state="normal")
                studio.download_btn.configure(state="disabled")
                studio.status_label.configure(text="Status: Error")
                messagebox.showerror("Error", f"Generation failed:\n{err}")
            self.dispatch_gui_task(failure)

    # ------------------------------------------------------------------
    # Recent generations (auto-saved library)
    # ------------------------------------------------------------------
    def _in_library(self, path: str) -> bool:
        try:
            return os.path.commonpath(
                [os.path.abspath(path), os.path.abspath(self.library_dir)]
            ) == os.path.abspath(self.library_dir)
        except ValueError:
            return False

    def _refresh_recent_view(self):
        studio = self.frames.get("Studio")
        if studio and hasattr(studio, "refresh_recent_generations"):
            studio.refresh_recent_generations()
        history = self.frames.get("History")
        if history and hasattr(history, "refresh") and self.active_page == "History":
            history.refresh()

    def _add_recent(self, path: str):
        """Put a new generation at the top of Recent Generations and prune the tail."""
        if path in self.recent_generations:
            self.recent_generations.remove(path)
        self.recent_generations.insert(0, path)

        limit = int(self.settings.get("max_history", 50))
        for old in self.recent_generations[limit:]:
            if self._in_library(old) and old != self.audio_file:
                try:
                    os.remove(old)
                except OSError:
                    pass
        self.recent_generations = self.recent_generations[:limit]
        self.save_settings()
        self._refresh_recent_view()

    def delete_entry(self, path: str):
        """Remove an entry from Recent Generations (and its file if auto-saved)."""
        if self._in_library(path):
            prompt = f"Delete this generation and its audio file?\n{os.path.basename(path)}"
        else:
            prompt = (
                f"Remove this entry from Recent Generations?\n{os.path.basename(path)}\n\n"
                "The file on disk is kept."
            )
        if self.settings.get("confirm_delete", True) and not messagebox.askyesno("Delete generation", prompt):
            return
        if path == self.audio_file:
            self.stop_audio()
            self.audio_file = ""
            studio = self.frames["Studio"]
            studio.play_btn.configure(state="disabled")
            studio.download_btn.configure(state="disabled")
        if path in self.recent_generations:
            self.recent_generations.remove(path)
        if self._in_library(path) and os.path.exists(path):
            try:
                os.remove(path)
            except OSError as exc:
                messagebox.showerror("Delete Error", str(exc))
        self.save_settings()
        self._refresh_recent_view()

    def clear_library(self):
        """Delete every auto-saved generation (files you saved elsewhere are untouched)."""
        library_entries = [p for p in self.recent_generations if self._in_library(p)]
        if not library_entries:
            messagebox.showinfo("Nothing to delete", "There are no auto-saved generations.")
            return
        if not messagebox.askyesno(
            "Delete all generated audio",
            f"Permanently delete {len(library_entries)} generated audio file(s)?\n"
            "Copies you saved elsewhere are not affected.",
        ):
            return

        if self._in_library(self.audio_file):
            self.stop_audio()
            self.audio_file = ""
            studio = self.frames["Studio"]
            studio.play_btn.configure(state="disabled")
            studio.download_btn.configure(state="disabled")

        deleted = 0
        for path in library_entries:
            try:
                if os.path.exists(path):
                    os.remove(path)
                deleted += 1
            except OSError:
                continue
            self.recent_generations.remove(path)
        self.save_settings()
        self._refresh_recent_view()
        messagebox.showinfo("Deleted", f"Deleted {deleted} generated audio file(s).")

    def save_entry_as(self, path: str | None = None):
        """Copy a generation (default: the current one) to a location you choose."""
        path = path or self.audio_file
        if not path or not os.path.exists(path):
            messagebox.showwarning("No Audio", "Generate some audio first.")
            return

        fmt = os.path.splitext(path)[1].lstrip(".") or "mp3"
        export_dir = self.get_export_dir()
        os.makedirs(export_dir, exist_ok=True)

        save_path = filedialog.asksaveasfilename(
            defaultextension=f".{fmt}", initialdir=export_dir,
            initialfile=os.path.basename(path),
            filetypes=[(f"{fmt.upper()} files", f"*.{fmt}")],
        )
        if not save_path:
            return
        try:
            shutil.copy2(path, save_path)
        except Exception as exc:
            messagebox.showerror("Save Error", str(exc))
            return

        self.frames["Studio"].status_label.configure(text="Status: ✅ Saved successfully")
        self._after_save_prompt(os.path.dirname(save_path))

    def download_audio(self):
        """Download button: save a copy of the current generation."""
        self.save_entry_as(self.audio_file)

    def _after_save_prompt(self, folder: str):
        mode = self.settings.get("open_folder_after_save", "ask")
        if mode == "always":
            open_folder(folder)
        elif mode == "ask" and messagebox.askyesno("Saved", "File saved. Open the containing folder?"):
            open_folder(folder)

    # ------------------------------------------------------------------
    # Playback
    # ------------------------------------------------------------------
    def _cancel_progress_job(self):
        if self._progress_job is not None:
            try:
                self.after_cancel(self._progress_job)
            except Exception:
                pass
            self._progress_job = None

    def _set_controls(self, play, pause, stop, status=None):
        studio = self.frames["Studio"]
        studio.play_btn.configure(state="normal" if play else "disabled")
        studio.pause_btn.configure(state="normal" if pause else "disabled")
        studio.stop_btn.configure(state="normal" if stop else "disabled")
        if status:
            studio.status_label.configure(text=status)

    def play_audio(self):
        if not self.audio_file or not os.path.exists(self.audio_file):
            return
        self._cancel_progress_job()
        self.is_paused = False
        self.pause_start_time = 0.0
        self.total_paused_duration = 0.0

        try:
            self.duration = self.backend.play(self.audio_file) or 1.0
        except Exception as exc:
            messagebox.showerror("Playback Error", f"Could not play audio:\n{exc}")
            return

        self._set_controls(play=False, pause=True, stop=True, status="Status: ▶️ Playing...")
        self.start_time = time.time()
        self.update_progress()

    def pause_audio(self):
        if self.is_paused:
            return
        self._cancel_progress_job()
        self.backend.pause()
        self.is_paused = True
        self.pause_start_time = time.time()
        self._set_controls(play=True, pause=False, stop=True, status="Status: ⏸ Paused")

    def resume_audio(self):
        if not self.is_paused:
            return
        if self.pause_start_time > 0:
            self.total_paused_duration += time.time() - self.pause_start_time
            self.pause_start_time = 0.0
        self.backend.resume()
        self.is_paused = False
        self._set_controls(play=False, pause=True, stop=True, status="Status: ▶️ Playing...")
        self.update_progress()

    def stop_audio(self):
        self._cancel_progress_job()
        self.backend.stop()
        self.reset_controls()
        self.frames["Studio"].status_label.configure(text="Status: ⏹️ Stopped")

    def update_progress(self):
        self._progress_job = None
        if self.is_paused:
            return
        studio = self.frames["Studio"]

        if self.backend.is_playing():
            elapsed = max(0.0, time.time() - self.start_time - self.total_paused_duration)
            percent = min(elapsed / self.duration, 1.0)
            studio.progress_bar.set(percent)
            e_min, e_sec = divmod(int(elapsed), 60)
            d_min, d_sec = divmod(int(self.duration), 60)
            studio.time_label.configure(
                text=f"{e_min:02d}:{e_sec:02d} / {d_min:02d}:{d_sec:02d} ({int(percent * 100)}%)"
            )
            self._progress_job = self.after(100, self.update_progress)
        else:
            studio.status_label.configure(text="Status: ✅ Finished")
            self.reset_controls()

    def reset_controls(self):
        self.is_paused = False
        self.pause_start_time = 0.0
        self.total_paused_duration = 0.0
        studio = self.frames["Studio"]
        self._set_controls(play=bool(self.audio_file), pause=False, stop=False)
        studio.progress_bar.set(0)
        studio.time_label.configure(text="00:00 / 00:00 (0%)")

    def load_and_play_history(self, file_path):
        if not os.path.exists(file_path):
            messagebox.showerror("File Not Found", f"Could not locate file:\n{file_path}")
            return
        if self.backend.is_playing():
            self.stop_audio()
        self.audio_file = file_path
        self.frames["Studio"].download_btn.configure(state="normal")
        self.play_audio()
