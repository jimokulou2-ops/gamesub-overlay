"""Point the upstream native tests at the DLLs built by scripts/build_native.ps1."""
import os
from pathlib import Path

_native = Path(__file__).parent / 'native-bin'
for _var, _dll in (('GAMESUB_COMPAT_LIBRARY', 'gamesub_compat.dll'), ('GAMESUB_STREAM_NATIVE_DLL', 'gs_stream_native.dll')):
    if (_native / _dll).is_file():
        os.environ.setdefault(_var, str(_native / _dll))
