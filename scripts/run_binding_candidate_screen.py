"""Native development screen of unchanged generated binding policies."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.budget import BudgetLedger
from repro.recovery_binding_learning.compiler import application, NONE
from repro.recovery_binding_learning.baseline_revision import PARTIAL
from repro.recovery_binding_learning.validation_v2 import revision
from repro.recovery_online_binding.compiler import application as online_application
from repro.recovery_joint_state.study import summarize, contrast
from repro.recovery_search import execution_audit
from repro.recovery_disturbance.scenarios import specification
from scripts import revalidate_binding_policy_generation as generation
from scripts import run_binding_policy_preflight as binding
from scripts import run_recovery_online_binding as online
from scripts.run_recovery_fixed_pool import published
from scripts.report_recovery_rebinding_controls import effect
from scripts.run_recovery_refresh_probe_preflight import parity

SOURCE = ROOT/'runs/recovery-binding-policy-revalidation-v2-20261116'
PROOF = ROOT/'results/recovery-binding-policy-revalidation-v2-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-binding-candidate-screen-v1.md'
FIXED = ('none', 'partial', 'xy', 'full', 'open_jaw')


def implementation():
    return {'generation': generation.implementation(),
            'screen': {Path(__file__).relative_to(ROOT).as_posix(): sha(__file__)}}


def source():
    m = generation.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if not (proof['audit_valid'] and proof['manifest_sha256'] == m['sha256']
            and proof['auditor_sha256'] == sha(ROOT/'scripts/revalidate_binding_policy_generation.py')):
        raise ValueError('complete generation compatibility audit required')
    return m


def bodies():
    m = source()
    result = {'none': NONE, 'partial': PARTIAL,
              'xy': PARTIAL.replace("ops[index] = 'refresh'", "ops[index] = 'refresh_xy'")}
    for branch, disposition in m['dispositions'].items():
        if disposition['status'] == 'accepted_v2':
            for i,p in enumerate(read(SOURCE/'submissions'/f'{branch}.json')['policies']):
                result[f'{branch}_{i}'] = p['policy_body']
    return result


def compile_apps(parents, base, ref):
    policies = bodies(); result = {}
    with revision():
        for arm in [*FIXED, *[x for x in policies if x not in FIXED]]:
            result[arm] = {i: (online_application(parent,base,ref,arm) if arm in ('full','open_jaw')
                              else application(parent,base,ref,policies[arm])) for i,parent in parents.items()}
    return result


def prepare(out):
    m = source()
    if not any(v['status'] == 'accepted_v2' for v in m['dispositions'].values()):
        raise ValueError('no generated candidate available; no fixed-only rerun')
    parents = {i:read(generation.SOURCE/'parents'/f'{i}.json') for i in range(3)}
    base = read(generation.SOURCE/'base.json')
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = compile_apps(parents,base,ref)
    cases = []
    for original in read(binding.SOURCE/'manifest.json')['cases']:
        if original['seed'] == 1802:
            c = dict(original, seed=1804)
            c['id'] = c['id'].replace('s1802','s1804')
            c['reference_id'] = c['reference_id'].replace('s1802','s1804')
            cases.append(c)
    if len(cases) != 6: raise ValueError('six development cases required')
    out.mkdir(parents=True,exist_ok=False)
    write_new(out/'base.json',base)
    for i,p in parents.items(): write_new(out/'parents'/f'{i}.json',p)
    for arm, group in apps.items():
        for i,app in group.items(): write_new(out/'prepared'/arm/f'{i}.json',app)
    external = [PROOF,PROTOCOL,SOURCE/'manifest.json',binding.SOURCE/'manifest.json',generation.PROOF]
    external += [SOURCE/'submissions'/f'{branch}.json' for branch in m['dispositions']]
    write_new(out/'manifest.json',seal({'schema':'binding-candidate-screen-v1',
        'implementation':implementation(),
        'inputs':{p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'cases':cases,'arms':list(apps),'ref':ref,
        'limits':{'rollout':len(cases)*len(apps),'model_call':0},
        'budget_owner':'binding_candidate_screen_v1','watchdog_s':180,'model_timeout_s':75,
        'scope':'Additional development scene on exposed sources; no transfer or independent synthesis claim.'}))
    print(json.dumps({'arms':list(apps),'native_attempts':6*len(apps)}))


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    expected=[*FIXED,*[x for x in bodies() if x not in FIXED]]
    if m['implementation']!=implementation() or m['arms']!=expected:
        raise ValueError('implementation or candidate coverage drift')
    if (len(m['cases'])!=6 or any(c['seed']!=1804 for c in m['cases'])
            or m['limits']!={'rollout':6*len(expected),'model_call':0}):
        raise ValueError('case or allocation drift')
    for root,files in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p)!=h: raise ValueError('frozen input drift')
    if reconstruct:
        apps=compile_apps({i:read(out/'parents'/f'{i}.json') for i in range(3)},read(out/'base.json'),m['ref'])
        for arm,group in apps.items():
            for i,app in group.items():
                if digest(app)!=digest(read(out/'prepared'/arm/f'{i}.json')):
                    raise ValueError('native source reconstruction differs')
    return m


def run(out):
    m=verify(out)
    published(PROOF.parent,PROOF.name)
    with patch.object(online,'verify',verify),patch.object(online,'ARMS',tuple(m['arms'])):
        online.run(out)


def audit(out,destination):
    m=verify(out,True);terminal=read(out/'results.json')
    if terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']:
        raise ValueError('terminal drift')
    with patch.object(execution_audit,'specification',specification):
        execution=execution_audit.audit(out,implementation())
    budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    if budget!=terminal['budget'] or budget['unsettled'] or budget['consumed']!=m['limits']:
        raise ValueError('incomplete accounting')
    matrices={};records=[];covered=set()
    for arm in m['arms']:
        path=out/'matrices'/f'{arm}.json'
        if sha(path)!=terminal['matrices'][arm]: raise ValueError('matrix drift')
        rows=read(path);matrices[arm]=rows
        if set(rows)!={c['id'] for c in m['cases']}: raise ValueError('case coverage differs')
        for c in m['cases']:
            cid=c['id'];directory=out/arm/cid;row=rows[cid];r=row['result']
            app=read(out/'prepared'/arm/f"{c['program']}.json")
            job=read(directory.parent/(cid+'-job.json'))
            expected={'id':arm+'/'+cid,'seed':c['seed'],
                'condition':specification(c['parameters'],app['program']['task'],app['program']['max_episode_steps'])['condition']}
            actual=read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program']!=app['program'] or job['case']!=expected or job['policy'] is not None
                    or job['scenario_parameters']!=c['parameters'] or r!=actual
                    or row['receipt']!=read(directory/'receipt.json') or row['valid']!=row['receipt']['valid']):
                raise ValueError('native request or receipt differs')
            replay=None;injection=None;initial=None
            if row['valid']:
                with revision():
                    replay=(binding.decisions(directory,app) if 'binding_policy' in app
                            else online.decisions(directory,app,app['program']['max_episode_steps']))
                injection=effect(directory,r,c)
                reference_path=out/'none'/cid/'result.json'
                reference=read(reference_path) if reference_path.exists() else {}
                initial=all(k in reference and k in r and r[k]==reference[k]
                            for k in ('initial_scene_sha256','initial_observation_sha256'))
            records.append({'arm':arm,'case':cid,'valid':row['valid'],'success':bool(row['valid'] and r['success']),
                            'same_initial':initial,'decisions':replay,'injection':injection})
            covered.add(arm+'/'+cid)
    if covered!={r['path'] for r in execution['episode_rows']}: raise ValueError('unaccounted attempt')
    valid=execution['invalid_executions']==0
    sound=valid and all(r['same_initial'] and r['injection']['verified'] for r in records)
    summaries={arm:summarize(rows) for arm,rows in matrices.items()}
    comparisons={};gates={}
    for arm in m['arms']:
        if arm in FIXED: continue
        comparisons[arm]={}
        for fixed in FIXED:
            pair=contrast(matrices[fixed],matrices[arm])
            pair['identical_trajectories']=(sum(parity(out/fixed/c['id'],out/arm/c['id']) for c in m['cases']) if valid else None)
            comparisons[arm][fixed]=pair
        best=max(summaries[x]['successes'] for x in FIXED)
        cheapest=min((summaries[x] for x in FIXED if summaries[x]['successes']==best),key=lambda s:(s['steps'],s['queries']))
        candidate=summaries[arm]
        no_clean_regression=valid and all(not any(cid.endswith('-clean') for cid in comparisons[arm][f]['regressions']) for f in FIXED)
        gains=candidate['successes']>best
        saves=(candidate['successes']>=best and candidate['steps']<=0.9*cheapest['steps'] and candidate['queries']<=cheapest['queries'])
        gates[arm]={'no_clean_regression':no_clean_regression,'beats_fixed_success_count':gains,
                    'ten_percent_cost_improvement':saves,'provisional_expansion':bool(sound and no_clean_regression and (gains or saves))}
    report=seal({'schema':'binding-candidate-screen-audit-v1','audit_valid':True,
        'complete_valid':valid,'comparison_valid':bool(sound),'manifest_sha256':m['sha256'],
        'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'records':records,'summaries':summaries,'comparisons':comparisons,'gates':gates,
        'costs':{'native_attempts':len(covered),'physical_steps':sum(r['steps'] or 0 for r in execution['episode_rows']),
                 'public_queries':sum(r['queries'] or 0 for r in execution['episode_rows']),
                 'model_calls':0,'invalid_executions':execution['invalid_executions']},
        'inherited_generation':{'calls':2,'reported_tokens':18834,'original_rejections':2},
        'scope':m['scope'],'learned_method_admitted':False,'transfer_executed':False})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_valid','comparison_valid','summaries','gates','costs')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group();g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('repository run required')
    if args.audit:
        dest=args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'): raise ValueError('repository report required')
        audit(out,dest)
    elif args.run: run(out)
    else: prepare(out)


if __name__=='__main__': main()
