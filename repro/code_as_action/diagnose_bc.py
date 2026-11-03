"""诊断行为克隆（BC）在长时序任务上为何是 0/30。

``bc_oracle.py`` 的训练 MSE 很低（NeedlePick 0.0059、GauzeRetrieve 0.0116、
PegTransfer 0.0217），但闭环评估是 0/30。这两种情况必须区分开：

* **拟合失败** —— 网络在专家走过的状态上都预测不准。此时 train_mse 应该不低。
* **闭环误差累积（compounding error）** —— 网络在专家状态上很准，但一旦自己的
  动作把状态推离专家分布，后续预测就越来越错。这是 BC 的经典失效模式。

判据：在闭环 rollout 里，同一步同时取

1. ``a_bc``：BC 在**当前（可能是偏离后）状态**上的预测；
2. ``a_or``：官方 ``get_oracle_action()`` 在**同一状态**上的动作。

如果前几步的 ``||a_bc - a_or||`` 很小、后几步迅速变大，就是 (b)。
如果从第 0 步就很大，就是 (a)。

用法::

    PYTHONPATH=.:resources/external/PyRUA-Lean-main/src \
        envs/surrol-py311/bin/python -m repro.code_as_action.diagnose_bc \
        --tasks NeedlePick GauzeRetrieve PegTransfer --episodes 3
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from repro.bc_oracle import flatten_obs
from repro.surrol_compat import MAX_STEPS, make_surrol_env

REPO_ROOT = Path(__file__).resolve().parents[2]

#: 与 ``bc_oracle.py`` 里的网络结构保持一致，否则 ``load_state_dict`` 会失败。
def build_net(in_dim: int, out_dim: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(in_dim, 256), nn.ReLU(),
        nn.Linear(256, 256), nn.ReLU(),
        nn.Linear(256, out_dim), nn.Tanh(),
    )


def load_policy(path: Path):
    ckpt = torch.load(path, map_location="cpu")
    net = build_net(ckpt["in_dim"], ckpt["out_dim"])
    net.load_state_dict(ckpt["state_dict"])
    net.eval()

    def policy(obs_t: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            x = torch.from_numpy(obs_t).float().unsqueeze(0)
            return net(x).squeeze(0).numpy().astype(np.float32)

    return policy


def diagnose(task: str, policy, episodes: int, seed: int) -> dict:
    env = make_surrol_env(task)
    base = env.unwrapped  # SurRoLGymEnv
    max_steps = MAX_STEPS[task]

    rows: list[dict] = []
    successes = 0
    for ep in range(episodes):
        obs, _ = env.reset(seed=seed + ep)
        for step in range(max_steps):
            raw = base._env._get_obs()  # oracle 需要 SurRoL 原始观测
            a_or = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
            a_or = np.clip(a_or, -1.0, 1.0)
            a_bc = policy(flatten_obs(obs))
            diff = a_bc - a_or
            rows.append(
                {
                    "ep": ep,
                    "step": step,
                    "l2": float(np.linalg.norm(diff)),
                    "abs_max": float(np.abs(diff).max()),
                    # 最后一维是夹爪指令，抓取时机错了最容易在这一维看出来
                    "grip_err": float(abs(diff[-1])),
                    "pos_l2": float(np.linalg.norm(diff[:-1])),
                    "a_bc": [round(float(v), 4) for v in a_bc],
                    "a_or": [round(float(v), 4) for v in a_or],
                }
            )
            obs, _reward, terminated, truncated, info = env.step(a_bc)
            if info.get("is_success", 0.0):
                successes += 1
                break
            if terminated or truncated:
                break
    env.close()

    # 按步数分桶：前 3 步 vs 后段，看偏差怎么长
    def _mean(key: str, lo: int, hi: int) -> float | None:
        vals = [r[key] for r in rows if lo <= r["step"] < hi]
        return round(float(np.mean(vals)), 4) if vals else None

    first_bad = next((r["step"] for r in rows if r["l2"] > 0.3), None)
    return {
        "task": task,
        "episodes": episodes,
        "successes": successes,
        "first_step_l2": _mean("l2", 0, 3),
        "mid_step_l2": _mean("l2", 10, 20),
        "late_step_l2": _mean("l2", 30, 60),
        "first_step_grip_err": _mean("grip_err", 0, 3),
        "late_step_grip_err": _mean("grip_err", 30, 60),
        "first_step_pos_l2": _mean("pos_l2", 0, 3),
        "late_step_pos_l2": _mean("pos_l2", 30, 60),
        "first_step_over_0.3": first_bad,
        "max_step": max((r["step"] for r in rows), default=None),
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tasks", nargs="+",
                    default=["NeedlePick", "GauzeRetrieve", "PegTransfer"])
    ap.add_argument("--bc-dir", type=Path, default=REPO_ROOT / "results" / "bc")
    ap.add_argument("--episodes", type=int, default=3)
    ap.add_argument("--seed", type=int, default=30000)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "bc" / "diagnosis.json")
    args = ap.parse_args()

    report = []
    for task in args.tasks:
        ckpt = args.bc_dir / f"bc_{task}.pt"
        if not ckpt.exists():
            print(f"[skip] {task}: 没有 {ckpt}", flush=True)
            continue
        policy = load_policy(ckpt)
        res = diagnose(task, policy, args.episodes, args.seed)
        report.append(res)
        print(
            f"{task:15s} 成功 {res['successes']}/{res['episodes']} | "
            f"L2 前3步={res['first_step_l2']:.3f} 中段={res['mid_step_l2']} "
            f"末段={res['late_step_l2']} | "
            f"首次>0.3 @ step {res['first_step_over_0.3']} | "
            f"grip 前3步={res['first_step_grip_err']:.3f} 末段={res['late_step_grip_err']}",
            flush=True,
        )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[out] {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())