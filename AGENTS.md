# Cron Scanner

Python 3.11+ CLI and Tkinter desktop GUI that scan crontab entries within a time range
and export them to CSV, JSON, XLSX, Text, Markdown, or PDF. Runs via `run.sh` (POSIX)
or `run.ps1` (Windows); add `--gui` / `-Gui` for the GUI. Entry points: `cron-scanner` →
`cron_scanner.scanner:main` and `cron-scanner-gui` → `cron_scanner.gui:main`.

## Tech stack

- Python 3.11+ (CI uses 3.12). Packaging: `setuptools` + `pyproject.toml`.
- Core deps: `croniter` (next-run math), `cron-descriptor` (human-readable schedule),
  `pandas` + `openpyxl` (XLSX), `reportlab` (PDF), `python-dateutil`.
- GUI: Tkinter (stdlib; Linux needs `python3-tk`) + Pillow (anti-aliased drawing).
  Palette: Radix Colors `slateDark` + `tealDark` (values only, in `gui_theme.py`).
- Tests: `pytest` under `tests/` (GUI tests skip without a display; CI uses `xvfb-run`).
- Windows executables: PyInstaller (`cron_scanner_cli.spec`, `cron_scanner_gui.spec`)
  built by `.github/workflows/build_windows.yml` on each release.
- Releases: `python-semantic-release` via GitHub Actions on push to `main`.

## Critical rules

- Use **Conventional Commits** (`feat:`, `fix:`, `chore:`, `deps:`, etc.). semantic-release
  derives versions and the changelog from commit messages.
- Never manually bump `__version__` in `cron_scanner/__init__.py` or `version` in
  `setup.py` - semantic-release owns both.
- Keep the entry dict shape and column order in sync with
  `cron_scanner/formatters/base.py:CANONICAL_FIELDS` when touching parser or formatters.
- Preserve quote-aware handling of `;`-separated commands and inline `#` comments in the
  parser (see agent_docs/parsing.md).
- Windows has no `crontab -l`; any change to default input behavior must keep `--file`
  as the supported Windows path.
- No linter/formatter is configured; follow the style of neighboring code and keep
  changes minimal and idiomatic.
- The GUI is **read-only**: it must never write to or install a crontab.
- Keep GUI logic Tk-free in `cron_scanner/gui_worker.py` so it stays unit-testable;
  `gui_widgets.py` / `gui.py` only build widgets and wire events.
- GUI exports must match the CLI: reuse `FORMATTERS` / `default_output_path` and strip
  GUI-only `_`-prefixed keys (`gui_worker.public_entry`).
- Theme code is presentation-only and must never stop the app starting: if the themed
  layout fails, `build_widgets` falls back to the classic ttk layout.
- Keep the GUI flat: solid fills, no gradients or glows; text colours must meet WCAG AA.
- After changing the GUI layout or logo, regenerate `docs/screenshots/*.png` with
  `scripts/capture_screenshots.py` (see agent_docs/gui.md).

## Progressive disclosure

Read the relevant file before working in that area:

- `agent_docs/commands.md` - setup, running, testing, building executables
- `agent_docs/gui.md` - desktop GUI modules, threading, theme, assets, screenshots
- `agent_docs/architecture.md` - parser/scanner/formatter layers and entry shape
- `agent_docs/parsing.md` - crontab parsing, username detection, `@` macros, time-range
- `agent_docs/formatters.md` - formatter registry, shared helpers, adding a new format
- `agent_docs/release.md` - semantic-release, Windows build and test workflows, Dependabot
