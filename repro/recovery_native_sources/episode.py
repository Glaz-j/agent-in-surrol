"""Use the unchanged native displacement worker with a verified new source."""
import argparse
from pathlib import Path

from repro.program_learning.artifacts import read
from repro.recovery_rebinding import episode as native
from .registry import registered


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--job',type=Path,required=True)
    args=parser.parse_args();program=read(args.job)['program']
    with registered({program['source']:program['bundle_path']}):
        return native.main()


if __name__=='__main__':raise SystemExit(main())
