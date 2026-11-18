"""Build the ICLR evaluation manuscript from a bound audited-analysis snapshot."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
from scripts.frozen_cap_control import RELEASE as FROZEN_CAP, checked_summary
from scripts.tabulate_agent_evaluation import tabulate
from scripts.tabulate_agent_evaluation_diagnostics import tabulate_diagnostics


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((value.rstrip()+"\n").encode("utf-8"))


def build_cost_pairs(data, profile, out):
    """Join the plotted pairs to verified B0 audit rows and model usage receipts."""
    batches = ROOT.parents[1] / "results/agent-evaluation-formal-v1-20261117/batches"
    rows = {}
    for batch in data["batch_provenance"]:
        if not batch["batch_id"].endswith("_B0"):
            continue
        audit = batches / batch["batch_id"] / "audit.json"
        if sha(audit) != batch["audit_sha256"]:
            raise ValueError(f"Unbound batch audit: {audit}")
        for row in json.loads(audit.read_bytes())["rows"]:
            case = row["case"]
            if case["effort"] != "high" or case["method"] not in ("direct", "pyrua"):
                continue
            key = (case["task"], case["seed"], case["method"])
            if key in rows or not row["native_success"]:
                raise ValueError(f"Unexpected normal-panel pair: {key}")
            rows[key] = row

    lines = ["task,seed,requests_saved,wall_s_saved,tokens_saved,output_tokens_saved"]
    task_rows = []
    transfer_totals = {method: [0.0] * 4 for method in ("direct", "pyrua")}
    for task in profile["tasks"]:
        a, b = task["direct"], task["pyrua"]
        if (a, b) != tuple(sum(pair[m] for pair in task["pairs"]) for m in ("direct", "pyrua")):
            raise ValueError(f"Task total mismatch: {task['task']}")
        task_rows.append(f"{task['task']} & {a} & {b} & {a-b} & {100*(a-b)/a:.1f}" + r"\% \\")
        for pair in task["pairs"]:
            key = task["task"], pair["seed"]
            direct, pyrua = (rows.pop((*key, method)) for method in ("direct", "pyrua"))
            if (direct["physical_initial_identity"] != pyrua["physical_initial_identity"]
                    or (direct["requests"], pyrua["requests"]) != (pair["direct"], pair["pyrua"])):
                raise ValueError(f"Scene or request mismatch: {key}")
            wall = direct["process"]["wall_s"] - pyrua["process"]["wall_s"]
            savings = []
            for bucket in ("total_tokens", "output_tokens"):
                a, b = (row["meter_usage"][bucket] for row in (direct, pyrua))
                if a["unknown_records"] or b["unknown_records"]:
                    raise ValueError(f"Incomplete {bucket}: {key}")
                savings.append(a["known_sum"] - b["known_sum"])
            if task["task"] == "BiPegTransfer":
                for method, row in (("direct", direct), ("pyrua", pyrua)):
                    usage = row["meter_usage"]
                    values = (row["requests"], row["process"]["wall_s"],
                              usage["total_tokens"]["known_sum"], usage["output_tokens"]["known_sum"])
                    for index, value in enumerate(values):
                        transfer_totals[method][index] += value
            fields = [*key, direct["requests"] - pyrua["requests"], round(wall, 4), *savings]
            lines.append(",".join(map(str, fields)))
    if rows or len(lines) != 101:
        raise ValueError("Expected exactly 100 paired normal scenes")
    write(out, "\n".join(lines))
    write(out.with_name("task-cost-rows.tex"), "\n".join(task_rows))

    cost_rows = []
    for index, label in enumerate(("Model requests", "Full-process time", "Total tokens", "Output tokens")):
        share = 100 * transfer_totals["pyrua"][index] / transfer_totals["direct"][index]
        cost_rows.append(rf"\CostBar{{{-index}}}{{{label}}}{{{share:.0f}}}")
    write(out.with_name("bipeg-cost-bars.tex"), "\n".join(cost_rows))


def write_repeat_grid(data, task_order, destination):
    """One cell per scene and method, with the three repeats kept together."""
    rows = data["generation_stability"]["scenes"]
    counts = {(r["task"], r["method"], r["seed"]): r["pattern"] for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    if seeds != [871000, 871001] or len(rows) != len(counts):
        raise ValueError("Expected two distinct scenes per task and unique repeat triplets")
    lines = []
    for index, task in enumerate(task_order):
        values = []
        for method in ("direct", "react", "cap", "codeact", "pyrua"):
            for seed in seeds:
                pattern = counts.pop((task, method, seed))
                if len(pattern) != 3 or set(pattern) - {"0", "1"}:
                    raise ValueError("Unconfirmed repeat data require a separate plot encoding")
                values.append(str(pattern.count("1")))
        lines.append(rf"\RepeatRow{{{index}}}{{{task}}}{{{','.join(values)}}}")
    if counts:
        raise ValueError("Unexpected task in repeat grid")
    write(destination, "\n".join(lines))


def write_normal_figure(data, task_order, destination):
    """Encode per-method high-effort cells and all-effort bimanual shares."""
    methods = ("direct", "react", "cap", "codeact", "pyrua")
    normal = [row for row in data["task_table"] if row["panel"] == "B0"]
    high = {(row["task"], row["method"]): row for row in normal if row["effort"] == "high"}
    totals = [0] * len(methods)
    lines = []
    for index, task in enumerate(task_order):
        cells = []
        for column, method in enumerate(methods):
            row = high.pop((task, method))
            if row["attempted"] != 10:
                raise ValueError("Figure 1 expects ten matched scenes per task")
            totals[column] += row["successes"]
            cells.append(str(row["attempted"] - row["successes"]))
        lines.append(r"\MissRow" + f"{{{index}}}{{{task}}}{{{','.join(cells)}}}")
    if high or len(task_order) != 10:
        raise ValueError("Incomplete high-effort task matrix")
    lines.append(r"\CompletionTotals{" + ",".join(map(str, totals)) + "}")
    bimanual = [row for row in normal if row["task"] in ("BiPegTransfer", "NeedleRegrasp")]
    for label, rows in (("All", normal), ("Bimanual", bimanual)):
        attempts = sum(row["attempted"] for row in rows)
        misses = attempts - sum(row["successes"] for row in rows)
        lines.extend([rf"\def\{label}Attempts{{{attempts}}}", rf"\def\{label}Misses{{{misses}}}"])
    write(destination, "\n".join(lines))


def build(analysis, figures, interim=False, *, phases=None, outcomes=None, codeact_audit=None):
    analysis, figures = Path(analysis).resolve(), Path(figures).resolve()
    data = json.loads(analysis.read_bytes())
    metadata = json.loads((figures / "figures.json").read_bytes())
    if metadata["analysis_sha256"] != sha(analysis):
        raise ValueError("figures belong to another analysis snapshot")
    if metadata["audited_episodes"] != data["audited_episodes"] or metadata["full_matrix_audited"] != data["full_matrix_audited"]:
        raise ValueError("figure and analysis coverage differ")
    for item in metadata["outputs"]:
        if sha(figures / item["path"]) != item["sha256"]:
            raise ValueError("figure artifact hash mismatch")
    if not data["full_matrix_audited"] and not interim:
        raise ValueError("final manuscript requires the complete formal matrix; use --interim for a working draft")
    if not interim:
        for name in ("abstract-final.tex", "results.tex", "discussion.tex"):
            if not (ROOT / name).is_file():
                raise ValueError("final empirical interpretation is not written: " + name)
        if any(p is None for p in (phases, outcomes, codeact_audit)):
            raise ValueError("final manuscript requires matching phase, reviewed outcome and CodeAct audits")
    diagnostics = None
    if any(p is not None for p in (phases, outcomes, codeact_audit)):
        if any(p is None for p in (phases, outcomes, codeact_audit)):
            raise ValueError("supply phase, outcome and CodeAct evidence together")
        with tempfile.TemporaryDirectory(prefix="surrol-diagnostic-tables-") as temporary:
            generated = Path(temporary) / "diagnostics"
            diagnostics = tabulate_diagnostics(analysis, phases, outcomes, codeact_audit,
                                               generated, interim=interim)
            destination = ROOT / "build" / "diagnostics"
            destination.mkdir(parents=True, exist_ok=True)
            for path in generated.iterdir():
                shutil.copyfile(path, destination / path.name)
    out = ROOT / "build"
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "tables").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="surrol-manuscript-tables-") as temporary:
        generated = Path(temporary) / "tables"
        tabulate(analysis, generated, interim=interim)
        for path in generated.iterdir():
            shutil.copyfile(path, out / "tables" / path.name)
    for item in metadata["outputs"]:
        if item["path"].endswith(".pdf"):
            shutil.copyfile(figures / item["path"], out / "figures" / item["path"])
    if not interim:
        supplement = ROOT.parents[1] / "results" / "agent-evaluation-task-requests-v1-20261118"
        profile_manifest = supplement / "manifest.json"
        profile = json.loads(profile_manifest.read_bytes())
        if profile["analysis_sha256"] != sha(analysis):
            raise ValueError("Task request profile belongs to another analysis")
        for name in ("task_requests.pdf", "profile.json"):
            if sha(supplement / name) != profile["outputs"][name]:
                raise ValueError("Task request profile artifact hash mismatch: " + name)
        shutil.copyfile(supplement / "task_requests.pdf", out / "figures" / "task_requests.pdf")
        task_profile = json.loads((supplement / "profile.json").read_bytes())
        build_cost_pairs(data, task_profile, out / "cost-pairs.csv")
        task_order = [task["task"] for task in task_profile["tasks"]]
        frozen = checked_summary()
        if frozen != json.loads((FROZEN_CAP / "summary.json").read_bytes()):
            raise ValueError("Frozen CaP summary differs from the paired receipts")
        paired_rows = []
        for task in [*task_order, "Total"]:
            counts = frozen["total"] if task == "Total" else frozen["tasks"][task]
            both, kept, fresh, neither = (counts[k] for k in ("both", "frozen_only", "fresh_only", "neither"))
            if task == "Total":
                paired_rows.append(r"\midrule")
            paired_rows.append(f"{task} & {both+kept} & {both+fresh} & {both} & {kept} & {fresh} & {neither}" + r" \\")
        write(out / "frozen-cap-rows.tex", "\n".join(paired_rows))
        write_normal_figure(data, task_order, out / "normal-figure-data.tex")
        write_repeat_grid(data, task_order, out / "repeat-grid.tex")
    numbers = {
        "AuditedEpisodes": data["audited_episodes"],
        "ConfirmedSuccesses": sum(g["confirmed_native_successes"] for g in data["groups"]),
        "ClientRequests": sum(g["requests"] for g in data["groups"]),
        "ObservedTaskCount": len({r["task"] for r in data["task_table"] if r["panel"] == "B0"}),
        "BZeroAttempts": sum(g["attempted"] for g in data["groups"] if g["panel"] == "B0"),
        "BZeroSuccesses": sum(g["confirmed_native_successes"] for g in data["groups"] if g["panel"] == "B0"),
        "BOneAttempts": sum(g["attempted"] for g in data["groups"] if g["panel"] == "B1"),
        "BOneSuccesses": sum(g["confirmed_native_successes"] for g in data["groups"] if g["panel"] == "B1"),
    }
    for method in ("pyrua", "direct"):
        group = next(g for g in data["groups"]
                     if (g["panel"], g["method"], g["effort"]) == ("B0", method, "high"))
        for key, field in (("Successes", "confirmed_native_successes"), ("Requests", "requests")):
            numbers["BZero" + method.title() + "High" + key] = group[field]
    write(out / "evaluation-data.tex", "\\completeevaluation" + ("false" if interim else "true") + "\n" +
          "\n".join("\\newcommand{\\"+k+"}{"+str(v)+"}" for k, v in numbers.items()))
    panels = []
    for panel, label in (("B0", "B0: normal"), ("B1", "B1: wording"), ("B2", "B2: attenuation"), ("B3", "B3: fresh generations")):
        groups = [g for g in data["groups"] if g["panel"] == panel]
        panels.append(label + " & " + " & ".join(str(sum(g[k] for g in groups)) for k in
                      ("planned", "attempted", "confirmed_native_successes")) + " \\\\")
    write(out / "coverage-rows.tex", "\n".join(panels))
    env = dict(os.environ)
    for variable in ("TEXINPUTS", "BSTINPUTS", "BIBINPUTS"):
        env[variable] = str(ROOT) + os.pathsep + str(ROOT.parent) + os.pathsep + env.get(variable, "")
    latex = ["pdflatex", "-recorder", "-interaction=nonstopmode", "-halt-on-error",
             "-output-directory=build", str(ROOT / "main.tex")]
    commands = [
        latex,
        ["bibtex", "build/main"],
        latex, latex,
    ]
    for index, command in enumerate(commands, 1):
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=180)
        (out / f"pass-{index}.txt").write_bytes(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(f"LaTeX build failed; inspect {out / f'pass-{index}.txt'}")
    log = (out / "main.log").read_text(errors="replace")
    issues = re.findall(r"^.*(?:Overfull|undefined|multiply defined).*$", log, re.M)
    if issues:
        raise RuntimeError("\n".join(issues))
    compiled_inputs = set()
    for line in (out / "main.fls").read_text(errors="replace").splitlines():
        if line.startswith("INPUT "):
            path = Path(line[6:])
            compiled_inputs.add((path if path.is_absolute() else ROOT / path).resolve())
    if ROOT / "main.tex" not in compiled_inputs or ROOT.parent / "main.tex" in compiled_inputs:
        raise RuntimeError("compiler input differs from the evaluation manuscript")
    target = ROOT / ("working-draft.pdf" if interim else "main.pdf")
    shutil.copyfile(out / "main.pdf", target)
    inputs = sorted([*ROOT.glob("*.tex"), *ROOT.glob("*.bib"), Path(__file__),
                     ROOT.parent / "references.bib", ROOT.parent / "iclr2027_conference.sty",
                     ROOT.parent / "iclr2027_conference.bst"])
    evidence = {"status": "working_draft" if interim else "full_matrix_manuscript",
                "full_matrix_audited": data["full_matrix_audited"],
                "audited_episodes": data["audited_episodes"], "protocol_sha256": data["protocol_sha256"],
                "analysis_sha256": sha(analysis), "figures_metadata_sha256": sha(figures / "figures.json"),
                "tables_metadata_sha256": sha(out / "tables" / "tables.json"),
                "pdf": target.name, "pdf_sha256": sha(target), "layout_log_clean": True,
                "visual_review_required": True,
                "sources": {p.relative_to(ROOT.parent).as_posix(): sha(p) for p in inputs}}
    if not interim:
        evidence["frozen_cap_supplement"] = {name: sha(FROZEN_CAP / name) for name in
                                              ("protocol.json", "pairs.json", "summary.json")}
        evidence["frozen_cap_runner_sha256"] = sha(ROOT.parents[1] / "scripts/frozen_cap_control.py")
        evidence["task_request_manifest_sha256"] = sha(profile_manifest)
        evidence["handoff_figure"] = {name: sha(ROOT / name) for name in
                                      ("artwork/handoff.pdf", "render_handoff.py")}
        evidence["repeat_grid_sha256"] = sha(out / "repeat-grid.tex")
        evidence["bipeg_cost_bars_sha256"] = sha(out / "bipeg-cost-bars.tex")
        evidence["paired_cost_csv_sha256"] = sha(out / "cost-pairs.csv")
    if diagnostics is not None:
        evidence["diagnostic_tables_metadata_sha256"] = sha(out / "diagnostics" / "diagnostics.json")
        evidence["diagnostic_inputs"] = diagnostics["inputs"]
    write(ROOT / ("working-draft-evidence.json" if interim else "manuscript-evidence.json"),
          json.dumps(evidence, indent=2))
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--figures", type=Path, required=True)
    parser.add_argument("--interim", action="store_true")
    parser.add_argument("--phases", type=Path)
    parser.add_argument("--outcomes", type=Path)
    parser.add_argument("--codeact-audit", type=Path)
    args = parser.parse_args()
    report = build(args.analysis, args.figures, args.interim, phases=args.phases,
                   outcomes=args.outcomes, codeact_audit=args.codeact_audit)
    print(json.dumps({k: report[k] for k in ("status", "audited_episodes", "pdf", "pdf_sha256")}))
