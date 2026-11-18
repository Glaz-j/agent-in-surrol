"""Export manuscript table rows from an immutable audited analysis snapshot.

Usage figures are per attempted episode in thousands of reported tokens.
Incomplete usage is printed as a known subtotal with a dagger, never as an
exact mean. Physical-time summaries are conditional on native success.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

METHODS = ("direct", "react", "cap", "codeact", "pyrua")
EFFORTS = ("low", "medium", "high")
LABELS = dict(zip(METHODS, ("Direct tools", "ReAct", "CaP", "CodeAct", "PyRUA")))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(value, digits=1):
    return "---" if value is None else f"{value:,.{digits}f}"


def pvalue(value):
    if value is None:
        return "---"
    if not 0 <= value <= 1:
        raise ValueError("invalid p-value")
    return r"$<0.0001$" if value < .0001 else number(value, 4)


def tabulate(analysis, out, interim=False):
    analysis, out = Path(analysis), Path(out)
    data = json.loads(analysis.read_bytes())
    if data["schema"] != "surrol-agent-evaluation-analysis-v1":
        raise ValueError("unrecognized analysis schema")
    if not data["full_matrix_audited"] and not interim:
        raise ValueError("incomplete matrix; explicitly request --interim")
    groups = {(g["panel"], g["method"], g["effort"]): g for g in data["groups"]}
    if len(groups) != len(data["groups"]):
        raise ValueError("duplicate analysis group")
    files = {}

    def rows(name, values, note):
        body = "\n".join(" & ".join(v) + r" \\" for v in values)
        files[name] = ("% " + note + ("\n" + body if body else "") + "\n").encode()

    outcomes, usage = [], []
    for method in METHODS:
        for effort in EFFORTS:
            g = groups["B0", method, effort]
            n, s = g["attempted"], g["confirmed_native_successes"]
            times = g["time_and_requests"]
            outcomes.append([LABELS[method], effort, f"{s}/{n}",
                number(g["requests"] / n if n else None, 2),
                number(times["protocol_return_time_s"]["median_observed"]),
                number(times["protocol_return_time_s"]["p90_observed"]),
                number(times["physical_success_time_s"]["median_observed"]),
                str(g["infrastructure_failures"])])

            def bucket(key):
                u = g["usage"][key]
                value = number(u["known_sum"] / n / 1000 if n else None, 2)
                return value + (r"$^{\dagger}$" if n and u["unknown_records"] else "")

            uncached = number(g["uncached_input_tokens"] / n / 1000
                              if n and g["uncached_input_tokens"] is not None else None, 2)
            usage.append([LABELS[method], effort, uncached,
                bucket("cached_input_tokens"), bucket("output_tokens"),
                bucket("reasoning_output_tokens"),
                str(g["usage"]["total_tokens"]["unknown_records"])])
    rows("b0-outcomes.tex", outcomes,
         "method; effort; native successes/attempts; requests/attempt; protocol median/P90 seconds (observed); physical median seconds (successes only); infrastructure failures")
    rows("b0-usage.tex", usage,
         "method; effort; uncached input/cached input/output/reasoning (subset of output), k tokens/attempt; unknown-use request count. Dagger: known subtotal/attempt, incomplete usage. No price conversion.")

    robust = []
    for panel in ("B1", "B2"):
        for method in METHODS:
            g = groups[panel, method, "high"]
            robust.append([panel, LABELS[method],
                f"{g['confirmed_native_successes']}/{g['attempted']}",
                number(g["success_rate"] * 100 if g["success_rate"] is not None else None),
                number(g["time_and_requests"]["protocol_return_time_s"]["median_observed"]),
                str(g["infrastructure_failures"])])
    rows("robustness-outcomes.tex", robust,
         "panel; method (high); native successes/attempts; completion percent; protocol median seconds (observed); infrastructure failures. Unattempted 0/0 is missing coverage.")

    comparisons = []
    family_rows = {name: [] for name in ("framework", "effort", "robustness")}
    for c in data["paired_comparisons"]:
        def label(key):
            return f"{key[0]} {LABELS[key[1]]} {key[2]}"
        effect = c["success_difference"]
        ci = effect["ci95"]
        comparisons.append([c["family"], label(c["left"]), label(c["right"]),
            str(c["paired_instances"]), str(c["left_only_success"]), str(c["right_only_success"]),
            number(effect["mean_difference"] * 100 if effect["mean_difference"] is not None else None),
            "---" if ci is None else f"[{number(ci[0]*100)}, {number(ci[1]*100)}]",
            pvalue(c["holm_adjusted_p"])])
        left, right = c["left"], c["right"]
        if c["family"] == "framework":
            compact = r"\shortstack[l]{PyRUA vs. " + LABELS[right[1]] + r"\\" + left[2] + "}"
        elif c["family"] == "effort":
            compact = LABELS[left[1]]
        else:
            compact = left[0] + " vs. B0: " + LABELS[left[1]]
        family_rows[c["family"]].append([compact, *comparisons[-1][3:]])
    rows("paired-success.tex", comparisons,
         "family; left; right; pairs; left-only/right-only success; left-minus-right percentage points; task-stratified bootstrap 95 percent interval; within-family Holm-adjusted exact McNemar p. No rows for an interim analysis.")
    for family, values in family_rows.items():
        rows("paired-" + family + ".tex", values,
             "Readable family-specific table: comparison; pairs; left-only/right-only completion; left-minus-right percentage points; task-stratified bootstrap 95 percent interval; within-family Holm-adjusted exact McNemar p. Direction follows paired-success.tex; effort direction is low minus high.")

    highlight = []
    if data['full_matrix_audited']:
        comparison = next(c for c in data['paired_comparisons']
            if c['family'] == 'framework' and c['left'] == ['B0', 'pyrua', 'high']
            and c['right'] == ['B0', 'direct', 'high'])
        for key, label in (('requests', 'Client requests'),
            ('uncached_input_tokens', 'Uncached input (tokens)'),
            ('cached_input_tokens', 'Cached input (tokens)'),
            ('output_tokens', 'Output (tokens)'),
            ('protocol_return_time_s', 'Protocol return (s)'),
            ('physical_success_time_s', 'Physical completion (s)')):
            estimate = comparison['resources_and_time'][key]
            ci = estimate['ci95']
            highlight.append([label, str(estimate['pairs']), number(estimate['mean_difference'], 2),
                '---' if ci is None else f"[{number(ci[0], 2)}, {number(ci[1], 2)}]"])
    rows('paired-resource-highlight.tex', highlight,
         'Prespecified B0-high framework contrast, PyRUA minus direct tools: metric; observed pairs; paired mean difference; task-stratified bootstrap 95 percent interval. Physical completion uses jointly successful pairs. Resource/time intervals are secondary estimates, not adjusted success tests. No rows for an interim analysis.')

    patterns = ("000", "001", "010", "011", "100", "101", "110", "111")
    stability = []
    for g in data["generation_stability"]["groups"]:
        stability.append([LABELS[g["method"]], str(g["complete_known_triplets"]),
            *[str(g["patterns"].get(p, 0)) for p in patterns],
            str(g["inconsistent_known_triplets"])])
    rows("stability-patterns.tex", stability,
         "method; complete known triplets; counts in order 000,001,010,011,100,101,110,111; inconsistent triplets. Missing/unknown triplets excluded from these eight counts, not converted to failures.")

    out.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        (out / name).write_bytes(raw)
    manifest = {"schema": "surrol-agent-evaluation-latex-tables-v1",
        "analysis_sha256": sha(analysis), "source_sha256": sha(__file__),
        "audited_episodes": data["audited_episodes"],
        "full_matrix_audited": data["full_matrix_audited"],
        "outputs": [{"path": name, "sha256": sha(out / name)} for name in files]}
    (out / "tables.json").write_bytes((json.dumps(manifest, indent=2)+"\n").encode())
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--interim", action="store_true")
    args = parser.parse_args()
    print(json.dumps(tabulate(args.analysis, args.out, args.interim)))
