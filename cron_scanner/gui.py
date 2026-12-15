#!/usr/bin/env python3
"""cron_scanner.gui - desktop GUI front-end for Cron Scanner.

Wraps the same parser, scanner and formatters as the CLI behind a Tkinter
window:

* Choose the current user's crontab (``crontab -l``) or any crontab file.
* Pick a time window (start + span, or start + end) in local time.
* See matching jobs in a sortable, filterable table, with plain-English
  schedules and the next runs of the selected job.
* Export what is shown to CSV, JSON, XLSX, Text, Markdown or PDF.

The GUI is read-only: it never writes to a crontab. Scans run on a worker
thread and report back through a queue, so the window never freezes.

Tkinter ships with CPython on Windows and macOS. On Linux install the system
package ``python3-tk``.

Run:  python -m cron_scanner.gui   (or the ``cron-scanner-gui`` command)
"""
from __future__ import annotations

import os
import queue
import sys
import threading
import traceback
from typing import Callable, Optional

# The CLI sentinel lets a frozen GUI executable run a scan from a terminal:
#   cron-scanner-gui.exe --cli --file crontab.txt --format json
CLI_SENTINEL = "--cli"


def _set_window_icon(root) -> None:
    """Window/taskbar icon from the bundled PNG (if available)."""
    import tkinter as tk
    from .gui_widgets import _asset_path

    icon_path = _asset_path("cron_scanner_icon_256.png")
    if icon_path.exists():
        try:
            icon = tk.PhotoImage(master=root, file=str(icon_path))
            root._icon_image = icon  # keep a reference
            root.iconphoto(True, icon)
        except Exception:  # noqa: BLE001
            pass


def _show_splash(root):
    """Borderless splash shown while pandas/reportlab and widgets load."""
    import tkinter as tk
    from .gui_widgets import APP_NAME, TAGLINE, _asset_path

    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    try:
        from . import gui_theme as T
        bg, border, text_fg, muted = T.SURFACE, T.BORDER, T.TEXT, T.MUTED
        track, fill = T.FIELD, T.ACCENT
        fonts = T.pick_fonts(root)
    except Exception:  # noqa: BLE001
        bg, border, text_fg, muted = "#18191b", "#363a3f", "#edeef0", "#8b8f98"
        track, fill = "#111113", "#12a594"
        fonts = {"display": ("TkDefaultFont", 22, "bold"),
                 "small": ("TkDefaultFont", 9)}

    w, h = 400, 250
    sw, sh = splash.winfo_screenwidth(), splash.winfo_screenheight()
    splash.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
    frame = tk.Frame(splash, bg=bg, highlightthickness=1,
                     highlightbackground=border, highlightcolor=border)
    frame.pack(fill="both", expand=True)

    icon_path = _asset_path("cron_scanner_icon_256.png")
    shown = False
    if icon_path.exists():
        try:
            from .gui_widgets import _icon_image
            icon = _icon_image(splash, icon_path, 64)
            lbl = tk.Label(frame, image=icon, bg=bg)
            lbl.image = icon
            lbl.pack(pady=(30, 8))
            shown = True
        except Exception:  # noqa: BLE001
            pass
    if not shown:
        tk.Frame(frame, height=30, bg=bg).pack()
    tk.Label(frame, text=APP_NAME, font=fonts["display"], fg=text_fg,
             bg=bg).pack()
    tk.Label(frame, text=TAGLINE.capitalize(), font=fonts["small"],
             fg=muted, bg=bg).pack(pady=(0, 18))

    bar_w, bar_h = 240, 4
    bar = tk.Canvas(frame, width=bar_w, height=bar_h, bg=track,
                    highlightthickness=0, bd=0)
    bar.pack(pady=(0, 10))
    progress = bar.create_rectangle(0, 0, 0, bar_h, fill=fill, outline="")
    status = tk.Label(frame, text="Starting…", font=fonts["small"],
                      fg=muted, bg=bg)
    status.pack(pady=(0, 16))

    def set_progress(fraction: float, text: Optional[str] = None) -> None:
        bar.coords(progress, 0, 0, int(bar_w * fraction), bar_h)
        if text is not None:
            status.configure(text=text)
        splash.update()

    splash._set_progress = set_progress
    splash.update()
    return splash


