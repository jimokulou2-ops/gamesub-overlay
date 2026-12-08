"""Tell the user when a newer release is on GitHub. Nothing is downloaded or replaced."""

import json
import re
import urllib.request

from . import __version__

REPOSITORY = 'jimokulou2-ops/gamesub-overlay'
RELEASES_PAGE = f'https://github.com/{REPOSITORY}/releases'
API = f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=30'
APP_TAG = re.compile(r'^v\d+(\.\d+)*$')
CHECK_EVERY_S = 20 * 3600


def version_tuple(text: str) -> tuple[int, ...]:
    """'v0.2.10' -> (0, 2, 10); pre-release suffixes are ignored."""
    m = re.match(r'v?(\d+(?:\.\d+)*)', (text or '').strip())
    return tuple(int(x) for x in m.group(1).split('.')) if m else ()


def latest_release(timeout: float = 10) -> tuple[str, str] | None:
    """(version, page URL) of the newest published app release, or None if unknown/offline.

    The repository's releases also hold database copies (tags localizationplus-db-*), so the
    list is filtered to v<version> tags instead of trusting GitHub's "latest" flag.
    """
    request = urllib.request.Request(API, headers={'Accept': 'application/vnd.github+json',
                                                   'User-Agent': f'GameSubOverlay/{__version__}'})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            releases = json.load(response)
    except (OSError, ValueError):
        return None
    best = None
    for doc in releases if isinstance(releases, list) else ():
        tag = str(doc.get('tag_name') or '')
        if doc.get('draft') or doc.get('prerelease') or not APP_TAG.match(tag):
            continue
        if best is None or version_tuple(tag) > version_tuple(best[0]):
            best = (tag.lstrip('v'), str(doc.get('html_url') or RELEASES_PAGE))
    return best


def newer_release(timeout: float = 10) -> tuple[str, str] | None:
    found = latest_release(timeout)
    if found and version_tuple(found[0]) > version_tuple(__version__):
        return found
    return None
