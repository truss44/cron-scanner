"""Tk-free logic behind the Cron Scanner desktop GUI.

Everything the window needs that is not drawing lives here so it can be unit
tested without a display: turning the time-window fields into datetimes,
running a scan, listing upcoming runs, filtering/sorting the result table and
exporting. Nothing in this module ever writes to a crontab.
"""
from __future__ import annotations

import os
import sys
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

from croniter import croniter

from .parser import CronParser, expand_special
from .scanner import (
    FORMATTERS, OUTPUT_EXTENSIONS, default_output_path, parse_datetime,
    parse_timespan,
)

# Formats offered in the GUI (the CLI's `markdown` alias is left out).
GUI_FORMATS: List[Tuple[str, str]] = [
    ('csv', 'CSV'),
    ('json', 'JSON'),
    ('xlsx', 'XLSX'),
    ('text', 'Text'),
    ('md', 'Markdown'),
    ('pdf', 'PDF'),
]

SPAN_PRESETS: List[str] = ['1h', '6h', '24h', '7d', '30d']

# How many runs to count per job before showing "N+" in the table.
RUN_COUNT_CAP = 1000

# Keys added for the GUI only. They start with "_" and are stripped before
# export so the files match the CLI exactly.
_PRIVATE_PREFIX = '_'

# Day filter: how many days of a window are offered in the picker.
MAX_DAY_CHOICES = 366
DAY_RUNS, DAY_IDLE = 'runs', 'idle'

SEARCH_FIELDS = ('schedule', 'description', 'command', 'user',
                 'line_content')


class ScanError(Exception):
    """A problem the user can fix (bad input, missing file, no crontab)."""


# --------------------------------------------------------------------------- #
# Time window
# --------------------------------------------------------------------------- #
def now_minute(now: Optional[datetime] = None) -> datetime:
    """The current local time truncated to the minute."""
    now = now or datetime.now()
    return now.replace(second=0, microsecond=0)


def parse_span(text: str) -> timedelta:
    """Parse a span like ``24h``, ``7d`` or ``1h30m`` (whitespace allowed)."""
    cleaned = (text or '').strip().lower().replace(' ', '')
    if not cleaned:
        raise ScanError('Enter a time span such as 24h, 7d or 1h30m.')
    try:
        span = parse_timespan(cleaned)
    except ValueError:
        raise ScanError(f'"{text}" is not a time span. Use d, h and m, '
                        'for example 1d, 6h or 1h30m.') from None
    if span <= timedelta(0):
        raise ScanError('The time span must be longer than zero.')
    return span


def parse_when(text: str, label: str) -> datetime:
    """Parse a user-typed date/time, with a friendly error."""
    try:
        return parse_datetime((text or '').strip())
    except ValueError:
        raise ScanError(f'{label} "{text}" is not a valid date. Use '
                        'YYYY-MM-DD or YYYY-MM-DD HH:MM.') from None


def resolve_window(start_text: str, mode: str, span_text: str = '',
                   end_text: str = '',
                   now: Optional[datetime] = None) -> Tuple[datetime,
                                                            datetime]:
    """Turn the time-window fields into a ``(start, end)`` pair.

    ``mode`` is ``"span"`` or ``"end"``. A blank start means "now".
    """
    if (start_text or '').strip():
        start = parse_when(start_text, 'Start')
    else:
        start = now_minute(now)
    if mode == 'end':
        if not (end_text or '').strip():
            raise ScanError('Enter an end date, or switch to a time span.')
        end = parse_when(end_text, 'End')
        if end <= start:
            raise ScanError('The end time must be after the start time.')
    else:
        end = start + parse_span(span_text)
    return start, end


def format_window(start: datetime, end: datetime) -> str:
    """``2026-01-05 08:00 to 2026-01-12 08:00 (7d)``."""
    return (f"{start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M} "
            f"({format_duration(end - start)})")


def format_duration(delta: timedelta) -> str:
    """Compact duration: ``7d``, ``1d 6h``, ``45m``, ``now``."""
    total = int(delta.total_seconds() // 60)
    if total <= 0:
        return 'now'
    days, rem = divmod(total, 1440)
    hours, minutes = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f'{days}d')
    if hours:
        parts.append(f'{hours}h')
    if minutes and not days:
        parts.append(f'{minutes}m')
    return ' '.join(parts) or 'now'


def relative_to(when: datetime, ref: datetime) -> str:
    """``in 4m`` / ``in 1d 2h`` / ``now`` relative to ``ref``."""
    delta = when - ref
    if delta.total_seconds() < 60:
        return 'now' if delta.total_seconds() >= 0 else 'past'
    return 'in ' + format_duration(delta)


