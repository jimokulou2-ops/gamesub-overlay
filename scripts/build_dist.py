"""Build the portable Windows release: dist/GameSubOverlay/ and dist/GameSubOverlay-<version>-win64.zip.

    uv run python scripts/build_dist.py            # needs native-bin/ (scripts/build_native.ps1) and CMake + MSVC

Layout of the result (paths.ROOT is the top folder, exactly as in a source checkout):

    GameSubOverlay.exe          no-console launcher (launcher/), starts runtime\\pythonw.exe -m gamesub_overlay
    runtime/                    CPython 3.12 (the uv-managed build the project is tested with) + site-packages
    src/gamesub_overlay/        this project
    upstream/                   vendored backend and HUD, unmodified
    native-bin/                 recognition DLLs + the VC++ runtime they need
    translations/, assets/      community translations, icon
    README.txt, LICENSE, NOTICE.md

The runtime has a python312._pth, so it never looks at the user's own Python, PYTHONPATH or user site.
"""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PYTHON = '3.12.13'

# Parts of the runtime and of the wheels the overlay never uses (globs relative to their folder).
RUNTIME_DROP = ['Scripts', 'include', 'libs', 'tcl', 'Lib/idlelib', 'Lib/tkinter', 'Lib/turtledemo', 'Lib/ensurepip',
                'Lib/lib2to3', 'Lib/pydoc_data', 'Lib/test', 'Lib/venv', 'Lib/EXTERNALLY-MANAGED',
                'DLLs/_tkinter.pyd', 'DLLs/tcl*.dll', 'DLLs/tk*.dll', 'DLLs/_test*.pyd', 'DLLs/*.lib']
PYSIDE_DROP = [
    '*.exe', 'doc', 'glue', 'include', 'metatypes', 'scripts', 'support', 'typesystems', 'opengl32sw.dll',
    'Qt6Designer*.dll', 'Qt6Help.dll', 'Qt6LabsStyleKit*.dll', 'Qt6LabsWavefrontMesh.dll', 'Qt6Lottie*.dll',
    'Qt6QmlCompiler.dll', 'Qt6QmlDesignSupport.dll', 'Qt6QuickControls2*.dll', 'Qt6QuickDialogs2*.dll',
    'Qt6QuickTemplates2.dll', 'Qt6QuickTest.dll', 'Qt6QuickTimeline*.dll', 'Qt6QuickVectorImage*.dll',
    'Qt6QuickShapesDesignHelpers.dll', 'Qt6QuickParticles.dll', 'Qt6Test.dll', 'Qt6UiTools.dll', 'Qt6Sql.dll',
    'Qt6PrintSupport.dll', 'Qt6OpenGLWidgets.dll', 'Qt6QuickWidgets.dll', 'Qt6SvgWidgets.dll',
    'vcamp140.dll', 'vccorlib140.dll',
    'QtDesigner.pyd', 'QtHelp.pyd', 'QtLabsStyleKit.pyd', 'QtQuickControls2.pyd', 'QtQuickTest.pyd', 'QtSql.pyd',
    'QtTest.pyd', 'QtUiTools.pyd', 'QtPrintSupport.pyd', 'QtOpenGLWidgets.pyd', 'QtQuickWidgets.pyd',
    'QtSvgWidgets.pyd',
    'plugins/designer', 'plugins/sqldrivers', 'plugins/qmltooling',
    'qml/Qt/labs', 'qml/QtTest', 'qml/QtQuick/Controls', 'qml/QtQuick/Dialogs', 'qml/QtQuick/NativeStyle',
    'qml/QtQuick/Particles', 'qml/QtQuick/Pdf', 'qml/QtQuick/Scene2D', 'qml/QtQuick/Scene3D',
    'qml/QtQuick/VirtualKeyboard', 'qml/QtQuick/Timeline', 'qml/QtQuick/LocalStorage', 'qml/QtQuick/VectorImage',
    'qml/QtQuick/Templates', 'qml/QtQuick/tooling',
]
KEEP_QT_TRANSLATIONS = ('qtbase_zh_CN.qm', 'qtbase_zh_TW.qm', 'qtbase_es.qm')
APP_FILES = ['src/gamesub_overlay', 'upstream/gamesub/python', 'upstream/hud', 'upstream/UPSTREAM.json',
             'translations', 'assets/icon.ico', 'LICENSE', 'NOTICE.md']


