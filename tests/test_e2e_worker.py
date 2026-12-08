"""End to end: a tiny fingerprint library built with upstream tools, replayed in real time
through FileSource -> Worker (real upstream backend process) -> HudState.

Run: uv run pytest tests/test_e2e_worker.py -q
"""
import json
import time

import numpy as np
from scipy.signal import chirp
import soundfile as sf

from gamesub.config import Config
from gamesub.fingerprint import Library

from gamesub_overlay.capture import FileSource
from gamesub_overlay.config import Settings
from gamesub_overlay.hudstate import HudState
from gamesub_overlay.worker import Worker

CUES = [(0, 6, 'first line', '第一句测试字幕'), (6, 12, 'second line', '第二句测试字幕'),
        (12, 18, 'third line', '第三句测试字幕'), (18, 24, 'fourth line', '第四句测试字幕')]


def build(root):
    rate = 11025
    t = np.arange(rate * 24) / rate
    rng = np.random.default_rng(3)
    y = .2 * chirp(t, 300, t[-1], 3000) + .15 * np.sin(2 * np.pi * (440 + 200 * np.sin(t)) * t)
    y += .05 * rng.normal(size=len(t))
    for k in range(24):  # percussive clicks make dense, distinctive landmarks
        y[k * rate + rng.integers(0, rate // 2): k * rate + rate // 2 + 400] += .3 * rng.normal(size=400)[:1]
    y = (y / np.abs(y).max() * .6).astype('float32')
    sf.write(root / 'ref.wav', y, rate, subtype='FLOAT')
    lib = Library(root / 'radio.sqlite', Config())
    lib.add(root / 'ref.wav', 'test-radio', 'Test Radio')
    with lib.db:
        n = lib.by_id['test-radio']
        lib.db.executemany('INSERT INTO cue VALUES(?,?,?,?,?,?)', [(n, a, b, s, z, None) for a, b, s, z in CUES])
    lib.close()
    (root / 'resources.json').write_text(json.dumps(dict(version=1, resources=[
        dict(id='radio', backend='landmark', database='radio.sqlite')])), 'utf-8')
    # What the speakers would play: 48 kHz stereo with some added noise.
    from scipy.signal import resample_poly
    up = resample_poly(y, 640, 147).astype('float32')
    stereo = np.stack([up, up * .9], 1) + .01 * rng.normal(size=(len(up), 2)).astype('float32')
    sf.write(root / 'played.wav', stereo, 48000, subtype='FLOAT')


def test_replay_produces_captions(tmp_path):
    build(tmp_path)
    settings = Settings(data_dir=str(tmp_path), libraries=dict(radio=True, music=False, npc=False, police=False))
    source = FileSource(tmp_path / 'played.wav')
    worker = Worker(settings, source)
    state = HudState(settings)
    seen = set()
    try:
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not source.finished:
            for event in worker.poll_events():
                assert event.get('event') != '_failed', event
                if event.get('event') == '_gap':
                    state.on_gap()
                else:
                    state.apply(event)
            state.expire()
            if state.caption:
                seen.add(state.caption['translation'])
            time.sleep(.03)
        assert worker.ready and worker.startup_s is not None
        assert not worker.error, worker.error
    finally:
        worker.close()
        source.close()
    print('captions:', sorted(seen))
    assert len(seen & {c[3] for c in CUES}) >= 2, seen
    snap = state.snapshot()
    assert snap['radioEnabled'] and not snap['policeEnabled']
