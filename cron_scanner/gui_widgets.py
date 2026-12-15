"""Window layout, menus and event handlers for the Cron Scanner GUI.

The layout is built from a few factory helpers (``_card``, ``_chip``,
``_label``...) that return the custom themed widgets from
:mod:`cron_scanner.gui_theme` when the theme loaded, and plain ttk widgets
otherwise. If anything fails while building the themed ("modern") layout the
window is torn down and rebuilt in the classic look, so styling can never
stop the app from starting.
"""
from __future__ import annotations

import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import TYPE_CHECKING, Any, Dict, List

from . import gui_worker as W

if TYPE_CHECKING:  # pragma: no cover
    from .gui import App

APP_NAME = "Cron Scanner"
ANY_DAY = "Any day"
TAGLINE = "every job, on time"

# (column id, heading, width, stretch, anchor)
COLUMNS = [
    ("next_run", "Next run", 150, False, "w"),
    ("_runs", "Runs", 64, False, "e"),
    ("schedule", "Schedule", 120, False, "w"),
    ("description", "Description", 190, True, "w"),
    ("command", "Command", 300, True, "w"),
    ("user", "User", 84, False, "w"),
    ("line_number", "Line", 56, False, "e"),
]


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def _theme():
    from . import gui_theme as T
    return T


def _modern(self: "App") -> bool:
    return bool(getattr(self, "_modern_ui", False))


def _shortcut_mod() -> str:
    return "Command" if sys.platform == "darwin" else "Control"


def _accel(key: str) -> str:
    return ("Cmd+" if sys.platform == "darwin" else "Ctrl+") + key


def _asset_path(name: str):
    """Locate a bundled asset (source tree, wheel or PyInstaller exe)."""
    from pathlib import Path
    here = Path(__file__).resolve().parent
    candidates = [here / "assets" / name]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.insert(0, Path(meipass) / "cron_scanner" / "assets" / name)
        candidates.insert(1, Path(meipass) / "assets" / name)
    for path in candidates:
        if path.exists():
            return path
    return candidates[-1]


