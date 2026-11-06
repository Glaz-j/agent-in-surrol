# Native LIBERO stack: bounded local memory plan — 2026-11-07

**Finding:** the pinned native stack has a supported route for separately
prestarting and reusing Pi0.5/SAM3 services. It has **no native RPent SAM3 CPU
switch**, and no Pi CPU switch. Sequential startup avoids overlapping CPU
construction peaks but does not make two resident GPU models smaller. On this
12-GB GPU, the unmodified full stack is **not yet shown to fit**; current
weight-storage arithmetic leaves very little inference/environment headroom.
The next informative action is one bounded **Pi-only load/health probe**, not a
full-stack launch. Root must decide whether to execute that plan.

This assessment read local sources/metadata and ran only the two native
`--help` commands. No weight tensors were loaded, checkpoint pickle executed,
service started, simulator launched or model API called. It changed only this
new ignored evidence directory. Existing sources/environments remain untouched.

## 1. Current resource and input evidence

Snapshot at **2026-11-06 20:33:59 UTC / 2026-11-07 04:33:59 CST**:

| Resource | Read-only measurement |
| --- | --- |
| WSL RAM total / available | 12247692 / 11510612 KiB = 11.68 / 10.98 GiB |
| WSL swap total / free | 8388608 / 8388608 KiB = 8 / 8 GiB |
| WSL memory pressure | `some` and `full` avg10/60/300 all 0 at sampling |
| GPU | RTX 5070; 12227 MiB total, 1068 MiB used, 10788 MiB free |
| Windows physical total / free | 16660976 / 5394552 KiB = 15.89 / 5.14 GiB |
| Windows virtual free | 18281116 KiB = 17.43 GiB; this is not free RAM |
| WSL configuration | `memory=12GB`, `swap=8GB`; unchanged |

Use the GPU's reported **free**, rather than assuming total minus used is all
allocatable: that query leaves an additional reserved difference. WSL's logical
available RAM is not independent of Windows physical RAM. The Windows side is
already much tighter than the WSL reading suggests; a WSL-only monitor is
insufficient. These are point measurements, not promised launch headroom.

Evidence: `resource-snapshot.json`, `windows-memory-snapshot.json`,
`file-inventory.json`, `source-fingerprints.json`, `help-check.json`. Both native
help commands exited 0 with empty stderr; combined child maximum RSS was
564176 KiB (about 551 MiB). That is import/help cost, not model cost.

| Input | Existing read-only path / evidence |
| --- | --- |
| Pi0.5 | `/mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/pi05-libero/model.safetensors`, 7473091464 bytes |
| Pi normalization | Same checkpoint root, `physical-intelligence/libero/norm_stats.json`, 4507 bytes; SHA256 `dae37d79a22108af83df9189c6710a3ec8e077d65b28e34bdf1da724e5ae30f1` |
| SAM3 | `/mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/sam3/sam3.pt`, 3450062241 bytes |
| Pi tokenizer | `/home/robotics/.cache/openpi/big_vision/paligemma_tokenizer.model`, 4264023 bytes; SHA256 `8986bb4f423f07f8c7f70d0dbe3526fb2316056c17bae71b1ea975e77a168fc6` |
| SAM BPE | `/home/robotics/projects/pyrua-libero-paper-env/lib/python3.11/site-packages/sam3/assets/bpe_simple_vocab_16e6.txt.gz`, 1356917 bytes; SHA256 `924691ac288e54409236115652ad4aa250f48203de50a9e4722a6ecd48d6804a` |

All existing entries above are readable regular files, not symlinks. The earlier
proposed isolated Pi tokenizer at `.../local-state/openpi/big_vision/...` is
**still absent**. No tokenizer was copied here. Only Pi's 135200-byte safetensors
JSON header and SAM's ZIP directory were read, not tensor payloads. Full weight
hashes/provenance and model key compatibility remain unverified. SAM's ZIP has
1465 tensor-storage entries totaling 3449659104 uncompressed bytes; no pickle was
deserialized. Header/ZIP sizes do not prove that all weights match the loader.

