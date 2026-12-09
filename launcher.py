"""Entry point for the standalone app: window by default, CLI if arguments are given."""
import sys

if len(sys.argv) > 1:
    from audiobook.cli import main
else:
    from audiobook.gui import main

raise SystemExit(main())
