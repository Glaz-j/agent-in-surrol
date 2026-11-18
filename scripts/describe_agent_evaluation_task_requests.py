"""Post-hoc request profile for the registered B0-high scenes, using sealed records."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import median
import tarfile

from plot_agent_evaluation import LABELS, METHODS, TASKS, np, plt


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def task_profile(ledger, analysis):
    if not ledger["full_matrix_audited"] or ledger["protocol_sha256"] != analysis["protocol_sha256"]:
        raise ValueError("Need a complete ledger and matching protocol")
    scenes = defaultdict(dict)
    for row in ledger["rows"]:
        case = row["case"]
        if (case["panel"], case["effort"]) != ("B0", "high"):
            continue
        methods = scenes[case["task"], case["seed"]]
        if case["method"] in methods:
            raise ValueError("Duplicate method on a scene")
        methods[case["method"]] = row
    counts = {(r["task"], r["method"]): r for r in analysis["task_table"]
              if (r["panel"], r["effort"]) == ("B0", "high")}
    tasks = []
    for task in TASKS:
        pairs = []
        wins = dict.fromkeys(METHODS, 0)
        for (name, seed), methods in sorted(scenes.items()):
            if name != task:
                continue
            if set(methods) != set(METHODS) or len({r["physical_initial_identity"] for r in methods.values()}) != 1:
                raise ValueError("Unmatched scene")
            for method, row in methods.items():
                wins[method] += int(row["native_success"] is True)
            direct, pyrua = methods["direct"], methods["pyrua"]
            if not (direct["native_success"] is True and pyrua["native_success"] is True):
                raise ValueError("Published tied-completion comparison changed")
            pairs.append(dict(seed=seed, direct=direct["requests"], pyrua=pyrua["requests"],
                              difference=direct["requests"] - pyrua["requests"]))
        for method in METHODS:
            if (len(pairs), wins[method]) != (counts[task, method]["attempted"], counts[task, method]["successes"]):
                raise ValueError("Completion counts differ from the audited analysis")
        tasks.append(dict(task=task, completions=wins, pairs=pairs,
                          direct=sum(p["direct"] for p in pairs), pyrua=sum(p["pyrua"] for p in pairs),
                          difference=sum(p["difference"] for p in pairs)))
    if len(scenes) != 100 or any(len(t["pairs"]) != 10 for t in tasks):
        raise ValueError("Incomplete registered panel")
    return tasks, scenes


def trace(archive, batch, row):
    prefix = f"{batch}/{row['case']['id']}/episode/"
    turns = []
    for i in range(1, row["requests"] + 1):
        raw = archive.extractfile(f"{prefix}requests/request_{i:03}/response.body").read()
        message = json.loads(raw)["choices"][0]["message"]
        turns.append([{"tool": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"])}
                      for c in message["tool_calls"]])
    calls = [json.loads(line) for line in archive.extractfile(prefix + "calls.jsonl")]
    return dict(case=row["case"]["id"], responses=turns, first_success_step=row["timing"]["first_success_step"],
                seconds_to_endpoint=row["timing"]["environment_verdict_time_s"],
                executed_calls=[{"tool": c["tool"], "stateful": c["stateful"], "steps": c["env_steps"]} for c in calls])


def plot(tasks, out):
    fig, (heat, bars) = plt.subplots(1, 2, figsize=(8.1, 4.8), sharey=True,
                                     gridspec_kw={"width_ratios": [1.35, 1]})
    grid = np.array([[t["completions"][m] for m in METHODS] for t in tasks])
    heat.imshow(grid, vmin=0, vmax=10, cmap="Blues", aspect="auto")
    heat.set_xticks(range(5), ["Direct", *LABELS[1:]])
    heat.set_yticks(range(10), TASKS)
    for (i, j), value in np.ndenumerate(grid):
        heat.text(j, i, str(value), ha="center", va="center", color="white" if value > 6 else "#202832")
    heat.set_title("A   Completed scenes (out of 10)", fontsize=12, loc="left", pad=9)
    heat.tick_params(length=0)
    diffs = [t["difference"] for t in tasks]
    bars.barh(range(10), diffs, height=.58, color="#326d71")
    for i, v in enumerate(diffs):
        bars.text(v + 2, i, str(v), va="center")
    bars.set(xlim=(0, 104), xticks=[0, 25, 50, 75, 100], xlabel="Direct minus PyRUA (10 scenes)")
    bars.set_title("B   Model requests saved", fontsize=12, loc="left", pad=9)
    bars.xaxis.label.set_fontsize(9)
    bars.tick_params(axis="y", left=False)
    bars.grid(axis="x", alpha=.18)
    bars.set_axisbelow(True)
    for ax in [heat, bars]:
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.subplots_adjust(left=.16, right=.99, top=.9, bottom=.14, wspace=.12)
    for ext in ["pdf", "png", "svg"]:
        path = out / f"task_requests.{ext}"
        fig.savefig(path, dpi=180)
        if ext == "svg":
            lines = path.read_text(encoding="utf-8").splitlines()
            path.write_bytes(("\n".join(line.rstrip() for line in lines) + "\n").encode("utf-8"))
    plt.close(fig)


def generate(analysis_path, release, out):
    agg = release / "aggregate.json"
    ledger = json.loads(agg.read_bytes())
    tasks, scenes = task_profile(ledger, json.loads(analysis_path.read_bytes()))
    candidates = next(t["pairs"] for t in tasks if t["task"] == "BiPegTransfer")
    mid = median(p["difference"] for p in candidates)
    seed = min(candidates, key=lambda p: (abs(p["difference"] - mid), p["seed"]))["seed"]
    pair = scenes["BiPegTransfer", seed]
    # The batch audit text contains the formal case IDs. Check its hash and the payload hash.
    selected = pair["direct"]["case"]["id"].encode()
    for batch in ledger["batches"]:
        folder = release / "batches" / batch["batch_id"]
        audit = folder / "audit.json"
        if selected in audit.read_bytes():
            break
    else:
        raise ValueError("Pair absent from released batches")
    bundle = folder / "evidence.tar.gz"
    if digest(bundle) != batch["archive_sha256"] or digest(audit) != batch["audit_sha256"]:
        raise ValueError("Sealed batch hash mismatch")
    with tarfile.open(bundle) as archive:
        traces = {m: trace(archive, batch["batch_id"], pair[m]) for m in ["direct", "pyrua"]}
    out.mkdir(parents=True, exist_ok=False)
    profile = dict(tasks=tasks, median_difference=mid, selected_seed=seed, batch=batch, traces=traces)
    (out / "profile.json").write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    plot(tasks, out)
    manifest = dict(analysis_sha256=digest(analysis_path), aggregate_sha256=digest(agg),
                    generator_sha256=digest(Path(__file__)),
                    outputs={p.name: digest(p) for p in sorted(out.iterdir())})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["analysis", "release", "out"]:
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    generate(args.analysis, args.release, args.out)
