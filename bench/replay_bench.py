"""Measure the CPU and memory cost of the full four-library GameSub backend.

Runs upstream's real-time replay harness (gamesub/replay_grouped_worker.py) on a WAV file
as a child process and samples the whole process tree (including the separate police
discovery process) with psutil.

    uv run python bench/replay_bench.py --resources D:/gamesub-overlay-data/GameSub/resources.json \
        --audio recording.wav --seconds 60 [--label name] [--env GAMESUB_POLICE_FAST_SCAN=0]

Writes bench/results/<label>.json and prints a summary. CPU is reported in "cores"
(1.0 = one logical core fully busy) and as a share of the whole machine.
"""

import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / 'upstream' / 'gamesub'
NATIVE = ROOT / 'native-bin'


def tree(proc):
    try:
        return [proc, *proc.children(recursive=True)]
    except psutil.NoSuchProcess:
        return []


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--resources', type=Path, required=True)
    p.add_argument('--audio', type=Path, required=True)
    p.add_argument('--start', type=float, default=0)
    p.add_argument('--seconds', type=float, default=60)
    p.add_argument('--label', default=None)
    p.add_argument('--interval', type=float, default=0.5)
    p.add_argument('--env', action='append', default=[], help='extra KEY=VALUE for the backend')
    p.add_argument('--only', default=None,
                   help='comma-separated resource ids to keep enabled (writes a temporary manifest next to the original)')
    a = p.parse_args()
    manifest = a.resources
    if a.only:
        keep = set(a.only.split(','))
        doc = json.loads(a.resources.read_text('utf-8'))
        for row in doc['resources']:
            row['enabled'] = row['id'] in keep
        manifest = a.resources.with_name(f'.bench-{os.getpid()}.json')
        manifest.write_text(json.dumps(doc, ensure_ascii=False), 'utf-8')

    label = a.label or a.audio.stem
    out_dir = ROOT / 'bench' / 'results'
    out_dir.mkdir(parents=True, exist_ok=True)
    report = out_dir / f'{label}.replay.json'

    env = dict(os.environ)
    env['PYTHONPATH'] = str(UPSTREAM / 'python')
    if (NATIVE / 'gamesub_compat.dll').is_file():
        env['GAMESUB_COMPAT_LIBRARY'] = str(NATIVE / 'gamesub_compat.dll')
        env['GAMESUB_STREAM_NATIVE_DLL'] = str(NATIVE / 'gs_stream_native.dll')
    for item in a.env:
        key, _, value = item.partition('=')
        env[key] = value

    cmd = [sys.executable, str(UPSTREAM / 'replay_grouped_worker.py'),
           '--module-root', str(UPSTREAM / 'python'), '--resources', str(manifest),
           '--audio', str(a.audio), '--start', str(a.start), '--seconds', str(a.seconds),
           '--output', str(report)]
    cores = psutil.cpu_count()
    t0 = time.perf_counter()
    child = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             encoding='utf-8', errors='replace')
    root = psutil.Process(child.pid)
    seen = {}
    samples = []
    while child.poll() is None:
        procs = tree(root)
        cpu = rss = private = 0.0
        for proc in procs:
            try:
                if proc.pid not in seen:
                    seen[proc.pid] = proc
                    proc.cpu_percent(None)
                    continue
                proc = seen[proc.pid]
                cpu += proc.cpu_percent(None)
                mem = proc.memory_full_info()
                rss += mem.rss
                private += getattr(mem, 'private', mem.uss)
            except psutil.NoSuchProcess:
                pass
        samples.append(dict(t=time.perf_counter()-t0, cores=cpu/100, rss_mb=rss/2**20,
                            private_mb=private/2**20, processes=len(procs)))
        time.sleep(a.interval)
    stdout, stderr = child.communicate()
    if manifest != a.resources:
        manifest.unlink(missing_ok=True)
    wall = time.perf_counter()-t0
    if child.returncode:
        print(stderr[-4000:], file=sys.stderr)

    result = json.loads(stdout.strip().splitlines()[-1]) if stdout.strip() else {}
    startup = result.get('startup_ms', 0)/1000
    # Steady state: from audio start (after startup plus a 3 s warm-up) to the end of the audio.
    steady = [s for s in samples if startup+3 <= s['t'] <= startup+a.seconds]
    def stats(key, rows):
        values = [r[key] for r in rows] or [0]
        return dict(mean=round(statistics.fmean(values), 3), p95=round(sorted(values)[int(.95*(len(values)-1))], 3),
                    max=round(max(values), 3))
    summary = dict(
        label=label, audio=str(a.audio), only=a.only, seconds=a.seconds, extra_env=a.env, logical_cores=cores,
        cpu_model=os.environ.get('PROCESSOR_IDENTIFIER', ''), returncode=child.returncode,
        wall_s=round(wall, 1), startup_s=round(startup, 2),
        steady_cores=stats('cores', steady),
        steady_machine_percent=round(stats('cores', steady)['mean']/cores*100, 1),
        steady_rss_mb=stats('rss_mb', steady), steady_private_mb=stats('private_mb', steady),
        peak_rss_mb=round(max((s['rss_mb'] for s in samples), default=0)),
        peak_private_mb=round(max((s['private_mb'] for s in samples), default=0)),
        max_processes=max((s['processes'] for s in samples), default=0),
        per_channel=result.get('summary'), caption_ids=result.get('caption_ids'),
        failures=result.get('failures'),
    )
    (out_dir / f'{label}.bench.json').write_text(
        json.dumps(dict(summary=summary, samples=samples), ensure_ascii=False, indent=2)+'\n', 'utf-8')
    brief = {k: v for k, v in summary.items() if k != 'per_channel'}
    brief['per_channel'] = {c: dict(queries=v['queries'], mean_ms=round(v['mean_ms'], 1), max_ms=round(v['max_ms'], 1),
                                    discoveries=len(v['discoveries']))
                            for c, v in (summary['per_channel'] or {}).items()}
    print(json.dumps(brief, ensure_ascii=False, indent=2))
    return child.returncode


if __name__ == '__main__':
    sys.exit(main())