# --------------------------------------------------------------------------- #
# Scanning
# --------------------------------------------------------------------------- #
def user_crontab_supported() -> bool:
    """``crontab -l`` only exists on Unix-like systems."""
    return not sys.platform.startswith('win')


def schedule_expression(schedule: str) -> Optional[str]:
    """The 5-field expression for a schedule (None for ``@reboot``)."""
    if schedule.startswith('@'):
        return expand_special(schedule)
    return schedule


def upcoming_runs(schedule: str, start: datetime, end: datetime,
                  limit: int = 10) -> List[datetime]:
    """Up to ``limit`` run times of ``schedule`` inside ``[start, end]``.

    Uses the same inclusive start as the parser (a job due exactly at
    ``start`` counts).
    """
    expr = schedule_expression(schedule)
    if expr is None or limit <= 0:
        return []
    try:
        it = croniter(expr, start - timedelta(minutes=1))
    except Exception:  # noqa: BLE001 - invalid schedule: nothing to list
        return []
    runs: List[datetime] = []
    while len(runs) < limit:
        nxt = it.get_next(datetime)
        if nxt > end:
            break
        runs.append(nxt)
    return runs


def count_runs(schedule: str, start: datetime, end: datetime,
               cap: int = RUN_COUNT_CAP) -> int:
    """How many times ``schedule`` fires in the window (stops at ``cap``)."""
    return len(upcoming_runs(schedule, start, end, limit=cap))


def window_days(start: datetime, end: datetime,
                limit: int = MAX_DAY_CHOICES) -> List[date]:
    """The calendar days the window touches, in order (at most ``limit``)."""
    days: List[date] = []
    day = start.date()
    while day <= end.date() and len(days) < limit:
        days.append(day)
        day += timedelta(days=1)
    return days


def day_bounds(day: date, start: datetime,
               end: datetime) -> Tuple[datetime, datetime]:
    """The part of ``day`` that lies inside the scan window."""
    lo = max(datetime.combine(day, time.min), start)
    hi = min(datetime.combine(day, time(23, 59)), end)
    return lo, hi


def run_days(schedule: str, start: datetime, end: datetime,
             limit: int = MAX_DAY_CHOICES) -> List[str]:
    """ISO dates (within the window) on which ``schedule`` runs.

    The first day only counts runs from ``start`` on, so a job whose last
    run today is already past does not "run" today.
    """
    expr = schedule_expression(schedule)
    if expr is None:
        return []
    out: List[str] = []
    for day in window_days(start, end, limit):
        lo, hi = day_bounds(day, start, end)
        if lo > hi:
            continue
        try:
            nxt = croniter(expr, lo - timedelta(minutes=1)).get_next(datetime)
        except Exception:  # noqa: BLE001
            return []
        if nxt <= hi:
            out.append(day.isoformat())
    return out


def day_label(day: date, start: datetime,
              today: Optional[date] = None) -> str:
    """``Mon 2026-01-05``, plus ``(from 08:00)`` / ``today`` hints."""
    label = f"{day:%a %Y-%m-%d}"
    notes = []
    if day == (today or date.today()):
        notes.append('today')
    if day == start.date() and start.time() != time.min:
        notes.append(f"from {start:%H:%M}")
    if notes:
        label += f"  ({', '.join(notes)})"
    return label


def filter_by_day(entries: Iterable[Dict[str, Any]], day: Optional[str],
                  mode: str = DAY_RUNS) -> List[Dict[str, Any]]:
    """Keep entries that run (``runs``) or do not run (``idle``) on ``day``.

    ``day`` is an ISO date; ``None`` keeps everything. Entries need the
    ``_days`` list that :func:`run_scan` adds.
    """
    entries = list(entries)
    if not day:
        return entries
    want = mode != DAY_IDLE
    return [e for e in entries if (day in e.get('_days', ())) == want]


def format_run_count(count: int, cap: int = RUN_COUNT_CAP) -> str:
    return f'{cap}+' if count >= cap else str(count)


