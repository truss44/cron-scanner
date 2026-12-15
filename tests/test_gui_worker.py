import csv
import json
from datetime import datetime, timedelta

import pytest

from cron_scanner import gui_worker as W

START = datetime(2026, 1, 5, 8, 0)  # a Monday
END = START + timedelta(days=7)


def test_resolve_window_span_and_end():
    assert W.resolve_window("2026-01-05 08:00", "span", "7d") == (START, END)
    assert W.resolve_window("2026-01-05T08:00", "end", "",
                            "2026-01-12 08:00") == (START, END)


def test_resolve_window_blank_start_means_now():
    now = datetime(2026, 3, 1, 12, 34, 56)
    start, end = W.resolve_window("", "span", "1h", now=now)
    assert start == datetime(2026, 3, 1, 12, 34)
    assert end - start == timedelta(hours=1)


@pytest.mark.parametrize("args, message", [
    (("2026-13-01", "span", "1d"), "not a valid date"),
    (("2026-01-05", "span", "soon"), "not a time span"),
    (("2026-01-05", "span", ""), "Enter a time span"),
    (("2026-01-05", "end", "", ""), "Enter an end date"),
    (("2026-01-05", "end", "", "2026-01-04"), "after the start"),
])
def test_resolve_window_errors(args, message):
    with pytest.raises(W.ScanError, match=message):
        W.resolve_window(*args)


def test_format_helpers():
    assert W.format_duration(timedelta(days=7)) == "7d"
    assert W.format_duration(timedelta(days=1, hours=6, minutes=5)) == \
        "1d 6h"
    assert W.format_duration(timedelta(minutes=45)) == "45m"
    assert W.relative_to(START + timedelta(minutes=4), START) == "in 4m"
    assert W.relative_to(START, START) == "now"
    assert W.format_window(START, END) == \
        "2026-01-05 08:00 to 2026-01-12 08:00 (7d)"


def test_upcoming_runs_inclusive_start_and_limit():
    runs = W.upcoming_runs("*/5 * * * *", START, END, limit=3)
    assert runs == [START, START + timedelta(minutes=5),
                    START + timedelta(minutes=10)]


def test_upcoming_runs_macros_and_reboot():
    assert W.upcoming_runs("@daily", START, END, limit=2) == [
        datetime(2026, 1, 6), datetime(2026, 1, 7)]
    assert W.upcoming_runs("@reboot", START, END) == []
    assert W.upcoming_runs("not a schedule", START, END) == []


def test_count_runs_caps():
    assert W.count_runs("0 2 * * *", START, END) == 7
    assert W.count_runs("* * * * *", START, END, cap=50) == 50
    assert W.format_run_count(1000) == "1000+"


def test_run_scan_on_demo(demo_crontab):
    result = W.run_scan(str(demo_crontab), START, END)
    assert len(result["entries"]) == 13
    assert result["reboot"] == 1
    assert result["parsed"] == 15
    pg = next(e for e in result["entries"] if "pg_dump" in e["command"])
    assert pg["_runs"] == 7 and pg["user"] == "postgres"
    summary = W.scan_summary(result)
    assert summary.startswith("13 jobs in window")
    assert "1 @reboot not scheduled" in summary
    assert "1 outside window" in summary


def test_run_scan_missing_file(tmp_path):
    with pytest.raises(W.ScanError, match="not found"):
        W.run_scan(str(tmp_path / "nope.txt"), START, END)


def test_filter_and_sort(demo_crontab):
    entries = W.run_scan(str(demo_crontab), START, END)["entries"]
    backup = W.filter_entries(entries, "BACKUP")
    assert backup and all("backup" in " ".join(
        str(e[f]) for f in W.SEARCH_FIELDS).lower() for e in backup)
    assert W.filter_entries(entries, "root logrotate")[0]["command"] \
        .startswith("/usr/sbin/logrotate")
    assert W.filter_entries(entries, "   ") == entries

    by_runs = W.sort_entries(entries, "_runs", reverse=True)
    assert by_runs[0]["schedule"] == "*/5 * * * *"
    by_line = W.sort_entries(entries, "line_number")
    assert [e["line_number"] for e in by_line] == sorted(
        e["line_number"] for e in entries)


def test_export_strips_private_keys(demo_crontab, tmp_path):
    entries = W.run_scan(str(demo_crontab), START, END)["entries"]
    out = W.export_entries(entries, "json", str(tmp_path / "out.json"))
    rows = json.loads(open(out).read())
    assert len(rows) == 13
    assert all("_runs" not in row for row in rows)

    out = W.export_entries(entries[:2], "csv", str(tmp_path / "out"))
    assert out.endswith(".csv")
    with open(out, newline="") as fh:
        assert len(list(csv.reader(fh))) == 3


def test_export_errors(tmp_path):
    with pytest.raises(W.ScanError, match="Unsupported"):
        W.export_entries([], "docx", str(tmp_path / "x.docx"))
    with pytest.raises(W.ScanError, match="does not exist"):
        W.export_entries([], "csv", str(tmp_path / "missing" / "x.csv"))


def test_default_export_path_matches_cli(tmp_path):
    path = W.default_export_path("md", START, END, str(tmp_path))
    assert path.endswith("cron_scan_20260105_0800_to_20260112_0800.md")
    assert W.export_extension("text") == "txt"


def test_window_days_and_labels():
    days = W.window_days(START, END)
    assert len(days) == 8  # Mon 5th 08:00 .. Mon 12th 08:00
    assert W.day_label(days[0], START, today=days[1]) == \
        "Mon 2026-01-05  (from 08:00)"
    assert W.day_label(days[1], START, today=days[1]) == \
        "Tue 2026-01-06  (today)"
    assert len(W.window_days(START, START + timedelta(days=900))) == \
        W.MAX_DAY_CHOICES


def test_run_days_respects_start_time():
    # 02:00 daily has already run on the first day (window starts 08:00)
    days = W.run_days("0 2 * * *", START, END)
    assert "2026-01-05" not in days and "2026-01-06" in days
    # Weekdays at 06:00: not on the weekend, not on the first morning,
    # but on the last Monday (the window ends there at 08:00)
    weekdays = W.run_days("0 6 * * 1-5", START, END)
    assert weekdays == ["2026-01-06", "2026-01-07", "2026-01-08",
                        "2026-01-09", "2026-01-12"]
    # Last day ends at 08:00, so an hourly job still runs on it
    assert W.run_days("@hourly", START, END)[-1] == "2026-01-12"
    assert W.run_days("@reboot", START, END) == []


def test_filter_by_day(demo_crontab):
    entries = W.run_scan(str(demo_crontab), START, END)["entries"]
    assert W.filter_by_day(entries, None) == entries
    first_day = "2026-01-05"
    still = W.filter_by_day(entries, first_day, W.DAY_RUNS)
    done = W.filter_by_day(entries, first_day, W.DAY_IDLE)
    assert len(still) + len(done) == len(entries)
    assert {e["schedule"] for e in still} == {
        "*/5 * * * *", "*/15 * * * *", "0 * * * *", "@hourly"}
    saturday = W.filter_by_day(entries, "2026-01-10", W.DAY_IDLE)
    assert any("report.py --daily" in e["command"] for e in saturday)
