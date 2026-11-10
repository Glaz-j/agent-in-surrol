"""Compile the committed tables/figures into main.pdf without running experiments."""
from pathlib import Path
import shutil
import subprocess
import re

root = Path(__file__).resolve().parent
build = root / 'build'
build.mkdir(exist_ok=True)
commands = [
    ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory=build', 'main.tex'],
    ['bibtex', 'build/main'],
    ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory=build', 'main.tex'],
    ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory=build', 'main.tex'],
]
for i, command in enumerate(commands):
    result = subprocess.run(command, cwd=root, capture_output=True)
    (build / f'pass-{i+1}.txt').write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise SystemExit(f'Compilation failed; inspect paper/build/pass-{i+1}.txt')
log = (build/'main.log').read_text(errors='replace')
problems = re.findall(r'^.*(?:Overfull|undefined|multiply defined).*$',log,re.M)
if problems:
    raise SystemExit('\n'.join(problems))
shutil.copyfile(build/'main.pdf',root/'main.pdf')
print(f'Compiled {root / "main.pdf"}; no overfull boxes or unresolved references.')
