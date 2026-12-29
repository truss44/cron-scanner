from datetime import datetime, timedelta

from cron_scanner.parser import CronParser, expand_special

CRONTAB = """\
SHELL=/bin/bash
# comment
*/5 * * * * /usr/local/bin/backup.sh --full
30 2 * * 1-5 /usr/bin/echo "Hello ; world" # inline comment
1 1 * * * root /path/a.sh --foo; /path/b.sh -v
@hourly root /usr/bin/find /var/log -type f -delete
@reboot root /usr/local/bin/onboot.sh
"""


def _parse(text=CRONTAB):
    return CronParser(crontab_content=text).parse()


def test_ignores_comments_blank_lines_and_env():
    entries = _parse()
    assert all(not e["command"].startswith(("SHELL", "#")) for e in entries)
    assert len(entries) == 6


def test_env_value_with_spaces_is_not_a_job():
    entries = _parse('MESSAGE = "The nightly backup has finished"\n@daily /bin/backup')

    assert [(e["line_number"], e["command"]) for e in entries] == [(2, "/bin/backup")]


def test_quoted_semicolon_and_inline_comment():
    entry = next(e for e in _parse() if "echo" in e["command"])
    assert entry["command"] == '/usr/bin/echo "Hello ; world"'


def test_semicolon_splits_into_separate_entries():
    cmds = [e["command"] for e in _parse() if e["line_number"] == 5]
    assert cmds == ["/path/a.sh --foo", "/path/b.sh -v"]
    assert all(e["user"] == "root" for e in _parse()
               if e["line_number"] == 5)


def test_macro_with_username_keeps_full_command():
    entry = next(e for e in _parse() if e["schedule"] == "@hourly")
    assert entry["user"] == "root"
    assert entry["command"] == "/usr/bin/find /var/log -type f -delete"


def test_descriptions_are_human_readable():
    by_schedule = {e["schedule"]: e["description"] for e in _parse()}
    assert by_schedule["*/5 * * * *"] == "Every 5 minutes"
    assert by_schedule["@reboot"] == "At reboot"


def test_expand_special():
    assert expand_special("@daily") == "0 0 * * *"
    assert expand_special("@reboot") is None
    assert expand_special("5 4 * * *") == "5 4 * * *"


def test_entries_in_range_sorted_and_skip_reboot():
    parser = CronParser(crontab_content=CRONTAB)
    start = datetime(2026, 1, 5, 8, 0)  # a Monday
    found = parser.get_entries_in_range(start, time_span=timedelta(days=1))
    assert [e["next_run"] for e in found] == sorted(
        e["next_run"] for e in found)
    assert all(e["schedule"] != "@reboot" for e in found)
    assert found[0]["next_run"] == "2026-01-05T08:00:00"


def test_sample_file(sample_crontab):
    entries = CronParser(filename=str(sample_crontab)).parse()
    assert any(e["user"] == "username" for e in entries)
