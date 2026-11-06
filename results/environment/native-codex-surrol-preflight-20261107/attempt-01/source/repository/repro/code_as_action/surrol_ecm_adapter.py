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

``StaticTrack``（``ACTION_MODE='cVc'``，3 维，画面里有个固定目标）
    动作不是位置增量，而是**相机自身坐标系里的速度** (pan, tilt, dolly)：官方把
    它经逆雅可比变成关节增量。任务的成功判据是目标方块在**渲染掩膜里的质心**
    落在画面中心附近（NDC 两维，``distance_threshold = 0.01``）。所以这里第一次
    需要真正的图像：``look()`` 给质心，``image()`` 给像素。

``ActiveTrack``（``ACTION_MODE='cVc'``，3 维，目标在动）
    同上，但目标方块由 ``_step_callback`` 每步沿一条 B 样条轨迹推 10 个物理步，
    而且**不是 GoalEnv**：``_get_obs`` 返回扁平数组，``info['is_success']`` 恒为 0，
    ``done=True`` 表示「目标跑出视野」——是失败，不是成功。500 步预算。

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

from surrol.utils.pybullet_utils import get_body_pose, get_link_pose
from surrol.utils.utils import get_centroid

#: 本阶段支持的任务：两个 ECM 运动任务 + 两个需要图像管线的跟踪任务。
SUPPORTED_TASKS: tuple[str, ...] = ("ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")

#: NDC（归一化设备坐标）到像素的换算。内窥镜画面是 256x256，``get_centroid``
#: 把质心映射到 [-1, 1]（0 = 画面中心，+-1 = 四边），所以 1 个 NDC 单位 = 128 px。
PX_PER_NDC = 128.0
#: cVc 控制器的实测增益：1 个 action 单位大约让质心移动 0.045 NDC（≈5.8 px）。
#: 实测与物体深度和离轴距离只有 ±10% 的偏差，闭环里可以当常数用。
NDC_PER_UNIT = 0.045
#: 跟踪控制器的速度前馈系数。目标不动时它自动退化为 0（见 ``_track``）。
#: 实测（同一批 4 条 pin 住的 ActiveTrack 轨迹，各 200 步的 mean_px）：
#: ff 0.0→6.59、0.5→4.71、**1.0→3.19**、1.5→4.53（1.5 开始过冲）。
TRACK_FF = 1.0
#: 比例项阻尼。0.9 给增益误差（实测 ±10%）留余量；StaticTrack 全程 10/10。
TRACK_DAMP = 0.9

#: 已经打过 ``render_image`` 缓存的 ``Ecm`` 类（按类而不是按实例，见 ``_install_render_cache``）。
_RENDER_PATCHED: list[type] = []

