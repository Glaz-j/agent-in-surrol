# Joint structure and parameter optimization

Use every trace-profile synthesis parent: three tasks, two independent
generations each. This arm is selected by its intended function, not by its
observed success. Apply both previously declared displacement-cap multipliers,
1.15 and 1.30, respecting the native maximum. Preserve all waypoints, branches,
gripper operations and per-call action budgets. The twelve derived candidates
require zero additional model calls. This first experiment is a fixed grid,
not Bayesian optimization or evidence of a learned optimizer.

Run each child on the same twelve development cases per task (seeds 0–3 crossed
with clean, position and attenuation), for 144 evaluations. Compare against its
own unmodified generated parent, the original P0 program and parameter-only P0
children. Report both factors and both generation replicates; no per-case oracle
selection. Generation construction cost remains attributable to the parents;
all joint parameter evaluations count toward search cost.

The joint executor copies the frozen efficiency executor with only explicit
ancestor validation/archiving, package identity and schema changes. It uses the
same native ArmToolkit, runtime and environment instrumentation. Before the
joint matrix, all six unchanged parents must reproduce their archived seed-0
clean action sequences, public primitive traces and final states exactly. The
separate package avoids changing evaluator identities of already running jobs.

Each derived candidate names its generated program as its direct parent. The
full ancestor chain must terminate at the original source policy, and the audit
reconstructs the numerical transformation. The generated parent must never be
silently relabeled as P0 to satisfy a direct-parent validator.

This is development screening. Select any final parameter only on the declared
development bank; freeze it before independent confirmation. Compare motion
efficiency on common successes and show failures separately. Changed runtime
preflight overhead is not counted as a robot-motion improvement.
