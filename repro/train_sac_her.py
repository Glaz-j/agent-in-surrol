"""在 CPU 上用 SAC + HER 训练 SurRoL 任务（小规模验证）。

设计要点：
- 使用 SB3 的 HerReplayBuffer，配合 SurRoL GoalEnv 的 compute_reward；
- 单环境 DummyVecEnv（PyBullet 在同一进程内只应有一个 client，因此训练与评估串行）；
- 训练结束后关闭环境，再新建环境做评估；
- 稀疏奖励下 SAC 的自动熵调节容易坍缩（ent_coef 迅速降到 0.01 量级），
  因此提供 `--ent-coef` 用于固定探索强度。

用法：
    python repro/train_sac_her.py --task NeedleReach --steps 30000
    python repro/train_sac_her.py --task ECMReach --steps 30000 \
        --ent-coef 0.1 --learning-starts 5000 --n-sampled-goal 8
"""

from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env


def evaluate(model, task: str, n_episodes: int, seed: int = 10000) -> dict:
    """串行评估。model=None 表示随机策略基线。"""
    env = make_surrol_env(task)
    max_steps = MAX_STEPS[task]

    successes, returns, lengths = [], [], []
    for ep in range(n_episodes):
        obs, _ = env.reset(seed=seed + ep)
        done = False
        steps, ret, success = 0, 0.0, False
        while not done and steps < max_steps:
            if model is None:
                action = env.action_space.sample()
            else:
                action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            ret += float(reward)
            success = success or bool(info.get("is_success", 0.0))
            done = terminated or truncated
            steps += 1
        successes.append(success)
        returns.append(ret)
        lengths.append(steps)
    env.close()

    return {
        "success_rate": float(np.mean(successes)),
        "mean_return": float(np.mean(returns)),
        "mean_length": float(np.mean(lengths)),
        "episodes": n_episodes,
    }


def build_model(args):
    from stable_baselines3 import SAC
    from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor
    from stable_baselines3.her import HerReplayBuffer

    vec_env = DummyVecEnv([lambda: make_surrol_env(args.task)])
    vec_env = VecMonitor(vec_env, info_keywords=("is_success",))

    ent_coef = args.ent_coef if args.ent_coef == "auto" else float(args.ent_coef)

    model = SAC(
        "MultiInputPolicy",
        vec_env,
        replay_buffer_class=HerReplayBuffer,
        replay_buffer_kwargs=dict(
            n_sampled_goal=args.n_sampled_goal,
            goal_selection_strategy="future",
        ),
        learning_rate=args.lr,
        buffer_size=args.buffer_size,
        learning_starts=args.learning_starts,
        batch_size=args.batch_size,
        tau=0.05,
        gamma=args.gamma,
        train_freq=1,
        gradient_steps=1,
        ent_coef=ent_coef,
        policy_kwargs=dict(net_arch=[256, 256]),
        verbose=1,
        seed=args.seed,
        device="cpu",
    )
    return model, vec_env


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="NeedleReach")
    parser.add_argument("--steps", type=int, default=30000)
    parser.add_argument("--eval-episodes", type=int, default=30)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--checkpoint-every", type=int, default=5000)
    parser.add_argument("--out-dir", default="results/rl")
    parser.add_argument("--eval-only", default=None, help="只评估指定模型 zip，不训练")
    parser.add_argument("--random-baseline", action="store_true", help="先跑随机策略基线")
    # 超参数
    parser.add_argument("--n-sampled-goal", type=int, default=4)
    parser.add_argument("--learning-starts", type=int, default=1000)
    parser.add_argument("--gamma", type=float, default=0.95)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--buffer-size", type=int, default=100_000)
    parser.add_argument("--ent-coef", default="auto", help="'auto' 或固定浮点数（如 0.1）")
    parser.add_argument(
        "--run-tag", default="", help="给输出文件加后缀，避免同一任务的不同运行互相覆盖"
    )
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(os.path.join(args.out_dir, "checkpoints"), exist_ok=True)
    suffix = f"_{args.run_tag}" if args.run_tag else ""

    result: dict = {
        "task": args.task,
        "run_tag": args.run_tag,
        "seed": args.seed,
    }
    t_start = time.time()

    if args.random_baseline:
        print("\n[random baseline] evaluating ...", flush=True)
        result["random"] = evaluate(None, args.task, args.eval_episodes, seed=20000)
        print(f"[random baseline] {result['random']}", flush=True)

    if args.eval_only:
        from stable_baselines3 import SAC
        from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor

        # HER 模型加载时必须提供 env；加载后立即关闭避免多开 pybullet client
        load_env = VecMonitor(
            DummyVecEnv([lambda: make_surrol_env(args.task)]),
            info_keywords=("is_success",),
        )
        model = SAC.load(args.eval_only, env=load_env, device="cpu")
        load_env.close()
        result["eval"] = evaluate(model, args.task, args.eval_episodes, seed=30000)
        print(f"[eval-only] {result['eval']}", flush=True)
    else:
        from stable_baselines3.common.callbacks import BaseCallback

        # 超参与步数只在真正训练时记录；--eval-only 时 argparse 里是默认值，记下来会误导
        result["steps"] = args.steps
        result["hyperparams"] = {
            "n_sampled_goal": args.n_sampled_goal,
            "learning_starts": args.learning_starts,
            "gamma": args.gamma,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "ent_coef": args.ent_coef,
            "net_arch": [256, 256],
        }

        model, vec_env = build_model(args)
        ckpt_dir = os.path.join(args.out_dir, "checkpoints", args.task + suffix)
        os.makedirs(ckpt_dir, exist_ok=True)

        class CheckpointCallback(BaseCallback):
            def __init__(self, every: int, save_dir: str):
                super().__init__(verbose=0)
                self.every = every
                self.save_dir = save_dir

            def _on_step(self) -> bool:
                if self.every > 0 and self.n_calls % self.every == 0:
                    path = os.path.join(self.save_dir, f"step_{self.n_calls}")
                    self.model.save(path)
                    print(f"[ckpt] saved {path}.zip @ {self.n_calls} steps", flush=True)
                return True

        print(
            f"\n[train] task={args.task} steps={args.steps} device=cpu "
            f"obs={model.observation_space} act={model.action_space}\n",
            flush=True,
        )

        t0 = time.time()
        model.learn(
            total_timesteps=args.steps,
            callback=CheckpointCallback(args.checkpoint_every, ckpt_dir),
            progress_bar=False,
        )
        train_time = time.time() - t0
        result["train_time_s"] = round(train_time, 1)
        result["train_steps_per_s"] = round(args.steps / max(train_time, 1e-9), 1)
        print(
            f"\n[train] done in {train_time/60:.1f} min "
            f"({result['train_steps_per_s']} steps/s)",
            flush=True,
        )

        final_path = os.path.join(args.out_dir, f"sac_her_{args.task}{suffix}")
        model.save(final_path)
        vec_env.close()

        print("\n[eval] evaluating final policy ...", flush=True)
        result["eval"] = evaluate(model, args.task, args.eval_episodes, seed=30000)
        print(f"[eval] {result['eval']}", flush=True)

    result["total_time_s"] = round(time.time() - t_start, 1)
    out_json = os.path.join(args.out_dir, f"eval_{args.task}{suffix}.json")
    with open(out_json, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[result] -> {out_json}")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())