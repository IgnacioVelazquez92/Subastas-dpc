# -*- mode: python ; coding: utf-8 -*-
"""
Spec de PyInstaller (one-folder) para Monitor de Subastas - Windows.

Se ejecuta via scripts/build_windows.ps1 (usa .venv).
Incluye:
  - schema.sql y assets/ (sonidos)
  - Chromium de Playwright con la revision EXACTA que espera el paquete
    playwright instalado, en la carpeta `playwright-browsers`
    (la busca app/utils/app_paths.py).
"""
import json
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH)

# --- Chromium embebido (revision que corresponde al playwright instalado) ---
import playwright
_browsers_json = Path(playwright.__file__).parent / "driver" / "package" / "browsers.json"
_revision = next(
    b["revision"] for b in json.loads(_browsers_json.read_text(encoding="utf-8"))["browsers"]
    if b["name"] == "chromium"
)
_ms_playwright = Path(os.environ["LOCALAPPDATA"]) / "ms-playwright"
_chromium_dir = _ms_playwright / f"chromium-{_revision}"
if not _chromium_dir.exists():
    raise SystemExit(
        f"Falta {_chromium_dir}. Ejecuta '.venv\\Scripts\\playwright install chromium'."
    )

datas = [
    (str(ROOT / "app" / "db" / "schema.sql"), "app/db"),
    (str(ROOT / "assets"), "assets"),
    (str(_chromium_dir), f"playwright-browsers/chromium-{_revision}"),
]
binaries = []
hiddenimports = [
    "tkinter",
    "customtkinter",
    "openpyxl",
    "httpx",
    "h2",
    "hpack",
    "playwright.async_api",
    "playwright.sync_api",
]

# Paquetes con datos/driver propios (driver node de playwright, temas de customtkinter)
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
    runtime_hooks=["build_hooks/rthook_tkinter.py"],
    excludes=["pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MonitorSubastas",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="MonitorSubastas",
)
