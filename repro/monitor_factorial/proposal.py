"""Same proposal capacity for independent A search and coupled search."""
import copy
from repro.monitor_evolution.proposal import TOOL,validate_population

SYSTEM='''Improve a native robot program/monitor pair using physical counterexamples. Submit TWO distinct revised pairs.
Use unique short ids matching [a-z][a-z0-9_]{0,39}. Each pair contains rationale, policy_rules, monitor_expression,
repair_body and failure_boundary. Prefer changes justified by actual failures, unnecessary interventions and costs.
The same pair is applied to every supplied program; no task-name, scene, seed, source-id or private-state dispatch.
Policy rules are local AST CALL rewrites. before/after use the SAME public robo method; CAP_ variables bind
expression roles. Capture predicates are expression, pure_expression (no calls), number (numeric literal), name.
capture_types must cover every capture. after cannot introduce unbound captures or remove matched keyword names.
Positional arguments match exactly; keyword patterns match a subset and other keywords are preserved.
selection is first, last or all lexical sites across source cells, not dynamic execution order. At most four rules.

Execution uses the native source Python cells with their shared namespace. Checks are inserted at completed cell
boundaries, NOT every move endpoint. Inputs to monitor_expression and repair_body are state, previous, result,
target, gripper, arm, yaw, pitch, tol, speed, cap, budget, np, math. result/target describe the last move of the arm;
gripper may reflect a subsequent gripper command. previous is the last actually queried public state. A check
pays for a fresh state; direct local repair can receive cached state, so use the supplied actual remaining budget.
monitor_expression is pure Python arithmetic/np/math, returns bool, and cannot call robo or mutate anything.
repair_body is a local function BODY with the same inputs and public robo API. End with return result or another
native Move. No imports, helpers, global/nonlocal, classes, private/task fields, file/network access, resets, or
names beginning pl_ or ev_. At most two local repair invocations per episode; the original 50-step horizon holds.
Source cells continue after a repair. Do not assume repairing physics updates source variables or obsolete goals.
Native task success is evaluated independently; prose and monitor predicates cannot redefine completion.

The host can continue, check one arm, refresh both arms, invoke local repair, or call a separate online model.
The latter has one actual request per episode, charged in tokens and time, and never appears inside your code.
The independent A branch receives fixed-monitor outcomes and counterfactual repair evidence. It never receives a
fitted allocation model or learned-policy score. The joint branch also receives those allocation outcomes and
may change the pair to improve its interaction with allocation. Both branches have identical candidate limits
and per-candidate intervention caps. Retain limitations and negative evidence; do not claim success in rationale.
'''
