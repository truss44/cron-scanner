"""PyInstaller entry point for the console executable (cron-scanner.exe).

`cron_scanner/scanner.py` uses relative imports, so it cannot be the frozen
script itself; this wrapper imports it as part of the package.
"""
import sys

from cron_scanner.scanner import main

if __name__ == "__main__":
    sys.exit(main())
