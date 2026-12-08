"""Transparent, always-on-top, click-through window that hosts upstream Hud.qml."""

import ctypes
from ctypes import wintypes
import sys

from PySide6.QtCore import QRect, QUrl, Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtQuick import QQuickView

from . import paths

user32 = ctypes.windll.user32 if sys.platform == 'win32' else None
HWND_TOPMOST = -1
SWP_NOMOVE, SWP_NOSIZE, SWP_NOACTIVATE = 0x2, 0x1, 0x10
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE, WS_EX_TRANSPARENT, WS_EX_LAYERED = 0x80, 0x08000000, 0x20, 0x80000


class HudWindow(QQuickView):
    def __init__(self):
        super().__init__()
        self.setFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                      | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                      | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
        self.setColor(QColor(0, 0, 0, 0))
        self.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        self.setTitle('GameSub Overlay')
        self.warnings = []
        self.engine().warnings.connect(lambda ms: self.warnings.extend(m.toString() for m in ms))
        self.setSource(QUrl.fromLocalFile(str(paths.HUD_QML)))
        hud = self.rootObject()
        if hud is None or hud.property('hudApiVersion') != 1:
            raise RuntimeError('无法加载 HUD（upstream/hud/Hud.qml）：' + '; '.join(self.warnings[-3:]))
        self.hud = hud
        self._styled = False

    def set_state(self, state: dict):
        self.hud.setProperty('hudState', state)

    @property
    def has_content(self) -> bool:
        return bool(self.hud.property('hasContent'))

    def place(self, rect: QRect):
        if rect.isValid() and self.geometry() != rect:
            self.setGeometry(rect)

    def show_overlay(self):
        self.show()
        self._apply_native_style()
        self.keep_on_top()

    def _apply_native_style(self):
        if user32 is None or self._styled:
            return
        hwnd = int(self.winId())
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TRANSPARENT | WS_EX_LAYERED)
        self._styled = True

    def keep_on_top(self):
        if user32 is not None and self.isVisible():
            user32.SetWindowPos(int(self.winId()), HWND_TOPMOST, 0, 0, 0, 0,
                                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)


# -- target window tracking (Win32) --------------------------------------------------
if user32 is not None:
    kernel32 = ctypes.windll.kernel32
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    def _process_name(pid: int) -> str:
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ''
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buf))
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return buf.value.rsplit('\\', 1)[-1]
            return ''
        finally:
            kernel32.CloseHandle(handle)

    def top_level_windows():
        """Visible, titled, non-minimized top-level windows as (hwnd, process name, title)."""
        result = []

        def callback(hwnd, _):
            if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):  # GW_OWNER
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if not length:
                return True
            title = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, title, length + 1)
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            result.append((hwnd, _process_name(pid.value), title.value))
            return True

        user32.EnumWindows(WNDENUMPROC(callback), 0)
        return result

    def find_window(process: str):
        process = process.lower()
        best, best_area = None, 0
        for hwnd, name, _ in top_level_windows():
            if name.lower() != process:
                continue
            rect = client_rect(hwnd)
            area = rect.width() * rect.height() if rect else 0
            if area > best_area:
                best, best_area = hwnd, area
        return best

    def client_rect(hwnd) -> QRect | None:
        """Client area in physical screen pixels."""
        if not user32.IsWindow(hwnd) or user32.IsIconic(hwnd):
            return None
        rect = wintypes.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(rect))
        origin = wintypes.POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(origin))
        if rect.right <= 0 or rect.bottom <= 0:
            return None
        return QRect(origin.x, origin.y, rect.right, rect.bottom)
else:  # pragma: no cover
    def top_level_windows():
        return []

    def find_window(process):
        return None

    def client_rect(hwnd):
        return None


def physical_to_logical(rect: QRect) -> QRect:
    """Map a physical-pixel rectangle to Qt's device-independent coordinates."""
    for screen in QGuiApplication.screens():
        dpr = screen.devicePixelRatio()
        geo = screen.geometry()
        phys = QRect(geo.x(), geo.y(), round(geo.width() * dpr), round(geo.height() * dpr))
        if phys.contains(rect.center()):
            return QRect(geo.x() + round((rect.x() - geo.x()) / dpr), geo.y() + round((rect.y() - geo.y()) / dpr),
                         round(rect.width() / dpr), round(rect.height() / dpr))
    return rect


def monitor_rect(index: int) -> QRect:
    screens = QGuiApplication.screens()
    screen = screens[index] if 0 <= index < len(screens) else QGuiApplication.primaryScreen()
    return screen.geometry()