def _icon_image(master, path, size: int):
    """A smoothly scaled PhotoImage of ``path`` (Pillow, else Tk)."""
    try:
        from PIL import Image, ImageTk
        try:
            from . import gui_theme as T
            size = int(size * T.ui_scale(master))
        except Exception:  # noqa: BLE001
            pass
        img = Image.open(path).convert("RGBA")
        img = img.resize((size, size), Image.LANCZOS)
        return ImageTk.PhotoImage(img, master=master)
    except Exception:  # noqa: BLE001
        icon = tk.PhotoImage(master=master, file=str(path))
        return icon.subsample(max(icon.width() // size, 1))


def app_version() -> str:
    try:
        from . import __version__
        return __version__
    except Exception:  # noqa: BLE001
        return ""


def _bg(self: "App") -> str:
    return _theme().SURFACE if _modern(self) else None


def _frame(self: "App", parent, bg=None):
    if _modern(self):
        return tk.Frame(parent, bg=bg or _theme().SURFACE, bd=0,
                        highlightthickness=0)
    return ttk.Frame(parent)


def _label(self: "App", parent, text="", kind="body", bg=None, **kw):
    """A text label. ``kind`` picks colour + font in the modern layout."""
    if not _modern(self):
        style = {"field": "Field.TLabel", "muted": "Muted.TLabel"}.get(kind)
        if kind == "mono":
            kw.setdefault("font", "TkFixedFont")
        kw.pop("fg", None)
        return ttk.Label(parent, text=text, style=style or "TLabel", **kw)
    T = _theme()
    fonts = self._fonts
    look = {
        "body": (T.TEXT_DIM, fonts["body"]),
        "strong": (T.TEXT, fonts["body_bold"]),
        "title": (T.TEXT, fonts["title"]),
        "field": (T.TEXT_DIM, fonts["small_bold"]),
        "muted": (T.MUTED, fonts["small"]),
        "mono": (T.TEXT, fonts["mono"]),
        "mono_muted": (T.MUTED, fonts["mono"]),
        "accent": (T.ACCENT_TEXT, fonts["body_bold"]),
    }[kind]
    fg = kw.pop("fg", look[0])
    return tk.Label(parent, text=text, bg=bg or T.SURFACE, fg=fg,
                    font=kw.pop("font", look[1]), bd=0, **kw)


def _card(self: "App", parent, title, subtitle=None):
    """A rounded Card (modern) or LabelFrame (classic) with ``.body``."""
    if _modern(self):
        return _theme().Card(parent, title=title, subtitle=subtitle)
    frame = ttk.LabelFrame(parent, text=title, padding=8)
    frame.body = frame
    frame.head = None
    frame.subtitle = None
    return frame


def _chip(self: "App", parent, text, variable, value=None, command=None,
          height=30, min_width=62):
    if _modern(self):
        return _theme().Chip(parent, text, variable, value=value,
                             command=command, height=height,
                             min_width=min_width)
    if value is None:
        return ttk.Checkbutton(parent, text=text, variable=variable,
                               command=command)
    return ttk.Radiobutton(parent, text=text, variable=variable,
                           value=value, command=command)


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #
def build_widgets(self: "App") -> None:
    build_menus(self)
    built = False
    if getattr(self.root, "_cs_fonts", None) is not None:
        try:
            self._modern_ui = True
            _build_layout(self)
            built = True
        except Exception:  # noqa: BLE001 - fall back to the classic look
            _teardown(self)
    if not built:
        self._modern_ui = False
        _build_layout(self)
    _bind_shortcuts(self)
    _sync_source(self)
    _sync_window_mode(self)


def _teardown(self: "App") -> None:
    self._modern_ui = False
    self.status_pill = None
    for child in list(self.root.winfo_children()):
        if not isinstance(child, tk.Menu):
            try:
                child.destroy()
            except Exception:  # noqa: BLE001
                pass


def _build_layout(self: "App") -> None:
    if _modern(self):
        T = _theme()
        self._fonts = T.fonts_for(self.root)
        main = tk.Frame(self.root, bg=T.BG)
    else:
        self._fonts = None
        main = ttk.Frame(self.root, padding=6)
    main.pack(fill="both", expand=True)
    main.columnconfigure(0, weight=1)
    self._main = main

    row = 0
    if _modern(self):
        _header(self, main)
        _theme().Divider(main).grid(row=1, column=0, sticky="ew")
        row = 2
    else:
        self.status_pill = None

    top = _frame(self, main, bg=_theme().BG if _modern(self) else None)
    top.grid(row=row, column=0, sticky="ew", padx=18, pady=(14, 0))
    for col, weight in enumerate((5, 5, 4)):
        top.columnconfigure(col, weight=weight, uniform="top")
    _source_card(self, top).grid(row=0, column=0, sticky="nsew",
                                 padx=(0, 8))
    _window_card(self, top).grid(row=0, column=1, sticky="nsew", padx=8)
    _export_card(self, top).grid(row=0, column=2, sticky="nsew",
                                 padx=(8, 0))

    _action_bar(self, main, row + 1)

    body = _frame(self, main, bg=_theme().BG if _modern(self) else None)
    body.grid(row=row + 2, column=0, sticky="nsew", padx=18)
    body.grid_configure(pady=(0, 16))
    body.columnconfigure(0, weight=7, uniform="body")
    body.columnconfigure(1, weight=3, uniform="body")
    body.rowconfigure(0, weight=1)
    _results_card(self, body).grid(row=0, column=0, sticky="nsew",
                                   padx=(0, 8))
    side = _frame(self, body, bg=_theme().BG if _modern(self) else None)
    side.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    side.columnconfigure(0, weight=1)
    side.rowconfigure(0, weight=1)
    side.rowconfigure(1, weight=1)
    _details_card(self, side).grid(row=0, column=0, sticky="nsew")
    _log_card(self, side).grid(row=1, column=0, sticky="nsew",
                               pady=(14, 0))
    main.rowconfigure(row + 2, weight=1)


def _header(self: "App", main) -> None:
    T = _theme()
    fonts = self._fonts
    header = tk.Frame(main, bg=T.HEADER_BG)
    header.grid(row=0, column=0, sticky="ew")
    inner = tk.Frame(header, bg=T.HEADER_BG)
    inner.pack(fill="x", padx=20, pady=10)

    self._header_icon = None
    icon_path = _asset_path("cron_scanner_icon_256.png")
    if icon_path.exists():
        try:
            self._header_icon = _icon_image(self.root, icon_path, 40)
            tk.Label(inner, image=self._header_icon, bg=T.HEADER_BG).pack(
                side="left", padx=(0, 12))
        except Exception:  # noqa: BLE001
            self._header_icon = None

    brand = tk.Frame(inner, bg=T.HEADER_BG)
    brand.pack(side="left")
    title_row = tk.Frame(brand, bg=T.HEADER_BG)
    title_row.pack(anchor="w")
    tk.Label(title_row, text=APP_NAME, bg=T.HEADER_BG, fg=T.TEXT,
             font=fonts["display"]).pack(side="left")
    version = app_version()
    if version:
        tk.Label(title_row, text=f"v{version}", bg=T.SURFACE_HI,
                 fg=T.TEXT_DIM, font=fonts["tiny"], padx=6, pady=1).pack(
            side="left", padx=(10, 0), pady=(6, 0))
    tk.Label(brand, text=TAGLINE.capitalize(), bg=T.HEADER_BG, fg=T.MUTED,
             font=fonts["small"]).pack(anchor="w")

    self.status_pill = T.StatusPill(inner, bg=T.HEADER_BG)
    self.status_pill.pack(side="right")
    tk.Label(inner, text="Read-only  ·  never edits your crontab",
             bg=T.HEADER_BG, fg=T.MUTED, font=fonts["small"]).pack(
        side="right", padx=(0, 16))


def _source_card(self: "App", parent):
    card = _card(self, parent, "Source", "Which crontab to read")
    b = card.body
    b.columnconfigure(0, weight=1)

    chips = _frame(self, b)
    chips.grid(row=0, column=0, columnspan=2, sticky="w")
    default = "user" if W.user_crontab_supported() else "file"
    self.source_mode = tk.StringVar(value=default)
    self.user_chip = _chip(self, chips, "My crontab", self.source_mode,
                           value="user", command=lambda: _sync_source(self))
    self.user_chip.pack(side="left", padx=(0, 6))
    _chip(self, chips, "Crontab file", self.source_mode, value="file",
          command=lambda: _sync_source(self)).pack(side="left")

    _label(self, b, "FILE", "field").grid(row=1, column=0, sticky="w",
                                          pady=(12, 4))
    self.file_var = tk.StringVar()
    self.file_entry = ttk.Entry(b, textvariable=self.file_var)
    self.file_entry.grid(row=2, column=0, sticky="ew")
    self.browse_btn = ttk.Button(b, text="Browse…",
                                 command=self._pick_file)
    self.browse_btn.grid(row=2, column=1, padx=(8, 0))
    # Long paths: keep the file name (the end of the path) in view.
    self.file_var.trace_add(
        "write", lambda *_: self.file_entry.after_idle(
            lambda: self.file_entry.xview_moveto(1.0)))
    self.source_note = _label(self, b, "", "muted", anchor="w",
                              justify="left")
    self.source_note.grid(row=3, column=0, columnspan=2, sticky="ew",
                          pady=(8, 0))
    _wrap_to_width(self.source_note, b)
    return card


def _window_card(self: "App", parent):
    card = _card(self, parent, "Time window", "Local time")
    b = card.body
    b.columnconfigure(0, weight=1)

    _label(self, b, "START", "field").grid(row=0, column=0, sticky="w",
                                           pady=(0, 4))
    self.start_var = tk.StringVar()
    start_row = _frame(self, b)
    start_row.grid(row=1, column=0, sticky="ew")
    start_row.columnconfigure(0, weight=1)
    ttk.Entry(start_row, textvariable=self.start_var).grid(
        row=0, column=0, sticky="ew")
    ttk.Button(start_row, text="Now", command=self._set_now).grid(
        row=0, column=1, padx=(8, 0))

    mode_row = _frame(self, b)
    mode_row.grid(row=2, column=0, sticky="w", pady=(12, 6))
    self.window_mode = tk.StringVar(value="span")
    _chip(self, mode_row, "Time span", self.window_mode, value="span",
          command=lambda: _sync_window_mode(self), height=26).pack(
        side="left", padx=(0, 6))
    _chip(self, mode_row, "End time", self.window_mode, value="end",
          command=lambda: _sync_window_mode(self), height=26).pack(
        side="left")

    self.span_var = tk.StringVar(value="24h")
    self.end_var = tk.StringVar()
    self.span_row = _frame(self, b)
    self.span_row.grid(row=3, column=0, sticky="ew")
    ttk.Entry(self.span_row, textvariable=self.span_var, width=8).pack(
        side="left")
    for preset in W.SPAN_PRESETS:
        _chip(self, self.span_row, preset, self.span_var, value=preset,
              height=26, min_width=40).pack(side="left", padx=(6, 0))
    self.end_row = _frame(self, b)
    self.end_row.grid(row=3, column=0, sticky="ew")
    self.end_row.columnconfigure(0, weight=1)
    ttk.Entry(self.end_row, textvariable=self.end_var).grid(
        row=0, column=0, sticky="ew")

    self.window_hint = _label(self, b, "", "muted", anchor="w")
    self.window_hint.grid(row=4, column=0, sticky="ew", pady=(8, 0))
    for var in (self.start_var, self.span_var, self.end_var,
                self.window_mode):
        var.trace_add("write", lambda *_: _update_window_hint(self))
    return card


def _export_card(self: "App", parent):
    card = _card(self, parent, "Export", "Rows currently shown")
    b = card.body
    b.columnconfigure(0, weight=1)
    grid = _frame(self, b)
    grid.grid(row=0, column=0, columnspan=2, sticky="w")
    self.format_var = tk.StringVar(value="csv")
    for i, (key, label) in enumerate(W.GUI_FORMATS):
        _chip(self, grid, label, self.format_var, value=key, height=28,
              min_width=86).grid(row=i // 3, column=i % 3, padx=(0, 6),
                                 pady=(0, 6), sticky="w")
    buttons = _frame(self, b)
    buttons.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
    self.export_btn = ttk.Button(buttons, text="Export…",
                                 command=self._on_export, state="disabled")
    self.export_btn.pack(side="left")
    self.open_folder_btn = ttk.Button(buttons, text="Open folder",
                                      command=self._open_last_export,
                                      state="disabled")
    self.open_folder_btn.pack(side="left", padx=(8, 0))
    self.export_note = _label(self, b, "Run a scan to enable export.",
                              "muted", anchor="w", justify="left")
    self.export_note.grid(row=2, column=0, columnspan=2, sticky="ew",
                          pady=(8, 0))
    _wrap_to_width(self.export_note, b)
    return card


def _action_bar(self: "App", main, row: int) -> None:
    if _modern(self):
        T = _theme()
        bar = tk.Frame(main, bg=T.BG)
        bar.grid(row=row, column=0, sticky="ew", padx=(16, 18),
                 pady=(12, 12))
        try:
            self.scan_btn = T.PrimaryButton(
                bar, text="Scan", command=self._on_scan,
                busy_text="Scanning…", width=150, height=40)
            self.scan_btn.grid(row=0, column=0, rowspan=2)
        except Exception:  # noqa: BLE001
            self.scan_btn = ttk.Button(bar, text="Scan",
                                       command=self._on_scan)
            self.scan_btn.grid(row=0, column=0, rowspan=2, padx=14)
        fonts = self._fonts
        self.summary_label = tk.Label(
            bar, text="Choose a crontab and a time window, then Scan.",
            bg=T.BG, fg=T.TEXT, font=fonts["body_bold"], anchor="w")
        self.window_label = tk.Label(bar, text="", bg=T.BG, fg=T.MUTED,
                                     font=fonts["small"], anchor="w")
    else:
        bar = ttk.Frame(main, padding=(0, 8))
        bar.grid(row=row, column=0, sticky="ew", padx=18)
        self.scan_btn = ttk.Button(bar, text="Scan", command=self._on_scan)
        self.scan_btn.grid(row=0, column=0, rowspan=2, padx=(0, 12))
        self.summary_label = ttk.Label(
            bar, text="Choose a crontab and a time window, then Scan.")
        self.window_label = ttk.Label(bar, text="", style="Muted.TLabel")
    bar.columnconfigure(1, weight=1)
    self.summary_label.grid(row=0, column=1, sticky="sew", padx=(8, 0))
    self.window_label.grid(row=1, column=1, sticky="new", padx=(8, 0))


def _results_card(self: "App", parent):
    card = _card(self, parent, "Scheduled jobs",
                 "Teal = runs in the first hour  ·  click a heading to sort")
    b = card.body
    b.columnconfigure(0, weight=1)
    b.rowconfigure(1, weight=1)

    filt = _frame(self, b)
    filt.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
    filt.columnconfigure(1, weight=1)
    _label(self, filt, "FILTER", "field").grid(row=0, column=0,
                                               padx=(0, 10))
    self.filter_var = tk.StringVar()
    self.filter_entry = ttk.Entry(filt, textvariable=self.filter_var)
    self.filter_entry.grid(row=0, column=1, sticky="ew")
    ttk.Button(filt, text="Clear", command=self._clear_filter).grid(
        row=0, column=2, padx=(8, 0))
    self.count_label = _label(self, filt, "", "muted")
    self.count_label.grid(row=0, column=3, padx=(12, 0))
    self.filter_var.trace_add("write", lambda *_: self._refresh_table())

    # Day filter: jobs that do (or do not) run on a chosen day.
    _label(self, filt, "DAY", "field").grid(row=1, column=0, padx=(0, 10),
                                            pady=(8, 0), sticky="w")
    day_row = _frame(self, filt)
    day_row.grid(row=1, column=1, columnspan=3, sticky="ew", pady=(8, 0))
    self.day_var = tk.StringVar(value=ANY_DAY)
    self.day_combo = ttk.Combobox(day_row, textvariable=self.day_var,
                                  values=[ANY_DAY], state="readonly",
                                  width=30)
    self.day_combo.pack(side="left")
    self.day_combo.bind("<<ComboboxSelected>>",
                        lambda e: self._refresh_table())
    self.day_mode = tk.StringVar(value=W.DAY_RUNS)
    _chip(self, day_row, "Runs that day", self.day_mode, value=W.DAY_RUNS,
          command=self._refresh_table, height=26).pack(
        side="left", padx=(10, 6))
    _chip(self, day_row, "Doesn't run that day", self.day_mode,
          value=W.DAY_IDLE, command=self._refresh_table, height=26).pack(
        side="left")
    self._day_choices = {}

    wrap = _frame(self, b, bg=_theme().FIELD if _modern(self) else None)
    wrap.grid(row=1, column=0, sticky="nsew")
    wrap.columnconfigure(0, weight=1)
    wrap.rowconfigure(0, weight=1)
    cols = [c[0] for c in COLUMNS]
    self.tree = ttk.Treeview(wrap, columns=cols, show="headings",
                             selectmode="browse", height=8)
    for col, heading, width, stretch, anchor in COLUMNS:
        self.tree.heading(col, text=heading, anchor=anchor,
                          command=lambda c=col: self._sort_by(c))
        self.tree.column(col, width=width, minwidth=40, stretch=stretch,
                         anchor=anchor)
    self.tree.grid(row=0, column=0, sticky="nsew")
    vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
    vsb.grid(row=0, column=1, sticky="ns")
    hsb = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
    hsb.grid(row=1, column=0, sticky="ew")
    self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    if _modern(self):
        T = _theme()
        self.tree.tag_configure("odd", background=T.ROW_ALT)
        self.tree.tag_configure("even", background=T.FIELD)
        self.tree.tag_configure("soon", foreground=T.ACCENT_TEXT)
    self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_details())
    self.tree.bind("<Button-3>", self._tree_menu)
    self.tree.bind("<Button-2>", self._tree_menu)

    self.empty_label = _label(
        self, wrap, "No scan yet. Press Scan to list the jobs that run "
        "in your time window.", "muted",
        bg=_theme().FIELD if _modern(self) else None)
    self.empty_label.place(relx=0.5, rely=0.45, anchor="center")
    return card


def _details_card(self: "App", parent):
    card = _card(self, parent, "Job details", "Selected row")
    b = card.body
    b.columnconfigure(0, weight=1)
    b.rowconfigure(6, weight=1)
    self.detail_desc = _label(self, b, "Select a job to see its upcoming "
                              "runs.", "title", anchor="w", justify="left")
    self.detail_desc.grid(row=0, column=0, sticky="ew")
    _wrap_to_width(self.detail_desc, b)
    self.detail_schedule = _label(self, b, "", "mono", anchor="w",
                                  fg=_theme().ACCENT_TEXT if _modern(self)
                                  else None)
    self.detail_schedule.grid(row=1, column=0, sticky="ew", pady=(2, 8))

    cmd_head = _frame(self, b)
    cmd_head.grid(row=2, column=0, sticky="ew")
    _label(self, cmd_head, "COMMAND", "field").pack(side="left")
    self.copy_btn = ttk.Button(cmd_head, text="Copy",
                               command=self._copy_command,
                               state="disabled")
    self.copy_btn.pack(side="right")
    self.detail_cmd = _label(self, b, "–", "mono", anchor="w",
                             justify="left")
    self.detail_cmd.grid(row=3, column=0, sticky="ew", pady=(2, 8))
    _wrap_to_width(self.detail_cmd, b)
    self.detail_meta = _label(self, b, "", "muted", anchor="w",
                              justify="left")
    self.detail_meta.grid(row=4, column=0, sticky="ew")
    _wrap_to_width(self.detail_meta, b)

    _label(self, b, "NEXT RUNS IN WINDOW", "field").grid(
        row=5, column=0, sticky="w", pady=(10, 4))

    if _modern(self):
        T = _theme()
        self.runs_text = tk.Text(
            b, height=5, wrap="none", state="disabled", bg=T.LOG_BG,
            fg=T.TEXT_DIM, font=self._fonts["mono"], bd=0, relief="flat",
            highlightthickness=0, padx=10, pady=8,
            selectbackground=T.SELECT_TEXT_BG)
        self.runs_text.tag_configure("when", foreground=T.TEXT)
        self.runs_text.tag_configure("rel", foreground=T.ACCENT_TEXT)
        self.runs_text.tag_configure("more", foreground=T.MUTED)
    else:
        self.runs_text = tk.Text(b, height=5, wrap="none", state="disabled")
    self.runs_text.grid(row=6, column=0, sticky="nsew")
    return card


def _log_card(self: "App", main):
    card = _card(self, main, "Activity", "Log")
    b = card.body
    b.columnconfigure(0, weight=1)
    b.rowconfigure(0, weight=1)
    if _modern(self):
        T = _theme()
        wrap = tk.Frame(b, bg=T.LOG_BG)
        self.log_text = tk.Text(
            wrap, height=4, wrap="word", state="disabled", bg=T.LOG_BG,
            fg=T.TEXT_DIM, font=self._fonts["small"], bd=0, relief="flat",
            highlightthickness=0, padx=10, pady=8,
            selectbackground=T.SELECT_TEXT_BG, selectforeground=T.TEXT)
        self.log_text.tag_configure("error", foreground=T.ERROR)
        self.log_text.tag_configure("warn", foreground=T.WARN)
        self.log_text.tag_configure("ok", foreground=T.SUCCESS)
        self.log_text.tag_configure("accent", foreground=T.INFO)
        self.log_text.tag_configure("time", foreground=T.MUTED)
    else:
        wrap = ttk.Frame(b)
        self.log_text = tk.Text(wrap, height=4, wrap="word",
                                state="disabled")
    wrap.grid(row=0, column=0, sticky="nsew")
    wrap.columnconfigure(0, weight=1)
    wrap.rowconfigure(0, weight=1)
    self.log_text.grid(row=0, column=0, sticky="nsew")
    sb = ttk.Scrollbar(wrap, command=self.log_text.yview)
    sb.grid(row=0, column=1, sticky="ns")
    self.log_text.configure(yscrollcommand=sb.set)
    return card


def _wrap_to_width(label, container, margin: int = 8) -> None:
    """Make a label wrap at its container's width as the window resizes."""
    def _resize(event):
        try:
            label.configure(wraplength=max(event.width - margin, 80))
        except tk.TclError:
            pass
    container.bind("<Configure>", _resize, add="+")


# --------------------------------------------------------------------------- #
# Menus and shortcuts
# --------------------------------------------------------------------------- #
def build_menus(self: "App") -> None:
    menubar = tk.Menu(self.root)
    self.root.configure(menu=menubar)

    file_menu = tk.Menu(menubar, tearoff=False)
    menubar.add_cascade(label="File", menu=file_menu)
    file_menu.add_command(label="Open Crontab File…",
                          command=self._pick_file, accelerator=_accel("O"))
    file_menu.add_command(
        label="Use My Crontab", command=self._use_user_crontab,
        state="normal" if W.user_crontab_supported() else "disabled")
    file_menu.add_separator()
    file_menu.add_command(label="Export…", command=self._on_export,
                          accelerator=_accel("E"))
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=self.root.quit)

    view_menu = tk.Menu(menubar, tearoff=False)
    menubar.add_cascade(label="View", menu=view_menu)
    view_menu.add_command(label="Scan / Refresh", command=self._on_scan,
                          accelerator="F5")
    view_menu.add_command(label="Filter", command=self._focus_filter,
                          accelerator=_accel("F"))
    view_menu.add_command(label="Clear Filter", command=self._clear_filter,
                          accelerator="Esc")

    help_menu = tk.Menu(menubar, tearoff=False)
    menubar.add_cascade(label="Help", menu=help_menu)
    help_menu.add_command(label="Time Formats", command=_show_time_help)
    help_menu.add_command(label="Supported Formats",
                          command=_show_supported_formats)
    help_menu.add_command(label="Keyboard Shortcuts",
                          command=_show_shortcuts)

    about_menu = tk.Menu(menubar, tearoff=False)
    menubar.add_cascade(label="About", menu=about_menu)
    about_menu.add_command(label=f"About {APP_NAME}",
                           command=lambda: show_about(self.root))