def run(*cmd, **kw):
    print('>', ' '.join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def drop(base: Path, patterns):
    for pattern in patterns:
        for path in base.glob(pattern):
            shutil.rmtree(path) if path.is_dir() else path.unlink()


def ignore_junk(_dir, names):
    return [n for n in names if n in ('__pycache__', 'tests', 'test') or n.endswith(('.pyc', '.pyi'))]


def version() -> str:
    text = (ROOT / 'src' / 'gamesub_overlay' / '__init__.py').read_text('utf-8')
    return re.search(r"__version__ = '([^']+)'", text).group(1)


def find_python() -> Path:
    found = subprocess.run(['uv', 'python', 'find', '--system', '--managed-python', PYTHON], capture_output=True, text=True)
    if found.returncode:
        run('uv', 'python', 'install', PYTHON)
        found = subprocess.run(['uv', 'python', 'find', '--system', '--managed-python', PYTHON], capture_output=True, text=True,
                               check=True)
    return Path(found.stdout.strip()).resolve().parent


def vc_runtime() -> list[Path]:
    """msvcp140/vcruntime140 from the Visual Studio redist folder (the native DLLs import them)."""
    roots = [os.environ.get('VCToolsRedistDir', '')]
    roots += [str(p) for base in (Path('C:/Program Files/Microsoft Visual Studio'),
                                  Path('C:/Program Files (x86)/Microsoft Visual Studio'), Path('E:/VS'))
              if base.is_dir() for p in base.glob('*/*/VC/Redist/MSVC/*')]
    roots += [str(p) for p in Path('E:/VS').glob('*/VC/Redist/MSVC/*')] if Path('E:/VS').is_dir() else []
    for root in roots:
        for crt in sorted(Path(root).glob('x64/Microsoft.VC14*.CRT'), reverse=True) if root else ():
            files = [crt / n for n in ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')]
            if all(f.is_file() for f in files):
                return files
    sys.exit('VC++ runtime not found: run from a Visual Studio developer prompt or set VCToolsRedistDir')


def build_launcher(app_version: str) -> Path:
    build = ROOT / 'build' / 'launcher'
    run('cmake', '-S', ROOT / 'launcher', '-B', build, '-A', 'x64', f'-DAPP_VERSION={app_version}')
    run('cmake', '--build', build, '--config', 'Release')
    return build / 'Release' / 'GameSubOverlay.exe'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=ROOT / 'dist')
    ap.add_argument('--no-zip', action='store_true')
    a = ap.parse_args()
    app_version = version()
    for dll in ('gamesub_compat.dll', 'gs_stream_native.dll'):
        if not (ROOT / 'native-bin' / dll).is_file():
            sys.exit(f'native-bin/{dll} is missing: run scripts/build_native.ps1 first')

    dist = a.out / 'GameSubOverlay'
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)

    # 1. Python runtime
    runtime = dist / 'runtime'
    shutil.copytree(find_python(), runtime, ignore=ignore_junk)
    drop(runtime, RUNTIME_DROP)
    site = runtime / 'Lib' / 'site-packages'
    if site.exists():
        shutil.rmtree(site)
    site.mkdir()
    (runtime / 'python312._pth').write_text('\n'.join([
        'python312.zip', 'DLLs', 'Lib', 'Lib/site-packages', '../src', '../upstream/gamesub/python', 'import site',
        '']), 'utf-8')

    # 2. Locked dependencies (exactly the versions in uv.lock), binary wheels only
    requirements = ROOT / 'build' / 'requirements.txt'
    requirements.parent.mkdir(exist_ok=True)
    run('uv', 'export', '--frozen', '--no-dev', '--no-emit-project', '--no-header', '-o', requirements, cwd=ROOT)
    run('uv', 'pip', 'install', '--python', runtime / 'python.exe', '--target', site,
        '--require-hashes', '-r', requirements)
    drop(site / 'PySide6', PYSIDE_DROP)
    for qm in (site / 'PySide6' / 'translations').glob('*.qm'):
        if qm.name not in KEEP_QT_TRANSLATIONS:
            qm.unlink()
    for pkg in ('numpy', 'scipy'):
        for tests in [p for p in (site / pkg).rglob('tests') if p.is_dir()]:
            shutil.rmtree(tests, ignore_errors=True)
    for junk in list(site.rglob('*.pyi')) + [p for p in site.rglob('__pycache__') if p.is_dir()]:
        shutil.rmtree(junk) if junk.is_dir() else junk.unlink()
    drop(site, ['bin'])

    # 3. Application files
    for rel in APP_FILES:
        src, dst = ROOT / rel, dist / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=ignore_junk)
        else:
            shutil.copy2(src, dst)
    (dist / 'translations' / 'README.md').unlink(missing_ok=True)   # contributor guide, see GitHub
    native = dist / 'native-bin'
    native.mkdir()
    for dll in ('gamesub_compat.dll', 'gs_stream_native.dll'):
        shutil.copy2(ROOT / 'native-bin' / dll, native / dll)
    for dll in vc_runtime():
        shutil.copy2(dll, native / dll.name)
    shutil.copy2(build_launcher(app_version), dist / 'GameSubOverlay.exe')
    readme = (ROOT / 'packaging' / 'README.txt').read_text('utf-8').replace('{version}', app_version)
    (dist / 'README.txt').write_text(readme.replace('\n', '\r\n'), 'utf-8-sig')

    # 4. Precompile so the first start is quick even from a read-only folder
    run(runtime / 'python.exe', '-m', 'compileall', '-q', '-j', '0', '-x', r'[\\/]tests?[\\/]',
        runtime / 'Lib', dist / 'src', dist / 'upstream' / 'gamesub' / 'python')

    size = sum(f.stat().st_size for f in dist.rglob('*') if f.is_file())
    print(f'{dist}: {size / 2**20:.0f} MB, {sum(1 for _ in dist.rglob("*"))} files')
    if a.no_zip:
        return
    archive = a.out / f'GameSubOverlay-{app_version}-win64.zip'
    archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(dist.rglob('*')):
            if f.is_file():
                z.write(f, f.relative_to(a.out).as_posix())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (a.out / f'{archive.name}.sha256').write_text(f'{digest}  {archive.name}\n', 'ascii')
    print(f'{archive}: {archive.stat().st_size / 2**20:.0f} MB, sha256 {digest}')


if __name__ == '__main__':
    main()
