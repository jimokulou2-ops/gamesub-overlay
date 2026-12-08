"""Write assets/icon.ico (16-256 px, PNG entries) with the same "Aa" drawing as the tray icon."""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def draw(size: int) -> bytes:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    s = size / 64
    p.setBrush(QColor('#1f6feb'))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(4 * s, 4 * s, 56 * s, 56 * s, 12 * s, 12 * s)
    p.setPen(QColor('white'))
    font = QFont('Segoe UI')
    font.setPixelSize(max(7, round(40 * s)))
    font.setBold(True)
    p.setFont(font)
    p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, 'Aa')
    p.end()
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, 'PNG')
    return bytes(data)


def main(out=Path(__file__).resolve().parents[1] / 'assets' / 'icon.ico'):
    QGuiApplication(sys.argv[:1])
    images = [(size, draw(size)) for size in SIZES]
    header = struct.pack('<HHH', 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blobs = b'', b''
    for size, png in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack('<BBBBHHII', dim, dim, 0, 0, 1, 32, len(png), offset + len(blobs))
        blobs += png
    out.write_bytes(header + entries + blobs)
    print(out, out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
