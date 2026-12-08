"""Community subtitle language packs.

A compiled pack lives next to the upstream database:

    <GameSub>/languages/<code>/pack.json
    <GameSub>/languages/<code>/<library>.subtitles.sqlite

pack.json:
    {"format": 1, "language": "es", "libraries": {
        "radio": {"resource_id": "radio", "audio_revision": "...", "subtitles": "radio.subtitles.sqlite",
                  "cues": 1234, "translated": 1200}, ...}}

Each SQLite file has the upstream subtitle schema and copies the upstream resource_id and
audio_revision, so the unmodified backend accepts it. A library whose upstream database has
since changed (different audio_revision) is skipped and its lines are shown in English.
"""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

PACK_FORMAT = 1


def _meta(db_path: Path) -> dict:
    try:
        with closing(sqlite3.connect(db_path.as_uri() + '?mode=ro', uri=True)) as db:
            return dict(db.execute('SELECT key, value FROM meta'))
    except sqlite3.Error:
        return {}


def upstream_subtitles(data_dir: Path) -> dict[str, Path]:
    """resource id -> the upstream Simplified Chinese subtitle database of that resource."""
    try:
        doc = json.loads((data_dir / 'resources.json').read_text('utf-8'))
    except (OSError, ValueError):
        return {}
    out = {}
    for row in doc.get('resources', []):
        subs = row.get('subtitles')
        if isinstance(subs, dict):
            subs = subs.get('zh-Hans') or subs.get('default')
        if isinstance(subs, str):
            out[row['id']] = data_dir / subs
    return out


def installed_pack(data_dir: Path, language: str) -> dict | None:
    """The usable part of an installed pack: {library: {..., 'path': Path}}; None if nothing usable."""
    root = data_dir / 'languages' / language
    try:
        pack = json.loads((root / 'pack.json').read_text('utf-8'))
    except (OSError, ValueError):
        return None
    if pack.get('format') != PACK_FORMAT or pack.get('language') != language:
        return None
    upstream = upstream_subtitles(data_dir)
    usable = {}
    for library, entry in (pack.get('libraries') or {}).items():
        path = root / str(entry.get('subtitles', ''))
        rid = entry.get('resource_id')
        if not path.is_file() or rid not in upstream:
            continue
        if _meta(upstream[rid]).get('audio_revision') != entry.get('audio_revision'):
            continue  # stale: upstream audio changed since the pack was built
        usable[library] = dict(entry, path=path)
    return usable or None


def libraries_with_language(data_dir: Path, language: str) -> set[str]:
    """User-facing libraries whose upstream resources ship subtitles in `language` (e.g. zh-Hant)."""
    from .config import LIBRARY_RESOURCES
    try:
        doc = json.loads((Path(data_dir) / 'resources.json').read_text('utf-8'))
    except (OSError, ValueError):
        return set()
    ids = {row.get('id') for row in doc.get('resources', [])
           if isinstance(row.get('subtitles'), dict) and language in row['subtitles']}
    return {lib for lib, rids in LIBRARY_RESOURCES.items() if ids & set(rids)}
