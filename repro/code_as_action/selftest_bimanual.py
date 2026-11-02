"""手工专家策略：验证运动层原语足以完成两类**双臂** PSM 任务。

和 ``selftest_policy.py`` 同一个用途，只是把"单臂 5 维动作"换成"双臂 10 维"：

    给定 ``state(arm=)`` / ``move_to(arm=)`` / ``move_to_both`` /
    ``set_gripper(arm=)`` 这几个原语，一个称职的程序员能不能在 50 步内
    完成 NeedleRegrasp 与 BiPegTransfer？

为什么必须单独写一遍：双臂不是"单臂跑两遍"。SurRoL 的一条动作同时驱动两条
臂，而且

* 两条臂共用一个 ``_contact_constraint`` 和一个 ``_activated`` 下标；
* ``_activate`` 只在 ``_activated < 0`` 时生效 —— 所以交接必须**先让新爪闭紧，
  再让旧爪松开**，反了就必定掉件；
* ``action[base+4] >= 0`` 会被解释成"张开 + 松开"，所以没被点名的那条臂必须
  镜像它当前的夹爪状态。适配层的 ``_mirror_grip`` 就是干这个的。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_bimanual
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_bimanual --task BiPegTransfer --seeds 0-9
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_bimanual --verbose
"""

from __future__ import annotations

import argparse
import json
import math
import time
from typing import Any

from pyrualean._backend import EpisodeFinished

from .surrol_adapter import SurrolBackend, SurrolRobot

TASKS = ("NeedleRegrasp", "BiPegTransfer")


def _target_above(point: list[float] | tuple[float, float, float], dz: float):
    return [float(point[0]), float(point[1]), float(point[2]) + float(dz)]


