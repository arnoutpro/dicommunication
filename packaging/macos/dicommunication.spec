# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir spec for the macOS service: a command-line program, no window, no .app bundle.

The installer package (make_pkg.py) puts this folder in /usr/local/lib/dicommunication and a LaunchDaemon
runs it in the background. Nothing here needs the desktop-window libraries (pywebview, PyObjC).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

SPECDIR = Path(SPECPATH).resolve()
ROOT = SPECDIR.parents[1]
sys.path.insert(0, str(ROOT))

from app import __version__ as APP_VERSION  # noqa: E402

VERSION = os.environ.get("DICOMM_DMG_VERSION") or APP_VERSION
ICON = str(ROOT / "packaging" / "icons" / "app.icns")


def _not_test_module(name: str) -> bool:
    skipped = (".tests", ".benchmarks", ".apps.tests")
    return not any(part in name for part in skipped)


hiddenimports = (
    collect_submodules("app")
    + collect_submodules("pynetdicom", filter=_not_test_module)
    + collect_submodules("pydicom", filter=_not_test_module)
    + collect_submodules("uvicorn")
    + collect_submodules("py7zr")  # Dicom Import reads .7z files
    + collect_submodules("argon2")  # password hashes
    # pylibjpeg loads its decoder plugins by entry point, so nothing imports them and PyInstaller leaves them
    # out; the plugin's metadata is still bundled, and then pydicom fails at start with "No module named ...".
    + collect_submodules("openjpeg")
    + collect_submodules("libjpeg")  # only when the build machine has pylibjpeg-libjpeg installed
    + collect_submodules("imagecodecs")  # writes HTJ2K lossless; it loads its codec modules lazily, so PyInstaller cannot see them
    + ["gdcm", "_gdcmswig", "PIL.Image"]  # image decoders pydicom loads on demand (JPEG, JPEG Lossless, JPEG-LS)
    + collect_submodules("_argon2_cffi_bindings")
    + [
        "anyio",
        "h11",
        "httptools",
        "jinja2",
        "multipart",
        "pydantic",
        "starlette",
        "uvicorn.lifespan.on",
        "uvicorn.lifespan.off",
        "uvicorn.loops.auto",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.http.httptools_impl",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.protocols.websockets.websockets_impl",
        "uvicorn.protocols.websockets.wsproto_impl",
    ]
)

datas = [
    (str(ROOT / "app" / "templates"), "app/templates"),
    (str(ROOT / "app" / "static"), "app/static"),
]
datas += collect_data_files("pydicom")
datas += collect_data_files("pynetdicom")
datas += collect_data_files("certifi")  # root certificates for the update check, DICOMweb and webhooks

a = Analysis(
    [str(ROOT / "app" / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy.tests", "pytest", "pygments", "webview", "objc", "AppKit", "WebKit"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="dicommunication",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    # A command-line program: the service runs it with no terminal, and an administrator
    # runs `dicommunication service ...` from one, so it needs a console, not a windowed bootloader.
    console=True,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="dicommunication",
)
