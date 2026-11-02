"""用官方 oracle 示范做行为克隆（BC），作为 CPU 上的"正对照"。

目的：区分两种可能——
  (a) SAC+HER 在 CPU 有限步数内学不动（算法/样本量问题）；
  (b) 我们的环境包装、观测、动作链路本身有问题（代码问题）。
如果 BC 能在这个环境里快速达到较高成功率，就说明 (b) 不成立。

数据全部来自 SurRoL 自带的 `get_oracle_action()`（脚本专家），
无需 GPU，几十秒即可采集完成。

用法：
    PYTHONPATH=. envs/surrol-py311/bin/python repro/bc_oracle.py --task ECMReach
    PYTHONPATH=. envs/surrol-py311/bin/python repro/bc_oracle.py --task NeedleReach --demos 150
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env


def flatten_obs(obs) -> np.ndarray:
    """策略输入 = observation + desired_goal（不喂 achieved_goal，避免信息泄漏）。"""
    if isinstance(obs, dict):
        return np.concatenate(
            [np.asarray(obs["observation"], np.float32).ravel(),
             np.asarray(obs["desired_goal"], np.float32).ravel()]
        )
    return np.asarray(obs, np.float32).ravel()


def collect_demos(task: str, n_episodes: int, seed: int = 0) -> dict:
    """用 oracle 采集示范；每个 episode 成功即停止。"""
    env = make_surrol_env(task)
    base = env.unwrapped  # SurRoLGymEnv
    max_steps = MAX_STEPS[task]

    X, Y, ep_rets, ep_success = [], [], [], []
    for ep in range(n_episodes):
        obs, _ = env.reset(seed=seed + ep)
        ret, success, steps = 0.0, False, 0
        for _ in range(max_steps):
            raw = base._env._get_obs()               # oracle 需要 SurRoL 原始观测
            action = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
            action = np.clip(action, -1.0, 1.0)
            X.append(flatten_obs(obs))
            Y.append(action)
            obs, reward, terminated, truncated, info = env.step(action)
            ret += float(reward)
            steps += 1
            if info.get("is_success", 0.0):
                success = True
                break
            if terminated or truncated:
                break
        ep_rets.append(ret)
        ep_success.append(success)
    env.close()

    return {
        "X": np.asarray(X, np.float32),
        "Y": np.asarray(Y, np.float32),
        "oracle_success_rate": float(np.mean(ep_success)),
        "oracle_mean_return": float(np.mean(ep_rets)),
        "oracle_mean_len": float(len(X) / n_episodes),
        "n_samples": int(len(X)),
    }


def evaluate_policy(policy, task: str, n_episodes: int, seed: int = 30000) -> dict:
    env = make_surrol_env(task)
    max_steps = MAX_STEPS[task]
    successes, returns, lengths, first_steps = [], [], [], []
    for ep in range(n_episodes):
        obs, _ = env.reset(seed=seed + ep)
        done, steps, ret, success, first = False, 0, 0.0, False, None
        while not done and steps < max_steps:
            obs_t = flatten_obs(obs)
            action = policy(obs_t)
            obs, reward, terminated, truncated, info = env.step(action)
            ret += float(reward)
            steps += 1
            if not success and info.get("is_success", 0.0):
                success, first = True, steps
            done = terminated or truncated
        successes.append(success)
        returns.append(ret)
        lengths.append(steps)
        if first is not None:
            first_steps.append(first)
    env.close()
    return {
        "success_rate": float(np.mean(successes)),
        "mean_return": float(np.mean(returns)),
        "mean_length": float(np.mean(lengths)),
        "mean_first_success_step": float(np.mean(first_steps)) if first_steps else None,
        "episodes": n_episodes,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="ECMReach")
    ap.add_argument("--demos", type=int, default=100)
    ap.add_argument("--epochs", type=int, default=120)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--eval-episodes", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-dir", default="results/bc")
    args = ap.parse_args()

    import torch
    import torch.nn as nn

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.set_num_threads(4)
    device = "cpu"

    t0 = time.time()
    print(f"\n[demo] 采集 {args.demos} 个 oracle 示范 ...", flush=True)
    data = collect_demos(args.task, args.demos, seed=args.seed)
    print(
        f"[demo] 样本={data['n_samples']} oracle 成功率={data['oracle_success_rate']:.3f} "
        f"平均回报={data['oracle_mean_return']:.2f} 平均长度={data['oracle_mean_len']:.1f}",
        flush=True,
    )

    X = torch.from_numpy(data["X"])
    Y = torch.from_numpy(data["Y"])
    in_dim, out_dim = X.shape[1], Y.shape[1]

    net = nn.Sequential(
        nn.Linear(in_dim, 256), nn.ReLU(),
        nn.Linear(256, 256), nn.ReLU(),
        nn.Linear(256, out_dim), nn.Tanh(),
    ).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=args.lr)

    n = X.shape[0]
    history = []
    for epoch in range(1, args.epochs + 1):
        perm = torch.randperm(n)
        total = 0.0
        for i in range(0, n, args.batch_size):
            idx = perm[i:i + args.batch_size]
            loss = nn.functional.mse_loss(net(X[idx]), Y[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += float(loss) * len(idx)
        mse = total / n
        history.append(mse)
        if epoch % 20 == 0 or epoch == 1:
            print(f"[bc] epoch {epoch:4d}  train_mse={mse:.5f}", flush=True)

    @torch.no_grad()
    def policy(obs_t: np.ndarray) -> np.ndarray:
        x = torch.from_numpy(obs_t).float().unsqueeze(0)
        return net(x).squeeze(0).numpy().astype(np.float32)

    print("\n[eval] 评估 BC 策略 ...", flush=True)
    eval_res = evaluate_policy(policy, args.task, args.eval_episodes)
    print(f"[eval] {eval_res}", flush=True)

    import os

    os.makedirs(args.out_dir, exist_ok=True)
    ckpt_path = os.path.join(args.out_dir, f"bc_{args.task}.pt")
    torch.save(
        {"state_dict": net.state_dict(), "in_dim": in_dim, "out_dim": out_dim},
        ckpt_path,
    )
    result = {
        "task": args.task,
        "demos": args.demos,
        "epochs": args.epochs,
        "n_samples": data["n_samples"],
        "oracle": {
            "success_rate": data["oracle_success_rate"],
            "mean_return": data["oracle_mean_return"],
            "mean_length": data["oracle_mean_len"],
        },
        "bc": {**eval_res, "final_train_mse": history[-1]},
        "policy_path": ckpt_path,
        "train_time_s": round(time.time() - t0, 1),
        "torch": torch.__version__,
    }
    out_json = os.path.join(args.out_dir, f"bc_{args.task}.json")
    with open(out_json, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[result] -> {out_json}")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())