"""Interface translations.

Source strings in the code are English. Each language has translations/<code>/ui.csv with
two columns, `source` and `translation`; a missing or empty translation falls back to English.
Contributors only edit those CSV files (see translations/README.md).
"""

import csv

from . import paths

LANGUAGES = {          # code -> name shown in the language menu (always in its own language)
    'zh-Hans': '简体中文',
    'zh-Hant': '繁體中文',
    'en': 'English',
    'es': 'Español',
}
SUBTITLE_LANGUAGES = ('zh-Hans', 'zh-Hant', 'en', 'es')

_table: dict[str, str] = {}
_current = 'en'


def system_language() -> str:
    """Map the Windows display language to one of LANGUAGES (Chinese variants by region)."""
    from PySide6.QtCore import QLocale
    locale = QLocale.system()
    name = locale.name()                       # e.g. zh_CN, zh_TW, es_ES, en_US
    if locale.language() == QLocale.Language.Chinese:
        if locale.script() == QLocale.Script.TraditionalChineseScript or name in ('zh_TW', 'zh_HK', 'zh_MO'):
            return 'zh-Hant'
        return 'zh-Hans'
    code = name.split('_')[0]
    return code if code in LANGUAGES else 'en'


def load_table(code: str) -> dict[str, str]:
    path = paths.ROOT / 'translations' / code / 'ui.csv'
    table = {}
    try:
        with path.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                source, text = row.get('source') or '', (row.get('translation') or '').strip()
                if source and text:
                    table[source] = text
    except OSError:
        pass
    return table


def set_language(code: str) -> str:
    global _table, _current
    _current = code if code in LANGUAGES else 'en'
    _table = {} if _current == 'en' else load_table(_current)
    return _current


def current() -> str:
    return _current


def tr(source: str, **values) -> str:
    text = _table.get(source, source)
    if values:
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):
            return source.format(**values)
    return text
