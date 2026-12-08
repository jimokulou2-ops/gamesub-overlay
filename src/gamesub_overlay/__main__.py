"""GameSub Overlay entry point.

    uv run python -m gamesub_overlay                 # listen to the speakers, show subtitles
    uv run python -m gamesub_overlay --demo          # sample subtitles, no recognition
    uv run python -m gamesub_overlay --replay a.wav  # recognise a recording in real time
"""

import argparse
from pathlib import Path
import sys


def main(argv=None):
    p = argparse.ArgumentParser(prog='gamesub-overlay')
    p.add_argument('--data', help='GameSub database folder (contains resources.json)')
    p.add_argument('--settings', type=Path, help='settings file (default %%APPDATA%%/GameSubOverlay/settings.json)')
    p.add_argument('--demo', action='store_true', help='show sample subtitles without recognition')
    p.add_argument('--replay', type=Path, help='recognise this audio file instead of the speakers')
    p.add_argument('--start', type=float, default=0.0, help='replay start time in seconds')
    p.add_argument('--loop', action='store_true', help='loop the replay file')
    p.add_argument('--list-devices', action='store_true', help='list loopback devices and exit')
    a = p.parse_args(argv)

    if a.list_devices:
        from .capture import list_loopback_devices
        for index, name, rate, channels, default in list_loopback_devices():
            print(f"{index:3} {'*' if default else ' '} {name}  {rate} Hz  {channels} ch")
        return 0

    from PySide6.QtWidgets import QApplication
    from .app import OverlayApp
    from .config import Settings

    settings = Settings.load(a.settings)
    if a.data:
        settings.data_dir = str(Path(a.data).resolve())
    app = QApplication(sys.argv)
    app.setApplicationName('GameSub Overlay')
    app.setQuitOnLastWindowClosed(False)
    overlay = OverlayApp(app, settings, replay=a.replay, replay_start=a.start, loop=a.loop,
                         demo_mode=a.demo, settings_path=a.settings)
    if a.data:
        overlay.save()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
