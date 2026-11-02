"""把 SurRoL 装进 PyRUA-Lean 的插件包（阶段 5）。

PyRUA-Lean 用「每个机器人一个模块 + 一个 host 模块」的方式扩展：

* ``pyrualean/<robot>.py`` 定义 ``ADAPTER: RobotAdapter``（机器人类、host 模块名、
  知识文件）；
* ``pyrualean/hosts/<host>.py`` 实现十个符号的 host 契约（``Cell`` / ``boot`` /
  ``dump_card`` / ``run_episode`` ...），``pyrualean.play`` 靠它跑一局。

本目录就是这两类文件。``repro/`` 是**第三方源码树之外**的仓库，而 PyRUA-Lean 的
``src/`` 是 ``scripts/setup_third_party.sh`` 重新拉取的外部 checkout，所以不直接
改动它、而是由 ``install.py`` 幂等地拷贝进去：

    envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install --check
    envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install

安装做四件事（全部幂等）：

1. 拷贝 ``surrol.py`` / ``surrol_ecm.py`` / ``hosts/surrol_native.py`` 到
   ``<PyRUA-Lean>/src/pyrualean/``；
2. 写一个 ``_surrol_repo.py``，把本仓库的绝对路径记下来，让装进去的模块能找到
   ``repro.code_as_action``（不依赖当前工作目录）；
3. 在 ``robots.py`` 的 ``ROBOTS`` 元组里加上 ``"surrol"``、``"surrol_ecm"``；
4. 拼接知识文件：``knowledge/surrol.md`` = 单臂 + 双臂，``knowledge/surrol_ecm.md``
   = ECM 运动 + 跟踪；因为没有 VLA 原语，``-novla`` 变体与全文相同。

安装完的运行方式::

    PYTHONPATH=resources/external/PyRUA-Lean-main/src \\
      envs/surrol-py311/bin/python -m pyrualean.play \\
      --robot surrol --arm cells --task NeedlePick --seed 0 ...

（``repro.code_as_action`` 自己也会把同一路径插进 ``sys.path``，所以从仓库根目录
直接跑也行；``PYTHONPATH`` 只是让 ``python -m pyrualean.play`` 在 import 阶段就能
找到包。）
"""

from __future__ import annotations

__all__ = ["PLUGIN_ROBOTS"]

#: 本插件注册的机器人名（``play.py --robot`` 的取值）。
PLUGIN_ROBOTS: tuple[str, ...] = ("surrol", "surrol_ecm")