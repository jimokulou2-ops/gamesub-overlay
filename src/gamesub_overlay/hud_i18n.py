"""Translate the Chinese text of the upstream HUD (police card, caption prefixes) at display time.

The upstream QML and backend produce Simplified Chinese labels, and the QML also uses some of
those strings as comparison keys, so nothing is translated in the data. Instead hud_patch.py
wraps the QML *display* bindings in `gsTr.t(...)`, and this module answers those calls:

    zh-Hans   no translation (the unpatched QML is loaded)
    zh-Hant   OpenCC s2tw conversion of everything (+ translations/zh-Hant/hud.csv overrides)
    others    translations/<lang>/hud.csv, then translations/en/hud.csv, then English terms
              generated locally from the user's police metadata database (places, vehicles,
              clothing; never committed), then the Chinese text unchanged

hud.csv has two columns, `source` (Chinese) and `translation`. A source containing {name}
placeholders is a template: "{unit}在途" -> "{unit} en route"; {n} only matches digits, any
other name matches text that is translated recursively.
"""

import csv
from functools import lru_cache
import json
from pathlib import Path
import re
import sqlite3
import threading

from PySide6.QtCore import QObject, Signal, Slot

from . import paths

CJK = re.compile(r'[㐀-鿿]')
PLACEHOLDER = re.compile(r'\{(\w+)\}')
# Separators inside composed labels and how they read in a Latin-script language.
SEPARATORS = ((' · ', ' · '), ('，', ', '), ('、', ', '), ('；', '; '), ('：', ': '), ('/', '/'))
TERMS_FORMAT = 3
# Metadata slots / effect keys whose values are names (places, streets, units): shown title-cased.
PROPER_SLOT = re.compile(r'building|area|location|street|bridge|parking|compound|unit name|gang|place')
SMALL_WORDS = {'a', 'an', 'and', 'at', 'by', 'de', 'del', 'for', 'in', 'of', 'on', 'or', 'the', 'to'}
ACRONYMS = {'nw', 'ne', 'sw', 'se', 'vc', 'usa', 'fbi', 'atm', 'ii', 'iii'}
TERMS_FILE = 'police-terms.en.json'


class Dictionary:
    def __init__(self):
        self.exact: dict[str, str] = {}
        self.templates: list[tuple[re.Pattern, str, list[str]]] = []

    def __len__(self):
        return len(self.exact) + len(self.templates)

    def add(self, source: str, translation: str):
        # Trailing spaces are kept on purpose ("Radio: " is followed directly by the line).
        source, translation = source.strip(), translation.lstrip().rstrip('\r\n\t')
        if not source or source.startswith('#') or not translation.strip():
            return
        names = PLACEHOLDER.findall(source)
        if not names:
            self.exact[source] = translation
            return
        pattern, pos = '', 0
        for m in PLACEHOLDER.finditer(source):
            pattern += re.escape(source[pos:m.start()])
            pattern += r'(\d+)' if m.group(1) == 'n' else r'(.+?)'
            pos = m.end()
        pattern += re.escape(source[pos:])
        self.templates.append((re.compile(pattern), translation, names))
        # Longer literal parts first, so specific templates win over generic ones.
        self.templates.sort(key=lambda t: -len(PLACEHOLDER.sub('', t[0].pattern)))