def _bind_shortcuts(self: "App") -> None:
    mod = _shortcut_mod()

    def _guard(func):
        def handler(_event=None):
            try:
                func()
            except Exception as exc:  # noqa: BLE001
                self._log(f"ERROR: {exc}")
            return "break"
        return handler

    def _scan():
        if not self._busy:
            self._on_scan()

    try:
        self.root.bind(f"<{mod}-o>", _guard(self._pick_file))
        self.root.bind(f"<{mod}-e>", _guard(self._on_export))
        self.root.bind(f"<{mod}-f>", _guard(self._focus_filter))
        self.root.bind(f"<{mod}-Return>", _guard(_scan))
        self.root.bind("<F5>", _guard(_scan))
        self.root.bind("<Escape>", _guard(self._clear_filter))
    except Exception:  # noqa: BLE001
        pass


def _show_time_help() -> None:
    messagebox.showinfo(
        "Time Formats",
        "Start / End time (local time):\n"
        "  YYYY-MM-DD           e.g. 2026-01-05\n"
        "  YYYY-MM-DD HH:MM     e.g. 2026-01-05 14:30\n"
        "  YYYY-MM-DDTHH:MM     e.g. 2026-01-05T14:30\n"
        "  Leave Start blank to use the current time.\n\n"
        "Time span: days (d), hours (h) and minutes (m)\n"
        "  e.g. 30m, 6h, 1d, 7d, 1h30m\n\n"
        "A job is listed when it runs at least once inside the window. "
        "@reboot jobs have no time schedule, so they are never listed.")


