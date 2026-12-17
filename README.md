# 🎙️ Text To Speech Studio

**A sleek, modern Windows desktop application for generating, previewing, managing, and exporting neural text-to-speech audio.**

Built with persistent workspace state, fine-grained voice controls, bundled FFmpeg exporting, and asynchronous document import—all in a standalone, zero-setup executable.

![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011%20(64--bit)-0078D6?style=flat-square&logo=windows)
![Engine](https://img.shields.io/badge/Engine-edge--tts-blueviolet?style=flat-square)
![Export](https://img.shields.io/badge/Export-.mp3%20%7C%20.wav-success?style=flat-square)
![License](https://img.shields.io/badge/License-Custom%20Personal%20Use-lightgrey?style=flat-square)

---

## ✨ Features

* **Persistent Dark-Mode Workspace:** Navigate seamlessly across **Studio**, **History**, and **Settings** without losing your editor text, voice selection, slider values, or playback state.
* **Neural Voice & Audio Controls:** Powered by `edge-tts` with live locale filtering (`en-US`, `en-GB`, `en-AU`, `en-CA`, `en-IN`, or `All`), gender/language metadata tags, and granular controls for **speed**, **volume**, and **pitch** (`-50` to `+50 Hz`).
* **Zero-Setup `.mp3` & `.wav` Export:** Export directly using the bundled FFmpeg binary—no external installation or flashing console windows required.
* **Unified Generation History:** Every audio generation is auto-saved to `Documents/TextToSpeechStudio/Generated` and appears at the top of **Recent Generations** and the **History** tab with quick **▶ Play**, **💾 Save As**, and **🗑 Delete** actions.
* **Background Document Import:** Asynchronously import `.txt`, `.docx` (including tables), `.pdf`, `.rtf`, and `.odt` files up to **25 MB**, with clear error handling for password-protected or scanned PDFs.
* **Customizable Themes & Preferences:** Switch between built-in color palettes (*Cyberpunk*, *Ocean Breeze*, *Forest*, *Midnight*) in **Settings**, and configure prompts, history limits, default directories, and cache cleanup in **Preferences (🔧)**.

---

## 🖼️ Visual Preview

<p align="center">
  <img width="1198" height="833" alt="Studio View" src="https://github.com/user-attachments/assets/e3561d4c-18c2-471f-8fae-1096a35a06e5" />
  <br />
  <img width="1208" height="844" alt="History View" src="https://github.com/user-attachments/assets/1a480b9e-40c2-4eb2-9b02-2571dbe0a3f0" />
  <br />
  <img width="1197" height="840" alt="Settings View" src="https://github.com/user-attachments/assets/a86c77ff-769d-4f11-b2ea-474d23fef541" />
</p>

---

## 📥 Download & Installation

1. Go to the **Releases** section on the right side of this repository.
2. Download the latest `TextToSpeechStudio.exe`.
3. Double-click `TextToSpeechStudio.exe` to launch—no Python environment or external FFmpeg setup required.

### System Requirements
* **OS:** Windows 10 / 11 (64-bit)
* **User Data Location:** Settings, preview cache, exports, and auto-saved audio are stored in `Documents/TextToSpeechStudio`.

---

## 🚀 Quick Start

1. **Input Text:** Type or paste text directly into the editor, or click **📁 Import File** to load a `.txt`, `.docx`, `.pdf`, `.rtf`, or `.odt` document.
2. **Configure Audio:** Select your voice, locale filter, speed, volume, pitch, and output format (`.mp3` or `.wav`).
3. **Generate:** Click **⚡ GENERATE** (or press `Ctrl+Enter` inside the editor) to synthesize the audio and add it to **Recent Generations**.
4. **Play & Export:** Use the transport bar or history rows to play, pause, or stop playback, and click **💾 Save Copy** / **💾 Save As** to export a copy anywhere on your PC.

---

## 🛠️ Running & Building From Source

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch from the project root:**
   ```bash
   python main.py
   ```

3. **Package with PyInstaller:**
   ```bash
   pyinstaller TextToSpeechStudio.spec
   ```

<details>
<summary><strong>📂 Project Structure</strong> (click to expand)</summary>

```text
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
```

</details>

---

## ⬆️ Upgrade Notes

* Auto-saved audio is stored in `Documents/TextToSpeechStudio/Generated` and automatically trimmed to your **Max history** setting; files saved elsewhere are never deleted.
* New configuration options receive default values automatically while preserving your existing settings.
* The executable size is larger than `v1.0.0` due to the bundled FFmpeg binary.

---

## 🐼 About Obinyx Labs

Developed and maintained by **[Obinyx Labs](https://obinyxlabs.com)** — an independent solo studio building purposeful automation tools, security utilities, and interactive software.

*Engineered with a purpose.*

* 🌐 **Website:** [obinyxlabs.com](https://obinyxlabs.com)
* 📫 **Contact:** [contact@obinyxlabs.com](mailto:contact@obinyxlabs.com)

---

## 📄 License & Third-Party Software

Text To Speech Studio is distributed under custom terms allowing free personal use while restricting modification and redistribution. See the [`LICENSE`](LICENSE) file for full details.

This release bundles **FFmpeg**, which is distributed under its own license and is not covered by this project's license. The full FFmpeg license text is included in [`licenses/FFMPEG_LICENSE.txt`](licenses/FFMPEG_LICENSE.txt) and in the release assets (`FFMPEG_LICENSE.txt`).
