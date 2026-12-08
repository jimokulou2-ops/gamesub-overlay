"""Community subtitle translations: export, import, check and build.

The repository stores only keys and translations, never the game's English lines:

    translations/<lang>/<library>/<bucket>.csv      columns: key, check, translation

    key    <audio_id>#<n>   the n-th line (1-based, by start time) of that audio file
    check  first 6 hex digits of sha1(English line), so a changed line is detected as stale
    bucket first hex digit of sha1(audio_id); 16 files per library keep diffs small

Contributors work on a comparison sheet that is generated from *their own* copy of the
GameSub database and never committed:

    gamesub-subpack export es radio        -> work/es/radio.csv (key, check, start, end,
                                              english, chinese, translation)
    (fill in the translation column, e.g. in Excel or LibreOffice)
    gamesub-subpack import work/es/radio.csv
    gamesub-subpack check  es              -> format check (what CI runs); add --data to
                                              also find stale lines
    gamesub-subpack build  es              -> <GameSub>/languages/es/ (the app also does
                                              this by itself when translations change)

Only libraries in ALLOWED take translations: song lyrics are not accepted (copyright), and
police radio is generated from about a million combined phrases, so it stays English.
"""

import argparse
import csv
import hashlib
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

from . import paths
from .config import LIBRARY_RESOURCES, Settings
from .languagepacks import PACK_FORMAT, installed_pack, upstream_subtitles

ALLOWED = ('radio', 'npc')
REFUSED = {'music': 'song lyrics are not accepted (copyright)',
           'police': 'police radio stays in English (combined phrases)'}
BUILT_IN = ('zh-Hans', 'zh-Hant', 'en')
HEADER = ['key', 'check', 'translation']
SHEET = ['key', 'check', 'start', 'end', 'english', 'chinese', 'translation']
KEY_RE = re.compile(r'^([^#\s,]+)#([1-9]\d*)$')
CHECK_RE = re.compile(r'^[0-9a-f]{6}$')
LANG_RE = re.compile(r'^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$')
MAX_LEN = 300

TRANSLATIONS = paths.ROOT / 'translations'
WORK = paths.ROOT / 'work'


def text_check(english: str) -> str:
    return hashlib.sha1((english or '').strip().encode('utf-8')).hexdigest()[:6]


def bucket(audio_id: str) -> str:
    return hashlib.sha1(audio_id.encode('utf-8')).hexdigest()[0]


def split_key(key: str):
    m = KEY_RE.match(key)
    return (m.group(1), int(m.group(2))) if m else None


# -- upstream database ---------------------------------------------------------------------
def upstream_db(data_dir: Path, library: str) -> Path:
    found = upstream_subtitles(data_dir)
    for rid in LIBRARY_RESOURCES[library]:
        if rid in found and found[rid].is_file():
            return found[rid]
    raise SystemExit(f'No {library} subtitle database under {data_dir} (is the data folder right?)')


def read_cues(db_path: Path):
    """[(key, check, a, b, english, chinese, speaker)] in upstream order, plus the meta table."""
    with closing(sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True)) as db:
        meta = dict(db.execute('SELECT key, value FROM meta'))
        rows = db.execute('SELECT audio_id, a, b, src, zh, speaker FROM subtitle_cue '
                          'ORDER BY audio_id, a, b, rowid').fetchall()
    out, last, n = [], None, 0
    for audio_id, a, b, src, zh, speaker in rows:
        n = n + 1 if audio_id == last else 1
        last = audio_id
        out.append((f'{audio_id}#{n}', text_check(src), a, b, src or '', zh or '', speaker))
    return out, meta


# -- repository files ----------------------------------------------------------------------
def library_dir(lang: str, library: str) -> Path:
    return TRANSLATIONS / lang / library