def _show_supported_formats() -> None:
    names = ", ".join(label for _key, label in W.GUI_FORMATS)
    messagebox.showinfo(
        "Supported Formats",
        f"Export: {names}\n\n"
        "Input: user crontabs and system crontabs with a username column "
        "(/etc/crontab, /etc/cron.d/*). @yearly, @monthly, @weekly, @daily, "
        "@hourly and @reboot are understood.")


def _show_shortcuts() -> None:
    messagebox.showinfo(
        "Keyboard Shortcuts",
        f"{_accel('Enter')} or F5   Scan\n"
        f"{_accel('O')}            Open crontab file\n"
        f"{_accel('E')}            Export\n"
        f"{_accel('F')}            Filter\n"
        "Esc               Clear filter")


def show_about(root) -> tk.Toplevel:
    """The About dialog (returned so callers such as tests can close it)."""
    import webbrowser

    try:
        T = _theme()
        fonts = T.fonts_for(root)
        bg, text_c, dim, muted = T.SURFACE, T.TEXT, T.TEXT_DIM, T.MUTED
        link_c, accent, log_bg = T.INFO, T.ACCENT_TEXT, T.LOG_BG
    except Exception:  # noqa: BLE001
        T = None
        fonts = {"family": "TkDefaultFont",
                 "display": ("TkDefaultFont", 18, "bold"),
                 "body": ("TkDefaultFont", 10),
                 "small": ("TkDefaultFont", 9),
                 "small_bold": ("TkDefaultFont", 9, "bold")}
        bg, text_c, dim, muted = "#f0f0f0", "#000000", "#202020", "#606060"
        link_c, accent, log_bg = "#0050c0", "#007060", "#ffffff"

    dlg = tk.Toplevel(root)
    dlg.title(f"About {APP_NAME}")
    dlg.resizable(False, False)
    dlg.transient(root)
    dlg.configure(bg=bg)

    def _lbl(parent, text, fg=dim, font=None, **kw):
        return tk.Label(parent, text=text, bg=bg, fg=fg,
                        font=font or fonts["body"], **kw)

    def _link(parent, text: str, url: str):
        lbl = tk.Label(parent, text=text, fg=link_c, bg=bg, cursor="hand2",
                       font=(fonts["family"], 10, "underline"))
        lbl.bind("<Button-1>", lambda e: webbrowser.open(url))
        return lbl

    px = 28
    icon_path = _asset_path("cron_scanner_icon_256.png")
    if icon_path.exists():
        try:
            dlg.image = _icon_image(dlg, icon_path, 84)
            tk.Label(dlg, image=dlg.image, bg=bg).pack(padx=px,
                                                       pady=(22, 8))
        except Exception:  # noqa: BLE001
            pass
    _lbl(dlg, f"{APP_NAME} v{app_version() or 'dev'}", fg=text_c,
         font=fonts["display"]).pack(padx=px, pady=(4, 2))
    _lbl(dlg, TAGLINE.capitalize(), fg=muted,
         font=fonts["small"]).pack(padx=px, pady=(0, 12))
    for line in (
            "Scan crontab entries within a time range and export them",
            "to CSV, JSON, XLSX, Text, Markdown or PDF.",
            "Read-only: it never changes your crontab."):
        _lbl(dlg, line).pack(padx=px, pady=2)
    _lbl(dlg, "MIT License", fg=muted, font=fonts["small"]).pack(
        padx=px, pady=(12, 4))

    cr = tk.Frame(dlg, bg=bg)
    cr.pack(padx=px, pady=(4, 6))
    _lbl(cr, f"Copyright (c) {datetime.now().year} ").pack(side="left")
    _link(cr, "CodeMonkey Innovations",
          "https://codemonkeyinnovations.com").pack(side="left")
    by = tk.Frame(dlg, bg=bg)
    by.pack(padx=px, pady=(0, 12))
    _lbl(by, "Created by ").pack(side="left")
    _link(by, "Tracey Russell",
          "https://traceyrussell.codemonkeyinnovations.com").pack(
        side="left")
    _link(dlg, "github.com/truss44/cron-scanner",
          "https://github.com/truss44/cron-scanner").pack(pady=(0, 12))

    _lbl(dlg, "Third-party libraries:", fg=text_c,
         font=fonts["small_bold"]).pack(padx=px, pady=4, anchor="w")
    libs = [
        ("croniter", "MIT", "Next-run calculation"),
        ("cron-descriptor", "MIT", "Human-readable schedules"),
        ("pandas", "BSD 3-Clause", "XLSX export"),
        ("openpyxl", "MIT", "XLSX writer"),
        ("reportlab", "BSD 3-Clause", "PDF export"),
        ("Pillow", "MIT-CMU", "GUI rendering (reportlab dependency)"),
        ("python-dateutil", "Apache 2.0 / BSD", "Date handling"),
        ("Tcl/Tk (tkinter)", "Tcl/Tk License", "Desktop GUI toolkit"),
        ("Radix Colors", "MIT", "Colour palette (values only)"),
    ]
    lib_frame = tk.Frame(dlg, bg=log_bg)
    lib_frame.pack(padx=px, pady=(0, 14), fill="x")
    lib_text = tk.Text(lib_frame, width=52, height=7, wrap="word",
                       relief="flat", borderwidth=0, font=fonts["small"],
                       bg=log_bg, fg=dim, padx=12, pady=8,
                       highlightthickness=0)
    lib_text.tag_configure("name", foreground=text_c,
                           font=fonts["small_bold"])
    lib_text.tag_configure("lic", foreground=accent)
    scroll = ttk.Scrollbar(lib_frame, command=lib_text.yview)
    lib_text.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    lib_text.pack(side="left", fill="both", expand=True)
    for name, lic, desc in libs:
        lib_text.insert("end", name, "name", f" ({lic})", "lic",
                        f"\n    {desc}\n")
    lib_text.configure(state="disabled")
    ttk.Button(dlg, text="Close", command=dlg.destroy, width=10).pack(
        pady=(0, 22))
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
    return dlg


