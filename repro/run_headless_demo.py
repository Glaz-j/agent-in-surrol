"""SurRoL 无头（CPU-only）运行/基准脚本。

不修改官方仓库任何文件，所有兼容性处理都在本脚本内以 monkey-patch 完成：

1. EGL：官方 `SurRoLEnv.__init__` 在非 human 模式会无条件 `p.loadPlugin("eglRenderer")`。
   本机没有 EGL/GPU 时该调用会让 PyBullet 进程直接退出（C++ 层 exit），Python 无法捕获。
   因此检测不到 libEGL 时把 `p.loadPlugin` 替换为返回 -1 的空实现。
2. NumPy：官方 ECM 任务使用了 `np.float`（NumPy>=1.24 已删除），这里补一个别名。
3. Gym：官方代码是旧版 4 元组 Gym API，`gym.make()` 在 gym>=0.26 会被 TimeLimit/PassiveEnvChecker
   包装而报错；这里直接实例化任务类，绕开 wrapper。

用法：
    python repro/run_headless_demo.py --task NeedlePick --oracle --steps 100
    python repro/run_headless_demo.py --all
    python repro/run_headless_demo.py --task NeedlePick --oracle --render out/frame.png
"""

from __future__ import annotations

import argparse
import ctypes.util
import json
import os
import sys
import time
import traceback

import numpy as np


# --------------------------------------------------------------------------- #
# 兼容层
# --------------------------------------------------------------------------- #
def patch_for_headless() -> dict:
    """让官方代码可以在无 GPU / 无显示器 / 新版依赖下运行。"""
    info = {"egl_disabled": False, "np_float_patched": False}

    import pybullet as p

    if ctypes.util.find_library("EGL") is None and os.environ.get("SURROL_FORCE_EGL") != "1":
        # 关键：必须在 import surrol 之前完成替换
        p.loadPlugin = lambda *args, **kwargs: -1  # type: ignore[assignment]
        info["egl_disabled"] = True

    if not hasattr(np, "float"):
        np.float = float  # type: ignore[attr-defined]
        info["np_float_patched"] = True

    return info


# 任务注册表：与 surrol/gym/__init__.py 一致
TASKS = {
    "NeedleReach": "surrol.tasks.needle_reach:NeedleReach",
    "GauzeRetrieve": "surrol.tasks.gauze_retrieve:GauzeRetrieve",
    "NeedlePick": "surrol.tasks.needle_pick:NeedlePick",
    "PegTransfer": "surrol.tasks.peg_transfer:PegTransfer",
    "NeedleRegrasp": "surrol.tasks.needle_regrasp_bimanual:NeedleRegrasp",
    "BiPegTransfer": "surrol.tasks.peg_transfer_bimanual:BiPegTransfer",
    "ECMReach": "surrol.tasks.ecm_reach:ECMReach",
    "MisOrient": "surrol.tasks.ecm_misorient:MisOrient",
    "StaticTrack": "surrol.tasks.ecm_static_track:StaticTrack",
    "ActiveTrack": "surrol.tasks.ecm_active_track:ActiveTrack",
}


def load_task_class(spec: str):
    module_name, cls_name = spec.split(":")
    module = __import__(module_name, fromlist=[cls_name])
    return getattr(module, cls_name)


def describe_obs(obs) -> dict:
    """兼容 dict（GoalEnv）与 ndarray（ECM 任务）两种观测。"""
    if isinstance(obs, dict):
        return {k: list(np.asarray(v).shape) for k, v in obs.items()}
    return {"shape": list(np.asarray(obs).shape)}


def obs_vector(obs) -> np.ndarray:
    """用于统计的扁平观测向量。"""
    if isinstance(obs, dict):
        return np.concatenate([np.asarray(v).ravel() for v in obs.values()])
    return np.asarray(obs).ravel()# --------------------------------------------------------------------------- #
