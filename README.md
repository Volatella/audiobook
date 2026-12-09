# audiobook

Turn a document of any length into an MP3 audiobook.

```bash
pip install .            # requires ffmpeg on PATH
audiobook mybook.epub -v en-GB-RyanNeural -r +10%
```

- Outputs: `.mp3` or `.m4b` (`-o book.m4b`), with chapters; `--cover art.jpg` embeds cover art
- Inputs: `.txt`, `.md`, `.html`, `.epub`, `.pdf` (`pip install .[pdf]`)
- Backends: `edge` (neural voices, online, default), `espeak` (offline), `silent` (testing)
- Long documents are split into chunks, synthesized in parallel (`-j`), detects chapters (`Chapter 1`, `# Heading`, …) and embeds them as MP3 chapter markers (`--split` also writes one file per chapter), and **resumable** — rerun the same command after an interruption and finished chunks are reused.

Each merge to `main` publishes a release with a ready-to-run `audiobook.pyz` (`python audiobook.pyz book.txt`) and a sample MP3. See `ROADMAP.md`.
