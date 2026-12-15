<p align="center">
  <img src="cron_scanner/assets/cron_scanner_icon_256.png" alt="Cron Scanner logo" width="128" height="128">
</p>

# Cron Scanner

A Python tool to scan and analyze crontab entries within a specified time range and export them to various formats.
It ships as both a command-line tool and a desktop GUI.

![Cron Scanner desktop GUI](docs/screenshots/main.png)

> The logo is a temporary placeholder. See [Replacing the logo](#replacing-the-logo).

## Features

- Parse system crontab or a custom crontab file
- Filter cron jobs that would run within a specified time range
- Export results to multiple formats: CSV, JSON, XLSX, Text, Markdown, or PDF
- Easy-to-use command-line interface
- **Desktop GUI**: pick a crontab and a time window, then browse the matching jobs in a sortable, filterable table, see each job's upcoming runs, filter by the jobs that do or don't run on a given day, and export what you see. Read-only: it never edits your crontab. See [Desktop GUI](#desktop-gui).
- **Windows executables**: `cron-scanner.exe` and `cron-scanner-gui.exe` are attached to each GitHub release (no Python needed)
- No installation required (runs in a virtual environment)
- Understands system-style crontabs with a username column (e.g. `/etc/crontab`, `/etc/cron.d/*`) and user crontabs
- Supports multiple commands on one line separated by `;` (each command becomes its own entry)
- Ignores blank lines, comments, and environment variable assignments
- Adds a human-readable `description` column for each schedule (like crontab.guru), using 24-hour time format

## Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- For the GUI only: Tkinter. It ships with Python on Windows and macOS; on Linux install `python3-tk` (Debian/Ubuntu/WSL), `python3-tkinter` (Fedora) or `tk` (Arch)

## Installation

1. Clone this repository or download the source code
2. Make the `run.sh` script executable:
   ```bash
   chmod +x run.sh
   ```
3. (Optional) Run the installer to set up the virtual environment:
   ```bash
   ./run.sh --install
   ```

## Usage

### Basic Usage

```bash
# Show help
./run.sh --help

# Scan the default crontab for jobs in the next 24 hours (default)
./run.sh

# Open the desktop GUI
./run.sh --gui

# Specify a custom crontab file
./run.sh --args="--file /path/to/crontab"

# Pass scanner arguments directly when values contain spaces
./run.sh -- --file "/path/to/my crontab" --start-time "2025-01-01 14:30"

# Specify a custom time range
./run.sh --args="--start-time 2023-01-01 --time-span 7d"

# Export to a specific format
./run.sh --args="--format json --output output.json"
```

### Command-line Arguments

```
usage: cron_scanner.py [-h] [-f FILE] [-s START_TIME] [-e END_TIME] [-t TIME_SPAN]
                      [-o OUTPUT] [-F {csv,json,xlsx,text,pdf,md,markdown}]

Cron Scanner - Scan crontab entries within a specified time range.

optional arguments:
  -h, --help            show this help message and exit
  -f FILE, --file FILE  Path to a crontab file (default: read from current user's crontab)
  -s START_TIME, --start-time START_TIME
                        Start time in YYYY-MM-DD[THH:MM] format (default: now)
  -e END_TIME, --end-time END_TIME
                        End time in YYYY-MM-DD[THH:MM] format (mutually exclusive with --time-span)
  -t TIME_SPAN, --time-span TIME_SPAN
                        Time span from start time (e.g., 1d, 2h, 30m, 1h30m) (mutually exclusive with --end-time)
  -o OUTPUT, --output OUTPUT
                        Output file path (default: writes to a timestamped file in the current directory)
  -F {csv,json,xlsx,text,pdf,md,markdown}, --format {csv,json,xlsx,text,pdf,md,markdown}
                        Output format (default: csv)
```

### Time Format

- **Start/End Time**: Use `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM` format
  - Example: `2023-01-01` or `2023-01-01T14:30`

- **Time Span**: Use a combination of days (d), hours (h), and minutes (m)
  - Example: `1d` (1 day), `2h` (2 hours), `30m` (30 minutes), `1h30m` (1 hour and 30 minutes)

### Output Formats

- **CSV** (default): Comma-separated values
- **JSON**: JavaScript Object Notation
- **XLSX**: Microsoft Excel format
- **Text**: Formatted plain text
- **Markdown**: GitHub-flavored Markdown table (`.md`)
- **PDF**: Portable Document Format
  
All formats include a `description` field translating the cron expression into plain English, e.g. `*/15 * * * *` → "Every 15 minutes", `0 18 * * 1-5` → "At 18:00 on Monday through Friday".

## Desktop GUI

The GUI uses the same parser, scanner and formatters as the CLI, so its results and exports match the CLI exactly.

### Launching

```bash
./run.sh --gui                       # Linux/macOS/WSL (sets up the venv first)
./run.ps1 -Gui                       # Windows PowerShell
./run.ps1 -Gui -File .\sample_crontab_windows.txt   # with a file preselected

python -m cron_scanner.gui           # from a source checkout
python -m cron_scanner.gui --file ./sample_crontab.txt
cron-scanner-gui                     # after `pip install .`
```

On Windows you can also download `cron-scanner_windows.zip` from the [latest release](https://github.com/truss44/cron-scanner/releases/latest) and double-click `cron-scanner-gui.exe`.

### What's in the window

| Area | What it does |
| --- | --- |
| **Source** | *My crontab* reads the current user's crontab with `crontab -l` (not available on Windows). *Crontab file* reads any file, including system crontabs with a user column (`/etc/crontab`, `/etc/cron.d/*`). |
| **Time window** | A start time (blank means now; **Now** fills in the current time) plus either a time span (`30m`, `6h`, `7d`, `1h30m`, or the preset chips) or an end time. Times are local. A live hint shows the resolved window, or what's wrong with the input. |
| **Scan** | Runs the scan on a background thread so the window never freezes. The summary shows how many jobs run in the window, when the first one runs, and how many entries were skipped (`@reboot`, or not due in the window). |
| **Scheduled jobs** | One row per job (each `;`-separated command is its own row), with the next run, how many times it runs in the window, the schedule, a plain-English description, the command, the user and the source line. Click a heading to sort (click again to reverse). Rows in teal run within the first hour. |
| **Filter** | Type to narrow the table. Every word must match the schedule, description, command, user or source line. |
| **Day** | Pick a day in the window, then **Runs that day** or **Doesn't run that day**. The first day starts at the scan's start time, so choosing today with *Doesn't run that day* lists the jobs that are finished for today. |
| **Job details** | The selected job's description, schedule, full command and its next 10 runs in the window (with "in 2h" hints). **Copy** puts the command on the clipboard; right-click a row to copy its command or schedule. |
| **Export** | Pick CSV, JSON, XLSX, Text, Markdown or PDF and choose where to save. Exports contain the rows currently shown (after the filter, day filter and sort), with the same columns as the CLI. **Open folder** reveals the file. |
| **Activity** | A timestamped log of scans, warnings, errors and exports. |

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| Ctrl/Cmd+Enter or F5 | Scan |
| Ctrl/Cmd+O | Open a crontab file |
| Ctrl/Cmd+E | Export |
| Ctrl/Cmd+F | Focus the filter |
| Esc | Clear the filter and day filter |

### Screenshots

The screenshots were taken on Linux with [`docs/screenshots/demo_crontab.txt`](docs/screenshots/demo_crontab.txt). Windows and macOS look the same apart from fonts and the menu bar.

| Filter | Jobs that don't run again today |
| --- | --- |
| ![Filtering the table for "backup"](docs/screenshots/filter.png) | ![Day filter showing jobs that don't run again on the first day](docs/screenshots/day-filter.png) |
| **Export** | **About** |
| ![Exporting the table to PDF](docs/screenshots/export.png) | ![About dialog](docs/screenshots/about.png) |

To regenerate them after changing the layout or logo (Linux, needs Xvfb):

```bash
xvfb-run -a -s "-screen 0 1600x1000x24" python scripts/capture_screenshots.py
```

### Design notes

- **Read-only by design.** The GUI never writes to a crontab, like the CLI. Editing tools such as crontab-ui offer saving, but for a scanner the safe default is to only read.
- **Plain-English schedules and next runs together.** Every cron tool we looked at shows a human-readable description and the upcoming runs side by side, because the next few run times are the easiest way to check a schedule is right.
- **Local time, stated.** Cron runs in the system's local time, so the time window says so.
- **Responsive.** Scans run on a worker thread and report back through a queue. The table updates as you type in the filter.
- **Accessible, flat colours.** The palette is [Radix Colors](https://www.radix-ui.com/colors) (`slateDark` neutrals with a `tealDark` accent; MIT), designed for dark interfaces. Text pairs meet WCAG AA contrast (4.5:1 or better). Buttons and chips use solid fills, with one primary action (Scan).
- **Never fails to start.** If the custom theme cannot load, the window falls back to a plain ttk layout with the same features.

### Troubleshooting

- `Tkinter is not available`: install the Tk package for your Python (see [Prerequisites](#prerequisites)). On macOS with Homebrew Python: `brew install python-tk`.
- `Could not open a window`: the GUI needs a desktop session. On WSL2 use WSLg (Windows 11); over SSH use X forwarding (`ssh -X`).
- *My crontab* is greyed out on Windows: Windows has no `crontab` command, so choose a crontab-style file instead.

## Windows executables

Each GitHub release has a `cron-scanner_windows.zip` with:

| File | Use |
| --- | --- |
| `cron-scanner.exe` | The CLI. Same options as `cron-scanner --help`. |
| `cron-scanner-gui.exe` | The desktop GUI. Double-click to open. It can also run the CLI: `cron-scanner-gui.exe --cli --file crontab.txt --format json` |
| `sample_crontab_windows.txt` | A sample crontab with Windows paths. |

To build them yourself on Windows:

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller cron_scanner_cli.spec --clean   # -> dist\cron-scanner.exe
pyinstaller cron_scanner_gui.spec --clean   # -> dist\cron-scanner-gui.exe
```

## Examples

1. **Basic scan** (next 24 hours, CSV output to a file in the current directory):
   ```bash
   ./run.sh
   ```

2. **Custom time range** (specific date range):
   ```bash
   ./run.sh --args="--start-time 2023-01-01 --end-time 2023-01-08"
   ```

3. **Time span** (next 3 days):
   ```bash
   ./run.sh --args="--time-span 3d"
   ```

4. **Export to JSON**:
   ```bash
   ./run.sh --args="--format json --output cron_jobs.json"
   ```

5. **Export to Excel**:
   ```bash
   ./run.sh --args="--format xlsx --output cron_jobs.xlsx"
   ```

6. **Custom crontab file**:
   ```bash
   ./run.sh --args="--file /path/to/crontab --format text --output cron_jobs.txt"
   ```

7. **Export to Markdown**:
   ```bash
   ./run.sh --args="--format md --output cron_jobs.md"
   ```

## Windows usage (PowerShell)

Cron Scanner includes a PowerShell runner `run.ps1` with feature parity to `run.sh`.

Important:

- Windows does not have `crontab -l`. On Windows, always provide a crontab file via `-File`.
- Example crontab syntax is Unix-style. You can edit or create a file using that syntax and pass it with `-File`.
- `run.ps1` uses `venv-windows` so it can coexist with the Unix `venv` used by `run.sh`.
- The runner checks the Python Launcher, PATH, and common install paths, then uses the first interpreter that actually runs.

First-time setup:

```powershell
# Allow running scripts for your user (if needed)
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
Unblock-File .\run.ps1

# Install dependencies (creates venv if possible; else uses user site-packages)
./run.ps1 -Install
```

Open the desktop GUI:

```powershell
./run.ps1 -Gui
./run.ps1 -Gui -File .\sample_crontab_windows.txt
```

Basic run (next 24 hours, default CSV output to a timestamped file):

```powershell
./run.ps1 -File .\sample_crontab_windows.txt
```

Custom time range and formats:

```powershell
# Time span window
./run.ps1 -File .\sample_crontab_windows.txt -TimeSpan 3d -Format text

# Explicit start/end window
./run.ps1 -File .\sample_crontab_windows.txt -StartTime 2025-01-01 -EndTime 2025-01-07 -Format json -Output .\cron_jobs.json

# Excel and PDF outputs
./run.ps1 -File .\sample_crontab_windows.txt -TimeSpan 2d -Format xlsx -Output .\cron_jobs.xlsx
./run.ps1 -File .\sample_crontab_windows.txt -TimeSpan 1d -Format pdf -Output .\cron_jobs.pdf

# Markdown output
./run.ps1 -File .\sample_crontab_windows.txt -TimeSpan 1d -Format md -Output .\cron_jobs.md
```

Maintenance:

```powershell
# Remove the virtual environment
./run.ps1 -Uninstall
```

## Converting Windows Task Scheduler to a crontab-style file

Cron Scanner expects crontab-style timing syntax. On Windows, you can export your Task Scheduler tasks and manually map them to crontab lines. Here’s a practical workflow:

1. Export tasks for reference
   ```powershell
   schtasks /Query /V /FO CSV > tasks.csv
   # or for a single task's detailed XML (shows triggers clearly):
   schtasks /Query /TN "MyTaskName" /XML > MyTask.xml
   ```

2. Determine the schedule
   - Daily at 02:30 → `30 2 * * *`
   - Every 15 minutes → `*/15 * * * *`
   - Weekly on Mon, Wed, Fri at 18:00 → `0 18 * * 1,3,5`
   - Monthly on day 1 at 01:00 → `0 1 1 * *`
   - Hourly → `0 * * * *`

3. Determine the command to run
   - Use the “Task To Run” (older systems) or the action’s “Program/script” + “Add arguments” fields.
   - Example:
     ```
     C:\\Windows\\System32\\cmd.exe /c "C:\\scripts\\report.bat --daily"
     ```

4. Build crontab lines (username is optional; you can omit it):
   - Without username:
     ```
     30 2 * * * C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe -File C:\\scripts\\nightly.ps1
     */15 * * * * C:\\Python39\\python.exe C:\\scripts\\telemetry.py --push
     0 18 * * 1,3,5 C:\\Windows\\System32\\cmd.exe /c "C:\\scripts\\report.bat --daily"; C:\\Windows\\System32\\cmd.exe /c "C:\\scripts\\cleanup.bat"
     ```
   - With a username column (system-style format):
     ```
     0 * * * * someuser C:\\Windows\\System32\\cmd.exe /c "C:\\scripts\\hourly.bat"
     ```

5. Save as a text file and pass it with `--file` (Linux/macOS) or `-File` (Windows PowerShell):
   - Windows PowerShell:
     ```powershell
     ./run.ps1 -File .\my_tasks_as_crontab.txt -TimeSpan 7d -Format json -Output .\cron_hits.json
     ```
   - Linux/macOS:
     ```bash
     ./run.sh --args="--file ./my_tasks_as_crontab.txt --time-span 7d --format json --output ./cron_hits.json"
     ```

Tips:
 - Quote paths with spaces in `"double quotes"`. With `run.sh`, use `--` to pass those arguments directly.
 - Use `;` between commands on the same line to represent multiple actions at the same scheduled time.
 - Inline comments starting with `#` are supported (ignored) unless inside quotes.
 - If you include a username column, ensure it appears immediately after the 5 time fields.

## Parsing behavior

- Lines beginning with `#` and blank lines are ignored.
- Environment variable assignments like `PATH=/usr/bin` are ignored.
- For system-style files (e.g., `/etc/crontab`, `/etc/cron.d/*`), a username column after the schedule is supported:
  ```
  1 1 * * * username /path/to/your/script.sh
  ```
- Multiple commands on a single line separated by `;` are each treated as separate entries and retain the full command with arguments:
  ```
  1 1 * * * username /path/to/your/script.sh --arg1 foo; /path/to/your/script2.sh -v
  ```
- Inline comments after commands are stripped unless inside quotes.

## Project structure

```
cron_scanner/
  parser.py            # CronParser: reads and tokenizes crontab lines
  scanner.py           # CronScanner + CLI (entry point: cron-scanner)
  formatters/          # one module per export format
  gui.py               # desktop GUI entry point (cron-scanner-gui)
  gui_worker.py        # Tk-free GUI logic: time window, scan, filters, export
  gui_widgets.py       # window layout, menus and dialogs
  gui_theme.py         # palette, fonts, ttk styles and custom widgets
  assets/              # logo (SVG, PNG, ICO)
scripts/
  make_icon.py         # regenerates the placeholder logo
  capture_screenshots.py  # regenerates docs/screenshots/*.png
  cli_entry.py, gui_entry.py  # PyInstaller entry points
tests/                 # pytest suite (GUI tests skip without a display)
cron_scanner_cli.spec  # PyInstaller spec for cron-scanner.exe
cron_scanner_gui.spec  # PyInstaller spec for cron-scanner-gui.exe
run.sh / run.ps1       # runners that set up a venv (add --gui / -Gui for the GUI)
```

## Running tests

```bash
pip install -r requirements-dev.txt
python -m pytest            # GUI tests are skipped if no display is available
xvfb-run -a python -m pytest   # headless Linux: run the GUI tests too
```

## Replacing the logo

The current logo (a clock face with a radar sweep) is a temporary placeholder. To replace it, swap these files in `cron_scanner/assets/` and keep the names:

- `cron_scanner_icon.svg`: vector master
- `cron_scanner_icon_256.png`: 256x256 PNG used by the GUI header, splash and About dialog
- `cron_scanner_icon.ico`: Windows executable icon (include 16, 24, 32, 48, 64, 128 and 256 px)

Then delete `scripts/make_icon.py`, which generates the placeholder, and re-run `scripts/capture_screenshots.py` to refresh the README images.

## License

This project is open source and available under the [MIT License](LICENSE).

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