# --------------------------------------------------------------------------- #
# State sync
# --------------------------------------------------------------------------- #
def _sync_source(self: "App") -> None:
    mode = self.source_mode.get()
    if mode == "user" and not W.user_crontab_supported():
        self.source_mode.set("file")
        mode = "file"
    state = "normal" if mode == "file" else "disabled"
    self.file_entry.configure(state=state)
    self.browse_btn.configure(state=state)
    if mode == "user":
        note = "Reads the current user's crontab with \"crontab -l\"."
    elif W.user_crontab_supported():
        note = ("Any crontab file, including /etc/crontab and "
                "/etc/cron.d/* (with a user column).")
    else:
        note = ("Windows has no \"crontab -l\", so choose a crontab-style "
                "file.")
    self.source_note.configure(text=note)


def _sync_window_mode(self: "App") -> None:
    if self.window_mode.get() == "end":
        self.span_row.grid_remove()
        self.end_row.grid()
        if not self.end_var.get().strip():
            try:
                _start, end = W.resolve_window(self.start_var.get(), "span",
                                               self.span_var.get() or "24h")
                self.end_var.set(f"{end:%Y-%m-%d %H:%M}")
            except W.ScanError:
                pass
    else:
        self.end_row.grid_remove()
        self.span_row.grid()
    _update_window_hint(self)


