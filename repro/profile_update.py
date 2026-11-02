"""剖析 SAC+HER 在 CPU 上每一步的时间都花在哪。

用法：
    PYTHONPATH=. envs/surrol-py311/bin/python repro/profile_update.py --task ECMReach
"""

from __future__ import annotations

import argparse
import time

import numpy as np

from repro.surrol_compat import make_surrol_env


def timed(label: str, fn, n: int = 20, warmup: int = 1) -> float:
    for _ in range(warmup):
        fn()
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    dt = (time.perf_counter() - t0) / n
    print(f"{label:<34} {dt*1000:9.2f} ms/次", flush=True)
    return dt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="ECMReach")
    ap.add_argument("--fill", type=int, default=600)
    ap.add_argument("--n-sampled-goal", type=int, default=8)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()

    import torch

    torch.set_num_threads(args.threads)
    print(f"[profile] torch threads = {args.threads}", flush=True)

    from stable_baselines3 import SAC
    from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor
    from stable_baselines3.her import HerReplayBuffer

    vec_env = VecMonitor(
        DummyVecEnv([lambda: make_surrol_env(args.task)]), info_keywords=("is_success",)
    )
    model = SAC(
        "MultiInputPolicy",
        vec_env,
        replay_buffer_class=HerReplayBuffer,
        replay_buffer_kwargs=dict(
            n_sampled_goal=args.n_sampled_goal, goal_selection_strategy="future"
        ),
        learning_starts=0,
        batch_size=256,
        ent_coef=0.1,
        policy_kwargs=dict(net_arch=[256, 256]),
        device="cpu",
        verbose=0,
    )

    # 初始化 logger / 学习率调度，否则直接调用 model.train 会报 _logger 缺失
    model._setup_learn(total_timesteps=1000)

    # 灌入真实转移（random policy），同时测量 env.step 成本
    obs = vec_env.reset()
    t0 = time.perf_counter()
    for _ in range(args.fill):
        actions = np.stack(
            [vec_env.action_space.sample() for _ in range(vec_env.num_envs)]
        ).astype(np.float32)
        next_obs, rewards, dones, infos = vec_env.step(actions)
        model.replay_buffer.add(obs, next_obs, actions, rewards, dones, infos)
        obs = next_obs
    env_time = (time.perf_counter() - t0) / args.fill
    print(f"{'env.step + buffer.add':<34} {env_time*1000:9.2f} ms/步", flush=True)

    rb = model.replay_buffer
    timed("HER replay_buffer.sample(256)", lambda: rb.sample(256), n=10, warmup=2)
    timed(
        "actor/critic 梯度更新 model.train",
        lambda: model.train(gradient_steps=1, batch_size=256),
        n=10,
        warmup=2,
    )
    timed("policy.predict (单条)", lambda: model.predict(obs, deterministic=True), n=100)

    print("\n--- torch 线程设置 ---")
    print("num_threads =", torch.get_num_threads(), "interop =", torch.get_num_interop_threads())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())