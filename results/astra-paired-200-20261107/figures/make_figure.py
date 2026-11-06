#!/usr/bin/env python3
"""Reproduce static figures from audited artifacts; never imports an executor.

Requires existing matplotlib. No network, simulator, model, or package install.
Default raw files are the published runs/ tree. --suite may point to an immutable
archive extraction: selected raw hashes must match the published audit either way.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator


TASKS = ["NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer",
         "NeedleRegrasp", "BiPegTransfer", "ECMReach", "MisOrient",
         "StaticTrack", "ActiveTrack"]
INTERFACES = ("cells", "primitive_tools")
METRICS = ("input_tokens", "output_tokens", "total_tokens")
TOKEN_FIELDS = (*METRICS, "cached_input_tokens", "reasoning_output_tokens")
MARKERS = ["o", "s", "^", "v", "D", "P", "X", "<", ">", "h"]
COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7",
          "#332288", "#44AA99", "#882255", "#999933", "#555555"]
BOUNDARIES = [
    "100 development-exposed scenarios (10 tasks x 10 seeds); expert-knowledge prompts; same primitives.",
    "Provider-reported tokens: input includes cached input; reasoning is a subset of output, never added again.",
    "Fixed cells-then-tools order; no billing, held-out generalization, or algorithmic novelty claim.",
    "ActiveTrack means 500-step survival; it is not goal success or a tracking-quality score.",
]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def quantile(values, p):
    """Linear interpolation on the sorted sample, index (n - 1) * p."""
    values = sorted(values)
    j = (len(values) - 1) * p
    lo, hi = math.floor(j), math.ceil(j)
    return values[lo] + (values[hi] - values[lo]) * (j - lo)


def distribution(values):
    return {"n": len(values), "sum": sum(values), "min": min(values),
            "q25": quantile(values, .25), "median": statistics.median(values),
            "q75": quantile(values, .75), "max": max(values),
            "mean": statistics.mean(values)}


def load_verified(report_path, suite, archive_verification):
    report = read(report_path)
    require(report["complete_valid"] and not report["fake"], "Complete real audit required")
    require((report["planned_episodes"], report["valid_episodes"], report["verified_pairs"])
            == (200, 200, 100), "Unexpected denominator")
    require(len(report["pairs"]) == 100
            and {(p["task"], p["seed"]) for p in report["pairs"] if p["verified"]}
            == {(t, s) for t in TASKS for s in range(10)}, "Invalid verified pair list")
    manifest = read(suite / "manifest.json")
    require(digest(manifest["identity"]) == manifest["identity_sha256"]
            == report["manifest_sha256"], "Manifest mismatch")
    provenance = {}
    rows = {}
    for row in report["episodes"]:
        key = row["task"], row["seed"], row["interface"]
        require(key not in rows and row["valid"], f"Duplicate/invalid {key}")
        folder = suite / row["cell_id"]
        for rel in ("result.json", "runtime/accounting.json", "runtime/responses.jsonl"):
            actual = file_sha(folder / rel)
            require(actual == row["evidence_sha256"][rel], f"Evidence changed: {key} {rel}")
            provenance[f"{row['cell_id']}/{rel}"] = actual
        result = read(folder / "result.json")
        accounting = read(folder / "runtime/accounting.json")
        responses = [json.loads(line) for line in
                     (folder / "runtime/responses.jsonl").read_text(encoding="utf-8").splitlines()
                     if line.strip()]
        require((result["task"], result["seed"], result["interface"]) == key, "Wrong raw identity")
        require(result["fake"] is False and result["model"] == "gpt-6-astra"
                and result["generation"]["options"]["extra_body"]["reasoning_effort"] == "high",
                "Unexpected model or reasoning configuration")
        require(result["environment_success"] is row["success"], "Backend verdict mismatch")
        require(result["status"] == row["status"], "Terminal status mismatch")
        totals = dict.fromkeys(TOKEN_FIELDS, 0)
        for response in responses:
            require(response["valid_reply"] and response["status_code"] == 200
                    and response["response_model"] == "gpt-6-astra", "Unexpected reply")
            usage = response["usage"]
            mapped = {"input_tokens": usage["prompt_tokens"],
                      "output_tokens": usage["completion_tokens"],
                      "total_tokens": usage["total_tokens"],
                      "cached_input_tokens": usage["prompt_tokens_details"]["cached_tokens"],
                      "reasoning_output_tokens": usage["completion_tokens_details"]["reasoning_tokens"]}
            require(mapped["total_tokens"] == mapped["input_tokens"] + mapped["output_tokens"],
                    "Total is not input plus output")
            require(0 <= mapped["cached_input_tokens"] <= mapped["input_tokens"]
                    and 0 <= mapped["reasoning_output_tokens"] <= mapped["output_tokens"],
                    "Invalid token subset")
            for k in TOKEN_FIELDS:
                require(type(mapped[k]) is int and mapped[k] >= 0, "Unknown/invalid usage")
                totals[k] += mapped[k]
        require(totals == row["tokens"], f"Raw response sum differs from report: {key}")
        require(all(totals[k] == accounting[k] == result["generation"][k] for k in TOKEN_FIELDS),
                "Accounting/generation token mismatch")
        require(len(responses) == row["counts"]["successful_model_replies"], "Reply count mismatch")
        require(all(result[k] == row["pair_evidence"][k] for k in row["pair_evidence"]),
                "Raw pair fingerprint mismatch")
        rows[key] = row
    require(set(rows) == {(t, s, i) for t in TASKS for s in range(10) for i in INTERFACES},
            "Unexpected or incomplete task/seed/interface grid")
    pairs = []
    for task in TASKS:
        for seed in range(10):
            c, p = [rows[task, seed, i] for i in INTERFACES]
            require(c["pair_evidence"] == p["pair_evidence"], "Pair fingerprint mismatch")
            pairs.append({"task": task, "seed": seed,
                          "cells": {"success": c["success"], **c["tokens"]},
                          "primitive_tools": {"success": p["success"], **p["tokens"]}})
    summary = {}
    task_stats = {}
    for interface in INTERFACES:
        summary[interface] = {k: distribution([p[interface][k] for p in pairs]) for k in METRICS}
        summary[interface]["cached_input_tokens"] = sum(p[interface]["cached_input_tokens"] for p in pairs)
        summary[interface]["reasoning_output_tokens"] = sum(p[interface]["reasoning_output_tokens"] for p in pairs)
        for k in TOKEN_FIELDS:
            total = sum(p[interface][k] for p in pairs)
            require(total == report["interfaces"][interface]["tokens"][k], "Interface aggregate mismatch")
        for task in TASKS:
            tp = [p for p in pairs if p["task"] == task]
            stat = {"successes": sum(p[interface]["success"] for p in tp), "planned": 10,
                    "metric": "500_step_survival" if task == "ActiveTrack" else "backend_goal_success",
                    "tokens": {k: sum(p[interface][k] for p in tp) for k in TOKEN_FIELDS}}
            require(stat["successes"] == report["interfaces"][interface]["tasks"][task]["successes"],
                    "Task verdict count mismatch")
            task_stats.setdefault(task, {})[interface] = stat
    paired_stats = {}
    for k in METRICS:
        ratios = [p["cells"][k] / p["primitive_tools"][k] for p in pairs]
        paired_stats[k] = {"cells_over_tools_ratio": distribution(ratios),
                           "cells_lower": sum(p["cells"][k] < p["primitive_tools"][k] for p in pairs),
                           "equal": sum(p["cells"][k] == p["primitive_tools"][k] for p in pairs),
                           "cells_higher": sum(p["cells"][k] > p["primitive_tools"][k] for p in pairs),
                           "ratio_of_sums": summary["cells"][k]["sum"] / summary["primitive_tools"][k]["sum"]}
    agreement = {"both_success": 0, "cells_only": 0, "tools_only": 0, "both_failure": 0}
    for p in pairs:
        agreement[{(True, True): "both_success", (True, False): "cells_only",
                   (False, True): "tools_only", (False, False): "both_failure"}
                  [p["cells"]["success"], p["primitive_tools"]["success"]]] += 1
    archive = read(archive_verification)
    require(archive["complete_valid"] and archive["archived_report_exactly_equal"], "Archive audit incomplete")
    for i in INTERFACES:
        require(archive["interfaces"][i]["tokens"] == report["interfaces"][i]["tokens"], "Archive totals differ")
    return {"schema": "paired-figure-numbers-v1", "manifest_sha256": report["manifest_sha256"],
            "report_sha256": file_sha(report_path), "raw_evidence_commit": archive["commit"],
            "published_archive_sha256": archive["archive_sha256"],
            "archive_verification_sha256": file_sha(archive_verification),
            "selected_raw_files_rehashed": len(provenance),
            "selected_raw_hash_manifest_sha256": digest(provenance),
            "recheck_scope": "600 result/accounting/response files, usage sums, backend verdicts and paired fingerprints; existing full independent audit supplies the remaining protocol checks",
            "model_identity": "gpt-6-astra is the returned provider field; engine identity is not independently established",
            "quantiles": "Linear interpolation at sorted sample index (n-1)*p",
            "boundaries": BOUNDARIES, "planned_pairs": 100, "planned_episodes": 200,
            "summary": summary, "tasks": task_stats, "paired_distributions": paired_stats,
            "outcome_agreement": agreement, "pairs": pairs}


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.titlesize": 11, "axes.labelsize": 10,
                         "svg.fonttype": "none", "svg.hashsalt": "paired-200-v1",
                         "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.facecolor": "white"})


def scatter(ax, data, metric, tick_values):
    all_values = [p[i][metric] for p in data["pairs"] for i in INTERFACES]
    lo, hi = min(all_values) * .85, max(all_values) * 1.2
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_aspect("equal", adjustable="box")
    ax.plot([lo, hi], [lo, hi], ls="--", color="#808080", lw=1.0, zorder=1)
    for task, color, marker in zip(TASKS, COLORS, MARKERS):
        rows = [p for p in data["pairs"] if p["task"] == task]
        ax.scatter([p["primitive_tools"][metric] for p in rows],
                   [p["cells"][metric] for p in rows], c=color, marker=marker,
                   s=33, alpha=.75, edgecolors="white", linewidths=.45, zorder=3)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(FixedLocator(tick_values))
        axis.set_minor_locator(NullLocator())
        axis.set_major_formatter(FuncFormatter(lambda v, pos: f"{v/1000:g}k" if v >= 1000 else f"{v:g}"))
    ax.grid(which="major", color="#E8E8E8", lw=.6, zorder=0)
    ax.set_xlabel("primitive_tools tokens / episode")
    ax.set_ylabel("cells tokens / episode")
    ax.tick_params(labelsize=9)
    return lo, hi


def save(fig, out, name):
    fig.savefig(out / (name + ".svg"), metadata={"Date": None})
    fig.savefig(out / (name + ".png"), dpi=300, metadata={"Software": "matplotlib"})
    plt.close(fig)


def main_figure(data, out):
    fig = plt.figure(figsize=(10.5, 6.4))
    table = fig.add_axes([.035, .26, .425, .59]); table.axis("off")
    table.set_xlim(0, 1); table.set_ylim(0, 13.4)
    table.set_title("A  Backend outcomes", loc="left", pad=12, fontsize=12, weight="bold")
    table.text(.66, 12.0, "cells", ha="center", weight="bold")
    table.text(.90, 12.0, "tools", ha="center", weight="bold")
    table.text(.055, 12.0, "Goal task", weight="bold")
    table.hlines(11.65, 0, 1, color="#555555", lw=.8)
    for j, task in enumerate(TASKS[:-1]):
        y = 11.0 - j * .86
        table.scatter(.017, y + .05, color=COLORS[j], marker=MARKERS[j], s=30)
        table.text(.055, y, task, va="center")
        for interface, x in zip(INTERFACES, [.66, .90]):
            v = data["tasks"][task][interface]
            table.text(x, y, f"{v['successes']}/{v['planned']}", ha="center", va="center")
    table.hlines(3.55, 0, 1, color="#BBBBBB", lw=.7)
    table.text(.055, 2.95, "Goal-task total", va="center", weight="bold")
    for i, x in zip(INTERFACES, [.66, .90]):
        n = sum(data["tasks"][t][i]["successes"] for t in TASKS[:-1])
        table.text(x, 2.95, f"{n}/90", ha="center", va="center", weight="bold")
    table.hlines(2.35, 0, 1, color="#555555", lw=.8)
    table.scatter(.017, 1.60, color=COLORS[-1], marker=MARKERS[-1], s=30)
    table.text(.055, 1.60, "ActiveTrack survival", va="center")
    for i, x in zip(INTERFACES, [.66, .90]):
        table.text(x, 1.60, f"{data['tasks']['ActiveTrack'][i]['successes']}/10", ha="center", va="center")
    table.text(.055, .70, "500 steps; separate from goal success", fontsize=8.8, color="#555555")
    ax = fig.add_axes([.565, .26, .385, .59])
    scatter(ax, data, "total_tokens", [20000, 50000, 100000, 200000])
    ax.set_title("B  Paired total tokens", loc="left", pad=12, weight="bold", fontsize=12)
    ax.text(.035, .97, "100 matched pairs; log scales; no jitter\nPoints below dashed line: fewer cells tokens",
            transform=ax.transAxes, va="top", fontsize=8.7,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": .93, "pad": 3})
    c, p = [data["summary"][i]["total_tokens"]["sum"] for i in INTERFACES]
    ax.text(.97, .035, f"Total: cells {c/1e6:.3f}M | tools {p/1e6:.3f}M\nCells/tools = {c/p:.3f}",
            transform=ax.transAxes, ha="right", fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": .93, "pad": 3})
    fig.suptitle("Paired SurRoL interface comparison", fontsize=16, weight="bold", y=.96)
    fig.text(.5, .905, "Astra (high)  |  200 episodes  |  Same task and seed paired across interfaces",
             ha="center", fontsize=10, color="#444444")
    fig.text(.035, .15, BOUNDARIES[0], fontsize=8.9)
    fig.text(.035, .115, BOUNDARIES[1], fontsize=8.9)
    fig.text(.035, .080, BOUNDARIES[2], fontsize=8.9)
    fig.text(.035, .045, "Task symbols match the scatter. ActiveTrack survival does not measure tracking quality.", fontsize=8.9)
    save(fig, out, "paired_outcomes_tokens")


def supplement(data, out):
    fig, axes = plt.subplots(1, 3, figsize=(11.7, 5.6))
    fig.subplots_adjust(left=.06, right=.99, bottom=.32, top=.82, wspace=.30)
    for n, (ax, metric, ticks) in enumerate(zip(axes, METRICS,
                  [[20000, 50000, 100000, 200000], [100, 200, 500, 1000], [20000, 50000, 100000, 200000]])):
        scatter(ax, data, metric, ticks)
        name = metric.replace("_tokens", "").capitalize()
        ax.set_title(f"{'ABC'[n]}  {name} tokens", loc="left", weight="bold")
        ratio = data["paired_distributions"][metric]["ratio_of_sums"]
        ax.text(.03, .97, f"Aggregate cells/tools: {ratio:.3f}", transform=ax.transAxes,
                va="top", fontsize=8.5, bbox={"facecolor":"white", "edgecolor":"none", "pad":2})
        ax.set_xlabel("primitive_tools / episode", fontsize=9)
        ax.set_ylabel("cells / episode", fontsize=9)
    handles = [Line2D([], [], ls="", marker=m, color=c, label=t, markersize=6)
               for t, c, m in zip(TASKS, COLORS, MARKERS)]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5, .145),
               ncol=5, frameon=False, fontsize=8.5, columnspacing=1.8, handletextpad=.4)
    fig.suptitle("Paired token distributions: input, output, and total", fontsize=15, weight="bold", y=.96)
    fig.text(.5, .895, "100 task-seed pairs per panel; log scales; dashed line = equal token count; no jitter",
             ha="center", fontsize=10, color="#444444")
    fig.text(.035, .105, BOUNDARIES[0], fontsize=8.5)
    fig.text(.035, .065, BOUNDARIES[1], fontsize=8.5)
    fig.text(.035, .025, "Fixed cells-then-tools order. ActiveTrack points are survival episodes. No billing or held-out claim.", fontsize=8.5)
    save(fig, out, "paired_token_components")


def main():
    repo = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=repo / "runs/astra-paired-200-20261107")
    parser.add_argument("--report", type=Path, default=repo / "results/astra-paired-200-20261107/report.json")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    data = load_verified(args.report, args.suite, args.report.parent / "archive-verification.json")
    data["figure_script_sha256"] = file_sha(Path(__file__))
    data["matplotlib_version"] = matplotlib.__version__
    args.out.mkdir(parents=True, exist_ok=True)
    style(); main_figure(data, args.out); supplement(data, args.out)
    (args.out / "figure_numbers.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pairs": data["planned_pairs"], "raw_files_rehashed": data["selected_raw_files_rehashed"],
                      "total_tokens": {i: data["summary"][i]["total_tokens"]["sum"] for i in INTERFACES},
                      "output": str(args.out)}))


if __name__ == "__main__":
    main()
