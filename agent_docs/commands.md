# Development Commands

## Environment

```bash
# First-time setup (creates ./venv and installs requirements)
./run.sh --install

# Windows PowerShell equivalent
./run.ps1 -Install
```

## Running the scanner

```bash
# Default: scan current user's crontab for next 24h, CSV to timestamped file
./run.sh

# Pass arguments through to cron_scanner
./run.sh --args="--file ./sample_crontab.txt --time-span 7d --format json --output out.json"

# Run the module directly (inside venv)
python -m cron_scanner.scanner --file ./sample_crontab.txt --format md --output out.md

# Installed console script
cron-scanner --help
```

## Running the GUI

```bash
./run.sh --gui                          # sets up the venv, checks Tkinter, opens the GUI
./run.ps1 -Gui [-File .\crontab.txt]    # Windows
python -m cron_scanner.gui --file ./sample_crontab.txt
cron-scanner-gui                        # installed gui_script
```

Linux needs the Tk package (`sudo apt install python3-tk`). Headless machines need a
display: `xvfb-run -a python -m cron_scanner.gui`.

## Testing

```bash
pip install -r requirements-dev.txt
python -m pytest                 # tests/ (pyproject sets testpaths)
xvfb-run -a python -m pytest     # headless Linux: also runs the GUI tests
```

- `tests/test_parser.py`, `tests/test_scanner.py` - parsing rules, CLI, every formatter.
- `tests/test_gui_worker.py` - Tk-free GUI logic (time window, filters, day filter,
  export).
- `tests/test_gui.py` - drives the real window; skipped without Tk or a display.

CI: `.github/workflows/tests.yml` runs the suite under Xvfb on Python 3.11-3.13.

Quick manual smoke test of the CLI:

```bash
./run.sh --args="--file ./sample_crontab.txt --time-span 1d --format json --output /tmp/out.json"
```

## Screenshots and logo

```bash
python scripts/make_icon.py   # regenerate the placeholder logo in cron_scanner/assets/
xvfb-run -a -s "-screen 0 1600x1000x24" python scripts/capture_screenshots.py
```

## Building / packaging

```bash
python -m pip install --upgrade pip build
python -m build --sdist --wheel .
```

Releases are automated via semantic-release (see release.md); do not bump version numbers
manually in `cron_scanner/__init__.py` or `setup.py`.

## Windows executables

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller cron_scanner_cli.spec --clean   # -> dist\cron-scanner.exe (console)
pyinstaller cron_scanner_gui.spec --clean   # -> dist\cron-scanner-gui.exe (windowed)
```

The specs also build on Linux/macOS (producing native binaries), which is a quick way
to check that hidden imports and bundled assets are complete. Wheels include
`cron_scanner/assets/*` via `package_data`.
