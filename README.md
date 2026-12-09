# audiobook

## Click-and-run

Download `audiobook.pyz` from the latest release and double-click it (or run `python audiobook.pyz` with no arguments). A window opens: choose a document, pick a voice and speed, press **Create audiobook**, then play it. Needs Python 3 and ffmpeg installed.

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
- Backends: `edge` (neural voices, online, default), `espeak` (offline), `silent` (testing)
- Long documents are split into chunks, synthesized in parallel (`-j`), detects chapters (`Chapter 1`, `# Heading`, …) and embeds them as MP3 chapter markers (`--split` also writes one file per chapter), and **resumable** — rerun the same command after an interruption and finished chunks are reused.

Each merge to `main` publishes a release with a ready-to-run `audiobook.pyz` (`python audiobook.pyz book.txt`) and a sample MP3. See `ROADMAP.md`.
