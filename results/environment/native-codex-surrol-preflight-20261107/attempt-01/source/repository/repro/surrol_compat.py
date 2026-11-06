"""SurRoL 的 Gymnasium 兼容层（用于 Stable-Baselines3 / HER）。

官方 `surrol/gym` 是旧版 Gym API（4 元组 step、gym.spaces），且非 human 模式会无条件
加载 EGL 插件。本模块提供：

- `patch_for_headless()`：无 EGL 时禁用 pybullet 插件加载，并补 `np.float`；
- `SurRoLGymEnv`：把 SurRoL 任务包装成 `gymnasium.Env`，支持 GoalEnv 的
  `compute_reward()`，从而可以直接使用 SB3 的 HerReplayBuffer；
- `make_surrol_env()`：附带 `TimeLimit` 的工厂函数。

官方仓库源码保持零改动。
"""

from __future__ import annotations

import ctypes.util

import gymnasium as gym
import numpy as np
from gymnasium import spaces


TASKS = {
    "NeedleReach": "surrol.tasks.needle_reach:NeedleReach",
    "GauzeRetrieve": "surrol.tasks.gauze_retrieve:GauzeRetrieve",
    "NeedlePick": "surrol.tasks.needle_pick:NeedlePick",
    "PegTransfer": "surrol.tasks.peg_transfer:PegTransfer",
    "NeedleRegrasp": "surrol.tasks.needle_regrasp_bimanual:NeedleRegrasp",
    "BiPegTransfer": "surrol.tasks.peg_transfer_bimanual:BiPegTransfer",
    "ECMReach": "surrol.tasks.ecm_reach:ECMReach",
    "MisOrient": "surrol.tasks.ecm_misorient:MisOrient",
    "StaticTrack": "surrol.tasks.ecm_static_track:StaticTrack",
    "ActiveTrack": "surrol.tasks.ecm_active_track:ActiveTrack",
}

# 官方注册的 max_episode_steps
MAX_STEPS = {
    "NeedleReach": 50,
    "GauzeRetrieve": 50,
    "NeedlePick": 50,
    "PegTransfer": 50,
    "NeedleRegrasp": 50,
    "BiPegTransfer": 50,
    "ECMReach": 50,
    "MisOrient": 50,
    "StaticTrack": 50,
    "ActiveTrack": 500,
}


def patch_for_headless() -> dict:
    """无 GPU / 无显示器环境下运行 SurRoL 所需的最小补丁。"""
    info = {"egl_disabled": False, "np_float_patched": False}

    import pybullet as p

    if ctypes.util.find_library("EGL") is None:
        p.loadPlugin = lambda *args, **kwargs: -1  # type: ignore[assignment]
        info["egl_disabled"] = True

    if not hasattr(np, "float"):
        np.float = float  # type: ignore[attr-defined]
        info["np_float_patched"] = True

    return info


def load_task_class(spec: str):
    module_name, cls_name = spec.split(":")
    module = __import__(module_name, fromlist=[cls_name])
    return getattr(module, cls_name)


def make_surrol_env(
    task: str,
    render_mode: str | None = None,
    max_episode_steps: int | None = None,
):
    """构造带 TimeLimit 的 Gymnasium 环境。"""
    env = SurRoLGymEnv(task, render_mode=render_mode)
    steps = max_episode_steps or MAX_STEPS[task]
    return gym.wrappers.TimeLimit(env, max_episode_steps=steps)


class SurRoLGymEnv(gym.Env):
    """将 SurRoL 任务适配为 gymnasium.Env（GoalEnv 语义）。"""

    metadata = {"render_modes": ["rgb_array"], "render_fps": 20}

    def __init__(self, task: str, render_mode: str | None = None):
        patch_for_headless()

        import surrol.gym  # noqa: F401  # 确保包已初始化

        self.task = task
        self.render_mode = render_mode
        # SurRoL 只有 'human' 与 None 两种连接方式；'rgb_array' 通过 render() 实现
        self._env = load_task_class(TASKS[task])(
            render_mode="human" if render_mode == "human" else None
        )

        sample = self._env._get_obs()
        if isinstance(sample, dict):
            self._is_goal_env = True
            self.observation_space = spaces.Dict(
                {
                    "observation": spaces.Box(
                        -np.inf, np.inf, shape=sample["observation"].shape, dtype=np.float32
                    ),
                    "achieved_goal": spaces.Box(
                        -np.inf, np.inf, shape=sample["achieved_goal"].shape, dtype=np.float32
                    ),
                    "desired_goal": spaces.Box(
                        -np.inf, np.inf, shape=sample["desired_goal"].shape, dtype=np.float32
                    ),
                }
            )
        else:
            self._is_goal_env = False
            self.observation_space = spaces.Box(
                -np.inf, np.inf, shape=np.asarray(sample).shape, dtype=np.float32
            )

        self.action_space = spaces.Box(
            low=-1.0, high=1.0, shape=self._env.action_space.shape, dtype=np.float32
        )
        self._last_obs = sample

    # ------------------------------------------------------------------ #
    @staticmethod
    def _convert_obs(obs):
        if isinstance(obs, dict):
            return {k: np.asarray(v, dtype=np.float32) for k, v in obs.items()}
        return np.asarray(obs, dtype=np.float32)

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        if seed is not None:
            # SurRoL 内部使用全局 np.random
            np.random.seed(seed)
        obs = self._env.reset()
        self._last_obs = obs
        return self._convert_obs(obs), {}

    def step(self, action):
        obs, reward, done, info = self._env.step(np.asarray(action, dtype=np.float64))
        self._last_obs = obs
        info = {"is_success": float(info.get("is_success", 0.0))} if isinstance(info, dict) else {}
        return self._convert_obs(obs), float(reward), bool(done), False, info

    def compute_reward(self, achieved_goal, desired_goal, info):
        """HER 会以 (B, goal_dim) 的批量形式调用。"""
        achieved = np.asarray(achieved_goal, dtype=np.float64)
        desired = np.asarray(desired_goal, dtype=np.float64)
        return np.asarray(
            self._env.compute_reward(achieved, desired, info), dtype=np.float32
        )

    def render(self):
        return self._env.render(mode="rgb_array")

    def close(self):
        return self._env.close()