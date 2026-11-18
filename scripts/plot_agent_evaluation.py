"""Publication figures from audited analysis; marks incomplete coverage explicitly."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

METHODS = ("direct", "react", "cap", "codeact", "pyrua")
LABELS = ("Direct tools", "ReAct", "CaP", "CodeAct", "PyRUA")
EFFORTS = ("low", "medium", "high")
TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer", "NeedleRegrasp",
         "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
COLORS = ("#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00")


def generate(analysis_path, destination):
    raw = Path(analysis_path).read_bytes()
    data = json.loads(raw)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13,
        "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})
    interim = not data["full_matrix_audited"]
    status = (f"INTERIM: {data['audited_episodes']}/{data['planned_episodes']} audited episodes; registered panel coverage incomplete"
              if interim else "100 paired scenes across 10 fixed tasks")
    outputs = []

    def save(fig, name, source_table, note, panel_status=None):
        fig.text(.5, .012, (status if panel_status is None else panel_status) + "\n" + note,
                 ha="center", va="bottom", fontsize=11, color="#555555")
        for ext in ("pdf", "svg", "png"):
            path = destination / f"{name}.{ext}"
            fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
            if ext == "svg":
                path.write_bytes(("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())+"\n").encode("utf-8"))
            outputs.append({"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "source_table": source_table})
        plt.close(fig)

    task_rows = {(r["task"], r["method"], r["effort"]): r for r in data["task_table"] if r["panel"] == "B0"}
    equal_denominators = len(task_rows) == 150 and all(row["attempted"] == 10 for row in task_rows.values())
    columns = [(m, e) for m in METHODS for e in EFFORTS]
    matrix = np.full((len(TASKS), len(columns)), np.nan)
    for i, task in enumerate(TASKS):
        for j, (method, effort) in enumerate(columns):
            if (row := task_rows.get((task, method, effort))) is not None:
                matrix[i, j] = row["success_rate"]
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    cmap = plt.colormaps["Blues"].copy()
    cmap.set_bad("#E4E4E4")
    im = ax.imshow(matrix, vmin=0, vmax=1, cmap=cmap, aspect="auto")
    ax.set_yticks(range(10), TASKS)
    ax.set_xticks(range(15), [e[0].upper() for _, e in columns])
    for j, label in enumerate(LABELS):
        ax.text(3*j+1, -.9, label, ha="center", fontsize=13)
    for i, task in enumerate(TASKS):
        for j, (method, effort) in enumerate(columns):
            row = task_rows.get((task, method, effort))
            text = f"{row['successes']}/{row['attempted']}" if row else "--"
            if equal_denominators:
                text = str(row["successes"])
            ax.text(j, i, text, ha="center", va="center", fontsize=12,
                    color="white" if row and row["success_rate"] > .6 else "#333333")
    for x in (2.5, 5.5, 8.5, 11.5):
        ax.axvline(x, color="white", lw=2)
    fig.colorbar(im, ax=ax, fraction=.025, pad=.025, label="Confirmed success / attempted")
    ax.set_xlabel("Requested reasoning effort: L = low, M = medium, H = high")
    fig.subplots_adjust(left=.17, right=.95, top=.87, bottom=.19)
    save(fig, "task_success", "task_success.csv", "Each cell shows completions out of 10 scenes." if equal_denominators else
         "Cell labels are successes/attempts; gray cells are unobserved, not failures.")

    groups = {(g["method"], g["effort"]): g for g in data["groups"] if g["panel"] == "B0"}
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 5.4))
    buckets = ("uncached_input_tokens", "cached_input_tokens", "output_tokens")
    titles = ("Uncached input", "Cached input", "Output")
    effort_colors = ("#56B4E9", "#0072B2", "#003F5C")
    for ax, bucket, title in zip(axes, buckets, titles):
        for e, effort in enumerate(EFFORTS):
            values = []
            for method in METHODS:
                g = groups[method, effort]
                if bucket == "uncached_input_tokens":
                    total = g["uncached_input_tokens"]
                else:
                    u = g["usage"][bucket]
                    total = u["known_sum"] if u["unknown_records"] == 0 else None
                values.append(total/g["attempted"] if total is not None and g["attempted"] else np.nan)
            positions = np.arange(5) + (e-1)*.25
            ax.bar(positions, values, width=.23, color=effort_colors[e], label=effort)
            for x, value in zip(positions, values):
                if not np.isfinite(value):
                    ax.text(x, 0, "?", ha="center", va="bottom", color="#777777")
        ax.set_xticks(range(5), LABELS, rotation=35, ha="right")
        ax.set_title(title, fontsize=14)
        ax.set_ylabel("Tokens per attempt")
        ax.grid(axis="y", alpha=.2)
    axes[0].legend(frameon=False, fontsize=11)
    fig.subplots_adjust(left=.08, right=.98, wspace=.45, top=.88, bottom=.32)
    save(fig, "usage_buckets", "configuration_summary.csv", "All attempts included; ? = missing or incomplete usage. Token buckets are not a dollar price.")

    # Joint success/resource view; the three usage classes remain separate.
    fig, axes = plt.subplots(1, 3, figsize=(11, 5.9), sharey=True)
    effort_markers = ("o", "s", "^")
    lower_limits = []
    for ax, bucket, title in zip(axes, buckets, titles):
        unknown = 0
        for method, color in zip(METHODS, COLORS):
            for effort, marker in zip(EFFORTS, effort_markers):
                group = groups[method, effort]
                if not group["attempted"]:
                    continue
                if bucket == "uncached_input_tokens":
                    total = group["uncached_input_tokens"]
                else:
                    usage = group["usage"][bucket]
                    total = usage["known_sum"] if usage["unknown_records"] == 0 else None
                if total is None:
                    unknown += 1
                    continue
                x = total / group["attempted"]
                y = 100 * group["success_rate"]
                lo, hi = [100 * value for value in group["wilson95_descriptive"]]
                lower_limits.append(lo)
                ax.errorbar(x, y, yerr=[[max(0, y-lo)], [max(0, hi-y)]],
                    fmt=marker, color=color, markersize=5, capsize=2,
                    elinewidth=.8, alpha=.85)
        ax.set_title(title, fontsize=14)
        ax.set_xlabel("Tokens per attempt")
        ax.ticklabel_format(axis="x", style="sci", scilimits=(0, 0))
        ax.grid(alpha=.2)
        if unknown:
            noun = "configuration" if unknown == 1 else "configurations"
            ax.text(.02, .02, f"{unknown} {noun}: usage unknown",
                    transform=ax.transAxes, fontsize=10, color="#555555")
    axes[0].set_ylabel("Completion (%)")
    axes[0].set_ylim(max(0, min(lower_limits)-2) if lower_limits else 0, 102)
    fig.legend(handles=[Line2D([0], [0], color=c, marker="o", linestyle="none", label=l)
                        for c, l in zip(COLORS, LABELS)],
               loc="upper center", bbox_to_anchor=(.5, 1.02), ncol=5, frameon=False)
    fig.legend(handles=[Line2D([0], [0], color="#555555", marker=m, linestyle="none", label=e)
                        for e, m in zip(EFFORTS, effort_markers)],
               loc="upper center", bbox_to_anchor=(.5, .95), ncol=3, frameon=False)

    fig.subplots_adjust(left=.09, right=.98, wspace=.18, top=.78, bottom=.23)
    save(fig, "success_resources", "analysis.json:groups",
         "All-attempt completion and usage; intervals: descriptive Wilson 95%. Unknown usage is not zero-filled.")

    fig, axes = plt.subplots(1, 3, figsize=(11, 4.8), sharey=True)
    for ax, effort in zip(axes, EFFORTS):
        for method, label, color in zip(METHODS, LABELS, COLORS):
            points = [p for p in data["completion_curves"] if p["panel"] == "B0" and p["method"] == method and p["effort"] == effort and p["fraction"] is not None]
            if points:
                ax.step([p["seconds"] for p in points], [p["fraction"] for p in points], where="post", color=color, label=label, lw=1.6)
        ax.set_title(effort.capitalize())
        ax.set_xscale("symlog", linthresh=30)
        ax.set_xlim(0, 900)
        ax.set_ylim(0, 1.04)
        ax.set_xticks((0, 15, 30, 100, 900), ("0", "15", "30", "100", "900"))
        ax.set_xlabel("Elapsed time (s)")
        ax.grid(alpha=.2)
    axes[0].set_ylabel("Fraction of attempts completed")
    fig.legend(handles=[Line2D([0], [0], color=c, label=l) for c, l in zip(COLORS, LABELS)],
               loc="upper center", bbox_to_anchor=(.5, .98), ncol=5, frameon=False)
    fig.subplots_adjust(left=.07, right=.98, wspace=.2, top=.78, bottom=.24)
    save(fig, "completion_time", "completion_curves.csv", "Time axis: linear to 30 s, logarithmic thereafter. Failed attempts never acquire a completion time.")

    if not interim:
        comparisons = data["paired_comparisons"]
        fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.9), sharey=True)
        for ax, panel, title in zip(axes, ("B1", "B2"), ("Equivalent wording", "Execution attenuation")):
            for i, (method, color) in enumerate(zip(METHODS, COLORS)):
                row = next(r for r in comparisons if r["family"] == "robustness" and r["left"] == [panel, method, "high"])
                estimate = row["success_difference"]
                value = 100*estimate["mean_difference"]
                lo, hi = [100*x for x in estimate["ci95"]]
                ax.hlines(i, lo, hi, color=color, lw=1.5)
                ax.vlines([lo, hi], i-.07, i+.07, color=color, lw=1.5)
                ax.plot(value, i, "o", color=color)
            ax.axvline(0, color="#888888", ls="--", lw=1)
            ax.set_yticks(range(5), LABELS)
            ax.set_title(title)
            ax.set_xlabel("Completion change vs. B0-high\n(percentage points)")
            ax.grid(axis="x", alpha=.2)
        axes[0].invert_yaxis()
        fig.subplots_adjust(left=.12, right=.98, wspace=.2, top=.86, bottom=.31)
        save(fig, "robustness", "analysis.json:paired_comparisons", "Paired task-stratified bootstrap 95% intervals; zero-width intervals do not establish equivalence.")

        patterns = [f"{i:03b}" for i in range(8)]
        fig, ax = plt.subplots(figsize=(8.6, 5.1))
        for j, method in enumerate(METHODS):
            group = next(g for g in data["generation_stability"]["groups"] if g["method"] == method)
            bottom = 0
            for i, pattern in enumerate(patterns):
                count = group["patterns"].get(pattern, 0)
                ax.bar(j, count, bottom=bottom, color=plt.colormaps["viridis"](i/7), label=pattern if j == 0 else None)
                bottom += count
            unresolved = sum(n for p, n in group["patterns"].items() if p not in patterns)
            if unresolved:
                ax.bar(j, unresolved, bottom=bottom, color="#DDDDDD", hatch="///")
        ax.set_xticks(range(5), LABELS)
        ax.set_ylabel("Scene count")
        ax.set_ylim(0, 21)
        ax.legend(title="Three fresh-generation outcomes", ncol=4, fontsize=11, loc="lower center", bbox_to_anchor=(.5, 1.01), frameon=False)
        fig.subplots_adjust(left=.1, right=.98, top=.72, bottom=.22)
        save(fig, "generation_stability", "generation_triplets.csv", "1 = success, 0 = failure; hatched = unknown. Scene triplets are kept together.",
             panel_status="20 preselected scenes across 10 fixed tasks; three generations per scene and method")

    metadata = {"analysis_sha256": hashlib.sha256(raw).hexdigest(), "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "full_matrix_audited": data["full_matrix_audited"], "audited_episodes": data["audited_episodes"],
                "matplotlib_version": matplotlib.__version__, "numpy_version": np.__version__, "outputs": outputs}
    (destination / "figures.json").write_bytes((json.dumps(metadata, indent=2)+"\n").encode("utf-8"))
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = generate(args.analysis, args.out)
    print(json.dumps({"files": len(result["outputs"]), "full_matrix_audited": result["full_matrix_audited"]}))
