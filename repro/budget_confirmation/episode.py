"""Fresh native online episode with a frozen candidate and fixed effort."""
import argparse
import os
from pathlib import Path


def main():
    from .study import validate, read, sha, write_new
    from repro.budget_pilot.episode import CompletionClock, configured_runtime
    from repro.online_methods.episode import run_episode
    import repro.code_as_action
    from pyrualean import openai_runtime
    from pyrualean.hosts import surrol_native

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dispatch = read(args.dispatch)
    frozen = validate(dispatch["freeze"])
    case = dispatch["case"]
    if case not in frozen["cases"]:
        raise ValueError("case outside frozen confirmation")
    method = frozen["methods"][case["method"]]
    measurement = CompletionClock()
    with configured_runtime(openai_runtime, surrol_native, method["effort"], measurement) as invocations:
        result = run_episode(case, method["candidate"], args.out,
                             base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    write_new(args.out.parent / "measurement.json", {**measurement.result(case["task"]),
              "configuration": invocations, "protocol_sha256": frozen["sha256"],
              "native_result_sha256": sha(args.out / "result.json")})
    return 0 if not result["infrastructure_failed"] and not result["provider_failed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
