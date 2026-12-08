"""Locations of the vendored upstream code and native DLLs (source checkout or packaged build)."""

from pathlib import Path
import sys

if getattr(sys, 'frozen', False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parents[2]

UPSTREAM = ROOT / 'upstream'
BACKEND = UPSTREAM / 'gamesub' / 'python'   # contains the `gamesub` package
HUD_DIR = UPSTREAM / 'hud'                   # Hud.qml and its components
HUD_QML = HUD_DIR / 'Hud.qml'
NATIVE = ROOT / 'native-bin'
COMPAT_DLL = NATIVE / 'gamesub_compat.dll'
STREAM_DLL = NATIVE / 'gs_stream_native.dll'