def load_csv(path: Path) -> Dictionary:
    d = Dictionary()
    try:
        with open(path, encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                d.add(row.get('source') or '', row.get('translation') or '')
    except OSError:
        pass
    return d


def hud_csv(language: str) -> Path:
    return paths.ROOT / 'translations' / language / 'hud.csv'


# -- English terms from the user's own police metadata (built locally, cached) --------------
def _metadata_db(data_dir: Path) -> Path:
    return Path(data_dir) / 'police' / 'police-metadata.sqlite'


def _terms_stamp(db: Path) -> dict:
    st = db.stat()
    return {'format': TERMS_FORMAT, 'size': st.st_size, 'mtime': int(st.st_mtime)}


def build_terms(data_dir: Path) -> dict[str, str]:
    """Chinese -> English pairs that the metadata itself records (value_zh/value_en, xxx/xxxKey)."""
    from collections import Counter, defaultdict
    db_path = _metadata_db(data_dir)
    counts: dict[str, Counter] = defaultdict(Counter)
    proper: Counter = Counter()

    def keep(zh, en, weight, is_name=False):
        if (isinstance(zh, str) and isinstance(en, str) and CJK.search(zh) and en.strip()
                and not CJK.search(en)):
            zh = zh.strip()
            counts[zh][re.sub(r'^(a|an|the)\s+', '', en.strip(), flags=re.I)] += weight
            proper[zh] += weight if is_name else -weight

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str):
                    base = k[:-5] if k.endswith('Label') else k
                    for ek in (k + 'Key', base + 'Key', k + 'En', base + 'LabelEn'):
                        if ek != k:
                            keep(v, o.get(ek), 3, k.startswith('place'))
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    con = sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True)
    try:
        for (raw,) in con.execute('SELECT metadata_json FROM audio_metadata'):
            try:
                doc = json.loads(raw)
            except ValueError:
                continue
            for p in (doc.get('confirmed') or {}).get('parameters') or ():
                slot = str(p.get('slot_name', ''))
                if 'pronoun' not in slot:
                    keep(p.get('value_zh'), p.get('value_en'), 1, bool(PROPER_SLOT.search(slot)))
            walk((doc.get('ui_annotation') or {}).get('effects') or ())
    finally:
        con.close()
    out = {}
    for zh, c in counts.items():
        en = c.most_common(1)[0][0].replace('_', ' ')   # the caller capitalises the label
        out[zh] = title_case(en) if proper[zh] > 0 else en
    return out


def title_case(text: str) -> str:
    """'fabiola's unisex salon on nw 7th ave' -> 'Fabiola's Unisex Salon on NW 7th Ave'."""
    words = text.split(' ')
    for i, w in enumerate(words):
        if w.lower() in ACRONYMS:
            words[i] = w.upper()
        elif w and w.islower() and (i == 0 or w not in SMALL_WORDS):
            words[i] = w[0].upper() + w[1:]
    return ' '.join(words)


def load_or_build_terms(data_dir: Path) -> dict[str, str]:
    db = _metadata_db(data_dir)
    if not db.is_file():
        return {}
    cache = Path(data_dir) / 'languages' / TERMS_FILE
    stamp = _terms_stamp(db)
    try:
        doc = json.loads(cache.read_text('utf-8'))
        if doc.get('stamp') == stamp:
            return doc['terms']
    except (OSError, ValueError, KeyError):
        pass
    terms = build_terms(data_dir)
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_suffix('.tmp')
    tmp.write_text(json.dumps({'stamp': stamp, 'terms': terms}, ensure_ascii=False), 'utf-8')
    tmp.replace(cache)
    return terms


