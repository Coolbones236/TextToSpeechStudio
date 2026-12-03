import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
import time

import docx
import edge_tts
import PyPDF2
import pygame
import pypandoc
from edge_tts.exceptions import EdgeTTSException

try:
    import aiohttp
    _NETWORK_ERRORS = (aiohttp.ClientError, asyncio.TimeoutError, EdgeTTSException, OSError)
except ImportError:  # pragma: no cover
    _NETWORK_ERRORS = (asyncio.TimeoutError, EdgeTTSException, OSError)

SUPPORTED_EXTENSIONS = (".txt", ".docx", ".pdf", ".rtf", ".odt")
MAX_IMPORT_BYTES = 25 * 1024 * 1024  # refuse absurdly large imports


def extract_text_from_file(path: str) -> str:
    """Parse text from supported document formats, with clear error messages."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    if os.path.getsize(path) > MAX_IMPORT_BYTES:
        raise ValueError(f"File is too large (limit {MAX_IMPORT_BYTES // (1024 * 1024)} MB).")

    ext = os.path.splitext(path)[1].lower()

    if ext == ".txt":
        return _read_text_file(path)
    if ext == ".docx":
        document = docx.Document(path)
        parts = [p.text for p in document.paragraphs if p.text]
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" ".join(cells))
        return "\n".join(parts)
    if ext == ".pdf":
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            if reader.is_encrypted:
                raise ValueError("This PDF is password-protected.")
            chunks = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(c for c in chunks if c.strip())
        if not text:
            raise ValueError("No selectable text found (scanned PDFs need OCR).")
        return text
    if ext in (".rtf", ".odt"):
        return pypandoc.convert_file(path, "plain")
    raise ValueError(f"Unsupported file format: {ext or '(none)'}")


def _read_text_file(path: str) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            with open(path, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeError, UnicodeDecodeError):
            continue
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _signed(value: int, suffix: str) -> str:
    return f"{value:+d}{suffix}"


class TTSProcessor:
    """Text-to-speech generation (edge-tts) and playback (pygame)."""

    def __init__(self, cache_dir: str):
        self.voices: list[dict] = []
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)
        self.purge_stale_cache()
        if not pygame.mixer.get_init():
            pygame.mixer.init()

    # ---- voices -------------------------------------------------------
    async def load_voices_async(self, locale: str = "en-US") -> list[dict]:
        """Fetch voices; locale 'All' disables filtering."""
        all_voices = await edge_tts.list_voices()
        if locale and locale != "All":
            all_voices = [v for v in all_voices if v.get("Locale") == locale]
        self.voices = sorted(all_voices, key=lambda v: v.get("ShortName", ""))
        return self.voices

    def get_voices(self) -> list[dict]:
        return self.voices

    # ---- generation ---------------------------------------------------
    async def generate_audio_async(
        self,
        text: str,
        voice_id: str,
        speed_level: int,
        volume_level: float,
        fmt: str,
        save_path: str,
        pitch_hz: int = 0,
        retries: int = 2,
    ):
        """Generate audio without blocking the GUI. Retries on transient network errors."""
        speed_level = max(1, min(10, speed_level))
        volume_level = max(0.0, min(1.0, volume_level))
        pitch_hz = max(-50, min(50, int(pitch_hz)))

        rate = _signed((speed_level - 5) * 20, "%")
        volume = _signed(int((volume_level - 1.0) * 100), "%")
        pitch = _signed(pitch_hz, "Hz")

        fd, temp_mp3 = tempfile.mkstemp(suffix=".mp3", dir=self.cache_dir)
        os.close(fd)

        try:
            await self._save_with_retry(text, voice_id, rate, volume, pitch, temp_mp3, retries)

            if fmt.lower() == "wav":
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(None, self._convert_mp3_to_wav, temp_mp3, save_path)
            else:
                if os.path.exists(save_path):
                    self.stop()
                    os.remove(save_path)
                os.replace(temp_mp3, save_path)
        finally:
            if os.path.exists(temp_mp3):
                try:
                    os.remove(temp_mp3)
                except OSError:
                    pass

    @staticmethod
    async def _save_with_retry(text, voice_id, rate, volume, pitch, dest, retries):
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            try:
                communicate = edge_tts.Communicate(
                    text, voice_id, rate=rate, volume=volume, pitch=pitch
                )
                await communicate.save(dest)
                return
            except _NETWORK_ERRORS as exc:
                last_error = exc
                if attempt < retries:
                    await asyncio.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Speech service unreachable after {retries + 1} attempt(s): {last_error}")

    @staticmethod
    def find_ffmpeg() -> str | None:
        """Locate FFmpeg: bundled with the app, next to the .exe/script, or on PATH."""
        exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        folders = [
            getattr(sys, "_MEIPASS", None),                      # PyInstaller bundle
            os.path.dirname(os.path.abspath(sys.executable)),    # next to the .exe
            os.path.dirname(os.path.abspath(__file__)),          # next to the source
        ]
        for folder in filter(None, folders):
            candidate = os.path.join(folder, exe)
            if os.path.isfile(candidate):
                return candidate
        return shutil.which("ffmpeg")

    @classmethod
    def _convert_mp3_to_wav(cls, mp3_path: str, wav_path: str):
        ffmpeg = cls.find_ffmpeg()
        if not ffmpeg:
            raise RuntimeError("WAV export needs FFmpeg, but it could not be found.")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        result = subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", mp3_path, wav_path],
            capture_output=True, text=True, creationflags=flags,
        )
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg conversion failed: {result.stderr.strip()[:300]}")

    # ---- playback -----------------------------------------------------
    @staticmethod
    def get_audio_length(file_path: str) -> float:
        try:
            from mutagen import File as MutagenFile
            info = MutagenFile(file_path)
            if info is not None and info.info.length:
                return float(info.info.length)
        except Exception:
            pass
        sound = pygame.mixer.Sound(file_path)
        try:
            return sound.get_length()
        finally:
            del sound

    def play(self, file_path: str) -> float:
        self.stop()
        pygame.mixer.music.load(file_path)
        pygame.mixer.music.play()
        return self.get_audio_length(file_path)

    def pause(self):
        if pygame.mixer.get_init():
            pygame.mixer.music.pause()

    def resume(self):
        if pygame.mixer.get_init():
            pygame.mixer.music.unpause()

    def stop(self):
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()

    def is_playing(self) -> bool:
        return bool(pygame.mixer.get_init() and pygame.mixer.music.get_busy())

    # ---- cache --------------------------------------------------------
    def purge_stale_cache(self, max_age_hours: float = 24.0):
        """Remove leftovers from crashed sessions."""
        cutoff = time.time() - max_age_hours * 3600
        for name in os.listdir(self.cache_dir):
            path = os.path.join(self.cache_dir, name)
            try:
                if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                    os.remove(path)
            except OSError:
                pass

    def cleanup_cache(self, purge: bool = True):
        """Stop audio, shut down the mixer and optionally delete the cache directory."""
        self.stop()
        if pygame.mixer.get_init():
            pygame.mixer.quit()
        if purge and os.path.exists(self.cache_dir):
            try:
                shutil.rmtree(self.cache_dir)
            except OSError as exc:
                print(f"Error purging sound cache: {exc}")
