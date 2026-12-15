# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for cron-scanner-gui.exe (windowed desktop GUI).
# Build:  pyinstaller cron_scanner_gui.spec --clean
# The exe also runs the CLI:  cron-scanner-gui.exe --cli --file crontab.txt
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hiddenimports = [], [], []
for pkg in ("reportlab", "openpyxl", "cron_descriptor", "croniter",
            "dateutil", "PIL", "tkinter"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h
hiddenimports += collect_submodules("cron_scanner")
hiddenimports += collect_submodules("pandas.io.formats")
hiddenimports += ["PIL.ImageTk", "_tkinter", "tkinter.ttk",
                  "tkinter.filedialog", "tkinter.messagebox"]

a = Analysis(
    ["scripts/gui_entry.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas + [("cron_scanner/assets", "cron_scanner/assets")],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="cron-scanner-gui",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="cron_scanner/assets/cron_scanner_icon.ico",
)
