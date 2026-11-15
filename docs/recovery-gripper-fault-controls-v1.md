# Fixed recovery controls under the qualified gripper fault

Prerequisite: all six original-program interface qualification attempts pass,
including disabled-fault whole-trajectory parity. Reuse that complete original
cohort, never rerun or replace its failures. It contains three source-100 tasks,
scene 4100, clean and step-22/23/24 fail-open command conditions. The dual-arm
fault targets donor arm 1. This is exposed development evidence.

Execute two previously compiled, unchanged controls on all six cases: simple
endpoint continuation with no variable updates (`none`) and the same physical
recovery plus fixed xy updates (`xy`). Copy the exact published applications
from the fresh-source compilation inventory; do not tune code, action parameters,
observation schedule, recovery invocation count or task horizon. Twelve new
native attempts, zero model calls and zero retries. Freeze every application and
case before execution. Every original and compiled program uses the native
50-step horizon. Query costs differ from original and must be reported.

Audit native jobs, exact source/application provenance, budget and receipts,
runtime binding decisions/committed values, the gripper-only transformation,
window events, unchanged task goals and common initial states. Within each
controller, clean/fault action prefixes must match through the pre-fault window,
including the first requested action at step 22. A fixed host-clock intervention
can occur in different execution stages under different controllers; report
actual changed commands and holding losses, without asserting stage matching.

Report all six cases per control, clean and fault outcomes separately, clean
regressions, repaired fault cases, physical steps and public queries. Compare
cost only for common successful episodes. Physical steps spent after an induced
failure remain charged. Faults with no observed holding loss remain command
faults; do not relabel them as dropping an already attached object.

This study asks whether the existing strong simple controls already solve the
new failures. It does not evaluate automatic recovery synthesis, independent
search stability or transfer. If fixed xy already solves everything, do not
generate a model policy to rediscover it. If failures remain, inspect whether
grasp acquisition, attachment loss, monitor placement, target geometry or the
remaining budget limits recovery; use that evidence to define a separate
prospective multi-step repair comparison including a hand-written regrasp control.
