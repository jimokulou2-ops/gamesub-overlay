"""Collect every tr('...') string from src/ and refresh translations/<lang>/ui.csv.

Existing translations are kept, new strings are added with an empty translation,
strings no longer used are dropped.  Run after changing interface text:

    uv run python scripts/update_ui_strings.py           refresh every language
    uv run python scripts/update_ui_strings.py --add fr  start a new language
    python scripts/update_ui_strings.py --check          what CI runs (no changes)
"""
import ast
import csv
from pathlib import Path
import re
import string
import sys

ROOT = Path(__file__).resolve().parents[1]
LANG_RE = re.compile(r'^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$')


def languages() -> list[str]:
    return sorted(p.parent.name for p in (ROOT / 'translations').glob('*/ui.csv'))


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def check() -> int:
    strings = set(collect())
    errors = 0
    for lang in languages():
        path = ROOT / 'translations' / lang / 'ui.csv'
        raw = path.read_bytes()
        if not LANG_RE.match(lang) or lang == 'en':
            print(f'ERROR translations/{lang}: not a language code (English needs no file)'); errors += 1
        if raw.startswith(b'\xef\xbb\xbf') or b'\r' in raw:
            print(f'ERROR {path.relative_to(ROOT)}: save as UTF-8 without BOM, LF line endings'); errors += 1
        with path.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        if not rows or rows[0] != ['source', 'translation']:
            print(f'ERROR {path.relative_to(ROOT)}: first line must be source,translation'); errors += 1
            continue
        missing = 0
        for line, row in enumerate(rows[1:], 2):
            where = f'{path.relative_to(ROOT)}:{line}'
            if len(row) != 2:
                print(f'ERROR {where}: expected 2 columns'); errors += 1
                continue
            src, text = row
            if src not in strings:
                print(f'ERROR {where}: {src!r} is not used by the program (run update_ui_strings.py)'); errors += 1
            elif not text:
                missing += 1
            else:
                try:
                    ok = fields(text) == fields(src)
                except ValueError:
                    ok = False
                if not ok:
                    print(f'ERROR {where}: keep the {{placeholders}} of the English text exactly: {sorted(fields(src))}')
                    errors += 1
        absent = strings - {r[0] for r in rows[1:] if r}
        print(f'{lang}: {len(strings) - missing - len(absent)}/{len(strings)} translated')
    errors += check_hud()
    print('OK' if not errors else f'{errors} problem(s)')
    return 1 if errors else 0


def check_hud() -> int:
    """translations/<lang>/hud.csv: police card labels, Chinese source -> translation."""
    errors = 0
    for path in sorted((ROOT / 'translations').glob('*/hud.csv')):
        rel = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        if not LANG_RE.match(path.parent.name):
            print(f'ERROR {rel}: folder is not a language code'); errors += 1
        if raw.startswith(b'\xef\xbb\xbf') or b'\r' in raw:
            print(f'ERROR {rel}: save as UTF-8 without BOM, LF line endings'); errors += 1
        with path.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
        if not rows or rows[0] != ['source', 'translation']:
            print(f'ERROR {rel}: first line must be source,translation'); errors += 1
            continue
        seen, count = set(), 0
        for line, row in enumerate(rows[1:], 2):
            where = f'{rel}:{line}'
            if not row or row[0].startswith('#'):
                continue
            if len(row) != 2:
                print(f'ERROR {where}: expected 2 columns (put text with commas in "quotes")'); errors += 1
                continue
            src, text = row
            if src in seen:
                print(f'ERROR {where}: {src!r} appears twice'); errors += 1
            seen.add(src)
            try:
                ok = fields(text) <= fields(src)
            except ValueError:
                ok = False
            if not ok:
                print(f'ERROR {where}: use only the {{placeholders}} of the source: {sorted(fields(src))}')
                errors += 1
            count += bool(text.strip())
        print(f'{path.parent.name}: {count} HUD labels')
    return errors


def collect() -> list[str]:
    found = []
    for path in sorted((ROOT / 'src').rglob('*.py')):
        tree = ast.parse(path.read_text('utf-8'))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'tr'
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                found.append(node.args[0].value)
    return list(dict.fromkeys(found))


def main():
    if '--check' in sys.argv:
        sys.exit(check())
    strings = collect()
    langs = languages()
    if '--add' in sys.argv:
        new = sys.argv[sys.argv.index('--add') + 1]
        if not LANG_RE.match(new):
            sys.exit(f'{new!r} is not a language code such as fr or pt-BR')
        langs = sorted(set(langs) | {new})
    for lang in langs:
        path = ROOT / 'translations' / lang / 'ui.csv'
        old = {}
        if path.is_file():
            with path.open(encoding='utf-8-sig', newline='') as f:
                old = {r['source']: r.get('translation', '') for r in csv.DictReader(f)}
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['source', 'translation'])
            for s in strings:
                w.writerow([s, old.get(s, '')])
        missing = sum(1 for s in strings if not old.get(s))
        print(f'{lang}: {len(strings)} strings, {missing} untranslated')


if __name__ == '__main__':
    main()