def expert_needle_regrasp(robo: SurrolRobot, log: dict[str, Any]) -> None:
    """给针换手，然后把针尖送进目标点。

    任务起手就是 psm1 已经握着针的 ``obj_link2`` 那一端；psm2 空手在另一侧。
    官方 waypoint 的交接线是 **y 的中线**：psm1 把针拖到 ``link2.y = +span/2``，
    psm2 在 ``-span/2`` 接住，之后 psm2 把针的 ``link1`` 送到 goal。

    三条实测出来的关键约束（每一条都单独让成功率掉过一大截）：

    1. **速度**。官方 oracle 全程 0.025 世界单位/步（= 0.5 unit）。按单步上限
       0.05 跑，针会在爪里滑脱 —— ``_step_callback`` 发现 6/7 号 link 失去接触
       就 ``_release``，针直接掉到台面上。
    2. **psm2 必须从上往下进场**。横向平插时张开的爪会把针推走 1 cm 左右，
       等爪合拢时针已经不在原位，jaw 一路收到负值（夹空）。先抬到目标上方
       8 mm 再垂直下探，夹空率从 5/10 降到 0/10。
    3. **psm1 要沿 +y 退，不能往上抬**。抬 z 会让工具杆扫过针的另一端，实测
       能把针甩到半米外。官方的退让方向就是 ``(-0.5 unit, +1.0 unit, 0)`` 的相对
       位移，这里照抄。
    """

    s0 = robo.state(0)
    unit = 0.01 * s0.world_scale  # 单步位移上限（SCALING=5 ⇒ 0.05）
    speed = 0.5 * unit  # 官方实测节奏；更快会甩脱
    above = 0.16 * unit  # 进场前的悬停高度（8 mm）：避开张爪横扫
    # 交接俯仰角：官方固定 -30°，psm2 从 -90° 转过来要几步。
    pitch = math.radians(-30.0)

    # 1) psm1 把针拖到交接线。它已经握着针，所以 gripper0 必须是 -1：
    #    SurRoL 没有 hold 动作，传 +1 会把针当场丢掉。
    #    这一步只动 psm1：psm2 的抓取点要等针停稳才能算 —— 针还在飞的时候算，
    #    实测 z 会差 3.6 cm，psm2 一到就是夹空。
    drag = robo.move_to(
        list(s0.grasp_point), -1.0, arm=0, target_pitch=pitch,
        step_clip=speed, max_steps=24,
    )

    # 2) 针已就位，这时候的抓取点才是准的。两段式进场：先到正上方，再下探。
    g1 = list(robo.state(1).grasp_point)
    robo.move_to(
        [g1[0], g1[1], g1[2] + above], 1.0, arm=1, target_pitch=pitch,
        step_clip=speed, max_steps=18,
    )
    approach = robo.move_to(
        g1, 1.0, arm=1, target_pitch=pitch,
        step_clip=0.3 * unit, max_steps=14, tol=1.5e-3,
    )
    log["handoff_in"] = {
        "arm0_reached": drag.reached,
        "arm0_angle": drag.angle_reached,
        "arm1_reached": approach.reached,
        "arm1_angle": approach.angle_reached,
        "grasp1": [round(v, 4) for v in g1],
    }

    # 3) psm2 闭爪接住，再多按 3 步。约束要等 `_step_callback` 下一步才建，
    #    而且 `_activate(1)` 在 psm1 还占着 `_activated` 时是空操作 ——
    #    这 3 步是让 psm2 先把针夹稳，等 psm1 松手后 `_activated` 才轮到它。
    #    `_activate` 的判据是 6、7 两根手指**都**要有接触点，所以 psm2 的抓取点
    #    必须让针居中（见 `_grasp_point` 里 4 mm 的那段注释）。
    grip = robo.set_gripper(True, arm=1, steps=5)
    robo.set_gripper(True, arm=1, steps=3)
    log["arm1_grasp"] = {"jaw": round(grip.jaw_opening_final, 4), "blocked": grip.jaws_blocked}

    # 4) psm1 松手。顺序反过来（先松后闭）会因为 `_activate` 要求
    #    `_activated < 0` 而永远接不上，针直接掉。
    robo.set_gripper(False, arm=0, steps=5)

    # 5) 读交接之后的放置点：`place_point` 补的是"当前握着工件的那个 tip"与
    #    achieved（link1）之间的偏差，交接前读会拿到 psm1 的、偏出去 17 cm。
    st = robo.state(1)
    log["after_handoff"] = {
        "holding1": st.holding,
        "goal_dist": round(st.goal_dist, 5),
    }

    # 6) psm1 沿 -x 退开让位，psm2 把 link1 送到 goal。
    #    退让方向是实测出来的三个候选里唯一稳定的：
    #    * 往上抬（+z）会把工具杆扫过针的另一端，实测能把针甩到半米外；
    #    * 沿 +y 退会顺着针轴拖，针被拽出 psm2 的爪子（jaw 收到负值）；
    #    * 沿 -x 退只是把张开的爪子从针侧面挪开，40/40 seed 都不掉。
    #    途中要重读 place_point：针在交接瞬间会在爪里滑一下，偏移变了还照旧的
    #    目标送就会越送越远。
    s0 = robo.state(0)
    robo.move_to(
        [s0.tip_pos[0] - 0.5 * unit, s0.tip_pos[1], s0.tip_pos[2]],
        1.0, arm=0, step_clip=speed, max_steps=14,
    )
    pair = None
    for _ in range(2):
        st = robo.state(1)
        if st.goal_dist < 0.008:
            break
        pair = robo.move_to(
            list(st.place_point or st.desired_goal), -1.0, arm=1,
            step_clip=speed, max_steps=18,
        )
    log["deliver"] = {
        "arm1_reached": None if pair is None else pair.reached,
        "goal_dist": round(robo.state(1).goal_dist, 5),
    }