# 单个任务运行
# --------------------------------------------------------------------------- #
def run_task(
    name: str,
    steps: int,
    use_oracle: bool,
    render_path: str | None,
    seed: int,
) -> dict:
    import surrol.gym  # noqa: F401  # 触发环境注册 / 包初始化

    cls = load_task_class(TASKS[name])
    result: dict = {"task": name, "ok": False}

    t0 = time.time()
    env = cls(render_mode=None)  # None -> p.DIRECT 无头模式
    result["create_s"] = round(time.time() - t0, 3)

    try:
        np.random.seed(seed)
        obs = env.reset()
        result["obs_shapes"] = describe_obs(obs)
        result["action_dim"] = int(env.action_space.shape[0])

        rewards: list[float] = []
        successes: list[bool] = []
        t1 = time.time()
        for _ in range(steps):
            if use_oracle:
                action = env.get_oracle_action(obs)
            else:
                action = env.action_space.sample()
            obs, reward, done, info = env.step(action)
            rewards.append(float(reward))
            successes.append(bool(info.get("is_success", False)))
            if done:
                break
        elapsed = time.time() - t1
        result["steps_run"] = len(rewards)
        result["step_ms"] = round(1000 * elapsed / max(len(rewards), 1), 2)
        result["fps"] = round(len(rewards) / max(elapsed, 1e-9), 1)
        result["first_success_step"] = (
            int(np.argmax(successes)) if any(successes) else None
        )
        result["final_success"] = bool(successes[-1]) if successes else False
        result["reward_last"] = round(rewards[-1], 4) if rewards else None
        result["reward_mean"] = round(float(np.mean(rewards)), 4) if rewards else None
        result["obs_finite"] = bool(np.all(np.isfinite(obs_vector(obs))))

        if render_path:
            frame = env.render(mode="rgb_array")
            if isinstance(frame, tuple):
                frame = frame[0]
            os.makedirs(os.path.dirname(os.path.abspath(render_path)), exist_ok=True)
            try:
                import imageio.v2 as imageio

                imageio.imwrite(render_path, frame)
            except Exception:  # 退化为 PIL
                from PIL import Image

                Image.fromarray(frame).save(render_path)
            result["render_shape"] = list(np.asarray(frame).shape)
            result["render_std"] = round(float(np.asarray(frame, dtype=np.float64).std()), 2)
            result["render_path"] = render_path

        result["ok"] = True
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()
    finally:
        try:
            env.close()
        except Exception:  # noqa: BLE001
            pass

    return result


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="NeedlePick", choices=sorted(TASKS))
    parser.add_argument("--all", action="store_true", help="依次测试全部 10 个任务")
    parser.add_argument("--steps", type=int, default=50)
    parser.add_argument("--oracle", action="store_true", help="使用官方脚本专家策略")
    parser.add_argument("--render", default=None, help="保存一帧 RGB 图像到该路径")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    patch_info = patch_for_headless()
    print(f"[env] python={sys.version.split()[0]} np={np.__version__}", flush=True)
    print(f"[headless] {patch_info}", flush=True)

    names = list(TASKS) if args.all else [args.task]
    results = []
    for name in names:
        print(f"\n=== {name} ===", flush=True)
        r = run_task(
            name=name,
            steps=args.steps,
            use_oracle=args.oracle,
            render_path=args.render if (not args.all and name == args.task) else None,
            seed=args.seed,
        )
        results.append(r)
        if r["ok"]:
            print(
                f"[ok] steps={r['steps_run']} step={r['step_ms']}ms fps={r['fps']} "
                f"success={r['final_success']} first_success={r['first_success_step']}",
                flush=True,
            )
        else:
            print(f"[FAIL] {r.get('error')}", flush=True)

    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w") as f:
            json.dump(
                {"patch": patch_info, "results": results},
                f,
                indent=2,
                ensure_ascii=False,
            )
        print(f"\n[json] -> {args.json_out}")

    n_ok = sum(1 for r in results if r["ok"])
    print(f"\n===== {n_ok}/{len(results)} tasks OK =====")
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())