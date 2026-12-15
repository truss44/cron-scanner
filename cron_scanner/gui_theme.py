#!/usr/bin/env python3
"""Visual theme and custom-drawn widgets for the Cron Scanner desktop GUI.

Everything here is presentation-only: palette, fonts, ttk styles and a few
small Canvas/Label based widgets (rounded cards, a solid primary button,
toggle chips and a status pill). The building blocks come from the Vexel GUI;
the look is deliberately plain: flat, solid fills, no gradients or glows.

Colours come from Radix Colors (https://www.radix-ui.com/colors, MIT), an
open-source palette designed for accessible dark UIs: the ``slateDark``
neutral scale with a ``tealDark`` accent and Radix's amber/green/red/blue
scales for status. Text pairs were checked against WCAG AA (4.5:1).

Design rules:

* Pure Tkinter + Pillow (Pillow already ships with reportlab).
* Every custom widget keeps the small API contract the app relies on
  (e.g. ``configure(state=...)`` on the Scan button).
* Drawing callbacks never raise: a failure in a redraw must never surface as
  an error dialog, so they are wrapped with :func:`_safe`.
"""
from __future__ import annotations

import functools
import math
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# --------------------------------------------------------------------------- #
# Palette - Radix Colors (slateDark neutrals, tealDark accent)
# --------------------------------------------------------------------------- #
# Neutrals: slate 1-12
BG = "#111113"           # slate1  app background
HEADER_BG = "#18191b"    # slate2  header bar
SURFACE = "#18191b"      # slate2  cards
SURFACE_HI = "#212225"   # slate3  buttons, chips (rest)
HOVER = "#272a2d"        # slate4  hover
PRESSED = "#2e3135"      # slate5  pressed
FIELD = "#111113"        # slate1  inputs, table, log (inset)
BORDER = "#363a3f"       # slate6  subtle borders
BORDER_HI = "#43484e"    # slate7  hover borders
TEXT = "#edeef0"         # slate12 high-contrast text   (15.2:1 on cards)
TEXT_DIM = "#b0b4ba"     # slate11 low-contrast text    (8.5:1)
MUTED = "#8b8f98"        # between slate10/11, hints    (5.4:1, AA)

# Accent: teal (matches the logo)
ACCENT = "#12a594"       # teal9  solid fill (Scan button)
ACCENT_HOVER = "#0eb39e"  # teal10
ACCENT_PRESSED = "#207e73"  # teal8
ACCENT_TEXT = "#0bd8b6"  # teal11 accent text (9.6:1)
ACCENT_SUBTLE = "#0d2d2a"  # teal3 selected chip
ACCENT_SUBTLE_HI = "#023b37"  # teal4
ACCENT_BORDER = "#1c6961"  # teal7
FOCUS = "#207e73"        # teal8  focus rings
ON_ACCENT = "#111113"    # text on teal9 (6.1:1; white would be 3.1:1)
SELECT = "#023b37"       # teal4  selected table row (10.8:1 with TEXT)
SELECT_TEXT_BG = "#145750"  # teal6 text selection

# Status (step 11 of each Radix scale = readable text on dark)
INFO = "#70b8ff"         # blue11
SUCCESS = "#3dd68c"      # green11
WARN = "#ffca16"         # amber11
ERROR = "#ff9592"        # red11
AMBER = "#ffc53d"        # amber9 (logo hub, tagline)

LOG_BG = FIELD
ROW_ALT = "#18191b"      # slate2 zebra stripe

STATUS_COLORS = {
    "ready": ACCENT_TEXT,
    "busy": INFO,
    "success": SUCCESS,
    "error": ERROR,
}