def expert_bipeg_transfer(robo: SurrolRobot, log: dict[str, Any]) -> None:
    """把方块从源销钉换到目标销钉。

    源销钉在 psm1 工作区外（psm1 的 tip 最多伸到 y=-0.02，实测），目标销钉在
    psm2 那侧，所以这是一次真正的交接。官方下载的是十一个 waypoint，这里压成
    六段，但**结构照抄**：psm1 先就位，由 psm2 把方块送进它张开的爪子。

    四件事按改进幅度排序，前两件各自都是一次数量级的跳变：

    1. **闭爪前必须把爪子的偏航对到方块的偏航**（``target_yaw=state.object_yaw``）。
       方块是随 seed 随机偏航 ±30° 的长条，不对齐时两指是斜着夹上去的，一搬
       就滑 —— 不传 target_yaw 时整个任务 0/10，传了之后 7/10。官方 wp 里
       ``yaw2 = orn2[2]`` 就是这个意思，适配层的 ``state.object_yaw`` 直接给。
    2. **psm1 先就位，方块送进它爪子里**，而不是 psm1 横过去找方块。psm1 张着
       爪横向接近时会把方块从 psm2 爪里顶出去（实测 3-7 次里丢 1 次，且丢之
       后方块落回台面）。官方的 wp0 让 psm1 在第一步就停在交接点上方。
    3. **psm2 必须从正上方进场**，横向平插会把方块从销钉上推走 5-10 cm。
    4. **psm2 松爪后往上退，不能往下**。往下退时张开的爪子停在方块同一高度，
       psm1 把方块拖走时会蹭到，实测交付点偏 5-30 cm。

    还有两个和省步数有关的细节：psm2 的 z 上限是 3.725（``WORKSPACE_LIMITS2``
    的 0.745*SCALING），退让目标一旦超过它，``move_to`` 会白烧满 ``max_steps``，
    所以要封顶；搬运途中方块会在爪里滑 1-4 cm，最后再用 live 的
    ``grasp_point`` 修正，不能信开局算出来的常量。
    """

    s0 = robo.state(0)
    s1 = robo.state(1)
    unit = 0.01 * s0.world_scale  # 单步位移上限（SCALING=5 ⇒ 0.05）
    free = 1.0 * unit  # 空手移动：手上没东西会滑，可以走满
    carry = 0.7 * unit  # 官方 scale_factor=0.7；搬着方块时不能用满速
    above = 1.6 * unit  # psm2 进场前的悬停高度（8 cm）
    lift = 3.0 * unit  # 官方 0.043*S 是 EEF 空间，换算到 tip 空间只抬 0.149
    z_cap = 3.715  # psm2 工作区上沿（0.745*SCALING=3.725）留 1 cm 余量

    g1 = list(s1.grasp_point)  # psm2 在源销钉上的抓取点
    base0 = list(s1.object_pos)  # 方块 base，就是源销钉的 y
    # psm1 的交接悬停点：方块被搬到中线（base.y=0）之后 link1 该在的地方，
    # 再抬 0.043*S。z 用开局值就够 —— 抬升量是固定的，方块高度可预测。
    l1_0 = list(s0.grasp_point)
    hover0 = [l1_0[0], l1_0[1] - base0[1], l1_0[2] + 0.043 * s0.world_scale]
    yaw0 = s0.object_yaw  # psm1 要抓的 link1 的偏航
    yaw1 = s1.object_yaw  # psm2 要抓的 link2 的偏航

    # 1) 两臂同时出发：psm1 到交接悬停点（顺手把偏航对好 —— 此时离方块远，
    #    转爪子不会蹭到任何东西），psm2 到方块正上方。
    robo.move_to_both(
        hover0, 1.0, [g1[0], g1[1], g1[2] + above], 1.0,
        target_angle0=yaw0, target_angle1=yaw1, step_clip=free, max_steps=16,
    )
    # 2) 垂直下探。横向平插会把方块从销钉上推走。
    robo.move_to(
        g1, 1.0, arm=1, target_yaw=yaw1, step_clip=0.5 * unit, max_steps=8, tol=1.5e-3,
    )
    # 3) 闭爪。`_activate` 要求 6/7 两根手指都有接触，偏航没对好就只有一根。
    grip = robo.set_gripper(True, arm=1, steps=3)
    log["arm1_grasp"] = {"jaw": round(grip.jaw_opening_final, 4), "blocked": grip.jaws_blocked}

    # 4) 抬升 —— 过了 ``goal.z + 0.01*S`` 才会建刚性约束，之前 `holding` 恒为 False。
    robo.move_to(
        [g1[0], g1[1], g1[2] + lift], -1.0, arm=1, target_yaw=yaw1,
        step_clip=carry, max_steps=12,
    )
    st1 = robo.state(1)
    log["arm1_lift"] = {"holding": st1.holding, "obj": st1.object_pos}

    # 5) 搬到中线。方块会在爪里滑，所以按**live link1** 的偏差修一次；
    #    第一次直线搬运已经能带到目标附近，闭环只补最后那 1-4 cm。
    gp = list(robo.state(0).grasp_point)
    tip = robo.state(1).tip_pos
    robo.move_to(
        [tip[0] + hover0[0] - gp[0], tip[1] + hover0[1] - gp[1], tip[2]],
        -1.0, arm=1, target_yaw=yaw1, step_clip=carry, max_steps=20,
    )
    log["carry"] = {"obj_y": round(float(robo.state(1).object_pos[1]), 5)}

    # 6) psm1 横移到方块此刻的位置（在悬停高度上，扫不到方块），再垂直下探。
    gp = list(robo.state(0).grasp_point)
    yaw0 = robo.state(0).object_yaw  # 搬运中方块可能转了，重读
    robo.move_to(
        [gp[0], gp[1], hover0[2]], 1.0, arm=0, target_yaw=yaw0,
        step_clip=free, max_steps=8,
    )
    robo.move_to(
        [gp[0], gp[1], gp[2]], 1.0, arm=0, target_yaw=yaw0,
        step_clip=0.4 * unit, max_steps=8, tol=2e-3,
    )
    log["handoff"] = {
        "grasp0": [round(v, 4) for v in gp],
        "obj_y": round(float(robo.state(0).object_pos[1]), 5),
    }

    # 7) psm1 闭爪，然后 psm2 才松 —— 顺序不能反（`_activate` 只认第一个，
    #    反了 psm1 永远接不上）。
    robo.set_gripper(True, arm=0, steps=3)
    robo.set_gripper(False, arm=1, steps=3)
    st = robo.state(0)
    log["after_handoff"] = {"holding0": st.holding, "goal_dist": round(st.goal_dist, 5)}

    # 8) psm2 往上退开让位。往下退会停在方块同一高度，psm1 拖走时蹭到它。
    tip1 = robo.state(1).tip_pos
    robo.move_to(
        [tip1[0], tip1[1], min(tip1[2] + 1.2 * unit, z_cap)],
        1.0, arm=1, step_clip=carry, max_steps=3,
    )

    # 9) 送到目标销钉上方松手（z 用当前的搬运高度：下放会撞销钉把方块顶掉）。
    #    也和交接一样做一轮闭环：place_point 用的是 live 的 link1 偏移。
    for _ in range(2):
        st = robo.state(0)
        if st.goal_dist < 0.012:
            break
        place = st.place_point or st.desired_goal
        robo.move_to(
            [float(place[0]), float(place[1]), float(st.tip_pos[2])],
            -1.0, arm=0, step_clip=carry, max_steps=10,
        )
    log["deliver"] = {"goal_dist": round(robo.state(0).goal_dist, 5)}

    # 10) 松手，让方块自己落到销钉上。
    robo.set_gripper(False, arm=0, steps=4)


