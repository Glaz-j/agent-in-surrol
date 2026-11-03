"""复现 SurRoL 官方的 **HER + DEMO** 配方（`run/herdemo_needlepick.sh`）。

官方脚本原文（`resources/official_code/SurRoL/run/herdemo_needlepick.sh`）::

    python -m baselines.run --num_env=2 --alg=her --env=NeedlePick-v0 \
        --num_timesteps=1e5 --policy_save_interval=5 \
        --demo_file=../surrol/data/demo/data_NeedlePick-v0_random_100.npz \
        --bc_loss=1 --q_filter=1 --num_demo=100 --demo_batch_size=128 \
        --prm_loss_weight=0.001 --aux_loss_weight=0.0078 --n_cycles=20 \
        --batch_size=1024 --random_eps=0.1 --noise_eps=0.1

三个必须先说清楚的事实：

1. **官方 `--alg=her` 在 OpenAI baselines 里是 DDPG + HER**，不是 SAC。
   `baselines.her.her:make_her` 底层是 `baselines.ddpg.ddpg.DDPG`。本仓库此前
   一直用 SAC 跑 HER（`train_sac_her.py`），这是第一处口径差。
2. **官方 `surrol/data/demo/*.npz` 不在仓库里**，只能用
   `surrol/data/data_generation.py` 的同款方式现场采：跑
   `get_oracle_action()`，**只保留成功的轨迹**（`goToGoal` 里
   `if success: actions.append(...)`）。
3. 官方 demo 轨迹会**跑满 50 步**（成功也不 break），只是不打点。本脚本保持
   这个行为之外还多保留了「成功即停」的短轨迹 —— 见 `--demo-full-length`。

所以本脚本分两档实现，`--demo-mode`：

================  ============================================================
`--demo-mode`    含义
================  ============================================================
`buffer`         演示塞进 `HerReplayBuffer`，靠 HER 的 ``future`` 重标注学习
`bc`             `buffer` + Q-filtered BC 正则，对应官方
                 ``--bc_loss=1 --q_filter=1``（最忠实的一档）
================  ============================================================

用法::

    # 最忠实：DDPG + HER + 100 demos + Q-filtered BC（官方 --alg=her）
    python -m repro.train_her_demo --task NeedlePick --algo ddpg --demo-mode bc

    # 对照：SAC + HER + DEMO（本仓库此前的算法口径）
    python -m repro.train_her_demo --task NeedlePick --algo sac --demo-mode bc

    # 消融：只塞演示、不加 BC loss
    python -m repro.train_her_demo --task NeedlePick --algo ddpg --demo-mode buffer
"""

from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env


# --------------------------------------------------------------------------- #
# 演示采集
# --------------------------------------------------------------------------- #
def collect_demo_episodes(task: str, n_episodes: int, seed: int = 0,
                          full_length: bool = False) -> dict:
    """用官方 `get_oracle_action()` 采集完整轨迹，保留 dict 观测（HER 需要）。

    与 `bc_oracle.collect_demos` 的区别：这里保留 `achieved_goal` 与
    `next_obs`，因为 `HerReplayBuffer` 要在 episode 内做 `future` 重标注；
    只留 flatten 后的向量是补不出 goal 的。

    与官方 `data_generation.py` 的对齐点：**只保留成功的轨迹**
    （它写的是 ``if success: actions.append(episode_acs)``）。

    ``full_length=True`` 时即使成功也跑满回合，和官方 `goToGoal` 一致；
    默认关闭，因为成功后的轨迹对稀疏奖励没有额外信息，却会稀释 demo 密度。
    """
    env = make_surrol_env(task)
    base = env.unwrapped  # SurRoLGymEnv
    max_steps = MAX_STEPS[task]

    episodes: list[list[tuple]] = []
    n_success = 0
    n_attempt = 0
    total = 0
    ep = 0
    # 官方的循环条件是「成功条数 < num_itr」，失败的不计数
    while len(episodes) < n_episodes and ep < n_episodes * 5:
        obs, _ = env.reset(seed=seed + ep)
        ep += 1
        n_attempt += 1
        traj: list[tuple] = []
        success = False
        for _ in range(max_steps):
            raw = base._env._get_obs()  # oracle 需要 SurRoL 原始观测
            action = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
            action = np.clip(action, -1.0, 1.0)
            next_obs, reward, terminated, truncated, info = env.step(action)
            hit = bool(info.get("is_success", 0.0))
            success = success or hit
            done = bool(terminated or truncated)
            # 每条演示末尾强制 done=True，否则 buffer 会把相邻两条接成一条，
            # ``future`` 采样就会跨 episode 取 goal
            traj.append((obs, action, float(reward), next_obs, done))
            obs = next_obs
            if (hit and not full_length) or done:
                break
        if success:
            n_success += 1
            episodes.append(traj)
            total += len(traj)
    env.close()

    return {
        "episodes": episodes,
        "attempts": n_attempt,
        "oracle_success_rate": n_success / max(n_attempt, 1),
        "n_transitions": total,
    }