def _update_window_hint(self: "App") -> None:
    label = getattr(self, "window_hint", None)
    if label is None:
        return
    try:
        start, end = W.resolve_window(
            self.start_var.get(), self.window_mode.get(),
            self.span_var.get(), self.end_var.get())
        if self.start_var.get().strip():
            text = W.format_window(start, end)
        else:
            text = (f"Now until {end:%Y-%m-%d %H:%M} "
                    f"({W.format_duration(end - start)})")
        color = "ok"
    except W.ScanError as exc:
        text, color = str(exc), "error"
    if _modern(self):
        T = _theme()
        label.configure(text=text, fg=T.MUTED if color == "ok" else T.WARN)
    else:
        label.configure(text=text)


# --------------------------------------------------------------------------- #
# Table + details rendering
# --------------------------------------------------------------------------- #
def cell_value(entry: Dict[str, Any], column: str) -> str:
    value = entry.get(column, "")
    if column == "next_run" and value:
        try:
            return f"{datetime.fromisoformat(value):%Y-%m-%d %H:%M}"
        except ValueError:
            return str(value)
    if column == "_runs":
        return W.format_run_count(int(value or 0))
    return str(value)


def set_day_choices(self: "App", start, end) -> None:
    """Offer each day of the scanned window in the Day picker."""
    self._day_choices = {
        W.day_label(day, start): day.isoformat()
        for day in W.window_days(start, end)}
    self.day_combo.configure(values=[ANY_DAY] + list(self._day_choices))
    if self.day_var.get() not in self._day_choices:
        self.day_var.set(ANY_DAY)


