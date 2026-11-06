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
PLACE_OFFSET_FROM_OBJECT: tuple[str, ...] = ("PegTransfer", "BiPegTransfer")

#: 放置点要用**抓着工件那只手的 tip** 相对 ``achieved_goal`` 修正的任务。
#:
#: NeedleRegrasp 的成功判据是针的 link1，而 ``move_to`` 伺服的是 tip；手就握在
#: link1 上，两者差一个随姿态变化的偏移。所以放置点取
#: ``desired_goal + (tip - achieved_goal)``：tip 到位时 achieved 正好压在 goal 上。
PLACE_OFFSET_FROM_TIP: tuple[str, ...] = ("NeedleRegrasp",)

#: 双臂任务：一条动作 10 维，前 5 维给 psm1、后 5 维给 psm2。
BIMANUAL_TASKS: tuple[str, ...] = ("NeedleRegrasp", "BiPegTransfer")

#: 本阶段支持的任务（单臂 5 维 + 双臂 10 维）。
SUPPORTED_TASKS: tuple[str, ...] = (
    "NeedleReach",
    "NeedlePick",
    "GauzeRetrieve",
    "PegTransfer",
) + BIMANUAL_TASKS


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
    tip_pos: [x, y, z] of the TIP of arm ``arm`` (the point between the jaws,
        i.e. what grasps) in world units.  This is the point ``move_to`` servos.
    tip_euler: [roll, pitch, yaw] of that arm's TOOL frame, radians.  Roll is
        fixed by the kinematics.  Exactly ONE of pitch / yaw is controllable
        per task: yaw (``tip_euler[2]``) via ``move_to(..., target_yaw=...)``,
        or pitch (``tip_euler[1]``) via ``move_to(..., target_pitch=...)``.
        Measured channel gains: 0.52 rad of yaw, or 0.26 rad of pitch, per
        full-scale action unit.
    jaw_opening: jaw angle in radians: 0.0 = fully closed, 0.698 = the standard
        open command.  It stays near 0.698 while the jaws hold nothing and
        freezes at whatever it closed to when they grip an object.
    object_pos: [x, y, z] base position of the movable object, world units, or
        None for a task without a movable object.
    object_yaw: yaw of arm ``arm``'s GRASP LINK about the world z axis, radians.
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
        Read it from the arm that will do the placing.
    arm: which arm this snapshot describes, 0-based.  Single-arm tasks only
        have arm 0; bimanual tasks have 0 and 1, and ``state(arm=1)`` reports
        the other arm's tip, jaw, grasp point and holding flag.
    n_arms: 1 for a single-arm task, 2 for a bimanual one.  A bimanual task
        still drives both arms with every action step: the arm you did not
        name keeps its pose and its jaw.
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
    arm: int = 0
    n_arms: int = 1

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
    final_angle: the controllable rotation after the move, radians: the tool
        YAW (``rot_kind="yaw"``) or its PITCH (``rot_kind="pitch"``).
        ``state().tip_euler`` carries both (index 2 = yaw, index 1 = pitch).
    angle_error: residual ``target - final_angle`` wrapped to [-pi, pi]; 0.0
        when no rotation was requested for this move.
    angle_reached: the rotation servo converged.  False means this arm pose
        cannot turn the tool (the inverse kinematics solves position only for
        some workspace corners); the move still returns, it just did not turn.
    rot_kind: which channel ``final_angle`` is: "yaw" or "pitch".
    reached: the POSITION converged (independent of the rotation).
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
    final_angle: float = 0.0
    angle_error: float = 0.0
    angle_reached: bool = True
    rot_kind: str = "yaw"

    #: 阶段 1 的旧名字，保留给已有脚本。
    @property
    def final_yaw(self) -> float:
        return self.final_angle

    @property
    def yaw_error(self) -> float:
        return self.angle_error

    @property
    def yaw_reached(self) -> bool:
        return self.angle_reached


