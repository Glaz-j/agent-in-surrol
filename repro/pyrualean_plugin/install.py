"""Install the SurRoL plugin into the PyRUA-Lean checkout.

The PyRUA-Lean source tree under ``resources/external/`` is a third-party
checkout that ``scripts/setup_third_party.sh`` re-downloads, so nothing in
this repository edits it by hand.  This installer is the only writer: it
copies the three plugin modules in, records where this repository lives, adds
the two robot names to ``robots.ROBOTS`` and assembles the knowledge files.
Every step is idempotent — running it twice changes nothing.

Usage::

    envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install --check
    envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install

``--check`` changes nothing and exits 1 when the checkout is out of date (handy
after ``setup_third_party.sh`` wiped the patches).

Afterwards::

    PYTHONPATH=resources/external/PyRUA-Lean-main/src \\
      envs/surrol-py311/bin/python -m pyrualean.play \\
      --robot surrol --arm cells --task NeedlePick --seed 0 --out runs/surrol/needlepick_s0
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from . import PLUGIN_ROBOTS

#: ``(source relative to this package, target relative to ``src/``)``.
COPIES: tuple[tuple[str, str], ...] = (
    ("surrol.py", "pyrualean/surrol.py"),
    ("surrol_ecm.py", "pyrualean/surrol_ecm.py"),
    ("hosts/surrol_native.py", "pyrualean/hosts/surrol_native.py"),
    ("_surrol_prompt.py", "pyrualean/_surrol_prompt.py"),
)

#: ``target knowledge file -> parts concatenated in this order``.
KNOWLEDGE: dict[str, tuple[str, ...]] = {
    "surrol.md": ("surrol.md", "surrol_bimanual.md"),
    "surrol_ecm.md": ("surrol_ecm.md", "surrol_track.md"),
}

_ROBOTS_BLOCK = re.compile(r"(ROBOTS: tuple\[str, \.\.\.\] = \(\n)(.*?)(\n\))", re.S)

_REPO_FILE = '''\
"""Where the SurRoL plugin's robot classes live.

Written by ``repro.pyrualean_plugin.install``.  The installed plugin modules
put this path on ``sys.path`` so they can import ``repro.code_as_action``
regardless of the working directory the episode is launched from.
"""

REPO_ROOT = {root!r}

__all__ = ["REPO_ROOT"]
'''


def repo_root() -> Path:
    """This repository's root (``repro/pyrualean_plugin/install.py`` → up 3)."""
    return Path(__file__).resolve().parents[2]


def src_root(explicit: str | None = None) -> Path:
    """The PyRUA-Lean ``src`` directory."""
    if explicit:
        root = Path(explicit).expanduser().resolve()
    else:
        root = repo_root() / "resources" / "external" / "PyRUA-Lean-main" / "src"
    package = root / "pyrualean"
    if not (package / "robots.py").is_file():
        raise FileNotFoundError(
            f"not a PyRUA-Lean checkout: {root} has no pyrualean/robots.py; "
            "run scripts/setup_third_party.sh first"
        )
    return root


def knowledge_text(parts: tuple[str, ...]) -> str:
    """Concatenate the packaged knowledge sections into one document."""
    here = Path(__file__).resolve().parent.parent / "code_as_action" / "knowledge"
    chunks = []
    for name in parts:
        path = here / name
        if not path.is_file():
            raise FileNotFoundError(f"missing knowledge section: {path}")
        chunks.append(path.read_text(encoding="utf-8").strip())
    return "\n\n---\n\n".join(chunks) + "\n"


def patch_robots(text: str) -> str:
    """Add the plugin's robot names to ``ROBOTS`` (idempotent)."""
    match = _ROBOTS_BLOCK.search(text)
    if match is None:
        raise RuntimeError("cannot find `ROBOTS: tuple[str, ...] = (...)` in robots.py")
    body = match.group(2)
    missing = [name for name in PLUGIN_ROBOTS if f'"{name}"' not in body]
    if not missing:
        return text
    addition = "".join(f'\n    "{name}",' for name in missing)
    return text[: match.end(2)] + addition + text[match.end(2) :]


def _plan(src: Path) -> list[tuple[Path, str]]:
    """``[(target path, desired text)]`` for every file the plugin owns."""
    here = Path(__file__).resolve().parent
    plan: list[tuple[Path, str]] = []
    for source, target in COPIES:
        plan.append((src / target, (here / source).read_text(encoding="utf-8")))
    plan.append(
        (
            src / "pyrualean" / "_surrol_repo.py",
            _REPO_FILE.format(root=str(repo_root())),
        )
    )
    for target, parts in KNOWLEDGE.items():
        text = knowledge_text(parts)
        plan.append((src / "pyrualean" / "knowledge" / target, text))
        # No VLA primitives exist on either robot: the no-vla set is the same
        # document.  pyrualean.prompt.knowledge_text() still asks for the
        # `-novla` stem when --primitives no-vla is used.
        plan.append((src / "pyrualean" / "knowledge" / f"{target[:-3]}-novla.md", text))
    robots = src / "pyrualean" / "robots.py"
    plan.append((robots, patch_robots(robots.read_text(encoding="utf-8"))))
    return plan


def install(*, check: bool = False, out: Path | None = None) -> int:
    """Apply (or with ``check``, verify) the installation.  Returns an exit code."""
    src = out or src_root()
    changed: list[str] = []
    missing: list[str] = []
    for target, text in _plan(src):
        current = target.read_text(encoding="utf-8") if target.is_file() else None
        relative = target.relative_to(src).as_posix()
        if current == text:
            continue
        if check:
            missing.append(relative)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        changed.append(relative)
    if check:
        if missing:
            print("out of date:")
            for name in missing:
                print(f"  - {name}")
            print("\nrun: python -m repro.pyrualean_plugin.install")
            return 1
        print(f"up to date: {src}")
        return 0
    if changed:
        print(f"installed into {src}:")
        for name in changed:
            print(f"  + {name}")
    else:
        print(f"already installed: {src}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify only, change nothing")
    parser.add_argument("--src", default=None, help="PyRUA-Lean src directory")
    args = parser.parse_args(argv)
    return install(check=args.check, out=src_root(args.src) if args.src else None)


if __name__ == "__main__":
    sys.exit(main())