## 2. Native controls and their actual boundaries

Source references are to RPent `886b3b274d3dd30bbc15615ea512d65ae90bc8b3`,
OpenPI `a560f4dd8205b8423ecd4c8a0fabb5f54140b8a0` and SAM3
`c1f6b1e83967c912f675d8975d437ccdc41e17d8` in the accepted environment.
Exact inspected file hashes are recorded beside this document.

| Mechanism | Source evidence / conclusion |
| --- | --- |
| Pi device | `rpent/robots/components/pi05_vla_server.py:199` executes `get_model(...).cuda().eval()`. `--cuda-device` only sets `CUDA_VISIBLE_DEVICES` (274–283). No CPU, dtype, offload or low-memory flag in the actual help. |
| SAM device | `sam3_server.py:92–118` rejects unavailable CUDA, passes `device="cuda"` to builder and processor, and stores CUDA as its device. Hiding the GPU raises an error; it does not fall back. |
| Underlying SAM CPU argument | `sam3/model_builder.py:572–590` documents `device='cpu'`; its default chooses CUDA if available. This lower-level ability is **not exposed by RPent's service**. Calling the builder with CPU through a new wrapper would be a runtime variant, not an existing native launch flag. CPU inference/point-head compatibility is not established by the argument alone. |
| SAM precision | RPent enables TF32 and uses CUDA BF16 autocast for inference (`sam3_server.py:94–95,151–154`), but does not convert stored model parameters to BF16. Autocast is not evidence of half-size resident weights. |
| Reuse / separate startup | `robots/libero/robot_spec.py:409–410,445–446` uses the supplied VLA/SAM endpoint without creating an owned model daemon. Endpoints may be HTTP or socket. A fresh environment may attach after both services are healthy. |
| Default boot overlap | `_init_runtime:523–545` starts all selected services first, then waits. It therefore permits simultaneous Pi/SAM/env loading; native per-service readiness wait is 300 seconds. |
| Sessions | Pi facade explicitly does not support reset/session isolation (`pi05_vla_server.py:148`). SAM caches the latest image by content digest (`sam3_server.py:156–168`). Reuse serially, with one environment/request owner; do not assume independent per-client RNG or cache state for a paired benchmark. |
| Health and shutdown | Native RPC `healthz` returns status ok and `shutdown` sets the stop event (`rpc_facade.py:104–109`). HTTP RPC sends POST `/call` with a method envelope (`http_rpc.py:99–116`); an HTTP GET `/healthz` is not the protocol. |

The supported coexistence route is `--vla-endpoint http://127.0.0.1:18521
--sam3-endpoint http://127.0.0.1:18522` after serial startup. No Molmo is needed
for the PyRUA/API planner. A shared service saves repeated loads and duplicated
weights across episodes; it does not save the memory of the one required copy.
Services on a separate suitable host are also supported through those endpoints,
with their latency/resource configuration disclosed. No remote host was selected
or contacted here.

## 3. Peak budget: estimates, not measurements