def run_scan(source: Optional[str], start: datetime,
             end: datetime) -> Dict[str, Any]:
    """Scan a crontab and return everything the GUI shows.

    ``source`` is a file path, or ``None`` for the current user's crontab.
    The returned dict has ``entries`` (scan results, each with private
    ``_runs`` (run count) and ``_days`` (ISO dates it runs on) keys),
    ``parsed`` (all parsed entries), ``reboot`` (count of
    ``@reboot`` entries, which have no time schedule), ``system_style`` and
    ``source_label``.
    """
    if source:
        path = os.path.abspath(os.path.expanduser(source))
        if not os.path.isfile(path):
            raise ScanError(f'Crontab file not found: {path}')
        try:
            parser = CronParser(filename=path)
        except OSError as exc:
            raise ScanError(f'Could not read {path}: {exc}') from None
        label = path
    else:
        if not user_crontab_supported():
            raise ScanError('Windows has no "crontab -l". Choose a crontab '
                            'file instead.')
        try:
            parser = CronParser()
        except ValueError as exc:
            raise ScanError(f'{exc}. Choose a crontab file instead, or '
                            'create a crontab first.') from None
        label = 'Current user crontab (crontab -l)'

    parsed = parser.parse()
    entries = parser.get_entries_in_range(start, end)
    for entry in entries:
        entry['_runs'] = count_runs(entry['schedule'], start, end)
        entry['_days'] = run_days(entry['schedule'], start, end)
    return {
        'entries': entries,
        'parsed': len(parsed),
        'reboot': sum(1 for e in parsed if e['schedule'] == '@reboot'),
        'system_style': parser.is_system_style,
        'source_label': label,
        'start': start,
        'end': end,
    }


def scan_summary(result: Dict[str, Any],
                 now: Optional[datetime] = None) -> str:
    """One-line summary for the action bar."""
    entries = result['entries']
    count = len(entries)
    noun = 'job' if count == 1 else 'jobs'
    text = f'{count} {noun} in window'
    if entries:
        first = datetime.fromisoformat(entries[0]['next_run'])
        ref = now or result['start']
        if ref < first:
            text += f'  ·  next {relative_to(first, ref)}'
        else:
            text += f'  ·  first at {first:%Y-%m-%d %H:%M}'
    extra = []
    if result.get('reboot'):
        extra.append(f"{result['reboot']} @reboot not scheduled")
    outside = result['parsed'] - count - result.get('reboot', 0)
    if outside > 0:
        extra.append(f'{outside} outside window')
    if extra:
        text += '  ·  ' + ', '.join(extra)
    return text


# --------------------------------------------------------------------------- #
# Table helpers
# --------------------------------------------------------------------------- #
def filter_entries(entries: Iterable[Dict[str, Any]],
                   query: str) -> List[Dict[str, Any]]:
    """Keep entries matching every whitespace-separated term (any field)."""
    terms = [t for t in (query or '').lower().split() if t]
    entries = list(entries)
    if not terms:
        return entries
    out = []
    for entry in entries:
        haystack = ' '.join(str(entry.get(f, '')) for f in SEARCH_FIELDS)
        haystack = haystack.lower()
        if all(term in haystack for term in terms):
            out.append(entry)
    return out


def _sort_key(column: str):
    if column in ('line_number', '_runs'):
        return lambda e: (int(e.get(column) or 0), e.get('next_run', ''))
    return lambda e: (str(e.get(column, '')).lower(), e.get('next_run', ''))


def sort_entries(entries: Iterable[Dict[str, Any]], column: str,
                 reverse: bool = False) -> List[Dict[str, Any]]:
    """Sort by a table column (numbers numerically, text case-insensitive)."""
    return sorted(entries, key=_sort_key(column), reverse=reverse)


def public_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Drop GUI-only keys so exports match the CLI."""
    return {k: v for k, v in entry.items()
            if not k.startswith(_PRIVATE_PREFIX)}


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def export_extension(fmt: str) -> str:
    return OUTPUT_EXTENSIONS.get(fmt, fmt)


def default_export_path(fmt: str, start: datetime, end: datetime,
                        directory: Optional[str] = None) -> str:
    return default_output_path(fmt, start, end, directory)


def export_entries(entries: Iterable[Dict[str, Any]], fmt: str,
                   path: str) -> str:
    """Write entries with the CLI's formatter; returns the written path."""
    if fmt not in FORMATTERS:
        raise ScanError(f'Unsupported format: {fmt}')
    rows = [public_entry(e) for e in entries]
    folder = os.path.dirname(os.path.abspath(path))
    if folder and not os.path.isdir(folder):
        raise ScanError(f'Folder does not exist: {folder}')
    return FORMATTERS[fmt]().format(rows, path)


def open_in_file_manager(path: str) -> None:
    """Reveal a folder in the platform's file manager (best effort)."""
    import subprocess

    folder = path if os.path.isdir(path) else os.path.dirname(path)
    if sys.platform.startswith('win'):
        os.startfile(folder)  # type: ignore[attr-defined]
    elif sys.platform == 'darwin':
        subprocess.Popen(['open', folder])
    else:
        subprocess.Popen(['xdg-open', folder])