def fill_buffer(model, episodes: list[list[tuple]]) -> int:
    """把演示逐条写进 `HerReplayBuffer`（`done` 切分 episode）。"""
    buf = model.replay_buffer
    assert buf is not None
    n = 0
    for traj in episodes:
        last = len(traj) - 1
        for i, (obs, act, rew, next_obs, done) in enumerate(traj):
            buf.add(
                obs={k: np.asarray(v, dtype=np.float32)[None] for k, v in obs.items()},
                next_obs={k: np.asarray(v, dtype=np.float32)[None] for k, v in next_obs.items()},
                action=np.asarray(act, dtype=np.float32).reshape(1, -1),
                reward=np.array([rew], dtype=np.float32),
                done=np.array([bool(done) or i == last], dtype=np.float32),
                infos=[{"TimeLimit.truncated": False}],
            )
            n += 1
    return n


def stack_demos(episodes: list[list[tuple]]) -> tuple[dict, np.ndarray]:
    """把轨迹摊平成 (obs_dict, actions)，供 BC 正则采样。"""
    keys = list(episodes[0][0][0].keys())
    obs = {k: [] for k in keys}
    acts = []
    for traj in episodes:
        for o, a, _r, _no, _d in traj:
            for k in keys:
                obs[k].append(np.asarray(o[k], dtype=np.float32))
            acts.append(np.asarray(a, dtype=np.float32))
    return ({k: np.asarray(v, dtype=np.float32) for k, v in obs.items()},
            np.asarray(acts, dtype=np.float32))# --------------------------------------------------------------------------- #
# Q-filtered BC 的公共部分
# --------------------------------------------------------------------------- #
def _bc_helpers(th):
    """返回 ``(sample_demo, bc_term)`` 两个闭包，SAC / DDPG 共用。

    「Q-filtered」的语义来自官方 ``--q_filter=1``：**只有当 critic 认为
    演示动作比当前策略动作更好时**（``Q(s,a_demo) > Q(s,π(s))``），才把策略
    往演示上拉。否则 critic 已经更看好策略自己的动作，再拉回去只会拖后腿。
    """

    def sample_demo(model):
        n = len(model._demo_actions)
        idx = np.random.randint(0, n, size=min(model.demo_batch_size, n))
        obs = {k: th.as_tensor(v[idx], device=model.device, dtype=th.float32)
               for k, v in model._demo_obs.items()}
        act = th.as_tensor(model._demo_actions[idx], device=model.device,
                           dtype=th.float32)
        return obs, act

    def bc_term(model, q_fn):
        demo_obs, demo_act = sample_demo(model)
        pi_demo = model.actor(demo_obs)
        if isinstance(pi_demo, tuple):  # SAC 的 forward 在某些版本会带 log_prob
            pi_demo = pi_demo[0]
        with th.no_grad():
            q_demo = q_fn(demo_obs, demo_act).reshape(-1)
            q_pi = q_fn(demo_obs, pi_demo).reshape(-1)
            mask = (q_demo > q_pi).float().reshape(-1)
        bc_per = ((demo_act - pi_demo) ** 2).mean(dim=1)  # (B,)
        # 注意：mask 与 bc_per 都必须是 1-D。曾经这里 mask 是 (B,1)、bc_per 是
        # (B,)，乘起来广播成 (B,B)，Q-filter 退化成「全体无差别回归」。
        assert mask.shape == bc_per.shape, (mask.shape, bc_per.shape)
        bc_loss = (mask * bc_per).sum() / (mask.sum() + 1e-8)
        model.bc_loss_log.append(float(bc_loss.item()))
        model.bc_frac_log.append(float(mask.mean().item()))
        model.bc_per_max_log.append(float(bc_per.max().item()))
        return bc_loss

    return sample_demo, bc_term