| Phase | Source-derived budget information |
| --- | --- |
| Pi stored tensors | Header: 119720608 F32 and 3497036912 BF16 elements, 812 tensors. Payload is about **6.96 GiB**. |
| Pi CPU construction | All-FP32 parameter equivalent is **13.47 GiB**. `gemma_pytorch.py:34–61` constructs text/vision/expert modules in FP32 before selective BF16 conversion; temporary vocabulary heads/tied embeddings and framework allocations can raise the peak. The expert vocabulary matrix alone has a 0.98-GiB FP32 equivalent. Treat roughly **14–17 GiB CPU commitment** as a planning range, not a measured upper bound. |
| Pi CPU checkpoint copy | RLinf `openpi/__init__.py:62–89` constructs first, then reads safetensors into a CPU dictionary and calls `load_state_dict(strict=False)`, then casts selected parameters again. Model plus checkpoint payloads may coexist; mmap/page residency and allocator behavior determine RSS/swap. There is no exposed low-CPU-memory switch. |
| Pi steady CUDA | About 6.96 GiB weight-storage proxy, plus CUDA context/allocator/attention workspace. True allocated/reserved memory and first-inference compilation/activation peaks are unknown. |
| SAM construction | Builder creates the model, then `torch.load(...,map_location='cpu',weights_only=True)`, copies matching weights, and only afterwards moves the model to CUDA (`model_builder.py:538–650`). If model storage is near checkpoint storage, a **6.4-GiB model+state-dict proxy**, plus Python/Torch overhead, is plausible; it is not an exact peak. |
| SAM steady CUDA | Checkpoint storage proxy **3.21 GiB**, plus context, image features and segmentation activations. Filtering detector/tracker keys and shared parameters can change the actual residence. |
| Pair before environment/inference | Weight-storage proxies sum to **10.17 GiB**, versus currently **10.54 GiB reported GPU free**. The approximately 0.37-GiB difference is not sufficient evidence of room for two CUDA contexts, environment rendering and inference. |

The earlier no-model environment smoke had about 2.49 GiB summed RSS and a
roughly 0.5-GiB incremental global GPU footprint; summed RSS double-counts shared
pages and neither measurement includes model activations. The upstream rough
“~10 GB” guide estimate cannot supersede measured local headroom.

Changing backend, dtype, attention implementation, quantization, weights or
SAM's interactive head to fit would define a different configuration. None is
proposed as a silent native fix. Extra swap can help CPU construction but cannot
be treated as native CUDA VRAM; Windows shared-memory paging is not a reliable
inference budget or proof that the original stack fits.

## 4. Proposed single approved probe: Pi-only, no inference

**Scope:** one fresh `openpi_pytorch` Pi service, one local `healthz` response and
30 seconds idle measurement, followed by shutdown and verified cleanup. No
SAM3, simulator, policy, VLA prediction, Astra request or automatic fallback.
If it fails or hits a resource limit, retain the attempt; do not retry with
different dtype/backend/weights. This probes the hardest CPU initialization,
not correctness of the robot policy or a complete weight match.

Before any weight load, root's external supervisor should check the actual
cgroup limits with a tiny disposable process. Current user systemd is active;
`user@1000.service` has `Delegate=yes`, `MemoryAccounting=yes`, and the memory
controller delegated. Creating a bounded transient unit has not been tested in
this read-only task. The current shell is outside that user cgroup; wrapping
only the monitor would not bound a separately spawned model process.

Proposed fixed limits and gates:

| Gate | Proposed value / action |
| --- | --- |
| Admission | No other model/simulator jobs; WSL available >=10 GiB, swap free >=7.5 GiB, GPU free >=10 GiB, Windows free physical >=4.5 GiB. Re-read immediately before launch; thresholds are protection choices, not predicted model needs. |
| Process unit | One user-systemd unit; `MemoryHigh=7G`, `MemoryMax=9.5G`, `MemorySwapMax=6.5G`, `RuntimeMaxSec=600`, `KillMode=control-group`, `TimeoutStopSec=10`, `SendSIGKILL=yes`, `OOMPolicy=stop`, `TasksMax=256`, nice 15. Hard RAM+swap budget is 16 GiB; a larger true native peak will fail this diagnostic deliberately. |
| Poll every second | Cgroup `memory.current/peak`, `memory.swap.current`, `memory.events`, process RSS/Swap/children; WSL MemAvailable/SwapFree/PSI; GPU free/global/process use; Windows free physical/commit. Save samples and timestamps, do not print credentials. |
| Immediate stop | WSL available <1 GiB; swap free <1.5 GiB; GPU free <768 MiB; Windows free physical <1.5 GiB or virtual free <4 GiB; any cgroup OOM event; missing host-monitor samples >5 seconds. |
| Sustained pressure stop | WSL PSI `full avg10` >20 for 15 consecutive seconds, or >=50 instantaneously; preserves responsiveness instead of spending the whole window thrashing. |
| Deadline | 600 seconds total including load. On health, idle only 30 seconds, then stop. No health by deadline is a startup failure; do not extend automatically. |
| Cleanup | Stop the owned unit; TERM then KILL after 10 seconds. Verify unit inactive, empty owned cgroup/no child, port closed, and memory/VRAM recovers. Preserve `Result`, `ExecMainStatus`, `memory.events` and final sample before unloading unit. |

