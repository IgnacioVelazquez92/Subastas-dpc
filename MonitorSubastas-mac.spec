# -*- mode: python ; coding: utf-8 -*-
"""
Spec de PyInstaller para macOS (.app). Se ejecuta en una Mac / runner macOS:

    pyinstaller --clean MonitorSubastas-mac.spec

Chromium NO se embebe aqui: el workflow (.github/workflows/build-macos.yml)
lo copia a Contents/Resources/playwright-browsers despues del build, para
preservar los symlinks del framework de Chromium (PyInstaller los rompe).
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH)

datas = [
    (str(ROOT / "app" / "db" / "schema.sql"), "app/db"),
    (str(ROOT / "assets"), "assets"),
]
binaries = []
hiddenimports = [
    "tkinter", "customtkinter", "openpyxl", "httpx", "h2", "hpack",
    "playwright.async_api", "playwright.sync_api",
]
for pkg in ("playwright", "customtkinter"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["main.py"],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=["build_hooks"],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="MonitorSubastas",
    debug=False, strip=False, upx=False,
    console=False,
)

coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MonitorSubastas")

app = BUNDLE(
    coll,
    name="MonitorSubastas.app",
    icon=None,
    bundle_identifier="ar.com.pharmacenter.monitorsubastas",
    info_plist={
        "CFBundleDisplayName": "Monitor de Subastas",
        "NSHighResolutionCapable": True,
    },
)
