"""SurRoL 侧的 PyRUA-Lean ``robo`` 接口（阶段 1：运动层 + 状态观测）。

设计
----
1. **不修改 PyRUA-Lean 源码**。只继承 ``RobotBase``，自己构造 ``RobotAdapter``，
   再在运行时把它注册进 ``pyrualean.robots``（源码目录保持只读参考）。
2. **进程内后端**。``SurrolBackend`` 直接实现 PyRUA-Lean 的 5 方法 ``Backend``
   协议，一个后端驱动一个 SurRoL 环境；一次 ``run(robo)`` = 一个 episode。
   PyBullet 的多数 API 默认 ``physicsClientId=0``，所以同进程内只允许一个
   活动环境：``close()`` 里 ``p.disconnect()`` 之后才能建下一个。
3. **信封形状**。每个工具都返回
   ``{"step": int, "state": {...}, "terminated": bool, "truncated": bool, "log": {"result": {...}}}``，
   于是 ``pyrualean._backend.unwrap()`` 会把它拆成 ``(log.result, envelope)``，
   ``RobotBase._absorb()`` 也就能锁存 terminated / truncated。

坐标约定（重要）
----------------
SurRoL 的 ``SCALING`` 会先把 workspace limits 和所有物体位姿乘上比例因子
（NeedlePick：``SCALING = 5``）。所以**世界坐标不是米**，而是"缩放后的世界单位"。
``state`` 里所有位置都用这套单位；``move_to`` 的入参也是。``world_scale`` 给出
1 米等于多少个世界单位。单步最大位移 = ``0.01 * SCALING`` 个世界单位。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pybullet as p

from pyrualean._backend import ToolError
from pyrualean._robot import RobotBase

from surrol.utils.pybullet_utils import get_link_pose, wrap_angle
from surrol.utils.robotics import get_euler_from_matrix

#: Per-task height of the grasp point above the object's ``obj_link1``, in
#: units of ``SCALING``.  Values are copied from each task's official
#: ``_sample_goal_callback`` waypoint 1 (the "approach"/"grasp" waypoint).
#:
#: IMPORTANT: those waypoints are expressed in the **EEF frame** (link 5,
#: ``psm.EEF_LINK_INDEX``), because ``PsmEnv._get_robot_state`` reads that link.
#: ``move_to`` servos the **tip** (link 8), which is a fixed child of the EEF
#: link and sits ``0.0102 * SCALING`` below it.  ``_state_payload`` therefore
#: subtracts that constant, so the ``grasp_point`` it reports is a tip target.
GRASP_EEF_OFFSET_Z: dict[str, float] = {
    "NeedlePick": -0.0007 + 0.0102,
    "GauzeRetrieve": -0.0007 + 0.0102,
    "PegTransfer": 0.003 + 0.0102,
}

#: ``desired_goal`` 定义在**工件之外的坐标系**上的任务。
#:
#: PegTransfer 的 goal 是目标**销钉**（底座）的位置，而 ``achieved_goal`` 是
#: 工件的 link1 —— 两者相差一个恒定的 ``link1 - base`` 偏移（实测模长 0.025，
#: 正好等于成功容差 0.025）。照 ``desired_goal`` 松手会稳定偏出容差：实测
#: 0/10；加上偏移后 10/10。这些任务要瞄准 ``state().place_point``。
PLACE_OFFSET_FROM_OBJECT: tuple[str, ...] = ("PegTransfer",)

#: 本阶段支持的"单臂 PSM + 5 维动作"任务（其余任务动作维度/观测不同）。
SUPPORTED_TASKS: tuple[str, ...] = (
    "NeedleReach",
    "NeedlePick",
    "GauzeRetrieve",
    "PegTransfer",
)


def _tuple3(value: Any) -> tuple[float, float, float] | None:
    """把任意长度 3 的序列转成 ``(x, y, z)``；失败返回 None。"""
    if value is None:
        return None
    try:
        vals = tuple(float(v) for v in value)
    except (TypeError, ValueError):
        return None
    return vals if len(vals) == 3 else None


def _round3(value: Any) -> list[float] | None:
    t = _tuple3(value)
    return None if t is None else [round(v, 5) for v in t]


# --------------------------------------------------------------------------- #
# 结果类型：会被 pyrualean.prompt.api_reference 自动渲染成模型可见文档
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class State:
    """Proprioceptive snapshot of the simulator at the latest step.

    step: simulator steps consumed in this episode so far (0 = untouched scene).
    steps_left: steps remaining before the episode is truncated.
    tip_pos: [x, y, z] of the tool TIP (the point between the jaws, i.e. what
        grasps) in world units.  This is the point ``move_to`` servos.
    tip_euler: [roll, pitch, yaw] of the TOOL frame, radians.  Roll and pitch
        are fixed by the arm's kinematics; only ``yaw`` (``tip_euler[2]``) is
        controllable, via ``move_to(..., target_yaw=...)``.  SurRoL's yaw
        channel turns the tool by up to 0.52 rad per full-scale action unit
        (measured), i.e. about a quarter turn in 3 steps at full scale.
    jaw_opening: jaw angle in radians: 0.0 = fully closed, 0.698 = the standard
        open command.  It stays near 0.698 while the jaws hold nothing and
        freezes at whatever it closed to when they grip an object.
    object_pos: [x, y, z] base position of the movable object, world units, or
        None for a task without a movable object.
    object_yaw: yaw of the object's GRASP POINT about the world z axis, radians.
        Pass it as ``move_to(..., target_yaw=state.object_yaw)`` before closing
        the jaws so the jaw axis lines up with the object.  This decides the
        grasp on long thin objects (the needle): approach it with the jaws
        across its axis and they close on air or slip off.  ``object_yaw +
        pi`` is the same grasp.  A flat pad (gauze) needs no alignment.
    grasp_point: [x, y, z] the point to drive the tip THROUGH in order to grip
        the object, world units, or None for a task without a movable object.
        This is the only z you should descend to; it already accounts for how
        the task's tool has to straddle the object (on some tasks the grip is a
        few millimetres above ``achieved_goal``).  Close the jaws there, then
        lift straight up.
    achieved_goal: [x, y, z] the point the task predicate tracks.  For tasks
        with a movable object this is the object's GRASP POINT (its link 1) -
        drive the tip to exactly this point to grasp it.  For reach tasks it is
        the tool tip itself.
    desired_goal: [x, y, z] where ``achieved_goal`` has to end up.
    place_point: [x, y, z] where to put the object.  Equal to ``desired_goal``
        on most tasks.  It differs when the goal is a fixture (a peg) rather
        than the object's own grasp link: PegTransfer's goal is the target
        peg, so aiming the tip there leaves the object one constant offset
        short (measured 0.025, exactly the success tolerance).  Aim at
        ``place_point`` and, because such a task wants the object to settle
        onto the fixture, release it at transport height instead of
        descending onto the goal - descending knocks it off the peg.
    goal_dist: ``|achieved_goal - desired_goal|``, world units.  Success fires
        when it drops below the task's distance threshold.
    holding: the object is rigidly attached to the tool (the simulator's grasp
        constraint exists).  SurRoL creates that constraint only AFTER a closed
        grip has lifted the object clear of the tray, so it is False right after
        ``set_gripper`` even when the grasp worked; lift first, then check.
    success: the simulator's own success predicate has fired (sticky).
    terminated: alias of ``success`` (the episode is over when it is True).
    truncated: the step budget is exhausted (the episode is over).
    world_scale: how many world units make one metre (SurRoL's ``SCALING``).
    """

    step: int
    steps_left: int
    tip_pos: tuple[float, float, float]
    tip_euler: tuple[float, float, float]
    jaw_opening: float
    object_pos: tuple[float, float, float] | None
    object_yaw: float | None
    grasp_point: tuple[float, float, float] | None
    achieved_goal: tuple[float, float, float]
    desired_goal: tuple[float, float, float]
    goal_dist: float
    holding: bool
    success: bool
    terminated: bool
    truncated: bool
    world_scale: float
    place_point: tuple[float, float, float] | None = None

    @property
    def tip_to_goal(self) -> tuple[float, float, float]:
        """Vector from the tool tip to ``desired_goal`` (add it to ``tip_pos``)."""
        return tuple(self.desired_goal[i] - self.tip_pos[i] for i in range(3))  # type: ignore[return-value]

    @property
    def tip_to_achieved(self) -> tuple[float, float, float]:
        """Vector from the tool tip to ``achieved_goal`` (the point to grasp)."""
        return tuple(
            self.achieved_goal[i] - self.tip_pos[i] for i in range(3)
        )  # type: ignore[return-value]


@dataclass(frozen=True)
class Move:
    """Outcome of ``move_to``.

    target_xyz: the commanded target.
    start_xyz / final_xyz: tool-tip position before / after the servo.
    final_dist: residual ``|target_xyz - final_xyz|``, world units.
    reached: ``final_dist <= tol``.  False means the servo stalled (IK or
        joint limit, workspace clip, or the step budget) - re-plan instead of
        assuming you arrived.
    steps_used / max_steps: simulator steps consumed / allowed.
    final_yaw: tool yaw after the move, radians (= ``state().tip_euler[2]``).
    yaw_error: residual ``target_yaw - final_yaw`` wrapped to [-pi, pi];
        0.0 when no ``target_yaw`` was requested.
    yaw_reached: the yaw servo converged.  False means this arm pose cannot
        turn the tool (the inverse kinematics solves position only for some
        workspace corners); the move still returns, it just did not rotate.
    reached: the POSITION converged (independent of yaw).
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
    final_yaw: float = 0.0
    yaw_error: float = 0.0
    yaw_reached: bool = True


@dataclass(frozen=True)
class Gripper:
    """Outcome of ``set_gripper``.

    close: the command that was held (True = close, False = open).
    steps_used: simulator steps consumed.
    jaw_opening_start / jaw_opening_final: jaw angle before / after, radians.
    jaws_blocked: the jaws stopped well before fully shut, i.e. something solid
        is between them.  A hint, not proof: it is also True when the jaws
        close on the tray or on the object from the outside.
    grasp_constraint: the simulator's rigid grasp constraint exists.  SurRoL
        only creates it AFTER a closed grip has LIFTED the object clear of the
        tray, so False here does NOT mean the grasp failed.  Close, lift with
        ``gripper=-1``, then read ``state().holding``.
    terminated / truncated: episode flags after the call.
    """

    close: bool
    steps_used: int
    jaw_opening_start: float
    jaw_opening_final: float
    jaws_blocked: bool
    grasp_constraint: bool
    terminated: bool
    truncated: bool


# --------------------------------------------------------------------------- #
# 后端：实现 pyrualean._backend.Backend 的 5 个方法
# --------------------------------------------------------------------------- #


class SurrolBackend:
    """Drive one SurRoL episode through PyRUA-Lean's ``Backend`` protocol."""

    def __init__(
        self,
        task: str = "NeedlePick",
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

        env = self.base._env  # 官方 SurRoL 任务实例
        if int(getattr(env, "ACTION_SIZE", 0)) != 5:
            self._env.close()
            raise ValueError(
                f"{task} has ACTION_SIZE={getattr(env, 'ACTION_SIZE', None)}; "
                "stage 1 only supports the 5-D single-arm PSM tasks"
            )
        self._inner = env
        self._scaling = float(getattr(env, "SCALING", 1.0))
        self._max_step = 0.01 * self._scaling  # 单个 action 单位对应的世界位移
        # move_to 的默认停止阈值。抓取的可用间隙只有 2 mm 量级，5 mm 的默认
        # 阈值会让末段停在抓取点上方、夹爪夹空，故收到 1 mm。
        self._default_tol = 0.02 * self._max_step
        # yaw 通道：实测 action[3]=0.4 一步让 EEF 偏航角变化 0.208 rad，
        # 即满幅一步 0.52 rad。作动器增益按实测值，不猜。
        self._max_yaw_step = 0.52  # rad / 单位动作（实测）
        # 临界增益的分母：cmd = err / yaw_step_clip，一步转 0.52*cmd，
        # 取 2*max_yaw_step 使误差每步减半、不会过冲。
        self._default_yaw_step_clip = 2.0 * self._max_yaw_step
        self._default_yaw_tol = math.radians(2.0)
        self._open_jaw = math.radians(40.0)  # SurRoL 的标准张开角
        # 默认单步位移对齐官方 oracle 的速度（0.4 * 单步上限）：太快会甩掉摩擦夹持
        self._default_step_clip = 0.4 * self._max_step
        self._action_size = 5

        self._steps = 0
        self._total_steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._home_tip: tuple[float, float, float] | None = None
        self._obs: dict[str, Any] = {}
        self._task_language = ""
        self._envelopes: list[dict[str, Any]] = []

        self.reset(seed=seed)

    # -- lifecycle ---------------------------------------------------------- #

    def reset(self, *, seed: int | None = None) -> dict[str, Any]:
        """Reset the simulator and return the step-0 envelope."""
        obs, _ = self._env.reset(seed=seed)
        self._obs = obs
        self._steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._envelopes = []
        self._task_language = str(getattr(self._inner, "task_language", "") or "") or (
            f"{self.task}: drive the tool tip so the tracked point reaches the goal"
        )
        self._home_tip = self._tip_pos()
        envelope = self._envelope({"step": 0})
        self._envelopes.append(envelope)
        return envelope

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
        if name == "set_gripper":
            return self._envelope(self._set_gripper(input_dict))
        if name == "home":
            return self._envelope(self._home(input_dict))
        raise ToolError(name, f"unknown tool {name!r}")

    def solved(self) -> bool:
        return self._success

    def artifact(self, name: str, step: int = -1) -> bytes:
        raise ToolError("artifact", "stage 1 has no recorded images/artifacts")

    def env_steps(self) -> int | None:
        return self._total_steps

    def cancel(self) -> None:
        self._cancelled = True

    # -- observation -------------------------------------------------------- #

    def _tip_pose(self) -> tuple[np.ndarray, np.ndarray]:
        """``(tip position, tool euler)``.

        The position is the TIP link (what grasps).  The euler angles are those of
        the TOOL frame (``EEF_LINK_INDEX``).  They come back constant for a whole
        episode: SurRoL's ``action[3]`` (yaw) channel does not move any arm joint
        in this build, so the tool keeps its initial orientation.
        """
        psm = self._inner.psm1
        pos, _ = get_link_pose(psm.body, psm.TIP_LINK_INDEX)
        pose_world = psm.pose_rcm2world(psm.get_current_position())
        eul = get_euler_from_matrix(np.asarray(pose_world)[:3, :3])
        return np.asarray(pos, dtype=np.float64), np.asarray(eul, dtype=np.float64)

    def _tip_pos(self) -> tuple[float, float, float]:
        pos, _ = self._tip_pose()
        return tuple(float(v) for v in pos)  # type: ignore[return-value]

    def _tip_minus_eef_z(self) -> float:
        """``tip_z - eef_z``: a constant of the PSM's URDF (``0.0102 * SCALING``).

        The official SurRoL waypoints and ``_get_robot_state`` live in the EEF
        frame; ``move_to`` servos the TIP.  Reading it from the simulator
        instead of hard-coding it keeps this correct if the tool is swapped.
        """
        psm = self._inner.psm1
        tip_z = float(get_link_pose(psm.body, psm.TIP_LINK_INDEX)[0][2])
        eef_z = float(get_link_pose(psm.body, psm.EEF_LINK_INDEX)[0][2])
        return tip_z - eef_z

    def _state_payload(self) -> dict[str, Any]:
        tip_pos, tip_eul = self._tip_pose()
        obs = self._inner._get_obs()
        achieved = np.asarray(obs["achieved_goal"], dtype=np.float64).ravel()
        desired = np.asarray(obs["desired_goal"], dtype=np.float64).ravel()
        obj_pos = None
        obj_yaw = None
        grasp_point = None
        if bool(getattr(self._inner, "has_object", False)):
            base_pos, _ = get_link_pose(self._inner.obj_id, -1)
            obj_pos = _round3(base_pos)
            # 抓取点取 obj_link1（工件自己的抓取坐标系），不是 base link：
            # 二者在 PegTransfer 上差 2 mm，足以让夹爪夹空。
            link_id = int(getattr(self._inner, "obj_link1", -1))
            link_pos, orn1 = get_link_pose(self._inner.obj_id, link_id)
            obj_yaw = round(float(p.getEulerFromQuaternion(orn1)[2]), 5)
            dz = GRASP_EEF_OFFSET_Z.get(self.task, 0.0) * self._scaling
            # 官方 waypoint 是 EEF 高度，换算成 move_to 的 tip 目标高度
            dz += self._tip_minus_eef_z()
            grasp_point = [
                round(float(link_pos[0]), 5),
                round(float(link_pos[1]), 5),
                round(float(link_pos[2] + dz), 5),
            ]
        place_point = [round(float(v), 5) for v in desired[:3]]
        if (
            self._task_language.split(":")[0].strip() in PLACE_OFFSET_FROM_OBJECT
            and grasp_point is not None
            and obj_pos is not None
        ):
            # 把工件自己的抓取点偏移补到目标上：工件落到销钉上时，
            # link1 会在 goal + (link1 - base)，而 success 判的是 link1。
            place_point[0] = round(place_point[0] + grasp_point[0] - obj_pos[0], 5)
            place_point[1] = round(place_point[1] + grasp_point[1] - obj_pos[1], 5)

        return {
            "step": int(self._steps),
            "steps_left": int(max(0, self._max_steps - self._steps)),
            "tip_pos": [round(float(v), 5) for v in tip_pos],
            "tip_euler": [round(float(v), 5) for v in tip_eul],
            "jaw_opening": round(float(self._inner.psm1.get_current_jaw_position()), 5),
            "object_pos": obj_pos,
            "object_yaw": obj_yaw,
            "grasp_point": grasp_point,
            "achieved_goal": [round(float(v), 5) for v in achieved[:3]],
            "desired_goal": [round(float(v), 5) for v in desired[:3]],
            "place_point": place_point,
            "goal_dist": round(float(np.linalg.norm(achieved[:3] - desired[:3])), 5),
            "holding": bool(self._grasp_constraint()),
            "success": bool(self._success),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "world_scale": self._scaling,
        }

    def _envelope(self, result: dict[str, Any]) -> dict[str, Any]:
        envelope = {
            "step": int(self._steps),
            "task_language": self._task_language,
            "state": self._state_payload(),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "log": {"result": dict(result, step=int(self._steps))},
        }
        return envelope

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

    def _apply(
        self,
        delta: np.ndarray | None = None,
        *,
        gripper: float = 1.0,
        yaw: float = 0.0,
    ) -> None:
        """送一个 5 维动作：``action[3]`` 是工具偏航角速度指令（±1 → ±0.52 rad/步）。"""
        action = np.zeros(self._action_size, dtype=np.float64)
        if delta is not None:
            action[:3] = delta
        action[3] = float(yaw)
        action[4] = float(gripper)
        self._step(action)

    def _grasp_constraint(self) -> bool:
        return getattr(self._inner, "_contact_constraint", None) is not None# -- tools -------------------------------------------------------------- #

    def _move_to(self, req: dict[str, Any]) -> dict[str, Any]:
        target = _tuple3(req.get("xyz"))
        if target is None:
            raise ToolError("move_to", "xyz must be three finite numbers")
        target_arr = np.asarray(target, dtype=np.float64)
        if not np.all(np.isfinite(target_arr)):
            raise ToolError("move_to", "xyz must be finite")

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
        max_steps = int(req.get("max_steps", 40))
        grip_req = req.get("gripper")
        if grip_req is None:
            jaw_now = float(self._inner.psm1.get_current_jaw_position())
            grip = -1.0 if jaw_now < 0.5 * self._open_jaw else 1.0
        else:
            grip = -1.0 if float(grip_req) < 0.0 else 1.0
        start_tip, start_eul = self._tip_pose()
        start_step = self._steps
        gain = step_clip / self._max_step

        target_yaw = req.get("target_yaw")
        target_yaw = None if target_yaw is None else float(target_yaw)
        yaw_tol = req.get("yaw_tol")
        yaw_tol = self._default_yaw_tol if yaw_tol is None else float(yaw_tol)
        yaw_step_clip = req.get("yaw_step_clip")
        yaw_step_clip = (
            self._default_yaw_step_clip if yaw_step_clip is None else float(yaw_step_clip)
        )
        if yaw_step_clip <= 0.0:
            raise ToolError("move_to", "yaw_step_clip must be positive")
        prev_yaw_err = math.inf
        n_yaw_stall = 0

        for _ in range(max_steps):
            if self._cancelled or self._success or self._truncated:
                break
            tip, eul = self._tip_pose()
            err = target_arr - tip
            dist = float(np.linalg.norm(err))
            pos_ok = dist <= tol
            if target_yaw is None:
                yaw_err, yaw_ok = 0.0, True
            else:
                yaw_err = float(wrap_angle(target_yaw - float(eul[2])))
                yaw_ok = abs(yaw_err) <= yaw_tol
            if pos_ok and yaw_ok:
                break
            # 该姿态下 yaw 通道可能整个失效（IK 只解位置）。位置已到位而
            # yaw 连续 3 步没有改善，就判定转不动，退出 —— 不烧预算。
            improved = abs(yaw_err) < abs(prev_yaw_err) - 1e-4
            n_yaw_stall = 0 if improved else n_yaw_stall + 1
            prev_yaw_err = yaw_err
            if pos_ok and not yaw_ok and n_yaw_stall > 2:
                break
            delta = None if pos_ok else np.clip(err / step_clip, -1.0, 1.0) * gain
            yaw_cmd = (
                0.0
                if yaw_ok
                else float(np.clip(yaw_err / yaw_step_clip, -1.0, 1.0))
            )
            self._apply(delta, gripper=grip, yaw=yaw_cmd)

        final_tip, final_eul = self._tip_pose()
        final_dist = float(np.linalg.norm(target_arr - final_tip))
        final_yaw = float(final_eul[2])
        final_yaw_err = (
            0.0
            if target_yaw is None
            else float(wrap_angle(target_yaw - final_yaw))
        )
        return {
            "target_xyz": [float(v) for v in target],
            "start_xyz": [float(v) for v in start_tip],
            "final_xyz": [float(v) for v in final_tip],
            "final_dist": final_dist,
            "reached": bool(final_dist <= tol),
            "steps_used": int(self._steps - start_step),
            "max_steps": max_steps,
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "final_yaw": final_yaw,
            "yaw_error": final_yaw_err,
            "yaw_reached": bool(abs(final_yaw_err) <= yaw_tol),
        }

    def _set_gripper(self, req: dict[str, Any]) -> dict[str, Any]:
        close = bool(req.get("close", True))
        steps = int(req.get("steps", 4))
        if steps < 1:
            raise ToolError("set_gripper", f"steps must be >= 1, got {steps}")
        steps = min(steps, 20)
        start_open = float(self._inner.psm1.get_current_jaw_position())
        start_step = self._steps
        command = -1.0 if close else 1.0
        for _ in range(steps):
            if self._cancelled or self._success or self._truncated:
                break
            self._apply(None, gripper=command)
        final_open = float(self._inner.psm1.get_current_jaw_position())
        return {
            "close": close,
            "steps_used": int(self._steps - start_step),
            "jaw_opening_start": round(start_open, 5),
            "jaw_opening_final": round(final_open, 5),
            "jaws_blocked": bool(final_open > 0.03),
            "grasp_constraint": bool(self._grasp_constraint()),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
        }

    def _home(self, req: dict[str, Any]) -> dict[str, Any]:
        if self._home_tip is None:
            raise ToolError("home", "no home pose recorded for this episode")
        max_steps = int(req.get("max_steps", 40))
        return self._move_to(
            {
                "xyz": list(self._home_tip),
                "gripper": 1.0,
                "max_steps": max_steps,
                "tol": None,
                "step_clip": None,
            }
        )


# --------------------------------------------------------------------------- #
# 机器人：模型唯一能看到的对象
# --------------------------------------------------------------------------- #


class SurrolRobot(RobotBase):
    """A dVRK patient-side manipulator (PSM) in the SurRoL simulator.

    The robot has ONE tool with two jaws.  ``move_to`` servos the tool TIP
    (the point between the jaws) to a world position while holding the tool
    orientation; ``set_gripper`` opens or closes the jaws.  There is no image:
    every geometric fact you need is a number in ``state()``.

    All positions are in WORLD UNITS, not metres: SurRoL scales the whole
    scene by ``state().world_scale`` (e.g. 5).  One action step moves the tip at
    most ``0.01 * world_scale`` world units.  The episode ends either when the
    simulator's success predicate fires (``terminated``) or when the step
    budget runs out (``truncated``); after that every motion call raises
    ``EpisodeFinished``.
    """

    NAME = "surrol"
    RESULT_TYPES = (State, Move, Gripper)
    STATEFUL_TOOLS = frozenset({"move_to", "set_gripper", "home"})
    ABSENT_MEMBERS = frozenset({"image", "world_map", "show", "artifact"})
    SUMMARY_KEYS = (
        "step",
        "steps_left",
        "final_dist",
        "reached",
        "grasp_constraint",
        "goal_dist",
        "terminated",
        "truncated",
    )

    # -- observation -------------------------------------------------------- #

    @property
    def world_scale(self) -> float:
        """How many world units make one metre (SurRoL's ``SCALING``)."""
        return float(getattr(self._backend, "_scaling", 1.0))

    @property
    def task(self) -> str:
        """The task instruction given by the simulator (authoritative)."""
        return str(getattr(self._backend, "_task_language", ""))

    def state(self, step: int = -1) -> State:
        """Read the proprioceptive state of step ``step`` (``-1`` = latest).

        Cheap and always allowed, even after the episode has ended.
        """
        return super().state(step=step)

    # -- tools -------------------------------------------------------------- #

    def move_to(
        self,
        xyz: list[float],
        gripper: float,
        *,
        target_yaw: float | None = None,
        tol: float | None = None,
        step_clip: float | None = None,
        max_steps: int = 40,
    ) -> Move:
        """Servo the tool tip to a world position, optionally turning the tool.

        The tool's ROLL and PITCH are fixed; its YAW is controllable through
        ``target_yaw``.  The yaw channel is slow but real: about 0.52 rad per
        full-scale action unit, so a quarter turn costs ~3 steps.  Pass
        ``target_yaw=state.object_yaw`` whenever you grasp something long and
        thin - the jaws must straddle its axis, not cross it.

        A proportional servo: each simulator step moves the tip by at most
        ``step_clip`` (world units) toward ``xyz`` and stops inside ``tol``.
        It is closed-loop on the measured tip pose, so it converges even
        though the arm lags; no need to split long moves by hand.  Position and
        yaw are servoed together; ``reached`` reports the position and
        ``yaw_reached`` the orientation.

        Args:
            xyz: target [x, y, z] in WORLD UNITS (same frame as
                ``state().tip_pos``).  The arm cannot leave the task
                workspace; targets outside it stall, they do not drift.
            gripper: REQUIRED.  -1 closes the jaws, +1 opens them; the command
                is re-issued on every simulator step of the move.  SurRoL has
                no "hold" action, so a move that must keep an object in the
                jaws ALWAYS needs ``gripper=-1``: passing +1 releases it at
                once.  Pass +1 for approach moves.  Note the jaws start the
                episode CLOSED.
            tol: stop when within this distance (world units).  Default
                ``0.02 * 0.01 * world_scale`` (1 mm): the jaw clearance is only a
                couple of millimetres, so loosening this makes grasps miss.
            step_clip: per-step travel cap (world units), in
                ``(0, 0.01 * world_scale]``.  The default
                ``0.4 * 0.01 * world_scale`` is the speed the official scripted
                expert uses: fast enough, and slow enough that a grasped object
                does not slip.  Raise it (up to the single-step limit) only for
                long empty-handed traversals; lower it for a fine approach.
            target_yaw: desired tool yaw in radians; None leaves the yaw alone.
                Use ``state().object_yaw`` to align the jaws with the object.
                The servo takes the shortest way round (``object_yaw + pi`` is
                the same grasp), and it costs steps, so do it while you are
                still far away rather than at the grasp point.  At some arm
                poses the simulator cannot turn the tool at all; the move then
                returns with ``yaw_reached=False`` instead of burning steps.
            max_steps: simulator step budget for this call.
        Returns:
            Move; check ``reached`` — a stalled servo returns normally.
        """
        target = _tuple3(xyz)
        if target is None:
            raise ValueError(f"xyz must be three numbers, got {xyz!r}")
        kwargs: dict[str, Any] = {
            "xyz": list(target),
            "gripper": float(gripper),
            "target_yaw": None if target_yaw is None else float(target_yaw),
            "tol": None if tol is None else float(tol),
            "step_clip": None if step_clip is None else float(step_clip),
            "max_steps": int(max_steps),
        }

        def build(payload: dict[str, Any]) -> Move:
            final = _tuple3(payload.get("final_xyz")) or target
            start = _tuple3(payload.get("start_xyz")) or final
            return Move(
                target_xyz=_tuple3(payload.get("target_xyz")) or target,
                start_xyz=start,
                final_xyz=final,
                final_dist=float(payload.get("final_dist", math.inf)),
                reached=bool(payload.get("reached", False)),
                steps_used=int(payload.get("steps_used", 0)),
                max_steps=int(payload.get("max_steps", max_steps)),
                terminated=bool(payload.get("terminated")),
                truncated=bool(payload.get("truncated")),
                final_yaw=float(payload.get("final_yaw", 0.0)),
                yaw_error=float(payload.get("yaw_error", 0.0)),
                yaw_reached=bool(payload.get("yaw_reached", True)),
            )

        return self._stateful("move_to", kwargs, build)

    def set_gripper(self, close: bool = True, *, steps: int = 4) -> Gripper:
        """Close or open the jaws, holding the command for ``steps`` steps.

        Closing takes a few simulator steps: the jaws have to travel and find
        the object.  4-5 steps is enough for a normal grasp.  A closed jaw does
        NOT hold anything by itself: SurRoL locks the object to the tool only
        once a closed grip has lifted it clear of the tray.  So the recipe is
        close -> ``move_to(..., gripper=-1)`` upward -> ``state().holding``.

        Args:
            close: True to close, False to open.
            steps: simulator steps to hold the command (1..20).
        Returns:
            Gripper; ``grasp_constraint`` is the "you are holding it" signal.
        """
        kwargs: dict[str, Any] = {"close": bool(close), "steps": int(steps)}

        def build(payload: dict[str, Any]) -> Gripper:
            return Gripper(
                close=bool(payload.get("close", close)),
                steps_used=int(payload.get("steps_used", 0)),
                jaw_opening_start=float(payload.get("jaw_opening_start", 0.0)),
                jaw_opening_final=float(payload.get("jaw_opening_final", 0.0)),
                jaws_blocked=bool(payload.get("jaws_blocked", False)),
                grasp_constraint=bool(payload.get("grasp_constraint", False)),
                terminated=bool(payload.get("terminated")),
                truncated=bool(payload.get("truncated")),
            )

        return self._stateful("set_gripper", kwargs, build)

    def home(self, *, max_steps: int = 40) -> Move:
        """Return the tool tip to the pose it had at the start of the episode.

        The jaws are opened and held open.  Useful after a failed grasp.
        """
        kwargs: dict[str, Any] = {"max_steps": int(max_steps)}

        def build(payload: dict[str, Any]) -> Move:
            final = _tuple3(payload.get("final_xyz")) or (0.0, 0.0, 0.0)
            start = _tuple3(payload.get("start_xyz")) or final
            return Move(
                target_xyz=_tuple3(payload.get("target_xyz")) or final,
                start_xyz=start,
                final_xyz=final,
                final_dist=float(payload.get("final_dist", math.inf)),
                reached=bool(payload.get("reached", False)),
                steps_used=int(payload.get("steps_used", 0)),
                max_steps=int(payload.get("max_steps", max_steps)),
                terminated=bool(payload.get("terminated")),
                truncated=bool(payload.get("truncated")),
            )

        return self._stateful("home", kwargs, build)

    # -- the members declared absent ---------------------------------------- #

    def image(self, *args: Any, **kwargs: Any) -> Any:
        """Unavailable: the stage-1 build has no cameras."""
        raise ToolError("image", "this build of the robot has no cameras")

    def world_map(self, *args: Any, **kwargs: Any) -> Any:
        """Unavailable: the stage-1 build has no depth maps."""
        raise ToolError("world_map", "this build of the robot has no depth maps")

    def show(self, *args: Any, **kwargs: Any) -> Any:
        """Unavailable: the stage-1 build has no cameras."""
        raise ToolError("show", "this build of the robot has no cameras")

    def artifact(self, *args: Any, **kwargs: Any) -> Any:
        """Unavailable: the stage-1 build records no artifacts."""
        raise ToolError("artifact", "this build of the robot records no artifacts")

    # -- host-facing helpers ------------------------------------------------ #

    def _state_from_envelope(self, envelope: dict[str, Any]) -> State:
        raw = envelope.get("state") or {}
        return State(
            step=int(raw.get("step", envelope.get("step", -1))),
            steps_left=int(raw.get("steps_left", 0)),
            tip_pos=_tuple3(raw.get("tip_pos")) or (0.0, 0.0, 0.0),
            tip_euler=_tuple3(raw.get("tip_euler")) or (0.0, 0.0, 0.0),
            jaw_opening=float(raw.get("jaw_opening", 0.0)),
            object_pos=_tuple3(raw.get("object_pos")),
            object_yaw=(
                None if raw.get("object_yaw") is None else float(raw["object_yaw"])
            ),
            grasp_point=_tuple3(raw.get("grasp_point")),
            achieved_goal=_tuple3(raw.get("achieved_goal")) or (0.0, 0.0, 0.0),
            desired_goal=_tuple3(raw.get("desired_goal")) or (0.0, 0.0, 0.0),
            place_point=_tuple3(raw.get("place_point")),
            goal_dist=float(raw.get("goal_dist", math.inf)),
            holding=bool(raw.get("holding", False)),
            success=bool(raw.get("success", envelope.get("terminated", False))),
            terminated=bool(envelope.get("terminated", raw.get("terminated", False))),
            truncated=bool(envelope.get("truncated", raw.get("truncated", False))),
            world_scale=float(raw.get("world_scale", 1.0)),
        )

    def _summary_dict(self) -> dict[str, Any]:
        state = self.state()
        return {
            "step": state.step,
            "steps_left": state.steps_left,
            "tip_pos": [round(v, 3) for v in state.tip_pos],
            "goal_dist": round(state.goal_dist, 5),
            "jaw_opening": round(state.jaw_opening, 3),
            "terminated": state.terminated,
            "truncated": state.truncated,
        }


# --------------------------------------------------------------------------- #
# 注册：把 SurRoL 挂到 pyrualean.robots 的适配表上（不改源码）
# --------------------------------------------------------------------------- #

ADAPTER = None  # 延迟构造，避免在 import 期就拉起 pyrualean.robots


def register() -> Any:
    """Register ``SurrolRobot`` as the ``surrol`` robot of PyRUA-Lean."""
    global ADAPTER
    import sys as _sys

    import pyrualean.robots as _robots
    from pyrualean.robots import RobotAdapter

    if ADAPTER is None:
        ADAPTER = RobotAdapter(
            name="surrol",
            robot_cls=SurrolRobot,
            host="",
            knowledge="surrol",
            blurb=(
                "a dVRK patient-side manipulator (PSM) with a two-jaw tool, "
                "inside the SurRoL surgical-robot simulator"
            ),
            show_examples="",
        )
    if "surrol" not in _robots.ROBOTS:
        _robots.ROBOTS = tuple(_robots.ROBOTS) + ("surrol",)
    _sys.modules.setdefault("pyrualean.surrol", _sys.modules[__name__])
    return ADAPTER