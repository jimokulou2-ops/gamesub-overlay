"""Render the overlay offscreen with demo states through HudState.snapshot and save PNGs."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from gamesub_overlay.config import Settings
from gamesub_overlay.hudstate import HudState
from gamesub_overlay import demo, overlay

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
app = QGuiApplication([])
win = overlay.HudWindow()
win.resize(1920, 1080)
win.show()
st = HudState(Settings(libraries=dict(radio=True, music=True, npc=True, police=True)))
for kind in demo.DEMO_KINDS:
    s = demo.sample_state(kind)
    st.caption, st.music, st.police = s.get('caption'), s.get('music'), s.get('policeStatus')
    win.set_state(st.snapshot())
    QTest.qWait(600)
    img = win.grabWindow()
    img.save(str(out / f'{kind}.png'))
    print(kind, 'hasContent=', win.has_content, img.width(), img.height())
print('warnings:', win.warnings)
