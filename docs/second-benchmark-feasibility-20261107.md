# 第二机器人 benchmark：本机可行性与原生 LIBERO-PRO 准备情况

2026-11-07，只读盘点。未安装依赖、下载模型/资产、加载权重、启动仿真或调用模型。结论是资源与版本评估，不是运行验证。

**本机首选原生 PyRUA 的 LIBERO-PRO；RoboDojo 保留为更强硬件上的第二路线。** LIBERO-PRO 仍需单进程 smoke 验证内存峰值；不能仅凭装有包就宣称能完成 benchmark。

## 实测硬件与已有环境

| 项目 | 本次只读结果 |
|---|---|
| GPU | RTX 5070，显存 12,227 MiB；Windows NVIDIA driver 572.70 |
| CPU / RAM | Ryzen 5 5600（6 核）；Windows 15.9 GiB RAM |
| WSL | Ubuntu 22.04，内核 6.18.33.2；约 11 GiB RAM，8 GiB swap |
| 物理磁盘空闲 | C: 415.7 GiB；E: 228.7 GiB（会随其他实验改变） |
| WSL 空间 | `df` 报根文件系统 783 GiB 可用，但 VHD 位于 **C 盘**。这是可扩展虚拟盘的逻辑容量，不能把它当成当前物理可写空间 |
| 渲染相关 | `libegl1`、`libosmesa6` 已装；本次 `command -v vulkaninfo` 未找到命令，相关 `dpkg-query` 也未返回 Vulkan 三个安装包。未测试 EGL/Vulkan 渲染 |

本机已有多个 LIBERO/MuJoCo 环境，最相关的是 `/home/robotics/projects/rpent-lab/.venv`（目录约 11 GiB）。只读 package metadata 显示 Python 3.11 site-packages、torch `2.7.1+cu128`、MuJoCo `3.3.0`、robosuite `1.5.2`、NumPy `1.26.4`、`rpent-liberopro==0.2.0`、`rpent-libero==0.2.0`、`rpent-openpi==0.2.2`、`rpent-rlinf==0.3.0`、`sam3==0.1.0`。它是已有用户项目环境，不能直接覆盖升级。

## 四条路线的实际门槛

这里区分“模拟器能启动”与“保留论文中的全部原语、感知模型和 VLA 的原生 PyRUA 复现”。通过删除 VLA、换成真值位姿等方法降低资源需求，属于另一实验条件。