This is a **bounded feasibility probe**, not a guarantee of completion. Windows
physical memory may trigger the stop before the model is built even if WSL has
logical room. A stop caused by these protection limits means “not demonstrated
under this resource budget,” not a model/algorithm failure.

### Exact native command and isolated environment template (not executed)

Use a new run directory outside the accepted environment. Stage only the small
existing tokenizer by a byte-checked exclusive copy. Do not reuse the old
OpenPI cache: its initializer may chmod the cache directory. Do not symlink
outside the new cache because OpenPI resolves the path before relative checks.
`HF_HUB_OFFLINE` alone does not block the tokenizer's GCS/fsspec download path.

```bash
LIBERO_PROBE=/home/robotics/projects/pyrua-libero-paper-tools/memory-probe-pi-20261107
LIBERO_PY=/home/robotics/projects/pyrua-libero-paper-env/bin/python
LIBERO_RPENT=/home/robotics/projects/pyrua-libero-paper-src/RPent
# The supervisor creates LIBERO_PROBE exclusively, stages and hashes the tokenizer:
# $LIBERO_PROBE/openpi/big_vision/paligemma_tokenizer.model
# Expected SHA256: 8986bb4f423f07f8c7f70d0dbe3526fb2316056c17bae71b1ea975e77a168fc6
# Port 18521 was unbound in the read-only snapshot; recheck before launch.

systemd-run --user --unit=pyrua-pi-memory-probe-20261107 \
  --service-type=exec --working-directory="$LIBERO_PROBE" --nice=15 \
  -p MemoryAccounting=yes -p MemoryHigh=7G -p MemoryMax=9.5G \
  -p MemorySwapMax=6.5G -p RuntimeMaxSec=600 -p KillMode=control-group \
  -p TimeoutStopSec=10 -p SendSIGKILL=yes -p OOMPolicy=stop -p TasksMax=256 \
  /usr/bin/env -i \
  HOME="$LIBERO_PROBE/home" PATH=/home/robotics/projects/pyrua-libero-paper-env/bin:/usr/bin:/bin \
  PYTHONPATH="$LIBERO_RPENT" RPENT_ROOT="$LIBERO_RPENT" RPENT_REPO_ROOT="$LIBERO_RPENT" \
  RPENT_RLINF_ROOT=/home/robotics/projects/pyrua-libero-paper-env/lib/python3.11/site-packages \
  ROBOT_PLATFORM=LIBERO CUDA_VISIBLE_DEVICES=0 PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 \
  XLA_PYTHON_CLIENT_PREALLOCATE=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  OPENPI_DATA_HOME="$LIBERO_PROBE/openpi" XDG_CACHE_HOME="$LIBERO_PROBE/cache" \
  TORCHINDUCTOR_CACHE_DIR="$LIBERO_PROBE/torchinductor" TRITON_CACHE_DIR="$LIBERO_PROBE/triton" \
  NO_PROXY=localhost,127.0.0.1,::1 no_proxy=localhost,127.0.0.1,::1 \
  "$LIBERO_PY" -B -u -m rpent.robots.components.pi05_vla_server \
  --embodiment libero --transport http --host 127.0.0.1 --port 18521 \
  --cuda-device 0 --model-backend openpi_pytorch \
  --model-path /mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/pi05-libero
```

The shell command alone is **not the Windows/WSL monitor**. Root should attach
that supervisor before executing it. No API credential belongs in this service
environment. Do not pass `--parent-watch` to this standalone systemd unit: that
option expects a live owner stdin pipe. Logs come from the owned unit journal,
saved to the new probe output before cleanup. Health can be polled by the native
client `make_rpc_client('http://127.0.0.1:18521').call('healthz', timeout_s=1)`
from a separate small process; it is a local service check, not VLA inference.

