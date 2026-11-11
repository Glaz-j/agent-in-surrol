"""Execute a generated helper at an exactly reproduced native checkpoint."""
import argparse
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import time

import repro.code_as_action
from repro.efficiency.scenarios import Recorder, apply_initial_geometry
from repro.counterfactual.episode import checkpoint
from repro.offline.bundle import read, write_new, verify_runtime
from repro.offline.identity import digest
from repro.paired.scene import capture_initial_state
from repro.repair.candidate import validate_candidate, verify_source_parent
from .contract import helper_code, StepGuard


def run(args):
    from pyrualean.hosts import surrol_native as host
    from pyrualean.arms import ArmToolkit
    from .suite import implementation
    bundle, source, candidate = read(args.bundle), read(args.source / "result.json"), validate_candidate(read(args.candidate))
    verify_runtime(bundle)
    verify_source_parent(candidate,bundle,ancestors=[])
    if candidate["task"] != source["task"]:
        raise ValueError("helper task differs")
    code=helper_code(candidate)
    trace_raw=(args.source / "public_trace.json").read_bytes()
    if hashlib.sha256(trace_raw).hexdigest()!=source["evidence_sha256"]["public_trace.json"]:
        raise ValueError("source trace changed")
    trace=json.loads(trace_raw)
    event=trace[args.event]
    spec=read(args.source / "scenario.json")
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if {p.name for p in out.iterdir()}-{"process.log"}:
        raise FileExistsError("attempt exists")
    identity=implementation()
    for name,value in (("implementation",identity),("candidate",candidate),("scenario",spec)):
        write_new(out / (name+".json"),value)
    result={"schema":"local-recovery-episode-v1","task":source["task"],"seed":source["seed"],"condition":source["condition"],
            "method":args.method,"replicate":args.replicate,"checkpoint_event":args.event,
            "source_result_sha256":hashlib.sha256((args.source / "result.json").read_bytes()).hexdigest(),
            "candidate_sha256":candidate["candidate_sha256"],"helper_code_sha256":hashlib.sha256(code.encode()).hexdigest(),
            "implementation_sha256":digest(identity),"status":"boot_error","error":None,"helper_error":None,
            "model_calls":0,"input_tokens":0,"output_tokens":0,"generation_cost_ref":args.generation_slot}
    write_new(out / "attempt.json",result)
    backend=recorder=toolkit=None
    started=time.perf_counter()
    try:
        cell=host.Cell(source["task"],seed=source["seed"]).with_budget()
        backend,_=host.boot(cell,out)
        apply_initial_geometry(backend,spec)
        card=host.dump_card(backend,cell,out)
        result.update(capture_initial_state(backend,task=source["task"],seed=source["seed"],trajectory_seed=source["seed"],
                                           images=card.images,out_dir=out / "host_diagnostics"))
        for key in ("initial_scene_sha256","initial_observation_sha256"):
            if result[key]!=source[key]:
                raise ValueError("source initial state mismatch")
        recorder=Recorder(backend,spec)
        active=time.perf_counter()
        for prior in trace[:args.event+1]:
            backend.execute_tool(prior["name"],copy.deepcopy(prior["arguments"]))
        result["prefix_wall_s"]=time.perf_counter()-active
        result["prefix_steps"]=backend.env_steps()
        if recorder.actions!=read(args.source / "actions.json")[:backend.env_steps()] or recorder.states()!=event["after"]:
            raise ValueError("native prefix mismatch")
        saved=checkpoint(backend)
        result["checkpoint_sha256"]=digest(saved)
        write_new(out / "checkpoint.json",saved)
        maximum=max(0,min(6,recorder.states()[0]["steps_left"]-2))
        ctx={"states":recorder.states(),"event":{"name":event["name"],"arguments":event["arguments"],
             "outcome":event["returned"].get("log",{}).get("result",{})},"max_extra_steps":maximum}
        write_new(out / "context.json",ctx)
        result["max_extra_steps"]=maximum
        robo=host.robot_cls_for(source["task"])(backend)
        workspace=out / "workspace"
        workspace.mkdir()
        toolkit=ArmToolkit(robo,arm="cells",workspace=workspace,max_turns=None,feedback="pure",images="on-demand")
        before=backend.env_steps()
        result["helper_trace_start"]=len(recorder.primitives)
        old=Path.cwd()
        try:
            os.chdir(workspace)
            with StepGuard(backend,maximum) as guard:
                definition=toolkit.execute_tool("python",{"code":code}).result
                write_new(out / "definition_output.json",definition)
                result["helper_error"]=definition.get("exception") or definition.get("error")
                if not result["helper_error"]:
                    invocation="recover("+repr(ctx)+")"
                    (out / "invocation.py").write_text(invocation,encoding="utf-8")
                    response=toolkit.execute_tool("python",{"code":invocation}).result
                    write_new(out / "helper_output.json",response)
                    result["helper_error"]=response.get("exception") or response.get("error")
            result["step_limit_exceeded"]=guard.exceeded
        finally:
            os.chdir(old)
        result["helper_trace_stop"]=len(recorder.primitives)
        result["intervention_steps"]=backend.env_steps()-before
        result["protocol_valid"]=not result["helper_error"] and not result["step_limit_exceeded"]
        for later in trace[args.event+1:]:
            backend.execute_tool(later["name"],copy.deepcopy(later["arguments"]))
        result.update(status="completed",execution_wall_s=time.perf_counter()-active)
    except BaseException as exc:
        result["error"]={"type":type(exc).__name__,"message":str(exc)}
    finally:
        if toolkit is not None:
            toolkit.robo._ledger.write_jsonl(out / "helper_calls.jsonl")
            write_new(out / "helper_turns.json",toolkit.turns)
        if backend is not None:
            result.update(success=bool(backend.solved()),env_steps=backend.env_steps())
            if recorder is not None:
                result.update(recorder.metrics())
                write_new(out / "actions.json",recorder.actions)
                write_new(out / "public_trace.json",recorder.primitives)
                write_new(out / "final_state.json",recorder.states())
            with contextlib.suppress(Exception):
                backend.close()
        result["total_wall_s"]=time.perf_counter()-started
        result["evidence_sha256"]={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file() and p.name!="process.log"}
        write_new(out / "result.json",result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--event",type=int,required=True)
    p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--generation-slot",required=True)
    p.add_argument("--method",required=True)
    p.add_argument("--replicate",type=int,required=True)
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=run(args)
    print(json.dumps({k:result.get(k) for k in ("success","env_steps","protocol_valid","helper_error","error")}))
    return 0 if result["error"] is None else 2


if __name__=="__main__":
    main()
