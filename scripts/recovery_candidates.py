"""Generate reusable local helpers and checkpoint-conditioned controls once."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.repair.generation import MODEL, SUBMIT_CANDIDATE_TOOL, TOOL_CHOICE, validate_request
from repro.repair.prompts import SYSTEM
from repro.repair.candidate import ALLOWED_MODULES, STATIC_CHECK_LIMITATIONS, STATIC_CHECK_VERSION, _CASE_NAMES, _FORBIDDEN
from efficiency_candidates import public_context
from repro.counterfactual.suite import choose_event

INSTRUCTION = """Create a short local recovery helper for a robot program at an unfinished movement.
Submit exactly one Python cell. At module level allow only imports and a single
function definition named recover with exactly one argument ctx. Nested helper
functions inside recover are allowed. Do not invoke recover at module level.
Use the native global robo directly; do not declare a parameter named robo.
The host will execute recover(ctx), then continue the archived primitive suffix.
ctx contains live public states, the last primitive name/arguments/returned
progress, and max_extra_steps. No Python variables from the old program exist.
Read new public states when needed. Remain within min(6, steps_left-2) extra
environment steps in total across ALL primitives, preserve terminal success,
and return when no useful bounded intervention is available. A state query does
not consume environment steps. Do not finish the entire task or call finish.
Do not open a holding gripper unless necessary for an explicitly justified
recovery. Prefer a correction that allows the original suffix to succeed.
The serialized suffix targets are fixed, not recomputed after your helper.
Use live geometry/context rather than memorized example coordinates or IDs.
The required submit_candidate finish field is metadata only; set its summary to
describe the helper, and do not mistake it for backend task success.
"""


def sources():
    paths = [Path(__file__), ROOT / "scripts/efficiency_candidates.py", ROOT / "repro/counterfactual/suite.py"]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def prepare(out):
    report_path = ROOT / "results/efficiency-recovery-20261112/stress-calibration-audit.json"
    report = read(report_path)
    if not report["complete_valid"]:
        raise ValueError("complete source audit required")
    bundle = read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    examples, evidence = {}, []
    for row in report["episodes"]:
        if row["policy"] != "p0" or row["success"]:
            continue
        folder = ROOT / "runs/stress-calibration-v1-20261112" / row["id"]
        result = read(folder / "result.json")
        if hashlib.sha256((folder / "result.json").read_bytes()).hexdigest() != row["result_sha256"]:
            raise ValueError("source result changed")
        raw = (folder / "public_trace.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != result["evidence_sha256"]["public_trace.json"]:
            raise ValueError("public trace changed")
        trace = json.loads(raw)
        index = choose_event(trace)
        if index is None:
            raise ValueError("failed case lacks reviewed checkpoint")
        event = trace[index]
        payload = {"ctx": {"states": event["after"], "event": {"name":event["name"],
                   "arguments":event["arguments"], "outcome":event["returned"].get("log",{}).get("result",{})},
                   "max_extra_steps":max(0,min(6,event["after"][0]["steps_left"]-2))},
                   "suffix": [{"name":e["name"],"arguments":e["arguments"]} for e in trace[index+1:]],
                   "original_suffix_success":False}
        examples.setdefault(row["task"],[]).append((row["id"],payload))
        evidence.append({"id":row["id"],"source_result_sha256":row["result_sha256"],"event":index})
    contract = {"static_check_version":STATIC_CHECK_VERSION,"static_checker_limits":STATIC_CHECK_LIMITATIONS,
                "native_allowed_computation_modules":sorted(ALLOWED_MODULES),
                "forbidden_policy_names_and_attributes":sorted(_FORBIDDEN),"forbidden_case_identity_names":sorted(_CASE_NAMES)}
    plan = {"schema":"local-recovery-generation-v1","implementation":sources(),"model":MODEL,
            "source_bundle_sha256":bundle["bundle_sha256"],"source_evidence":evidence,"slots":[],
            "note":"Two independently generated task-indexed libraries and one checkpoint-conditioned generation per failed scene; no oracle helper selection."}
    slots = []
    for replicate in range(2):
        for task,items in sorted(examples.items()):
            slots.append((task,"library",replicate,items,None))
    for task,items in sorted(examples.items()):
        for index,item in enumerate(items):
            slots.append((task,"fresh_checkpoint",index,[item],item[0]))
    for task,method,replicate,items,target_case in slots:
        slot = f"{task}_{method}_r{replicate}"
        context = {"task":task,"source_bundle_sha256":bundle["bundle_sha256"],"parent_policy_sha256":digest(bundle["policies"][task])}
        user = INSTRUCTION + "\n" + ("Build a reusable helper from all supplied examples.\n" if method == "library" else "Build a helper conditioned on this one current checkpoint.\n")
        user += public_context(bundle,task) + "\nPublic checkpoint examples:\n" + json.dumps([x[1] for x in items],separators=(",",":"))
        request = {"model":MODEL,"reasoning_effort":"high","max_tokens":8192,"stream":False,"n":1,
                   "messages":[{"role":"system","content":SYSTEM+"\nStatic contract:\n"+json.dumps(contract)},
                               {"role":"user","content":user}],"tools":[SUBMIT_CANDIDATE_TOOL],"tool_choice":TOOL_CHOICE}
        raw = json.dumps(request,separators=(",",":"),ensure_ascii=False).encode()
        validate_request(raw)
        folder = out / "requests" / slot
        folder.mkdir(parents=True,exist_ok=False)
        (folder / "request.body").write_bytes(raw)
        write_new(folder / "context.json",context)
        plan["slots"].append({"id":slot,"task":task,"method":method,"replicate":replicate,"target_case":target_case,
                              "request_sha256":hashlib.sha256(raw).hexdigest(),"context_sha256":digest(context)})
    plan["sha256"] = digest(plan)
    write_new(out / "manifest.json",plan)
    return plan


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    with suite_lock(out):
        plan=read(out / "manifest.json") if (out / "manifest.json").exists() else prepare(out)
        if plan["sha256"] != digest({k:v for k,v in plan.items() if k != "sha256"}) or plan["implementation"] != sources():
            raise ValueError("frozen implementation/plan drift")
        if not args.run:
            print(json.dumps({"prepared":len(plan["slots"])}))
            return
        for slot in plan["slots"]:
            request,folder=out / "requests" / slot["id"],out / "attempts" / slot["id"]
            if hashlib.sha256((request / "request.body").read_bytes()).hexdigest()!=slot["request_sha256"] or digest(read(request / "context.json"))!=slot["context_sha256"]:
                raise ValueError("frozen request changed")
            if (folder / "process.json").exists():
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command=[sys.executable,str(ROOT / "scripts/run_with_local_proxy.py"),"repro.repair.generation",
                     "--request",str(request / "request.body"),"--context",str(request / "context.json"),"--out",str(folder / "generation"),"--run"]
            process=run_process(command,ROOT,folder / "process.log",930)
            write_new(folder / "process.json",process)
            result=read(folder / "generation/result.json") if (folder / "generation/result.json").exists() else {}
            print(json.dumps({"id":slot["id"],"status":result.get("status"),"tokens":result.get("tokens"),"process":process}),flush=True)
            if process["timed_out"] or result.get("status") not in ("valid_candidate","invalid_candidate"):
                raise RuntimeError("provider failure retained; inspect before continuing")


if __name__=="__main__":
    main()