def selected_day(self: "App"):
    """ISO date picked in the Day filter, or None for "Any day"."""
    return self._day_choices.get(self.day_var.get())


def fill_table(self: "App", rows: List[Dict[str, Any]]) -> None:
    tree = self.tree
    tree.delete(*tree.get_children())
    self._row_map = {}
    soon_limit = None
    if self._result is not None:
        from datetime import timedelta
        soon_limit = self._result["start"] + timedelta(hours=1)
    for i, entry in enumerate(rows):
        tags = ["odd" if i % 2 else "even"]
        try:
            if soon_limit and datetime.fromisoformat(
                    entry["next_run"]) <= soon_limit:
                tags.append("soon")
        except (KeyError, ValueError):
            pass
        iid = tree.insert("", "end",
                          values=[cell_value(entry, c[0]) for c in COLUMNS],
                          tags=tags)
        self._row_map[iid] = entry
    for col, heading, *_ in COLUMNS:
        arrow = ""
        if col == self._sort_col:
            arrow = "  ▼" if self._sort_reverse else "  ▲"
        tree.heading(col, text=heading + arrow)


def show_details(self: "App", entry) -> None:
    if entry is None:
        self.detail_desc.configure(
            text="Select a job to see its upcoming runs.")
        self.detail_schedule.configure(text="")
        self.detail_cmd.configure(text="–")
        self.detail_meta.configure(text="")
        self.copy_btn.configure(state="disabled")
        _set_runs(self, [])
        return
    self.detail_desc.configure(text=entry.get("description", ""))
    self.detail_schedule.configure(text=entry.get("schedule", ""))
    self.detail_cmd.configure(text=entry.get("command", ""))
    self.detail_meta.configure(
        text=f"User {entry.get('user') or '–'}  ·  line "
             f"{entry.get('line_number')}  ·  "
             f"{_runs_phrase(int(entry.get('_runs') or 0))} in window")
    self.copy_btn.configure(state="normal")
    result = self._result
    runs = W.upcoming_runs(entry["schedule"], result["start"],
                           result["end"], limit=10) if result else []
    _set_runs(self, runs, total=int(entry.get("_runs") or 0),
              ref=result["start"] if result else None)


