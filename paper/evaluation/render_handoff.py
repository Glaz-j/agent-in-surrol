"""Render the introduction figure from the archived BiPegTransfer action sequence."""
from pathlib import Path
import hashlib
import json
import sys
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pybullet as pb

PAPER = Path(__file__).resolve().parent
REPO = PAPER.parents[1]
sys.path.insert(0, str(REPO))
from repro.code_as_action.surrol_adapter import SurrolBackend

STEPS = (17, 29, 39)
LABELS = ("Donor lifts the block", "Receiver holds the block", "Block reaches the goal")


def replay():
    results = REPO / "results"
    profile = json.loads((results / "agent-evaluation-task-requests-v1-20261118/profile.json").read_bytes())
    batch = profile["batch"]
    name = batch["batch_id"]
    archive = results / "agent-evaluation-formal-v1-20261117/batches" / name / "evidence.tar.gz"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != batch["archive_sha256"]:
        raise ValueError("Replay archive differs from the published profile")
    episode = f"{name}/{profile['traces']['pyrua']['case']}/episode/"
    with tarfile.open(archive) as source:
        actions = json.load(source.extractfile(episode + "actions.json"))
        trace = json.load(source.extractfile(episode + "public_trace.json"))
    states = {row["after"][0]["step"]: row["after"] for row in trace}
    holders = [tuple(arm["holding"] for arm in states[step]) for step in STEPS]
    if holders != [(False, True), (True, False), (False, False)] or not states[39][0]["success"]:
        raise ValueError("Selected frames do not match the archived grasp and success events")
    tips = np.array([actions[0]["tip_before"]] + [row["tip_after"] for row in actions])
    scale = 1000 / states[0][0]["world_scale"]
    heights = (tips[:, :, 2] - states[0][0]["object_pos"][2]) * scale
    robot = SurrolBackend("BiPegTransfer", seed=profile["selected_seed"])
    frames = []
    try:
        view = pb.computeViewMatrixFromYawPitchRoll([2.66, .056, 3.565], .72, 77, -35, 0, 2)
        projection = pb.computeProjectionMatrixFOV(46, 1080 / 780, .01, 8)
        for step, expected in enumerate(tips):
            actual = [robot._tip_pos(arm) for arm in range(2)]
            np.testing.assert_allclose(actual, expected, atol=1e-4, rtol=0)
            if step in states:
                np.testing.assert_allclose(robot._obs["achieved_goal"], states[step][0]["achieved_goal"],
                                           atol=9e-5, rtol=0)
            if step in STEPS:
                pixels = pb.getCameraImage(1080, 780, view, projection, shadow=1,
                                           lightDirection=[1.5, -2, 3],
                                           renderer=pb.ER_BULLET_HARDWARE_OPENGL)[2]
                frames.append(np.asarray(pixels, dtype=np.uint8).reshape(780, 1080, 4)[:, :, :3].copy())
            if step < len(actions):
                robot._step(np.array(actions[step]["applied"]))
        if not robot._success or robot._steps != STEPS[-1]:
            raise ValueError("Replay endpoint differs from the recorded endpoint")
    finally:
        robot.close()
    return frames, heights


def plot(frames, heights):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.2, 3.8), layout="constrained")
    grid = fig.add_gridspec(2, 3, height_ratios=[1.48, 1])
    for column, (step, label, frame) in enumerate(zip(STEPS, LABELS, frames)):
        ax = fig.add_subplot(grid[0, column])
        ax.imshow(frame)
        ax.set_title(f"{label}\nStep {step}", loc="left", fontsize=9.5)
        ax.set_axis_off()
    ax = fig.add_subplot(grid[1, :])
    donor, receiver = "#247485", "#96512d"
    ax.axvspan(19, 29, color="#e5eeeb", zorder=0)
    ax.plot(heights[:, 1], color=donor, lw=1.8, label="Donor")
    ax.plot(heights[:, 0], color=receiver, ls="--", lw=1.8, label="Receiver")
    for step in STEPS:
        ax.axvline(step, color="#9ca9a8", ls=":", lw=.8, zorder=1)
        ax.scatter(step, heights[step, 1], color=donor, s=16, zorder=4)
        ax.scatter(step, heights[step, 0], facecolor="white", edgecolor=receiver, s=18, zorder=4)
    ax.set(xlim=(-.5, 39.6), ylim=(-3, 53), yticks=[0, 20, 40],
           xticks=[0, 5, 10, 15, 20, 25, 30, 35, 39],
           ylabel="Tip height (mm)", xlabel="Simulator step")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#9ca9a8")
    ax.tick_params(length=2.5, colors="#364750")
    ax.grid(axis="y", lw=.6, color="#d9e1e1")
    ax.text(24, 47.5, "PyRUA turn 5", ha="center", color="#375a57")
    ax.legend(loc="upper left", ncols=2, frameon=False, fontsize=8.5, handlelength=2)
    output = PAPER / "artwork/handoff.pdf"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=300, metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    plot(*replay())
