"""Render the overlay offscreen with demo states through HudState.snapshot and save PNGs."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from gamesub_overlay.config import Settings
from gamesub_overlay.hudstate import HudState
from gamesub_overlay import demo, hud_i18n, overlay

# render_check.py OUT_DIR [LANGUAGE [DATA_DIR]]  (LANGUAGE: zh-Hans, zh-Hant, en, es...)
language = sys.argv[2] if len(sys.argv) > 2 else 'zh-Hans'
data_dir = sys.argv[3] if len(sys.argv) > 3 else None

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
app = QGuiApplication([])
translator = hud_i18n.HudTranslator(language, None)
if data_dir:
    translator.core.set_terms(hud_i18n.load_or_build_terms(Path(data_dir)))
win = overlay.HudWindow(translator)
print('patched:', win.patched, win.patch_problem)
win.resize(1920, 1080)
win.show()
st = HudState(Settings(libraries=dict(radio=True, music=True, npc=True, police=True)))
if language == 'zh-Hant':
    st.convert = hud_i18n.traditional().translate
    st.convert_libraries = {'npc', 'police'}
for kind in demo.DEMO_KINDS:
    s = demo.sample_state(kind)
    st.caption, st.music, st.police = s.get('caption'), s.get('music'), s.get('policeStatus')
    win.set_state(st.snapshot())
    QTest.qWait(600)
    img = win.grabWindow()
    img.save(str(out / f'{kind}-{language}.png'))
    print(kind, 'hasContent=', win.has_content, img.width(), img.height())
print('warnings:', win.warnings)
print('untranslated:', sorted(translator.core.unknown))
