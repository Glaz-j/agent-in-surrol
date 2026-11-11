"""Run the declared 240-case development screen with two simulator workers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gate", type=Path, required=True)
    args = p.parse_args()
    def run_source(source):
        common = [sys.executable,"-m","repro.deployment.suite","--stage","development",
                  "--sources",str(source),"--seeds","3","--gate",str(args.gate.resolve()),"--run"]
        subprocess.run(common+["--out",f"runs/deployment-normal-r{source}-v1-20261112"],cwd=ROOT,check=True)
        if source in (1,2):
            subprocess.run(common+["--out",f"runs/deployment-stress-r{source}-v1-20261112",
                           "--tasks","NeedlePick","PegTransfer","BiPegTransfer",
                           "--conditions","position6","attenuation_long","attenuation_strong"],cwd=ROOT,check=True)
    # One full source matrix per worker; no outcome-adaptive dispatch or retries.
    # Shared-machine wall time is retained but is not a controlled latency benchmark.
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(run_source, source) for source in (0,1,2)]
        for result in results:
            result.result()


if __name__ == "__main__":
    main()