def load_translations(lang: str, library: str) -> dict[str, tuple[str, str]]:
    """key -> (check, translation) from translations/<lang>/<library>/*.csv."""
    out = {}
    for path in sorted(library_dir(lang, library).glob('*.csv')):
        with open(path, encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                if row.get('key') and (row.get('translation') or '').strip():
                    out[row['key']] = (row.get('check') or '', row['translation'].strip())
    return out


def _sort_key(key: str):
    parts = split_key(key)
    return parts if parts else (key, 0)


def save_translations(lang: str, library: str, table: dict[str, tuple[str, str]]):
    folder = library_dir(lang, library)
    folder.mkdir(parents=True, exist_ok=True)
    groups: dict[str, list] = {}
    for key, value in table.items():
        groups.setdefault(bucket(split_key(key)[0]), []).append((key, *value))
    for name in '0123456789abcdef':
        path = folder / f'{name}.csv'
        rows = sorted(groups.get(name, []), key=lambda r: _sort_key(r[0]))
        if not rows:
            path.unlink(missing_ok=True)
            continue
        with open(path, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(HEADER)
            w.writerows(rows)


def source_digest(lang: str) -> str:
    h = hashlib.sha1()
    for library in ALLOWED:
        for path in sorted(library_dir(lang, library).glob('*.csv')):
            h.update(path.name.encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def languages_with_translations() -> list[str]:
    if not TRANSLATIONS.is_dir():
        return []
    return sorted(p.name for p in TRANSLATIONS.iterdir()
                  if p.is_dir() and any(any((p / lib).glob('*.csv')) for lib in ALLOWED))


# -- commands ------------------------------------------------------------------------------
def _allowed(library: str):
    if library in REFUSED:
        raise SystemExit(f'{library}: {REFUSED[library]}.')
    if library not in ALLOWED:
        raise SystemExit(f'Unknown library {library!r}; choose from {", ".join(ALLOWED)}.')


def _lang(lang: str):
    if not LANG_RE.match(lang):
        raise SystemExit(f'{lang!r} is not a language code such as es, fr, pt-BR.')
    if lang in BUILT_IN:
        raise SystemExit(f'{lang} is built in and needs no translation files.')


def export(data_dir: Path, lang: str, library: str, out: Path | None = None) -> Path:
    _lang(lang)
    _allowed(library)
    cues, _ = read_cues(upstream_db(data_dir, library))
    done = load_translations(lang, library)
    out = out or WORK / lang / f'{library}.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    stale = 0
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:   # BOM so Excel reads UTF-8
        w = csv.writer(f)
        w.writerow(SHEET)
        for key, check, a, b, src, zh, _ in cues:
            old_check, text = done.get(key, ('', ''))
            if text and old_check != check:
                stale += 1
                text = '[STALE] ' + text
            w.writerow([key, check, f'{a:.2f}', f'{b:.2f}', src, zh, text])
    print(f'{out}: {len(cues)} lines, {sum(1 for k in done)} already translated'
          + (f', {stale} marked [STALE] because the English line changed' if stale else ''))
    return out


def import_sheet(sheet: Path, lang: str | None = None, library: str | None = None):
    lang = lang or sheet.parent.name
    library = library or sheet.stem
    _lang(lang)
    _allowed(library)
    table = load_translations(lang, library)
    added = changed = removed = 0
    with open(sheet, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        missing = {'key', 'check', 'translation'} - set(reader.fieldnames or ())
        if missing:
            raise SystemExit(f'{sheet}: missing column(s) {", ".join(sorted(missing))}')
        for row in reader:
            key = (row['key'] or '').strip()
            if not split_key(key):
                continue
            text = ' '.join((row['translation'] or '').split())  # one line, single spaces
            if text.startswith('[STALE]'):
                text = text[len('[STALE]'):].strip()
                if key in table and table[key][1] == text:
                    continue   # unchanged stale line: keep the old check so it stays stale
            if not text:
                removed += table.pop(key, None) is not None
                continue
            value = (row['check'].strip(), text)
            if key not in table:
                added += 1
            elif table[key] != value:
                changed += 1
            table[key] = value
    save_translations(lang, library, table)
    print(f'{lang}/{library}: {added} added, {changed} changed, {removed} removed, {len(table)} total')


def check(langs: list[str], data_dir: Path | None = None) -> int:
    """Validate translation files; with data_dir also report keys that are unknown or stale."""
    errors = 0

    def err(msg):
        nonlocal errors
        errors += 1
        print('ERROR', msg)

    for lang_dir in sorted(p for p in TRANSLATIONS.iterdir() if p.is_dir()):
        lang = lang_dir.name
        if langs and lang not in langs:
            continue
        if not LANG_RE.match(lang):
            err(f'translations/{lang}: not a language code')
        for sub in sorted(p for p in lang_dir.iterdir() if p.is_dir()):
            if sub.name in REFUSED:
                err(f'translations/{lang}/{sub.name}: {REFUSED[sub.name]}')
                continue
            if sub.name not in ALLOWED:
                err(f'translations/{lang}/{sub.name}: unknown library')
                continue
            if lang in BUILT_IN:
                err(f'translations/{lang}/{sub.name}: {lang} is built in')
            seen = set()
            for path in sorted(sub.iterdir()):
                rel = path.relative_to(TRANSLATIONS.parent).as_posix()
                if path.suffix != '.csv' or path.stem not in '0123456789abcdef' or len(path.stem) != 1:
                    err(f'{rel}: unexpected file (expected 0.csv … f.csv)')
                    continue
                raw = path.read_bytes()
                if raw.startswith(b'\xef\xbb\xbf') or b'\r' in raw:
                    err(f'{rel}: save as UTF-8 without BOM and with LF line endings '
                        f'(or run: gamesub-subpack import / check --fix)')
                with open(path, encoding='utf-8-sig', newline='') as f:
                    rows = list(csv.reader(f))
                if not rows or rows[0] != HEADER:
                    err(f'{rel}: first line must be {",".join(HEADER)}')
                    continue
                keys = []
                for line, row in enumerate(rows[1:], 2):
                    where = f'{rel}:{line}'
                    if len(row) != 3:
                        err(f'{where}: expected 3 columns, found {len(row)}')
                        continue
                    key, chk, text = row
                    parts = split_key(key)
                    if not parts:
                        err(f'{where}: bad key {key!r} (expected <audio_id>#<n>)')
                        continue
                    if bucket(parts[0]) != path.stem:
                        err(f'{where}: {key} belongs in {bucket(parts[0])}.csv')
                    if key in seen:
                        err(f'{where}: duplicate key {key}')
                    seen.add(key)
                    keys.append(key)
                    if not CHECK_RE.match(chk):
                        err(f'{where}: bad check {chk!r} (6 lowercase hex digits)')
                    if not text.strip():
                        err(f'{where}: empty translation (delete the row instead)')
                    elif text != ' '.join(text.split()):
                        err(f'{where}: line breaks, tabs or extra spaces in the translation')
                    elif len(text) > MAX_LEN:
                        err(f'{where}: translation longer than {MAX_LEN} characters')
                if keys != sorted(keys, key=_sort_key):
                    err(f'{rel}: rows are not sorted by key (run: gamesub-subpack check --fix)')
            if data_dir and seen:
                cues, _ = read_cues(upstream_db(data_dir, sub.name))
                checks = {key: chk for key, chk, *_ in cues}
                table = load_translations(lang, sub.name)
                unknown = [k for k in table if k not in checks]
                stale = [k for k, (c, _) in table.items() if k in checks and checks[k] != c]
                print(f'{lang}/{sub.name}: {len(table)}/{len(cues)} translated'
                      f' ({100 * len(table) / max(1, len(cues)):.1f}%), {len(stale)} stale, {len(unknown)} unknown')
                for k in unknown[:20]:
                    print('  unknown key (not in your database):', k)
    print('OK' if not errors else f'{errors} problem(s)')
    return 1 if errors else 0


def fix(langs: list[str]):
    """Rewrite files in canonical form (bucket, order, encoding); keeps every valid row."""
    for lang in langs or [p.name for p in TRANSLATIONS.iterdir() if p.is_dir()]:
        for library in ALLOWED:
            if library_dir(lang, library).is_dir():
                save_translations(lang, library,
                                  {k: (c, ' '.join(t.split())) for k, (c, t) in load_translations(lang, library).items()
                                   if split_key(k)})


def build(data_dir: Path, lang: str, quiet=False) -> Path | None:
    """Compile translations/<lang> into <GameSub>/languages/<lang>/ for the backend."""
    _lang(lang)
    root = data_dir / 'languages' / lang
    libraries = {}
    for library in ALLOWED:
        table = load_translations(lang, library)
        if not table:
            continue
        try:
            db_path = upstream_db(data_dir, library)
        except SystemExit:
            continue
        cues, meta = read_cues(db_path)
        root.mkdir(parents=True, exist_ok=True)
        target = root / f'{library}.subtitles.sqlite'
        tmp = target.with_suffix('.tmp')
        tmp.unlink(missing_ok=True)
        translated = stale = 0
        with closing(sqlite3.connect(tmp)) as db, db:
            db.execute('CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)')
            db.execute('CREATE TABLE subtitle_cue(audio_id TEXT, a REAL, b REAL, src TEXT, zh TEXT, speaker TEXT)')
            db.execute('CREATE INDEX cue_time ON subtitle_cue(audio_id, a)')
            keep = {k: v for k, v in meta.items() if k in ('resource_id', 'audio_revision', 'subtitle_revision')}
            keep['pack_language'] = lang
            db.executemany('INSERT INTO meta VALUES (?, ?)', keep.items())
            rows = []
            for key, chk, a, b, src, _zh, speaker in cues:
                c, text = table.get(key, ('', ''))
                if text and c != chk:
                    stale += 1
                    text = ''
                translated += bool(text)
                rows.append((key.rsplit('#', 1)[0], a, b, src, text, speaker))
            db.executemany('INSERT INTO subtitle_cue VALUES (?, ?, ?, ?, ?, ?)', rows)
        tmp.replace(target)
        libraries[library] = dict(resource_id=meta.get('resource_id'), audio_revision=meta.get('audio_revision'),
                                  subtitles=target.name, cues=len(cues), translated=translated, stale=stale)
        if not quiet:
            print(f'{lang}/{library}: {translated}/{len(cues)} lines translated'
                  + (f', {stale} stale lines shown in English' if stale else ''))
    if not libraries:
        if not quiet:
            print(f'No usable {lang} translations.')
        return None
    pack = dict(format=PACK_FORMAT, language=lang, source_digest=source_digest(lang), libraries=libraries)
    (root / 'pack.json').write_text(json.dumps(pack, ensure_ascii=False, indent=1), 'utf-8')
    return root


def ensure_built(data_dir: Path, lang: str) -> bool:
    """Rebuild the pack when the translation files changed since it was built. True if a pack exists."""
    if lang in BUILT_IN or not LANG_RE.match(lang) or not (TRANSLATIONS / lang).is_dir():
        return False
    if not any(any(library_dir(lang, lib).glob('*.csv')) for lib in ALLOWED):
        return False
    try:
        pack = json.loads((data_dir / 'languages' / lang / 'pack.json').read_text('utf-8'))
        if (pack.get('source_digest') == source_digest(lang) and pack.get('format') == PACK_FORMAT
                and set(installed_pack(data_dir, lang) or ()) == set(pack.get('libraries') or ())):
            return True   # up to date, and built against the current upstream databases
    except (OSError, ValueError):
        pass
    try:
        return build(data_dir, lang, quiet=True) is not None
    except (OSError, sqlite3.Error, SystemExit):
        return False


def main(argv=None):
    p = argparse.ArgumentParser(prog='gamesub-subpack', description=__doc__.split('\n\n')[0])
    p.add_argument('--data', type=Path, help='GameSub data folder (default: the one the app uses)')
    sub = p.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('export', help='write a comparison sheet from your own database')
    e.add_argument('lang'); e.add_argument('library', choices=ALLOWED + tuple(REFUSED))
    e.add_argument('-o', '--out', type=Path)
    i = sub.add_parser('import', help='take the translation column of a sheet into translations/')
    i.add_argument('sheet', type=Path); i.add_argument('--lang'); i.add_argument('--library')
    c = sub.add_parser('check', help='validate translations/ (CI); --data also reports stale lines')
    c.add_argument('lang', nargs='*'); c.add_argument('--fix', action='store_true', help='rewrite in canonical form first')
    b = sub.add_parser('build', help='compile a language for the app')
    b.add_argument('lang')
    a = p.parse_args(argv)

    def data_dir():
        if a.data:
            return a.data
        d = Settings.load().data_dir
        if not d:
            raise SystemExit('Pass --data <GameSub folder> (no data folder in the app settings yet).')
        return Path(d)

    if a.cmd == 'export':
        export(data_dir(), a.lang, a.library, a.out)
    elif a.cmd == 'import':
        import_sheet(a.sheet, a.lang, a.library)
    elif a.cmd == 'check':
        if a.fix:
            fix(a.lang)
        sys.exit(check(a.lang, a.data))
    elif a.cmd == 'build':
        path = build(data_dir(), a.lang)
        if path:
            print('Built', path)


if __name__ == '__main__':
    main()
