🎙️ Text To Speech Studio

A sleek, modern Windows desktop application for generating, previewing, managing, and exporting neural text-to-speech audio.

Built with persistent workspace state, fine-grained voice controls, bundled FFmpeg exporting, and asynchronous document import—all in a standalone, zero-setup executable.

✨ Features

Persistent Dark-Mode Workspace: Navigate seamlessly across Studio, History, and Settings without losing your editor text, voice selection, slider values, or playback state.

Neural Voice & Audio Controls: Powered by edge-tts with live locale filtering (en-US, en-GB, en-AU, en-CA, en-IN, or All), gender/language metadata tags, and granular controls for speed, volume, and pitch (-50 to +50 Hz).

Zero-Setup .mp3 & .wav Export: Export directly using the bundled FFmpeg binary—no external installation or flashing console windows required.

Unified Generation History: Every audio generation is auto-saved to Documents/TextToSpeechStudio/Generated and appears at the top of Recent Generations and the History tab with quick ▶ Play, 💾 Save As, and 🗑 Delete actions.

Background Document Import: Asynchronously import .txt, .docx (including tables), .pdf, .rtf, and .odt files up to 25 MB, with clear error handling for password-protected or scanned PDFs.

Customizable Themes & Preferences: Switch between built-in color palettes (Cyberpunk, Ocean Breeze, Forest, Midnight) in Settings, and configure prompts, history limits, default directories, and cache cleanup in Preferences (🔧).

🖼️ Visual Preview

<p align="center">
  <img width="1198" height="833" alt="Studio View" src="https://github.com/user-attachments/assets/e3561d4c-18c2-471f-8fae-1096a35a06e5" />
  <br />
  <img width="1208" height="844" alt="History View" src="https://github.com/user-attachments/assets/1a480b9e-40c2-4eb2-9b02-2571dbe0a3f0" />
  <br />
  <img width="1197" height="840" alt="Settings View" src="https://github.com/user-attachments/assets/a86c77ff-769d-4f11-b2ea-474d23fef541" />
</p>



📥 Download & Installation

Go to the Releases section on the right side of this repository.

Download the latest TextToSpeechStudio.exe.

Double-click TextToSpeechStudio.exe to launch—no Python environment or external FFmpeg setup required.

System Requirements

OS: Windows 10 / 11 (64-bit)

User Data Location: Settings, preview cache, exports, and auto-saved audio are stored in Documents/TextToSpeechStudio.

🚀 Quick Start

Input Text: Type or paste text directly into the editor, or click 📁 Import File to load a .txt, .docx, .pdf, .rtf, or .odt document.

Configure Audio: Select your voice, locale filter, speed, volume, pitch, and output format (.mp3 or .wav).

Generate: Click ⚡ GENERATE (or press Ctrl+Enter inside the editor) to synthesize the audio and add it to Recent Generations.

Play & Export: Use the transport bar or history rows to play, pause, or stop playback, and click 💾 Save Copy / 💾 Save As to export a copy anywhere on your PC.

🛠️ Running & Building From Source

Install dependencies:

pip install -r requirements.txt


Launch from the project root:

python main.py


Package with PyInstaller:

pyinstaller TextToSpeechStudio.spec


⬆️ Upgrade Notes

Auto-saved audio is stored in Documents/TextToSpeechStudio/Generated and automatically trimmed to your Max history setting; files saved elsewhere are never deleted.

New configuration options receive default values automatically while preserving your existing settings.

The executable size is larger than v1.0.0 due to the bundled FFmpeg binary.

🐼 About Obinyx Labs

Developed and maintained by Obinyx Labs — an independent solo studio building purposeful automation tools, security utilities, and interactive software.

Engineered with a purpose.

🌐 Website: obinyxlabs.com

📫 Contact: contact@obinyxlabs.com

📄 License & Third-Party Software

Text To Speech Studio is distributed under custom terms allowing free personal use while restricting modification and redistribution. See the LICENSE file for full details.

This release bundles FFmpeg, which is distributed under its own license and is not covered by this project's license. The full FFmpeg license text is included in licenses/FFMPEG_LICENSE.txt and in the release assets (FFMPEG_LICENSE.txt).
