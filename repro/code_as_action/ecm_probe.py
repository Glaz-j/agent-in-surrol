"""探针：ECM 的动作语义。

回答四个问题：
1. ECMReach 的 action 在 RCM 还是世界系？1 单位 = 多少世界位移？
2. EEF（link4）位置与 ``achieved_goal`` 是否一致？
3. MisOrient 的 misorientation 与 roll 关节是否线性？斜率/符号？
4. ECM 的可达工作区有多大，IK 在哪里失败？
"""

from __future__ import annotations

import numpy as np

from repro.surrol_compat import make_surrol_env, MAX_STEPS
from surrol.utils.pybullet_utils import get_link_pose


def probe_reach(seed: int = 0) -> None:
    env = make_surrol_env("ECMReach", max_episode_steps=MAX_STEPS["ECMReach"])
    base = env.unwrapped
    inner = base._env
    try:
        env.reset(seed=seed)
        print("=== ECMReach ===")
        print("ACTION_SIZE", inner.ACTION_SIZE, "MODE", inner.ACTION_MODE,
              "SCALING", inner.SCALING, "workspace", np.asarray(inner.workspace_limits))
        print("goal", inner.goal, "threshold", inner.distance_threshold)
        for i in range(inner.ecm.DoF):
            print(f"  joint{i} type={inner.ecm.JOINT_TYPES[i]} q={inner.ecm.get_current_joint_position()[i]:.5f}")

        obs = inner._get_obs()
        pos_eef = np.array(get_link_pose(inner.ecm.body, inner.ecm.EEF_LINK_INDEX)[0])
        pos_tip = np.array(get_link_pose(inner.ecm.body, inner.ecm.TIP_LINK_INDEX)[0])
        print("achieved_goal", obs["achieved_goal"], "eef", np.round(pos_eef, 5), "tip", np.round(pos_tip, 5))
        print("|eef-tip|", np.linalg.norm(pos_eef - pos_tip))

        # 动作方向：分别给 +x/+y/+z 单位动作，看 achieved_goal 怎么变
        for axis, name in enumerate("xyz"):
            env.reset(seed=seed)
            obs0 = inner._get_obs()
            a0 = np.array(obs0["achieved_goal"], dtype=float)
            act = np.zeros(3)
            act[axis] = 1.0
            env.step(act)
            obs1 = inner._get_obs()
            a1 = np.array(obs1["achieved_goal"], dtype=float)
            print(f"  action {name}=+1.0 -> d_world={np.round(a1 - a0, 5)} |d|={np.linalg.norm(a1 - a0):.5f}")

        # eef 实际只跟踪 link4？检查 achieved 与 eef 的一致性（多步后）
        env.reset(seed=seed)
        for _ in range(10):
            env.step(np.array([0.2, 0.2, 0.2]))
        obs = inner._get_obs()
        pos_eef = np.array(get_link_pose(inner.ecm.body, inner.ecm.EEF_LINK_INDEX)[0])
        print("after 10 steps: achieved", np.round(obs["achieved_goal"], 5),
              "eef", np.round(pos_eef, 5),
              "diff", np.round(np.array(obs["achieved_goal"]) - pos_eef, 5))

        # 可达范围：从 reset pose 出发，沿每个世界轴扫描，看 achieved 能走多远
        print("\n-- reachability sweep (each axis, 50 steps of full action toward +) --")
        for axis, name in enumerate("xyz"):
            env.reset(seed=seed)
            start = np.array(inner._get_obs()["achieved_goal"], dtype=float)
            for _ in range(50):
                obs = inner._get_obs()
                act = np.zeros(3)
                act[axis] = 1.0
                env.step(act)
            end = np.array(inner._get_obs()["achieved_goal"], dtype=float)
            print(f"  {name}: start={np.round(start, 4)} end={np.round(end, 4)} dz={np.round(end - start, 4)}")
    finally:
        env.close()


def probe_misorient(seed: int = 0) -> None:
    env = make_surrol_env("MisOrient", max_episode_steps=MAX_STEPS["MisOrient"])
    base = env.unwrapped
    inner = base._env
    try:
        env.reset(seed=seed)
        print("\n=== MisOrient ===")
        print("ACTION_SIZE", inner.ACTION_SIZE, "MODE", inner.ACTION_MODE,
              "SCALING", inner.SCALING, "threshold", inner.distance_threshold)
        print("goal", inner.goal)
        q = inner.ecm.get_current_joint_position()
        print("joints", np.round(q, 5), "deg", np.round(np.rad2deg(q), 2))
        obs = inner._get_obs()
        print("achieved(mis)", obs["achieved_goal"], "rad; deg", np.rad2deg(obs["achieved_goal"]))
        print("robot_state", np.round(obs["observation"][:6], 5))

        # 扫描 roll：droll 动作 × n
        print("\n-- roll sweep: action=+1 repeated --")
        for k in range(1, 9):
            env.reset(seed=seed)
            for _ in range(k):
                env.step(np.array([1.0]))
            q = inner.ecm.get_current_joint_position()
            mis = inner._get_obs()["achieved_goal"][0]
            print(f"  k={k} roll_deg={np.rad2deg(q[3]):9.3f} mis_rad={mis:+.5f} "
                  f"mis_deg={np.rad2deg(mis):+8.3f}")

        print("\n-- roll sweep: action=-1 repeated --")
        for k in range(1, 9):
            env.reset(seed=seed)
            for _ in range(k):
                env.step(np.array([-1.0]))
            q = inner.ecm.get_current_joint_position()
            mis = inner._get_obs()["achieved_goal"][0]
            print(f"  k={k} roll_deg={np.rad2deg(q[3]):9.3f} mis_rad={mis:+.5f}")

        # 其它关节在 droll 模式下是否变化
        env.reset(seed=seed)
        q0 = np.array(inner.ecm.get_current_joint_position())
        for _ in range(5):
            env.step(np.array([1.0]))
        q1 = np.array(inner.ecm.get_current_joint_position())
        print("\njoint delta after 5 roll steps:", np.round(q1 - q0, 5))

        # 初始 roll 的随机范围（多个 seed）
        print("\n-- initial roll per seed --")
        for s in range(6):
            env.reset(seed=s)
            q = inner.ecm.get_current_joint_position()
            mis = float(inner._get_obs()["achieved_goal"][0])
            print(f"  seed={s} roll_deg={np.rad2deg(q[3]):9.3f} joints_deg={np.round(np.rad2deg(q), 2)} mis_deg={np.rad2deg(mis):+8.3f}")
    finally:
        env.close()


if __name__ == "__main__":
    probe_reach(0)
    probe_misorient(0)