@dataclass(frozen=True)
class MovePair:
    """Outcome of ``move_to_both``: one ``Move`` per arm.

    first: arm 0.  second: arm 1.  Both moves share the same step budget, so
        their ``steps_used`` are equal; check ``reached`` on each separately.
    """

    first: Move
    second: Move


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
        action_size = int(getattr(env, "ACTION_SIZE", 0))
        if action_size not in (5, 10):
            self._env.close()
            raise ValueError(
                f"{task} has ACTION_SIZE={action_size}; only the 5-D single-arm and "
                "10-D bimanual PSM tasks are supported"
            )
        self._inner = env
        self._scaling = float(getattr(env, "SCALING", 1.0))
        self._max_step = 0.01 * self._scaling  # 单个 action 单位对应的世界位移
        # move_to 的默认停止阈值。抓取的可用间隙只有 2 mm 量级，5 mm 的默认
        # 阈值会让末段停在抓取点上方、夹爪夹空，故收到 1 mm。
        self._default_tol = 0.02 * self._max_step
        # 旋转通道：yaw 模式实测 action[3]=0.4 → EEF 偏航 0.208 rad（满幅 0.52）；
        # pitch 模式实测 0.4 → 俯仰 5.96°（满幅 15°）。增益按实测值，不猜。
        self._action_mode = str(getattr(env, "ACTION_MODE", "yaw"))
        if self._action_mode == "pitch":
            self._max_rot_step = math.radians(15.0)
            self._rot_index = 1
        elif self._action_mode == "yaw":
            self._max_rot_step = 0.52
            self._rot_index = 2
        else:
            self._env.close()
            raise ValueError(
                f"{task} has unsupported ACTION_MODE={self._action_mode!r}"
            )
        self._max_yaw_step = self._max_rot_step  # 阶段 1 的旧名字
        # 临界增益的分母：cmd = err / yaw_step_clip，一步转 0.52*cmd，
        # 取 2*max_yaw_step 使误差每步减半、不会过冲。
        self._default_yaw_step_clip = 2.0 * self._max_yaw_step
        self._default_yaw_tol = math.radians(2.0)
        self._open_jaw = math.radians(40.0)  # SurRoL 的标准张开角
        # 默认单步位移对齐官方 oracle 的速度（0.4 * 单步上限）：太快会甩掉摩擦夹持
        self._default_step_clip = 0.4 * self._max_step
        self._action_size = action_size
        self._n_arms = action_size // 5

        self._steps = 0
        self._total_steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._home_tips: list[tuple[float, float, float] | None] = [None] * self._n_arms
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
        self._home_tips = [self._tip_pos(i) for i in range(self._n_arms)]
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
            return self._envelope({"step": self._steps}, arm=input_dict.get("arm", 0))
        if name == "move_to":
            arm = input_dict.get("arm", 0)
            return self._envelope(self._move_to(input_dict), arm=arm)
        if name == "move_to_both":
            return self._envelope(self._move_to_both(input_dict))
        if name == "set_gripper":
            arm = input_dict.get("arm", 0)
            return self._envelope(self._set_gripper(input_dict), arm=arm)
        if name == "home":
            arm = input_dict.get("arm", 0)
            return self._envelope(self._home(input_dict), arm=arm)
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

    def _psm(self, arm: int) -> Any:
        return self._inner.psm1 if arm == 0 else self._inner.psm2

    def _check_arm(self, arm: Any) -> int:
        """把 ``arm`` 校验成 ``0 .. n_arms-1``。"""
        try:
            idx = int(arm)
        except (TypeError, ValueError):
            raise ToolError("arm", f"arm must be an integer, got {arm!r}") from None
        if idx < 0 or idx >= self._n_arms:
            raise ToolError(
                "arm",
                f"{self.task} has {self._n_arms} arm(s), so arm must be "
                f"0..{self._n_arms - 1}; got {arm!r}",
            )
        return idx

    def _grasp_link_attr(self, arm: int) -> str:
        """这只手抓的是工件的哪个 link（各任务官方脚本里写死的）。"""
        if self.task == "NeedleRegrasp":
            return "obj_link2" if arm == 0 else "obj_link1"
        if self.task == "BiPegTransfer":
            return "obj_link1" if arm == 0 else "obj_link2"
        return "obj_link1"

    def _tip_pose(self, arm: int = 0) -> tuple[np.ndarray, np.ndarray]:
        """``(tip position, tool euler)`` of one arm.

        The position is the TIP link (what grasps); the euler angles are those of
        the TOOL frame (``EEF_LINK_INDEX``) - index 1 is pitch, index 2 is yaw.
        """
        psm = self._psm(arm)
        pos, _ = get_link_pose(psm.body, psm.TIP_LINK_INDEX)
        pose_world = psm.pose_rcm2world(psm.get_current_position())
        eul = get_euler_from_matrix(np.asarray(pose_world)[:3, :3])
        return np.asarray(pos, dtype=np.float64), np.asarray(eul, dtype=np.float64)

    def _tip_pos(self, arm: int = 0) -> tuple[float, float, float]:
        pos, _ = self._tip_pose(arm)
        return tuple(float(v) for v in pos)  # type: ignore[return-value]

    def _tip_minus_eef_z(self, arm: int = 0) -> float:
        """``tip_z - eef_z``: how far the tip hangs below the EEF link.

        On a vertical tool this is a constant of the URDF (``-0.0102 * SCALING``).
        The pitch-mode task tilts the tool, so it is measured live instead of
        assumed.
        """
        psm = self._psm(arm)
        tip_z = float(get_link_pose(psm.body, psm.TIP_LINK_INDEX)[0][2])
        eef_z = float(get_link_pose(psm.body, psm.EEF_LINK_INDEX)[0][2])
        return tip_z - eef_z

    def _grasp_point(
        self,
        arm: int,
        link_pos: Any,
        base_pos: Any,
        span: float,
    ) -> list[float]:
        """Where THIS arm's tip has to go in order to grip the object.

        ``link_pos`` is the object's grip link for this arm, ``base_pos`` the
        object's base, ``span`` the distance between the two grip links (0 when
        the task has only one).
        """
        x = float(link_pos[0])
        y = float(link_pos[1])
        z = float(link_pos[2])
        if self.task == "NeedleRegrasp":
            # 交接发生在 y 的中线：psm1 把针拖到 base.y≈0（tip 到 +span/2 那侧），
            # psm2 在 -span/2 那一端接住。
            #
            # x 偏移两条臂不一样，原因是实测出来的：
            # * psm1 是 +0.002*SCALING —— 它本来就握着针，这个点只是拖拽目标，
            #   偏多少针就跟多少，不影响成败。
            # * psm2 只能用 +0.0008*SCALING（4 mm）。官方给 psm2 写 -0.002，那是
            #   配着 orn_tip2 里 180° roll 用的；我们翻正成 +0.002（=+1 cm）能
            #   夹住，但针会贴在**一根**手指上。`_activate` 要求 6/7 两根手指
            #   同时有接触点，单侧接触时 psm2 永远拿不到 `_activated`，交接在
            #   psm1 松手那一刻静默失败（针直接掉）。收到 4 mm 后针基本居中，
            #   seed 0-39 共 40 次全部通过。
            x_off = 0.002 * self._scaling if arm == 0 else 0.0008 * self._scaling
            y = (span / 2.0) if arm == 0 else (-span / 2.0)
            return [round(x + x_off, 5), round(y, 5), round(z, 5)]
        if self.task == "BiPegTransfer":
            # 两条臂抓的是同一个方块的两个 link（1 和 2），都取**当前**实际位姿：
            # tip 落在抓取 link 之上 0.003*S。这个量是实测出来的：官方 wp5 的
            # 目标是 EEF 空间的 ``link1.z + 0.043*S``，换算到 tip 空间再减去
            # 方块被吊住时相对目标的下沉，落在 ``link1.z + 0.0138``，和这里
            # 的 0.015 只差 1 mm —— 和单臂 PegTransfer 的抓取偏移是同一个数。
            #
            # 关键：不要用开局算好的常量当抓取点。方块在爪里会滑 1-4 cm，
            # 中途重新读一次 ``state(arm).grasp_point`` 才是它此刻的位置。
            dz = 0.003 * self._scaling
            return [round(x, 5), round(y, 5), round(z + dz, 5)]
        dz = GRASP_EEF_OFFSET_Z.get(self.task, 0.0) * self._scaling
        dz += self._tip_minus_eef_z(arm)
        return [round(x, 5), round(y, 5), round(z + dz, 5)]

    def _place_point(
        self,
        arm: int,
        desired: np.ndarray,
        achieved: np.ndarray,
        link_pos: Any,
        obj_pos: Any,
    ) -> list[float]:
        """``desired_goal`` 修正成"这只手的 tip 该去哪"（世界单位）。"""
        place = [round(float(v), 5) for v in desired[:3]]
        if self.task in PLACE_OFFSET_FROM_TIP and achieved.size >= 3:
            # 手还抓着工件：把 tip 与 achieved 的当前偏差补到 goal 上。
            # 谁抓着就算谁的 tip（没抓着时退回查询的那条臂）。
            holder = int(getattr(self._inner, "_activated", -1))
            tip = np.asarray(self._tip_pos(holder if holder >= 0 else arm), dtype=float)
            for i in range(3):
                place[i] = round(place[i] + float(tip[i]) - float(achieved[i]), 5)
        elif self.task in PLACE_OFFSET_FROM_OBJECT and link_pos is not None and obj_pos is not None:
            # 工件要落到夹具上：成功判据读的是工件自己的 link，不是销钉。
            # 偏移必须固定取 obj_link1（成功判据看的就是它）；双臂任务里 arm1
            # 的 link_pos 是 obj_link2，用它会把 put-down 点算偏 2 cm。
            place[0] = round(place[0] + float(link_pos[0]) - float(obj_pos[0]), 5)
            place[1] = round(place[1] + float(link_pos[1]) - float(obj_pos[1]), 5)
        return place

    def _state_payload(self, arm: int = 0) -> dict[str, Any]:
        arm = self._check_arm(arm)
        tip_pos, tip_eul = self._tip_pose(arm)
        obs = self._inner._get_obs()
        achieved = np.asarray(obs["achieved_goal"], dtype=np.float64).ravel()
        desired = np.asarray(obs["desired_goal"], dtype=np.float64).ravel()
        obj_pos = None
        obj_yaw = None
        grasp_point = None
        link_pos = None
        if bool(getattr(self._inner, "has_object", False)):
            base_pos, _ = get_link_pose(self._inner.obj_id, -1)
            obj_pos = _round3(base_pos)
            # 抓取点取"这只手对应的那个 link"，不是 base：PegTransfer 上两者差
            # 2 mm，足以让夹爪夹空。
            link_attr = self._grasp_link_attr(arm)
            link_pos, orn1 = get_link_pose(self._inner.obj_id, int(getattr(self._inner, link_attr)))
            obj_yaw = round(float(p.getEulerFromQuaternion(orn1)[2]), 5)
            span = 0.0
            other_attr = "obj_link2" if link_attr == "obj_link1" else "obj_link1"
            other = getattr(self._inner, other_attr, None)
            if other is not None:
                other_pos = np.asarray(
                    get_link_pose(self._inner.obj_id, int(other))[0], dtype=float
                )
                span = float(np.linalg.norm(np.asarray(link_pos, dtype=float) - other_pos))
            grasp_point = self._grasp_point(arm, link_pos, base_pos, span)
        # 放置点的偏移固定以 obj_link1 为基准（成功判据看的就是它），与查询的
        # 是哪条臂无关；否则 BiPegTransfer 的 arm1 会拿到 obj_link2 的偏移。
        place_link = link_pos
        if self.task in PLACE_OFFSET_FROM_OBJECT and hasattr(self._inner, "obj_link1"):
            place_link, _ = get_link_pose(
                self._inner.obj_id, int(self._inner.obj_link1)
            )
        place_point = self._place_point(arm, desired, achieved, place_link, obj_pos)
        psm = self._psm(arm)

        return {
            "arm": int(arm),
            "n_arms": int(self._n_arms),
            "step": int(self._steps),
            "steps_left": int(max(0, self._max_steps - self._steps)),
            "tip_pos": [round(float(v), 5) for v in tip_pos],
            "tip_euler": [round(float(v), 5) for v in tip_eul],
            "jaw_opening": round(float(psm.get_current_jaw_position()), 5),
            "object_pos": obj_pos,
            "object_yaw": obj_yaw,
            "grasp_point": grasp_point,
            "achieved_goal": [round(float(v), 5) for v in achieved[:3]],
            "desired_goal": [round(float(v), 5) for v in desired[:3]],
            "place_point": place_point,
            "goal_dist": round(float(np.linalg.norm(achieved[:3] - desired[:3])), 5),
            "holding": bool(self._grasp_constraint(arm)),
            "success": bool(self._success),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "world_scale": self._scaling,
        }

    def _envelope(self, result: dict[str, Any], arm: int = 0) -> dict[str, Any]:
        arm = self._check_arm(arm)
        states = [self._state_payload(i) for i in range(self._n_arms)]
        envelope = {
            "step": int(self._steps),
            "task_language": self._task_language,
            "state": states[arm],
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
            "log": {"result": dict(result, step=int(self._steps))},
        }
        if self._n_arms > 1:
            envelope["states"] = states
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

    def _apply_many(
        self,
        deltas: dict[int, np.ndarray | None],
        grips: dict[int, float],
        angles: dict[int, float],
    ) -> None:
        """把"每条臂各自的目标"打包成一条 SurRoL 动作。

        SurRoL 的一条动作同时驱动两条臂，而且 ``action[4] >= 0`` 会被解释成
        "张开 + 松开"（``_release``）。所以没被点名的那条臂必须**镜像它当前的
        夹爪状态**，否则手里抓着的东西会直接掉。
        """
        action = np.zeros(self._action_size, dtype=np.float64)
        for a in range(self._n_arms):
            base = a * 5
            delta = deltas.get(a)
            if delta is not None:
                action[base: base + 3] = delta
            action[base + 3] = float(angles.get(a, 0.0))
            action[base + 4] = float(grips[a]) if a in grips else self._mirror_grip(a)
        self._step(action)

    def _apply(
        self,
        delta: np.ndarray | None = None,
        *,
        gripper: float = 1.0,
        yaw: float = 0.0,
        arm: int = 0,
    ) -> None:
        """送一条单臂动作；另一条臂保持原位、保持夹爪。"""
        self._apply_many({arm: delta}, {arm: float(gripper)}, {arm: float(yaw)})

    def _mirror_grip(self, arm: int) -> float:
        jaw = float(self._psm(arm).get_current_jaw_position())
        return -1.0 if jaw < 0.5 * self._open_jaw else 1.0

    def _grasp_constraint(self, arm: int = 0) -> bool:
        if self._n_arms == 1:
            return getattr(self._inner, "_contact_constraint", None) is not None
        # 双臂只有一个 _contact_constraint + 一个 _activated 下标
        return (
            int(getattr(self._inner, "_activated", -1)) == arm
            and getattr(self._inner, "_contact_constraint", None) is not None
        )

    # -- tools -------------------------------------------------------------- #

    def _servo(
        self,
        targets: dict[int, np.ndarray],
        grips: dict[int, float],
        angles: dict[int, float | None],
        *,
        tol: float,
        max_steps: int,
        step_clip: float,
        angle_tol: float,
        angle_step_clip: float,
    ) -> dict[int, dict[str, Any]]:
        """比例伺服：一条动作同时把 ``targets`` 里的每条臂推向自己的目标。"""
        gain = step_clip / self._max_step
        starts = {a: self._tip_pose(a)[0] for a in targets}
        start_step = self._steps
        prev = {a: math.inf for a in targets}
        stall = {a: 0 for a in targets}
        for _ in range(max_steps):
            if self._cancelled or self._success or self._truncated:
                break
            deltas: dict[int, np.ndarray | None] = {}
            cmds: dict[int, float] = {}
            busy = False
            for a, target in targets.items():
                tip, eul = self._tip_pose(a)
                err = target - tip
                pos_ok = float(np.linalg.norm(err)) <= tol
                angle = angles.get(a)
                if angle is None:
                    a_err, a_ok = 0.0, True
                else:
                    a_err = float(wrap_angle(angle - float(eul[self._rot_index])))
                    a_ok = abs(a_err) <= angle_tol
                # 该姿态下旋转通道可能整个失效（IK 只解位置）。连续 3 步没有
                # 改善就判定转不动，退出 —— 不烧预算。
                improved = abs(a_err) < abs(prev[a]) - 1e-4
                stall[a] = 0 if improved else stall[a] + 1
                prev[a] = a_err
                if pos_ok and not a_ok and stall[a] > 2:
                    a_ok = True
                if pos_ok and a_ok:
                    deltas[a] = None
                    cmds[a] = 0.0
                    continue
                busy = True
                deltas[a] = None if pos_ok else np.clip(err / step_clip, -1.0, 1.0) * gain
                cmds[a] = 0.0 if a_ok else float(np.clip(a_err / angle_step_clip, -1.0, 1.0))
            if not busy:
                break
            self._apply_many(deltas, grips, cmds)

        out: dict[int, dict[str, Any]] = {}
        for a, target in targets.items():
            final_tip, final_eul = self._tip_pose(a)
            final_dist = float(np.linalg.norm(target - final_tip))
            angle = angles.get(a)
            final_angle = float(final_eul[self._rot_index])
            angle_err = 0.0 if angle is None else float(wrap_angle(angle - final_angle))
            out[a] = {
                "arm": int(a),
                "target_xyz": [float(v) for v in target],
                "start_xyz": [float(v) for v in starts[a]],
                "final_xyz": [float(v) for v in final_tip],
                "final_dist": final_dist,
                "reached": bool(final_dist <= tol),
                "steps_used": int(self._steps - start_step),
                "max_steps": max_steps,
                "terminated": bool(self._success),
                "truncated": bool(self._truncated),
                "rot_kind": self._action_mode,
                "final_angle": final_angle,
                "angle_error": angle_err,
                "angle_reached": bool(abs(angle_err) <= angle_tol),
            }
        return out

    def _move_to(self, req: dict[str, Any]) -> dict[str, Any]:
        arm = self._check_arm(req.get("arm", 0))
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
            grip = self._mirror_grip(arm)
        else:
            grip = -1.0 if float(grip_req) < 0.0 else 1.0
        angle = req.get("target_angle")
        angle = None if angle is None else float(angle)
        angle_tol = req.get("angle_tol")
        angle_tol = self._default_yaw_tol if angle_tol is None else float(angle_tol)
        angle_step_clip = req.get("angle_step_clip")
        angle_step_clip = (
            self._default_yaw_step_clip if angle_step_clip is None else float(angle_step_clip)
        )
        if angle_step_clip <= 0.0:
            raise ToolError("move_to", "angle_step_clip must be positive")

        return self._servo(
            {arm: target_arr},
            {arm: grip},
            {arm: angle},
            tol=tol,
            max_steps=max_steps,
            step_clip=step_clip,
            angle_tol=angle_tol,
            angle_step_clip=angle_step_clip,
        )[arm]

    def _move_to_both(self, req: dict[str, Any]) -> dict[str, Any]:
        if self._n_arms < 2:
            raise ToolError(
                "move_to_both", f"{self.task} has a single arm; use move_to"
            )
        targets: dict[int, np.ndarray] = {}
        grips: dict[int, float] = {}
        angles: dict[int, float | None] = {}
        for arm in (0, 1):
            xyz = _tuple3(req.get(f"xyz{arm}"))
            if xyz is None:
                raise ToolError("move_to_both", f"xyz{arm} must be three finite numbers")
            arr = np.asarray(xyz, dtype=np.float64)
            if not np.all(np.isfinite(arr)):
                raise ToolError("move_to_both", f"xyz{arm} must be finite")
            targets[arm] = arr
            grip = req.get(f"gripper{arm}")
            if grip is None:
                grips[arm] = self._mirror_grip(arm)
            else:
                grips[arm] = -1.0 if float(grip) < 0.0 else 1.0
            angle = req.get(f"target_angle{arm}")
            angles[arm] = None if angle is None else float(angle)
        step_clip = req.get("step_clip")
        step_clip = self._default_step_clip if step_clip is None else float(step_clip)
        if not 0.0 < step_clip <= self._max_step:
            raise ToolError(
                "move_to_both",
                f"step_clip must be in (0, {self._max_step:.5f}] world units, got {step_clip!r}",
            )
        tol = req.get("tol")
        tol = self._default_tol if tol is None else float(tol)
        max_steps = int(req.get("max_steps", 40))
        out = self._servo(
            targets,
            grips,
            angles,
            tol=tol,
            max_steps=max_steps,
            step_clip=step_clip,
            angle_tol=self._default_yaw_tol,
            angle_step_clip=self._default_yaw_step_clip,
        )
        return {"first": out[0], "second": out[1]}

    def _set_gripper(self, req: dict[str, Any]) -> dict[str, Any]:
        arm = self._check_arm(req.get("arm", 0))
        close = bool(req.get("close", True))
        steps = int(req.get("steps", 4))
        if steps < 1:
            raise ToolError("set_gripper", f"steps must be >= 1, got {steps}")
        steps = min(steps, 20)
        psm = self._psm(arm)
        start_open = float(psm.get_current_jaw_position())
        start_step = self._steps
        command = -1.0 if close else 1.0
        for _ in range(steps):
            if self._cancelled or self._success or self._truncated:
                break
            self._apply(None, gripper=command, arm=arm)
        final_open = float(psm.get_current_jaw_position())
        return {
            "close": close,
            "arm": int(arm),
            "steps_used": int(self._steps - start_step),
            "jaw_opening_start": round(start_open, 5),
            "jaw_opening_final": round(final_open, 5),
            "jaws_blocked": bool(final_open > 0.03),
            "grasp_constraint": bool(self._grasp_constraint(arm)),
            "terminated": bool(self._success),
            "truncated": bool(self._truncated),
        }

    def _home(self, req: dict[str, Any]) -> dict[str, Any]:
        arm = self._check_arm(req.get("arm", 0))
        home = self._home_tips[arm]
        if home is None:
            raise ToolError("home", f"no home pose recorded for arm {arm}")
        max_steps = int(req.get("max_steps", 40))
        return self._move_to(
            {
                "xyz": list(home),
                "gripper": 1.0,
                "max_steps": max_steps,
                "tol": None,
                "step_clip": None,
                "arm": arm,
            }
        )


