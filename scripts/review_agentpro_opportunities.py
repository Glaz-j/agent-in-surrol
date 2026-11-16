"""Zero-call feasibility evidence from the existing native-online profile."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    profile_path = ROOT / "results/native-online-profile-v1-20261116/profile.json"
    profile = read(profile_path)
    groups = {}
    for group in ("native_normal", "native_stress"):
        rows = [r for r in profile["calls"] if r["group"] == group and r["response_tools"] == ["python"]]
        observations = [r for r in rows if r["tool_env_steps"] == 0 and r["code_features"] and
                        all(set(f.get("robo_calls", {})) <= {"state", "images", "task"}
                            for f in r["code_features"])]
        groups[group] = {"python_cells": len(rows), "zero_step_observation_syntax": len(observations),
                         "initial_observation_cells": sum(r["first_call"] for r in observations),
                         "by_task": dict(Counter(r["task"] for r in observations)),
                         "identified_cells": [{"episode": r["episode"], "attempt": r["attempt"],
                                               "response_sha256": r["response_sha256"]} for r in observations]}
    inspected = []
    for task in ("PegTransfer", "NeedleRegrasp", "BiPegTransfer"):
        episode = f"{task}_r0_s1000_clean_online"
        calls = [r for r in profile["calls"] if r["episode"] == episode]
        for row in calls:
            path = ROOT / "runs/confirmation-main-v1-20261112" / episode / "arbitration" / f"model_{row['attempt']:02d}" / "response.body"
            if sha(path) != row["response_sha256"]:
                raise ValueError("source response changed")
            payload = read(path)
            inspected.append({"episode": episode, "attempt": row["attempt"], "response_sha256": sha(path),
                              "tool_env_steps": row["tool_env_steps"],
                              "tools": [{"name": call["function"]["name"],
                                         "arguments": json.loads(call["function"]["arguments"])}
                                        for call in payload["choices"][0]["message"].get("tool_calls", [])]})
    report = {"schema": "agentpro-native-feasibility-v1", "new_model_calls": 0, "new_rollouts": 0,
              "profile_sha256": sha(profile_path), "reviewer_sha256": sha(Path(__file__)),
              "groups": groups, "inspected": inspected,
              "limits": ["Syntactic categories do not prove that a call can be removed.",
                         "Three scene-specific code sequences illustrate generation boundaries; they do not establish population-wide semantic equivalence.",
                         "Code emitted after feedback cannot be treated as already available before that feedback."]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"reviewed_responses": len(inspected), "new_model_calls": 0, "new_rollouts": 0}))


if __name__ == "__main__":
    main()
