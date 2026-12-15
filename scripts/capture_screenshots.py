#!/usr/bin/env python3
"""Capture the README screenshots of the Cron Scanner GUI.

Drives the real GUI against ``docs/screenshots/demo_crontab.txt`` with a
fixed start time, so the images are the same on every run, and saves PNGs to
``docs/screenshots/``. Needs an X display; on a headless Linux box run it
under Xvfb:

    xvfb-run -a -s "-screen 0 1600x1000x24" python scripts/capture_screenshots.py

Re-run it after changing the layout or replacing the logo.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = ROOT / "docs" / "screenshots"
DEMO = OUT / "demo_crontab.txt"
START = "2026-01-05 08:00"
SPAN = "7d"
WIDTH, HEIGHT = 1280, 900


def grab(widget, path: Path) -> None:
    """Screenshot a toplevel window and save it as an optimised PNG."""
    from PIL import ImageGrab

    widget.update_idletasks()
    widget.update()
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    w, h = widget.winfo_width(), widget.winfo_height()
    # On X11 the menubar sits just above the window's client area.
    menu_name = widget.cget("menu") if hasattr(widget, "cget") else ""
    if menu_name:
        # The wm geometry's y is the top of the wrapper (menubar included).
        top = int(widget.wm_geometry().rsplit("+", 1)[1])
        y, h = top, h + (y - top)
    image = ImageGrab.grab(bbox=(x, y, x + w, y + h),
                           xdisplay=os.environ.get("DISPLAY"))
    image.convert("RGB").save(path, optimize=True)
    print(f"saved {path.relative_to(ROOT)} ({w}x{h})")


def main() -> int:
    import tkinter as tk
    from cron_scanner import gui, gui_widgets as G

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.gettempdir()) / "cron-scanner-demo"
    tmp.mkdir(exist_ok=True)
    steps = []
    failures = []

    def run(app, root):
        root.geometry(f"{WIDTH}x{HEIGHT}+0+0")
        app.source_mode.set("file")
        G._sync_source(app)
        app.file_var.set(str(DEMO))
        app.start_var.set(START)
        app.span_var.set(SPAN)
        app._on_scan()

        def wait_scan():
            if app._busy or app._result is None:
                root.after(100, wait_scan)
                return
            next_step()

        def select(match):
            for iid, entry in app._row_map.items():
                if match in entry["command"]:
                    app.tree.selection_set(iid)
                    app.tree.focus(iid)
                    app.tree.see(iid)
                    return

        def shot_main():
            select("pg_dump")
            root.after(400, lambda: (grab(root, OUT / "main.png"),
                                     next_step()))

        def shot_filter():
            app.filter_var.set("backup")
            select("snapshot.sh --full")
            root.after(400, lambda: (grab(root, OUT / "filter.png"),
                                     next_step()))

        def shot_day():
            app.filter_var.set("")
            app.day_var.set(app.day_combo.cget("values")[1])
            app.day_mode.set("idle")
            app._refresh_table()
            select("pg_dump")
            root.after(400, lambda: (grab(root, OUT / "day-filter.png"),
                                     next_step()))

        def shot_export():
            app._clear_filter()
            app.format_var.set("pdf")
            select("certbot")
            app.export_to(str(tmp / "cron_scan_20260105_0800_to_"
                                    "20260112_0800.pdf"), "pdf")
            root.after(400, lambda: (grab(root, OUT / "export.png"),
                                     next_step()))

        def shot_about():
            dlg = G.show_about(root)
            dlg.geometry("+40+40")

            def capture():
                grab(dlg, OUT / "about.png")
                dlg.destroy()
                next_step()
            root.after(600, capture)

        steps.extend([shot_main, shot_filter, shot_day, shot_export,
                      shot_about,
                      root.destroy])

        def next_step():
            if steps:
                step = steps.pop(0)
                try:
                    step()
                except Exception as exc:  # noqa: BLE001
                    failures.append(exc)
                    root.destroy()

        root.after(300, wait_scan)

    root = tk.Tk()
    root.withdraw()
    gui._run_gui(None, root, _on_ready=run)
    if failures:
        raise failures[0]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