# 机器人：模型唯一能看到的对象
# --------------------------------------------------------------------------- #


class SurrolRobot(RobotBase):
    """A dVRK patient-side manipulator (PSM) in the SurRoL simulator.

    Every arm carries ONE tool with two jaws.  ``move_to`` servos a tool TIP
    (the point between the jaws) to a world position while holding the tool
    orientation; ``set_gripper`` opens or closes that arm's jaws.  There is no
    image: every geometric fact you need is a number in ``state()``.

    A task has ``state().n_arms`` arms: 1 for the single-arm tasks, 2 for
    ``NeedleRegrasp`` and ``BiPegTransfer``.  On a bimanual task every tool
    takes ``arm=`` (0 or 1) and ``state(arm=1)`` reads the other arm;
    ``move_to_both`` drives both arms in the same simulator steps.  The arm you
    do not name keeps its pose and its grip, so you can work one arm at a time.

    All positions are in WORLD UNITS, not metres: SurRoL scales the whole
    scene by ``state().world_scale`` (e.g. 5).  One action step moves the tip at
    most ``0.01 * world_scale`` world units.  The episode ends either when the
    simulator's success predicate fires (``terminated``) or when the step
    budget runs out (``truncated``); after that every motion call raises
    ``EpisodeFinished``.
    """

    NAME = "surrol"
    RESULT_TYPES = (State, Move, MovePair, Gripper)
    STATEFUL_TOOLS = frozenset({"move_to", "move_to_both", "set_gripper", "home"})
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

    @property
    def n_arms(self) -> int:
        """How many arms this task has: 1, or 2 for the bimanual tasks."""
        return int(getattr(self._backend, "_n_arms", 1))

    def state(self, arm: int = 0, step: int = -1) -> State:
        """Read the proprioceptive state of one arm at ``step`` (``-1`` = latest).

        Cheap and always allowed, even after the episode has ended.  On a
        single-arm task only ``arm=0`` exists; on a bimanual task ``arm=1``
        reports the other arm's tip, jaw, grasp point and ``holding`` flag,
        while the object and the goals are shared.
        """
        payload = self._readonly(self.STATE_TOOL, {"step": int(step), "arm": int(arm)})
        state = self._state_from_envelope(payload)
        if step == -1:
            self._last_state = state
        return state

    # -- tools -------------------------------------------------------------- #

    def move_to(
        self,
        xyz: list[float],
        gripper: float,
        *,
        arm: int = 0,
        target_yaw: float | None = None,
        target_pitch: float | None = None,
        tol: float | None = None,
        step_clip: float | None = None,
        max_steps: int = 40,
    ) -> Move:
        """Servo one arm's tool tip to a world position, optionally turning the tool.

        The tool's ROLL is fixed by the kinematics and ONE of pitch / yaw is
        controllable, depending on the task: pass ``target_yaw=`` on the
        yaw-mode tasks and ``target_pitch=`` on ``NeedleRegrasp``.  Passing the
        channel the task does not have is an error, not a silent no-op.

        A proportional servo: each simulator step moves the tip by at most
        ``step_clip`` (world units) toward ``xyz`` and stops inside ``tol``.
        It is closed-loop on the measured tip pose, so it converges even
        though the arm lags; no need to split long moves by hand.  Position and
        rotation are servoed together; ``reached`` reports the position and
        ``angle_reached`` the rotation.

        Args:
            xyz: target [x, y, z] in WORLD UNITS (same frame as
                ``state().tip_pos``).  The arm cannot leave the task
                workspace; targets outside it stall, they do not drift.
            gripper: REQUIRED.  -1 closes the jaws, +1 opens them; the command
                is re-issued on every simulator step of the move.  SurRoL has
                no "hold" action, so a move that must keep an object in the
                jaws ALWAYS needs ``gripper=-1``: passing +1 releases it at
                once.  Pass +1 for approach moves.  On a bimanual task the
                other arm's jaw is left alone either way.
            arm: which arm moves (0, or 1 on a bimanual task).  The other arm
                holds its pose and its grip.
            tol: stop when within this distance (world units).  Default
                ``0.02 * 0.01 * world_scale`` (1 mm): the jaw clearance is only a
                couple of millimetres, so loosening this makes grasps miss.
            step_clip: per-step travel cap (world units), in
                ``(0, 0.01 * world_scale]``.  The default
                ``0.4 * 0.01 * world_scale`` is the speed the official scripted
                expert uses: fast enough, and slow enough that a grasped object
                does not slip.  Raise it (up to the single-step limit) only for
                long empty-handed traversals; lower it for a fine approach.
            target_yaw: desired tool yaw, radians (yaw-mode tasks).  Use
                ``state().object_yaw`` to align the jaws with the object; the
                servo takes the shortest way round (``object_yaw + pi`` is the
                same grasp) and costs steps, so turn while you are still far
                away rather than at the grasp point.  At some arm poses the
                simulator cannot turn the tool at all; the move then returns
                with ``angle_reached=False`` instead of burning steps.
            target_pitch: same, for the tool PITCH on a pitch-mode task.
            max_steps: simulator step budget for this call.
        Returns:
            Move; check ``reached`` - a stalled servo returns normally.
        """
        target = _tuple3(xyz)
        if target is None:
            raise ValueError(f"xyz must be three numbers, got {xyz!r}")
        if target_yaw is not None and target_pitch is not None:
            raise ValueError("pass target_yaw or target_pitch, not both")
        mode = str(getattr(self._backend, "_action_mode", "yaw"))
        if mode == "pitch":
            if target_yaw is not None:
                raise ValueError(
                    f"{self.task} controls the tool PITCH; use target_pitch="
                )
            angle = target_pitch
        else:
            if target_pitch is not None:
                raise ValueError(
                    f"{self.task} controls the tool YAW; use target_yaw="
                )
            angle = target_yaw
        kwargs: dict[str, Any] = {
            "arm": int(arm),
            "xyz": list(target),
            "gripper": float(gripper),
            "target_angle": None if angle is None else float(angle),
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
                final_angle=float(payload.get("final_angle", 0.0)),
                angle_error=float(payload.get("angle_error", 0.0)),
                angle_reached=bool(payload.get("angle_reached", True)),
                rot_kind=str(payload.get("rot_kind", "yaw")),
            )

        return self._stateful("move_to", kwargs, build)

    def move_to_both(
        self,
        xyz0: list[float],
        gripper0: float,
        xyz1: list[float],
        gripper1: float,
        *,
        target_angle0: float | None = None,
        target_angle1: float | None = None,
        tol: float | None = None,
        step_clip: float | None = None,
        max_steps: int = 40,
    ) -> MovePair:
        """Move BOTH arms at once (bimanual tasks only).

        One simulator step drives both arms in SurRoL, so this is the only way
        to make two long traversals cost one traversal's worth of budget - and
        on these tasks the 50-step budget does not survive serialising two
        arms per waypoint.  Both arms stop independently: each stops when its
        own target is within ``tol``, and the call ends when both are there (or
        the budget runs out).  Check ``first.reached`` and ``second.reached``.

        Args:
            xyz0 / xyz1: target [x, y, z] of arm 0 / arm 1, world units.
            gripper0 / gripper1: -1 closes that arm, +1 opens it, for the whole
                move (same semantics as ``move_to``).  Required: there is no
                "do not touch" value.
            target_angle0 / target_angle1: optional rotation target for each
                arm, radians - yaw on a yaw-mode task, pitch on a pitch-mode
                task (the same channel ``move_to`` takes).
            tol / step_clip / max_steps: as in ``move_to``; shared by both arms.
        Returns:
            MovePair (``first`` = arm 0, ``second`` = arm 1).
        """
        kwargs: dict[str, Any] = {
            "xyz0": list(xyz0),
            "gripper0": float(gripper0),
            "xyz1": list(xyz1),
            "gripper1": float(gripper1),
            "target_angle0": None if target_angle0 is None else float(target_angle0),
            "target_angle1": None if target_angle1 is None else float(target_angle1),
            "tol": None if tol is None else float(tol),
            "step_clip": None if step_clip is None else float(step_clip),
            "max_steps": int(max_steps),
        }

        def to_move(payload: dict[str, Any], target: list[float]) -> Move:
            final = _tuple3(payload.get("final_xyz")) or tuple(target)
            start = _tuple3(payload.get("start_xyz")) or final
            return Move(
                target_xyz=_tuple3(payload.get("target_xyz")) or tuple(target),
                start_xyz=start,
                final_xyz=final,
                final_dist=float(payload.get("final_dist", math.inf)),
                reached=bool(payload.get("reached", False)),
                steps_used=int(payload.get("steps_used", 0)),
                max_steps=int(payload.get("max_steps", max_steps)),
                terminated=bool(payload.get("terminated")),
                truncated=bool(payload.get("truncated")),
                final_angle=float(payload.get("final_angle", 0.0)),
                angle_error=float(payload.get("angle_error", 0.0)),
                angle_reached=bool(payload.get("angle_reached", True)),
                rot_kind=str(payload.get("rot_kind", "yaw")),
            )

        def build(payload: dict[str, Any]) -> MovePair:
            first = payload.get("first") or {}
            second = payload.get("second") or {}
            return MovePair(
                first=to_move(first, list(xyz0)),
                second=to_move(second, list(xyz1)),
            )

        return self._stateful("move_to_both", kwargs, build)

    def set_gripper(
        self, close: bool = True, *, arm: int = 0, steps: int = 4
    ) -> Gripper:
        """Close or open one arm's jaws, holding the command for ``steps`` steps.

        Closing takes a few simulator steps: the jaws have to travel and find
        the object.  4-5 steps is enough for a normal grasp.  A closed jaw does
        NOT hold anything by itself: SurRoL locks the object to the tool only
        once a closed grip has LIFTED it clear of the tray.  So the recipe is
        close -> ``move_to(..., gripper=-1)`` upward -> ``state().holding``.

        Args:
            close: True to close, False to open.
            arm: which arm's jaws (0, or 1 on a bimanual task).
            steps: simulator steps to hold the command (1..20).
        Returns:
            Gripper; ``grasp_constraint`` is the "this arm is holding it" signal.
        """
        kwargs: dict[str, Any] = {"close": bool(close), "arm": int(arm), "steps": int(steps)}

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

    def home(self, *, arm: int = 0, max_steps: int = 40) -> Move:
        """Return one arm's tool tip to the pose it had at the start of the episode.

        The jaws are opened and held open.  Useful after a failed grasp.
        """
        kwargs: dict[str, Any] = {"arm": int(arm), "max_steps": int(max_steps)}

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
                final_angle=float(payload.get("final_angle", 0.0)),
                angle_error=float(payload.get("angle_error", 0.0)),
                angle_reached=bool(payload.get("angle_reached", True)),
                rot_kind=str(payload.get("rot_kind", "yaw")),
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
            arm=int(raw.get("arm", 0)),
            n_arms=int(raw.get("n_arms", 1)),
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


def register(host: str = "") -> Any:
    """Register ``SurrolRobot`` as the ``surrol`` robot of PyRUA-Lean.

    ``host`` names the host module ``pyrualean.play`` boots for this robot
    (``pyrualean.hosts.surrol_native``).  Leave it empty for the in-repo
    self-tests, which drive the backend directly.
    """
    global ADAPTER
    import sys as _sys

    import pyrualean.robots as _robots
    from pyrualean.robots import RobotAdapter

    if ADAPTER is None or (host and ADAPTER.host != host):
        ADAPTER = RobotAdapter(
            name="surrol",
            robot_cls=SurrolRobot,
            host=host,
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