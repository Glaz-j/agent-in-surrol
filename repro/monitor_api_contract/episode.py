"""Native continuation under explicit bounded physical scenario parameters.

Isolated API-documentation treatment derived from the frozen adaptive worker.
Parameters belong only to the host recorder and are absent from policy prompts."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
from pathlib import Path
import time

import repro.code_as_action
from repro.program_learning.artifacts import ROOT, read, write_new, sha, digest, validate_program
from repro.program_learning.budget import BudgetLedger
from .transport import ContractFactorialTransport as BoundaryTransport
from repro.offline.runtime import RecordedTransport
from repro.deployment.measurement import Recorder
from repro.adaptive_monitor.scenarios import specification
from repro.efficiency.scenarios import apply_initial_geometry
from repro.paired.scene import capture_initial_state, pinned_rng


def execute(program, case, out, implementation, *, parameters, policy=None, ledger=None, api_key=None, model_timeout_s=75, replay_sources=None, contract_mode="native"):
    from pyrualean.arms import ArmToolkit
    from pyrualean.hosts import surrol_native as host
    from pyrualean.openai_runtime import run_openai_agent
    from pyrualean.robots import get_adapter
    from repro.paired.runtime import paired_prompts

    bundle, source = validate_program(program, verify_native=True)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if {p.name for p in out.iterdir()} - {'process.log'}:
        raise FileExistsError('attempt directory already used')
    spec = specification(parameters, program['task'], program['max_episode_steps'])
    if case['condition'] != spec['condition']:
        raise ValueError('scenario identity differs from physical parameters')
    r = {'schema':'monitor-api-contract-episode-v1', 'contract_mode':contract_mode, 'id':case['id'],
         'task':program['task'], 'source':program['source'], 'seed':case['seed'],
         'condition':case['condition'], 'program_sha256':program['sha256'],
         'source_policy_sha256':program['source_policy_sha256'],
         'max_episode_steps':program['max_episode_steps'],
         'implementation_sha256':digest(implementation),
         'response_sequence_sha256':digest(program['responses']),
         'status':'boot_error', 'error':None, 'success':None, 'model_calls':0,
         'model_tokens':0, 'scenario_sha256':digest(spec),
         'execution_kind':'native_python_interleaved' if policy is not None else 'native_python_reexecution',
         'source_generation_cost_ref':program['bundle_path']+'#policies/'+program['task']}
    write_new(out/'attempt.json', r)
    write_new(out/'program.json', program)
    write_new(out/'implementation.json', implementation)
    write_new(out/'scenario.json', spec)
    started = time.perf_counter()
    backend = recorder = toolkit = transport = None
    try:
        cell = host.Cell(program['task'], seed=case['seed'],
                         max_episode_steps=program['max_episode_steps']).with_budget()
        if cell.budget != program['max_episode_steps']:
            raise ValueError('native horizon mismatch')
        with pinned_rng(case['seed']) if program['task']=='ActiveTrack' else contextlib.nullcontext():
            backend, _ = host.boot(cell, out)
        r['geometry'] = apply_initial_geometry(backend, spec)
        card = host.dump_card(backend, cell, out)
        r.update(capture_initial_state(backend, task=program['task'], seed=case['seed'],
                 trajectory_seed=case['seed'], images=card.images, out_dir=out/'host_diagnostics'))
        recorder = Recorder(backend, spec)
        robo = host.robot_cls_for(program['task'])(backend)
        workspace = out/'workspace'
        workspace.mkdir()
        toolkit = ArmToolkit(robo, arm='cells', workspace=workspace, max_turns=None,
                             feedback='pure', images='on-demand')
        transport = (BoundaryTransport(program,policy,out/'allocation',ledger,api_key=api_key,model_timeout_s=model_timeout_s,replay_sources=replay_sources,contract_mode=contract_mode)
                     if policy is not None else RecordedTransport(program['responses'], journal=out/'dispatch.jsonl'))
        prompts, context_sha = paired_prompts(card, get_adapter(cell.suite), budget_s=120,
            model_reply_budget=1, max_decisions=None, feedback='pure', images='on-demand')
        prompt = prompts['cells']
        (out/'prompt.txt').write_text(prompt, encoding='utf-8')
        r.update(status='execution_error', common_context_sha256=context_sha,
                 startup_s=time.perf_counter()-started)
        before = Path.cwd()
        active = time.perf_counter()
        try:
            os.chdir(workspace)
            generation = run_openai_agent(prompt, list(card.images.values()), toolkit,
                model='IN_MEMORY_RECORDED_RESPONSES', base_url='http://unused.invalid/v1',
                api_key=None, max_turns=None, budget_s=120, out_dir=out/'native_runtime',
                arm='cells', max_tokens=8192, tool_choice='required', nudges=0, retries=0,
                transport=transport, should_stop=transport.exhausted,
                on_timeout=lambda: robo._stop_episode('timeout'))
        finally:
            os.chdir(before)
        write_new(out/'generation.json', generation)
        r.update(status=generation['status'], finish=toolkit.finish,
                 execution_s=time.perf_counter()-active)
    except BaseException as exc:
        r['error'] = {'type':type(exc).__name__}
    finally:
        if toolkit is not None:
            toolkit.robo._ledger.write_jsonl(out/'calls.jsonl')
            write_new(out/'tool_turns.json', toolkit.turns)
        if transport is not None:
            r.update(responses_consumed=transport.consumed,
                     responses_available=len(program['responses']))
            if isinstance(transport,BoundaryTransport):
                allocation=transport.summary();write_new(out/'allocation-summary.json',allocation)
                r.update(model_calls=allocation['model_calls'],model_tokens=allocation['known_model_tokens'],
                    unknown_model_costs=allocation['unknown_model_costs'],allocation_aborted=allocation['aborted'])
        if backend is not None:
            r.update(success=bool(backend.solved()), env_steps=backend.env_steps())
            if recorder is not None:
                r.update(recorder.metrics())
                r['public_state_queries'] = sum(e['name']=='view_env_state' for e in recorder.primitives)
                write_new(out/'actions.json', recorder.actions)
                write_new(out/'public_trace.json', recorder.primitives)
                write_new(out/'final_state.json', recorder.states())
            with contextlib.suppress(Exception):
                backend.close()
        r['total_wall_s'] = time.perf_counter()-started
        r['evidence_sha256'] = {p.relative_to(out).as_posix():sha(p)
                               for p in sorted(out.rglob('*')) if p.is_file() and p.name!='process.log'}
        write_new(out/'result.json', r)
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--job',type=Path,required=True)
    args=p.parse_args();job=read(args.job)
    ledger=BudgetLedger(ROOT/job['budget_path'],job['budget_limits'],owner=job['budget_owner'])
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip() if job['policy'] is not None and job['policy'].get('max_model_calls', 0) > 0 and job.get('replay_sources') is None else None
    result=execute(job['program'],job['case'],ROOT/job['out'],job['implementation'],parameters=job['scenario_parameters'],policy=job['policy'],ledger=ledger,
        api_key=key,model_timeout_s=job['model_timeout_s'],contract_mode=job['contract_mode'],replay_sources=[ROOT/p for p in job['replay_sources']] if job.get('replay_sources') is not None else None)
    print(json.dumps({k:result.get(k) for k in ('id','status','success','env_steps','error','model_calls','model_tokens')}))
    return 0 if result['status']=='completed' and result['error'] is None else 2


if __name__=='__main__':raise SystemExit(main())
