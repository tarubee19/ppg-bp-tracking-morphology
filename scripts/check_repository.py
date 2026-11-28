"""Release checks: relative links, headline numbers, and nothing private or bulky in the tree.

Usage:  python scripts/check_repository.py   (exit code 1 on any problem)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1_000_000
DATA_SUFFIXES = {'.mat', '.parquet', '.npz', '.npy', '.h5', '.hdf5', '.zip', '.pkl'}
PRIVATE = {
    'private Drive path': re.compile(r'/content/drive|MyDrive/'),
    'PulseDB subject identifier': re.compile(r'\b(?:MIMIC|Vital)_p\d{6}\b'),
    'credential': re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY'),
    'email address': re.compile(r'[\w.+-]+@[\w-]+\.(?:com|org|edu|in)\b'),
}


def files():
    listed = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=ROOT, capture_output=True, text=True)
    if listed.returncode == 0 and listed.stdout:
        return [ROOT / f for f in listed.stdout.splitlines()]
    return [p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts]


def main():
    problems = []
    tracked = files()
    for p in tracked:
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix in DATA_SUFFIXES:
            problems.append(f'{rel}: data file type')
        if p.stat().st_size > MAX_BYTES:
            problems.append(f'{rel}: larger than {MAX_BYTES} bytes')
        if p.suffix == '.png' or rel == 'scripts/check_repository.py':
            continue
        text = p.read_text(errors='replace')
        for label, pattern in PRIVATE.items():
            if pattern.search(text):
                problems.append(f'{rel}: possible {label}')
        if p.suffix == '.md':
            for target in re.findall(r'\]\(([^)\s]+)\)', text):
                if target.startswith(('http', '#', 'mailto:')):
                    continue
                if not (p.parent / target.split('#')[0]).exists():
                    problems.append(f'{rel}: broken link {target}')

    results = json.loads((ROOT / 'results/tables/results.json').read_text())
    readme = (ROOT / 'README.md').read_text()
    for source in ('MIMIC', 'Vital'):
        table, diff = results['d_sbp']['table'][source], results['d_sbp']['M4_vs_M2'][source]
        for model in ('M0', 'M1', 'M2', 'M3', 'M4'):
            if f"{table[model]['mean']:.2f}" not in readme:
                problems.append(f'README: {source} {model} MAE missing or stale')
        if abs((table['M4']['mean'] - table['M2']['mean']) - diff['mean']) > 1e-9:
            problems.append(f'results: {source} paired difference does not match the model means')
        expected = f"{-diff['mean']:.2f} ({-diff['ci_high']:.2f} to {-diff['ci_low']:.2f})"
        if expected not in readme:
            problems.append(f'README: {source} reduction and CI should read {expected}')

    print(f'checked {len(tracked)} files')
    for line in problems:
        print('PROBLEM', line)
    print('OK' if not problems else f'{len(problems)} problem(s)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
