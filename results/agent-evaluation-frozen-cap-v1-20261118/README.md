# Can one development CaP program serve ten new scenes?

One unchanged Astra CaP-high program per task was run on the ten normal B0 initial scenes. Across 100 paired scenes the frozen programs completed 90, and fresh CaP-high completed 88. Eight tasks gave identical 10/10 results. On BiPegTransfer the frozen program completed 10/10 and fresh synthesis completed 8/10. Both conditions completed 0/10 on NeedleRegrasp.

| Outcome on the same scene | Pairs |
|---|---:|
| Both completed | 88 |
| Frozen only | 2 |
| Fresh only | 0 |
| Neither completed | 10 |

## Program and scene selection

The [selection commit](https://github.com/Glaz-j/pyrua-surrol/commit/e5c83c29adf89dd8adbb81b8dc1488f8579847f5) fixes the ten executed Python cells from the [ten-task seed-0 development archive](../agent-evaluation-development-v2-20261117/README.md), including the unsuccessful development policy. The [protocol](protocol.json) records the source member and exact SHA-256 of every program. Programs read the live public robot interface and start in a new process and workspace on each scene. The runner matches the original B0 initial scene, observation, images, moving-target path and runtime fingerprints. It checks the environment verdict against the recorded final states. This is a post-hoc supplement using the original B0 scene set and separate from the 2,700 registered attempts.

The development programs originally consumed ten requests and 112,014 reported tokens. Deploying them used zero additional model requests. The paired fresh CaP-high programs consumed 100 requests and 1,125,820 reported tokens.

## Two discordant pairs

On BiPegTransfer seeds 871002 and 871003, the scene-specific policies returned after steps 18 and 21 with no gripper command. The frozen policy established donor and receiver holds and completed at steps 41 and 32. The [paired receipts](pairs.json) retain the frozen primitive sequence and its post-action state. The fresh records are in [batch 016](../agent-evaluation-formal-v1-20261117/batches/batch_016_B0/) and [batch 040](../agent-evaluation-formal-v1-20261117/batches/batch_040_B0/). The [summary](summary.json) includes all ten task rows. Each task has one development program, so the comparison does not estimate variation across program banks.

## Reproduction

From the repository root, in the compatible SurRoL Linux environment:

~~~bash
python scripts/frozen_cap_control.py freeze
python scripts/frozen_cap_control.py run --workers 4
~~~

The first command reconstructs the published policy bytes from the development archive. The second executes all deployments and writes the receipts and summary. To verify the stored pairs and rebuild the summary without running a simulator, use:

~~~bash
python scripts/frozen_cap_control.py summarize
~~~