def _run_gui(splash=None, root=None,
             _on_ready: Optional[Callable] = None,
             initial_file: Optional[str] = None) -> int:
    if splash:
        splash._set_progress(0.15, "Loading scanner…")
    from . import gui_worker as W

    if splash:
        splash._set_progress(0.45, "Loading interface…")
    from . import gui_widgets as G

    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    class App:
        """The main application window."""

        def __init__(self, root: "tk.Tk") -> None:
            self.root = root
            root.title(f"{G.APP_NAME}  -  {G.TAGLINE}")
            root.minsize(980, 680)
            self.msg_queue: "queue.Queue[tuple]" = queue.Queue()
            self.worker: Optional[threading.Thread] = None
            self._busy = False
            self._result = None
            self._rows = []
            self._row_map = {}
            self._sort_col = "next_run"
            self._sort_reverse = False
            self._last_export: Optional[str] = None
            G.build_widgets(self)
            self._log("Ready. Choose a crontab and a time window, then "
                      "press Scan.")
            self.root.after(100, self._poll_queue)

        # -- logging / status ------------------------------------------
        def _log(self, text: str) -> None:
            G.log(self, text)

        def _set_busy(self, busy: bool) -> None:
            self._busy = busy
            self.scan_btn.configure(state="disabled" if busy else "normal")
            if busy:
                G.set_status(self, "busy", "Scanning…")

        # -- source / window -------------------------------------------
        def _pick_file(self) -> None:
            initial = os.path.dirname(self.file_var.get()) or None
            path = filedialog.askopenfilename(
                parent=self.root, title="Open a crontab file",
                initialdir=initial,
                filetypes=[("Crontab files", "*.txt *.cron *crontab*"),
                           ("All files", "*.*")])
            if path:
                self.file_var.set(path)
                self.source_mode.set("file")
                G._sync_source(self)

        def _use_user_crontab(self) -> None:
            self.source_mode.set("user")
            G._sync_source(self)

        def _set_now(self) -> None:
            self.start_var.set(f"{W.now_minute():%Y-%m-%d %H:%M}")

        def _source(self) -> Optional[str]:
            if self.source_mode.get() == "user":
                return None
            path = self.file_var.get().strip()
            if not path:
                raise W.ScanError("Choose a crontab file first (Browse…).")
            return path

        # -- scanning --------------------------------------------------
        def _on_scan(self) -> None:
            if self._busy:
                return
            try:
                source = self._source()
                start, end = W.resolve_window(
                    self.start_var.get(), self.window_mode.get(),
                    self.span_var.get(), self.end_var.get())
            except W.ScanError as exc:
                self._log(f"ERROR: {exc}")
                G.set_status(self, "error", "Check your input")
                messagebox.showwarning("Cannot scan", str(exc),
                                       parent=self.root)
                return
            self._set_busy(True)
            label = source or "your crontab (crontab -l)"
            self._log(f"Scanning {label}\n{W.format_window(start, end)}")

            def work():
                try:
                    result = W.run_scan(source, start, end)
                    self.msg_queue.put(("result", result))
                except W.ScanError as exc:
                    self.msg_queue.put(("error", str(exc)))
                except Exception as exc:  # noqa: BLE001
                    self.msg_queue.put(("error", f"Scan failed: {exc}"))
                    self.msg_queue.put(("trace", traceback.format_exc()))
                finally:
                    self.msg_queue.put(("done", None))

            self.worker = threading.Thread(target=work, daemon=True)
            self.worker.start()

        def _apply_result(self, result) -> None:
            self._result = result
            self._rows = result["entries"]
            count = len(self._rows)
            noun = "job" if count == 1 else "jobs"
            self._log(f"Found {count} {noun} in the window "
                      f"({result['parsed']} parsed).")
            if result.get("reboot"):
                self._log(f"WARNING: {result['reboot']} @reboot "
                          "entr{} skipped (no time schedule).".format(
                              "y" if result["reboot"] == 1 else "ies"))
            if result.get("system_style"):
                self._log("System-style crontab: user column detected.")
            self.summary_label.configure(text=W.scan_summary(result))
            self.window_label.configure(
                text=f"{result['source_label']}  ·  "
                     f"{W.format_window(result['start'], result['end'])}")
            self.empty_label.configure(
                text="No jobs run in this window. Try a longer time span.")
            G.set_day_choices(self, result["start"], result["end"])
            self.export_btn.configure(state="normal")
            self.export_note.configure(
                text="Exports the rows shown, using the CLI's formatters.")
            self._refresh_table()
            children = self.tree.get_children()
            if children:
                self.tree.selection_set(children[0])
                self.tree.focus(children[0])
            G.set_status(self, "success", f"{count} {noun}")

        def _poll_queue(self) -> None:
            try:
                while True:
                    kind, payload = self.msg_queue.get_nowait()
                    try:
                        if kind == "result":
                            self._apply_result(payload)
                        elif kind == "error":
                            self._log(f"ERROR: {payload}")
                            G.set_status(self, "error", "Scan failed")
                        elif kind == "trace":
                            self._log(payload.rstrip())
                        elif kind == "done":
                            self._set_busy(False)
                    except Exception as exc:  # noqa: BLE001
                        self._log(f"ERROR: GUI update failed: {exc}")
            except queue.Empty:
                pass
            self.root.after(100, self._poll_queue)

        # -- table -----------------------------------------------------
        def _visible_rows(self):
            rows = W.filter_entries(self._rows, self.filter_var.get())
            rows = W.filter_by_day(rows, G.selected_day(self),
                                   self.day_mode.get())
            return W.sort_entries(rows, self._sort_col, self._sort_reverse)

        def _refresh_table(self) -> None:
            selected = self._selected_entry()
            rows = self._visible_rows()
            G.fill_table(self, rows)
            total = len(self._rows)
            if self._result is None:
                self.count_label.configure(text="")
            elif len(rows) == total:
                self.count_label.configure(text=f"{total} shown")
            else:
                self.count_label.configure(
                    text=f"{len(rows)} of {total} shown")
            if rows:
                self.empty_label.place_forget()
            else:
                if self._result is not None and total:
                    self.empty_label.configure(
                        text="No jobs match the filters.")
                self.empty_label.place(relx=0.5, rely=0.45,
                                       anchor="center")
            if selected is not None:
                for iid, entry in self._row_map.items():
                    if entry is selected:
                        self.tree.selection_set(iid)
                        break
            self._show_details()

        def _sort_by(self, column: str) -> None:
            if self._sort_col == column:
                self._sort_reverse = not self._sort_reverse
            else:
                self._sort_col, self._sort_reverse = column, False
            self._refresh_table()

        def _selected_entry(self):
            sel = self.tree.selection()
            return self._row_map.get(sel[0]) if sel else None

        def _show_details(self) -> None:
            G.show_details(self, self._selected_entry())

        def _clear_filter(self) -> None:
            self.day_var.set(G.ANY_DAY)
            self.filter_var.set("")  # refreshes the table

        def _focus_filter(self) -> None:
            self.filter_entry.focus_set()
            self.filter_entry.select_range(0, "end")

        def _copy_command(self) -> None:
            entry = self._selected_entry()
            if entry is None:
                return
            self.root.clipboard_clear()
            self.root.clipboard_append(entry.get("command", ""))
            self._log("Copied the command to the clipboard.")

        def _tree_menu(self, event) -> None:
            iid = self.tree.identify_row(event.y)
            if not iid:
                return
            self.tree.selection_set(iid)
            menu = tk.Menu(self.root, tearoff=False)
            menu.add_command(label="Copy command",
                             command=self._copy_command)
            menu.add_command(label="Copy schedule", command=lambda: (
                self.root.clipboard_clear(),
                self.root.clipboard_append(
                    self._row_map[iid].get("schedule", ""))))
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        # -- export ----------------------------------------------------
        def _on_export(self) -> None:
            if self._result is None:
                messagebox.showinfo("Nothing to export",
                                    "Run a scan first.", parent=self.root)
                return
            rows = self._visible_rows()
            fmt = self.format_var.get()
            ext = W.export_extension(fmt)
            label = dict(W.GUI_FORMATS).get(fmt, fmt.upper())
            folder = (os.path.dirname(self._last_export)
                      if self._last_export else os.getcwd())
            default = W.default_export_path(fmt, self._result["start"],
                                            self._result["end"], folder)
            path = filedialog.asksaveasfilename(
                parent=self.root, title=f"Export {label}",
                initialdir=folder, initialfile=os.path.basename(default),
                defaultextension=f".{ext}",
                filetypes=[(f"{label} files", f"*.{ext}"),
                           ("All files", "*.*")])
            if not path:
                return
            self.export_to(path, fmt, rows)

        def export_to(self, path: str, fmt: str, rows=None) -> Optional[str]:
            rows = self._visible_rows() if rows is None else rows
            try:
                written = W.export_entries(rows, fmt, path)
            except Exception as exc:  # noqa: BLE001
                self._log(f"ERROR: export failed: {exc}")
                G.set_status(self, "error", "Export failed")
                messagebox.showerror("Export failed", str(exc),
                                     parent=self.root)
                return None
            self._last_export = written
            noun = "row" if len(rows) == 1 else "rows"
            self._log(f"Exported {len(rows)} {noun} to {written}")
            label = dict(W.GUI_FORMATS).get(fmt, fmt.upper())
            self.export_note.configure(
                text=f"Saved {len(rows)} {noun} as {label}. The full path "
                     "is in the Activity log.")
            self.open_folder_btn.configure(state="normal")
            G.set_status(self, "success", "Exported")
            return written

        def _open_last_export(self) -> None:
            if self._last_export:
                try:
                    W.open_in_file_manager(self._last_export)
                except Exception as exc:  # noqa: BLE001
                    self._log(f"ERROR: could not open folder: {exc}")

    if root is None:
        root = tk.Tk()
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    try:
        from . import gui_theme
        gui_theme.apply_theme(root)
    except Exception:  # noqa: BLE001 - keep the plain clam look
        pass
    if splash:
        splash._set_progress(0.8, "Building window…")
    app = App(root)
    if initial_file:
        app.file_var.set(os.path.abspath(initial_file))
        app.source_mode.set("file")
        G._sync_source(app)
    try:
        from . import gui_theme
        gui_theme.center_window(root, 1280, 900)
    except Exception:  # noqa: BLE001
        pass
    if splash:
        splash._set_progress(1.0, "Ready")
        splash.destroy()
    root.deiconify()
    # Show the file name end of a long preselected path.
    root.after(100, lambda: app.file_entry.xview_moveto(1.0))

    def _report_callback_exception(exc, val, tb):
        # Windowed builds have no stderr: show errors in the log instead.
        text = "".join(traceback.format_exception(exc, val, tb))
        try:
            app._log("ERROR: unexpected GUI error:\n" + text)
        except Exception:  # noqa: BLE001
            pass
        messagebox.showerror("Unexpected error", str(val), parent=root)

    root.report_callback_exception = _report_callback_exception
    if _on_ready is not None:
        root.after(200, lambda: _on_ready(app, root))
    root.mainloop()
    return 0


def main(argv=None) -> int:
    """Entry point. Fails gracefully if Tkinter is unavailable."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == CLI_SENTINEL:
        from .scanner import main as cli_main
        sys.argv = [sys.argv[0]] + argv[1:]
        return cli_main()
    import argparse
    from . import __version__
    ap = argparse.ArgumentParser(
        prog="cron-scanner-gui",
        description="Cron Scanner desktop GUI. Use --cli as the first "
                    "argument to run the command-line scanner instead.")
    ap.add_argument("-f", "--file",
                    help="crontab file to preselect in the window")
    ap.add_argument("-v", "--version", action="version",
                    version=f"%(prog)s {__version__}")
    opts = ap.parse_args(argv)
    try:
        import tkinter as tk
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(
            "Tkinter is not available. On Linux install it with your "
            f"package manager (e.g. 'sudo apt install python3-tk'). "
            f"Error: {exc}")
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise SystemExit(
            f"Could not open a window: {exc}\nThe GUI needs a desktop "
            "session (on WSL use WSLg; over SSH use X forwarding).")
    _set_window_icon(root)
    root.withdraw()
    splash = _show_splash(root)
    return _run_gui(splash, root, initial_file=opts.file)


if __name__ == "__main__":
    raise SystemExit(main())