POLICIES = {
    "NeedleRegrasp": expert_needle_regrasp,
    "BiPegTransfer": expert_bipeg_transfer,
}


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回可序列化的结果。"""

    backend = SurrolBackend(task, seed=seed)
    try:
        robo = SurrolRobot(backend)
        started = time.perf_counter()
        log: dict[str, Any] = {"start_step": robo.state(0).step}
        try:
            POLICIES[task](robo, log)
        except EpisodeFinished as exc:  # 成功即终止，是 PyRUA-Lean 的正常语义
            log["finished"] = exc.reason

        final = robo.state(0)
        log.update(
            {
                "task": task,
                "seed": seed,
                "success": final.success,
                "step": final.step,
                "steps_left": final.steps_left,
                "goal_dist": round(final.goal_dist, 5),
                "elapsed_s": round(time.perf_counter() - started, 2),
            }
        )
        return log
    finally:
        backend.close()


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", action="append", choices=TASKS, help="可重复；默认全部")
    parser.add_argument("--seeds", default="0-9", help="如 0-9 或 0,3,7")
    parser.add_argument("--json", action="store_true", help="只输出 JSON")
    parser.add_argument("--verbose", action="store_true", help="打印每个阶段")
    args = parser.parse_args(argv)

    tasks = tuple(args.task) if args.task else TASKS
    seeds = _parse_seeds(args.seeds)
    rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for task in tasks:
        for seed in seeds:
            row = run_cell(task, seed)
            rows.append(row)
            if not args.json:
                print(
                    f"{task:15s} seed={seed:<3d} success={str(row['success']):5s} "
                    f"steps={row['step']:<3d} goal_dist={row['goal_dist']:.4f}"
                )
                if args.verbose:
                    for key in ("handoff_in", "arm1_grasp", "arm1_lift", "handoff",
                                "after_handoff", "deliver", "finished"):
                        if key in row:
                            print(f"    {key}: {row[key]}")

    if not args.json:
        print()
        for task in tasks:
            group = [r for r in rows if r["task"] == task]
            hits = sum(bool(r["success"]) for r in group)
            steps = [r["step"] for r in group]
            print(
                f"{task:15s} {hits}/{len(group)}  "
                f"steps min/med/max={min(steps)}/{sorted(steps)[len(steps) // 2]}/{max(steps)}"
            )
        print(f"total {time.perf_counter() - started:.1f}s")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["success"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())