"""Point-and-click window: choose a document, pick a voice, press Create."""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .build import build
from .clean import normalize
from .text import load_document
from .tts import BACKENDS, FALLBACK_VOICES, get_backend, list_voices, system_voices

VOICES = FALLBACK_VOICES


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Audiobook Maker")
        self.minsize(560, 360)
        self.q: queue.Queue = queue.Queue()
        self.edge_voices = VOICES
        self.src, self.out, self.cover = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.backend, self.voice = tk.StringVar(value="edge"), tk.StringVar(value=VOICES[0])
        self.rate, self.fmt = tk.IntVar(value=0), tk.StringVar(value="mp3")
        self.split, self.clean = tk.BooleanVar(), tk.BooleanVar(value=True)
        f = ttk.Frame(self, padding=12)
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        r = 0
        for label, var, cmd in [("Document", self.src, self.pick_src), ("Save as", self.out, self.pick_out),
                                ("Cover (optional)", self.cover, self.pick_cover)]:
            ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=3)
            ttk.Entry(f, textvariable=var).grid(row=r, column=1, sticky="ew", padx=6)
            ttk.Button(f, text="Browse…", command=cmd).grid(row=r, column=2)
            r += 1
        ttk.Label(f, text="Engine").grid(row=r, column=0, sticky="w", pady=3)
        eng = ttk.Combobox(f, textvariable=self.backend, values=["edge", "system"], state="readonly", width=12)
        eng.grid(row=r, column=1, sticky="w", padx=6)
        eng.bind("<<ComboboxSelected>>", lambda e: self.engine_changed())
        ttk.Label(f, text="edge = natural voices (internet) · system = offline").grid(row=r, column=1, padx=110, sticky="w")
        r += 1
        ttk.Label(f, text="Voice").grid(row=r, column=0, sticky="w", pady=3)
        self.vbox = ttk.Combobox(f, textvariable=self.voice, values=VOICES)
        self.vbox.grid(row=r, column=1, sticky="ew", padx=6)
        self.prev = ttk.Button(f, text="▶ Preview", command=self.preview)
        self.prev.grid(row=r, column=2); r += 1
        ttk.Label(f, text="Speed %").grid(row=r, column=0, sticky="w", pady=3)
        ttk.Scale(f, from_=-50, to=100, variable=self.rate,
                  command=lambda v: self.rate.set(int(float(v)))).grid(row=r, column=1, sticky="ew", padx=6)
        ttk.Label(f, textvariable=self.rate, width=4).grid(row=r, column=2); r += 1
        opts = ttk.Frame(f); opts.grid(row=r, column=1, sticky="w", padx=6, pady=3); r += 1
        ttk.Radiobutton(opts, text="MP3", value="mp3", variable=self.fmt, command=self.fix_ext).pack(side="left")
        ttk.Radiobutton(opts, text="M4B", value="m4b", variable=self.fmt, command=self.fix_ext).pack(side="left")
        ttk.Checkbutton(opts, text="One file per chapter", variable=self.split).pack(side="left", padx=8)
        ttk.Checkbutton(opts, text="Clean up text", variable=self.clean).pack(side="left")
        self.go = ttk.Button(f, text="Create audiobook", command=self.start)
        self.go.grid(row=r, column=0, columnspan=3, pady=8); r += 1
        self.bar = ttk.Progressbar(f, mode="determinate")
        self.bar.grid(row=r, column=0, columnspan=3, sticky="ew"); r += 1
        self.status = tk.StringVar(value="Choose a document to begin.")
        ttk.Label(f, textvariable=self.status).grid(row=r, column=0, columnspan=3, sticky="w", pady=4)
        self.after(100, self.poll)
        threading.Thread(target=lambda: self.q.put(("voices", list_voices())), daemon=True).start()

    def engine_changed(self) -> None:
        if self.backend.get() == "system":
            vs = system_voices()
            self.vbox.configure(values=vs)
            self.voice.set(vs[0] if vs else "")
        else:
            self.vbox.configure(values=self.edge_voices)
            self.voice.set(self.edge_voices[0])

    def make_backend(self):
        return get_backend(self.backend.get(), self.voice.get() or None, f"{self.rate.get():+d}%")

    def preview(self) -> None:
        self.prev.state(["disabled"])
        self.status.set("Making a preview…")

        def run() -> None:
            try:
                import tempfile
                out = Path(tempfile.gettempdir()) / "audiobook-preview.mp3"
                self.make_backend().synth("Hello! This is how your audiobook will sound.", out)
                self.q.put(("preview", str(out)))
            except Exception as e:
                self.q.put(("error", f"Preview failed: {e}"))
        threading.Thread(target=run, daemon=True).start()

    def pick_src(self) -> None:
        p = filedialog.askopenfilename(filetypes=[("Documents", "*.txt *.md *.html *.htm *.epub *.pdf"), ("All", "*")])
        if p:
            self.src.set(p)
            self.out.set(str(Path(p).with_suffix("." + self.fmt.get())))

    def pick_out(self) -> None:
        p = filedialog.asksaveasfilename(defaultextension="." + self.fmt.get(),
                                         filetypes=[("Audiobook", "*.mp3 *.m4b")])
        if p:
            self.out.set(p)

    def pick_cover(self) -> None:
        p = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png")])
        if p:
            self.cover.set(p)

    def fix_ext(self) -> None:
        if self.out.get():
            self.out.set(str(Path(self.out.get()).with_suffix("." + self.fmt.get())))

    def start(self) -> None:
        if not self.src.get():
            messagebox.showwarning("Audiobook Maker", "Please choose a document first.")
            return
        self.fix_ext() if not self.out.get() else None
        out = Path(self.out.get() or Path(self.src.get()).with_suffix("." + self.fmt.get()))
        self.out.set(str(out))
        self.go.state(["disabled"])
        self.status.set("Reading document…")
        threading.Thread(target=self.work, args=(out,), daemon=True).start()

    def work(self, out: Path) -> None:
        try:
            src = Path(self.src.get())
            text = load_document(src)
            if self.clean.get():
                text = normalize(text)
            be = self.make_backend()

            def prog(msg: str) -> None:
                done, total = msg.split("]")[0].strip("[").split("/")
                self.q.put(("progress", int(done), int(total), msg.split("] ", 1)[-1]))

            build(text, out, be, title=src.stem, progress=prog, split=self.split.get(),
                  cover=Path(self.cover.get()) if self.cover.get() else None)
            self.q.put(("done", str(out)))
        except Exception as e:  # show any failure to the user
            self.q.put(("error", str(e)))

    def poll(self) -> None:
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "voices":
                    self.edge_voices = m[1] or VOICES
                    if self.backend.get() == "edge":
                        self.vbox.configure(values=self.edge_voices)
                elif m[0] == "preview":
                    self.prev.state(["!disabled"])
                    self.status.set("Preview ready.")
                    open_file(m[1])
                elif m[0] == "progress":
                    self.bar.configure(maximum=m[2], value=m[1])
                    self.status.set(f"Speaking… {m[1]} of {m[2]} parts, {m[3]}")
                else:
                    self.go.state(["!disabled"])
                    self.prev.state(["!disabled"])
                    if m[0] == "done":
                        self.status.set(f"Done: {m[1]}")
                        if messagebox.askyesno("Audiobook Maker", "Audiobook ready. Play it now?"):
                            open_file(m[1])
                    else:
                        self.status.set("Failed.")
                        messagebox.showerror("Audiobook Maker", m[1])
        except queue.Empty:
            pass
        self.after(100, self.poll)


def open_file(path: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])


def main() -> int:
    App().mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