def _runs_phrase(count: int) -> str:
    return f"{W.format_run_count(count)} run{'' if count == 1 else 's'}"


def _set_runs(self: "App", runs, total: int = 0, ref=None) -> None:
    text = self.runs_text
    text.configure(state="normal")
    text.delete("1.0", "end")
    for when in runs:
        text.insert("end", f"{when:%a %Y-%m-%d %H:%M}", "when")
        if ref is not None:
            text.insert("end", f"   {W.relative_to(when, ref)}", "rel")
        text.insert("end", "\n")
    if total > len(runs):
        more = W.format_run_count(total)
        text.insert("end", f"… {more} runs in total", "more")
    text.configure(state="disabled")


# --------------------------------------------------------------------------- #
# Log + status
# --------------------------------------------------------------------------- #
def _line_tag(line: str):
    stripped = line.strip()
    if stripped.startswith(("ERROR", "Error")):
        return "error"
    if stripped.startswith(("WARNING", "No jobs")):
        return "warn"
    if stripped.startswith(("Found", "Exported", "Done")):
        return "ok"
    if stripped.startswith(("Scanning", "Reading")):
        return "accent"
    return None


def log(self: "App", text: str) -> None:
    widget = self.log_text
    widget.configure(state="normal")
    stamp = f"{datetime.now():%H:%M:%S}  "
    for line in text.split("\n"):
        widget.insert("end", stamp, ("time",))
        tag = _line_tag(line)
        widget.insert("end", line + "\n", (tag,) if tag else ())
        stamp = " " * len(stamp)
    widget.see("end")
    widget.configure(state="disabled")


def set_status(self: "App", kind: str, text: str) -> None:
    pill = getattr(self, "status_pill", None)
    if pill is None:
        return
    try:
        pill.set(kind, text)
    except Exception:  # noqa: BLE001
        pass
