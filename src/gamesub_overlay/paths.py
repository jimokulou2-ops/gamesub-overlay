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


def background_python() -> tuple[str, dict]:
    """Interpreter and extra environment for windowless child processes.

    uv's virtual-environment pythonw.exe is a trampoline that starts the console
    python.exe, which opens a terminal window. Run the base interpreter's pythonw.exe
    directly and let it act as the venv through __PYVENV_LAUNCHER__ instead.
    """
    if sys.platform == 'win32' and sys.prefix != sys.base_prefix:
        base = Path(sys.base_prefix) / 'pythonw.exe'
        if base.is_file():
            return str(base), {'__PYVENV_LAUNCHER__': str(Path(sys.prefix) / 'Scripts' / 'pythonw.exe')}
    exe = Path(sys.executable)
    if sys.platform == 'win32' and exe.name.lower() == 'python.exe' and exe.with_name('pythonw.exe').is_file():
        exe = exe.with_name('pythonw.exe')
    return str(exe), {}