#: 相机产物的名字（``IMAGE_ARTIFACTS`` 里登记的键）。
ENDOSCOPE_IMAGE = "endoscope_high.png"
ENDOSCOPE_MASK = "endoscope_mask.png"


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
        ``"roll"`` when it is driven by ``roll_to`` (``MisOrient``), ``"track"``
        when it is driven by ``cvc`` / ``track`` (``StaticTrack``,
        ``ActiveTrack``).  Calling a primitive the mode does not own is an
        error, not a no-op - check ``mode`` before you plan.
    world_scale: how many world units make one metre (ECM's ``SCALING``).
    in_view / target_ndc / image_err_px / wz: the camera view, only on the
        ``mode="track"`` tasks (``None`` elsewhere).  ``target_ndc`` is the
        tracked target's centroid in normalised image coordinates, ``(0,0)``
        being the image centre; ``image_err_px`` is its distance from that
        centre in pixels.  Exactly the quantity ``track`` drives to zero.
    lost: the target left the camera frame and the episode ended (``ActiveTrack``
        only).  That is a failure - the run is over either way.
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
    in_view: bool | None = None
    target_ndc: tuple[float, float] | None = None
    image_err_px: float | None = None
    wz: float | None = None
    lost: bool = False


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


@dataclass(frozen=True)
class View:
    """What the endoscope camera sees at the latest step.

    The tracking tasks render a 256x256 RGB image and a matching segmentation
    mask on EVERY simulator step (that is how they compute their own
    observation), so reading this costs no simulator step.

    in_view: whether the tracked target is inside the frame.  When it is not,
        the numbers below come from projecting the target's world position
        through the camera matrices instead of from the mask - still useful,
        and they may be well outside [-1, 1].
    target_ndc: [u, v] of the tracked target's pixel centroid in NORMALISED
        DEVICE COORDINATES: (0, 0) is the image centre and (+-1, +-1) the
        corners.  One NDC unit = 128 pixels.  THE TRACKING TASKS SCORE EXACTLY
        THIS POINT: distance from the centre below 0.01 NDC (1.28 px) wins.
    target_px: the same point as pixel offsets from the centre,
        [x right, y down].
    error_px: ``|target_px|``, the distance from the image centre in pixels.
    wz: the simulator's camera-roll correction term.  ``ActiveTrack`` rewards
        keeping it near 0; ``StaticTrack`` never looks at it.
    objects: every object visible in the frame as ``(body_id, u, v)``, largest
        area first.  ``body_id`` 0 or negative is background and is dropped.
    step: the recorded step this view belongs to.
    artifact_name: artifact holding the RGB image, for ``artifact(...)``.
    """

    in_view: bool
    target_ndc: tuple[float, float]
    target_px: tuple[float, float]
    error_px: float
    wz: float
    objects: tuple[tuple[int, float, float], ...]
    step: int
    artifact_name: str


@dataclass(frozen=True)
class Cvc:
    """Outcome of one raw ``cvc`` command (the tracking task's native action).

    action: the [pan, tilt, dolly] command that was sent, each in [-1, 1].
    steps_used: simulator steps consumed.
    start_ndc / final_ndc: target centroid before and after the command.
    error_px_before / error_px_after: distance from the image centre, pixels.
        Divide the change by the command to measure the live gain; it is about
        ``0.045`` NDC per unit on pan and tilt (5.8 px), and much weaker on
        dolly, which only scales the image about its centre.
    terminated: the episode ended because the task succeeded.
    lost: the episode ended because the target left the frame (``ActiveTrack``
        only) - a failure, not a success.
    truncated: the step budget ran out.
    """

    action: tuple[float, float, float]
    steps_used: int
    start_ndc: tuple[float, float]
    final_ndc: tuple[float, float]
    error_px_before: float
    error_px_after: float
    terminated: bool
    lost: bool
    truncated: bool


@dataclass(frozen=True)
class Track:
    """Outcome of the closed-loop ``track`` servo.

    ok: the target was at some point within ``tol_px`` of the requested image
        point, or the task reported success.  On a STATIC target this is the
        thing to check.  On a MOVING target it only means "locked on at least
        once" - the target never stops, so read ``mean_px`` / ``worst_px``.
    steps_used / steps_left: simulator steps consumed by this call, and the
        budget remaining afterwards.  ``steps_used`` is smaller than asked when
        the episode ended first.
    start_px / final_px: image error at the ends, pixels.
    mean_px / worst_px: image error over the whole call, pixels.  This is the
        tracking quality number - compare it against the official controller,
        which averages about 11 px on ``ActiveTrack``.
    lost: the target left the frame and the episode ended (``ActiveTrack``).
        The task is over and failed; do not plan further motion.
    success: the task's own success predicate fired (``StaticTrack``).
    terminated / truncated: episode flags after the call.
    """

    ok: bool
    steps_used: int
    steps_left: int
    start_px: float
    final_px: float
    mean_px: float
    worst_px: float
    lost: bool
    success: bool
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
        if self._action_mode not in ("dmove", "droll", "cVc"):
            self._env.close()
            raise ValueError(f"{task} has unsupported ACTION_MODE={self._action_mode!r}")
        self._mode = {"dmove": "move", "droll": "roll", "cVc": "track"}[self._action_mode]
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
        self._obs: Any = {}
        self._is_goal_env = True
        self._task_language = ""

        # 相机：两个跟踪任务的 ``_get_obs`` 每步都会 ``render_image()``。把结果
        # 缓存下来，``look()`` / ``image()`` 就是零成本的 —— 不需要第二次渲染。
        # 注意 ``use_camera`` 在 ECM 基类上就是 True（ECMReach / MisOrient 也会
        # 渲染），只看它会把没有目标的运动任务也当成相机任务。必须同时有 obj_id。
        self._target_id = getattr(env, "obj_id", None)
        self._camera = bool(getattr(env, "use_camera", False)) and self._target_id is not None
        self._last_render: tuple[np.ndarray, np.ndarray] | None = None
        self._lost = False
        if self._camera:
            self._install_render_cache()

        self.reset(seed=seed)

    # -- lifecycle ---------------------------------------------------------- #

    def reset(self, *, seed: int | None = None) -> dict[str, Any]:
        self._last_render = None
        obs, _ = self._env.reset(seed=seed)
        # 官方 ``reset()`` 会 ``p.resetSimulation()`` + ``_env_setup()``，也就是把
        # ``Ecm`` 整个重建一遍。不重挂的话 ``self._ecm`` 指向的是上一局的尸体
        # （body id 恰好复用，所以很多时候「看起来能用」）。
        self._bind_ecm()
        self._read_obs(obs)
        self._steps = 0
        self._success = False
        self._truncated = False
        self._cancelled = False
        self._lost = False
        self._task_language = str(getattr(self._inner, "task_language", "") or "") or {
            "ECMReach": "ECMReach: drive the endoscope end effector onto the target point",
            "MisOrient": "MisOrient: roll the endoscope until its view is no longer rotated",
            "StaticTrack": "StaticTrack: keep the target cube's centroid at the image centre",
            "ActiveTrack": "ActiveTrack: follow the moving target cube and keep it centred",
        }[self.task]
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
        if name == "look":
            return self._view_payload()  # 只读工具直接返回 payload（不是 envelope）
        if name == "cvc":
            return self._envelope(self._cvc(input_dict))
        if name == "track":
            return self._envelope(self._track(input_dict))
        raise ToolError(name, f"unknown tool {name!r}")

    def solved(self) -> bool:
        """The benchmark's verdict for this episode.

        ``ActiveTrack`` is the one exception: it has no success event at all.
        Its ``done`` means *the target left the frame*, so the standard
        protocol (the one ``oracle_ceiling`` uses) counts an episode that
        survives the whole budget without losing the target as a pass.  Every
        other ECM task reports ``is_success``, which is latched in
        ``self._success``.
        """
        if self._success:
            return True
        return self.task == "ActiveTrack" and self._truncated and not self._lost

    def artifact(self, name: str, step: int = -1) -> bytes:
        if not self._camera or self._last_render is None:
            raise ToolError("artifact", f"{self.task} records no images")
        import cv2

        rgb, mask = self._last_render
        if name == ENDOSCOPE_IMAGE:
            frame = np.asarray(rgb, dtype=np.uint8)[:, :, ::-1]  # RGB -> BGR for cv2
        elif name == ENDOSCOPE_MASK:
            frame = _colourise_mask(mask)
        else:
            raise ToolError("artifact", f"unknown artifact {name!r}")
        ok, buffer = cv2.imencode(".png", frame)
        if not ok:
            raise ToolError("artifact", f"failed to encode {name!r}")
        return buffer.tobytes()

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

    def _bind_ecm(self) -> None:
        """Point at the current ``Ecm`` instance and tag it for the render cache."""
        self._ecm = self._inner.ecm
        self._target_id = getattr(self._inner, "obj_id", None)
        if self._camera:
            self._install_render_cache()

    def _install_render_cache(self) -> None:
        """Wrap the ``Ecm`` CLASS so every render is also kept for ``look``.

        The tracking tasks already render once per simulator step (inside
        ``_get_obs``) and throw the RGB away.  Caching it costs nothing;
        rendering a second time would cost 36 ms per call.

        The patch goes on the class, not the instance: ``reset()`` rebuilds the
        ``Ecm`` object, so an instance attribute would be lost on every reset.
        """
        cls = type(self._ecm)
        if cls not in _RENDER_PATCHED:
            original = cls.render_image

            def render_image(ecm_self, *args, **kwargs):
                rgb, mask = original(ecm_self, *args, **kwargs)
                owner = getattr(ecm_self, "_pyrua_owner", None)
                if owner is not None:
                    owner._last_render = (np.asarray(rgb), np.asarray(mask))
                return rgb, mask

            cls.render_image = render_image  # type: ignore[method-assign]
            _RENDER_PATCHED.append(cls)
        self._ecm._pyrua_owner = self  # type: ignore[attr-defined]

    def _read_obs(self, obs: Any) -> None:
        """Take an observation of either layout.

        GoalEnv tasks hand back a dict; ``ActiveTrack`` is not a GoalEnv and
        hands back a flat array: robot state (6), in_view (1), centroid (2),
        wz (1).
        """
        self._obs = obs
        self._is_goal_env = isinstance(obs, dict)

    def _goal_arrays(self) -> tuple[np.ndarray, np.ndarray]:
        """``(achieved_goal, desired_goal)`` as arrays, for both obs layouts."""
        if isinstance(self._obs, dict):
            achieved = np.asarray(self._obs.get("achieved_goal", []), dtype=float).ravel()
            desired = np.asarray(self._obs.get("desired_goal", []), dtype=float).ravel()
            return achieved, desired
        flat = np.asarray(self._obs, dtype=float).ravel()
        if flat.size >= 4:
            return flat[-3:-1], np.zeros(2)  # centroid; ActiveTrack has no goal
        return np.zeros(0), np.zeros(0)

    def _target_ndc_with_flag(self) -> tuple[np.ndarray, bool]:
        """Target centroid in NDC plus whether the mask actually saw it."""
        if not self._camera or self._last_render is None:
            achieved, _ = self._goal_arrays()
            ndc = np.asarray(achieved[:2], dtype=float) if achieved.size >= 2 else np.zeros(2)
            return np.asarray(ndc, dtype=float), True
        _, mask = self._last_render
        present, centre = get_centroid(mask, int(self._target_id))
        if present:
            return np.asarray(centre, dtype=float).ravel()[:2], True
        # 出视野时官方也是这样兜底：把世界坐标投影进画面。画面外的值会超出
        # [-1, 1] —— 那正是「该往哪边转」的信息，不能丢。
        pos, _ = get_body_pose(int(self._target_id))
        ndc = self._ecm.get_centroid_proj(np.asarray(pos, dtype=float))
        return np.asarray(ndc, dtype=float).ravel()[:2], False

    def _target_ndc(self) -> np.ndarray:
        """Target centroid in NDC.  Always finite, even when out of view."""
        return self._target_ndc_with_flag()[0]

    def _view_payload(self) -> dict[str, Any]:
        if not self._camera:
            raise ToolError("look", f"{self.task} has no camera (mode={self._mode!r})")
        if self._last_render is None:
            self._ecm.render_image()
        _, mask = self._last_render
        ndc, present = self._target_ndc_with_flag()
        wz = float(np.asarray(self._ecm.wz, dtype=float).ravel()[0])
        objects: list[tuple[int, float, float, int]] = []
        ids, counts = np.unique(mask, return_counts=True)
        for oid, count in zip(ids, counts):
            body_id = int(oid)
            if body_id <= 0:
                continue
            seen, centre = get_centroid(mask, body_id)
            if seen:
                objects.append((body_id, float(centre[0]), float(centre[1]), int(count)))
        objects.sort(key=lambda row: -row[3])
        return {
            "in_view": bool(present),
            "target_ndc": [round(float(ndc[0]), 5), round(float(ndc[1]), 5)],
            "target_px": [
                round(float(ndc[0]) * PX_PER_NDC, 2),
                round(float(ndc[1]) * PX_PER_NDC, 2),
            ],
            "error_px": round(float(np.linalg.norm(ndc) * PX_PER_NDC), 3),
            "wz": round(wz, 5),
            "objects": [
                [body_id, round(u, 4), round(v, 4)] for body_id, u, v, _ in objects[:12]
            ],
            "step": int(self._steps),
            "artifact_name": ENDOSCOPE_IMAGE,
        }

    def _misorientation(self) -> float | None:
        if self._mode != "roll":
            return None
        achieved, _ = self._goal_arrays()
        return float(achieved[0]) if achieved.size else None

    def _state_payload(self) -> dict[str, Any]:
        achieved, desired = self._goal_arrays()
        goal_a = tuple(float(v) for v in achieved)
        goal_d = tuple(float(v) for v in desired)
        # 跟踪任务的成功判据只看像面两维（官方 ``_is_success`` 用的就是
        # ``[..., :2]``）。``achieved`` 的第三位是相机 roll 修正量 ``wz``，
        # 混进模长会得到一个恒大于 0.05 的「距离」，和成功与否完全无关。
        n = min(len(goal_a), len(goal_d))
        if self._mode == "track":
            n = min(n, 2)
        goal_dist = (
            float(np.linalg.norm(np.asarray(goal_a[:n]) - np.asarray(goal_d[:n])))
            if n
            else math.inf
        )
        eef = self._eef_pos()
        payload: dict[str, Any] = {
            "step": int(self._steps),
            "steps_left": int(max(0, self._max_steps - self._steps)),
            "eef_pos": [round(float(v), 6) for v in eef],
            "misorientation": self._misorientation(),
            "roll_deg": round(self._roll_deg(), 4),
            "achieved_goal": [round(v, 6) for v in goal_a],
            "desired_goal": [round(v, 6) for v in goal_d],
            "goal_dist": round(goal_dist, 6),
            "success_radius": self._success_radius,
            "success": bool(self._success),
            "terminated": bool(self._success or self._lost),
            "truncated": bool(self._truncated),
            "mode": self._mode,
            "world_scale": self._scaling,
            "lost": bool(self._lost),
        }
        if self._camera:
            view = self._view_payload()
            payload["in_view"] = bool(view["in_view"])
            payload["target_ndc"] = tuple(float(v) for v in view["target_ndc"])
            payload["image_err_px"] = float(view["error_px"])
            payload["wz"] = float(view["wz"])
        return payload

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
        if self._cancelled or self._success or self._lost or self._truncated:
            return
        obs, _reward, terminated, truncated, info = self._env.step(
            np.asarray(action, dtype=np.float64)
        )
        self._read_obs(obs)
        self._steps += 1
        self._total_steps += 1
        if float(info.get("is_success", 0.0)) > 0.5:
            self._success = True
        # ``ActiveTrack`` 的 done 是**失败**信号：目标跑出视野。别把它当成功。
        if bool(terminated) and not self._success:
            self._lost = True
        if bool(truncated) or self._steps >= self._max_steps:
            self._truncated = True

    # -- 跟踪任务的工具 ------------------------------------------------------ #

    def _cvc(self, req: dict[str, Any]) -> dict[str, Any]:
        self._require_mode("cvc", "track")
        raw = req.get("action")
        try:
            action = np.asarray([float(v) for v in raw], dtype=np.float64)
        except (TypeError, ValueError):
            raise ToolError("cvc", "action must be three numbers") from None
        if action.shape != (3,) or not np.all(np.isfinite(action)):
            raise ToolError("cvc", "action must be three numbers")
        if float(np.abs(action).max()) > 1.0 + 1e-9:
            raise ToolError("cvc", "each component must be within [-1, 1]")
        steps = int(req.get("steps", 1))
        if steps < 1:
            raise ToolError("cvc", "steps must be >= 1")

        start = self._target_ndc()
        before_px = float(np.linalg.norm(start) * PX_PER_NDC)
        start_step = self._steps
        for _ in range(steps):
            if self._cancelled or self._success or self._lost or self._truncated:
                break
            self._step(action)
        final = self._target_ndc()
        return {
            "action": [float(v) for v in action],
            "steps_used": int(self._steps - start_step),
            "start_ndc": [round(float(start[0]), 5), round(float(start[1]), 5)],
            "final_ndc": [round(float(final[0]), 5), round(float(final[1]), 5)],
            "error_px_before": round(before_px, 3),
            "error_px_after": round(float(np.linalg.norm(final) * PX_PER_NDC), 3),
            "terminated": bool(self._success),
            "lost": bool(self._lost),
            "truncated": bool(self._truncated),
        }

    def _track(self, req: dict[str, Any]) -> dict[str, Any]:
        self._require_mode("track", "track")
        steps = int(req.get("steps", 200))
        if steps < 1:
            raise ToolError("track", "steps must be >= 1")
        tol_px = float(req.get("tol_px", 1.0))
        if not math.isfinite(tol_px) or tol_px <= 0.0:
            raise ToolError("track", "tol_px must be a positive number of pixels")
        gain = float(req.get("gain", NDC_PER_UNIT))
        if not math.isfinite(gain) or gain <= 0.0:
            raise ToolError("track", "gain must be positive")
        damp = float(req.get("damp", TRACK_DAMP))
        if not math.isfinite(damp) or not 0.0 < damp <= 1.0:
            raise ToolError("track", "damp must be in (0, 1]")
        ff = float(req.get("ff", TRACK_FF))
        if not math.isfinite(ff) or not 0.0 <= ff <= 1.0:
            raise ToolError("track", "ff must be in [0, 1]")
        target = req.get("target_ndc")
        if target is None:
            target = np.zeros(2)
        else:
            try:
                target = np.asarray([float(v) for v in target], dtype=np.float64)
            except (TypeError, ValueError):
                raise ToolError("track", "target_ndc must be two numbers") from None
            if target.shape != (2,) or not np.all(np.isfinite(target)):
                raise ToolError("track", "target_ndc must be two numbers")

        start = self._target_ndc()
        start_px = float(np.linalg.norm(target - start) * PX_PER_NDC)
        errors: list[float] = []
        start_step = self._steps
        ok = False
        prev_ndc = start
        prev_cmd = np.zeros(2, dtype=np.float64)
        while self._steps - start_step < steps:
            if self._cancelled or self._success or self._lost or self._truncated:
                break
            cur = self._target_ndc()
            err = target - cur
            err_px = float(np.linalg.norm(err) * PX_PER_NDC)
            errors.append(err_px)
            if err_px <= tol_px:
                ok = True
            # 比例控制：1 个 action 单位 ≈ gain NDC，所以 err/gain 就是「一步走
            # 完」的指令；damp<1 留一点余量给增益误差（实测 ±10%）。
            # 速度前馈：目标在动时，光靠比例项永远落后一个「它这步会走多远」。
            # 质心实际位移 Δu = gain*a + v_target，所以把上一帧动作本该造成的
            # 位移减掉，剩下的就是目标自己的速度 v_target（NDC/步）。要抵消它，
            # 这一帧就要少走 -v_target，即指令减去 ff*v_target/gain。
            # 目标静止时 v_target≈0，这一项自动退化，不影响 StaticTrack。
            v_est = (cur - prev_ndc) - gain * prev_cmd
            cmd = np.clip(damp * err / gain - ff * v_est / gain, -1.0, 1.0)
            self._step(np.asarray([cmd[0], cmd[1], 0.0], dtype=np.float64))
            prev_ndc, prev_cmd = cur, cmd
        final = self._target_ndc()
        final_px = float(np.linalg.norm(target - final) * PX_PER_NDC)
        return {
            "ok": bool(ok or self._success),
            "steps_used": int(self._steps - start_step),
            "steps_left": int(max(0, self._max_steps - self._steps)),
            "start_px": round(start_px, 3),
            "final_px": round(final_px, 3),
            "mean_px": round(float(np.mean(errors or [start_px])), 3),
            "worst_px": round(float(np.max(errors or [start_px])), 3),
            "lost": bool(self._lost),
            "success": bool(self._success),
            "terminated": bool(self._success or self._lost),
            "truncated": bool(self._truncated),
        }

    # -- tools -------------------------------------------------------------- #

    def _require_mode(self, tool: str, wanted: str) -> None:
        if self._mode == wanted:
            return
        owner = {"move": "move_to", "roll": "roll_to/roll_by", "track": "cvc/track"}[
            self._mode
        ]
        raise ToolError(
            tool,
            f"{self.task} is driven by {owner} (mode={self._mode!r}), not {tool}",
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
    * ``mode="track"`` (``StaticTrack``, ``ActiveTrack``): the arm is driven by
      camera velocity, and the task scores the TARGET CUBE'S PIXEL CENTROID.
      There the camera is your only sense: ``look()`` returns the centroid in
      normalised image coordinates (free - no simulator step), ``image()``
      returns the pixels, and ``track`` closes the loop until the target sits
      at the image centre.  On ``StaticTrack`` the target is still; on
      ``ActiveTrack`` it moves the whole 500-step episode, and losing it ends
      the run.

    Positions are WORLD UNITS.  The ECM's ``SCALING`` is 1, so they happen to
    be metres; read ``state().world_scale`` instead of assuming.  One action
    step moves the end effector at most ``0.01 * world_scale`` world units and
    rolls at most 3 degrees.  The episode ends when the simulator's success
    predicate fires (``terminated``) or the step budget runs out
    (``truncated``).
    """

    NAME = "surrol_ecm"
    RESULT_TYPES = (EcmState, EcmMove, Roll, View, Cvc, Track)
    STATEFUL_TOOLS = frozenset({"move_to", "roll_to", "roll_by", "cvc", "track"})
    #: ``world_map`` is the only member this robot genuinely lacks: ``look``
    #: reports centroids, never per-pixel world coordinates.
    ABSENT_MEMBERS = frozenset({"world_map"})
    CAMERAS = ("endoscope",)
    IMAGE_ARTIFACTS = {
        ("endoscope", "high"): ENDOSCOPE_IMAGE,
        ("endoscope", "mask"): ENDOSCOPE_MASK,
    }
    ON_MOTION_IMAGES = (ENDOSCOPE_IMAGE,)
    SHOW_RESOLUTION = "high"
    SUMMARY_KEYS = (
        "step",
        "steps_left",
        "final_dist",
        "reached",
        "error_deg",
        "misorientation",
        "goal_dist",
        "image_err_px",
        "steps_used",
        "mean_px",
        "worst_px",
        "lost",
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
        """``"move"`` (``move_to``), ``"roll"`` (``roll_to``) or ``"track"`` (``cvc`` / ``track``)."""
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

    # -- 跟踪任务：感知与控制 ----------------------------------------------- #

    def look(self) -> View:
        """Read what the endoscope sees: where the target is, in px and NDC.

        Only available on the tracking tasks (``state().mode == "track"``).

        This costs NO simulator step: those tasks render the camera on every
        step anyway, and the frame is cached.  Call it as often as you like.

        The number that decides the task is ``target_ndc``: the tracked
        target's centroid in normalised image coordinates - ``(0, 0)`` is the
        centre of the frame, ``(+-1, +-1)`` the corners, one unit = 128 px.
        ``StaticTrack`` succeeds once ``|target_ndc| < 0.01`` (1.28 px), i.e.
        the target has to sit within about a pixel of the centre; read the
        numbers, do not eyeball the picture.  When the target has left the
        frame ``in_view`` is False and the numbers come from projecting its
        world position instead, so they can exceed 1 - that is the direction to
        turn, not an error.
        """
        return _build_view(self._readonly("look", {}))

    def image(
        self, camera: str = "endoscope", *, resolution: str = "high", step: int = -1
    ) -> Any:
        """Load the current endoscope frame as a uint8 array (256, 256, 3), RGB.

        Args:
            camera: ``"endoscope"``, the only camera.
            resolution: ``"high"`` for the RGB image, ``"mask"`` for the
                segmentation image (every visible object in its own flat
                colour - handy when the target and the scenery look alike).
            step: only ``-1`` (latest) is kept; earlier frames are not stored.
        """
        return super().image(camera, resolution=resolution, step=step)

    def cvc(
        self, pan: float = 0.0, tilt: float = 0.0, dolly: float = 0.0, *, steps: int = 1
    ) -> Cvc:
        """Send a raw camera-velocity command - the tracking tasks' native action.

        Only available on the tracking tasks (``state().mode == "track"``).

        ``pan`` sweeps the view sideways, ``tilt`` up and down, ``dolly``
        pushes the camera in and out (that one scales the picture about its
        centre and barely moves a centroid).  Each is in ``[-1, 1]`` and one
        unit shifts the centroid by about 0.045 NDC = 5.8 px - which is also
        the per-step maximum, so a target further away than that cannot be
        caught in one step.

        Most programs want ``track`` instead; reach for ``cvc`` when you want
        to measure the response yourself (compare ``error_px_before`` with
        ``error_px_after``) or to move the camera with no target in view.

        Args:
            pan / tilt / dolly: command components, each in ``[-1, 1]``.
            steps: repeat the same command this many simulator steps.
        Returns:
            Cvc; ``lost`` means the target left the frame and the run is over.
        """
        return self._stateful(
            "cvc",
            {
                "action": [float(pan), float(tilt), float(dolly)],
                "steps": int(steps),
            },
            _build_cvc,
        )

    def track(
        self,
        *,
        steps: int = 200,
        tol_px: float = 1.0,
        target_ndc: list[float] | None = None,
    ) -> Track:
        """Servo the camera so the target's centroid sits at an image point.

        Only available on the tracking tasks (``state().mode == "track"``).

        A closed loop, one simulator step per iteration: measure the centroid
        with ``look``, command ``cvc`` toward the target point, repeat.  It
        re-measures every step, so the fixed gain inside is enough even though
        the gain varies by about 10% with depth and off-axis angle.

        Two terms: a proportional term ``damp * err / 0.045`` and, for moving
        targets, a velocity feedforward that estimates the target's own image
        velocity from the residual of the last step and cancels it.  On a still
        target the residual is ~0, so it costs ``StaticTrack`` nothing.

        Use it for BOTH tracking tasks:

        * ``StaticTrack`` (target still): call ``track(steps=state().steps_left)``
          once.  It stops as soon as the episode succeeds, typically 15-25
          steps, and returns ``success=True``.
        * ``ActiveTrack`` (target moving, 500 steps): call
          ``track(steps=state().steps_left)`` once as well.  It does NOT stop
          early - the target never stops - and returns when the budget runs out
          with ``lost=False``.  ``lost=True`` means the target left the frame
          and the run is over.

        Do not script the loop yourself with ``cvc`` unless you want to study
        the response; the per-step gain is small (5.8 px) and a hand-written
        loop is just this one with worse bookkeeping.

        Args:
            steps: simulator step budget.  ``state().steps_left`` runs the rest
                of the episode.
            tol_px: image distance that counts as "centred", pixels.  Default
                1 px, tighter than ``StaticTrack``'s 1.28 px success radius.
            target_ndc: image point to hold, default ``[0, 0]`` (the frame
                centre).  Anything else parks the target off-centre.
        Returns:
            Track with ``ok``, ``success``, ``lost``, ``steps_used`` and the
            error statistics in pixels.
        """
        return self._stateful(
            "track",
            {
                "steps": int(steps),
                "tol_px": float(tol_px),
                "target_ndc": None if target_ndc is None else [float(v) for v in target_ndc],
            },
            _build_track,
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
            in_view=None if payload.get("in_view") is None else bool(payload["in_view"]),
            target_ndc=_tuple_n(payload.get("target_ndc")) or None,
            image_err_px=(
                None if payload.get("image_err_px") is None else float(payload["image_err_px"])
            ),
            wz=None if payload.get("wz") is None else float(payload["wz"]),
            lost=bool(payload.get("lost", False)),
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


def _build_view(payload: dict[str, Any]) -> View:
    ndc = _tuple_n(payload.get("target_ndc"))
    px = _tuple_n(payload.get("target_px"))
    rows = payload.get("objects") or []
    return View(
        in_view=bool(payload.get("in_view", False)),
        target_ndc=(ndc + (0.0, 0.0))[:2],
        target_px=(px + (0.0, 0.0))[:2],
        error_px=float(payload.get("error_px", math.inf)),
        wz=float(payload.get("wz", 0.0)),
        objects=tuple(
            (int(row[0]), float(row[1]), float(row[2]))
            for row in rows
            if len(row) >= 3
        ),
        step=int(payload.get("step", 0)),
        artifact_name=str(payload.get("artifact_name", "")),
    )


def _build_cvc(payload: dict[str, Any]) -> Cvc:
    return Cvc(
        action=(_tuple_n(payload.get("action")) + (0.0, 0.0, 0.0))[:3],
        steps_used=int(payload.get("steps_used", 0)),
        start_ndc=(_tuple_n(payload.get("start_ndc")) + (0.0, 0.0))[:2],
        final_ndc=(_tuple_n(payload.get("final_ndc")) + (0.0, 0.0))[:2],
        error_px_before=float(payload.get("error_px_before", math.inf)),
        error_px_after=float(payload.get("error_px_after", math.inf)),
        terminated=bool(payload.get("terminated")),
        lost=bool(payload.get("lost")),
        truncated=bool(payload.get("truncated")),
    )


def _build_track(payload: dict[str, Any]) -> Track:
    return Track(
        ok=bool(payload.get("ok", False)),
        steps_used=int(payload.get("steps_used", 0)),
        steps_left=int(payload.get("steps_left", 0)),
        start_px=float(payload.get("start_px", math.inf)),
        final_px=float(payload.get("final_px", math.inf)),
        mean_px=float(payload.get("mean_px", math.inf)),
        worst_px=float(payload.get("worst_px", math.inf)),
        lost=bool(payload.get("lost")),
        success=bool(payload.get("success")),
        terminated=bool(payload.get("terminated")),
        truncated=bool(payload.get("truncated")),
    )


#: 分割掩膜上色用的调色板（BGR，cv2 的通道顺序）。
_MASK_PALETTE = (
    (60, 76, 231), (219, 152, 52), (34, 126, 230), (143, 204, 158),
    (60, 86, 16), (140, 140, 222), (31, 193, 180), (15, 196, 241),
    (182, 89, 219), (128, 64, 128), (52, 147, 26), (44, 160, 198),
)


def _colourise_mask(mask: np.ndarray) -> np.ndarray:
    """Turn a pybullet segmentation mask into an RGB picture, one hue per object."""
    mask = np.asarray(mask)
    frame = np.zeros((*mask.shape[:2], 3), dtype=np.uint8)
    for index, body_id in enumerate(np.unique(mask)):
        if int(body_id) <= 0:
            continue
        colour = _MASK_PALETTE[index % len(_MASK_PALETTE)]
        frame[mask == body_id] = colour  # 已经是 BGR
    return frame


# --------------------------------------------------------------------------- #
# 注册：把 ECM 挂到 pyrualean.robots 的适配表上（不改源码）
# --------------------------------------------------------------------------- #

ADAPTER = None  # 延迟构造，避免在 import 期就拉起 pyrualean.robots


def register(host: str = "") -> Any:
    """Register ``EcmRobot`` as the ``surrol_ecm`` robot of PyRUA-Lean.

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
            name="surrol_ecm",
            robot_cls=EcmRobot,
            host=host,
            knowledge="surrol_ecm",
            blurb=(
                "a dVRK endoscope (ECM) with a camera instead of jaws, "
                "inside the SurRoL surgical-robot simulator"
            ),
            show_examples="`robo.show('endoscope')`",
        )
    if "surrol_ecm" not in _robots.ROBOTS:
        _robots.ROBOTS = tuple(_robots.ROBOTS) + ("surrol_ecm",)
    _sys.modules.setdefault("pyrualean.surrol_ecm", _sys.modules[__name__])
    return ADAPTER


__all__ = [
    "ADAPTER",
    "SUPPORTED_TASKS",
    "Cvc",
    "EcmBackend",
    "EcmMove",
    "EcmRobot",
    "EcmState",
    "Roll",
    "Track",
    "View",
    "register",
]