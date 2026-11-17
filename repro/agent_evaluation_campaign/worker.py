"""One fresh formal episode; credentials are inherited, never passed in argv."""
import argparse
import json
import os
from pathlib import Path

from .protocol import validate
from .amendments import START, load as load_amendment, verify_case
from repro.agent_evaluation.episode import run_episode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--index", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan = validate(args.protocol)
    if not 0 <= args.index < len(plan["cases"]):
        raise ValueError("unregistered formal episode")
    amendment = load_amendment(args.protocol.parent, plan)
    if amendment is not None and args.index < START:
        raise ValueError("historical execution requires its original pinned revision")
    verify_case(args.out.parent, plan, args.index, amendment)
    result = run_episode(plan["cases"][args.index], args.out,
                         base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"])
    print(json.dumps({k: result.get(k) for k in ("case", "status", "success", "host_error_type")}))
    raise SystemExit(2 if result["host_error_type"] or result["provider_failed"] else 0)