| 路线 | 官方/作者给出的资源与平台信息 | 对当前机器的判断 | 评估所需磁盘级别 |
|---|---|---|---|
| **RoboDojo + PyRUA** | RoboDojo 使用 Isaac Sim 5.1 / Isaac Lab，建议 Ubuntu 22.04、RAM ≥32 GB、VRAM ≥16 GB；PyRUA policy 侧 SAM3 约 8 GB VRAM，仿真另占显存。[安装要求](https://robodojo-benchmark.com/doc/usage/install-and-download/)、[PyRUA 接口](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/robodojo/) | **不适合作为本机当前首发全栈。** RAM 和显存均低于建议，WSL Vulkan 也未验证；把 Astra 放远程不消除本地 SAM3/Isaac 需求。适合原生 Linux ≥32 GB RAM、较大 RTX 显存机器，或分开 policy/simulator 服务 | 官方 Docker 要求至少 **300 GB 空闲供镜像和 build cache**，还不含 `Assets/`；SAM3 checkpoint 另约 3.4 GB。原生安装精确总量未核实，不把 Docker 数字冒充它 |
| **LIBERO-PRO + PyRUA** | 官方复现入口是 RPent `886b3b2`、Python 3.11、torch 2.7.1/cu128、MuJoCo/EGL，保留 Pi0.5 和 SAM3。作者记录 private servers 约 **10 GB GPU memory**；连接已运行服务时环境约 1.5 GB，不代表服务本身免费。[原生安装与运行](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/libero/) | **首选，但贴近 12 GB 上限。** 只开一局；16 GB 主机 RAM/WSL 11 GiB 可能比显存更早成为瓶颈。尚未测峰值、冷启动或模型服务共存 | 全新独立环境+资产+推理权重预留 **30–50 GB，工程估算**；不含大量逐帧日志。依据：现有环境约11 GiB、资产不足1 GB、Pi0.5约7.47 GB、SAM3约3.45 GB，加缓存余量；已有资源可复用 |
| **RoboTwin 2.0 + PyRUA** | 原生栈 SAPIEN/Vulkan + LingBot-VLA，作者记录仿真约7 GB + VLA约9 GB；资产约16 GB。[PyRUA 版本与资源](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/robotwin/) | 同卡全栈约16 GB超出本机；官方 RoboTwin 平台表将 WSL 渲染标为不支持，原生 Linux 更稳妥。[平台表](https://robotwin-platform.github.io/doc/usage/robotwin-install.html) | 资产16 GB确定；加环境/模型/解压缓存预留 **50–100 GB，粗估**，下载前须以固定 checkpoint 文件清单重算 |
| **RoboCasa365 + PyRUA** | RPent 固定分支版本、Python 3.10；环境约3 GB + RLDX-1约15–17 GB显存；原生资产约23 GB。[PyRUA 安装](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/robocasa/) | 模拟器单独启动有希望，完整原生模型栈超过12 GB；远端 VLA 是较现实的后续路线 | 原生资产23 GB确定；全栈预留 **60–120 GB，粗估**。RoboCasa最新版通用安装页写约10 GB资产，与 PyRUA 固定的23 GB资源不同，不能混用版本数字。[通用安装](https://robocasa.ai/docs/build/html/introduction/installation.html) |

Isaac Sim **5.1** 的测试驱动为 Windows 580.88 / Linux 580.65.06，本机 572.70 更旧；这里只记录差距，没有更新驱动。不要把 NVIDIA `latest` 文档后来版本的要求替代 5.1。[5.1 官方要求](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/requirements.html)

## 已有 LIBERO-PRO 资源：可以复用数据，不能冒称版本一致

| 资源 | 准确路径与只读证据 |
|---|---|
| 当前 RPent 环境 | `/home/robotics/projects/rpent-lab/.venv` |
| 环境中的 editable RPent | 指向 `E:/2026study/sim-lab/route-demos/rvicl/rpent-pinned`，WSL 对应 `/mnt/e/2026study/sim-lab/route-demos/rvicl/rpent-pinned` |
| 该 checkout | HEAD `d6daf3413dd203f44bbd4a9f3f08c19db0c2063c`；**有本地未提交修改**，涉及 LIBERO prompt/toolkit 与 planner 等文件。本次未改动、未查看私人运行内容 |
| 主 checkout | `E:/2026study/sim-lab/route-demos/rpent/source`，HEAD `a744bd5f128ebef3cb8c6736cf7cd98adff681f1` |
| 论文指定 RPent | 对上述库执行 `git cat-file -t 886b3b2` 返回对象不存在；该库列出的两个 worktrees 都不是它。**已检查的本地 RPent 安装没有该固定版本**，未声称穷尽全盘所有副本 |
| LIBERO-PRO 资产 | `/home/robotics/.cache/huggingface/hub/datasets--RLinf--LIBERO-PRO-assets/snapshots/e4b10c9adc5735c9c8776917527178e693ef10b3`，`du -shL` 约415 MiB |
| 已有资产链接 | `/home/robotics/projects/rpent-lab/.venv/lib/python3.11/site-packages/liberopro/liberopro/assets` 已链接到上述 snapshot |
| Pi0.5 权重 | `E:/2026study/sim-lab/route-demos/rpent/checkpoints/pi05-libero/model.safetensors`，**7,473,091,464 bytes**；同目录存在 `metadata.pt`（3,236 bytes）和 `physical-intelligence/libero/norm_stats.json`（4,507 bytes） |
| SAM3 权重 | `E:/2026study/sim-lab/route-demos/rpent/checkpoints/sam3/sam3.pt`，**3,450,062,241 bytes** |

权重仅核文件名与大小，未加载或计算全文件 hash；存在不等于内容完整或版本正确。Pi0.5 checkpoint 目录还保留分块下载文件，复用时应引用最终权重目录并核下载清单，不应盲目把整个缓存再复制一遍。

公开来源：[RPent README](https://github.com/RLinf/RPent)、[PyRUA 指定安装步骤](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/libero/)、[RPent 资产入口](https://huggingface.co/datasets/RLinf/LIBERO-PRO-assets)、[Pi0.5 文件清单](https://huggingface.co/RLinf/RLinf-Pi05-LIBERO-130-fullshot-SFT/tree/main)。Pi0.5 远端完整仓库约20.9 GB，其中 optimizer 约13.5 GB；推理不需要 optimizer，不应默认整库重复下载。LIBERO-PRO 原项目的评估入口是 [Zxy-MLlab/LIBERO-PRO](https://github.com/Zxy-MLlab/LIBERO-PRO)，不是新发布的 PRO2.0。

## 许可证与数据入口

- RoboDojo **代码 MIT**；其 [HF 资产/数据仓库](https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo) 标注 **Apache-2.0**。Isaac Sim 仍有自己的 NVIDIA 许可，不能因 benchmark 代码 MIT 就省略。无需为在线代码代理先下载全部演示：官方列出的 LeRobot 数据64/120 GB、HDF5数据523 GB、深度数据约4.5 TB是不同的可选发布，不是最小仿真资产。[数据说明](https://robodojo-benchmark.com/doc/usage/install-and-download/)
- LIBERO 原代码 MIT、README 将数据标为 **CC BY 4.0**；其官方链接的 [HF 演示镜像](https://huggingface.co/datasets/yifengzhu-hf/LIBERO-datasets) 页却标 Apache-2.0，需保留这个来源差异。演示合计约100 GB，并非在线评估的必需下载。PRO 单独发布 BDDL/init 评估文件，RPent 有自己的资产包；不要将普通 LIBERO、PRO 和 PRO2.0 混成一个协议。[原 LIBERO 说明](https://github.com/Lifelong-Robot-Learning/LIBERO)、[PRO 入口](https://github.com/Zxy-MLlab/LIBERO-PRO)
- RoboTwin [代码仓库](https://github.com/RoboTwin-Platform/RoboTwin) 与 [HF 发布页](https://huggingface.co/datasets/TianxingChen/RoboTwin2.0) 标 MIT；整个 HF 仓库约1.53 TB，而本次所需仿真资产是其中的子集，不应整库下载。
- RoboCasa [代码 MIT、资产与数据 CC BY 4.0](https://github.com/robocasa/robocasa#license)，[演示数据目录](https://robocasa.ai/docs/build/html/datasets/datasets_overview.html) 可以按任务/用途选择。
- PyRUA / RPent 为 Apache-2.0；模型另按各自 license。SAM3 下载入口有 gated license 接受要求，本次没有登录或代为接受。[PyRUA SAM3 配置](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/robodojo/)

## 下一阶段最小原生 LIBERO-PRO smoke（提案，尚未执行）

1. 等当前 SurRoL paired 结束。另建固定 RPent `886b3b2` checkout 和独立 Python 3.11 环境，保留原 PyRUA pin；不改上述脏 worktree 或 shared venv。已有 torch wheel/cache 可以减少下载，但依赖锁、源码与运行入口要重新核对。
2. 引用已有 Pi0.5、SAM3 和 PRO assets。先校验固定 revision 的文件清单/哈希、BDDL/init 文件、资产链接与模型配置；明确普通 LIBERO 与 PRO 的版本分界，不下载演示库或 optimizer。
3. 先做无 LLM 的单环境启动、step-0 图像与原语 smoke；记录 RAM/VRAM 峰值和 EGL renderer。再按原生方式启动 Pi0.5/SAM3 服务并验证共存；若出现 OOM，不通过删原语或替换感知来掩盖，转分离服务方案并披露部署变化。
4. 资源稳定后，仅选预先声明的一个开发 task/seed，分别运行原生 PyRUA cells 与 RPent 自带 tool baseline，保存完整初态、图像、工具/代码、tokens、终态和模型返回标识。保留原生原语/感知/VLA与预算定义；这与当前自定义 SurRoL primitive-tools 对照是两个实验，命名和报告分开。
5. 单局成功不代表正式复现完成。固定版本、任务集合、开发/测试切分与服务配置后，才启动对应原生 suite。

本机检查使用 `nvidia-smi`、Windows CIM/Volume 与 WSL 注册信息、`df/free/du`、包 metadata、Git 只读命令以及指定模型文件的文件名/大小。没有触碰当前 `repro/paired` 运行代码。

## 后续已执行的源码准备

同日，已另行克隆官方 RPent 到本仓库 ignored 的 `resources/external/RPent-paper`，
并 detached checkout 到论文指定的完整 commit `886b3b274d3dd30bbc15615ea512d65ae90bc8b3`；
`git status --porcelain` 为空。原有 RPent checkout、venv 和权重未修改。
此次只获取源码，未加载模型、安装新环境或启动 LIBERO。

这个 RPent revision 没有提交 `uv.lock`，其 `libero-pro` extra 中 SAM3、OpenPI、LIBERO 与 LIBERO-PRO
仍引用可移动的 Git 分支。因此下一步必须记录实际解析到的依赖 commits 与完整依赖锁；
仅固定顶层 RPent commit 不能宣称重建了论文当时全部传递依赖。