# -- translator ----------------------------------------------------------------------------
class Translator:
    """Pure-Python part, also used for Traditional Chinese captions."""

    def __init__(self, language: str, terms: dict[str, str] | None = None):
        self.language = language
        self.opencc = None
        self.dicts: list[Dictionary] = []
        self.terms: dict[str, str] = terms or {}
        self.unknown: set[str] = set()
        self._cache: dict[str, str] = {}
        self._lock = threading.Lock()
        if language == 'zh-Hans':
            return
        if language == 'zh-Hant':
            from opencc import OpenCC
            self.opencc = OpenCC('s2tw')
            self.dicts = [load_csv(hud_csv('zh-Hant'))]
            return
        self.dicts = [load_csv(hud_csv(language))]
        if language != 'en':
            self.dicts.append(load_csv(hud_csv('en')))
        self._segment_keys()

    @property
    def active(self) -> bool:
        return self.language != 'zh-Hans'

    def set_terms(self, terms: dict[str, str]):
        with self._lock:
            self.terms = terms
            self._cache.clear()
            self._segment_keys()

    def _segment_keys(self):
        keys = {k for d in self.dicts for k in d.exact} | set(self.terms)
        self._seg = {k for k in keys if len(k) >= 2}
        self._seg_max = max((len(k) for k in self._seg), default=0)

    def translate(self, text: str) -> str:
        if not text or not self.active or not CJK.search(text):
            return text
        hit = self._cache.get(text)
        if hit is not None:
            return hit
        if self.opencc is not None:
            out = self._lookup(text) or self.opencc.convert(text)
        else:
            out = self._translate(text.strip(), 0)
            if out is None:
                self.unknown.add(text)
                out = text
            elif out[:1].islower():
                out = out[:1].upper() + out[1:]
        if len(self._cache) > 20000:
            self._cache.clear()
        self._cache[text] = out
        return out

    def _lookup(self, text: str) -> str | None:
        for d in self.dicts:
            if text in d.exact:
                return d.exact[text]
        return None

    def _translate(self, text: str, depth: int) -> str | None:
        if not text:
            return ''
        if not CJK.search(text):
            return text
        if depth > 6:
            return None
        found = self._lookup(text)
        if found is not None:
            return found
        if text in self.terms:
            return self.terms[text]
        if text.endswith('。'):
            inner = self._translate(text[:-1], depth + 1)
            return None if inner is None else inner.rstrip('.') + '.'
        for open_, close in (('（', '）'), ('(', ')')):
            if text.endswith(close) and open_ in text:
                head, tail = text[:-1].split(open_, 1)
                a, b = self._translate(head.strip(), depth + 1), self._translate(tail.strip(), depth + 1)
                if a is not None and b is not None:
                    return f'{a} ({b})'
        for d in self.dicts:
            for pattern, target, names in d.templates:
                m = pattern.fullmatch(text)
                if not m:
                    continue
                values = {}
                for name, value in zip(names, m.groups()):
                    if name == 'n':
                        values[name] = value
                    else:
                        values[name] = self._translate(value, depth + 1)
                        if values[name] is None:
                            break
                else:
                    return target.format(**values)
        for sep, latin in SEPARATORS:
            if sep in text:
                parts = [self._translate(p.strip(), depth + 1) for p in text.split(sep)]
                if all(p is not None for p in parts):
                    if latin == ' · ':     # each side of a "·" is a label of its own
                        parts = [p[:1].upper() + p[1:] for p in parts]
                    return latin.join(p for p in parts if p)
                return None
        return self._segment(text)

    def _segment(self, text: str) -> str | None:
        """Split a concatenation such as 亮橙色消防服外套 into known terms (longest match, all of it)."""
        n = len(text)
        best: list = [None] * (n + 1)
        best[n] = []
        for i in range(n - 1, -1, -1):
            for j in range(min(n, i + self._seg_max), i + 1, -1):
                piece = text[i:j]
                if piece in self._seg and best[j] is not None:
                    word = self._lookup(piece) or self.terms.get(piece)
                    best[i] = [word] + best[j]
                    break
            if best[i] is None and not CJK.search(text[i]):
                j = i
                while j < n and not CJK.search(text[j]):
                    j += 1
                if best[j] is not None:
                    best[i] = [text[i:j].strip()] + best[j]
        if best[0] is None:
            return None
        return ' '.join(w for w in best[0] if w)


class HudTranslator(QObject):
    """The `gsTr` object the patched QML calls: gsTr.t(value) returns the value translated."""
    termsReady = Signal()

    def __init__(self, language: str, data_dir: str | None = None, parent=None):
        super().__init__(parent)
        self.core = Translator(language)
        self.language = language
        self.data_dir = data_dir
        if self.core.active and self.core.opencc is None and data_dir:
            threading.Thread(target=self._load_terms, daemon=True).start()

    def _load_terms(self):
        try:
            terms = load_or_build_terms(Path(self.data_dir))
        except (OSError, sqlite3.Error, ValueError):
            return
        if terms:
            self.core.set_terms(terms)
            self.termsReady.emit()

    @Slot('QVariant', result='QVariant')
    def t(self, value):
        return self.core.translate(value) if isinstance(value, str) else value

    def save_unknown(self, path: Path):
        """Untranslated labels seen this session, to help translators."""
        if not self.core.unknown:
            return
        try:
            old = set(path.read_text('utf-8').splitlines()) if path.is_file() else set()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('\n'.join(sorted(old | self.core.unknown)) + '\n', 'utf-8')
        except OSError:
            pass


@lru_cache(maxsize=1)
def traditional():
    """Translator used to show Simplified-only captions (pedestrians, police) in Traditional Chinese."""
    return Translator('zh-Hant')
