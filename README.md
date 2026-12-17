Text To Speech Studio 🎙️

A sleek, modern desktop application for Windows designed for generating, previewing, managing, and exporting custom text-to-speech audio files with persistent workspace state, fine-grained voice and playback controls, and built-in document import.

✨ Features

Modern Workspace UI: Dark-mode interface across Studio, History, and Settings views that keeps your editor text, voice selection, sliders, and playback state intact when switching pages.

Neural Voice & Audio Parameters: Powered by edge-tts with live locale filtering (en-US, en-GB, en-AU, en-CA, en-IN, or All), metadata tags for gender and language, and controls for speed, volume, and pitch (-50 to +50 Hz).

Out-of-the-Box .mp3 & .wav Export: Export directly to .mp3 or .wav using the bundled FFmpeg binary—no separate FFmpeg installation or flashing console windows required.

Automatic History & Unified History Page: Every generation is saved automatically under Documents/TextToSpeechStudio/Generated and appears at the top of Recent Generations and the unified History tab with ▶ Play, 💾 Save As, and 🗑 Delete actions.

Background Document Import: Asynchronously imports .txt, .docx (including tables), .pdf, .rtf, and .odt documents up to 25 MB with clear error messages for password-protected or scanned PDFs.

Customizable Themes & Preferences: Switch between color palettes (including Cyberpunk, Ocean Breeze, Forest, and Midnight) in Settings, and configure prompts, limits, default folders, and cache cleanup in Preferences (🔧).

🖼️ Visual Preview

<img width="1198" height="833" alt="Screenshot 2026-07-29 194027" src="https://github.com/user-attachments/assets/e3561d4c-18c2-471f-8fae-1096a35a06e5" />

<img width="1208" height="844" alt="Screenshot 2026-07-29 194019" src="https://github.com/user-attachments/assets/1a480b9e-40c2-4eb2-9b02-2571dbe0a3f0" />

<img width="1197" height="840" alt="Screenshot 2026-07-29 194008" src="https://github.com/user-attachments/assets/a86c77ff-769d-4f11-b2ea-474d23fef541" />

📥 Download & Installation

Go to the Releases section on the right side of this page.

Download the latest TextToSpeechStudio.exe file.

Double-click TextToSpeechStudio.exe to launch—no Python environment or external FFmpeg setup required!

System Requirements

OS: Windows 10 / 11 (64-bit)

User Data Location: Settings, preview cache, exports, and auto-saved audio are stored in Documents/TextToSpeechStudio.

🚀 How to Use

Input Text: Type or paste text into the editor, or click 📁 Import File to load a .txt, .docx, .pdf, .rtf, or .odt document.

Configure Voice & Audio: Choose your preferred voice, locale filter, speed, volume, pitch, and output format (.mp3 or .wav).

Generate: Click ⚡ GENERATE (or press Ctrl+Enter inside the editor) to synthesize audio and add it to Recent Generations.

Play & Export: Use the transport bar or Recent Generations / History rows to play, pause, stop, or click 💾 Save Copy / 💾 Save As to save a copy anywhere on your computer.

🛠️ Running & Building From Source

If you want to run or package the project directly from source:

Install dependencies:

pip install -r requirements.txt


Launch from the project root:

python main.py


Package with PyInstaller:

pyinstaller TextToSpeechStudio.spec


Project Structure

TextToSpeechStudio/
├── main.py                     # Entry point and asyncio event loop setup
├── TextToSpeechStudio.spec     # PyInstaller build configuration
├── requirements.txt            # Python dependencies
├── LICENSE                     # Project license
├── README.md                   # Documentation and release notes
├── app/
│   ├── __init__.py
│   ├── backend.py              # TTS generation, retries, document parsing, FFmpeg & playback
│   ├── config.py               # Paths, themes, default settings, validation & atomic persistence
│   ├── dialogs.py              # Preferences dialog
│   ├── gui.py                  # Main application window, navigation & state coordination
│   ├── history_view.py         # Unified generation & export history view
│   ├── settings_view.py        # Appearance, folder paths & storage management view
│   ├── studio_view.py          # Text editor, voice parameters & playback controls
│   └── widgets.py              # Reusable UI components
├── assets/
│   ├── icon.ico
│   ├── icon.jpg
│   └── TTS.png
└── licenses/
    └── FFMPEG_LICENSE.txt      # Third-party FFmpeg license


⬆️ Upgrade Notes

Auto-saved audio lives in Documents/TextToSpeechStudio/Generated and is trimmed to your Max history setting; files you saved elsewhere are never deleted.

New options get default values, and your existing settings are preserved.

The download is larger than v1.0.0 because FFmpeg is included.

---

### 🐼 About Obinyx Labs

This project is developed and maintained by **[Obinyx Labs](https://obinyxlabs.com)** — an independent solo studio building purposeful automation tools, security utilities, and interactive software.

*Engineered with a purpose.*

* 🌐 **Website:** [obinyxlabs.com](https://obinyxlabs.com)
* 📫 **Contact:** [contact@obinyxlabs.com](mailto:contact@obinyxlabs.com)


📄 License, Terms & Third-Party Software

Text To Speech Studio is distributed under custom terms allowing free personal use while restricting modification and redistribution. See the full See [`LICENSE`](License.md). file for details.

This release bundles FFmpeg, which is distributed under its own license. The FFmpeg license text is included with this release (see licenses/FFMPEG_LICENSE.txt and FFMPEG_LICENSE.txt in the release assets). FFmpeg is not covered by this project's license.
