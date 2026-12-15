import json
import sys
from datetime import datetime, timedelta

import pytest

from cron_scanner import scanner
from cron_scanner.scanner import (
    CronScanner, default_output_path, parse_datetime, parse_timespan,
)


def test_parse_datetime_formats():
    assert parse_datetime("2026-01-05") == datetime(2026, 1, 5)
    assert parse_datetime("2026-01-05T14:30") == datetime(2026, 1, 5, 14, 30)
    assert parse_datetime("2026-01-05 14:30") == datetime(2026, 1, 5, 14, 30)
    with pytest.raises(ValueError):
        parse_datetime("05/01/2026")


def test_parse_timespan():
    assert parse_timespan("1d2h30m") == timedelta(days=1, hours=2,
                                                   minutes=30)
    with pytest.raises(ValueError):
        parse_timespan("soon")


def test_default_output_path(tmp_path):
    path = default_output_path("text", datetime(2026, 1, 5, 8),
                               datetime(2026, 1, 6, 8), str(tmp_path))
    assert path == str(tmp_path / "cron_scan_20260105_0800_to_"
                                  "20260106_0800.txt")


def test_cli_writes_json(monkeypatch, tmp_path, sample_crontab, capsys):
    out = tmp_path / "out.json"
    monkeypatch.setattr(sys, "argv", [
        "cron-scanner", "--file", str(sample_crontab), "--start-time",
        "2026-01-05T08:00", "--time-span", "7d", "--format", "json",
        "--output", str(out)])
    assert scanner.main() == 0
    rows = json.loads(out.read_text())
    assert len(rows) == 5
    assert rows[0]["next_run"] == "2026-01-05T08:00:00"


def test_cli_default_filename(monkeypatch, tmp_path, sample_crontab):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "cron-scanner", "--file", str(sample_crontab), "--start-time",
        "2026-01-05T08:00", "--format", "md"])
    assert scanner.main() == 0
    assert (tmp_path / "cron_scan_20260105_0800_to_20260106_0800.md"
            ).exists()


@pytest.mark.parametrize("fmt", ["csv", "json", "xlsx", "text", "md",
                                 "pdf"])
def test_every_format_exports(fmt, tmp_path, sample_crontab):
    sc = CronScanner(filename=str(sample_crontab))
    entries = sc.scan(datetime(2026, 1, 5, 8), time_span=timedelta(days=1))
    written = sc.export(entries, fmt, str(tmp_path / f"out.{fmt}"))
    assert written and (tmp_path / written).exists()
