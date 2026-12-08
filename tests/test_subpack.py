import csv
from contextlib import closing
import json
import sqlite3

import pytest

from gamesub_overlay import languagepacks, subpack


def make_upstream(data, lines, revision='rev1'):
    (data / 'radio').mkdir(parents=True, exist_ok=True)
    db_path = data / 'radio' / 'subtitles.zh-Hans.sqlite'
    db_path.unlink(missing_ok=True)
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)')
        db.execute('CREATE TABLE subtitle_cue(audio_id TEXT,a REAL,b REAL,src TEXT,zh TEXT,speaker TEXT)')
        db.executemany('INSERT INTO meta VALUES (?,?)', [('resource_id', 'radio'), ('audio_revision', revision)])
        db.executemany('INSERT INTO subtitle_cue VALUES (?,?,?,?,?,NULL)', lines)
    (data / 'resources.json').write_text(json.dumps({'version': 1, 'resources': [
        {'id': 'radio', 'subtitles': {'zh-Hans': 'radio/subtitles.zh-Hans.sqlite'}}]}))


LINES = [('audio_b', 3.0, 4.0, 'Second line.', '第二句。'),
         ('audio_b', 0.5, 2.0, 'First line.', '第一句。'),
         ('audio_a', 0.0, 1.0, 'Hello Vice City.', '你好罪恶城。')]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(subpack, 'TRANSLATIONS', tmp_path / 'translations')
    monkeypatch.setattr(subpack, 'WORK', tmp_path / 'work')
    (tmp_path / 'translations').mkdir()
    data = tmp_path / 'GameSub'
    make_upstream(data, LINES)
    return tmp_path, data


def fill(sheet, values):
    with open(sheet, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row['key'] in values:
            row['translation'] = values[row['key']]
    with open(sheet, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, subpack.SHEET)
        w.writeheader()
        w.writerows(rows)
    return rows


def pack_rows(data):
    with closing(sqlite3.connect(data / 'languages' / 'es' / 'radio.subtitles.sqlite')) as db:
        return db.execute('SELECT audio_id, a, src, zh FROM subtitle_cue ORDER BY audio_id, a').fetchall()


def test_round_trip(repo):
    root, data = repo
    sheet = subpack.export(data, 'es', 'radio')
    rows = fill(sheet, {'audio_b#1': 'Primera  línea.', 'audio_a#1': 'Hola, Vice City.'})
    assert [r['key'] for r in rows] == ['audio_a#1', 'audio_b#1', 'audio_b#2']   # keys follow start time
    assert rows[1]['english'] == 'First line.'

    subpack.import_sheet(sheet)
    files = sorted(p.relative_to(root).as_posix() for p in (root / 'translations').rglob('*.csv'))
    assert files and all(f.startswith('translations/es/radio/') for f in files)
    text = ''.join(p.read_text('utf-8') for p in (root / 'translations').rglob('*.csv'))
    assert 'First line' not in text and 'Primera línea.' in text     # no English in the repo
    assert subpack.check([]) == 0

    subpack.build(data, 'es')
    assert pack_rows(data) == [('audio_a', 0.0, 'Hello Vice City.', 'Hola, Vice City.'),
                               ('audio_b', 0.5, 'First line.', 'Primera línea.'),
                               ('audio_b', 3.0, 'Second line.', '')]   # untranslated -> English shown
    usable = languagepacks.installed_pack(data, 'es')
    assert set(usable) == {'radio'} and usable['radio']['translated'] == 2
    assert subpack.ensure_built(data, 'es')

    # Upstream changes the English line: the translation turns stale and is not shown.
    make_upstream(data, [LINES[0], ('audio_b', 0.5, 2.0, 'First line, revised.', '第一句。'), LINES[2]])
    subpack.build(data, 'es')
    assert pack_rows(data)[1][3] == ''
    sheet = subpack.export(data, 'es', 'radio')
    with open(sheet, encoding='utf-8-sig', newline='') as f:
        assert next(r for r in csv.DictReader(f) if r['key'] == 'audio_b#1')['translation'].startswith('[STALE]')

    # Upstream audio changes: the old pack is ignored until rebuilt.
    make_upstream(data, LINES, revision='rev2')
    assert languagepacks.installed_pack(data, 'es') is None
    assert subpack.ensure_built(data, 'es')        # rebuilt against the new database
    assert languagepacks.installed_pack(data, 'es')['radio']['audio_revision'] == 'rev2'


def test_edit_and_remove(repo):
    root, data = repo
    sheet = subpack.export(data, 'es', 'radio')
    fill(sheet, {'audio_a#1': 'Hola.'})
    subpack.import_sheet(sheet)
    sheet = subpack.export(data, 'es', 'radio')
    fill(sheet, {'audio_a#1': ''})
    subpack.import_sheet(sheet)
    assert subpack.load_translations('es', 'radio') == {}
    assert not list((root / 'translations').rglob('*.csv'))


def test_check_rejects(repo):
    root, _ = repo
    bad = root / 'translations' / 'es' / 'radio'
    bad.mkdir(parents=True)
    (bad / '0.csv').write_text('key,check,translation\nnot-a-key,zz,\n', 'utf-8')
    assert subpack.check([]) == 1
    (bad / '0.csv').unlink()
    lyrics = root / 'translations' / 'es' / 'music'
    lyrics.mkdir()
    (lyrics / '0.csv').write_text('key,check,translation\n', 'utf-8')
    assert subpack.check([]) == 1
    with pytest.raises(SystemExit):
        subpack.export(root / 'GameSub', 'es', 'music')
    with pytest.raises(SystemExit):
        subpack.export(root / 'GameSub', 'es', 'police')
