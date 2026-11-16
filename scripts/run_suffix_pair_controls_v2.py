"""Use the unchanged control protocol with exact audited descendant admission."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal
from repro.recovery_rebinding import compiler as rebinding
from repro.recovery_suffix_control_compiler import adapter
from scripts import run_suffix_pair_controls as base

BASE_IMPLEMENTATION = base.implementation
PROTOCOL = ROOT/'docs/recovery-suffix-pair-controls-v2.md'
V1 = ROOT/'runs/recovery-suffix-pair-controls-v1-20261116'
CLOSEOUT = ROOT/'results/recovery-suffix-pair-controls-v1-20261116/compile-closeout.json'


def implementation():
    return {'fixed_controls': BASE_IMPLEMENTATION(), 'driver': sha(__file__),
            'descendant_adapter': sha(adapter.__file__), 'initial_compilation_closeout': sha(CLOSEOUT)}


def context():
    proof = verify_seal(read(CLOSEOUT)); old = verify_seal(read(V1/'manifest.json'))
    if (proof['manifest_sha256'] != old['sha256'] or proof['new_native_attempts'] != 0
            or (V1/'results.json').exists() or (V1/'budget').exists()):
        raise ValueError('closed no-execution v1 compilation inventory required')
    for path, expected in proof['raw_inputs'].items():
        if sha(V1/path) != expected: raise ValueError('initial compilation evidence drift')
    stack = ExitStack()
    stack.enter_context(patch.object(base, 'implementation', implementation))
    stack.enter_context(patch.object(base, 'PROTOCOL', PROTOCOL))
    stack.enter_context(patch.object(rebinding, 'compile_pair', adapter.compile_pair))
    return stack


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    with context():
        if a.prepare: base.prepare(out)
        elif a.run: base.run(out)
        else: base.audit(out, a.audit.resolve())


if __name__ == '__main__': main()
