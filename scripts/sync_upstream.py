"""Copy the GameSub recognition backend, native sources and HUD from upstream, unmodified.

Usage:
    python scripts/sync_upstream.py                 # latest main of the default upstream
    python scripts/sync_upstream.py --ref <commit>  # pin a specific commit
    python scripts/sync_upstream.py --source <local checkout>

Everything under upstream/ is replaced wholesale and must never be edited by hand:
our own code lives in src/ and adapts to upstream instead of patching it.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'upstream'
DEFAULT_REPO = 'https://github.com/liusihang/Veyra-LocalizationPlus.git'

# upstream path -> destination below upstream/
MAPPING = {
    'scripts/gamesub': 'gamesub',      # python/ backend, native/ C++, tests/, upstream tooling
    'qml/Veyra/overlay': 'hud',        # Qt Quick HUD (Hud.qml entry, fonts, layout editor)
    'LICENSE': 'LICENSE',
}


def git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=cwd, check=True, text=True,
                          capture_output=True).stdout.strip()


def copy(source, ref):
    if DEST.exists():
        shutil.rmtree(DEST)
    files = 0
    for src_rel, dst_rel in MAPPING.items():
        src, dst = source / src_rel, DEST / dst_rel
        if not src.exists():
            raise SystemExit(f'upstream path missing: {src_rel}')
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            files += sum(1 for p in dst.rglob('*') if p.is_file())
        else:
            shutil.copy2(src, dst)
            files += 1
    info = dict(
        repository=git('remote', 'get-url', 'origin', cwd=source) if (source / '.git').exists() else str(source),
        commit=ref,
        commit_date=git('log', '-1', '--format=%cI', ref, cwd=source),
        subject=git('log', '-1', '--format=%s', ref, cwd=source),
        mapping=MAPPING,
        files=files,
    )
    (DEST / 'UPSTREAM.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(f"upstream/ <- {info['repository']} @ {ref[:12]} ({files} files)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo', default=DEFAULT_REPO)
    p.add_argument('--ref', default='main')
    p.add_argument('--source', type=Path, help='use an existing local checkout instead of cloning')
    a = p.parse_args()
    if a.source:
        copy(a.source.resolve(), git('rev-parse', a.ref, cwd=a.source))
        return
    with tempfile.TemporaryDirectory() as tmp:
        checkout = Path(tmp) / 'src'
        git('clone', '--quiet', '--filter=blob:none', '--no-checkout', a.repo, str(checkout))
        git('sparse-checkout', 'set', '--no-cone', *[f'/{k}' for k in MAPPING], cwd=checkout)
        git('checkout', '--quiet', a.ref, cwd=checkout)
        copy(checkout, git('rev-parse', 'HEAD', cwd=checkout))


if __name__ == '__main__':
    main()
