# LIBERO-PRO dependency installation, 2026-11-07

The new isolated environment was installed and passed package metadata checks and
light imports before any simulator, rendering context, Torch/JAX runtime, VLA,
SAM3 model or LLM was started. The installation evidence below is that checkpoint,
followed by a separately documented [environment smoke](libero-environment-smoke-20261107.md), not a
LIBERO benchmark result or proof of the historical paper's complete environment.

| Item | Installed location / value |
| --- | --- |
| Python | `/home/robotics/projects/pyrua-libero-paper-env/bin/python`, CPython 3.11.17 |
| RPent source | `/home/robotics/projects/pyrua-libero-paper-src/RPent` |
| PyRUA source | `/home/robotics/projects/pyrua-libero-paper-src/PyRUA-Lean` |
| RPent revision | `886b3b274d3dd30bbc15615ea512d65ae90bc8b3` |
| PyRUA revision | `20dbb21e823030077ff4ddd4463cb91e36277515` |
| Final distributions | 303, including environment maintenance tools |
| Torch / torchvision | `2.7.1+cu128` / `0.22.1+cu128` |
| MuJoCo / robosuite / NumPy | `3.3.0` / `1.5.2` / `1.26.4` |
| Transformers / tokenizers | `4.57.6` / `0.22.2` |
| PyOpenGL / safetensors | `3.1.10` / `0.8.0` |
| Installed directory sizes | Environment approximately 11 GiB; isolated source checkouts 935 MiB, including Git history |

Both isolated source checkouts were clean at creation and have no tracked changes
after installation. Editable packages point only to these new checkouts. Existing
SurRoL environments, the active evaluator and its upstream source trees, and the
older dirty RPent worktree were not modified. Package caches were reused.

The procedure follows the installation dependencies in
[the pinned PyRUA LIBERO guide](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/docs/robots/libero.md)
and the `libero-pro` extra in
[RPent's pinned pyproject](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/pyproject.toml).
RPent has no full dependency lock at this revision. Its transitive Git branches
resolved to the following actual commits; these are now recorded in the portable
requirements and installed `direct_url.json` evidence.

| Dependency | Resolved commit |
| --- | --- |
| RLinf/OpenPI and its openpi-client subdirectory | `a560f4dd8205b8423ecd4c8a0fabb5f54140b8a0` |
| RLinf/LIBERO | `a8323074d93a09e32bd898630a70531b1f51bc77` |
| RLinf/LIBERO-PRO | `d1e11fb181b8544487d27742c0caa3a4d46452ad` |
| RLinf/SAM3 | `c1f6b1e83967c912f675d8975d437ccdc41e17d8` |

The first resolution followed RPent's `prerelease=allow` setting and installed
302 distributions with 16 prereleases. Its complete lock, freeze, logs and metadata
were archived before any experiment. A second resolution used
`--prerelease if-necessary-or-explicit`, then synchronized this new environment to
the resulting full lock. Fourteen unrelated prereleases were replaced with stable
versions; Hydra's dependency added `antlr4-python3-runtime==4.9.3`. The final two
prereleases are OpenTelemetry packages whose dependency family uses beta versions.
Torch, torchvision, MuJoCo, NumPy and all resolved Git commits stayed unchanged.
The resolver executable was uv 0.13.1; the installed dependency `uv` is 0.13.7.
uv warns that `if-necessary-or-explicit` is a deprecated alias for `if-necessary`.

The pinned RPent pyproject contains an older comment referring to Transformers
4.53.2; its current resolved OpenPI branch supplies 4.57.6. The recorded commit and
versions describe this installation exactly, without asserting an unavailable
historical transitive lock.

`pip check` exited 0 with `No broken requirements found.` Light imports of
`rpent`, `pyrualean`, NumPy, Pydantic, HTTPX and OmegaConf succeeded. A custom import
finder rejected Torch, JAX, MuJoCo, robosuite, SAM3, OpenPI and LIBERO module loads
during this check; none were loaded. NumPy array creation and an OmegaConf read
also succeeded. This does not validate CUDA binaries, EGL, checkpoint loading,
memory peaks, object assets or task execution.

The final portable package pins are
[`requirements-libero-paper-20261107.txt`](../requirements-libero-paper-20261107.txt).
They contain no local editable paths or credentials. A metadata-only dry run of
this portable file resolved successfully, with only RPent/PyRUA changing from
isolated editables to the same public Git revisions. For a future runnable rebuild,
retain separate clean checkouts at those two revisions and use editable paths for
their two requirements, so RPent's repository toolkits remain available; the full
remaining package pins stay unchanged. Set `RPENT_ROOT` to that clean RPent
checkout when a later runtime test is authorized. Use a new environment:

```bash
uv venv --python 3.11.17 --seed /path/to/new-libero-env
# Substitute only RPent and PyRUA's two Git requirement lines with the clean
# local editable checkout paths in a temporary copy of the portable pins.
uv pip install --python /path/to/new-libero-env/bin/python \
  --torch-backend cu128 --prerelease if-necessary-or-explicit \
  -r /path/to/localized-complete-pins.txt
/path/to/new-libero-env/bin/python -m pip check
```

No `--no-deps` workaround was used. No checkpoint, optimizer, demonstration or
asset download was performed. Existing Pi0.5/SAM3 weights and LIBERO-PRO assets
listed in [the feasibility note](second-benchmark-feasibility-20261107.md) were not
connected at this installation checkpoint. The subsequent environment-only smoke
linked existing assets; model weights remain unconnected and full-stack GPU
memory fit remains untested.

The committed [installation evidence](../results/environment/libero-paper-install-20261107.json)
contains every installed version, VCS provenance, source status, the light-import
result and SHA256 hashes of the raw evidence. Original logs are retained under
`_internal/setup/libero-paper-20261107/`; the unused first installation is under
its `initial-prerelease-allowed/` subdirectory. The final operations are recorded
in `resolution-stable-candidate.log`, `stable-sync-dry-run.log`, `stable-sync.log`,
`pip-check.log`, `pip-freeze.txt`, `light-import-check.json` and
`portable-lock-stable-dry-run.log`.
