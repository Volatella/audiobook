"""Entry point for the standalone app: window by default, CLI if arguments are given."""
import os
import sys

# windowed builds have no console: give print() somewhere to go
for _n in ("stdout", "stderr"):
    if getattr(sys, _n) is None:
        setattr(sys, _n, open(os.devnull, "w"))

if len(sys.argv) > 1:
    from audiobook.cli import main
else:
    from audiobook.gui import main

raise SystemExit(main())
