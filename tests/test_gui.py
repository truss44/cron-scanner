"""End-to-end GUI test. Skipped when Tk or a display is unavailable."""
import os
from datetime import datetime

import pytest

tk = pytest.importorskip("tkinter")


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    r.withdraw()
    yield r
    try:
        r.destroy()
    except tk.TclError:
        pass


def _run(root, demo_crontab, checks):
    from cron_scanner import gui, gui_widgets as G

    errors = []

    def ready(app, root):
        app.source_mode.set("file")
        G._sync_source(app)
        app.file_var.set(str(demo_crontab))
        app.start_var.set("2026-01-05 08:00")
        app.span_var.set("7d")
        app._on_scan()
        deadline = datetime.now().timestamp() + 20

        def wait():
            if (app._busy or app._result is None) and \
                    datetime.now().timestamp() < deadline:
                root.after(50, wait)
                return
            try:
                checks(app)
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)
            finally:
                root.quit()
        root.after(50, wait)

    root.after(30000, root.quit)  # safety net
    gui._run_gui(None, root, _on_ready=ready)
    if errors:
        raise errors[0]


def test_scan_filter_sort_export(root, demo_crontab, tmp_path):
    from cron_scanner import gui_widgets as G

    def checks(app):
        assert app._modern_ui
        assert len(app.tree.get_children()) == 13
        assert "13 jobs in window" in app.summary_label.cget("text")
        # First row is selected and its details are shown.
        assert app.detail_cmd.cget("text")
        assert "Copy" in app.copy_btn.cget("text")

        app.filter_var.set("backup")
        assert len(app.tree.get_children()) == 4
        assert app.count_label.cget("text") == "4 of 13 shown"

        app._sort_by("_runs")
        app._sort_by("_runs")  # descending
        first = app.tree.get_children()[0]
        assert app._row_map[first]["_runs"] == 169

        # Day filter: jobs already done for the first day of the window.
        app.filter_var.set("")
        values = app.day_combo.cget("values")
        assert values[0] == G.ANY_DAY and len(values) == 9
        app.day_var.set(values[1])
        app.day_mode.set("idle")
        app._refresh_table()
        assert app.count_label.cget("text") == "9 of 13 shown"
        app.day_mode.set("runs")
        app._refresh_table()
        assert app.count_label.cget("text") == "4 of 13 shown"
        app._clear_filter()
        assert app.count_label.cget("text") == "13 shown"
        app.filter_var.set("backup")

        out = app.export_to(str(tmp_path / "jobs.md"), "md")
        assert out and os.path.exists(out)
        lines = [ln for ln in open(out).read().splitlines()
                 if ln.startswith("|")]
        assert len(lines) == 2 + 4  # header + separator + filtered rows

        dlg = G.show_about(app.root)
        dlg.destroy()

    _run(root, demo_crontab, checks)


def test_bad_input_does_not_scan(root, demo_crontab, monkeypatch):
    from tkinter import messagebox

    shown = []
    monkeypatch.setattr(messagebox, "showwarning",
                        lambda *a, **k: shown.append(a))

    def checks(app):
        app.span_var.set("soon")
        app._on_scan()
        assert shown and "not a time span" in shown[-1][1]
        assert not app._busy

    _run(root, demo_crontab, checks)


def test_classic_fallback_when_theme_fails(root, demo_crontab,
                                           monkeypatch):
    from cron_scanner import gui_theme

    def boom(_root):
        raise RuntimeError("theme unavailable")

    monkeypatch.setattr(gui_theme, "apply_theme", boom)

    def checks(app):
        assert not app._modern_ui
        assert len(app.tree.get_children()) == 13

    _run(root, demo_crontab, checks)