### Exact owned-unit shutdown and checks (not executed)

Capture the cgroup path, leader PID and latest cgroup metrics before stopping;
systemd may remove the cgroup afterwards. The monitor must retain these samples
even if a hard OOM removes the child before it can write a result.

```bash
LIBERO_UNIT=pyrua-pi-memory-probe-20261107.service
LIBERO_CGROUP=$(systemctl --user show "$LIBERO_UNIT" -p ControlGroup --value)
systemctl --user show "$LIBERO_UNIT" \
  -p MainPID -p ActiveState -p SubState -p Result -p ControlGroup \
  -p MemoryCurrent -p MemoryMax -p MemorySwapMax -p RuntimeMaxUSec
# Supervisor saves the current /sys/fs/cgroup/$LIBERO_CGROUP metrics here.
systemctl --user stop "$LIBERO_UNIT"
# Stop waits for the unit's TERM -> 10-second -> KILL control-group policy.
systemctl --user show "$LIBERO_UNIT" \
  -p MainPID -p ExecMainPID -p ExecMainCode -p ExecMainStatus \
  -p ActiveState -p SubState -p Result -p ControlGroup
journalctl --user -u "$LIBERO_UNIT" --no-pager --output=short-iso
ss -ltn 'sport = :18521'
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader
```

The supervisor checks `MainPID=0`, `ActiveState=inactive` or `failed`, no remaining
PIDs in the saved owned cgroup (or cgroup removed), and no listener on 18521.
If stopping fails and that **same owned unit** remains active, use
`systemctl --user kill --kill-who=all --signal=KILL "$LIBERO_UNIT"` and repeat
the checks; never kill by broad `python`/GPU process name. Preserve the journal
and terminal properties before `reset-failed` or unit collection. A PID alone
does not establish ownership if reused.

After 30 seconds require GPU free memory to recover to within 512 MiB of its
preload reading; also record WSL/Windows RAM and swap recovery rather than
assuming GPU process exit freed all host pressure. If an unrelated workload
changed the baseline or recovery is incomplete, stop the probe series and report
that fact; do not terminate unrelated processes to manufacture a clean result.

## 5. Conditional later service order — not part of the first probe

After Pi's cleanup, a **separate** bounded SAM-only probe can measure its true
resident and construction footprint. Its exact native process command is:

```bash
# Under a separately approved monitored unit/new output, same clean env template:
SAM3_CHECKPOINT_PATH=/mnt/e/2026study/sim-lab/route-demos/rpent/checkpoints/sam3/sam3.pt \
  /home/robotics/projects/pyrua-libero-paper-env/bin/python -B -u \
  -m rpent.robots.components.sam3_server \
  --transport http --host 127.0.0.1 --port 18522 --cuda-device 0
```

For that isolated probe use a new 600-second unit, initial proposed RAM max
8 GiB/swap max 2 GiB, the same host stop gates, and no segmentation request.
No `--device cpu`, `--model-path`, `--bf16` or compile flag exists in this server.

Only after both isolated measurements should a combined admission test compare
their **measured GPU deltas**, desktop/reserved use and conservative environment/
inference reserves. Require at least **2 GiB still free after both models settle**
before considering a new environment: roughly 0.5 GiB prior environment increment
plus 1.5 GiB provisional activation margin. This is a conservative operational
gate, not a measured upper bound; first inference needs its own bounded probe.
The current storage arithmetic suggests this gate may fail on this GPU. If it
fails, do not automatically launch the pair, alter model precision or disable
SAM. Report the local limitation and use an explicitly configured larger-memory
host/shared endpoint if one becomes available.

Health alone cannot establish complete key compatibility: Pi's native loader
uses `strict=False` without preserving the incompatibility result; SAM only
prints missing keys. Future correctness validation must separately resolve that
evidence and test native inference. The present document authorizes none of
those later probes and makes no complete-stack success claim.