_UI_FAMILIES = (
    "Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "SF Pro Display",
    ".AppleSystemUIFont", "Helvetica Neue", "Inter", "Cantarell", "Ubuntu",
    "Noto Sans", "DejaVu Sans",
)
_DISPLAY_FAMILIES = (
    "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI",
    "SF Pro Display", "Helvetica Neue", "Inter Display", "Inter",
    "Cantarell", "Ubuntu", "Noto Sans", "DejaVu Sans",
)
_MONO_FAMILIES = (
    "Cascadia Code", "Cascadia Mono", "JetBrains Mono", "SF Mono", "Menlo",
    "Consolas", "Fira Code", "Ubuntu Mono", "DejaVu Sans Mono",
    "Liberation Mono",
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _safe(func):
    """Swallow exceptions from purely visual callbacks."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception:  # noqa: BLE001 - visuals must never break the app
            return None

    return wrapper


def _rgb(color: str) -> tuple:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c))) for c in rgb)


def lerp_color(a: str, b: str, t: float) -> str:
    """Linear blend between two ``#rrggbb`` colours."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(ra[i] + (rb[i] - ra[i]) * t for i in range(3))


def ui_scale(widget) -> float:
    """Pixel scale factor for HiDPI displays (never below 1.0)."""
    try:
        return max(1.0, float(widget.winfo_fpixels("1i")) / 96.0)
    except Exception:  # noqa: BLE001
        return 1.0


def _first_family(available, candidates, fallback: str) -> str:
    lowered = {f.lower(): f for f in available}
    for name in candidates:
        if name.lower() in lowered:
            return lowered[name.lower()]
    return fallback


def pick_fonts(root) -> dict:
    """Choose the nicest installed fonts and return named font tuples."""
    try:
        available = set(tkfont.families(root))
    except Exception:  # noqa: BLE001
        available = set()
    try:
        default = tkfont.nametofont("TkDefaultFont").actual("family")
    except Exception:  # noqa: BLE001
        default = "TkDefaultFont"
    try:
        fixed = tkfont.nametofont("TkFixedFont").actual("family")
    except Exception:  # noqa: BLE001
        fixed = "TkFixedFont"
    ui = _first_family(available, _UI_FAMILIES, default)
    display = _first_family(available, _DISPLAY_FAMILIES, ui)
    mono = _first_family(available, _MONO_FAMILIES, fixed)
    return {
        "family": ui,
        "mono_family": mono,
        "display": (display, 20, "bold"),
        "title": (ui, 11, "bold"),
        "body": (ui, 10),
        "body_bold": (ui, 10, "bold"),
        "small": (ui, 9),
        "small_bold": (ui, 9, "bold"),
        "tiny": (ui, 8),
        "button": (ui, 11, "bold"),
        "mono": (mono, 10),
        "mono_bold": (mono, 10, "bold"),
    }


def fonts_for(widget) -> dict:
    """Return the font map stored on the root by :func:`apply_theme`."""
    try:
        root = widget.winfo_toplevel()
        root = getattr(root, "_root", lambda: root)()
        fonts = getattr(root, "_cs_fonts", None)
        if fonts:
            return fonts
        fonts = pick_fonts(root)
        root._cs_fonts = fonts
        return fonts
    except Exception:  # noqa: BLE001
        return pick_fonts(widget)


# --------------------------------------------------------------------------- #
# ttk styling
# --------------------------------------------------------------------------- #
def apply_theme(root) -> dict:
    """Configure ttk styles + option database for the dark theme."""
    fonts = pick_fonts(root)
    style = ttk.Style(root)
    if style.theme_use() != "clam":
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

    root.configure(bg=BG)
    body, small = fonts["body"], fonts["small"]

    style.configure(".", background=SURFACE, foreground=TEXT, font=body,
                    bordercolor=BORDER, darkcolor=SURFACE,
                    lightcolor=SURFACE, troughcolor=FIELD,
                    focuscolor=FOCUS, selectbackground=SELECT_TEXT_BG,
                    selectforeground=TEXT, insertcolor=TEXT,
                    fieldbackground=FIELD)
    style.map(".", foreground=[("disabled", MUTED)])

    style.configure("TFrame", background=SURFACE)
    style.configure("Page.TFrame", background=BG)
    style.configure("TLabel", background=SURFACE, foreground=TEXT,
                    font=body)
    style.configure("Muted.TLabel", foreground=MUTED, font=small)
    style.configure("Field.TLabel", foreground=TEXT_DIM,
                    font=fonts["small_bold"])
    style.configure("Page.TLabel", background=BG, foreground=MUTED,
                    font=small)

    # Entries / spinboxes / combobox share a "field" look.
    field_common = dict(fieldbackground=FIELD, foreground=TEXT,
                        background=SURFACE_HI, bordercolor=BORDER,
                        lightcolor=FIELD, darkcolor=FIELD,
                        insertcolor=TEXT, arrowcolor=TEXT_DIM,
                        selectbackground=SELECT_TEXT_BG,
                        selectforeground=TEXT)
    field_map = dict(
        bordercolor=[("focus", FOCUS), ("hover", BORDER_HI)],
        lightcolor=[("focus", FOCUS)],
        fieldbackground=[("disabled", SURFACE), ("readonly", FIELD)],
        foreground=[("disabled", MUTED)],
        arrowcolor=[("disabled", MUTED), ("hover", TEXT)],
        background=[("active", HOVER), ("pressed", PRESSED)],
    )
    style.configure("TEntry", padding=(8, 6), **field_common)
    style.map("TEntry", **field_map)
    style.configure("TSpinbox", padding=(8, 4), arrowsize=12, **field_common)
    style.map("TSpinbox", **field_map)
    style.configure("TCombobox", padding=(8, 4), arrowsize=12,
                    **field_common)
    style.map("TCombobox", selectbackground=[("readonly", FIELD)],
              selectforeground=[("readonly", TEXT)], **field_map)
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", SELECT)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)
    root.option_add("*TCombobox*Listbox.font", body)

    # Secondary ("ghost") buttons.
    style.configure("TButton", background=SURFACE_HI, foreground=TEXT,
                    bordercolor=BORDER_HI, lightcolor=SURFACE_HI,
                    darkcolor=SURFACE_HI, focuscolor=SURFACE_HI,
                    padding=(14, 6), relief="flat", font=fonts["body_bold"],
                    width=0)
    style.map("TButton",
              background=[("disabled", SURFACE), ("pressed", PRESSED),
                          ("active", HOVER)],
              lightcolor=[("pressed", PRESSED), ("active", HOVER)],
              darkcolor=[("pressed", PRESSED), ("active", HOVER)],
              bordercolor=[("focus", FOCUS), ("active", BORDER_HI)],
              foreground=[("disabled", MUTED)])

    # Check / radio buttons.
    for name in ("TCheckbutton", "TRadiobutton"):
        style.configure(name, background=SURFACE, foreground=TEXT_DIM,
                        indicatorbackground=FIELD,
                        indicatorforeground=ON_ACCENT,
                        upperbordercolor=BORDER_HI,
                        lowerbordercolor=BORDER_HI, indicatormargin=(0, 0, 8, 0),
                        focuscolor=SURFACE, font=body, padding=(0, 2))
        style.map(name,
                  background=[("active", SURFACE)],
                  foreground=[("disabled", MUTED), ("active", TEXT),
                              ("selected", TEXT)],
                  indicatorbackground=[("selected", ACCENT),
                                       ("active", SURFACE_HI)],
                  upperbordercolor=[("selected", ACCENT),
                                    ("active", BORDER_HI)],
                  lowerbordercolor=[("selected", ACCENT),
                                    ("active", BORDER_HI)])

    # Scrollbars.
    for orient in ("Vertical", "Horizontal"):
        style.configure(f"{orient}.TScrollbar", background=SURFACE_HI,
                        troughcolor=LOG_BG, bordercolor=LOG_BG,
                        lightcolor=SURFACE_HI, darkcolor=SURFACE_HI,
                        arrowcolor=MUTED, gripcount=0, arrowsize=12)
        style.map(f"{orient}.TScrollbar",
                  background=[("pressed", BORDER_HI), ("active", BORDER)],
                  lightcolor=[("pressed", BORDER_HI), ("active", BORDER)],
                  darkcolor=[("pressed", BORDER_HI), ("active", BORDER)],
                  arrowcolor=[("active", TEXT)])

    # Results table.
    row_h = int(fonts_row_height(root, body))
    style.configure("Treeview", background=FIELD, fieldbackground=FIELD,
                    foreground=TEXT_DIM, bordercolor=BORDER,
                    lightcolor=FIELD, darkcolor=FIELD, rowheight=row_h,
                    font=body, borderwidth=0, relief="flat")
    style.map("Treeview",
              background=[("selected", SELECT)],
              foreground=[("selected", TEXT)])
    style.configure("Treeview.Heading", background=SURFACE_HI,
                    foreground=TEXT, font=fonts["small_bold"],
                    bordercolor=BORDER, lightcolor=SURFACE_HI,
                    darkcolor=SURFACE_HI, relief="flat", padding=(8, 6))
    style.map("Treeview.Heading",
              background=[("active", HOVER), ("pressed", PRESSED)],
              lightcolor=[("active", HOVER)],
              darkcolor=[("active", HOVER)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    # Fallbacks used only if the custom canvas widgets cannot be built.
    style.configure("Horizontal.TScale", background=ACCENT,
                    troughcolor=FIELD, bordercolor=BORDER,
                    lightcolor=ACCENT, darkcolor=ACCENT)
    style.configure("Cron.Horizontal.TProgressbar", background=ACCENT,
                    troughcolor=FIELD, bordercolor=BORDER,
                    lightcolor=ACCENT, darkcolor=ACCENT, thickness=10)

    # Classic Tk menus (Linux/macOS; the Windows menubar stays native).
    for key, value in (("background", SURFACE), ("foreground", TEXT),
                       ("activeBackground", HOVER),
                       ("activeForeground", TEXT),
                       ("selectColor", ACCENT), ("relief", "flat"),
                       ("activeBorderWidth", 0), ("borderWidth", 0),
                       ("disabledForeground", MUTED)):
        root.option_add(f"*Menu.{key}", value)
    # Only mark the root as themed once everything above succeeded; the
    # GUI uses this flag to decide between the modern and classic layouts.
    root._cs_fonts = fonts
    return fonts


def fonts_row_height(root, font) -> float:
    """A comfortable Treeview row height for ``font`` (HiDPI aware)."""
    try:
        return tkfont.Font(root=root, font=font).metrics("linespace") * 1.9
    except Exception:  # noqa: BLE001
        return 26 * ui_scale(root)


def center_window(root, width: int, height: int) -> None:
    """Give the window a comfortable initial size, centred on screen."""
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    width = max(min(width, sw - 80), 200)
    height = max(min(height, sh - 90), 200)
    x = max((sw - width) // 2, 0)
    y = max((sh - height) // 3, 0)
    root.geometry(f"{width}x{height}+{x}+{y}")


# --------------------------------------------------------------------------- #
# Pillow rendering (anti-aliased shapes)
# --------------------------------------------------------------------------- #
_SS = 3  # super-sampling factor for smooth edges


def render_rounded(width, height, radius, fill=None, bg=BG, outline=None,
                   outline_width=1, alpha=False):
    """Render an anti-aliased rounded rectangle as a PIL image.

    With ``alpha=True`` the result is RGBA on a transparent background
    instead of being composited onto ``bg``.
    """
    from PIL import Image, ImageDraw

    width, height = max(int(width), 2), max(int(height), 2)
    w, h = width * _SS, height * _SS
    r = max(0, min(int(radius * _SS), min(w, h) // 2))
    if alpha:
        base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    else:
        base = Image.new("RGB", (w, h), _rgb(bg))

    def _layer(color):
        img = Image.new("RGB", (w, h), _rgb(color))
        return img.convert("RGBA") if alpha else img

    outer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(outer).rounded_rectangle((0, 0, w - 1, h - 1), radius=r,
                                            fill=255)
    if outline:
        base.paste(_layer(outline), (0, 0), outer)
        inset = int(outline_width * _SS)
        inner = Image.new("L", (w, h), 0)
        ImageDraw.Draw(inner).rounded_rectangle(
            (inset, inset, w - 1 - inset, h - 1 - inset),
            radius=max(r - inset, 0), fill=255)
        mask = inner
    else:
        mask = outer
    if fill:
        base.paste(_layer(fill), (0, 0), mask)
    return base.resize((width, height), Image.LANCZOS)


def _photo(img, master):
    from PIL import ImageTk

    return ImageTk.PhotoImage(img, master=master)


# --------------------------------------------------------------------------- #
# Widgets
# --------------------------------------------------------------------------- #
class Divider(tk.Frame):
    """A 1px horizontal rule."""

    def __init__(self, parent, color=BORDER, height=1):
        super().__init__(parent, bg=color, height=height, bd=0,
                         highlightthickness=0)


class Card(tk.Frame):
    """A rounded, softly bordered panel with a title row (``card.head``).

    Put content in ``card.body`` (a plain Frame you may grid or pack into).
    """

    def __init__(self, parent, title=None, subtitle=None, radius=10,
                 pad=16, bg=BG, fill=SURFACE, border=BORDER):
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self._radius, self._fill, self._border, self._bgc = (
            radius, fill, border, bg)
        self._image = None
        self._pending = None
        self._size = None
        self.head = None
        self.subtitle = None
        self._canvas = tk.Canvas(self, bg=bg, bd=0, highlightthickness=0)
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        inset = 4
        self.inner = tk.Frame(self, bg=fill, bd=0, highlightthickness=0)
        self.inner.pack(fill="both", expand=True, padx=inset, pady=inset)
        fonts = fonts_for(self)
        if title:
            head = tk.Frame(self.inner, bg=fill)
            head.pack(fill="x", padx=pad - inset, pady=(pad - inset, 10))
            self.head = head
            tk.Label(head, text=title, bg=fill, fg=TEXT,
                     font=fonts["title"]).pack(side="left")
            if subtitle:
                self.subtitle = tk.Label(head, text=subtitle, bg=fill,
                                         fg=MUTED, font=fonts["small"])
                self.subtitle.pack(side="right")
            top = 0
        else:
            top = pad - inset
        self.body = tk.Frame(self.inner, bg=fill, bd=0, highlightthickness=0)
        self.body.pack(fill="both", expand=True, padx=pad - inset,
                       pady=(top, pad - inset))
        self.bind("<Configure>", self._schedule)

    def _schedule(self, _event=None):
        if self._pending is None:
            self._pending = self.after_idle(self._redraw)

    @_safe
    def _redraw(self):
        self._pending = None
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4 or (w, h) == self._size:
            return
        self._size = (w, h)
        self._canvas.delete("all")
        try:
            img = render_rounded(w, h, self._radius, fill=self._fill,
                                 bg=self._bgc, outline=self._border)
            self._image = _photo(img, self)
            self._canvas.create_image(0, 0, image=self._image, anchor="nw")
        except Exception:  # noqa: BLE001 - fall back to a plain rectangle
            self._image = None
            self._canvas.create_rectangle(0, 0, w - 1, h - 1,
                                          fill=self._fill,
                                          outline=self._border)


class PrimaryButton(tk.Canvas):
    """The one primary action: a solid, rounded teal button.

    Mimics the bits of ``ttk.Button`` the app uses: ``configure(state=...)``,
    ``cget("state")``, ``invoke()`` and ``state([...])``.
    """

    _FILLS = {
        "normal": (ACCENT, ON_ACCENT),
        "hover": (ACCENT_HOVER, ON_ACCENT),
        "pressed": (ACCENT_PRESSED, TEXT),
        "disabled": (SURFACE_HI, MUTED),
    }

    def __init__(self, parent, text, command=None, width=150, height=40,
                 bg=BG, busy_text=None):
        scale = ui_scale(parent)
        self._pw, self._ph = int(width * scale), int(height * scale)
        self._m = int(2 * scale)  # room for the focus ring
        super().__init__(parent, width=self._pw + 2 * self._m,
                         height=self._ph + 2 * self._m, bg=bg, bd=0,
                         highlightthickness=0, cursor="hand2", takefocus=1)
        self._text, self._busy_text = text, busy_text or text
        self._command = command
        self._state = "normal"
        self._hover = self._pressed = self._focus = False
        self._bg = bg
        self._images = {}
        fonts = fonts_for(self)
        self._img_id = self.create_image(0, 0, anchor="nw")
        self._txt_id = self.create_text(self._m + self._pw / 2,
                                        self._m + self._ph / 2, text=text,
                                        fill=ON_ACCENT, font=fonts["button"])
        self._render_all()
        self._refresh()
        for seq, handler in (("<Enter>", self._on_enter),
                             ("<Leave>", self._on_leave),
                             ("<ButtonPress-1>", self._on_press),
                             ("<ButtonRelease-1>", self._on_release),
                             ("<KeyPress-Return>", self._on_key),
                             ("<KeyPress-space>", self._on_key),
                             ("<FocusIn>", self._on_focus),
                             ("<FocusOut>", self._on_blur)):
            self.bind(seq, handler)

    # -- rendering ------------------------------------------------------
    @_safe
    def _render_all(self):
        from PIL import Image

        radius = 8 * ui_scale(self)
        for key, (fill, _fg) in self._FILLS.items():
            for focus in (False, True):
                outer_w, outer_h = self._pw + 2 * self._m, self._ph + 2 * self._m
                canvas = Image.new("RGB", (outer_w, outer_h), _rgb(self._bg))
                if focus:
                    ring = render_rounded(outer_w, outer_h, radius + self._m,
                                          fill=FOCUS, alpha=True)
                    canvas.paste(ring, (0, 0), ring)
                body = render_rounded(self._pw, self._ph, radius, fill=fill,
                                      alpha=True)
                canvas.paste(body, (self._m, self._m), body)
                self._images[(key, focus)] = _photo(canvas, self)

    def _key(self) -> str:
        if self._state == "disabled":
            return "disabled"
        if self._pressed:
            return "pressed"
        if self._hover:
            return "hover"
        return "normal"

    @_safe
    def _refresh(self):
        key = self._key()
        focus = self._focus and key != "disabled"
        image = self._images.get((key, focus))
        fill, fg = self._FILLS[key]
        if image is not None:
            self.itemconfigure(self._img_id, image=image)
        else:  # Pillow unavailable: flat rectangle
            self.delete("fallback")
            self.create_rectangle(self._m, self._m, self._m + self._pw,
                                  self._m + self._ph, fill=fill, outline="",
                                  tags="fallback")
            self.tag_lower("fallback")
        busy = self._state == "disabled"
        self.itemconfigure(self._txt_id, fill=fg,
                           text=self._busy_text if busy else self._text)

    # -- events ---------------------------------------------------------
    def _on_enter(self, _e):
        self._hover = True
        self._refresh()

    def _on_leave(self, _e):
        self._hover = self._pressed = False
        self._refresh()

    def _on_press(self, _e):
        if self._state != "disabled":
            self._pressed = True
            self._refresh()
            try:
                self.focus_set()
            except tk.TclError:
                pass

    def _on_release(self, event):
        was_pressed = self._pressed
        self._pressed = False
        self._refresh()
        inside = (0 <= event.x <= int(self["width"])
                  and 0 <= event.y <= int(self["height"]))
        if was_pressed and inside:
            self.invoke()

    def _on_key(self, _e):
        self.invoke()
        return "break"

    def _on_focus(self, _e):
        self._focus = True
        self._refresh()

    def _on_blur(self, _e):
        self._focus = False
        self._refresh()

    # -- ttk.Button-compatible API -------------------------------------
    def invoke(self):
        if self._state != "disabled" and self._command is not None:
            return self._command()
        return None

    def configure(self, cnf=None, **kw):
        if isinstance(cnf, str):
            if cnf == "state":
                return ("state", "state", "State", "normal", self._state)
            return super().configure(cnf)
        if cnf:
            kw = {**cnf, **kw}
        if not kw:
            return super().configure()
        changed = False
        if "state" in kw:
            self._state = str(kw.pop("state"))
            if self._state == "disabled":
                self._pressed = False
            kw["cursor"] = "arrow" if self._state == "disabled" else "hand2"
            changed = True
        if "text" in kw:
            self._text = str(kw.pop("text"))
            changed = True
        if "command" in kw:
            self._command = kw.pop("command")
        if kw:
            super().configure(**kw)
        if changed:
            self._refresh()
        return None

    config = configure

    def cget(self, key):
        if key == "state":
            return self._state
        if key == "text":
            return self._text
        return super().cget(key)

    def __getitem__(self, key):
        return self.cget(key)

    def __setitem__(self, key, value):
        self.configure(**{key: value})

    def state(self, statespec=None):
        if statespec:
            for flag in statespec:
                if flag == "disabled":
                    self.configure(state="disabled")
                elif flag == "!disabled":
                    self.configure(state="normal")
        return ("disabled",) if self._state == "disabled" else ()

    def instate(self, statespec):
        current = self._state == "disabled"
        return all(current if s == "disabled" else not current
                   for s in statespec if s in ("disabled", "!disabled"))


class Chip(tk.Label):
    """A rounded, flat toggle bound to a Tk variable.

    * Checkbox mode (default): toggles a ``BooleanVar``.
    * Radio mode (``value=...``): sets ``variable`` to ``value`` and then
      calls ``command``.

    Selected chips use Radix's "soft" accent treatment (teal3 fill, teal7
    border, teal11 text) instead of a loud solid fill.
    """

    _VARIANTS = {
        "off": (SURFACE_HI, BORDER, TEXT_DIM),
        "off_hover": (HOVER, BORDER_HI, TEXT),
        "on": (ACCENT_SUBTLE, ACCENT_BORDER, ACCENT_TEXT),
        "on_hover": (ACCENT_SUBTLE_HI, FOCUS, ACCENT_TEXT),
    }

    def __init__(self, parent, text, variable, value=None, command=None,
                 bg=SURFACE, min_width=62, height=32):
        fonts = fonts_for(parent)
        scale = ui_scale(parent)
        self._font = fonts["small_bold"]
        try:
            text_w = tkfont.Font(font=self._font).measure(text)
        except Exception:  # noqa: BLE001
            text_w = 8 * len(text)
        self._pw = int(max(min_width * scale, text_w + 26 * scale))
        self._ph = int(height * scale)
        self._var, self._value, self._command = variable, value, command
        self._bg = bg
        self._hover = self._focus = False
        self._images = {}
        super().__init__(parent, text=text, compound="center", bg=bg, bd=0,
                         highlightthickness=0, padx=0, pady=0,
                         cursor="hand2", takefocus=1, font=self._font)
        self._render_all()
        self._refresh()
        self._trace = variable.trace_add("write", self._on_var)
        self.bind("<Button-1>", self._on_click)
        self.bind("<KeyPress-space>", self._on_click)
        self.bind("<KeyPress-Return>", self._on_click)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.bind("<FocusOut>", lambda e: self._set_focus(False))
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _is_on(self) -> bool:
        try:
            if self._value is None:
                return bool(self._var.get())
            return self._var.get() == self._value
        except Exception:  # noqa: BLE001
            return False

    @_safe
    def _render_all(self):
        r = 6 * ui_scale(self)
        for key, (fill, border, _fg) in self._VARIANTS.items():
            img = render_rounded(self._pw, self._ph, r, fill=fill,
                                 bg=self._bg, outline=border)
            self._images[key] = _photo(img, self)

    @_safe
    def _refresh(self):
        key = ("on" if self._is_on() else "off") + (
            "_hover" if (self._hover or self._focus) else "")
        fill, _border, fg = self._VARIANTS[key]
        image = self._images.get(key)
        if image is not None:
            self.configure(image=image, width=self._pw, height=self._ph)
        else:
            self.configure(image="", bg=fill, padx=10, pady=4)
        self.configure(fg=fg)

    def _on_var(self, *_args):
        self._refresh()

    def _on_click(self, _event=None):
        try:
            if self._value is None:
                self._var.set(not bool(self._var.get()))
            else:
                self._var.set(self._value)
                if self._command is not None:
                    self._command()
        finally:
            self._refresh()
        return "break"

    def _set_hover(self, on):
        self._hover = on
        self._refresh()

    def _set_focus(self, on):
        self._focus = on
        self._refresh()

    def _on_destroy(self, event):
        if event.widget is self:
            try:
                self._var.trace_remove("write", self._trace)
            except Exception:  # noqa: BLE001
                pass


class StatusPill(tk.Canvas):
    """Header pill showing the app state with a (pulsing) coloured dot."""

    def __init__(self, parent, bg=HEADER_BG):
        scale = ui_scale(parent)
        self._s = scale
        self._ph = int(30 * scale)
        super().__init__(parent, height=self._ph, width=120, bg=bg, bd=0,
                         highlightthickness=0)
        self._bg = bg
        self._img = None
        self._kind, self._text = "ready", "Ready"
        self._pulse = None
        self._phase = 0.0
        self._img_id = self.create_image(0, 0, anchor="nw")
        fonts = fonts_for(self)
        self._font = fonts["small_bold"]
        self._dot = self.create_oval(0, 0, 0, 0, outline="")
        self._halo = self.create_oval(0, 0, 0, 0, outline="", width=2)
        self._label = self.create_text(0, self._ph / 2, anchor="w",
                                       fill=TEXT, font=self._font)
        self.bind("<Destroy>", self._on_destroy, add="+")
        self.set("ready", "Ready")

    @_safe
    def set(self, kind: str, text: str) -> None:
        self._kind, self._text = kind, text
        s = self._s
        try:
            text_w = tkfont.Font(font=self._font).measure(text)
        except Exception:  # noqa: BLE001
            text_w = 7 * len(text)
        width = int(text_w + 44 * s)
        self.configure(width=width)
        color = STATUS_COLORS.get(kind, ACCENT)
        tint = lerp_color(SURFACE, color, 0.10)
        border = lerp_color(BORDER, color, 0.45)
        img = render_rounded(width, self._ph, self._ph / 2, fill=tint,
                             bg=self._bg, outline=border)
        self._img = _photo(img, self)
        self.itemconfigure(self._img_id, image=self._img)
        cx, cy, r = 16 * s, self._ph / 2, 4 * s
        self.coords(self._dot, cx - r, cy - r, cx + r, cy + r)
        self.itemconfigure(self._dot, fill=color)
        self.coords(self._halo, cx - r - 3, cy - r - 3, cx + r + 3,
                    cy + r + 3)
        self.itemconfigure(self._halo, outline=tint)
        self.coords(self._label, 28 * s, cy)
        self.itemconfigure(self._label, text=text)
        if kind == "busy":
            self._start_pulse()
        else:
            self._stop_pulse()

    def _start_pulse(self):
        if self._pulse is None:
            self._phase = 0.0
            self._pulse_tick()

    def _stop_pulse(self):
        if self._pulse is not None:
            try:
                self.after_cancel(self._pulse)
            except tk.TclError:
                pass
            self._pulse = None
        try:
            tint = lerp_color(SURFACE,
                              STATUS_COLORS.get(self._kind, ACCENT), 0.10)
            self.itemconfigure(self._halo, outline=tint)
        except tk.TclError:
            pass

    def _pulse_tick(self):
        try:
            self._phase = (self._phase + 0.06) % (2 * math.pi)
            t = (math.sin(self._phase) + 1) / 2
            color = STATUS_COLORS["busy"]
            tint = lerp_color(SURFACE, color, 0.10)
            self.itemconfigure(self._halo, outline=lerp_color(tint, color, t))
            self.itemconfigure(self._dot,
                               fill=lerp_color(color, TEXT, t * 0.5))
            self._pulse = self.after(40, self._pulse_tick)
        except tk.TclError:
            self._pulse = None

    def _on_destroy(self, event):
        if event.widget is self:
            self._stop_pulse()


def is_macos() -> bool:
    return sys.platform == "darwin"
