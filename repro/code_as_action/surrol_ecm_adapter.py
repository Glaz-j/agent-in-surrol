"""SurRoL 侧的 PyRUA-Lean ``robo`` 接口（阶段 3：ECM 运动层）。

ECM 是 SurRoL 里的**内窥镜臂**，和 PSM 完全不同的两只手：

* PSM 是 5 维动作（3 位置 + 1 偏航/俯仰 + 1 夹爪），末端是能抓东西的钳子；
* ECM 是 4 个关节（2 转动 + 1 插入 + 1 转动），末端是**相机**，没有夹爪。

所以这里是一个独立的 robot 类 ``EcmRobot``，不复用 ``SurrolRobot``：可用的原语
不一样（没有 ``set_gripper``），能读的状态也不一样（多了「画面歪了多少度」）。

两个任务
--------
``ECMReach``（``ACTION_MODE='dmove'``，3 维）
    把相机末端送到工作区里一个随机点。动作 = RCM 坐标系里的位置增量，1 个 action
    单位 = ``0.01 * SCALING`` 个世界单位。``achieved_goal`` 就是末端位置。

``MisOrient``（``ACTION_MODE='droll'``，1 维）
    只有 roll 关节能动。``achieved_goal`` 是一个标量：当前相机坐标系相对「自然光
    投影模型」目标坐标系的**面内旋转角**（弧度，带符号）。任务要求把它压到
    ``distance_threshold = 0.01`` 以内。

    实测（seed 0，其余关节不动）：``misorientation ≈ -(roll - roll0) + mis0`` ——
    斜率刚好是 -1，和一个纯 roll 关节的几何一致；每个 action 单位 = 3°，实际
    走 2.76°。所以一条策略只要做一次两点标定就能算出「转到哪里 mis=0」。

坐标约定
--------
ECM 的 ``SCALING = 1.``，所以世界单位就是米（PSM 的 ``SCALING = 5``）。代码里
一律用 ``self._max_step = 0.01 * SCALING`` 表达「一个 action 单位能走多远」，
不写死米数。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from pyrualean._backend import ToolError
from pyrualean._robot import RobotBase

from surrol.utils.pybullet_utils import get_link_pose

#: 本阶段支持的任务：两个 ECM 运动任务（不含需要图像的两个跟踪任务）。
SUPPORTED_TASKS: tuple[str, ...] = ("ECMReach", "MisOrient")


# --------------------------------------------------------------------------- #
# 结果类型：会被 pyrualean.prompt.api_reference 自动渲染成模型可见文档
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class EcmState:
    """Proprioceptive snapshot of the endoscope at the latest step.

    step: simulator steps consumed in this episode so far (0 = untouched scene).
    steps_left: steps remaining before the episode is truncated.
    eef_pos: [x, y, z] of the endoscope's end effector in WORLD UNITS.  This
        is the point ``move_to`` servos, and on ``ECMReach`` it is also the
        point the task tracks.
    misorientation: signed in-plane rotation of the endoscope image against the
        target view, RADIANS.  Only ``MisOrient`` reports it (``None`` on
        ``ECMReach``).  The task succeeds once ``|misorientation|`` drops below
        ``success_radius``.  Sign convention: rolling the joint by +d degrees
        changes it by about -d degrees, so to zero it you roll by
        ``+misorientation`` (in degrees).
    roll_deg: the roll joint angle, DEGREES.  This is the only joint
        ``roll_to`` / ``roll_by`` move, and the only one that changes
        ``misorientation``.  Joint limits are +-90 degrees.
    achieved_goal: the task's own tracked quantity, as a tuple.  ``ECMReach``
        reports the eef position (3 numbers); ``MisOrient`` reports the
        misorientation (1 number, radians).
    desired_goal: where ``achieved_goal`` has to end up.
    goal_dist: ``|achieved_goal - desired_goal|``.  Success fires when it drops
        below ``success_radius``.
    success_radius: the task's distance threshold.  ``ECMReach`` 0.005 world
        units, ``MisOrient`` 0.01 rad.  Aim comfortably inside it: the servo's
        ``tol`` should be a fraction of this.
    success: the simulator's own success predicate has fired (sticky).
    terminated: alias of ``success`` (the episode is over when it is True).
    truncated: the step budget is exhausted (the episode is over).
    mode: ``"move"`` when the task is driven by ``move_to`` (``ECMReach``),
        ``"roll"`` when it is driven by ``roll_to`` (``MisOrient``).  Calling
        the primitive the other mode owns is an error, not a no-op.
    world_scale: how many world units make one metre (ECM's ``SCALING``).
    """

    step: int
    steps_left: int
    eef_pos: tuple[float, float, float]
    misorientation: float | None
    roll_deg: float
    achieved_goal: tuple[float, ...]
    desired_goal: tuple[float, ...]
    goal_dist: float
    success_radius: float
    success: bool
    terminated: bool
    truncated: bool
    mode: str
    world_scale: float


@dataclass(frozen=True)
class EcmMove:
    """Outcome of ``move_to`` on the endoscope.

    target_xyz: the commanded target, world units.
    start_xyz / final_xyz: eef position before / after the servo.
    final_dist: residual ``|target_xyz - final_xyz|``, world units.
    reached: ``final_dist <= tol``, OR the task succeeded first.  The
        success radius (0.005) is wider than the default ``tol`` (0.001), so a
        winning run normally ends before the servo settles and still reports
        ``reached=True`` with ``terminated=True``.  False means the servo
        stalled - the target is outside the RCM workspace or the inverse
        kinematics gave up there.  Re-plan; the arm does not drift past the
        limit.
    steps_used / max_steps: simulator steps consumed / allowed.
    terminated / truncated: episode flags after the move.
    """

    target_xyz: tuple[float, float, float]
    start_xyz: tuple[float, float, float]
    final_xyz: tuple[float, float, float]
    final_dist: float
    reached: bool
    steps_used: int
    max_steps: int
    terminated: bool
    truncated: bool


@dataclass(frozen=True)
class Roll:
    """Outcome of ``roll_to`` / ``roll_by``.

    target_deg: the commanded roll joint angle, degrees.
    start_deg / final_deg: roll joint angle before / after the servo.
    error_deg: residual ``target_deg - final_deg``.
    reached: ``|error_deg| <= tol_deg``, OR the task succeeded first.  The
        task's success radius (0.01 rad = 0.57 degree) is wider than the
        default ``tol_deg`` (0.1 degree), so a winning run normally ends
        before the joint settles - check ``terminated`` too.
    misorientation_before / misorientation_after: the task's own signal before
        and after, radians.  Use the pair to calibrate how roll maps to
        misorientation (one probe is enough: the slope is about -1).
    steps_used / max_steps: simulator steps consumed / allowed.
    terminated / truncated: episode flags after the call.
    """

    target_deg: float
    start_deg: float
    final_deg: float
    error_deg: float
    reached: bool
    misorientation_before: float | None
    misorientation_after: float | None
    steps_used: int
    max_steps: int
    terminated: bool
    truncated: bool


# --------------------------------------------------------------------------- #
# 后端
# --------------------------------------------------------------------------- #


class EcmBackend:
    """Drive one SurRoL ECM episode through PyRUA-Lean's ``Backend`` protocol."""

    def __init__(
        self,
        task: str = "ECMReach",
        *,
        seed: int | None = 0,
        max_episode_steps: int | None = None,
    ) -> None:
        if task not in SUPPORTED_TASKS:
            raise ValueError(f"task must be one of {SUPPORTED_TASKS}, got {task!r}")

        from repro.surrol_compat import MAX_STEPS, make_surrol_env

        self.task = task
        self._max_steps = int(max_episode_steps or MAX_STEPS[task])
        self._env = make_surrol_env(task, max_episode_steps=self._max_steps)
        self.base = self._env.unwrapped  # SurRoLGymEnv

        env = self.base._env
        self._inner = env
        self._ecm = env.ecm
        self._scaling = float(getattr(env, "SCALING", 1.0))
        self._max_step = 0.01 * self._scaling  # 单个 action 单位对应的世界位移
        self._action_mode = str(getattr(env, "ACTION_MODE", "dmove"))
        self._action_size = int(getattr(env, "ACTION_SIZE", 3))
        if self._action_mode not in ("dmove", "droll"):
            self._env.close()
            raise ValueError(f"{task} has unsupported ACTION_MODE={self._action_mode!r}")
        self._mode = "move" if self._action_mode == "dmove" else "roll"
        self._success_radius = float(getattr(env, "distance_threshold", 0.005))
        # droll: action *= deg2rad(3)，且只加在第 3 号关节上。
        self._roll_step_deg = 3.0
        self._roll_index = 3
        self._roll_limit_deg = 85.0  # 官方 joint 上限 ±90°，留 5° 余量
        # move_to 的默认停止阈值：成功半径的 1/5。
        self._default_tol = 0.2 * self._success_radius
        # 默认单步位移对齐官方 oracle 的量级（0.2 * 单步上限）。
        self._default_step_clip = 0.4 * self._max_step
        self._default_roll_tol_deg = 0.1

        self._steps = 0
        self._total_steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._obs: dict[str, Any] = {}
        self._task_language = ""

        self.reset(seed=seed)

    # -- lifecycle ---------------------------------------------------------- #

    def reset(self, *, seed: int | None = None) -> dict[str, Any]:
        obs, _ = self._env.reset(seed=seed)
        self._obs = obs
        self._steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._task_language = str(getattr(self._inner, "task_language", "") or "") or (
            "ECMReach: drive the endoscope end effector onto the target point"
            if self.task == "ECMReach"
            else "MisOrient: roll the endoscope until its view is no longer rotated"
        )
        return self._envelope({"step": 0})

    def close(self) -> None:
        try:
            self._env.close()
        except Exception:  # noqa: BLE001 - best effort
            pass

    # -- Backend protocol --------------------------------------------------- #

    def execute_tool(self, name: str, input_dict: dict[str, Any]) -> Any:
        if name == "view_env_state":
            return self._envelope({"step": self._steps})
        if name == "move_to":
            return self._envelope(self._move_to(input_dict))
        if name == "roll_to":
            return self._envelope(self._roll_to(input_dict))
        if name == "roll_by":
            return self._envelope(self._roll_by(input_dict))
        raise ToolError(name, f"unknown tool {name!r}")

    def solved(self) -> bool:
        return self._success

    def artifact(self, name: str, step: int = -1) -> bytes:
        raise ToolError("artifact", "the ECM motion layer records no images/artifacts")

    def env_steps(self) -> int | None:
        return self._total_steps

    def cancel(self) -> None:
        self._cancelled = True

    # -- observation -------------------------------------------------------- #

    def _eef_pos(self) -> np.ndarray:
        pos, _ = get_link_pose(self._ecm.body, self._ecm.EEF_LINK_INDEX)
        return np.asarray(pos, dtype=np.float64)

    def _roll_deg(self) -> float:
        return math.degrees(float(self._ecm.get_current_joint_position()[self._roll_index]))

    def _misorientation(self) -> float | None:
        if self._mode != "roll":
            return None
        achieved = np.asarray(self._obs.get("achieved_goal", []), dtype=float).ravel()
        return float(achieved[0]) if achieved.size else None

    def _state_payload(self) -> dict[str, Any]:
        achieved = tuple(
            float(v) for v in np.asarray(self._obs.get("achieved_goal", []), dtype=float).ravel()
        )
        desired = tuple(
            float(v) for v in np.asarray(self._obs.get("desired_goal", []), dtype=float).ravel()
        )
        if len(achieved) == len(desired) and achieved:
            goal_dist = float(np.linalg.norm(np.asarray(achieved) - np.asarray(desired)))
        else:
            goal_dist = math.inf
        eef = self._eef_pos()
        return {
            "step": int(self._steps),
            "steps_left": int(max(0, self._max_steps - self._steps)),
            "eef_pos": [round(float(v), 6) for v in eef],
            "misorientation": self._misorientation(),
            "roll_deg": round(self._roll_deg(), 4),
            "achieved_goal": [round(v, 6) for v in achieved],
            "desired_goal": [round(v, 6) for v in desired],
            "goal_dist": round(goal_dist, 6),
            "success_radius": self._success_radius,
            "success": bool(self._success),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "mode": self._mode,
            "world_scale": self._scaling,
        }

    def _envelope(self, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "step": int(self._steps),
            "task_language": self._task_language,
            "state": self._state_payload(),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "log": {"result": dict(result, step=int(self._steps))},
        }

    # -- simulation --------------------------------------------------------- #

    def _step(self, action: np.ndarray) -> None:
        if self._cancelled or self._success or self._truncated:
            return
        obs, _reward, _terminated, truncated, info = self._env.step(
            np.asarray(action, dtype=np.float64)
        )
        self._obs = obs
        self._steps += 1
        self._total_steps += 1
        if float(info.get("is_success", 0.0)) > 0.5:
            self._success = True
        if bool(truncated) or self._steps >= self._max_steps:
            self._truncated = True

    # -- tools -------------------------------------------------------------- #

    def _require_mode(self, tool: str, wanted: str) -> None:
        if self._mode != wanted:
            other = "roll_to/roll_by" if wanted == "move" else "move_to"
            raise ToolError(
                tool,
                f"{self.task} is driven by {other} (mode={self._mode!r}), not {tool}",
            )

    def _move_to(self, req: dict[str, Any]) -> dict[str, Any]:
        self._require_mode("move_to", "move")
        raw = req.get("xyz")
        try:
            target = np.asarray([float(v) for v in raw], dtype=np.float64)
        except (TypeError, ValueError):
            raise ToolError("move_to", "xyz must be three finite numbers") from None
        if target.shape != (3,) or not np.all(np.isfinite(target)):
            raise ToolError("move_to", "xyz must be three finite numbers")

        step_clip = req.get("step_clip")
        step_clip = self._default_step_clip if step_clip is None else float(step_clip)
        if not 0.0 < step_clip <= self._max_step:
            raise ToolError(
                "move_to",
                f"step_clip must be in (0, {self._max_step:.5f}] world units "
                f"(the per-step limit), got {step_clip!r}",
            )
        tol = req.get("tol")
        tol = self._default_tol if tol is None else float(tol)
        if tol <= 0.0:
            raise ToolError("move_to", "tol must be positive")
        max_steps = int(req.get("max_steps", 40))

        start = self._eef_pos()
        start_step = self._steps
        # 世界位移 -> RCM 系的 action。RCM 系固定（wTr 在 __init__ 里算好后不再变），
        # 所以每步用同一个旋转矩阵。
        rot = np.asarray(self._ecm.wTr, dtype=np.float64)[:3, :3]
        prev = math.inf
        stall = 0
        for _ in range(max_steps):
            if self._cancelled or self._success or self._truncated:
                break
            err = target - self._eef_pos()
            dist = float(np.linalg.norm(err))
            if dist <= tol:
                break
            # 连续 3 步没有进展 = 目标在 RCM 可达域外 / IK 无解，提前收手。
            stall = 0 if dist < prev - 1e-5 else stall + 1
            prev = dist
            if stall >= 3:
                break
            d_world = np.clip(err / step_clip, -1.0, 1.0) * step_clip
            self._step(np.clip(rot.T @ d_world / self._max_step, -1.0, 1.0))

        final = self._eef_pos()
        final_dist = float(np.linalg.norm(target - final))
        return {
            "target_xyz": [float(v) for v in target],
            "start_xyz": [float(v) for v in start],
            "final_xyz": [float(v) for v in final],
            "final_dist": final_dist,
            "reached": bool(final_dist <= tol or self._success),
            "steps_used": int(self._steps - start_step),
            "max_steps": max_steps,
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
        }

    def _servo_roll(self, target_deg: float, *, tol_deg: float, max_steps: int) -> dict[str, Any]:
        start_deg = self._roll_deg()
        mis_before = self._misorientation()
        start_step = self._steps
        prev = math.inf
        stall = 0
        for _ in range(max_steps):
            if self._cancelled or self._success or self._truncated:
                break
            err = target_deg - self._roll_deg()
            if abs(err) <= tol_deg:
                break
            stall = 0 if abs(err) < prev - 1e-6 else stall + 1
            prev = abs(err)
            if stall >= 3:
                break
            cmd = float(np.clip(err / self._roll_step_deg, -1.0, 1.0))
            self._step(np.asarray([cmd], dtype=np.float64))

        final_deg = self._roll_deg()
        error = float(target_deg - final_deg)
        return {
            "target_deg": float(target_deg),
            "start_deg": start_deg,
            "final_deg": final_deg,
            "error_deg": error,
            "reached": bool(abs(error) <= tol_deg or self._success),
            "misorientation_before": mis_before,
            "misorientation_after": self._misorientation(),
            "steps_used": int(self._steps - start_step),
            "max_steps": max_steps,
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
        }

    def _roll_to(self, req: dict[str, Any]) -> dict[str, Any]:
        self._require_mode("roll_to", "roll")
        try:
            target = float(req.get("deg"))
        except (TypeError, ValueError):
            raise ToolError("roll_to", "deg must be a number") from None
        if not math.isfinite(target):
            raise ToolError("roll_to", "deg must be finite")
        target = float(np.clip(target, -self._roll_limit_deg, self._roll_limit_deg))
        tol_deg = req.get("tol_deg")
        tol_deg = self._default_roll_tol_deg if tol_deg is None else float(tol_deg)
        if tol_deg <= 0.0:
            raise ToolError("roll_to", "tol_deg must be positive")
        return self._servo_roll(
            target, tol_deg=tol_deg, max_steps=int(req.get("max_steps", 40))
        )

    def _roll_by(self, req: dict[str, Any]) -> dict[str, Any]:
        self._require_mode("roll_by", "roll")
        try:
            delta = float(req.get("deg"))
        except (TypeError, ValueError):
            raise ToolError("roll_by", "deg must be a number") from None
        if not math.isfinite(delta):
            raise ToolError("roll_by", "deg must be finite")
        target = float(np.clip(self._roll_deg() + delta, -self._roll_limit_deg, self._roll_limit_deg))
        tol_deg = req.get("tol_deg")
        tol_deg = self._default_roll_tol_deg if tol_deg is None else float(tol_deg)
        if tol_deg <= 0.0:
            raise ToolError("roll_by", "tol_deg must be positive")
        return self._servo_roll(
            target, tol_deg=tol_deg, max_steps=int(req.get("max_steps", 40))
        )


# --------------------------------------------------------------------------- #
# 机器人：模型唯一能看到的对象
# --------------------------------------------------------------------------- #


class EcmRobot(RobotBase):
    """A dVRK endoscope (ECM) in the SurRoL simulator.

    The endoscope has NO jaws and NO image you can look at: every geometric
    fact is a number in ``state()``.  It has four joints; what you can command
    depends on the task, and ``state().mode`` says which:

    * ``mode="move"`` (``ECMReach``): ``move_to`` drives the end effector to a
      world position.  The task tracks that same point.
    * ``mode="roll"`` (``MisOrient``): only the roll joint can move, so
      ``roll_to`` / ``roll_by`` turn the endoscope and the task tracks
      ``state().misorientation``, the in-plane rotation of the view.  Rolling
      by +d degrees changes the misorientation by about -d degrees, but the
      offset between the two is unknown, so one probe plus one interpolated
      target is the reliable recipe - see ``roll_by``.

    Positions are WORLD UNITS.  The ECM's ``SCALING`` is 1, so they happen to
    be metres; read ``state().world_scale`` instead of assuming.  One action
    step moves the end effector at most ``0.01 * world_scale`` world units and
    rolls at most 3 degrees.  The episode ends when the simulator's success
    predicate fires (``terminated``) or the step budget runs out
    (``truncated``).
    """

    NAME = "surrol_ecm"
    RESULT_TYPES = (EcmState, EcmMove, Roll)
    STATEFUL_TOOLS = frozenset({"move_to", "roll_to", "roll_by"})
    ABSENT_MEMBERS = frozenset({"image", "world_map", "show", "artifact"})
    SUMMARY_KEYS = (
        "step",
        "steps_left",
        "final_dist",
        "reached",
        "error_deg",
        "misorientation",
        "goal_dist",
        "terminated",
        "truncated",
    )

    # -- observation -------------------------------------------------------- #

    @property
    def world_scale(self) -> float:
        """How many world units make one metre (the ECM's ``SCALING``)."""
        return float(getattr(self._backend, "_scaling", 1.0))

    @property
    def task(self) -> str:
        """The task instruction given by the simulator (authoritative)."""
        return str(getattr(self._backend, "_task_language", ""))

    @property
    def mode(self) -> str:
        """``"move"`` (``move_to``) or ``"roll"`` (``roll_to``)."""
        return str(getattr(self._backend, "_mode", "move"))

    def state(self, step: int = -1) -> EcmState:
        """Read the endoscope state at ``step`` (``-1`` = latest).

        Cheap and always allowed, even after the episode has ended.
        """
        payload = self._readonly(self.STATE_TOOL, {"step": int(step)})
        state = self._state_from_envelope(payload)
        if step == -1:
            self._last_state = state
        return state

    # -- tools -------------------------------------------------------------- #

    def move_to(
        self,
        xyz: list[float],
        *,
        tol: float | None = None,
        step_clip: float | None = None,
        max_steps: int = 40,
    ) -> EcmMove:
        """Servo the endoscope end effector to a world position.

        Only available on the ``mode="move"`` task (``ECMReach``).

        A proportional servo: each simulator step moves the end effector by at
        most ``step_clip`` toward ``xyz`` and stops inside ``tol``.  It is
        closed-loop on the measured position, so it converges even though the
        arm lags; no need to split long moves by hand.

        The endoscope pivots about a fixed remote centre, so the path between
        two points is an ARC, not a straight line - but that is the controller's
        problem, not yours: just name the target.

        Args:
            xyz: target [x, y, z] in WORLD UNITS, same frame as
                ``state().eef_pos`` and ``state().desired_goal``.  On
                ``ECMReach`` the answer is usually just ``state().desired_goal``.
                Targets outside the reachable cone stall; they do not drift.
            tol: stop when within this distance (world units).  Default is
                a fifth of ``state().success_radius`` (1 mm), which leaves
                margin for the arm to settle.
            step_clip: per-step travel cap (world units), in
                ``(0, 0.01 * world_scale]``.  Default ``0.4 * 0.01 * world_scale``:
                the official scripted expert's pace.  There is nothing to drop
                here, so raising it to the single-step limit just saves steps.
            max_steps: simulator step budget for this call.
        Returns:
            EcmMove; check ``reached`` - a stalled servo returns normally.
        """
        target = tuple(float(v) for v in (xyz or ()))
        if len(target) != 3:
            raise ValueError(f"xyz must be three numbers, got {xyz!r}")
        return self._stateful(
            "move_to",
            {
                "xyz": list(target),
                "tol": None if tol is None else float(tol),
                "step_clip": None if step_clip is None else float(step_clip),
                "max_steps": int(max_steps),
            },
            lambda payload: _build_move(payload, target, max_steps),
        )

    def roll_to(
        self,
        deg: float,
        *,
        tol_deg: float | None = None,
        max_steps: int = 40,
    ) -> Roll:
        """Servo the roll joint to an ABSOLUTE angle in degrees.

        Only available on the ``mode="roll"`` task (``MisOrient``).

        How to use it: ``state().misorientation`` is the quantity the task
        scores, not the roll angle, and the two differ by an unknown constant.
        Measure it, turn a known amount, measure again (that is
        ``roll_by``), then aim at the roll angle that interpolates
        ``misorientation == 0``.  One probe is enough: the relation is linear
        with slope about -1 and does not change during the episode.

        The joint stops at +-90 degrees, so the target is clipped to +-85.

        Args:
            deg: target roll joint angle, degrees.
            tol_deg: stop when within this many degrees of the target.  Default
                0.1 degree - far below the task's own tolerance (0.57 degree),
                so the servo, not this, decides when you are done.
            max_steps: simulator step budget for this call.
        Returns:
            Roll; check ``reached`` and ``misorientation_after``.
        """
        return self._stateful(
            "roll_to",
            {
                "deg": float(deg),
                "tol_deg": None if tol_deg is None else float(tol_deg),
                "max_steps": int(max_steps),
            },
            lambda payload: _build_roll(payload, max_steps),
        )

    def roll_by(
        self,
        deg: float,
        *,
        tol_deg: float | None = None,
        max_steps: int = 40,
    ) -> Roll:
        """Turn the roll joint by a RELATIVE angle in degrees.

        Only available on the ``mode="roll"`` task (``MisOrient``).

        This is the calibration primitive: ``roll_by(6.0)`` then compare
        ``Roll.misorientation_before`` with ``misorientation_after`` to learn
        how roll moves the score, and solve for the roll angle that zeroes it.
        A positive roll change lowers ``misorientation`` by about the same
        amount (slope -1).

        Args:
            deg: relative roll change, degrees.  Negative turns the other way.
            tol_deg: stop when within this many degrees of the goal angle.
            max_steps: simulator step budget for this call.
        Returns:
            Roll; ``misorientation_before`` / ``_after`` bracket the probe.
        """
        return self._stateful(
            "roll_by",
            {
                "deg": float(deg),
                "tol_deg": None if tol_deg is None else float(tol_deg),
                "max_steps": int(max_steps),
            },
            lambda payload: _build_roll(payload, max_steps),
        )

    # -- payload -> result -------------------------------------------------- #

    def _state_from_envelope(self, envelope: dict[str, Any]) -> EcmState:
        payload = envelope.get("state") if isinstance(envelope, dict) else None
        payload = payload or {}
        goal = _tuple_n(payload.get("achieved_goal"))
        desired = _tuple_n(payload.get("desired_goal"))
        eef = _tuple_n(payload.get("eef_pos")) or (0.0, 0.0, 0.0)
        mis = payload.get("misorientation")
        return EcmState(
            step=int(payload.get("step", 0)),
            steps_left=int(payload.get("steps_left", 0)),
            eef_pos=eef,
            misorientation=None if mis is None else float(mis),
            roll_deg=float(payload.get("roll_deg", 0.0)),
            achieved_goal=goal,
            desired_goal=desired,
            goal_dist=float(payload.get("goal_dist", math.inf)),
            success_radius=float(payload.get("success_radius", 0.005)),
            success=bool(payload.get("success", envelope.get("terminated", False))),
            terminated=bool(payload.get("terminated", envelope.get("terminated", False))),
            truncated=bool(payload.get("truncated", envelope.get("truncated", False))),
            mode=str(payload.get("mode", "move")),
            world_scale=float(payload.get("world_scale", 1.0)),
        )

    def _summary_dict(self) -> dict[str, Any]:
        return self._summary("state", {}) if self._last_state is not None else {}


# --------------------------------------------------------------------------- #
# 小工具
# --------------------------------------------------------------------------- #


def _tuple_n(value: Any) -> tuple[float, ...]:
    if value is None:
        return ()
    try:
        return tuple(float(v) for v in value)
    except (TypeError, ValueError):
        return ()


def _tuple3(value: Any) -> tuple[float, float, float]:
    vals = _tuple_n(value)
    return (vals + (0.0, 0.0, 0.0))[:3]  # type: ignore[return-value]


def _build_move(payload: dict[str, Any], target: tuple[float, float, float], max_steps: int) -> EcmMove:
    final = _tuple3(payload.get("final_xyz"))
    return EcmMove(
        target_xyz=_tuple3(payload.get("target_xyz")) if payload.get("target_xyz") else target,
        start_xyz=_tuple3(payload.get("start_xyz")) if payload.get("start_xyz") else final,
        final_xyz=final,
        final_dist=float(payload.get("final_dist", math.inf)),
        reached=bool(payload.get("reached", False)),
        steps_used=int(payload.get("steps_used", 0)),
        max_steps=int(payload.get("max_steps", max_steps)),
        terminated=bool(payload.get("terminated")),
        truncated=bool(payload.get("truncated")),
    )


def _build_roll(payload: dict[str, Any], max_steps: int) -> Roll:
    before = payload.get("misorientation_before")
    after = payload.get("misorientation_after")
    return Roll(
        target_deg=float(payload.get("target_deg", 0.0)),
        start_deg=float(payload.get("start_deg", 0.0)),
        final_deg=float(payload.get("final_deg", 0.0)),
        error_deg=float(payload.get("error_deg", 0.0)),
        reached=bool(payload.get("reached", False)),
        misorientation_before=None if before is None else float(before),
        misorientation_after=None if after is None else float(after),
        steps_used=int(payload.get("steps_used", 0)),
        max_steps=int(payload.get("max_steps", max_steps)),
        terminated=bool(payload.get("terminated")),
        truncated=bool(payload.get("truncated")),
    )


# --------------------------------------------------------------------------- #
# 注册：把 ECM 挂到 pyrualean.robots 的适配表上（不改源码）
# --------------------------------------------------------------------------- #

ADAPTER = None  # 延迟构造，避免在 import 期就拉起 pyrualean.robots


def register() -> Any:
    """Register ``EcmRobot`` as the ``surrol_ecm`` robot of PyRUA-Lean."""
    global ADAPTER
    import sys as _sys

    import pyrualean.robots as _robots
    from pyrualean.robots import RobotAdapter

    if ADAPTER is None:
        ADAPTER = RobotAdapter(
            name="surrol_ecm",
            robot_cls=EcmRobot,
            host="",
            knowledge="surrol_ecm",
            blurb=(
                "a dVRK endoscope (ECM) with a camera instead of jaws, "
                "inside the SurRoL surgical-robot simulator"
            ),
            show_examples="",
        )
    if "surrol_ecm" not in _robots.ROBOTS:
        _robots.ROBOTS = tuple(_robots.ROBOTS) + ("surrol_ecm",)
    _sys.modules.setdefault("pyrualean.surrol_ecm", _sys.modules[__name__])
    return ADAPTER


__all__ = [
    "ADAPTER",
    "SUPPORTED_TASKS",
    "EcmBackend",
    "EcmMove",
    "EcmRobot",
    "EcmState",
    "Roll",
    "register",
]