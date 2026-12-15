"""PyInstaller entry point for the windowed executable (cron-scanner-gui.exe).

`cron_scanner/gui.py` uses relative imports, so it cannot be the frozen
script itself; this wrapper imports it as part of the package.
"""
import sys

from cron_scanner.gui import main

if __name__ == "__main__":
    sys.exit(main())
