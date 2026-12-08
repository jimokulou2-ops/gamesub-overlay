"""Collect every tr('...') string from src/ and refresh translations/<lang>/ui.csv.

Existing translations are kept, new strings are added with an empty translation,
strings no longer used are dropped.  Run after changing interface text:

    uv run python scripts/update_ui_strings.py
"""
import ast
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGS = ('zh-Hans', 'zh-Hant', 'es')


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
    strings = collect()
    for lang in LANGS:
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