def _init_bc(model, demo_obs, demo_actions, demo_batch_size, prm_loss_weight):
    model._demo_obs = demo_obs
    model._demo_actions = demo_actions
    model.demo_batch_size = demo_batch_size
    model.prm_loss_weight = prm_loss_weight
    model.bc_loss_log = []
    model.bc_frac_log = []
    model.bc_per_max_log = []


def _record_bc(model):
    if model.bc_loss_log:
        model.logger.record("train/bc_loss", float(np.mean(model.bc_loss_log[-100:])))
        model.logger.record("train/bc_mask_frac", float(np.mean(model.bc_frac_log[-100:])))


# --------------------------------------------------------------------------- #
# SAC + Q-filtered BC
# --------------------------------------------------------------------------- #
def make_bc_sac():
    """SAC 的 actor loss 上再加一项 Q-filtered BC 正则。"""
    import torch as th
    from stable_baselines3 import SAC
    from stable_baselines3.common.utils import polyak_update

    _sample_demo, bc_term = _bc_helpers(th)

    class BCSAC(SAC):
        def __init__(self, *args, demo_obs=None, demo_actions=None,
                     demo_batch_size: int = 128,
                     prm_loss_weight: float = 0.001, **kwargs):
            super().__init__(*args, **kwargs)
            _init_bc(self, demo_obs, demo_actions, demo_batch_size, prm_loss_weight)

        def train(self, gradient_steps: int, batch_size: int = 64) -> None:  # type: ignore[override]
            self.policy.set_training_mode(True)
            optimizers = [self.actor.optimizer, self.critic.optimizer]
            if self.ent_coef_optimizer is not None:
                optimizers += [self.ent_coef_optimizer]
            self._update_learning_rate(optimizers)

            ent_coef_losses, ent_coefs = [], []
            actor_losses, critic_losses = [], []

            for _ in range(gradient_steps):
                replay_data = self.replay_buffer.sample(batch_size, env=self._vec_normalize_env)  # type: ignore[union-attr]

                actions_pi, log_prob = self.actor.action_log_prob(replay_data.observations)
                log_prob = log_prob.reshape(-1, 1)

                ent_coef_loss = None
                if self.ent_coef_optimizer is not None and self.log_ent_coef is not None:
                    ent_coef = th.exp(self.log_ent_coef.detach())
                    ent_coef_loss = -(self.log_ent_coef * (log_prob + self.target_entropy).detach()).mean()
                    ent_coef_losses.append(ent_coef_loss.item())
                else:
                    ent_coef = self.ent_coef_tensor
                ent_coefs.append(ent_coef.item())

                if ent_coef_loss is not None and self.ent_coef_optimizer is not None:
                    self.ent_coef_optimizer.zero_grad()
                    ent_coef_loss.backward()
                    self.ent_coef_optimizer.step()

                with th.no_grad():
                    next_actions, next_log_prob = self.actor.action_log_prob(replay_data.next_observations)
                    next_q_values = th.cat(self.critic_target(replay_data.next_observations, next_actions), dim=1)
                    next_q_values, _ = th.min(next_q_values, dim=1, keepdim=True)
                    next_q_values = next_q_values - ent_coef * next_log_prob.reshape(-1, 1)
                    target_q_values = replay_data.rewards + (1 - replay_data.dones) * self.gamma * next_q_values

                current_q_values = self.critic(replay_data.observations, replay_data.actions)
                critic_loss = 0.5 * sum(th.nn.functional.mse_loss(cq, target_q_values)
                                        for cq in current_q_values)
                critic_losses.append(critic_loss.item())

                self.critic.optimizer.zero_grad()
                critic_loss.backward()
                self.critic.optimizer.step()

                q_values_pi = th.cat(self.critic(replay_data.observations, actions_pi), dim=1)
                min_qf_pi, _ = th.min(q_values_pi, dim=1, keepdim=True)
                actor_loss = (ent_coef * log_prob - min_qf_pi).mean()

                # min over critics，与 actor loss 的取值口径一致
                def _qf(o, a):
                    return th.min(th.cat(self.critic(o, a), dim=1), dim=1)[0]

                actor_loss = actor_loss + self.prm_loss_weight * bc_term(self, _qf)
                actor_losses.append(float(actor_loss.item()))

                self.actor.optimizer.zero_grad()
                actor_loss.backward()
                self.actor.optimizer.step()

                if self._n_updates % 1 == 0:
                    polyak_update(self.critic.parameters(), self.critic_target.parameters(), self.tau)
                    polyak_update(self.batch_norm_stats, self.batch_norm_stats_target, 1.0)
                self._n_updates += 1

            self.logger.record("train/n_updates", self._n_updates, exclude="tensorboard")
            self.logger.record("train/ent_coef", np.mean(ent_coefs))
            self.logger.record("train/actor_loss", np.mean(actor_losses))
            self.logger.record("train/critic_loss", np.mean(critic_losses))
            _record_bc(self)
            if len(ent_coef_losses) > 0:
                self.logger.record("train/ent_coef_loss", np.mean(ent_coef_losses))

    return BCSAC# --------------------------------------------------------------------------- #
