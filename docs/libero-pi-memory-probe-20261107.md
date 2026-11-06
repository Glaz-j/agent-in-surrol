# Native Pi0.5 memory probe: Windows protection stop — 2026-11-07

The single authorized native Pi0.5 initialization was **stopped by the predefined
Windows physical-memory guard after 15.24 seconds**. The service never reached
health. All owned processes were removed, port 18521 was closed, and GPU memory
returned to its baseline range. There was no SAM3 load, simulator, VLA prediction
or model API call, and no second model attempt or configuration fallback.

This is a resource feasibility diagnostic, not a robot benchmark or a policy
failure. It does not demonstrate that the full native LIBERO stack fits this
machine, nor prove that initialization is impossible with more host headroom.

The [machine report](../results/environment/libero-pi-memory-probe-20261107/report.json)
has SHA256 `ca4d4079f17ef29f2767e7318b34b14072ea63d23586300289680809739502f4`.
The adjacent evidence index binds 105 archived files: approved plan, resource and
source inventory, supervisor/guard code, small-unit tests, native launch command,
raw memory samples, logs, terminal/cleanup records and the independent cleanup
check. No tokenizer/weight payload or compiler cache is included in that archive.

## Native configuration and protection checks

The model command used the accepted isolated Python and unchanged pinned RPent:

```text
/home/robotics/projects/pyrua-libero-paper-env/bin/python -B -u
  -m rpent.robots.components.pi05_vla_server
  --embodiment libero --transport http --host 127.0.0.1 --port 18521
  --cuda-device 0 --model-backend openpi_pytorch
  --model-path /mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/pi05-libero
```

A fresh credential-free process environment pointed all home/cache output into
the new probe directory. The already available tokenizer was copied there with
SHA256 verification. Existing weights, normalization, dtype, backend, model
layers, environment and upstream source were not modified. The library's native
`.cuda().eval()` path was retained.

The owned systemd user unit applied `MemoryHigh=7 GiB`, `MemoryMax=9.5 GiB`,
`MemorySwapMax=6.5 GiB`, a 600-second runtime ceiling and whole-cgroup cleanup.
The Windows sampler targeted 0.5-second intervals. A separate guard inside the
unit watched both Windows and WSL-monitor heartbeats, so loss of either for five
seconds would terminate and reap the model independently of the outer monitor.

Before model admission, three small synthetic units verified the actual kernel
limits and cleanup:

| Test | Observed result |
| --- | --- |
| 64-MiB hard maximum, zero swap | Kernel `oom=1`, `oom_kill=1`; allocating child killed, service recorded `oom-kill`, no remaining owned processes. |
| Windows heartbeat loss | Guard detected stale host heartbeat, terminated/reaped the sleeping child, then complete cgroup cleanup. |
| WSL monitor heartbeat loss | Same behavior for stale monitor heartbeat. |

An earlier synthetic test with `MemoryHigh=48 MiB` was throttled before reaching
the 64-MiB maximum within its 22-second test window. That test was recorded as
failed and **did not launch Pi**. Its evidence is preserved. Only the synthetic
OOM test was corrected to `high=max=64 MiB`; the actual Pi configuration and all
admission/stop thresholds were unchanged. The two heartbeat tests completed in
about 6.6 seconds each, including their initial live-heartbeat interval.

## Admission, stop and measured memory

All admission checks passed immediately before the one model launch:

| Resource | Admission | Required |
| --- | ---: | ---: |
| Windows free physical RAM | 4.54 GiB | >=4.5 GiB |
| WSL available RAM | 10.96 GiB | >=10 GiB |
| WSL free swap | 8 GiB | >=7.5 GiB |
| GPU reported free | 10.51 GiB | >=10 GiB |

At the first below-threshold Windows sample, free physical RAM was **1.30 GiB**,
below the fixed 1.5-GiB stop threshold. The guard recorded
`windows_physical_low` and reaped the SIGTERM-terminated child **0.204 seconds**
after that sample. It did not wait for approval, the 600-second deadline, a WSL
OOM or a CUDA allocation failure.

| Measurement during this shortened initialization | Value |
| --- | ---: |
| Cgroup recorded memory peak, including pre-cleanup read | 3591311360 bytes / 3.34 GiB |
| Native main-process sampled RSS maximum | 1482480 KiB / 1.41 GiB |
| Maximum processes observed in the owned cgroup | 15 |
| WSL minimum available RAM | 9.44 GiB |
| WSL swap used | 0 |
| GPU global sampled peak used / minimum free | 1094 / 10762 MiB |
| Model cgroup high/max/OOM events | All zero |
| Health reached / inference performed | No / no |

The cgroup peak is **not the complete Pi load peak**. Initialization was cut off
well before readiness; the earlier source-derived 13.47-GiB FP32 parameter
equivalent was not experimentally reached or refuted. Global GPU readings stayed
near desktop baseline and do not establish the final model's VRAM requirement.
The 15 Python process roles/cmdlines were not recorded, so they are not all
asserted to be compiler workers. RSS values share pages and should not be summed
as private allocations.

The decisive observation is the mismatch between healthy-looking WSL logical
availability and tight Windows physical memory. Swap was still unused. Existing
WSL swap therefore did not prevent this host-side protection stop; it also cannot
be treated as extra native CUDA VRAM.

## Cleanup and a disclosed monitor defect

The guard reaped the native child with exit code `-15`. Systemd stopped the entire
owned control group; the main PID became zero and the cgroup disappeared. The
nonzero/failed unit state is the guard's protection exit, not an observed model
OOM. No listener remained on 18521. An independent later check confirmed all
previously observed owned PIDs were absent, both native source checkouts remained
tracked-clean, and the GPU had 10761 MiB free.

There are 28 load samples and 30 subsequent recovery samples. Every recorded
Windows heartbeat was fresh: maximum age 0.478 seconds during load and 0.509
seconds during recovery. The final recovery sample had WSL available RAM
10.94 GiB, swap free 8 GiB and Windows free physical RAM 2.60 GiB. Windows did
not immediately return to its 4.54-GiB admission value; recovery is recorded,
not assumed complete merely because the model process exited.

Near the end of recovery sampling, the Windows owner encountered
`PermissionError / WinError 5` while atomically replacing the shared heartbeat
file. It exited with code 1 and did not write its final owner-result file. The
Linux supervisor nevertheless completed its terminal/result and all 30 recovery
records; the service had already been cleaned up. The exact exception timestamp
was not recorded. The archive labels this as an operator-observed tool exit,
not a fabricated original stderr log or an entirely successful monitor run.

This shared-file publication defect must be fixed and tested without weights
before any future probe. It does not change the earlier protection reason: the
low-memory sample, guard stop, cgroup cleanup and heartbeat freshness through
the recorded recovery window are independently present in the artifacts. No
monitor fix or alternative model configuration was retried against the weights.

## Consequence for native reproduction

Native endpoint reuse still permits serial Pi/SAM service startup without
altering the robot algorithm, but this attempt did not finish even the first
service under the accepted host protection budget. SAM3's RPent service remains
CUDA-only; serial startup cannot remove its eventual resident GPU cost. A full
stack launch should not be inferred from source estimates or from this stopped
initialization.

Any future attempt needs a separately reviewed resource window, repaired
monitor publication, and its own immutable attempt record. Reducing unrelated
host memory pressure or choosing a suitable service host preserves a clearer
native comparison than silently changing dtype, backend or models. No such
change, new load, or benchmark was performed in this task.
