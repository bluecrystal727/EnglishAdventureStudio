# English Adventure Studio 0.6

Windows editor for [English Adventure](https://github.com/bluecrystal727/EnglishAdventure). Author and publish dialogue lessons offline. This repository contains the source and packaging tools. Keep student exports, the draft database, signing keys, voice models and built executable out of version control.

## First setup from source

Use Windows x64 with Python 3.12 including Tk. For a fresh publisher, clone both repositories into the same workspace as shown below. Existing publishers should restore their original workspace and Windows profile instead of running the sample initializer.

```powershell
git clone https://github.com/bluecrystal727/EnglishAdventure.git outputs/EnglishAdventure
git clone https://github.com/bluecrystal727/EnglishAdventureStudio.git outputs/EnglishAdventureStudio
Set-Location outputs/EnglishAdventureStudio
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --target ..\..\work\voice-deps --no-deps piper-tts==1.3.0 onnxruntime==1.22.0
.\.venv\Scripts\python.exe -m unittest -v
```

Provision the following local resources under the workspace's `work` directory. Download the models and matching ONNX JSON configuration files from the linked repositories. Check the [voice hashes and notices](https://github.com/bluecrystal727/EnglishAdventure#play).

| Resource | Location relative to work |
| --- | --- |
| [LJSpeech medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/medium) | `lj.onnx` and `lj.onnx.json` |
| [LibriTTS-R medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/libritts_r/medium) | `libri.onnx` and `libri.onnx.json` |
| [ZIPA small int8 vocabulary](https://github.com/bluecrystal727/EnglishAdventure#zipa-evaluation-preview-for-ldplayer) | `zipa-evaluation-bundle/assets/speech/tokens.txt` |

Run `.\.venv\Scripts\python.exe samples.py` once to create the Windows-protected publisher, seed the two example books and provision the sibling Android project. Use `.\.venv\Scripts\python.exe Studio.pyw` to launch the editor or `& '.\Build Studio.ps1' -PythonPath .\.venv\Scripts\python.exe` to package it. Build the Android app once after provisioning so it trusts this publisher. The sample-only Android build uses a separate identity.

## Publish a textbook

1. Double-click **EnglishAdventureStudio.exe** on this PC. The first launch can take a few seconds while the offline voice files unpack. Choose a sample or **New textbook**. Each new book has a permanent ID.
2. Select an audience, proficiency (Pre-A1 through C2) and visual theme independently. Playful includes the fox. Adventure, Modern and Academic have distinct palettes and covers. Role play and Dictation are optional. Repeating each line is always available.
3. Give the lesson a unit and title, then paste the script. Use one speaker turn per line. A vertical bar introduces an optional translation or hint.

       Maya: May I borrow this book? | Ask politely with “May I …?”
       Leo: Of course. Do you have your student card?
       Maya: Yes, here it is.
       Leo: Thank you.

4. Choose voices for the first speaker and everyone else. Click a line, then **Play current line** to review the synthetic voice and phonemes. Keep turns within six seconds. Choose **Add lesson** for another dialogue. Rearrange lessons with the move buttons. Use **Save draft** or Ctrl+S. Switching books and lessons also saves.
5. **Publish .dat** validates the whole book and renders new audio and pronunciation targets offline. Wait for the revision number. **Open exports** opens the sibling Books folder. Only share the desired .dat files. The examples use Campus.dat and Park.dat. New books use their permanent ID for the filename. Keep the same draft when publishing a new edition.
6. On this PC double-click **Copy books to LDPlayer.cmd** with emulator-5554 running. It copies all .dat files in Books, replacing same-named files in Documents/EnglishAdventure on the emulator. Tap **Refresh** in the preview library after copying. On another Android device, copy the files manually and use **Connect folder** once, or **Open .dat** for a single copy. Opening a single file does not link its folder.

## On the student device

Choose a textbook, then a lesson. Select a character. The other parts play automatically. Tap **Record my line** and then **Stop recording** or let six seconds elapse. Listen back, compare with the example, expand experimental sound details if available, then choose **Next line**. The app only starts the microphone on request. **Repeat each line** models every turn. **Dictation** checks typed words without scoring speech. **Adventure World** opens the original kids' games.

The app reads a connected folder on a fresh app start and on Refresh. It checks direct children ending in .dat. The app keeps a private copy of each installed edition, so disconnecting a folder or removing a distribution file keeps the installed copy. Newer versions replace the previous edition only after validation. Identical dialogue lines retain progress when moved within their lesson. Changes to the speaker or English wording create a new practice item. Progress belongs to the active local profile. Clearing app storage or uninstalling removes it.

## Storage and trust

The Windows x64 executable includes Python, Tk, NumPy, cryptography, Piper, ONNX Runtime, both voices, the sound vocabulary and the player's public verification material and shared reader key. It runs offline without a separate Python installation. Keep the executable in this folder to use the current books and exports automatically. If moved, Studio may ask you to select your original **studio-private** directory. Use the same Windows account. Published files go to the sibling Books directory in this layout. Use **Open exports** to locate them.

The two sample books contain original practice scripts. See the Android README for voice provenance. Review synthesized speech and IPA before using course material with students.

Drafts are encrypted as individual SQLite records. **Back up work/studio-private and the Windows profile securely.** The signing key in publisher.dpapi and the draft payloads in books.sqlite are protected with Windows DPAPI for this Windows user. A file copy alone may be unusable after changing the Windows installation or account. Losing the publisher key prevents publishing updates for this player. Keep these files out of exports and version control. Never run samples.py against an existing publisher. It provisions a fresh project only.

The package uses an eight-byte EABK0001 header, big-endian manifest length, encrypted JSON manifest, individually encrypted WAV blocks and a 256-byte RSA/SHA-256 signature over all preceding bytes. Each encrypted block has a fresh 12-byte nonce and AES-256-GCM tag with the header as authenticated data. The APK holds the shared reader key and RSA public key. Encryption discourages casual inspection. Anyone with sufficient access to the player can potentially recover distributed material. Only the admin machine has the signing key. No device activation or copy control is implemented.

## Current limits

- Published content consists of dialogues, hints, generated speech, themes and activity settings. A .dat file cannot introduce new executable game types.
- One package supports up to 250 lessons, 100 lines per lesson, a 2 MiB encrypted manifest and 256 MiB total. Audio is generated locally in US English. This version does not include a PDF scanner or an audio file importer.
- The ZIPA preview is for x86-64 emulators and provides experimental acoustic comparisons. It has not been calibrated as a learner grade. The standard build requires separate model provisioning for assessment.
- The executable is an unsigned Windows admin tool. Distribute only the student APK and published books.

## Rebuild on this PC

Use **Build Studio.ps1** from PowerShell. It uses the workspace Python 3.12 runtime, Tk, NumPy, cryptography, work/voice-deps, work/lj.onnx, work/libri.onnx, both matching JSON files, the ZIPA vocabulary and the existing Android project resources. PyInstaller is installed locally under work/studio-packaging on the first build. **Start Studio.cmd** remains available to run the source version.

The build runs `EnglishAdventureStudio.exe --self-test` and writes the result to `%TEMP%\EnglishAdventureStudio-check.txt`. This opens the real draft database read-only, initializes the editor, publishes a temporary two-voice dialogue and checks its signature, audio and phonemes. It does not advance any book revision.
