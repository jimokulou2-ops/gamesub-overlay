"""Caption text colour and size, applied live to the (patched) upstream GameSubCaption.qml.

hud_patch.py replaces the caption's hard-coded colours and size table with bindings to the
`gsStyle` context property, so changing them in the tray takes effect on the next frame.
"""

from PySide6.QtCore import Property, QObject, Signal
from PySide6.QtGui import QColor

# settings.size -> caption pixel size at 1080p (upstream: 0 24, 1 27, 2 32)
SIZES = {-1: 20, 0: 24, 1: 27, 2: 32, 3: 38}
DEFAULT_SIZE = 1
WHITE = '#FAFAFA'
# Preset colours; '' (default) is upstream's white.
COLORS = {'': WHITE, 'black': '#141418', 'pink': '#FF8FC8', 'blue': '#7CC4FF', 'yellow': '#FFE45C'}


def resolve(value: str) -> QColor:
    """A preset name, '' or '#RRGGBB' -> colour (upstream white when unknown)."""
    c = QColor(COLORS.get(value, value or WHITE))
    return c if c.isValid() else QColor(WHITE)


def _light(c: QColor) -> bool:
    return 0.2126 * c.redF() + 0.7152 * c.greenF() + 0.0722 * c.blueF() > 0.45


class CaptionStyle(QObject):
    changed = Signal()

    def __init__(self, color: str = '', size: int = DEFAULT_SIZE, parent=None):
        super().__init__(parent)
        self._primary, self._secondary, self._outline, self._px = WHITE, '#E5E5E5', '#141418', 27.0
        self._plate, self._plate_secondary = '', ''
        self.update(color, size)

    def update(self, color: str, size: int):
        c = resolve(color)
        if c.name().upper() == WHITE:
            primary, secondary, outline = WHITE, '#E5E5E5', '#141418'   # exactly upstream
        else:
            primary = c.name()
            # The English line is the same colour, a little softer; the outline contrasts with the text.
            secondary = (c.darker(112) if _light(c) else c.lighter(125)).name()
            outline = '#141418' if _light(c) else '#F2F2F2'
        px = float(SIZES.get(size, SIZES[DEFAULT_SIZE]))
        # Police radio lines sit on a dark plate: a dark colour would be unreadable there, so those
        # keep upstream's colours ('' = use the QML default).
        plate = (primary, secondary) if primary != WHITE and _light(c) else ('', '')
        new = (primary, secondary, outline, px, *plate)
        if new != (self._primary, self._secondary, self._outline, self._px, self._plate, self._plate_secondary):
            (self._primary, self._secondary, self._outline, self._px,
             self._plate, self._plate_secondary) = new
            self.changed.emit()

    primaryColor = Property(str, lambda self: self._primary, notify=changed)
    secondaryColor = Property(str, lambda self: self._secondary, notify=changed)
    outlineColor = Property(str, lambda self: self._outline, notify=changed)
    basePx = Property(float, lambda self: self._px, notify=changed)
    # Relative to the default size: lyrics and police radio scale with the caption size.
    scale = Property(float, lambda self: self._px / SIZES[DEFAULT_SIZE], notify=changed)
    plateColor = Property(str, lambda self: self._plate, notify=changed)
    plateSecondaryColor = Property(str, lambda self: self._plate_secondary, notify=changed)
