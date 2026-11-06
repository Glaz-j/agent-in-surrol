# LIBERO-PRO environment smoke, 2026-11-07

One native RPent LIBERO-PRO environment completed reset, two camera renders and
three zero actions. This establishes basic local environment operation, not a
task-solving result or model benchmark. Pi0.5, SAM3 and Astra were not invoked.

The fixed condition was `libero_spatial_swap`, task index **0**, seed **0**, native
reset-state ID **0**, using the [new isolated installation](libero-paper-setup-20261107.md).
The task instruction was “Pick the akita black bowl between the plate and the
ramekin and place it on the plate.” The native RPent `make_env` factory built one
RLinf `LiberoEnv` with its spawned LIBERO-PRO worker and the unmodified 10,000-step
factory horizon. Native reset includes 15 settling steps with gripper action -1;
the recorded episode step 0 is after this reset. Three subsequent actions were
exactly `[0, 0, 0, 0, 0, 0, 0]`. All returned reward 0, terminated false and
truncated false; the environment success predicate stayed false throughout.

The success source was
`liberopro.liberopro.envs.problems.libero_tabletop_manipulation.Libero_Tabletop_Manipulation._check_success`:
it evaluates the conjunction of the task BDDL goal predicates. No success
threshold, object pose, controller or physics setting was modified. The task
BDDL, initialization file and environment implementation hashes are recorded.

Both step-0 images were 256×256 RGB `uint8` arrays. Wrapped observations also
contained an 8-element `float32` state and the task instruction. The full raw
observation field names, shapes, dtypes, finite checks and content hashes are in
the [evidence JSON](../results/environment/libero-env-smoke-20261107.json).
These are unmodified `render_camera` outputs; native wrapper observations apply
their own image rotation.

![Native agentview at step 0](../results/environment/libero-env-smoke-20261107/agentview-step0.png)

![Native wrist view at step 0](../results/environment/libero-env-smoke-20261107/robot0_eye_in_hand-step0.png)

The actual worker renderer was **D3D12 (NVIDIA GeForce RTX 5070)**, vendor
**Microsoft Corporation**, OpenGL 4.2 compatibility profile through Mesa
23.2.1-1ubuntu3.1~22.04.4. The context class was
`robosuite.renderers.context.egl_context.EGLGLContext`. RPent's CUDA-to-EGL extension
probe returned an empty map on WSL; default EGL nevertheless rendered on the
reported RTX 5070 D3D12 device. This is measured WSL rendering, not a claim of a
native NVIDIA Linux EGL path.

The child ran at `nice 15` inside a 120-second process-group watchdog. The valid
attempt exited 0 after **21.85 s** externally (**17.79 s** inside the environment
smoke), without timeout or resource-guard activation. Immediately before it,
available RAM was 10,725.8 MiB and free GPU memory was 10,732 MiB. Peak sampled
parent-plus-child RSS was **2,489.9 MiB**; shared pages can be counted twice.
Global GPU memory peaked at **1,596 MiB**, from a 1,124 MiB baseline; this is not
process-attributed usage. Resources returned after process cleanup. Concurrent
SurRoL jobs remained in their own environments.

Asset data were referenced from the existing local snapshot
`RLinf/LIBERO-PRO-assets@e4b10c9adc5735c9c8776917527178e693ef10b3` through **31 new
links inside the new environment only**. Six existing asset Python files were
preserved; their bytes matched the cached counterparts. Config, matplotlib and
Numba caches were directed into the new environment, and Python bytecode writes
were disabled. Existing caches and user environments were not edited. The links
and their targets are recorded individually for reversal or reconstruction.

Two diagnostic attempts are retained. The first completed native reset, then
failed because the read-only renderer observer used the obsolete attribute
`opengl_context`; current robosuite uses `gl_ctx`. It is marked invalid. Only that
observer access and list serialization were corrected for the second attempt.
The observer adds an in-memory read-only method to obtain actual worker GL
information and predicate source; it does not modify upstream files or step the
simulator.

The same seed did **not** produce identical initial raw/wrapped observation
hashes across these attempts: differences were confined to the two RGB and depth
images; all recorded non-image raw state and the wrapped 8-element state matched.
This smoke therefore does not establish full reset/pixel
determinism or paired-scene equivalence. Before a paired policy experiment,
separately compare numerical state, scene and image differences and identify
their source. No additional episodes were run to choose a preferred initial state.

No OpenPI, SAM3, Transformers, OpenAI or Anthropic module was loaded by the smoke;
an import guard rejected them. Large model coexistence, CUDA model compatibility,
peak full-stack RAM/VRAM, and actual manipulation performance remain untested.

Raw logs, scripts, both terminal records and complete sampled resource data are
under `_internal/setup/libero-paper-20261107/`. Their hashes and the complete
valid result are preserved in the committed evidence JSON. The local rerun
command below creates a new diagnostic attempt and keeps previous attempts:

```bash
/home/robotics/projects/pyrua-libero-paper-env/bin/python \
  /mnt/e/so101/project_trials/pyrua-surrol/_internal/setup/libero-paper-20261107/smoke_watchdog.py \
  smoke-attempt-NEW
```

The scripts are local setup diagnostics, not the production benchmark runner.
No VLA/SAM3 services or model evaluation should be inferred from this result.
