"""End-to-end AL AOT vs an independent C++ AOT oracle. No JIT required."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, expected=0, timeout=90, data=None):
    result = subprocess.run([str(a) for a in args], input=data, capture_output=True, text=True, timeout=timeout)
    if result.returncode != expected:
        raise AssertionError(f"{args}: expected exit {expected}, got {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--alc', required=True)
    parser.add_argument('--cxx', default=os.getenv('CXX', 'g++'))
    args = parser.parse_args()
    alc = Path(args.alc).resolve()
    suffix = '.exe' if os.name == 'nt' else ''
    demo = ROOT / 'examples' / 'stress_demo'
    with tempfile.TemporaryDirectory(prefix='al-cross-') as tmp:
        tmp = Path(tmp)
        oracle = tmp / ('oracle' + suffix)
        run([args.cxx, '-std=c++20', '-O2', demo / 'oracle.cpp', '-o', oracle])

        def build(src, name, profile):
            cpp = tmp / f'{name}.cpp'
            binary = tmp / (name + suffix)
            run([alc, 'emit', src, f'--{profile}', '-o', cpp])
            run([args.cxx, '-std=c++20', '-O2', cpp, '-o', binary])
            return binary

        common = [sys.executable, ROOT / 'tools/stress.py', '--oracle', oracle,
                  '--generator', demo / 'generator.py', '--shrink', 'array']
        for profile in ('debug', 'release'):
            candidate = build(ROOT / 'examples/kadane.al', f'kadane-{profile}', profile)
            out = tmp / f'correct-{profile}'
            msg = run(common + ['--candidate', candidate, '--seed', '1', '--trials', '10', '--out', out])
            assert 'PASS 10 trials' in msg and not out.exists(), msg
        bad = build(demo / 'buggy.al', 'buggy', 'release')
        out = tmp / 'counterexample'
        msg = run(common + ['--candidate', bad, '--seed', '32', '--trials', '1', '--out', out], expected=1)
        meta = json.loads((out / 'meta.json').read_text())
        assert meta['verdict'] == 'WA' and meta['seed'] == 32
        assert (out / 'original.in').read_text().split() == ['3', '-7', '-11', '-1']
        assert (out / 'reduced.in').read_text().split() == ['1', '-1']
        assert (out / 'actual.txt').read_text().strip() == '0'
        assert (out / 'expected.txt').read_text().strip() == '-1'
        assert 'WA at seed 32' in msg
        reduced = (out / 'reduced.in').read_text()
        assert run([bad], data=reduced).strip() == '0'
        assert run([oracle], data=reduced).strip() == '-1'
    print('PASS: 20 cross-language comparisons (10 debug, 10 release) + 1 WA/replay/shrink regression')


if __name__ == '__main__':
    main()
