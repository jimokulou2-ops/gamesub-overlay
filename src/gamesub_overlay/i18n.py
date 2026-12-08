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
    return code if code in ui_languages() else 'en'


def ui_languages() -> dict[str, str]:
    """LANGUAGES plus any language a contributor added as translations/<code>/ui.csv."""
    found = {p.parent.name for p in (paths.ROOT / 'translations').glob('*/ui.csv')}
    return {**LANGUAGES, **{code: language_name(code) for code in sorted(found - set(LANGUAGES))}}


def language_name(code: str) -> str:
    """Name of a language in that language (for codes contributors add beyond LANGUAGES)."""
    if code in LANGUAGES:
        return LANGUAGES[code]
    from PySide6.QtCore import QLocale
    name = QLocale(code.replace('-', '_')).nativeLanguageName()
    return f'{name[:1].upper()}{name[1:]}' if name else code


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
    _current = code if code in ui_languages() else 'en'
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


_QT_LOCALES = {'zh-Hans': 'zh_CN', 'zh-Hant': 'zh_TW'}
_qt_translator = None


def install_qt_translations(app, code: str | None = None):
    """Translate Qt's own dialog buttons (OK, Cancel...) into the interface language when Qt ships it."""
    global _qt_translator
    from PySide6.QtCore import QLibraryInfo, QTranslator
    if _qt_translator is not None:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    code = code or _current
    if code == 'en':
        return
    translator = QTranslator()
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f'qtbase_{_QT_LOCALES.get(code, code.replace("-", "_"))}', folder):
        app.installTranslator(translator)
        _qt_translator = translator
