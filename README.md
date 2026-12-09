# audiobook

## Click-and-run (no installs)

1. Open the [latest release](https://github.com/Volatella/audiobook/releases/latest).
2. Download the zip for your computer: `AudiobookMaker-Windows.zip`, `AudiobookMaker-macOS.zip` or `AudiobookMaker-Linux.zip`.
3. Unzip and double-click **AudiobookMaker**. Choose a document, pick a voice, press **Create audiobook**.

Everything (Python, ffmpeg) is bundled. The default voices need an internet connection; choose engine **system** to use your computer's built-in voices offline. Press **▶ Preview** to hear a voice first.
Windows SmartScreen / macOS Gatekeeper may warn because the app is unsigned: choose "More info → Run anyway" (Windows) or right-click → Open (macOS).

## Command line

Turn a document of any length into an MP3 audiobook.

```bash
pip install .            # requires ffmpeg on PATH
audiobook mybook.epub -v en-GB-RyanNeural -r +10%
```

- Outputs: `.mp3` or `.m4b` (`-o book.m4b`), with chapters; `--cover art.jpg` embeds cover art
- Text cleanup: expands abbreviations (Dr., e.g.), numbers, years, money and percentages; drops PDF page numbers and running headers (`--no-clean` to skip)
- `audiobook --list-voices en-GB` lists voices; progress shows percent and time remaining
- Inputs: `.txt`, `.md`, `.html`, `.epub`, `.pdf` (`pip install .[pdf]`)
- Backends: `edge` (neural voices, online, default), `system` (offline, uses the voices built into Windows/macOS), `espeak` (offline), `silent` (testing)
- Long documents are split into chunks, synthesized in parallel (`-j`), detects chapters (`Chapter 1`, `# Heading`, …) and embeds them as MP3 chapter markers (`--split` also writes one file per chapter), and **resumable** — rerun the same command after an interruption and finished chunks are reused.

Each merge to `main` publishes a release with a ready-to-run `audiobook.pyz` (`python audiobook.pyz book.txt`) and a sample MP3. See `ROADMAP.md`.