# DDPG + Q-filtered BC —— 官方 `--alg=her` 的真实底子
# --------------------------------------------------------------------------- #
def make_bc_ddpg():
    """`BC DDPG`：OpenAI baselines 的 `--alg=her` 实际就是 DDPG + HER。

    这一点很容易被忽略：baselines 里 `her` 不是 SAC，而是
    `baselines.her.her:make_her` → `DDPG` + `HindsightExperienceReplayWrapper`。
    确定性 actor 正好适合 Q-filtered BC —— BC 回归的就是确定性动作，不存在
    SAC 那种「策略是分布、BC 拉的是均值」的错位。
    """
    import torch as th
    import torch.nn.functional as F
    from stable_baselines3 import DDPG
    from stable_baselines3.common.utils import polyak_update

    _sample_demo, bc_term = _bc_helpers(th)

    class BCDDPG(DDPG):
        def __init__(self, *args, demo_obs=None, demo_actions=None,
                     demo_batch_size: int = 128,
                     prm_loss_weight: float = 0.001, **kwargs):
            super().__init__(*args, **kwargs)
            _init_bc(self, demo_obs, demo_actions, demo_batch_size, prm_loss_weight)

        def train(self, gradient_steps: int, batch_size: int = 100) -> None:  # type: ignore[override]
            self.policy.set_training_mode(True)
            self._update_learning_rate([self.actor.optimizer, self.critic.optimizer])

            actor_losses, critic_losses = [], []
            for _ in range(gradient_steps):
                self._n_updates += 1
                replay_data = self.replay_buffer.sample(batch_size, env=self._vec_normalize_env)  # type: ignore[union-attr]

                with th.no_grad():
                    noise = replay_data.actions.clone().data.normal_(0, self.target_policy_noise)
                    noise = noise.clamp(-self.target_noise_clip, self.target_noise_clip)
                    next_actions = (self.actor_target(replay_data.next_observations) + noise).clamp(-1, 1)
                    next_q_values = th.cat(self.critic_target(replay_data.next_observations, next_actions), dim=1)
                    next_q_values, _ = th.min(next_q_values, dim=1, keepdim=True)
                    target_q_values = replay_data.rewards + (1 - replay_data.dones) * self.gamma * next_q_values

                current_q_values = self.critic(replay_data.observations, replay_data.actions)
                critic_loss = sum(F.mse_loss(cq, target_q_values) for cq in current_q_values)
                critic_losses.append(critic_loss.item())

                self.critic.optimizer.zero_grad()
                critic_loss.backward()
                self.critic.optimizer.step()

                if self._n_updates % self.policy_delay == 0:
                    actor_loss = -self.critic.q1_forward(
                        replay_data.observations, self.actor(replay_data.observations)).mean()

                    # ---- Q-filtered BC 正则（官方 --bc_loss=1 --q_filter=1）----
                    actor_loss = actor_loss + self.prm_loss_weight * bc_term(
                        self, self.critic.q1_forward)
                    actor_losses.append(float(actor_loss.item()))

                    self.actor.optimizer.zero_grad()
                    actor_loss.backward()
                    self.actor.optimizer.step()

                    polyak_update(self.critic.parameters(), self.critic_target.parameters(), self.tau)
                    polyak_update(self.actor.parameters(), self.actor_target.parameters(), self.tau)
                    polyak_update(self.critic_batch_norm_stats, self.critic_batch_norm_stats_target, 1.0)
                    polyak_update(self.actor_batch_norm_stats, self.actor_batch_norm_stats_target, 1.0)

            self.logger.record("train/n_updates", self._n_updates, exclude="tensorboard")
            if len(actor_losses) > 0:
                self.logger.record("train/actor_loss", np.mean(actor_losses))
            self.logger.record("train/critic_loss", np.mean(critic_losses))
            _record_bc(self)

    return BCDDPG


