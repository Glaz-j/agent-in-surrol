# SurRoL 复现（CPU-only / 无 GPU 卡验证）

本仓库记录 [SurRoL](https://github.com/med-air/SurRoL)（RA-L / IROS 2021 手术机器人强化学习平台）在**不申请 GPU 卡**条件下的复现工作。

## 结论速览

在 **4 核 CPU / 8 GB 内存 / 无 GPU / 无显示器** 的 Debian 13 容器中，SurRoL 的仿真与任务层已完整跑通：

- ✅ 官方 10 个任务全部可以创建、`reset()`、`step()`
- ✅ 9/10 任务用官方脚本专家（oracle）在 60 步内达成 `is_success=True`
- ✅ PyBullet 离屏渲染正常（PSM / ECM 相机图像均可见）
- ✅ 吞吐 22–1341 steps/s，峰值内存约 252 MB
- ✅ **SAC + HER 可在 CPU 上训练收敛**：NeedleReach 25k 步 / 22 分钟达到 **90% 成功率**（随机基线 0%）
- ✅ 用官方 oracle 示范做行为克隆，2 分钟达到 100%（NeedleReach）/ 33%（ECMReach）
- ⚠️ 官方原始训练脚本依赖 `openai/baselines + TensorFlow 1.14`（仅支持 Python ≤ 3.7），已用 Stable-Baselines3 重写

详细数据见 [summary.md](summary.md)。

## 目录结构

```
├── resources/official_code/SurRoL/   # 官方仓库（未改动任何源码）
├── envs/surrol-py311/                # Python 3.11 虚拟环境
├── envs/pythons/                     # uv 安装的独立 CPython 3.11
├── repro/run_headless_demo.py        # 无头运行脚本（兼容层 + 基准）
├── repro/surrol_compat.py            # Gymnasium GoalEnv 兼容层
├── repro/train_sac_her.py            # SAC + HER 训练（CPU）
├── repro/eval_sweep.py               # 逐 checkpoint 评估，导出学习曲线
├── repro/bc_oracle.py                # 用官方 oracle 示范做行为克隆
├── scripts/run_all.sh                # 一键跑全部 10 个任务
├── scripts/train_rl.sh               # 一键训练（含稀疏奖励下必需的熵系数修正）
├── results/                          # JSON 指标与渲染帧
├── logs/                             # 运行日志
├── requirements.txt                  # 核心依赖（锁定版本）
├── requirements-lock.txt             # 完整 pip freeze
├── experiment.log                    # 实验总日志
└── summary.md                        # 复现报告
```

## 环境搭建（从零开始）

```bash
# 1) 安装 Python 3.11（pybullet 无 cp312 轮子）
uv python install 3.11

# 2) 创建虚拟环境
uv venv --python 3.11 envs/surrol-py311
source envs/surrol-py311/bin/activate

# 3) 安装依赖
pip install -r requirements.txt

# 4) 安装 SurRoL（editable，不重复装依赖）
cd resources/official_code/SurRoL
pip install -e . --no-deps
```

## 运行

```bash
# 全部 10 个任务，官方专家策略，60 步
bash scripts/run_all.sh 60

# 单个任务 + 保存一帧渲染
envs/surrol-py311/bin/python repro/run_headless_demo.py \
    --task NeedlePick --oracle --steps 100 \
    --render results/frames/needle_pick.png

# SAC + HER 训练（NeedleReach，25k 步约 22 分钟）
bash scripts/train_rl.sh NeedleReach 25000 50

# 导出学习曲线
envs/surrol-py311/bin/python repro/eval_sweep.py --task NeedleReach \
    --glob "results/rl/checkpoints/NeedleReach/step_*.zip" --episodes 50

# 行为克隆官方 oracle 示范（约 2 分钟）
envs/surrol-py311/bin/python repro/bc_oracle.py --task NeedleReach --demos 100
```

## RL 结果速览

| 任务 | 随机基线 | SAC+HER | 训练量 | BC（2 分钟） |
|------|:--------:|:-------:|:------:|:------------:|
| NeedleReach | 0% | **90%** | 25k 步 / 22 min | 100% |
| ECMReach | 0% | 8–10% | 25k–52.8k 步 / 49 min | 33% |

学习曲线：NeedleReach 为 0/0/0/66/58/90%（5k→25k），前 15k 步全零、之后突然起飞，
是稀疏奖励 + HER 的典型形态；ECMReach 在 10k→50k 上是 0/0/8/16/8%，始终没有起飞。
训练时 **必须固定 `ent_coef`**：SB3 默认的 `auto` 会熵坍塌到 0.017，导致全程 0 成功。

## 无头运行的关键兼容处理

官方代码本身面向 Python 3.7 + Gym 0.15.6 + 有显示器的 Ubuntu，直接在新环境运行会遇到 4 个硬阻塞。所有处理均在 `repro/run_headless_demo.py` 中以 monkey-patch 完成，**官方仓库源码零改动**：

| # | 问题 | 现象 | 处理 |
|---|------|------|------|
| 1 | `SurRoLEnv` 在非 human 模式无条件加载 `eglRenderer` 插件 | 无 EGL 时 PyBullet 在 C++ 层直接退出，Python 无法捕获 | 检测不到 `libEGL` 时把 `p.loadPlugin` 替换为返回 -1 的空实现 |
| 2 | 官方使用旧版 Gym 4 元组 API | `gym.make()` 被 gym 0.26 的 `TimeLimit` 包装后解包失败 | 直接实例化任务类（`NeedlePick(...)`），绕开 wrapper |
| 3 | `np.float` / `ndarray.ptp()` 已从 NumPy 删除 | ECM 任务抛 `AttributeError` | 固定 numpy 1.26.4，并补 `np.float = float` 别名 |
| 4 | `roboticstoolbox 1.1.1` 与 `spatialgeometry 1.4.x` 不兼容 | `SceneNode.__init__() got multiple values` | 升级到配套的 `roboticstoolbox-python 1.5.0` |

## 说明

- 本仓库中的 `resources/official_code/SurRoL` 是官方 `main` 分支源码包（2023-06-28 快照），未做任何修改。
- 训练层已用 Stable-Baselines3 在 CPU 上重写并跑通 SAC+HER；DDPG、示范引导 RL、视觉策略未做。
- 学到的策略普遍"压线成功"（第 45–50 步才达成），对比论文数字时需确认回合长度一致。