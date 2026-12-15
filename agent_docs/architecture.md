# Architecture Overview

Cron Scanner is a small Python 3.11+ CLI with three layers, plus a desktop GUI on top
(layer 4):

1. **Parser** (`cron_scanner/parser.py`) - `CronParser`
   - Reads a crontab from a file, raw string, or `crontab -l`.
   - Tokenizes each line into `schedule + [user] + command`, splits `;`-separated
     commands, strips inline comments (quote-aware), and produces entry dicts.
   - Expands `@` macros and computes next-run times with `croniter`.
   - Generates a human-readable `description` via `cron-descriptor` (24-hour format).

2. **Scanner** (`cron_scanner/scanner.py`) - `CronScanner`
   - Owns a `CronParser` and a registry of formatter instances.
   - `scan(start_time, end_time|time_span)` returns entries whose next run falls in range,
     sorted by `next_run`.
   - `export(entries, output_format, output_file)` dispatches to the matching formatter.
   - `main()` / `parse_args()` / `parse_datetime()` / `parse_timespan()` form the CLI.
   - `OUTPUT_EXTENSIONS` and `default_output_path()` name default output files; the
     GUI reuses them so both write `cron_scan_<start>_to_<end>.<ext>`.

3. **Formatters** (`cron_scanner/formatters/`) - one module per output format, all
   subclassing `BaseFormatter`. See formatters.md.

4. **GUI** (`cron_scanner/gui.py`, `gui_widgets.py`, `gui_theme.py`, `gui_worker.py`) -
   a read-only Tkinter front-end over layers 1-3. `gui_worker.py` holds the Tk-free
   logic; scans run on a worker thread. See gui.md.

## Entry shape

Every entry produced by the parser is a dict with these keys (canonical order defined in
`cron_scanner/formatters/base.py:CANONICAL_FIELDS`):

| key           | meaning                                              |
| ------------- | ---------------------------------------------------- |
| `schedule`    | Raw 5-field expression or `@macro`                   |
| `description` | Human-readable schedule (cron-descriptor, 24h)       |
| `command`     | A single command (one per `;`-split segment)         |
| `user`        | Username column if system-style, else current user   |
| `next_run`    | ISO datetime of the next firing within range (scan)  |
| `line_number` | 1-based source line                                  |
| `line_content`| Original (stripped) source line                      |

The GUI adds private `_runs` (run count in the window) and `_days` (ISO dates the job
runs on) keys to scan results. Keys starting with `_` are stripped before export, so GUI
exports match the CLI.

## Runners

- `run.sh` (POSIX) and `run.ps1` (Windows PowerShell) wrap venv setup and forward args
  to `cron_scanner.scanner:main`. `run.sh` accepts `--args="..."` or arguments after
  `--`; `run.ps1` exposes dedicated parameters.
- `run.sh --gui` / `run.ps1 -Gui [-File PATH]` launch `cron_scanner.gui` instead; `run.sh`
  checks for Tkinter first and prints the install command if it is missing.
- PyInstaller builds use `scripts/cli_entry.py` and `scripts/gui_entry.py` as entry
  scripts (the package modules use relative imports). `cron-scanner-gui.exe --cli ...`
  runs the CLI from the GUI executable.
- Windows has no `crontab -l`; users must pass `--file` / `-File`.