# --------------------------------------------------------------------------- #
# 建模
# --------------------------------------------------------------------------- #
def build_model(args, demo_obs=None, demo_actions=None):
    from stable_baselines3 import DDPG, SAC
    from stable_baselines3.common.noise import NormalActionNoise
    from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor
    from stable_baselines3.her import HerReplayBuffer

    vec_env = VecMonitor(
        DummyVecEnv([lambda: make_surrol_env(args.task)]),
        info_keywords=("is_success",),
    )

    cls = SAC if args.algo == "sac" else DDPG
    extra: dict = {}
    if args.demo_mode == "bc":
        cls = make_bc_sac() if args.algo == "sac" else make_bc_ddpg()
        extra = dict(
            demo_obs=demo_obs,
            demo_actions=demo_actions,
            demo_batch_size=args.demo_batch_size,
            prm_loss_weight=args.prm_loss_weight,
        )

    # SAC 有熵项自带探索；DDPG 没有，只能靠动作噪声（官方 --noise_eps=0.1）
    if args.algo == "sac":
        algo_kwargs: dict = {
            "ent_coef": args.ent_coef if args.ent_coef == "auto" else float(args.ent_coef),
            "tau": 0.05,
        }
    else:
        n_act = int(np.prod(vec_env.action_space.shape))
        algo_kwargs = {
            "action_noise": NormalActionNoise(
                mean=np.zeros(n_act), sigma=args.noise_eps * np.ones(n_act)
            ),
            "tau": 0.005,
        }

    model = cls(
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
        gamma=args.gamma,
        train_freq=1,
        gradient_steps=1,
        policy_kwargs=dict(net_arch=[256, 256]),
        verbose=1,
        seed=args.seed,
        device="cpu",
        **algo_kwargs,
        **extra,
    )
    return model, vec_env# --------------------------------------------------------------------------- #
