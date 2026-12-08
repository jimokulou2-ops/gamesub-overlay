"""GameSub Overlay entry point.

    uv run python -m gamesub_overlay                 # listen to the speakers, show subtitles
    uv run python -m gamesub_overlay --demo          # sample subtitles, no recognition
    uv run python -m gamesub_overlay --replay a.wav  # recognise a recording in real time
"""

import argparse
from pathlib import Path
import sys


def _setup_logging():
    """%APPDATA%/GameSubOverlay/overlay.log (two files of 1 MB): attach it to bug reports."""
    import logging
    from logging.handlers import RotatingFileHandler
    from . import __version__
    from .config import settings_dir
    try:
        settings_dir().mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(settings_dir() / 'overlay.log', maxBytes=1_000_000, backupCount=1,
                                      encoding='utf-8')
    except OSError:
        return
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s'))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    def excepthook(kind, value, tb):   # pythonw has no console: keep errors in the log
        logging.getLogger('gamesub_overlay').error('unhandled error', exc_info=(kind, value, tb))
    sys.excepthook = excepthook
    logging.getLogger('gamesub_overlay').info('GameSub Overlay %s starting', __version__)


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

    _setup_logging()
    from PySide6.QtWidgets import QApplication
    from .app import OverlayApp
    from .config import Settings

    settings = Settings.load(a.settings)
    if a.data:
        settings.data_dir = str(Path(a.data).resolve())
    app = QApplication(sys.argv)
    app.setApplicationName('GameSub Overlay')
    app.setQuitOnLastWindowClosed(False)
    if not (a.demo or a.replay):
        # One overlay at a time: a second double-click only says where the first one is.
        from PySide6.QtCore import QLockFile
        from PySide6.QtWidgets import QMessageBox
        from .config import settings_dir
        from .i18n import set_language, system_language, tr
        settings_dir().mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(settings_dir() / 'instance.lock'))
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            set_language(settings.ui_language or system_language())
            QMessageBox.information(None, 'GameSub Overlay', tr(
                'GameSub Overlay is already running. Its icon is in the notification area at the bottom right '
                '(click the arrow there if you do not see it).'))
            return 0
        # `lock` stays referenced until main() returns, i.e. while the app runs
    overlay = OverlayApp(app, settings, replay=a.replay, replay_start=a.start, loop=a.loop,
                         demo_mode=a.demo, settings_path=a.settings)
    if a.data:
        overlay.save()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