# 训练入口
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="NeedlePick")
    ap.add_argument("--algo", choices=("sac", "ddpg"), default="ddpg",
                    help="官方 --alg=her 在 baselines 里是 DDPG+HER；SAC 是本仓库此前的口径")
    ap.add_argument("--steps", type=int, default=100_000)
    ap.add_argument("--eval-episodes", type=int, default=50)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--demo-mode", choices=("none", "buffer", "bc"), default="bc")
    ap.add_argument("--demos", type=int, default=100)
    ap.add_argument("--demo-seed", type=int, default=0)
    ap.add_argument("--demo-full-length", action="store_true",
                    help="演示跑满 50 步（与官方 goToGoal 一致）；默认成功即停")
    ap.add_argument("--demo-batch-size", type=int, default=128)
    ap.add_argument("--prm-loss-weight", type=float, default=0.001)
    ap.add_argument("--noise-eps", type=float, default=0.1,
                    help="DDPG 的动作噪声 sigma，对应官方 --noise_eps=0.1")
    ap.add_argument("--checkpoint-every", type=int, default=20000)
    ap.add_argument("--out-dir", default="results/rl")
    ap.add_argument("--run-tag", default="")
    # 与 train_sac_her.py 一致的主口径超参
    ap.add_argument("--n-sampled-goal", type=int, default=8)
    ap.add_argument("--learning-starts", type=int, default=5000)
    ap.add_argument("--gamma", type=float, default=0.95)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--buffer-size", type=int, default=200_000,
                    help="要比 steps + demo 条数大，否则演示会被在线数据覆盖掉")
    ap.add_argument("--ent-coef", default="0.1")
    args = ap.parse_args()

    from repro.train_sac_her import evaluate

    os.makedirs(args.out_dir, exist_ok=True)
    suffix = f"_{args.run_tag}" if args.run_tag else ""
    tag = f"{args.algo}_{args.demo_mode}"
    result: dict = {
        "task": args.task,
        "algo": args.algo,
        "steps": args.steps,
        "seed": args.seed,
        "demo_mode": args.demo_mode,
        "hyperparams": {
            "n_sampled_goal": args.n_sampled_goal,
            "learning_starts": args.learning_starts,
            "gamma": args.gamma,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "buffer_size": args.buffer_size,
            "net_arch": [256, 256],
        },
    }
    if args.algo == "sac":
        result["hyperparams"]["ent_coef"] = args.ent_coef
    else:
        result["hyperparams"]["noise_eps"] = args.noise_eps
    t_start = time.time()

    demo_obs = demo_actions = None
    if args.demo_mode != "none":
        print(f"\n[demo] 用 get_oracle_action() 采集 {args.demos} 条成功演示 ...", flush=True)
        t_demo = time.time()
        d = collect_demo_episodes(args.task, args.demos, seed=args.demo_seed,
                                  full_length=args.demo_full_length)
        print(
            f"[demo] 成功 {len(d['episodes'])}/{d['attempts']} 次尝试 "
            f"transitions={d['n_transitions']} 耗时={time.time() - t_demo:.1f}s",
            flush=True,
        )
        result["demo"] = {
            "episodes": len(d["episodes"]),
            "attempts": d["attempts"],
            "transitions": d["n_transitions"],
            "oracle_success_rate": d["oracle_success_rate"],
            "full_length": args.demo_full_length,
            "collect_time_s": round(time.time() - t_demo, 1),
        }
        if d["n_transitions"] > args.buffer_size:
            print(f"[warn] 演示 {d['n_transitions']} 条 > buffer_size {args.buffer_size}，"
                  f"演示会被覆盖", flush=True)
        if args.demo_mode == "bc":
            demo_obs, demo_actions = stack_demos(d["episodes"])

    model, vec_env = build_model(args, demo_obs, demo_actions)

    if args.demo_mode != "none":
        n_filled = fill_buffer(model, d["episodes"])
        print(f"[demo] 已写入 HerReplayBuffer：{n_filled} 条 transition，"
              f"buffer size={model.replay_buffer.size()}", flush=True)
        result["demo"]["buffer_transitions"] = n_filled

    print(
        f"\n[train] task={args.task} algo={args.algo} mode={args.demo_mode} "
        f"steps={args.steps} device=cpu\n", flush=True,
    )

    from stable_baselines3.common.callbacks import BaseCallback

    ckpt_dir = os.path.join(args.out_dir, "checkpoints", f"{args.task}_{tag}{suffix}")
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

    t0 = time.time()
    model.learn(
        total_timesteps=args.steps,
        callback=CheckpointCallback(args.checkpoint_every, ckpt_dir),
        progress_bar=False,
    )
    train_time = time.time() - t0
    result["train_time_s"] = round(train_time, 1)
    result["train_steps_per_s"] = round(args.steps / max(train_time, 1e-9), 1)
    print(f"\n[train] done in {train_time/60:.1f} min ({result['train_steps_per_s']} steps/s)",
          flush=True)

    if args.demo_mode == "bc":
        log = getattr(model, "bc_loss_log", [])
        frac = getattr(model, "bc_frac_log", [])
        if log:
            result["bc"] = {
                "prm_loss_weight": args.prm_loss_weight,
                "demo_batch_size": args.demo_batch_size,
                "bc_loss_first100": round(float(np.mean(log[:100])), 5),
                "bc_loss_last100": round(float(np.mean(log[-100:])), 5),
                "q_filter_pass_frac_last100": round(float(np.mean(frac[-100:])), 4),
            }
            print(f"[bc] {result['bc']}", flush=True)

    final_path = os.path.join(args.out_dir, f"sac_her_demo_{args.task}_{tag}{suffix}")
    model.save(final_path)
    vec_env.close()

    print("\n[eval] evaluating final policy ...", flush=True)
    result["eval"] = evaluate(model, args.task, args.eval_episodes, seed=30000)
    print(f"[eval] {result['eval']}", flush=True)

    result["total_time_s"] = round(time.time() - t_start, 1)
    out_json = os.path.join(args.out_dir, f"eval_{args.task}_{tag}{suffix}.json")
    with open(out_json, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[result] -> {out_json}")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())